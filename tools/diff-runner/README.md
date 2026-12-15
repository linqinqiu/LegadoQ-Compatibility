# diff-runner

把同一套用例分别交给旧版（LegadoQ）与新版（LegadoQ-Next）的 Adapter，
比较输出、错误类型与执行时间。旧版与新版必须跑同一套输入；本工具不
生成 expected，也不在没有 Adapter 时伪造任何一侧结果——无 Adapter 的
一侧一律记 `UNVERIFIED`。

## Adapter 协议

Adapter 是任意外部命令：从 stdin 读入**单个**用例 JSON，向 stdout 输出
**单个** JSON 对象：

```json
{"status": "ok", "output": {"value": ["正文一"]}, "error_type": null, "elapsed_ms": 3.2}
```

- `status`：`ok`（正常产出）/ `unsupported`（该版本不支持此功能）/
  `error`（执行报错）；
- `output`：实现产出。`expected` 形如 `{"value": ...}` 时比较
  `output.value` 与 `expected.value`，否则结构比较整个对象；
- `error_type`：报错时的错误类型名；用例 `expected_error` 非空时与之比较；
- `elapsed_ms`：可选，缺省由 diff-runner 实测墙钟时间。

Adapter 进程超时（`--timeout`，默认 30 秒/例）记 `AdapterTimeout`；
stdout 不是合法结果对象记 `AdapterProtocolError`。两者都按报错参与判定，
不会被吞掉。

## 用法

```bash
# 无 Adapter：全部 UNVERIFIED（初始基线，不得解读为通过）
python3 tools/diff-runner/diff_runner.py --cases fixtures --out results.json

# 接入真实 Adapter 后
python3 tools/diff-runner/diff_runner.py --cases fixtures \
  --legacy-cmd "python3 path/to/legacy_adapter.py" \
  --modern-cmd "python3 path/to/modern_adapter.py" \
  --timeout 10 --out results.json

# 自检（echo adapter 只回显 expected，不是任何实现，见其文件头警告）
python3 tools/diff-runner/diff_runner.py --cases fixtures \
  --legacy-cmd "python3 tools/diff-runner/example_echo_adapter.py" \
  --modern-cmd "python3 tools/diff-runner/example_echo_adapter.py" \
  --out echo-results.json
```

`--compare strict|ignore-whitespace|structural` 覆盖全部用例的比较模式；
缺省按每例的 `assertion` 字段。`--fail-on-regression` 时存在 REGRESSION
则退出码为 1，否则退出码 0（结果是数据，由 CI/报告决定是否拦截）。

## 判定口径（每侧独立判定，再取较差者为用例状态）

| 状态 | 条件 |
|---|---|
| PASS | 输出与 expected 一致，或 error_type 与 expected_error 一致 |
| EXPECTED-DIFF | compatibility=allowed-difference（含历史别名 allowed-diff）且不一致 |
| UNSUPPORTED | Adapter 报 unsupported，或 compatibility=unsupported |
| REGRESSION | compatibility=required 且不一致或报错 |
| UNVERIFIED | 无 Adapter，或 compatibility=pending-verification |

`pending-verification` 用例即使 Adapter 输出与 expected 一致也记
UNVERIFIED：预期本身尚未经旧版参考验证，不能用实现输出反证预期。

## 参考适配器（runner.py）

`runner.py` 是内置参考适配器基线：CSS/XPath/JSONPath/Regex/HTTP mock/
Legacy JS（Node vm + 宿主 mock）子集实现，跑全部语料出
`reports/diff-2026-12-15.md/.json` 五级状态报告。它不等于旧版 legadoQ
实测；旧版/新版真实 Adapter 按上文协议接入后，用 diff_runner.py 跑同一
语料，口径一致。pending-verification 与 notes 标 UNVERIFIED 的用例单列
UNVERIFIED，不计入通过率。
