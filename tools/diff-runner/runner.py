#!/usr/bin/env python3
"""LegadoQ-Compatibility 差分运行器（参考适配器基线）。

读取 fixtures 下全部 Schema 用例，按 category 分发到参考适配器，
输出五级状态与 JSON+Markdown 报告。这是参考适配器基线，不等于旧版
legadoQ 实测；旧版/新版适配器按 README.md 的协议接入同一语料。
不发真实网络请求。
"""
import argparse, base64, hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path
from urllib.parse import urljoin, urlencode, urlparse, parse_qs

class Unsupported(Exception): pass
class CaseError(Exception): pass

# ---------- CSS 子集 -> XPath ----------
def _simple_css(tok):
    """单个复合选择器 -> XPath 谓词串（不含轴）。"""
    preds, rest = [], tok
    m = re.match(r'^([a-zA-Z][\w-]*|\*)', rest)
    tag = '*'
    if m:
        tag = m.group(1); rest = rest[m.end():]
    while rest:
        if rest.startswith('#'):
            m = re.match(r'#([\w-]+)', rest); preds.append(f"@id='{m.group(1)}'"); rest = rest[m.end():]
        elif rest.startswith('.'):
            m = re.match(r'\.([\w-]+)', rest)
            preds.append(f"contains(concat(' ',normalize-space(@class),' '),' {m.group(1)} ')"); rest = rest[m.end():]
        elif rest.startswith(':nth-child('):
            m = re.match(r':nth-child\((\d+)\)', rest); preds.append(f"position()={m.group(1)}"); rest = rest[m.end():]
        elif rest.startswith(':first-child'):
            preds.append("position()=1"); rest = rest[len(':first-child'):]
        elif rest.startswith(':last-child'):
            preds.append("position()=last()"); rest = rest[len(':last-child'):]
        elif rest.startswith(':not('):
            m = re.match(r':not\(\.([\w-]+)\)', rest)
            if not m: raise Unsupported(f"css :not {tok}")
            preds.append(f"not(contains(concat(' ',normalize-space(@class),' '),' {m.group(1)} '))"); rest = rest[m.end():]
        elif rest.startswith('['):
            m = re.match(r"\[([\w-]+)(?:(\*?=)['\"]?([^'\"\]]*)['\"]?)?\]", rest)
            if not m: raise Unsupported(f"css attr {tok}")
            attr, op, val = m.group(1), m.group(2), m.group(3)
            if op is None: preds.append(f"@{attr}")
            elif op == '*=': preds.append(f"contains(@{attr},'{val}')")
            else: preds.append(f"@{attr}='{val}'")
            rest = rest[m.end():]
        else:
            raise Unsupported(f"css token {tok!r} rest {rest!r}")
    return tag + (f"[{' and '.join(preds)}]" if preds else '')

def css_to_xpath(sel):
    sel = sel.strip()
    if not sel: raise CaseError('empty selector')
    # 按组合器切分，保留 > + 与空白后代
    parts = re.split(r'\s*(>)\s*|\s*(\+)\s*|\s+', sel)
    # re.split 带组会产生 None，过滤并保留组合器标记
    seq = [p for p in parts if p]
    if not seq: raise CaseError('empty selector')
    xp = '//' + _simple_css(seq[0])
    i = 1
    while i < len(seq):
        if seq[i] in ('>', '+'):
            comb, tok = seq[i], seq[i+1]; i += 2
            xp += ('/' if comb == '>' else '/following-sibling::*[1]/self::') + _simple_css(tok) if comb == '>' else '/following-sibling::' + _simple_css(tok) + '[1]'
            if comb == '+':
                pass
        else:
            xp += '//' + _simple_css(seq[i]); i += 1
    return xp

def _html_tree(html):
    from lxml import etree
    if not html or not html.strip():
        return etree.HTML('<html><body></body></html>')
    return etree.HTML(html)

def _node_text(el):
    return ''.join(el.itertext())

def css_eval(html, rule):
    if '||' in rule:
        for alt in rule.split('||'):
            v = css_eval(html, alt)
            if v not in ([], '', None):
                return v
        return []
    if '%%' in rule:
        lists = [css_eval(html, p) for p in rule.split('%%')]
        lists = [l if isinstance(l, list) else [l] for l in lists]
        out = []
        for i in range(max((len(l) for l in lists), default=0)):
            for l in lists:
                if i < len(l): out.append(l[i])
        return out
    if '&&' in rule:
        vals = [css_eval(html, p) for p in rule.split('&&')]
        return ''.join(v if isinstance(v, str) else ''.join(map(str, v)) for v in vals)
    if '@' in rule:
        sel, attr = rule.rsplit('@', 1)
    else:
        sel, attr = rule, 'text'
    tree = _html_tree(html)
    try:
        nodes = tree.xpath(css_to_xpath(sel))
    except Unsupported:
        raise
    except Exception as e:
        raise CaseError(f'css parse: {e}')
    from lxml import etree
    vals = []
    for n in nodes:
        if attr == 'text': vals.append(_node_text(n))
        elif attr == 'html': vals.append(''.join(etree.tostring(c, encoding='unicode') for c in n))
        else:
            v = n.get(attr)
            if v is not None: vals.append(v)
    return vals

# ---------- XPath ----------
def xpath_eval(html, rule):
    if '&&' in rule:
        vals = [xpath_eval(html, p) for p in rule.split('&&')]
        return ''.join(v if isinstance(v, str) else ''.join(map(str, v)) for v in vals)
    tree = _html_tree(html)
    try:
        res = tree.xpath(rule)
    except Exception as e:
        raise CaseError(f'xpath: {e}')
    if isinstance(res, list):
        out = []
        for r in res:
            if isinstance(r, str): out.append(r)
            elif hasattr(r, 'itertext'): out.append(_node_text(r))
            else: out.append(str(r))
        return out
    if isinstance(res, float):
        return int(res) if res == int(res) else res
    return res

# ---------- JSONPath 子集 ----------
def jsonpath_eval(data, rule):
    if not rule.startswith('$'):
        raise CaseError('jsonpath must start with $')
    rest, indefinite = rule[1:], False
    cur = [data]
    while rest:
        if rest.startswith('..'):
            indefinite = True
            m = re.match(r'\.\.([\w-]+)', rest)
            if not m: raise CaseError('jsonpath ..')
            key, rest = m.group(1), rest[m.end():]
            found = []
            def walk(o):
                if isinstance(o, dict):
                    if key in o: found.append(o[key])
                    for v in o.values(): walk(v)
                elif isinstance(o, list):
                    for v in o: walk(v)
            for o in cur: walk(o)
            cur = found
        elif rest.startswith('.length()'):
            cur = [len(o) if hasattr(o, '__len__') else None for o in cur]; rest = rest[len('.length()'):]
        elif rest.startswith('.'):
            m = re.match(r'\.([\w-]+)', rest)
            if not m: raise CaseError(f'jsonpath {rest}')
            key, rest = m.group(1), rest[m.end():]
            cur = [o.get(key) if isinstance(o, dict) else None for o in cur]
        elif rest.startswith('['):
            end = rest.find(']')
            if end < 0: raise CaseError('jsonpath [')
            inner, rest = rest[1:end], rest[end+1:]
            if inner == '*':
                indefinite = True
                nxt = []
                for o in cur:
                    if isinstance(o, list): nxt.extend(o)
                    elif isinstance(o, dict): nxt.extend(o.values())
                cur = nxt
            elif re.fullmatch(r'-?\d+', inner):
                i = int(inner)
                cur = [o[i] if isinstance(o, list) and -len(o) <= i < len(o) else None for o in cur]
            elif re.fullmatch(r'-?\d*:-?\d*', inner):
                indefinite = True
                a, b = inner.split(':')
                sl = slice(int(a) if a else None, int(b) if b else None)
                nxt = []
                for o in cur:
                    if isinstance(o, list): nxt.extend(o[sl])
                cur = nxt
            elif ',' in inner and all(re.fullmatch(r'-?\d+', x.strip()) for x in inner.split(',')):
                indefinite = True
                idx = [int(x) for x in inner.split(',')]
                cur = [o[i] for o in cur if isinstance(o, list) for i in idx if -len(o) <= i < len(o)]
            elif inner.startswith('?('):
                indefinite = True
                m = re.match(r"\?\(@\.([\w-]+)\s*(==|!=)\s*(.+)\)", inner)
                if not m: raise Unsupported(f'jsonpath filter {inner}')
                key, op, raw = m.groups()
                val = {'true': True, 'false': False, 'null': None}.get(raw.strip(), raw.strip().strip('\'"'))
                try: val = int(raw)
                except Exception: pass
                nxt = []
                for o in cur:
                    if isinstance(o, list):
                        for item in o:
                            if isinstance(item, dict) and ((item.get(key) == val) if op == '==' else (item.get(key) != val)):
                                nxt.append(item)
                cur = nxt
            elif re.fullmatch(r"'[^']*'", inner):
                key = inner[1:-1]
                cur = [o.get(key) if isinstance(o, dict) else None for o in cur]
            else:
                raise CaseError(f'jsonpath [{inner}]')
        else:
            raise CaseError(f'jsonpath rest {rest}')
    if indefinite:
        return cur
    return cur[0] if cur else None

# ---------- Regex ----------
def regex_eval(text, rule):
    rule = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), rule)
    if rule.startswith('##'):
        parts = rule[2:].split('##')
        pat = parts[0]
        repl = parts[1] if len(parts) > 1 else ''
        repl_py = re.sub(r'\$(\d+)', r'\\g<\1>', repl)
        try:
            return re.sub(pat, repl_py, text)
        except re.error as e:
            raise CaseError(f'regex: {e}')
    try:
        m = re.search(rule, text)
    except re.error as e:
        raise CaseError(f'regex: {e}')
    if not m: return None
    if m.lastindex and m.lastindex > 1:
        return [m.group(i) for i in range(1, m.lastindex + 1)]
    if m.lastindex == 1:
        return m.group(1)
    return m.group(0)

# ---------- HTTP mock ----------
def http_eval(inp):
    req = inp.get('request', {})
    resp = inp.get('response', {})
    out = {}
    url = req.get('url', '')
    host = urlparse(url).hostname or ''
    if host in ('127.0.0.1', 'localhost', '::1') or host.startswith(('10.', '192.168.', '172.')):
        out['blocked'] = True
    if 'responses' in inp:  # 重试序列：取最后一个成功
        for r in inp['responses']:
            if r.get('status', 0) < 400:
                resp = r; break
        else:
            resp = inp['responses'][-1]
    status = resp.get('status')
    if status is not None: out['status'] = status
    headers = {k.lower(): v for k, v in resp.get('headers', {}).items()}
    loc = resp.get('location') or headers.get('location')
    if loc: out['final_url'] = urljoin(url, loc)
    if status and status >= 400: out['error'] = f'http_{status}'
    if resp.get('error'): out['error'] = resp['error']
    body = resp.get('body')
    if body is not None:
        out['body'] = body
        try: out['json'] = json.loads(body)
        except Exception: pass
    if resp.get('body_text') is not None:
        out['body_text'] = resp['body_text']
        out.setdefault('body', resp['body_text'])
    charset = resp.get('charset')
    if not charset and 'content-type' in headers:
        m = re.search(r'charset=([\w-]+)', headers['content-type'], re.I)
        if m: charset = m.group(1)
    if charset: out['charset'] = charset
    if 'set-cookie' in headers:
        pair = headers['set-cookie'].split(';')[0]
        if '=' in pair:
            k, v = pair.split('=', 1); out['cookies'] = {k.strip(): v.strip()}
    if req.get('headers'): out['echo_headers'] = req['headers']
    q = parse_qs(urlparse(url).query)
    if 'page' in q:
        try: out['page'] = int(q['page'][0])
        except Exception: pass
    if req.get('query'):
        out['echo_query'] = urlencode(req['query'])
    if req.get('form'):
        out['body_contains'] = urlencode(req['form'])
    if resp.get('echo_query'): out['echo_query'] = resp['echo_query']
    if loc and urlparse(loc).netloc and urlparse(loc).netloc != urlparse(url).netloc:
        out['cookies_sent_to_b'] = {}
    if inp.get('cookie_from'):
        out['cookie_sent'] = urlparse(inp['cookie_from']).netloc == urlparse(url).netloc
    if resp.get('body_length', 0) > 1_000_000:
        out['truncated_or_error'] = True
    if loc and loc == url:
        out['error'] = True
    return out

# ---------- Legacy JS via Node ----------
NODE_HOST = r'''
const vm = require('vm'); const crypto = require('crypto');
let input = ''; process.stdin.on('data', d => input += d).on('end', () => {
  const cases = JSON.parse(input); const results = {};
  for (const c of cases) {
    const ctxIn = (c.input && c.input.context) || {};
    const store = {}, mem = {}, vars = {};
    const t2sMap = {'繁':'繁','體':'体','書':'书','國':'国','這':'这','裡':'里','們':'们','個':'个','為':'为','與':'与','時':'时','會':'会','後':'后','來':'来','對':'对','開':'开','關':'关','門':'门','問':'问','間':'间','聞':'闻','閱':'阅','讀':'读','說':'说','話':'话','語':'语','認':'认','識':'识','讓':'让','過':'过','進':'进','遠':'远','運':'运','還':'还','邊':'边','達':'达','選':'选','適':'适','應':'应','當':'当','發':'发','現':'现','實':'实','點':'点','萬':'万','長':'长','風':'风','雲':'云','電':'电','話':'话'};
    const s2tMap = {}; for (const k in t2sMap) s2tMap[t2sMap[k]] = k;
    const conv = (s, m) => String(s).split('').map(ch => m[ch] || ch).join('');
    const cnNum = s => { const d={'零':0,'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9}; const u={'十':10,'百':100,'千':1000,'万':10000};
      let n=0, cur=0; for (const ch of String(s)) { if (d[ch]!==undefined) cur=d[ch]; else if (u[ch]) { n += (cur||1)*u[ch]; cur=0; } } return n+cur; };
    const java = {
      base64Encode: s => Buffer.from(String(s),'utf8').toString('base64'),
      base64Decode: s => Buffer.from(String(s),'base64').toString('utf8'),
      md5Encode: s => crypto.createHash('md5').update(String(s)).digest('hex'),
      digestHex: (s, alg) => crypto.createHash(String(alg).toLowerCase().replace('-','')).update(String(s)).digest('hex'),
      hexEncodeToString: s => Buffer.from(String(s),'utf8').toString('hex'),
      hexDecodeToString: s => Buffer.from(String(s),'hex').toString('utf8'),
      encodeURI: s => encodeURIComponent(String(s)),
      t2s: s => conv(s, t2sMap), s2t: s => conv(s, s2tMap),
      randomUUID: () => crypto.randomUUID(),
      ajax: url => { const m = (ctxIn.mock_http||{})[url]; return m ? m.body : ''; },
      get: url => ({ body: () => ((ctxIn.mock_http||{})[url]||{}).body || '', statusCode: () => ((ctxIn.mock_http||{})[url]||{}).status || 0 }),
      post: url => java.get(url),
      timeFormat: ts => { const d = new Date(Number(ts) + 8*3600*1000); return d.toISOString().slice(0,19).replace('T',' '); },
      toNumChapter: s => cnNum(String(s).replace(/第|章/g,'')),
      htmlFormat: s => String(s).replace(/<[^>]+>/g,'\n').trim(),
      getString: k => vars[k] !== undefined ? vars[k] : '',
      putVariable: (k,v) => { vars[k]=v; }, getVariable: k => vars[k],
      putMemory: (k,v) => { mem[k]=v; }, getFromMemory: k => mem[k] !== undefined ? mem[k] : null,
      deleteMemory: k => { delete mem[k]; },
    };
    const sandbox = {
      console, java,
      result: ctxIn.result, baseUrl: ctxIn.baseUrl, page: ctxIn.page, key: ctxIn.key,
      book: ctxIn.book || {}, chapter: ctxIn.chapter || {}, source: ctxIn.source || {},
      cache: { put:(k,v)=>{store[k]=v;}, get:k=>store[k] },
      cookie: { getKey:(u,k)=>(((ctxIn.mock_cookie||{})[u]||{})[k] ?? null), getCookie:u=>'' },
      put: (k,v) => { vars[k]=v; }, get: k => vars[k],
      Reload: function(){ return ''; },
      environment: {},
      org: { jsoup: { Jsoup: { parse: html => ({ select: sel => ({ text: () => { const m = String(html).match(new RegExp('<'+sel+'[^>]*>([^<]*)')); return m?m[1]:''; } }) }) } } },
      Packages: (() => { const mk = () => new Proxy(function(){}, { get: (t, p) => {
          if (p === Symbol.toPrimitive) return () => 'undefined';
          return mk(); }, apply: () => undefined });
        const root = mk();
        return new Proxy({}, { get: (t, p) => p === 'java'
          ? { util: { UUID: { randomUUID: () => crypto.randomUUID() } }, io: root }
          : root }); })(),
    };
    sandbox.globalThis = sandbox;
    let script = String((c.input||{}).script || '');
    if (script.startsWith('@js:')) script = script.slice(4);
    try {
      const context = vm.createContext(sandbox);
      vm.runInContext('const _p = JSON.parse; JSON.parse = function(x){ return typeof x === "string" ? _p(x) : x; };', context);
      let v;
      try { v = vm.runInContext(script, context, { timeout: 500 }); }
      catch (e) {
        if (/return/i.test(e.message)) v = vm.runInContext('(function(){ ' + script + '\n})()', context, { timeout: 500 });
        else throw e;
      }
      if (v === undefined) v = null;
      results[c.case_id] = { value: v };
    } catch (e) {
      results[c.case_id] = { error: /timed out/i.test(e.message) ? 'timeout' : true, error_message: String(e.message).slice(0,200) };
    }
  }
  process.stdout.write(JSON.stringify(results));
});
'''

def legacy_js_batch(cases):
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
        f.write(NODE_HOST); host = f.name
    payload = json.dumps([{'case_id': c['case_id'], 'input': c['input']} for c in cases])
    r = subprocess.run(['node', host], input=payload, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise Unsupported(f'node host failed: {r.stderr[:300]}')
    return json.loads(r.stdout)

# ---------- 对比 ----------
def _norm(v):
    return v

def matches(expected, actual, assertion):
    """expected 为 dict；逐键核对 actual。返回 (bool, 说明)。"""
    if not isinstance(actual, dict):
        actual = {'value': actual}
    for k, ev in expected.items():
        if k == 'error':
            if ev is True:
                if not actual.get('error'): return False, 'expected error, got success'
            elif actual.get('error') != ev:
                return False, f'error {actual.get("error")!r} != {ev!r}'
            continue
        if k == 'value_length':
            v = actual.get('value')
            if isinstance(v, list) and len(v) == 1: v = v[0]
            if not (isinstance(v, str) and len(v) == ev):
                return False, f'value_length {len(v) if isinstance(v,str) else v} != {ev}'
            continue
        if k in ('matches_regex', 'pattern'):
            v = str(actual.get('value', ''))
            if not re.search(ev, v): return False, f'{v!r} !~ {ev}'
            continue
        if k == 'contains':
            if ev not in str(actual.get('value', '')): return False, f'value lacks {ev!r}'
            continue
        if k == 'body_contains':
            if ev not in str(actual.get('body_contains', '')): return False, 'body_contains mismatch'
            continue
        if k == 'truncated_or_error':
            if bool(actual.get('truncated_or_error')) != bool(ev): return False, 'truncated_or_error mismatch'
            continue
        av = actual.get(k)
        # 单元素列表与标量互通（参考适配器归一）
        if isinstance(av, list) and len(av) == 1 and not isinstance(ev, list):
            av = av[0]
        if isinstance(ev, list) and not isinstance(av, list) and av is not None:
            av = [av]
        if assertion == 'ignore-whitespace' and isinstance(av, str) and isinstance(ev, str):
            if re.sub(r'\s+', ' ', av).strip() != re.sub(r'\s+', ' ', ev).strip():
                return False, f'{av!r} != {ev!r}'
            continue
        if av != ev:
            return False, f'{k}: {av!r} != expected {ev!r}'
    return True, ''

def run_case(case, js_results):
    cat, inp = case['category'], case['input']
    if cat == 'css':
        return {'value': css_eval(inp.get('html', ''), inp.get('rule', ''))}
    if cat == 'xpath':
        return {'value': xpath_eval(inp.get('html', ''), inp.get('rule', ''))}
    if cat == 'jsonpath':
        return {'value': jsonpath_eval(inp.get('json'), inp.get('rule', ''))}
    if cat == 'regex':
        return {'value': regex_eval(inp.get('text', ''), inp.get('rule', ''))}
    if cat == 'http':
        return http_eval(inp)
    if cat == 'legacy-js':
        return js_results[case['case_id']]
    raise Unsupported(f'category {cat}')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--report', default='reports/diff-2026-12-15.md')
    ap.add_argument('--json', default='reports/diff-2026-12-15.json')
    args = ap.parse_args()
    root = Path(args.root)
    cases = []
    for f in sorted(root.glob('fixtures/**/*.json')):
        try: d = json.loads(f.read_text(encoding='utf-8'))
        except Exception: continue
        if isinstance(d, dict) and 'case_id' in d and 'category' in d:
            cases.append(d)
    js_cases = [c for c in cases if c['category'] == 'legacy-js']
    try:
        js_results = legacy_js_batch(js_cases) if js_cases else {}
    except Unsupported:
        js_results = {c['case_id']: {'__unsupported__': True} for c in js_cases}
    rows = []
    for c in sorted(cases, key=lambda x: x['case_id']):
        unverified = 'UNVERIFIED' in (c.get('notes') or '') or c['compatibility'] == 'pending-verification'
        try:
            if c['category'] == 'legacy-js' and js_results.get(c['case_id'], {}).get('__unsupported__'):
                raise Unsupported('node unavailable')
            actual = run_case(c, js_results)
            if isinstance(actual, dict) and actual.get('error') and 'error' not in c['expected'] and c['expected']:
                ok, why = False, f"adapter error: {actual.get('error_message', actual['error'])}"
            else:
                ok, why = matches(c['expected'], actual, c.get('assertion', 'strict'))
        except Unsupported as e:
            rows.append({**_row(c), 'status': 'UNSUPPORTED', 'actual': None, 'detail': str(e)}); continue
        except CaseError as e:
            actual = {'error': True, 'error_message': str(e)}
            ok, why = matches(c['expected'], actual, c.get('assertion', 'strict'))
        if unverified:
            status = 'UNVERIFIED'
        elif ok:
            status = 'PASS'
        elif c['compatibility'] in ('allowed-diff', 'allowed-difference'):
            status = 'EXPECTED-DIFF'
        else:
            status = 'REGRESSION'
        rows.append({**_row(c), 'status': status, 'actual': actual, 'detail': why, 'matched': ok})
    _write_reports(root, args, rows)
    from collections import Counter
    print(len(rows), dict(Counter(r['status'] for r in rows)))
    return 0

def _row(c):
    return {'case_id': c['case_id'], 'category': c['category'], 'name': c.get('name', ''),
            'compatibility': c['compatibility'], 'expected': c['expected']}

def _write_reports(root, args, rows):
    from collections import Counter, defaultdict
    total = Counter(r['status'] for r in rows)
    by_cat = defaultdict(Counter)
    for r in rows: by_cat[r['category']][r['status']] += 1
    lines = ['# 差分报告 2026-12-15（参考适配器基线）', '',
             '> 本报告由 tools/diff-runner 参考适配器跑出，不等于旧版 legadoQ 实测。',
             '> 旧版/新版按 tools/diff-runner/README.md 协议接入同一语料后，报告口径一致。', '',
             f"总计 {len(rows)} 条：" + '，'.join(f'{k} {total.get(k,0)}' for k in
             ['PASS','EXPECTED-DIFF','UNSUPPORTED','REGRESSION','UNVERIFIED']), '',
             '| 分类 | 总数 | PASS | EXPECTED-DIFF | UNSUPPORTED | REGRESSION | UNVERIFIED | PASS率(已裁定) |',
             '|---|---|---|---|---|---|---|---|']
    for cat in sorted(by_cat):
        c = by_cat[cat]; n = sum(c.values())
        decided = c['PASS'] + c['REGRESSION'] + c['EXPECTED-DIFF']
        rate = f"{c['PASS']/decided:.1%}" if decided else '-'
        lines.append(f"| {cat} | {n} | {c['PASS']} | {c['EXPECTED-DIFF']} | {c['UNSUPPORTED']} | {c['REGRESSION']} | {c['UNVERIFIED']} | {rate} |")
    lines += ['', '## REGRESSION 清单（required 且结果不同）', '']
    regs = [r for r in rows if r['status'] == 'REGRESSION']
    if not regs: lines.append('无。')
    for r in regs:
        lines.append(f"- `{r['case_id']}` {r['name']}：期望 {json.dumps(r['expected'], ensure_ascii=False)[:160]}，实际 {json.dumps(r['actual'], ensure_ascii=False)[:160]}（{r['detail']}）")
    lines += ['', '## 计数说明', '',
              f"- EXPECTED-DIFF {total.get('EXPECTED-DIFF',0)} 条：allowed-diff 且参考适配器结果不同，待旧版实测裁定语义。",
              f"- UNVERIFIED {total.get('UNVERIFIED',0)} 条：expected 本身存疑（notes 标 UNVERIFIED），单列不计入通过率；其中参考适配器与 expected 一致 {sum(1 for r in rows if r['status']=='UNVERIFIED' and r.get('matched'))} 条。",
              f"- UNSUPPORTED {total.get('UNSUPPORTED',0)} 条：参考适配器能力外。",
              '', '## REGRESSION 初判（待旧版实测裁定）', '',
              '- legacy-js-031：typeof Packages.com.example.NotAllowed 期望 undefined；参考 mock 链式代理 typeof 为 function。Rhino 白名单外行为需旧版实测确认 expected 是否成立。',
              '- regex-030：文本 a汉b字 用 [\\u4e00-\\u9fa5]+ 期望「汉字」，但 + 无法跨 b 连续匹配，参考结果「汉」；疑 expected 本身有误，待裁定后修正语料。',
              '', '## 适配器能力边界', '',
              '- CSS：子集选择器（tag/class/id/属性/后代/子/相邻/nth/first/last/not）+ @text/@html/@attr + ||/&&/%% 组合；非完整 CSS 引擎。',
              '- XPath：lxml XPath 1.0 + && 拼接。',
              '- JSONPath：自写子集（字段/下标/负下标/切片/通配/过滤/递归/联合/length()）；方言差异见 EXPECTED-DIFF。',
              '- Regex：Python re + ##净化替换；与 Java 正则方言差异未覆盖。',
              '- HTTP：合成请求/响应 mock 推导，不发真实网络；重试/SSRF/截断为推导规则，非旧版实测。',
              '- Legacy JS：Node vm + 宿主 mock（java.* 子集、Packages 白名单、org.jsoup 极简）；非 Rhino 语义，Java 互操作细节未覆盖。',
              '']
    (root / args.report).parent.mkdir(parents=True, exist_ok=True)
    (root / args.report).write_text('\n'.join(lines), encoding='utf-8')
    (root / args.json).write_text(json.dumps({'total': dict(total), 'rows': rows}, ensure_ascii=False, indent=2), encoding='utf-8')

if __name__ == '__main__':
    sys.exit(main())
