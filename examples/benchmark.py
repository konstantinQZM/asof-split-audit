"""Generate a reproducible synthetic dataset and verify known violations."""
import argparse
import csv
import json
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from asof_split_audit import audit


def benchmark(n):
    if n < 20:
        raise ValueError("at least 20 rows required")
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    late = 0
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "benchmark.csv"
        with path.open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["sample_id", "split", "decision_at", "label_available_at", "sensor_available_at"])
            for i in range(n):
                decision = start + timedelta(minutes=i * 2)
                split = "train" if i < n * 0.6 else "validation" if i < n * 0.8 else "test"
                is_late = i % 101 == 0
                late += is_late
                writer.writerow([i, split, decision.isoformat(),
                                 (decision + timedelta(minutes=1)).isoformat(),
                                 (decision + timedelta(seconds=1 if is_late else -1)).isoformat()])
        tick = time.monotonic()
        result = audit(path, ["sensor_available_at"])
        elapsed = time.monotonic() - tick
        counts = {f["code"]: f["count"] for f in result["findings"]}
        assert counts == {"future_feature": late}, counts
        print(json.dumps({"synthetic_rows": n, "expected_future_features": late,
                          "detected_future_features": counts["future_feature"],
                          "other_findings": 0, "seconds": round(elapsed, 3)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=100000)
    benchmark(parser.parse_args().rows)
