# LegadoQ-Compatibility

LegadoQ 新旧双线的**独立兼容性规范、测试语料、回归测试与迁移标准仓库**。
它不是存放 JSON 文件的目录，而是整个项目的兼容性验证基础设施：
旧版 LegadoQ 与新版 LegadoQ-Next 必须能运行同一套兼容性测试，
并以本仓的预期为准绳判断是否兼容。

## 三仓关系

| 仓库 | 角色 |
|---|---|
| LegadoQ | 现有旧版，继续维护演进；是 legacy 行为的参考实现 |
| LegadoQ-Next | 从零重写的新版；不得用自己生成的预期证明自己正确 |
| LegadoQ-Compatibility（本仓） | 独立于具体实现的测试标准：规范、语料、工具、报告 |

## 核心原则

1. 测试标准独立于具体实现；不把某个 JS 引擎（Rhino/Boa/QuickJS 等）的
   特定行为直接定义成通用兼容标准，本仓不预设 Next 的 JS Runtime 路线。
2. 每个测试用例有明确输入与预期输出（或预期错误）。
3. 每个样本记录来源、许可证与版本（`source` 五字段，见 Schema）。
4. 旧版与新版运行同一套测试（diff-runner 双 Adapter）。
5. 禁止 Next 自生成 expected 再自证正确；预期须独立产生。
6. 允许记录合理的新旧差异（`allowed-difference`），不盲目复制旧版 Bug。
7. 安全性高于危险的历史兼容行为（如 SSRF、路径穿越必须拦截）。
8. 语料必须合法：不复制未授权书源，不含真实账号/Cookie/Token/阅读记录。
9. Legacy JS 与 Modern JS 分别定义规范，不混为一套运行环境。
10. 不确定的行为标 `pending-verification`，不编造旧版行为；
    没有真实旧版执行结果时不伪造旧版测试结果。

## 状态口径

测试结果统一为：`PASS` / `EXPECTED-DIFF` / `UNSUPPORTED` /
`REGRESSION` / `UNVERIFIED`。用例的兼容性等级为：`required` /
`allowed-difference` / `unsupported` / `pending-verification`
（历史别名 `allowed-diff` 已弃用，validator 报 warning，待逐条迁移）。
`pending-verification` 用例与无 Adapter 的一侧一律记 `UNVERIFIED`。

## 目录

- `specifications/` — 11 个领域规范（legacy-json、legacy-js、modern-js、
  css、xpath、jsonpath、regex、http、reader、migration、security），
  另有既有的 `legacy-compatibility.md`（GPL-3.0，见 NOTICE.md）。
- `schemas/` — `test-case.schema.json`（统一用例格式）、
  `source.schema.json`（书源结构）、`migration.schema.json`（迁移清单）。
- `fixtures/` — 可执行合成用例与 rule-golden；`corpus/` 放较大样本
  （synthetic / anonymized / licensed），与 fixtures 不混放。
- `expected/`、`migrations/`、`security/`、`benchmarks/`、`reports/` —
  预期快照、迁移样本、安全样本、性能基线与报告的预留/归档目录。
- `tools/` — corpus-validator、diff-runner、report-generator 与单测。
- `.github/workflows/compatibility.yml` — CI：校验语料、跑单测、
  diff-runner 自检、生成并上传报告。

## 当前计数与长期目标

目标数量是长期建设目标，不是凑数指标：第一阶段每域少量高质量样本，
禁止生成没有明确预期结果的无效样本。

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

## 如何运行三工具

```bash
# 1) 校验语料（Schema 必填、重复 ID、来源/许可证）
python3 tools/corpus-validator/validate.py fixtures
python3 tools/corpus-validator/validate.py fixtures --json > validator.json

# 2) 双版本差分运行（无 Adapter 时全部 UNVERIFIED，不伪造结果）
python3 tools/diff-runner/diff_runner.py --cases fixtures --out results.json
python3 tools/diff-runner/diff_runner.py --cases fixtures \
  --legacy-cmd "<旧版 Adapter 命令>" --modern-cmd "<新版 Adapter 命令>" \
  --out results.json

# 3) 生成 Markdown 报告
python3 tools/report-generator/report_generator.py results.json \
  --validator validator.json --out reports/compatibility/report.md

# 工具单测
python3 -m unittest discover -s tools/tests -v
```

Adapter 协议见 `tools/diff-runner/README.md`。`example_echo_adapter.py`
仅供管线自检（回显 expected），不是任何实现，其 PASS 不是兼容证据。

## 许可证

见 [LICENSE](LICENSE) 与 NOTICE.md：`fixtures/rule-golden/` 与
`specifications/legacy-compatibility.md` 为 GPL-3.0；逐条合成用例按其
`source.license`（CC0-1.0）；规范与工具的仓级许可证待仓主决定。
