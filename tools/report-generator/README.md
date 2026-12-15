# report-generator

把 diff-runner 的 `results.json`（及可选的 validator `--json` 报告）
生成 Markdown 兼容性报告：按类别统计五种状态
（PASS / EXPECTED-DIFF / UNSUPPORTED / REGRESSION / UNVERIFIED）与通过率、
新旧差异与回归清单、UNVERIFIED / UNSUPPORTED 清单、语料计数与长期目标对照。

```bash
python3 tools/corpus-validator/validate.py fixtures --json > validator.json
python3 tools/diff-runner/diff_runner.py --cases fixtures --out results.json
python3 tools/report-generator/report_generator.py results.json \
  --validator validator.json --out reports/compatibility/report.md
```

通过率分母为已判定用例（总数减 UNVERIFIED）；全未验证时显示
`n/a (unverified)`，不把未验证包装成通过。报告头会如实写明两侧
Adapter 是什么；无 Adapter 时写 `none (UNVERIFIED)`。
