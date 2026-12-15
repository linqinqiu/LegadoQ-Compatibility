#!/usr/bin/env python3
"""Run the same compatibility cases against legacy/modern adapters.

Adapter protocol (see README.md): the adapter is an external command that
reads ONE test-case JSON object on stdin and writes ONE JSON object on
stdout::

    {"status": "ok" | "unsupported" | "error",
     "output": <any JSON>, "error_type": <string|null>,
     "elapsed_ms": <number>}

A side with no adapter is reported UNVERIFIED. This tool never fabricates
a legacy or modern result: no adapter, no verdict.

Case-level status口径: PASS / EXPECTED-DIFF / UNSUPPORTED / REGRESSION /
UNVERIFIED. Exit code is 0 unless arguments or case loading fail;
REGRESSIONs are data in the report, not a tool failure (CI may gate on
the JSON). Use --fail-on-regression to exit 1 when any case regresses.
"""
import argparse
import json
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

STATUSES = ["PASS", "EXPECTED-DIFF", "UNSUPPORTED", "REGRESSION", "UNVERIFIED"]
# Worst-first priority when combining the two sides into one case status.
_PRIORITY = {"REGRESSION": 0, "UNVERIFIED": 1, "EXPECTED-DIFF": 2,
             "UNSUPPORTED": 3, "PASS": 4}
ALLOWED_DIFF = {"allowed-difference", "allowed-diff"}  # incl. deprecated alias


# ---------------------------------------------------------------- compare
def _norm_ws(value):
    if isinstance(value, str):
        return re.sub(r"\s+", " ", value).strip()
    if isinstance(value, list):
        return [_norm_ws(v) for v in value]
    if isinstance(value, dict):
        return {k: _norm_ws(v) for k, v in value.items()}
    return value


def _norm_structural(value):
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, list):
        return [_norm_structural(v) for v in value]
    if isinstance(value, dict):
        return {k: _norm_structural(v) for k, v in value.items()}
    return value


def compare(actual, expected, mode="structural"):
    """Compare adapter output with the case expectation.

    If expected is exactly {"value": X}, compare output.value (or the raw
    output when it is not an object carrying "value") against X; otherwise
    compare the whole objects. Modes: strict (exact, type-sensitive),
    ignore-whitespace (collapse whitespace runs in strings), structural
    (key order ignored, 1 == 1.0, strings trimmed).
    """
    if isinstance(expected, dict) and set(expected) == {"value"}:
        actual_cmp = actual.get("value") if isinstance(actual, dict) \
            and "value" in actual else actual
        expected_cmp = expected["value"]
    else:
        actual_cmp, expected_cmp = actual, expected
    if mode == "strict":
        return _strict_eq(actual_cmp, expected_cmp)
    if mode == "ignore-whitespace":
        return _norm_ws(actual_cmp) == _norm_ws(expected_cmp)
    if mode == "structural":
        return _norm_structural(actual_cmp) == _norm_structural(expected_cmp)
    raise ValueError(f"unknown compare mode: {mode}")


def _strict_eq(a, b):
    if type(a) is not type(b):
        # bool is a subclass of int; keep them distinct, int/float distinct.
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_strict_eq(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_strict_eq(x, y) for x, y in zip(a, b))
    return a == b


# ---------------------------------------------------------------- verdict
def judge(case, adapter_result, mode=None):
    """Return the status for one side of one case.

    adapter_result is None when no adapter was supplied for that side.
    """
    compat = case.get("compatibility")
    if adapter_result is None or compat == "pending-verification":
        return "UNVERIFIED"
    if compat == "unsupported" or adapter_result.get("status") == "unsupported":
        return "UNSUPPORTED"
    mode = mode or case.get("assertion") or "structural"
    expected_error = case.get("expected_error")
    if expected_error:
        matched = (adapter_result.get("status") == "error"
                   and adapter_result.get("error_type") == expected_error)
    elif adapter_result.get("status") == "error":
        matched = False
    elif adapter_result.get("status") == "ok":
        matched = compare(adapter_result.get("output"),
                          case.get("expected", {}), mode)
    else:
        matched = False
    if matched:
        return "PASS"
    if compat in ALLOWED_DIFF:
        return "EXPECTED-DIFF"
    return "REGRESSION"


def combine(legacy_status, modern_status):
    return min((legacy_status, modern_status), key=lambda s: _PRIORITY[s])


# ---------------------------------------------------------------- adapters
def run_adapter(cmd, case, timeout):
    """Run one adapter command for one case; return its result dict."""
    started = time.monotonic()
    try:
        proc = subprocess.run(shlex.split(cmd),
                              input=json.dumps(case, ensure_ascii=False),
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"status": "error", "output": None,
                "error_type": "AdapterTimeout",
                "elapsed_ms": round((time.monotonic() - started) * 1000, 3)}
    except OSError as exc:
        return {"status": "error", "output": None,
                "error_type": f"AdapterSpawnError: {exc}",
                "elapsed_ms": round((time.monotonic() - started) * 1000, 3)}
    elapsed = round((time.monotonic() - started) * 1000, 3)
    try:
        result = json.loads(proc.stdout)
        if not isinstance(result, dict) or "status" not in result:
            raise ValueError("adapter output is not a result object")
    except (ValueError, json.JSONDecodeError):
        return {"status": "error", "output": None,
                "error_type": "AdapterProtocolError",
                "stderr": proc.stderr[-500:], "elapsed_ms": elapsed}
    result.setdefault("output", None)
    result.setdefault("error_type", None)
    result.setdefault("elapsed_ms", elapsed)
    return result


def load_cases(cases_dir):
    cases = []
    for path in sorted(Path(cases_dir).rglob("*.json")):
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        if isinstance(obj, dict) and "case_id" in obj and "category" in obj:
            obj["_path"] = str(path)
            cases.append(obj)
    return cases


def run(cases, legacy_cmd=None, modern_cmd=None, compare_mode=None,
        timeout=30.0):
    results = []
    for case in cases:
        entry = {"case_id": case["case_id"], "category": case["category"],
                 "compatibility": case.get("compatibility")}
        statuses = {}
        for side, cmd in (("legacy", legacy_cmd), ("modern", modern_cmd)):
            if cmd is None:
                entry[side] = {"status": "UNVERIFIED", "elapsed_ms": None,
                               "error_type": None, "output": None,
                               "note": "no adapter supplied"}
                statuses[side] = "UNVERIFIED"
            else:
                res = run_adapter(cmd, {k: v for k, v in case.items()
                                        if not k.startswith("_")}, timeout)
                status = judge(case, res, compare_mode)
                entry[side] = {"status": status,
                               "adapter_status": res.get("status"),
                               "elapsed_ms": res.get("elapsed_ms"),
                               "error_type": res.get("error_type"),
                               "output": res.get("output")}
                statuses[side] = status
        entry["status"] = combine(statuses["legacy"], statuses["modern"])
        results.append(entry)
    summary = {s: sum(1 for r in results if r["status"] == s)
               for s in STATUSES}
    return {"tool": "diff-runner", "cases_total": len(results),
            "legacy_adapter": legacy_cmd, "modern_adapter": modern_cmd,
            "compare_mode": compare_mode or "per-case assertion",
            "summary": summary, "results": results}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", required=True, help="fixtures directory")
    parser.add_argument("--legacy-cmd", default=None)
    parser.add_argument("--modern-cmd", default=None)
    parser.add_argument("--compare", default=None,
                        choices=["strict", "ignore-whitespace", "structural"],
                        help="override per-case assertion mode")
    parser.add_argument("--timeout", type=float, default=30.0,
                        help="per-case adapter timeout in seconds")
    parser.add_argument("--out", default=None, help="write results JSON here")
    parser.add_argument("--fail-on-regression", action="store_true")
    args = parser.parse_args(argv)
    if not Path(args.cases).is_dir():
        print(f"cases dir not found: {args.cases}", file=sys.stderr)
        return 2
    report = run(load_cases(args.cases), args.legacy_cmd, args.modern_cmd,
                 args.compare, args.timeout)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(f"cases: {report['cases_total']}")
    for status in STATUSES:
        print(f"  {status}: {report['summary'][status]}")
    if args.out:
        print(f"results written to {args.out}")
    if args.fail_on_regression and report["summary"]["REGRESSION"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
