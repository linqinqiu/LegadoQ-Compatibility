# XPath 1.0 规范

- category：`xpath`
- 用例目录：`fixtures/selectors/xpath-*.json`
- 用例格式：`schemas/test-case.schema.json`；贡献规则见 `../../CONTRIBUTING.md`

## 范围与覆盖清单

XPath 1.0 规则：路径步、谓词、轴、函数（text()/string()/contains() 等）、命名空间处理、节点集转文本/属性、空结果与畸形 HTML 的容错解析。

与其它规则的组合（多规则串联、文本替换）在此规范与 legacy-json 规范共同约束：选择器语义归本规范，组合顺序归 legacy-json。

## 已确认行为

- 首批 xpath 用例已固定基本提取形状（合成 HTML/JSON/文本输入、结构化 expected），均为 CC0 合成样本。
- 空结果必须有明确表示（空列表/空串），不得抛未分类异常——具体口径见待验证清单。

## 待验证行为（pending-verification）

以下行为尚未经旧版参考（实测或一手文档）核验。在核验完成前，相关用例
标 `pending-verification`，notes 写清待验证点；不得把推测写成旧版事实，
也不得用新版实现输出反证预期。核验后在用例 `legacy_reference` 记录
版本、日期与方法，并改判 required / allowed-difference。

- 默认命名空间与 HTML 解析器对 DOM 的修正（自动补标签等）如何影响路径、XPath 2.0+ 函数是否被误支持；
- 结果文本的空白处理（trim、内部空白折叠、实体解码）；
- 多结果的顺序与去重；单值规则命中多节点时取首个还是拼接；
- 畸形输入（HTML/XML/JSON 不闭合、编码错误）的容错边界。

## 断言方式

输入为合成文档 + 规则字符串，expected.value 为提取结果列表或单值；assertion 以 structural 为主，空白敏感用例用 strict 固定。

## 安全与边界注意

规则与文档均为不可信输入：正则须防灾难性回溯（超时/步数上限），解析器须限制文档大小与嵌套深度，见 security 规范。
