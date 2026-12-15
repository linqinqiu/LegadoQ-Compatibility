# Changelog

## 2026-12-15 — 旧版差分 Adapter 与真实基线

- 新增 `tools/legacy-adapter/`：旧版 LegadoQ（main bc510e1）差分
  Adapter 源码、README（协议/归一化规则/构建步骤/GPL 说明）与
  setup.sh。覆盖 legacy-js/css/xpath/jsonpath/regex/legacy-json/http，
  其余类别旧版无语义返回 unsupported；http 走旧版真实 fetch 路径，
  发送层注入合成响应。
- 新增真实基线报告 `reports/compatibility/legacy-baseline-2026-12-15.md`
  与原始结果 JSON：265 条，PASS 107 / EXPECTED-DIFF 61 /
  REGRESSION 53 / UNVERIFIED 31 / UNSUPPORTED 13。REGRESSION 多为
  语料 expected 写错旧版行为（regex 裸模式不提取、空结果 null、
  XPath 标量函数不支持等），报告逐类给出裁定建议；
  legacy-json 8 条 pending 中 5 条实测与 expected 一致。

## 2026-12-15 — 第一阶段：规范、用例与工具补齐

- 新增根文件：重写 README（定位/原则/三仓关系/计数/工具用法）、
  扩充 CONTRIBUTING（用例格式、来源铁律、pending-verification 用法）、
  新增 LICENSE（多许可证索引，仓级许可证待仓主决定）与本 CHANGELOG。
- 新增 `specifications/` 11 个领域规范与索引：legacy-json、legacy-js、
  modern-js、css、xpath、jsonpath、regex、http、reader、migration、
  security；每份区分已确认行为与待验证行为。
- Schema：`test-case.schema.json` 格式化重写（新增
  pending-verification、source 五字段必填、context/expected_error/
  version/notes 必填，保留 allowed-diff 弃用别名）；新增
  `source.schema.json` 与 `migration.schema.json`。
- 旧 221 条用例（第一批 131 + 第二批边界语料 90，提交 65068fa）机械回填 context/expected_error/notes 与 source
  origin/collected_at/permission，未改动 input/expected/compatibility。
- 新增 44 条首批合成用例：legacy-json 8、modern-js 8、txt 4、epub 4、
  pdf 3、cbz 3、migration 6、security 8（合计 265 条 Schema 用例）。
  未实测的 legacy 行为标 pending-verification；安全 must-block 标 required。
- 工具：corpus-validator 升级（新字段/枚举/别名 warning/--json）；
  新增 diff-runner（双 Adapter 协议、无 Adapter 记 UNVERIFIED、
  三种比较模式、echo 自检 Adapter）与 report-generator；
  新增工具单测 `tools/tests/test_tools.py`。
- 新增 CI `.github/workflows/compatibility.yml` 与初始兼容性报告
  `reports/compatibility/initial-report-2026-12-15.md`
  （无 Adapter、全部 UNVERIFIED 的基线，非通过证据）。

## 2026-12-15 — 此前提交里程碑（据仓内已有成果记录）

- 仓库建立与目录骨架（八类目录 .gitkeep）。
- 131 条第一批合成 Schema 用例（css 21 / xpath 21 / jsonpath 16 /
  regex 21 / legacy-js 31 / http 21，required 103 / allowed-diff 28）
  与 corpus-validator 初版、单行压缩版 test-case Schema。
- `fixtures/rule-golden/` 15 组旧仓抽取语料与 NOTICE.md
  （rule-golden 与 specifications/legacy-compatibility.md 为 GPL-3.0）。
- CONTRIBUTING 初版与 fixtures 计数说明。
- 第二批边界语料 90 条（css 12 / xpath 12 / jsonpath 10 / regex 12 /
  legacy-js 32 / http 12，提交 65068fa）与覆盖率报告
  `reports/coverage-2026-12-15.md`；约 60 条未验证行为标 allowed-diff。

