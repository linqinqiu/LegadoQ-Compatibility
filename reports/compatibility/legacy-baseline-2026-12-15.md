# 旧版真实基线报告（2026-12-15）

旧版 LegadoQ 第一次以差分 Adapter 协议跑完本仓 265 条 Schema 用例。
这是**真实旧版执行结果**，不是模拟：规则解析、JS 沙箱、HTTP 路径
全部走旧版代码，离线注入点见 `tools/legacy-adapter/README.md`。

## 环境

- 旧版：legadoQ main `bc510e1`，`product/` 副本构建（未改原件）
- JDK：Temurin 17.0.21.1（旧仓 toolchain 锁定 17）
- Adapter：`tools/legacy-adapter/CompatAdapterMain.kt`，fat jar，
  每例一个 JVM 进程，265 例约 2 分 11 秒
- 归一化规则：见 Adapter README（legacy-js JSON 字面量转换、
  选择器换行拆数组、legacy-json DTO 非 null 字段、http 固定形状）
- 判定：diff-runner 五状态口径；只跑旧版侧，下表为 `legacy.status`
  （合并状态因 modern 侧无 Adapter 不具意义）
- 原始结果：`legacy-baseline-2026-12-15.json`（265 条）

## 分类 × 状态

| 分类 | PASS | EXPECTED-DIFF | REGRESSION | UNVERIFIED | UNSUPPORTED | 合计 |
|---|---:|---:|---:|---:|---:|---:|
| css | 25 | 5 | 3 | 0 | 0 | 33 |
| xpath | 20 | 10 | 3 | 0 | 0 | 33 |
| jsonpath | 15 | 5 | 6 | 0 | 0 | 26 |
| regex | 10 | 4 | 19 | 0 | 0 | 33 |
| legacy-js | 37 | 22 | 4 | 0 | 0 | 63 |
| http | 0 | 15 | 18 | 0 | 0 | 33 |
| legacy-json | 0 | 0 | 0 | 8 | 0 | 8 |
| modern-js | 0 | 0 | 0 | 4 | 4 | 8 |
| txt | 0 | 0 | 0 | 4 | 0 | 4 |
| epub | 0 | 0 | 0 | 4 | 0 | 4 |
| pdf | 0 | 0 | 0 | 3 | 0 | 3 |
| cbz | 0 | 0 | 0 | 2 | 1 | 3 |
| migration | 0 | 0 | 0 | 6 | 0 | 6 |
| security | 0 | 0 | 0 | 0 | 8 | 8 |
| **合计** | **107** | **61** | **53** | **31** | **13** | **265** |

Adapter 层结果：ok 221 / error 8 / unsupported 36。error 分布：
`RuleExecutionException` 7（全部 http）、`HttpTimeoutException` 1
（http-017 合成超时）。

REGRESSION 在这里的含义是「required 用例的 expected 与旧版实际不符」，
即语料预期写错了旧版行为——基线的作用正是把它们找出来逐条裁定，
不是旧版「回归」了。

## 差异分类

114 条差异（REGRESSION 53 + EXPECTED-DIFF 61）逐条核对后分四类：

### (a) 真实语义差异（expected 需修正或标 allowed-difference）

- **regex 裸模式不提取（23 条）**：`第(\d+)章` 这类裸正则作为字段规则，
  旧版 `NodeValue.value()` 返回 null。旧版正则语义只有 `##` 净化替换
  与 `:` AllInOne 列表两种形态。regex-001/002/003/005/006/007/008/
  009/010/016/017/018/019/020/021/024/027/028/029/030/031/032 全中。
  这批用例的 expected 是按通用正则语义写的，与旧版无关，应改写为
  旧版形态或标 allowed-difference 并注明新版是否要支持裸正则。
  另 regex-014：`##\s+## ` 净化后旧版得 `甲乙`（替换串空格被裁），
  expected `甲 乙`。
- **空结果是 null 不是 []（约 12 条）**：css-011/022/026/033、
  xpath-011/022/023/027/028/033、jsonpath-013/018/023。旧版无匹配、
  缺失属性、空规则、非法选择器一律返回 null，不抛错、不返回空列表。
- **XPath 标量函数不支持（5 条）**：`count(//li)`、`string(//div)`、
  `normalize-space(//p)` 均返回 null（xpath-015/016/017/025/026）。
  旧版 XPath 后端只支持节点集提取。
- **JSONPath 结果字符串化（6 条）**：数值 `3`→`"3"`、对象→JSON 文本、
  混合数组 `[1,"二",true,null]`→`["1","二","true"]`（null 元素丢弃）、
  单元素过滤结果不包数组（jsonpath-008/012/015/016/022/025/026）。
  `value()` 的返回类型就是 String，这是旧版的根本形状。
- **legacy-js 异常被吞（4 条）**：未捕获异常、无限循环超时、深递归、
  未定义变量，`eval` 均返回 null 不抛错（legacy-js-016/055/056/057）。
  错误信息只进内部 lastError，不进返回值。
- **legacy-js 全局对象依赖书源上下文（6 条）**：无 source context 时
  `book.name`/`chapter.title` 为空串、`typeof source`/`typeof cookie`
  为 `undefined`（legacy-js-010/011/049/060/061/062）。Adapter 只注入
  bindings、不构造书源上下文，这是上下文形状差异，真实书源运行时
  这些对象由 RuleRunner 入口注入。
- **java.* 口径（5 条）**：`java.encodeURI("甲 书")` 空格编 `+` 不是
  `%20`（legacy-js-024）；`java.timeFormat(0)` 得 `1970-01-01 00:00`
  （UTC、无秒，legacy-js-037）；`java.toNumChapter('第一百二十三章')`
  得 `"第123章"` 不是数字 123（legacy-js-038）；
  `java.putVariable/getVariable`、`putMemory/getFromMemory` 无书源
  上下文时读回 null（legacy-js-041/042）。
- **http 非 2xx 抛错、无状态重试（4 条）**：404/500 抛
  `RuleExecutionException("上游返回 HTTP 404")`，500 后不重试
  （http-011/012/022/023）。IO 失败才重试一次（http-017 超时重试后
  仍抛 `HttpTimeoutException`）。
- **http 安全与上限真实生效（2 条）**：`127.0.0.1` 被内网校验拒绝
  （http-028，`拒绝访问内网或本机地址`）；5MB 响应超 2MiB 上限抛错
  （http-030）。重定向环在跳数上限抛错（http-027）。
- **java.ajax 失败返回错误串（2 条）**：离线时返回
  `"抓取失败：offline: …"` 而非空串（legacy-js-028/058）；
  `cookie.getKey` 无 Cookie 罐返回 null（legacy-js-030）。

### (b) 形状/归一化差异（值等价，形状不同）

- **http 子集 expected（约 25 条）**：Adapter 固定输出
  `{status,body,final_url,set_cookies}`，expected 只写子集
  （`{final_url}`、`{body}`、`{status,body}` 等），整对象比较判差异，
  但逐项核对值全部一致：重定向落地 URL（含相对重定向）、GBK/无声明
  解码、gzip 解压、Set-Cookie 捕获、查询编码 `key=%E7%94%B2+%E4%B9%A6`
  均与 expected 相符。http 类 0 PASS 是形状问题，不是行为问题；
  后续应把 http expected 改成固定全形状，或给 diff-runner 加子集比较。
- **legacy-js 归一化副作用（3 条）**：`java.hexEncodeToString("ab")`
  旧版返回字符串 `"6162"`，Adapter 归一化转成数字 6162
  （legacy-js-023/033）；`JSON.stringify({a:1})` 转成对象
  （legacy-js-018）。归一化规则的已知代价，README 已声明。
- **模式型 expected（4 条）**：`matches_regex`/`pattern`/`contains`/
  `value_length` 形状 diff-runner 不支持比较，实际值均符合模式
  （legacy-js-027/036/039、css-028）。
- **组合规则拼接形状（2 条）**：`h1@text&&.a@text` 旧版多值换行拼接，
  Adapter 拆成数组 `["书名","作者"]`，expected 写成连写字符串
  （css-024、xpath-024）。
- **css-015 `@html`**：旧版返回含外层标签的 outer HTML 并带换行，
  expected 是内层 `<p>甲</p>`。

### (c) Adapter 映射缺陷（已修并重跑）

- legacy-js 裸中文结果被 kotlinx 解析成 unquoted literal，输出非法
  JSON，首跑 35 条 AdapterProtocolError。已修归一化只接受
  数字/布尔/null/对象/数组，重跑清零。
- http 超时/重定向环描述符被旧版重试与逐跳逻辑耗尽，首跑误报 200。
  已修为错误与自重定向描述符不耗尽，http-017/027 现真实抛错。
- 仍存在的映射局限（未修，记录在案）：legacy-json `search` 无 page
  参数（legacy-json-006 页码恒 1）；content 下一页抓取时离线 fetcher
  对任意 URL 返回同一正文，导致正文重复拼接（legacy-json-005）；
  legacy-js 不构造书源上下文（见 (a) 全局对象条）。

### (d) 旧版报错

8 条 error 全部在 http 类，见上表分布；其余类别旧版一律以
null/空串吸收错误，不抛错——这本身是重要的兼容语义：新版若改成
抛错，书源规则的容错行为会整体变化。

## pending-verification 31 条裁定建议

- **legacy-json 8 条：5 条实际与 expected 完全一致**（001 搜索、
  002 发现、003 详情、004 目录、007 正文），相对 URL 按书源根补全、
  字段映射均如预期，建议升 `required`。3 条有差异：
  - 005 正文：旧版跟随 nextContentUrl 拼接下一页（离线注入同一正文
    导致重复），且 DTO 不暴露 nextContentUrl。建议改 expected 为
    拼接语义或标 allowed-difference，并注明 nextContentUrl 不外露。
  - 006 搜索 URL：空格编码为 `+` 不是 `%20`（真实差异）；页码
    Adapter 未传（映射局限）。建议 expected 改 `+` 后升 required，
    页码待 Adapter 补 page 通道再验。
  - 008 缺失字段：无 author/kind 的条目旧版省略字段（null）而非
    空串，无名条目被丢弃。建议 expected 按旧版形状修正后升 required。
- **其余 23 条**（modern-js 4、txt 4、epub 4、pdf 3、cbz 2、
  migration 6）：旧版无对应语义，Adapter 返回 unsupported，
  无法用旧版裁定。保持 pending-verification，等新版规范冻结后
  以新版 Adapter 裁定；不要因为旧版不支持就标 unsupported——
  它们是新版要实现的能力。

## http 类处理结论

真实路径重放成立：请求构造、逐跳重定向与内网校验、状态码判定、
gzip/字符集解码、大小上限、IO 重试全部是旧版代码在跑，只在发送层
注入合成响应（旧版自带 `httpSendOverride` 测试口）。33 条中行为
层面与 expected 相符的占绝大多数，0 PASS 纯粹是 expected 子集形状
与 Adapter 固定全形状的比较问题。真实差异只有非 2xx 抛错口径与
无状态重试两项（已在 (a) 列明）。

## 未覆盖类别

modern-js（8）、txt（4）、epub（4）、pdf（3）、cbz（3）、
migration（6）、security（8）共 36 条旧版无语义，Adapter 返回
unsupported。其中 security 的 must-block 是新版安全规范，旧版
http-028 已证明内网拦截在旧版真实存在，可作为新版 SSRF 规范的
下限参考，但逐跳/最终 IP 校验仍需新版自测。

## 下一步建议

1. 按 (a) 逐条修正 expected 或标 allowed-difference：regex 裸模式
   23 条是最大一簇，先决定新版是否支持裸正则提取，再决定改语料
   还是改规范。
2. http expected 改固定全形状（或 diff-runner 加子集比较），
   http 类立刻能出真实 PASS 率。
3. legacy-json 5 条升 required、3 条按上文裁定。
4. Adapter 补 page 通道与书源上下文构造，解锁 legacy-js 全局对象
   与搜索分页的真实验证。
