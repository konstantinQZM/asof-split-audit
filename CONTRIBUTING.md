# Contributing

We welcome reproducible reports of temporal validation problems, documentation corrections, and tests. Please do not post proprietary datasets, credentials, real customer identifiers, or non-public research. A small synthetic CSV and expected finding is usually enough.

For a change, explain which check it adds or fixes and provide a failing test. Run:

```sh
python -m unittest discover -s tests -v
```

The project is deliberately a small independent auditor, not a feature store or model trainer. No performance or leakage-prevention guarantee is implied.
