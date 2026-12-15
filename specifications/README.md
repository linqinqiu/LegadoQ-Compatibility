# Specifications 索引

本目录按领域拆分兼容性规范。Legacy JS 与 Modern JS 分别定义，
不混为一套运行环境；任何规范都不预设 LegadoQ-Next 的 JS Runtime
路线，不把 Rhino/Boa/QuickJS 等引擎的特定行为定义为通用标准。

| 领域 | 文档 | category | 用例目录 |
|---|---|---|---|
| Legacy JSON 书源 | legacy-json/ | legacy-json | fixtures/legacy-json/ |
| Legacy JavaScript | legacy-js/ | legacy-js | fixtures/legacy-js/ |
| Modern JavaScript | modern-js/ | modern-js | fixtures/modern-js/ |
| CSS Selector | css/ | css | fixtures/selectors/css-*.json |
| XPath | xpath/ | xpath | fixtures/selectors/xpath-*.json |
| JSONPath | jsonpath/ | jsonpath | fixtures/selectors/jsonpath-*.json |
| Regex | regex/ | regex | fixtures/selectors/regex-*.json |
| HTTP | http/ | http | fixtures/http/ |
| 阅读器 | reader/ | txt/epub/pdf/cbz | fixtures/txt/ 等 |
| 数据迁移 | migration/ | migration | fixtures/migration/ |
| 安全 | security/ | security | fixtures/security/ |

另有既有文件 `legacy-compatibility.md`：旧版兼容语义的既有整理，
GPL-3.0（见 ../NOTICE.md），本次第一阶段未改动。各领域规范与它
冲突时，以旧版参考实测为准并回写修正，不静默覆盖。

每份规范统一结构：范围与覆盖清单、已确认行为、待验证行为
（pending-verification）、断言方式、安全与边界注意。
「已确认」只收有依据的结论；其余一律进待验证清单。
