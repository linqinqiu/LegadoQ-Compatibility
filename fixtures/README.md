# Fixtures 计数（2026-12-15 第一阶段后）

| 分类 | 目录 | 当前 | 长期目标 |
|---|---|---:|---:|
| Legacy JSON | fixtures/legacy-json/ | 8 | 100 |
| Legacy JS | fixtures/legacy-js/ | 63 | 80 |
| Modern JS | fixtures/modern-js/ | 8 | 50 |
| CSS | fixtures/selectors/css-*.json | 33 | 50 |
| XPath | fixtures/selectors/xpath-*.json | 33 | 50 |
| JSONPath | fixtures/selectors/jsonpath-*.json | 26 | 30 |
| Regex | fixtures/selectors/regex-*.json | 33 | 50 |
| HTTP | fixtures/http/ | 33 | 50 |
| TXT | fixtures/txt/ | 4 | 20 |
| EPUB | fixtures/epub/ | 4 | 20 |
| PDF | fixtures/pdf/ | 3 | 15 |
| CBZ | fixtures/cbz/ | 3 | 10 |
| 数据迁移 | fixtures/migration/ | 6 | 20 |
| 安全 | fixtures/security/ | 8 | 30 |
| **合计（Schema 用例）** | | **265** | **575** |
| rule-golden | fixtures/rule-golden/ | 15 组 | — |

- 第一批 131 条与第二批边界语料 90 条（css/xpath/jsonpath/regex/
  legacy-js/http）已回填 context/expected_error/notes 与 source
  五字段，input/expected/compatibility 原值未改；其中 92 条
  `allowed-diff` 为弃用别名，
  validator 报 warning，待逐条迁移为 `allowed-difference`。
- 第一阶段新增 44 条：legacy-json/modern-js/txt/epub/pdf/cbz/
  migration/security。未实测 legacy 行为标 pending-verification
  （共 31 条）；security must-block 标 required。
- 合成用例逐条 CC0-1.0，域名均为 `*.example`，无真实书源/隐私。
- rule-golden 15 组为旧仓抽取，GPL-3.0，见 ../NOTICE.md；
  其 JSON 无 case_id，validator 计为 skipped。
- 目标数量为长期目标，禁止为凑数生成无明确预期的样本。

校验：`python3 tools/corpus-validator/validate.py fixtures`
