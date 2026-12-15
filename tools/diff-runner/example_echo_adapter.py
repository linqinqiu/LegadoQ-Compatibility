#!/usr/bin/env python3
"""SELF-CHECK ONLY -- this is NOT a legacy or modern implementation.

Echo adapter for exercising diff-runner plumbing: it reads one case on
stdin and returns the case's own expected value (or its expected_error)
as if an implementation had produced it. A PASS through this adapter
proves only that diff-runner's comparison/judging works; it says nothing
about LegadoQ or LegadoQ-Next behaviour. Never cite echo results as
compatibility evidence.
"""
import json
import sys
import time


def main():
    started = time.monotonic()
    case = json.load(sys.stdin)
    if case.get("expected_error"):
        result = {"status": "error", "output": None,
                  "error_type": case["expected_error"]}
    else:
        result = {"status": "ok", "output": case.get("expected", {}),
                  "error_type": None}
    result["elapsed_ms"] = round((time.monotonic() - started) * 1000, 3)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
