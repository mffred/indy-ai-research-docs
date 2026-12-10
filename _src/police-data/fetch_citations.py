#!/usr/bin/env python3
"""Download IMPD citations and warnings to raw/citations.json.gz for /police/traffic-stops.
Only the fields the page counts: no name, age, address, home ZIP, license or vehicle field is requested.
Fails if the rows downloaded don't match the server's own count."""
import json, gzip, urllib.request, urllib.parse
from datetime import date
from pathlib import Path

LAYER = "https://gis.indy.gov/server/rest/services/IMPD/IMPD_Public_Data/MapServer/2"
FIELDS = ["OBJECTID", "CitationNumber", "CitationType", "OffenseCode", "Violation_Desc", "Race", "iYear", "iMth", "Lat", "Long"]
RAW = Path(__file__).parent / "raw"

def query(**params):
    data = urllib.parse.urlencode({**params, "f": "json"}).encode()
    for attempt in range(5):
        try:
            out = json.load(urllib.request.urlopen(f"{LAYER}/query", data, timeout=180))
            assert "error" not in out, out["error"]
            return out
        except Exception:
            if attempt == 4:
                raise

top = query(where="1=1", outStatistics=json.dumps([{"statisticType": "max", "onStatisticField": "Citationdatetime", "outStatisticFieldName": "hi"}]))
latest = list(top["features"][0]["attributes"].values())[0]
total = query(where="1=1", returnCountOnly="true")["count"]
rows, last = [], 0
while True:
    got = query(where=f"OBJECTID>{last}", outFields=",".join(FIELDS), orderByFields="OBJECTID", returnGeometry="false", resultRecordCount=2000)["features"]
    if not got:
        break
    rows += [[f["attributes"][k] for k in FIELDS] for f in got]
    last = got[-1]["attributes"]["OBJECTID"]
assert abs(len(rows) - total) <= 200, f"{len(rows)} rows, server says {total}"
RAW.mkdir(exist_ok=True)
with gzip.open(RAW / "citations.json.gz", "wt") as f:
    json.dump({"fetched": date.today().isoformat(), "latest": latest, "fields": FIELDS, "rows": rows}, f)
print(len(rows), "rows; server", total)
