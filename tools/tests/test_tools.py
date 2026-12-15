"""Unit tests for corpus-validator, diff-runner, report-generator.

Run: python3 -m unittest discover -s tools/tests -v
"""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, TOOLS / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


validate = load("validate", "corpus-validator/validate.py")
diff = load("diff_runner", "diff-runner/diff_runner.py")
report = load("report_generator", "report-generator/report_generator.py")

GOOD = {
    "case_id": "css-900", "category": "css", "name": "t",
    "input": {"rule": ".a@text"}, "context": {},
    "expected": {"value": ["x"]}, "expected_error": None,
    "compatibility": "required", "assertion": "structural",
    "source": {"type": "synthetic", "origin": "test", "license": "CC0-1.0",
               "collected_at": "2026-12-15", "permission": "CC0-1.0"},
    "version": "1", "notes": "",
}


class CompareTest(unittest.TestCase):
    def test_value_unwrap(self):
        self.assertTrue(diff.compare({"value": [1]}, {"value": [1]}))
        self.assertTrue(diff.compare([1], {"value": [1]}))
        self.assertFalse(diff.compare({"value": [2]}, {"value": [1]}))

    def test_whole_object(self):
        self.assertTrue(diff.compare({"a": 1, "b": 2}, {"b": 2, "a": 1}))
        self.assertFalse(diff.compare({"a": 1}, {"a": 1, "b": 2}))

    def test_strict_type_sensitive(self):
        self.assertFalse(diff.compare({"value": 1}, {"value": 1.0}, "strict"))
        self.assertFalse(diff.compare({"value": True}, {"value": 1}, "strict"))
        self.assertTrue(diff.compare({"value": " a "}, {"value": " a "}, "strict"))

    def test_ignore_whitespace(self):
        self.assertTrue(diff.compare({"value": "a  b\n c"},
                                     {"value": "a b c"}, "ignore-whitespace"))
        self.assertFalse(diff.compare({"value": "a b"}, {"value": "a b"},
                                      "strict") is False)

    def test_structural_number_and_trim(self):
        self.assertTrue(diff.compare({"value": 1}, {"value": 1.0}, "structural"))
        self.assertTrue(diff.compare({"value": " x "}, {"value": "x"},
                                     "structural"))


class JudgeTest(unittest.TestCase):
    def case(self, compat="required", **kw):
        c = dict(GOOD, compatibility=compat)
        c.update(kw)
        return c

    def test_pass(self):
        self.assertEqual(diff.judge(self.case(),
                                    {"status": "ok", "output": {"value": ["x"]}}),
                         "PASS")

    def test_regression(self):
        self.assertEqual(diff.judge(self.case(),
                                    {"status": "ok", "output": {"value": []}}),
                         "REGRESSION")
        self.assertEqual(diff.judge(self.case(),
                                    {"status": "error", "error_type": "Boom"}),
                         "REGRESSION")

    def test_expected_diff_both_spellings(self):
        for compat in ("allowed-difference", "allowed-diff"):
            self.assertEqual(
                diff.judge(self.case(compat),
                           {"status": "ok", "output": {"value": []}}),
                "EXPECTED-DIFF")
            self.assertEqual(
                diff.judge(self.case(compat),
                           {"status": "ok", "output": {"value": ["x"]}}),
                "PASS")

    def test_unsupported(self):
        self.assertEqual(diff.judge(self.case(), {"status": "unsupported"}),
                         "UNSUPPORTED")
        self.assertEqual(diff.judge(self.case("unsupported"),
                                    {"status": "ok", "output": {"value": ["x"]}}),
                         "UNSUPPORTED")

    def test_unverified_no_adapter_and_pending(self):
        self.assertEqual(diff.judge(self.case(), None), "UNVERIFIED")
        self.assertEqual(diff.judge(self.case("pending-verification"),
                                    {"status": "ok", "output": {"value": ["x"]}}),
                         "UNVERIFIED")

    def test_expected_error(self):
        c = self.case(expected={}, expected_error="TimeoutError")
        self.assertEqual(diff.judge(c, {"status": "error",
                                        "error_type": "TimeoutError"}), "PASS")
        self.assertEqual(diff.judge(c, {"status": "error",
                                        "error_type": "Other"}), "REGRESSION")
        self.assertEqual(diff.judge(c, {"status": "ok", "output": {}}),
                         "REGRESSION")

    def test_combine_priority(self):
        self.assertEqual(diff.combine("PASS", "UNVERIFIED"), "UNVERIFIED")
        self.assertEqual(diff.combine("PASS", "REGRESSION"), "REGRESSION")
        self.assertEqual(diff.combine("PASS", "PASS"), "PASS")
        self.assertEqual(diff.combine("UNSUPPORTED", "PASS"), "UNSUPPORTED")


class ValidatorTest(unittest.TestCase):
    def test_good_case(self):
        errors, warnings = validate.validate_case(GOOD, "x.json")
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_alias_is_warning_not_error(self):
        errors, warnings = validate.validate_case(
            dict(GOOD, compatibility="allowed-diff"), "x.json")
        self.assertEqual(errors, [])
        self.assertEqual(len(warnings), 1)

    def test_bad_case_detected(self):
        bad = dict(GOOD, case_id="Bad ID", category="nope",
                   compatibility="maybe", expected={},
                   source={"type": "synthetic"})
        del bad["context"], bad["notes"]
        errors, _ = validate.validate_case(bad, "x.json")
        joined = "\n".join(errors)
        for needle in ("case_id", "category", "compatibility", "context",
                       "notes", "expected is empty", "source.origin",
                       "source.license", "source.collected_at",
                       "source.permission"):
            self.assertIn(needle, joined)

    def test_tree_duplicate_and_skip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.json").write_text(json.dumps(GOOD), encoding="utf-8")
            (root / "b.json").write_text(json.dumps(GOOD), encoding="utf-8")
            (root / "golden.json").write_text('{"rule": ".a"}',
                                              encoding="utf-8")
            rep = validate.validate_tree(root)
            self.assertEqual(rep["cases"], 2)
            self.assertEqual(rep["skipped_non_case"], 1)
            self.assertTrue(any("duplicate case_id" in f
                                for f in rep["failures"]))


class ReportTest(unittest.TestCase):
    def test_generate(self):
        results = diff.run([dict(GOOD)], None, None)
        text = report.generate(results, title="T")
        self.assertIn("# T", text)
        self.assertIn("UNVERIFIED (1)", text)
        self.assertIn("| css | 1 | 50 |", text)
        self.assertIn("none (UNVERIFIED)", text)


if __name__ == "__main__":
    unittest.main()
