# AsOf Split Audit

**Check what a forecasting model could actually have known at prediction time.**

An independent, local, dependency-free CSV auditor for chronological train/validation/test datasets. It checks whether features arrived too late, labels became available across a split boundary, or example IDs recur across partitions. It also reports usable feature availability by split.

## Why

A chronologically sorted file can still contain unavailable data. Imagine a forecast at 10:00 that includes a sensor reading not delivered until 10:02. Or a training example whose label needs observations from the first validation period. These mistakes can inflate offline metrics.

This tool checks an **existing dataset and its declared availability metadata** without requiring a feature store, model framework or database. It complements tools such as [scikit-learn's TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) and [Feast point-in-time joins](https://docs.feast.dev/). It is not a replacement for either and does not claim to be the first leakage auditor.

## Quick start

Python 3.10+; no third-party dependencies.

```sh
python asof_split_audit.py examples/clean.csv --feature sensor_available_at
python asof_split_audit.py examples/leaky.csv --feature sensor_available_at --output audit.json
python -m unittest discover -s tests -v
```

The clean fixture contains no declared violations. The leaky fixture contains five intentional findings: future feature, unknown timestamp, duplicate ID across splits, chronological overlap, and late training label.

## What the input means

| Column | Required meaning |
|--|--|
| sample_id | Stable identifier for an example, not the entity ID |
| split | train, validation (optional), or test |
| decision_at | Exact time when a prediction could be made |
| label_available_at | Earliest time the completed forward label is available to training |
| *_available_at | Actual feature availability, not just event time |

Pass one or more feature timestamp columns with repeatable `--feature`. For derived features use the latest upstream data availability plus processing latency where known; do not silently invent timestamps. Use ISO-8601 timestamps with explicit UTC offset or Z. Equality of feature/label availability with a decision is allowed; simultaneous decision timestamps in different splits are flagged. The tool assumes a globally chronological split across all entities and forward-looking labels.

## Report

- Per-feature availability and missing/invalid, future, and unknown-decision counts per split.
- Feature availability after decision.
- Missing/invalid timestamps and malformed records.
- Overlap of decision timestamps between chronological partitions.
- Earlier partition label availability after a later partition begins.
- Sample ID repeated across partitions.
- Label declared available before its own decision.
- Missing train or test split.

Reports contain finding counts and bounded record-number examples (header = record 1). Cross-partition timing counts refer to violating partition pairs, not affected rows. CLI exit codes: 0 = no declared violations; 1 = findings; 2 = invalid input or I/O error. `--output` creates a new report and refuses to overwrite existing files. JSON can be consumed by CI.

## Limits

A clean report is **not proof of no leakage**. This audit trusts supplied timestamps and IDs. It cannot reconstruct feature calculations, check source history or detect global preprocessing leakage, inaccurate source metadata or semantic duplicates. It does not test model quality and does not support shuffled/random splits. Missing availability timestamps are findings, not silently safe features. All processing is local; there is no telemetry.

## Reproducible example and tests

All shipped data is synthetic. The benchmark generates an independent synthetic timeline with configurable size, injects known timestamp violations, and checks the auditor's expected counts. It does not measure performance on real-world users' datasets.

```sh
python examples/benchmark.py --rows 100000
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Initial release candidate. External adoption and real-world accuracy have not been established.

## License

[MIT](LICENSE).

## Public-data case study: USGS earthquake catalog

See [the USGS example](examples/usgs_case_study.md) and run:

```sh
python examples/usgs_versions.py
```

This optional example fetches a small public catalog slice. It compares real event and last-update timestamps against a simulated decision one hour after the event. It illustrates the risk of retrospectively using the latest dataset version; it does not assert that every updated event changed a model input or that a historical value was unavailable.
