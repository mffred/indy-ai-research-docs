#!/usr/bin/env python3
"""Download IMPD incident rows for 2023-2025 and the city's monthly NIBRS summary table to raw/, for
/police/crime. No addresses, location names or CAD numbers. Fails if a year's row count doesn't match the
server's own count."""
import json, gzip, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

BASE = "https://gis.indy.gov/server/rest/services/IMPD/IMPD_Public_Data/MapServer"
RAW = Path(__file__).parent / "raw"
YEARS = (2023, 2024, 2025)
FIELDS = ["OBJECTID", "Agency", "CaseNum", "iOccYr", "iOccMth", "NIBRSClassCode", "NIBRSClassDesc", "NIBRSClassAtt",
          "CAIU_ClassType", "Disposition", "Longitude", "Latitude"]
NIBRS = ["OBJECTID", "iOccYr", "NIBRSClassDesc", "NIBRSClassIBRcode", "CAIU_CrimeAgainst", "Total"]

def query(layer, **params):
    data = urllib.parse.urlencode({**params, "f": "json"}).encode()
    for attempt in range(5):
        try:
            out = json.load(urllib.request.urlopen(f"{BASE}/{layer}/query", data, timeout=180))
            assert "error" not in out, out["error"]
            return out
        except Exception:
            if attempt == 4:
                raise

def pull(layer, where, fields):
    total = query(layer, where=where, returnCountOnly="true")["count"]
    rows, last = [], 0
    while True:
        page = query(layer, where=f"({where}) AND OBJECTID>{last}", outFields=",".join(fields),
                     orderByFields="OBJECTID", returnGeometry="false")["features"]
        if not page:
            break
        rows += [[f["attributes"][k] for k in fields] for f in page]
        last = rows[-1][0]
    assert len(rows) == total == len({r[0] for r in rows}), (where, len(rows), total)
    return rows

with ThreadPoolExecutor(3) as pool:
    parts = list(pool.map(lambda y: pull(1, f"iOccYr={y}", FIELDS), YEARS))
RAW.mkdir(exist_ok=True)
with gzip.open(RAW / "crime.json.gz", "wt") as f:
    json.dump({"fetched": date.today().isoformat(), "years": YEARS, "fields": FIELDS,
               "rows": [r for p in parts for r in p], "totals": {y: len(p) for y, p in zip(YEARS, parts)},
               "nibrsFields": NIBRS, "nibrs": pull(4, "1=1", NIBRS)}, f)
print({y: len(p) for y, p in zip(YEARS, parts)})
