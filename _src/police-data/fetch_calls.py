#!/usr/bin/env python3
"""Download years of IMPD calls for service to raw/calls-YYYY.json.gz for /police/response-times.
Usage: fetch_calls.py [year ...] (default 2020-2025, the full years the table holds as of December 2026).
Only the fields the page uses: no addresses, location names or user IDs. Pages by OBJECTID (statistics
queries fail on this server) and fails if the row count doesn't match the server's own count."""
import sys, json, gzip, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

URL = "https://gis.indy.gov/server/rest/services/IMPD/IMPD_Public_Data/MapServer/0/query"
RAW = Path(__file__).parent / "raw"
YEARS = [int(a) for a in sys.argv[1:]] or range(2020, 2026)
FIELDS = ["OBJECTID", "Agency", "CallSource", "IncidentType", "PrimaryDisp", "RecDateTime", "DspDateTime",
          "ArrDateTime", "Longitude", "Latitude", "Geo_Council"]

def query(**params):
    data = urllib.parse.urlencode({**params, "f": "json"}).encode()
    for attempt in range(5):
        try:
            out = json.load(urllib.request.urlopen(URL, data, timeout=180))
            assert "error" not in out, out["error"]
            return out
        except Exception:
            if attempt == 4:
                raise

def month(year, m):
    end = f"{year + 1}-01-01" if m == 12 else f"{year}-{m + 1:02d}-01"
    where = f"RecDateTime>=DATE '{year}-{m:02d}-01' AND RecDateTime<DATE '{end}'"
    rows, last = [], 0
    while True:
        page = query(where=f"{where} AND OBJECTID>{last}", outFields=",".join(FIELDS), orderByFields="OBJECTID",
                     returnGeometry="false")["features"]
        if not page:
            return rows
        rows += [[f["attributes"][k] for k in FIELDS] for f in page]
        last = rows[-1][0]

RAW.mkdir(exist_ok=True)
for year in YEARS:
    where = f"RecDateTime>=DATE '{year}-01-01' AND RecDateTime<DATE '{year + 1}-01-01'"
    total = query(where=where, returnCountOnly="true")["count"]
    with ThreadPoolExecutor(4) as pool:
        rows = [r for part in pool.map(lambda m: month(year, m), range(1, 13)) for r in part]
    assert len(rows) == total == len({r[0] for r in rows}), (year, len(rows), total)
    with gzip.open(RAW / f"calls-{year}.json.gz", "wt") as f:
        json.dump({"fetched": date.today().isoformat(), "year": year, "total": total, "fields": FIELDS, "rows": rows}, f)
    print(year, total, flush=True)
