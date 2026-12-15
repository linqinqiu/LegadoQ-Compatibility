# Legacy JSON 书源 规范

- category：`legacy-json`
- 用例目录：`fixtures/legacy-json/`
- 用例格式：`schemas/test-case.schema.json`；贡献规则见 `../../CONTRIBUTING.md`

## 范围与覆盖清单

旧版 JSON 书源的端到端语义，覆盖：搜索书籍、发现书籍、书籍详情、
目录获取、正文获取；CSS/XPath/JSONPath/正则规则在书源字段中的组合；
变量与模板（searchUrl 等 URL 模板、规则内变量）；多规则组合
（提取后清洗/替换/拼接）；缺失字段、空值与历史格式兼容。
书源结构形状见 `schemas/source.schema.json`；选择器本身的语义见
css/xpath/jsonpath/regex 各规范，脚本字段（jsLib、@js: 等）见 legacy-js。

## 已确认行为

- 书源以 JSON 对象表达，`bookSourceName` 与 `bookSourceUrl` 为核心
  标识字段（结构形状已固定在 source.schema.json；唯一键规则待验证）。
- 五个阶段（搜索/发现/详情/目录/正文）各有对应规则对象
  （ruleSearch/ruleExplore/ruleBookInfo/ruleToc/ruleContent）。
- 本仓首批 8 条用例固定了各阶段的输入/输出形状，均为合成样本。

## 待验证行为（pending-verification）

以下行为尚未经旧版参考（实测或一手文档）核验。在核验完成前，相关用例
标 `pending-verification`，notes 写清待验证点；不得把推测写成旧版事实，
也不得用新版实现输出反证预期。核验后在用例 `legacy_reference` 记录
版本、日期与方法，并改判 required / allowed-difference。

- 相对 URL 补全基准（页面 URL vs bookSourceUrl）与各字段映射细节；
- searchUrl/exploreUrl 模板变量集合（{{key}}/{{page}} 等）、URL 编码
  方式（%20 vs +、保留字符处理）与请求选项后缀语法；
- exploreUrl 是 URL 模板还是分类清单、分类变量是否存在；
- 多段正文拼接分隔符、下一页/多页合并与去重；
- 缺失字段是空串/null/丢弃条目，历史字段（旧字段名、字符串化 JSON
  header 等）的容忍范围；
- 规则组合语法（##正则##替换##、||备选、&&拼接等）的确切语义与顺序。

## 断言方式

端到端断言结构化结果（书目列表、详情对象、章节列表、正文对象），
assertion 以 structural 为主；正文拼接类可用 ignore-whitespace 对照
但须同时保留 strict/structural 用例防空白语义漂移。输入必须自带合成
response，不依赖真实站点。

## 安全与边界注意

书源是不可信输入：URL 模板与规则不得绕过 security 规范的 SSRF/
Cookie 隔离；header/jsLib 中的凭据不得写入语料。真实书源集合不入库，
只用合成书源（*.example 域名）。
