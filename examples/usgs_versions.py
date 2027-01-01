"""Demonstrate retrospective version-timestamp checking on USGS public data.

No forecasting target is used: label_available_at is an explicit placeholder
equal to decision_at. The event's most recent update time is a conservative
proxy for the latest record version, not for individual feature publication.
"""
import csv
import hashlib
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from asof_split_audit import audit

URL = ("https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson"
       "&starttime=2026-01-01&endtime=2026-01-04&minmagnitude=2.5&eventtype=earthquake&orderby=time-asc")
UTC = timezone.utc


def stamp(ms):
    return datetime.fromtimestamp(ms / 1000, tz=UTC)


def main():
    with urlopen(URL, timeout=30) as reply:
        raw = reply.read()
    events = json.loads(raw)["features"]
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "usgs_versions.csv"
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["sample_id", "split", "decision_at", "label_available_at", "latest_update_at"])
            for event in events:
                prop = event["properties"]
                origin = stamp(prop["time"])
                if origin >= datetime(2026, 1, 4, tzinfo=UTC):
                    continue
                split = ("train" if origin.day == 1 else
                         "validation" if origin.day == 2 else "test")
                decision = origin + timedelta(hours=1)
                updated = prop.get("updated")
                writer.writerow([event["id"], split, decision.isoformat(), decision.isoformat(),
                                 stamp(updated).isoformat() if updated is not None else ""])
        result = audit(path, ["latest_update_at"])
    print(json.dumps({"source": URL, "retrieved_utc": datetime.now(UTC).isoformat(),
                      "source_sha256": hashlib.sha256(raw).hexdigest(),
                      "interpretation": "Latest record-version proxy only, not verified historical feature availability.",
                      "report": result}, indent=2))


if __name__ == "__main__":
    main()
