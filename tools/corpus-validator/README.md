# corpus-validator

校验 `fixtures/` 下全部兼容性用例（Python 3 标准库，无第三方依赖）。

```bash
python3 tools/corpus-validator/validate.py fixtures
python3 tools/corpus-validator/validate.py fixtures --json > validator.json
```

检查项：

- 必填字段：`case_id / category / name / input / context / expected /
  expected_error / compatibility / source / version / notes`（见
  `schemas/test-case.schema.json`）；
- `case_id` 格式 `^[a-z0-9-]+-[0-9]{3,}$` 且全局唯一；
- `category` / `compatibility` / `assertion` 枚举。`compatibility` 现行值：
  `required / allowed-difference / unsupported / pending-verification`；
  历史别名 `allowed-diff` 仍接受，但计为 warning（不失败），编辑该用例时
  应迁移为 `allowed-difference`；
- `source` 五字段齐全：`type / origin / license / collected_at（YYYY-MM-DD）
  / permission`，`type` ∈ synthetic / anonymized / licensed / legacy-extract；
- `input / context / expected` 必须是对象；`expected` 必须存在，仅当
  `expected_error` 非空时才允许为空对象；
- 无 `case_id` 的 JSON（如 `fixtures/rule-golden/` 的书源/预期载荷）计为
  skipped，不判失败。

输出按 category 与 compatibility 计数、warning 数与逐条失败原因；
`--json` 输出机器可读报告（供 report-generator 与 CI 消费）。
退出码：0 无失败；1 有校验失败；2 fixtures 目录不存在。
