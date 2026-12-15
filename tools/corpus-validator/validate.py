#!/usr/bin/env python3
"""Validate LegadoQ-Compatibility test-case fixtures (stdlib only).

Usage: python3 tools/corpus-validator/validate.py [fixtures_dir]
Case files are JSON objects carrying case_id/category. Other JSON files
(e.g. rule-golden source/expected payloads) are counted as skipped.
Exit code 0 when no failures.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

CATEGORIES = {"legacy-json", "legacy-js", "modern-js", "css", "xpath",
              "jsonpath", "regex", "http", "txt", "epub", "pdf", "cbz",
              "migration", "security"}
REQUIRED = ["case_id", "category", "name", "input", "expected",
            "compatibility", "source"]
COMPAT = {"required", "allowed-diff", "unsupported"}
ASSERTIONS = {"strict", "ignore-whitespace", "structural"}
SOURCE_TYPES = {"synthetic", "anonymized", "licensed", "legacy-extract"}
ID_RE = re.compile(r"^[a-z0-9-]+-[0-9]{3,}$")


def validate_case(obj, path):
    errors = []
    for field in REQUIRED:
        if field not in obj:
            errors.append(f"{path}: missing required field {field}")
    cid = obj.get("case_id", "")
    if not isinstance(cid, str) or not ID_RE.match(cid):
        errors.append(f"{path}: invalid case_id {cid!r}")
    if obj.get("category") not in CATEGORIES:
        errors.append(f"{path}: invalid category {obj.get('category')!r}")
    if obj.get("compatibility") not in COMPAT:
        errors.append(f"{path}: invalid compatibility {obj.get('compatibility')!r}")
    if "assertion" in obj and obj["assertion"] not in ASSERTIONS:
        errors.append(f"{path}: invalid assertion {obj['assertion']!r}")
    for field in ("input", "expected"):
        if field in obj and not isinstance(obj[field], dict):
            errors.append(f"{path}: {field} must be an object")
    src = obj.get("source")
    if not isinstance(src, dict):
        errors.append(f"{path}: source must be an object")
    else:
        if src.get("type") not in SOURCE_TYPES:
            errors.append(f"{path}: invalid source.type {src.get('type')!r}")
        if not src.get("license"):
            errors.append(f"{path}: source.license missing")
    return errors


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("fixtures")
    if not root.is_dir():
        print(f"fixtures dir not found: {root}")
        return 2
    seen = {}
    counts = Counter()
    failures = []
    skipped = 0
    total_json = 0
    for path in sorted(root.rglob("*.json")):
        total_json += 1
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001 - report and continue
            failures.append(f"{path}: invalid JSON: {exc}")
            continue
        if not isinstance(obj, dict) or "case_id" not in obj:
            skipped += 1
            continue
        failures.extend(validate_case(obj, path))
        cid = obj.get("case_id")
        if cid in seen:
            failures.append(f"{path}: duplicate case_id {cid} (also {seen[cid]})")
        else:
            seen[cid] = path
        counts[obj.get("category", "?")] += 1
    print(f"json files: {total_json}, cases: {sum(counts.values())}, "
          f"skipped non-case: {skipped}")
    for cat in sorted(counts):
        print(f"  {cat}: {counts[cat]}")
    if failures:
        print(f"FAILURES: {len(failures)}")
        for failure in failures:
            print(" ", failure)
        return 1
    print("OK: 0 failures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
