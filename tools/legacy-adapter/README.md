# 旧版差分 Adapter（legacy-adapter）

让旧版 LegadoQ（legadoQ `product/`，基线 main `bc510e1`）以 diff-runner
的 Adapter 协议执行本仓语料，产出真实旧版基线。基线报告见
`reports/compatibility/legacy-baseline-2026-12-15.md`。

## 协议

外部命令从 stdin 读单个测试用例 JSON，stdout 输出一行结果 JSON：

```json
{"status":"ok|unsupported|error","output":...,"error_type":...,"elapsed_ms":...}
```

**防作弊**：Adapter 绝不读取用例的 `expected` / `expected_error` /
`compatibility` 字段做任何判定，只读 `case_id`、`category` 与 `input`。
输出形状与归一化规则是固定约定（下文），不随用例变化、不看预期。

## 覆盖类别

| 类别 | 旧版入口 | 说明 |
|---|---|---|
| legacy-js | `JsSandbox.eval(script, bindings)` | bindings = `input.context` 展开；离线 fetcher，`java.ajax` 等网络调用真实失败 |
| css / xpath | `NodeValue.document(html).value(rule, …)` | baseUrl 固定 `https://books.example/` |
| jsonpath | `NodeValue.document(json).value(rule, …)` | 同上 |
| regex | `NodeValue.document(text).value(rule, …)` | 裸正则模式在旧版字段规则里不做提取（实测返回 null），`##` 净化与 `:` AllInOne 才是旧版正则语义 |
| legacy-json | `RuleRunner{ response.body }` 的 search/explore/details/chapters/content | 离线注入响应正文；`build-search-url` 用真实 search 链路捕获首个请求 URL |
| http | `RuleRunner.fetchResponse` 真实路径 | 见下文 |
| modern-js / txt / epub / pdf / cbz / migration / security | — | `unsupported`（旧版无对应语义；security 的 must-block 是新版规范要求，不拿旧版判定） |

## 归一化规则（固定形状约定）

- **legacy-js**：`eval` 返回 `String?`。null→null；字符串整体能解析为
  JSON 数字/布尔/null/对象/数组则转成对应 JSON 值；否则原样字符串。
  注意副作用：返回 `"6162"` 这类数字字符串会被转成数字 `6162`，
  `JSON.stringify({a:1})` 的结果会被转成对象——这是约定，不是旧版行为，
  基线报告中按「形状差异」归类。
- **选择器（css/xpath/jsonpath/regex）**：`value()` 返回 `String?`，
  多值以换行拼接。null→null；含换行→按行拆为字符串数组（去掉末尾
  空行，行内不裁剪）；否则标量字符串；空字符串→`""`。
- **legacy-json**：DTO 转 JSON，只保留非 null 字段（空字符串保留）。
  search/explore → `[{name,author,bookUrl,coverUrl,intro,kind,wordCount,lastChapter}]`；
  book-info → `{name,author,intro,coverUrl,tocUrl,kind,wordCount,lastChapter}`；
  toc → `[{name,url,isVolume?,isVip?,isPay?,updateTime?}]`；
  content → `{title?,content,mediaUrl?}`。整体包在 `{"value": …}` 里。
- **http**：输出固定形状 `{status, body, final_url, set_cookies}`。
  语料 expected 多为子集形状（如只写 `{final_url}`），整对象比较下
  会判差异——基线报告按「形状差异」归类，值本身逐项核对。

## http 类如何离线重放

走旧版真实 fetch 路径：`buildRequest`（请求头合成、Cookie 合并）、
逐跳重定向（301/302/303 降级、跳数上限、逐跳内网校验）、非 2xx
抛 `RuleExecutionException`、gzip/deflate 解压、字符集判定、响应
大小上限、IO 失败重试一次。只在发送层用旧版自带的测试替身口
`httpSendOverride` 注入合成响应——不联网、不模拟旧版逻辑。

响应描述 → 线上字节的固定映射：`body` 原样 UTF-8；`body_text` 按
声明字符集编码（`Content-Type` charset 或描述符 `charset`），
`Content-Encoding: gzip` 时 gzip 压缩；`body_length` 生成等长 `x`；
`location` → `Location` 头；`error:"timeout"` → 抛
`HttpTimeoutException`。`responses` 列表逐跳消费，耗尽后固定返回
200 空正文（重定向落地页约定）；例外：错误描述符与自重定向描述符
不耗尽（重试/重定向环仍命中同一描述符）。request 的 `cookies` →
`Cookie` 头，`query` → 拼到 URL，`form` →
`application/x-www-form-urlencoded` 正文。

**DNS 前提**：旧版出站校验会对目标域名做 DNS 解析并拒绝内网地址，
合成域名（`*.example`）必须能解析到公网地址。无需改 `/etc/hosts`，
用 JDK 的 hosts 文件覆盖：

```bash
printf '93.184.215.14 http.example a.example b.example books.example\n' > hosts.txt
java -Djdk.net.hosts.file=$PWD/hosts.txt -jar compat-legacy-adapter-*-all.jar
```

发送层被替身拦截，永远不会真的连接该地址；`127.0.0.1` 等内网目标
照旧被真实拦截（http-028 实测）。

## 构建

要求 JDK 17（旧仓 toolchain 锁定 17；2026-12-15 基线用 Temurin
17.0.21.1）。Adapter 源码必须放进 legadoQ `product/app` 的
`io.legado.rules` 包内编译：`NodeValue` / `fetchResponse` /
`httpSendOverride` 都是 `internal`，跨模块不可见。

```bash
# 1) 把 Adapter 源码拷入旧仓副本（不要直接改在用的旧仓工作区，先复制）
LEGADOQ_PRODUCT=/path/to/legadoQ/product ./setup.sh

# 2) 在 product/app/build.gradle 末尾追加 setup.sh 打印的片段
#    （compatAdapterJar 任务，fat jar，Main-Class 指向 Adapter）

# 3) 构建（在 product/ 下）
./gradlew :app:compatAdapterJar
# 产物：app/build/libs/compat-legacy-adapter-<version>-all.jar

# 4) 跑基线（在本仓根目录）
printf '93.184.215.14 http.example a.example b.example books.example\n' > /tmp/hosts.txt
python3 tools/diff-runner/diff_runner.py --cases fixtures \
  --legacy-cmd "java -Djdk.net.hosts.file=/tmp/hosts.txt -jar /path/to/compat-legacy-adapter-0.5.0-all.jar" \
  --timeout 60 --out legacy-results.json
```

每例一个 JVM 进程（265 例约 2 分钟）。判定口径见 diff-runner：
PASS / EXPECTED-DIFF / UNSUPPORTED / REGRESSION / UNVERIFIED；
`pending-verification` 恒 UNVERIFIED，其实际输出在结果 JSON 里，
供人工裁定。只跑旧版侧时以结果中 `legacy.status` 为准（合并状态
因 modern 侧无 Adapter 恒偏 UNVERIFIED）。

## 许可证

Adapter 源码依赖 legadoQ（GPL-3.0）代码并须与其同包编译，
随旧仓 GPL-3.0 许可证分发；本仓其余材料许可证见根目录 LICENSE/NOTICE。
