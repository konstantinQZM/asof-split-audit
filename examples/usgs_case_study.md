# Case study: retrospective record versions in the USGS catalog

**Question:** If a researcher makes a retrospective model input table using the *current* earthquake catalog, how many records have a most recent update later than a hypothetical decision one hour after the event?

Source: [USGS FDSN Event API](https://earthquake.usgs.gov/fdsnws/event/1/) and [field definitions](https://earthquake.usgs.gov/data/comcat/data-eventterms.php/).
Query: earthquakes with magnitude >= 2.5 from 2026-01-01 through 2026-01-03 UTC.
Retrieval: 2027-01-01T17:49:36Z, SHA-256 of raw response:
d79f583e4277725db70376fa31ad6ef330abf084053a154ae9baa3cf7087d9d7

| Partition | Events | Latest update after decision | At/before decision |
|---|---:|---:|---:|
| Train (Jan 1) | 132 | 130 | 2 |
| Validation (Jan 2) | 87 | 85 | 2 |
| Test (Jan 3) | 79 | 78 | 1 |
| Total | 298 | 293 | 5 |

293/298 (98.32%) latest-update timestamps exceed the hypothetical decision time. This is a conservative record-version warning, **not an estimate of actual ML leakage**: the timestamp can reflect changes unrelated to selected features; an earlier version may have existed, and individual feature-level publication times are unknown. No seismic forecast or model training was performed. The forward label timestamp is a deliberately equal-to-decision placeholder, since this example has no model target. Late-record counts are descriptive, not a detection-accuracy benchmark.

Reproduce with `python examples/usgs_versions.py`. The output includes a retrieval timestamp and content digest. As the public catalog may receive updates, later results may differ. The code queries the public API when invoked; no source rows are included in this repository. No USGS endorsement is implied.
