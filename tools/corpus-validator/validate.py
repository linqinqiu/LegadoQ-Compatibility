#!/usr/bin/env python3
"""Validate LegadoQ-Compatibility test-case fixtures (stdlib only).

Usage:
    python3 tools/corpus-validator/validate.py [fixtures_dir] [--json]

Case files are JSON objects carrying case_id/category. Other JSON files
(e.g. rule-golden source/expected payloads) are counted as skipped, not
failed. Exit code 0 when no failures, 1 on validation failures, 2 when
the fixtures directory does not exist. Warnings (e.g. the deprecated
``allowed-diff`` alias) never fail the run.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

CATEGORIES = {"legacy-json", "legacy-js", "modern-js", "css", "xpath",
              "jsonpath", "regex", "http", "txt", "epub", "pdf", "cbz",
              "migration", "security"}
REQUIRED = ["case_id", "category", "name", "input", "context", "expected",
            "expected_error", "compatibility", "source", "version", "notes"]
COMPAT = {"required", "allowed-difference", "unsupported",
          "pending-verification"}
COMPAT_ALIASES = {"allowed-diff": "allowed-difference"}  # deprecated alias
ASSERTIONS = {"strict", "ignore-whitespace", "structural"}
SOURCE_TYPES = {"synthetic", "anonymized", "licensed", "legacy-extract"}
SOURCE_REQUIRED = ["type", "origin", "license", "collected_at", "permission"]
ID_RE = re.compile(r"^[a-z0-9-]+-[0-9]{3,}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_case(obj, path):
    """Return (errors, warnings) for one parsed case object."""
    errors, warnings = [], []
    for field in REQUIRED:
        if field not in obj:
            errors.append(f"{path}: missing required field {field}")
    cid = obj.get("case_id", "")
    if not isinstance(cid, str) or not ID_RE.match(cid):
        errors.append(f"{path}: invalid case_id {cid!r}")
    if obj.get("category") not in CATEGORIES:
        errors.append(f"{path}: invalid category {obj.get('category')!r}")
    compat = obj.get("compatibility")
    if compat in COMPAT_ALIASES:
        warnings.append(
            f"{path}: compatibility {compat!r} is a deprecated alias for "
            f"{COMPAT_ALIASES[compat]!r}; migrate when the case is next edited")
    elif compat not in COMPAT:
        errors.append(f"{path}: invalid compatibility {compat!r}")
    if "assertion" in obj and obj["assertion"] not in ASSERTIONS:
        errors.append(f"{path}: invalid assertion {obj['assertion']!r}")
    for field in ("input", "context", "expected"):
        if field in obj and not isinstance(obj[field], dict):
            errors.append(f"{path}: {field} must be an object")
    if "expected" in obj and isinstance(obj["expected"], dict):
        # expected must exist; it may be {} only when an error is expected.
        if not obj["expected"] and not obj.get("expected_error"):
            errors.append(f"{path}: expected is empty and expected_error "
                          "is not set; every case needs an expectation")
    ee = obj.get("expected_error")
    if ee is not None and not isinstance(ee, str):
        errors.append(f"{path}: expected_error must be a string or null")
    if "notes" in obj and not isinstance(obj["notes"], str):
        errors.append(f"{path}: notes must be a string")
    if "version" in obj and not isinstance(obj["version"], str):
        errors.append(f"{path}: version must be a string")
    src = obj.get("source")
    if not isinstance(src, dict):
        errors.append(f"{path}: source must be an object")
    else:
        for field in SOURCE_REQUIRED:
            if not src.get(field):
                errors.append(f"{path}: source.{field} missing or empty")
        if src.get("type") not in SOURCE_TYPES:
            errors.append(f"{path}: invalid source.type {src.get('type')!r}")
        ca = src.get("collected_at")
        if ca and not DATE_RE.match(str(ca)):
            errors.append(f"{path}: source.collected_at {ca!r} is not YYYY-MM-DD")
    return errors, warnings


def validate_tree(root):
    """Validate every case under root; return a report dict."""
    seen = {}
    counts, compat_counts = Counter(), Counter()
    failures, warnings = [], []
    skipped = total_json = 0
    for path in sorted(Path(root).rglob("*.json")):
        total_json += 1
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001 - report and continue
            failures.append(f"{path}: invalid JSON: {exc}")
            continue
        if not isinstance(obj, dict) or "case_id" not in obj:
            skipped += 1
            continue
        errs, warns = validate_case(obj, path)
        failures.extend(errs)
        warnings.extend(warns)
        cid = obj.get("case_id")
        if cid in seen:
            failures.append(f"{path}: duplicate case_id {cid} (also {seen[cid]})")
        else:
            seen[cid] = str(path)
        counts[obj.get("category", "?")] += 1
        compat_counts[obj.get("compatibility", "?")] += 1
    return {
        "fixtures_dir": str(root),
        "json_files": total_json,
        "cases": sum(counts.values()),
        "skipped_non_case": skipped,
        "by_category": dict(sorted(counts.items())),
        "by_compatibility": dict(sorted(compat_counts.items())),
        "warnings": warnings,
        "warning_count": len(warnings),
        "failures": failures,
        "failure_count": len(failures),
        "ok": not failures,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures_dir", nargs="?", default="fixtures")
    parser.add_argument("--json", action="store_true",
                        help="emit a machine-readable JSON report")
    args = parser.parse_args(argv)
    root = Path(args.fixtures_dir)
    if not root.is_dir():
        print(f"fixtures dir not found: {root}", file=sys.stderr)
        return 2
    report = validate_tree(root)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"json files: {report['json_files']}, cases: {report['cases']}, "
              f"skipped non-case: {report['skipped_non_case']}")
        print("by category:")
        for cat, n in report["by_category"].items():
            print(f"  {cat}: {n}")
        print("by compatibility:")
        for compat, n in report["by_compatibility"].items():
            print(f"  {compat}: {n}")
        print(f"warnings: {report['warning_count']}")
        for warning in report["warnings"]:
            print("  WARN", warning)
        if report["failures"]:
            print(f"FAILURES: {report['failure_count']}")
            for failure in report["failures"]:
                print(" ", failure)
        else:
            print("OK: 0 failures")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
