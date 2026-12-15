#!/usr/bin/env python3
"""Generate a Markdown compatibility report from diff-runner results.

Usage:
    python3 tools/report-generator/report_generator.py results.json \
        [--validator validator.json] [--out report.md] [--title "..."]

The report states plainly which sides had no adapter; UNVERIFIED is
reported as unverified, never rounded up to a pass.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

STATUSES = ["PASS", "EXPECTED-DIFF", "UNSUPPORTED", "REGRESSION", "UNVERIFIED"]
# Long-term corpus targets (planning goals, not current counts).
TARGETS = {"legacy-json": 100, "legacy-js": 80, "css": 50, "xpath": 50,
           "jsonpath": 30, "regex": 50, "http": 50, "modern-js": 50,
           "txt": 20, "epub": 20, "pdf": 15, "cbz": 10,
           "migration": 20, "security": 30}


def generate(results, validator=None, title="LegadoQ Compatibility Report"):
    rows = results.get("results", [])
    by_cat = defaultdict(Counter)
    for row in rows:
        by_cat[row["category"]][row["status"]] += 1
        by_cat[row["category"]]["total"] += 1
    lines = [f"# {title}", ""]
    lines.append(f"- Cases: {results.get('cases_total', len(rows))}")
    lines.append(f"- Legacy adapter: `{results.get('legacy_adapter') or 'none (UNVERIFIED)'}`")
    lines.append(f"- Modern adapter: `{results.get('modern_adapter') or 'none (UNVERIFIED)'}`")
    lines.append(f"- Compare mode: {results.get('compare_mode', 'per-case assertion')}")
    summary = results.get("summary", {})
    lines.append("- Summary: " + ", ".join(
        f"{s} {summary.get(s, 0)}" for s in STATUSES))
    lines += ["", "## By category", "",
              "| Category | Total | " + " | ".join(STATUSES) +
              " | Pass rate (of decided) |",
              "|---|---:|" + "---:|" * len(STATUSES) + "---:|"]
    for cat in sorted(by_cat):
        c = by_cat[cat]
        decided = c["total"] - c["UNVERIFIED"]
        rate = f"{c['PASS'] / decided:.0%}" if decided else "n/a (unverified)"
        lines.append(f"| {cat} | {c['total']} | " +
                     " | ".join(str(c[s]) for s in STATUSES) + f" | {rate} |")
    diffs = [r for r in rows if r["status"] in ("EXPECTED-DIFF", "REGRESSION")]
    lines += ["", "## Differences and regressions", ""]
    if diffs:
        lines += ["| Case | Category | Compatibility | Legacy | Modern | Status |",
                  "|---|---|---|---|---|---|"]
        for r in diffs:
            lines.append(f"| {r['case_id']} | {r['category']} | "
                         f"{r.get('compatibility')} | {r['legacy']['status']} | "
                         f"{r['modern']['status']} | {r['status']} |")
    else:
        lines.append("None recorded.")
    for status in ("UNVERIFIED", "UNSUPPORTED"):
        subset = [r for r in rows if r["status"] == status]
        lines += ["", f"## {status} ({len(subset)})", ""]
        if subset:
            by = Counter(r["category"] for r in subset)
            lines.append(", ".join(f"{cat}: {by[cat]}" for cat in sorted(by)))
            lines.append("")
            lines.append("Cases: " + ", ".join(r["case_id"] for r in subset))
        else:
            lines.append("None.")
    counts = Counter(r["category"] for r in rows)
    if validator:
        counts = Counter(validator.get("by_category", counts))
    lines += ["", "## Corpus size vs long-term target", "",
              "| Category | Cases | Target |", "|---|---:|---:|"]
    for cat in sorted(TARGETS):
        lines.append(f"| {cat} | {counts.get(cat, 0)} | {TARGETS[cat]} |")
    lines.append(f"| **Total** | **{sum(counts.get(c, 0) for c in TARGETS)}** "
                 f"| **{sum(TARGETS.values())}** |")
    if validator:
        lines += ["", "## Corpus validation", "",
                  f"- Cases validated: {validator.get('cases')}",
                  f"- Failures: {validator.get('failure_count')}",
                  f"- Warnings: {validator.get('warning_count')} "
                  "(includes deprecated `allowed-diff` alias uses)"]
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", help="diff-runner results.json")
    parser.add_argument("--validator", default=None,
                        help="validator --json report (optional)")
    parser.add_argument("--out", default=None)
    parser.add_argument("--title", default="LegadoQ Compatibility Report")
    args = parser.parse_args(argv)
    results = json.loads(Path(args.results).read_text(encoding="utf-8"))
    validator = (json.loads(Path(args.validator).read_text(encoding="utf-8"))
                 if args.validator else None)
    text = generate(results, validator, args.title)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"report written to {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
