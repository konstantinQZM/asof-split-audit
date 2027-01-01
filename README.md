# TimeFence Audit (working title)
 
A dependency-free Python CLI prototype that audits declared point-in-time data availability and chronological splits before a forecasting experiment. It does not train a model or infer a trading strategy. The included examples are synthetic.
 
## Quick start
 
Python 3.10+; no third-party packages.
 
```sh
python timefence.py examples/clean.csv --feature sensor_available_at
python timefence.py examples/leaky.csv --feature sensor_available_at
python -m unittest discover -s tests -v
```
 
CSV columns:
 
- `sample_id`: stable identifier for an example.
- `split`: train, validation (optional), or test.
- `decision_at`: time at which a prediction would be made.
- `label_available_at`: earliest time the completed forward label is available to the training pipeline.
- One or more feature availability columns, each passed with `--feature`. These must describe the real time the corresponding feature could have been known, not merely its event time.
 
Use ISO-8601 timestamps with explicit UTC offset or Z. Equality of feature/label availability with a later decision is allowed; simultaneous decision timestamps in different splits are flagged. The current auditor assumes one globally chronological split across all entities and forward-looking labels.
 
## Checks
 
- Feature availability after decision.
- Missing/invalid timestamps, malformed record, missing required split.
- Overlap of decision timestamps between chronological partitions.
- Earlier partition's label availability after a later partition begins.
- Sample ID repeated across partitions.
- Label declared available before its own decision.
 
Reports contain finding counts and bounded record-number examples. Cross-partition timing checks count one finding per violating pair of partitions, not affected records. The CLI returns 0 for no declared violations, 1 for findings, 2 for invalid input or I/O errors; use `--output report.json` for a new file.
 
## Scope and limitations
 
A clean report is not proof of no leakage. It trusts supplied timestamps and IDs, does not independently reconstruct feature calculations or detect global preprocessing leakage, does not test model quality, and is not suitable for random cross-validation splits. Missing feature availability timestamps are reported rather than silently assumed safe. All processing is local. No telemetry, credentials, or external services are used.
 
## Next steps
 
Validate on independently constructed synthetic and public datasets; get feedback from actual practitioners; add per-feature coverage and a reproducible CI workflow; choose a public license and repository name before publishing. Initial prototype only: no external adoption or benchmark accuracy is claimed.
