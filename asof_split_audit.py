"""Audit declared point-in-time availability and chronological ML splits."""
import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

VERSION = "0.2.2"
ORDER = ("train", "validation", "test")
BASE = ("sample_id", "split", "decision_at", "label_available_at")


def timestamp(value):
    dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("timestamp requires an explicit timezone")
    return dt.astimezone(timezone.utc)


def audit(path, features, max_examples=10):
    if not features or len(set(features)) != len(features) or set(features) & set(BASE):
        raise ValueError("provide distinct feature timestamp columns, not reserved columns")
    count = Counter()
    samples = {}
    totals = Counter()
    coverage = {split: {col: Counter() for col in features} for split in ORDER}
    seen = {}
    bounds = {}
    rows = 0

    def finding(code, row, detail):
        count[code] += 1
        bucket = samples.setdefault(code, [])
        if len(bucket) < max_examples:
            bucket.append({"record": row, "detail": detail})

    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file, strict=True)
        headers = reader.fieldnames or []
        required = set(BASE) | set(features)
        if len(set(headers)) != len(headers):
            raise ValueError("duplicate CSV headers")
        if required - set(headers):
            raise ValueError("missing columns: " + ", ".join(sorted(required - set(headers))))
        for i, row in enumerate(reader, 2):
            rows += 1
            if None in row or any(v is None for v in row.values()):
                finding("malformed_record", i, "record length differs from header")
                continue
            split = row["split"].strip().lower()
            key = row["sample_id"].strip()
            if split not in ORDER:
                finding("invalid_split", i, "expected train, validation or test")
                continue
            totals[split] += 1
            if not key:
                finding("missing_sample_id", i, "sample identifier absent")
            elif key in seen and seen[key][0] != split:
                finding("cross_split_duplicate", i, f"same sample ID as record {seen[key][1]}")
            else:
                seen.setdefault(key, (split, i))

            def read_time(column):
                try:
                    return timestamp(row[column])
                except (ValueError, TypeError, OverflowError):
                    finding("invalid_timestamp", i, column)
                    return None

            decision = read_time("decision_at")
            label = read_time("label_available_at")
            feature_times = [(c, read_time(c)) for c in features]
            for column, available in feature_times:
                state = ("invalid_or_missing" if available is None else
                         "unknown_decision" if decision is None else
                         "future" if available > decision else "available")
                coverage[split][column][state] += 1
            if decision is None:
                continue
            if label is not None and label < decision:
                finding("label_before_decision", i, "declared forward label preceded decision")
            for column, available in feature_times:
                if available is not None and available > decision:
                    finding("future_feature", i, column)
            b = bounds.setdefault(split, {"min": (decision, i), "max": (decision, i), "label": None})
            if decision < b["min"][0]:
                b["min"] = (decision, i)
            if decision > b["max"][0]:
                b["max"] = (decision, i)
            if label is not None and (b["label"] is None or label > b["label"][0]):
                b["label"] = (label, i)
    for split in ("train", "test"):
        if not bounds.get(split):
            finding("missing_split", None, split)
    for pos, earlier in enumerate(ORDER):
        for later in ORDER[pos + 1:]:
            if earlier not in bounds or later not in bounds:
                continue
            a, b = bounds[earlier], bounds[later]
            if a["max"][0] >= b["min"][0]:
                finding("chronological_overlap", a["max"][1],
                        f"{earlier} decision >= earliest {later} decision (record {b['min'][1]})")
            if a["label"] and a["label"][0] > b["min"][0]:
                finding("label_crosses_split", a["label"][1],
                        f"{earlier} label available after first {later} decision (record {b['min'][1]})")
    return {
        "version": VERSION,
        "records": rows,
        "split_counts": dict(totals),
        "feature_timestamp_columns": list(features),
        "feature_coverage_by_split": {
            split: {
                column: {
                    "available": counts["available"],
                    "future": counts["future"],
                    "missing_or_invalid": counts["invalid_or_missing"],
                    "unknown_decision": counts["unknown_decision"],
                    "unassessed_records": totals[split] - sum(counts.values()),
                    "availability_pct": round(100 * counts["available"] / totals[split], 2)
                }
                for column, counts in coverage[split].items()
            }
            for split in ORDER if totals[split]
        },
        "status": "findings" if count else "no_declared_violations",
        "findings": [{"code": c, "count": n, "examples": samples[c]} for c, n in sorted(count.items())],
        "limitations": "Checks declared timestamps and sample IDs, not feature computation or hidden leakage."
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--feature", action="append", required=True,
                        help="feature availability timestamp column; repeat for each feature")
    parser.add_argument("--output", type=Path, help="write JSON report instead of stdout")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()
    try:
        result = audit(args.csv, args.feature)
        content = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            if args.output.resolve() == args.csv.resolve():
                raise ValueError("output must not overwrite input")
            with args.output.open("x", encoding="utf-8") as file:
                file.write(content)
        else:
            print(content, end="")
    except (OSError, ValueError, UnicodeError, csv.Error) as e:
        parser.exit(2, f"asof-split-audit: {e}\n")
    return 1 if result["findings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
