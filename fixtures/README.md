# Fixtures 计数（2026-12-15 第一批合成语料后）

| 分类 | 目录 | 条数（含打样） | 来源 |
|---|---|---|---|
| CSS Selector | selectors/css-*.json | 21 | 合成 CC0 |
| XPath | selectors/xpath-*.json | 21 | 合成 CC0 |
| JSONPath | selectors/jsonpath-*.json | 16 | 合成 CC0 |
| Regex | selectors/regex-*.json | 21 | 合成 CC0 |
| Legacy JS | legacy-js/ | 31 | 合成 CC0，宿主语义存疑项标 allowed-diff |
| HTTP | http/ | 21 | 合成 CC0 |
| rule-golden | rule-golden/ | 15 组 | 旧仓抽取，GPL-3.0，见 NOTICE.md |

校验：`python3 tools/corpus-validator/validate.py fixtures`
