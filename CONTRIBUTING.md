# 语料贡献规则

定位：书源兼容性标准库 + 可重复执行的测试语料库。语料是资产：每条有
永久 ID、来源、许可证、版本、预期行为。

## 八类语料

Legacy JSON / Legacy JS / 规则解析器（CSS/XPath/JSONPath/Regex）/
HTTP 网络 / Modern JS / 阅读器格式 / 数据迁移 / 安全异常。
来源构成：合成样本为主，授权或自有真实样本脱敏后少量，历史回归样本防复发。

## 铁律

- 不默认 GitHub 公开书源可复制；上游 GPL 仓只借语义自写 fixture，
  不复制原文；无 LICENSE 来源不复制。
- 不收录真实书源集合、作品内容、用户隐私（Cookie/Token/阅读记录必须脱敏，
  且脱敏后仍须有授权依据）。合成样本用 `*.example` 域名与合成文本。
- 预期结果独立于实现：不由被测解析器/Next 自生成 expected。
  expected 的产生方式写进 `notes` 或 `legacy_reference`，可追溯。
- 每条用例符合 `schemas/test-case.schema.json`；状态口径
  PASS / EXPECTED-DIFF / UNSUPPORTED / REGRESSION / UNVERIFIED。
- fixtures 放小型可执行样本，corpus 放较大真实样本，不混放。
- 安全性高于危险的历史兼容行为：旧版若放行 SSRF/路径穿越等危险行为，
  新标准仍要求拦截，差异记在 notes，不复制危险行为。

## 用例格式

必填字段：`case_id / category / name / input / context / expected /
expected_error / compatibility / source / version / notes`。

- `case_id`：`^[a-z0-9-]+-[0-9]{3,}$`，全局唯一、永久不变；
  改语义应新增 ID 并在 notes 标注取代关系，不复用旧 ID。
- `input` / `context` / `expected` 为对象；`expected` 形如
  `{"value": ...}` 时 diff-runner 比较 `output.value`，
  `expected_error` 非空时 `expected` 可为 `{}`。
- `assertion`：`strict` / `ignore-whitespace` / `structural`。
- `compatibility`：`required`（必须一致）/ `allowed-difference`
  （允许合理差异，notes 写明理由）/ `unsupported`（明确不支持）/
  `pending-verification`（预期未经旧版参考验证）。
  历史别名 `allowed-diff` 已弃用，新用例不得使用；编辑旧用例时顺手迁移。
- 阅读器类用例用合成结构描述（文件清单/元数据/文本样本），不提交
  来源不明的二进制文件。

## 来源与许可证（每条必填）

`source` 五字段：`type`（synthetic / anonymized / licensed /
legacy-extract）、`origin`（出处；合成样本写批次）、`license`、
`collected_at`（YYYY-MM-DD）、`permission`（授权依据）。
缺任一字段 validator 直接失败。合成语料逐条标 CC0-1.0；
legacy-extract 必须注明上游与许可证（如 rule-golden 为 GPL-3.0，
见 NOTICE.md）。

## pending-verification 用法

- 未经旧版实测/文档核验的行为，一律标 `pending-verification`，
  并在 `notes` 写清待验证点（验证什么、如何验证）。
- pending 用例在 diff-runner 中恒记 UNVERIFIED：实现输出与预期一致
  也不能反证预期正确。
- 完成旧版参考验证后，改为 required / allowed-difference，
  并在 `legacy_reference` 记录验证出处（版本、日期、方法）。

## 提交前校验

```bash
python3 tools/corpus-validator/validate.py fixtures
python3 -m unittest discover -s tools/tests -v
python3 tools/diff-runner/diff_runner.py --cases fixtures --out /tmp/results.json
```

三条都通过再提交；CI 会重复同样检查并上传报告。
不要为了达到目标数量生成没有明确预期结果的样本。
