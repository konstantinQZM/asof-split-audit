import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from asof_split_audit import audit, timestamp

ROOT = Path(__file__).resolve().parents[1]
F = ["sensor_available_at"]


class AuditTests(unittest.TestCase):
    def codes(self, filename):
        return {f["code"]: f["count"] for f in audit(ROOT / "examples" / filename, F)["findings"]}

    def test_clean(self):
        self.assertEqual(self.codes("clean.csv"), {})

    def test_leaky(self):
        self.assertEqual(self.codes("leaky.csv"), {
            "future_feature": 1, "chronological_overlap": 1,
            "label_crosses_split": 1, "cross_split_duplicate": 1,
            "invalid_timestamp": 1
        })

    def test_feature_coverage(self):
        data = audit(ROOT / "examples/leaky.csv", F)["feature_coverage_by_split"]
        train = data["train"][F[0]]
        self.assertEqual(train["available"], 1)
        self.assertEqual(train["future"], 1)
        self.assertEqual(train["availability_pct"], 50)
        self.assertEqual(data["test"][F[0]]["missing_or_invalid"], 1)
        self.assertEqual(data["test"][F[0]]["availability_pct"], 0)

    def test_equal_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "boundary.csv"
            path.write_text("sample_id,split,decision_at,label_available_at,sensor_available_at\n"
                            "A,train,2026-01-01T00:00:00Z,2026-01-01T01:00:00Z,2026-01-01T00:00:00Z\n"
                            "B,test,2026-01-01T01:00:00Z,2026-01-01T02:00:00Z,2026-01-01T01:00:00Z\n")
            self.assertEqual(audit(path, F)["findings"], [])

    def test_multiple_features(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "features.csv"
            path.write_text("sample_id,split,decision_at,label_available_at,a,b\n"
                            "A,train,2026-01-01T00:00:00Z,2026-01-01T01:00:00Z,2026-01-01T00:00:00Z,2026-01-01T00:01:00Z\n"
                            "B,test,2026-01-01T01:00:00Z,2026-01-01T02:00:00Z,2026-01-01T01:00:00Z,\n")
            result = audit(path, ["a", "b"])
            self.assertEqual({x["code"] for x in result["findings"]}, {"invalid_timestamp", "future_feature"})
            self.assertEqual(result["feature_coverage_by_split"]["train"]["b"]["future"], 1)
            self.assertEqual(result["feature_coverage_by_split"]["train"]["a"]["available"], 1)

    def test_timezone_conversion(self):
        self.assertEqual(timestamp("2026-01-01T10:00:00+07:00"), timestamp("2026-01-01T03:00:00Z"))

    def test_naive_timestamp(self):
        with self.assertRaises(ValueError):
            timestamp("2026-01-01T10:00:00")

    def test_missing_feature(self):
        with self.assertRaises(ValueError):
            audit(ROOT / "examples/clean.csv", ["missing"])

    def test_duplicate_feature(self):
        with self.assertRaises(ValueError):
            audit(ROOT / "examples/clean.csv", F + F)

    def test_cli_exit_codes(self):
        for example, expected in [("clean.csv", 0), ("leaky.csv", 1)]:
            proc = subprocess.run([sys.executable, str(ROOT / "asof_split_audit.py"),
                                   str(ROOT / "examples" / example), "--feature", F[0]],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, expected, proc.stderr)

    def test_protect_input_and_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "data.csv"
            data = (ROOT / "examples/clean.csv").read_bytes()
            path.write_bytes(data)
            proc = subprocess.run([sys.executable, str(ROOT / "asof_split_audit.py"), str(path),
                                  "--feature", F[0], "--output", str(path)], capture_output=True)
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(path.read_bytes(), data)

    def test_missing_test_split(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "train.csv"
            with (ROOT / "examples/clean.csv").open() as source, path.open("w") as out:
                rows = list(csv.reader(source))
                csv.writer(out).writerows(rows[:2])
            self.assertIn("missing_split", [r["code"] for r in audit(path, F)["findings"]])


if __name__ == "__main__":
    unittest.main()
