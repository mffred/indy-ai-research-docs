#!/usr/bin/env python3
"""Download 2023-2025 crime cases to raw/ for /police/crime and /police/clearance:
  cases      IMPD_NIBRS_Public layer 2 (the fuller NIBRS incident table): offense and status, no location
  points     IMPD_Public_Data layer 1: the map point and agency for a case number
  summary    the city's monthly NIBRS summary, as a check
No addresses, location names or CAD numbers. Fails if a year's row count doesn't match the server's own."""
import json, gzip, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

IMPD = "https://gis.indy.gov/server/rest/services/IMPD"
CASES, POINTS = f"{IMPD}/IMPD_NIBRS_Public/MapServer/2", f"{IMPD}/IMPD_Public_Data/MapServer/1"
SUMMARY = f"{IMPD}/IMPD_NIBRS_Public/MapServer/0"
RAW = Path(__file__).parent / "raw"
YEARS = (2023, 2024, 2025)
CASE_FIELDS = ["OBJECTID", "CaseNum", "iOccYr", "iOccMth", "NIBRSClassCode", "Disposition"]
POINT_FIELDS = ["OBJECTID", "CaseNum", "Agency", "Longitude", "Latitude"]
NIBRS = ["OBJECTID", "iOccYr", "NIBRSClassDesc", "NIBRSClassIBRcode", "CAIU_CrimeAgainst", "Total", "Nov", "Dec"]

def query(layer, **params):
    data = urllib.parse.urlencode({**params, "f": "json"}).encode()
    for attempt in range(5):
        try:
            out = json.load(urllib.request.urlopen(f"{layer}/query", data, timeout=180))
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
    cases = list(pool.map(lambda y: pull(CASES, f"iOccYr={y}", CASE_FIELDS), YEARS))
    points = list(pool.map(lambda y: pull(POINTS, f"iOccYr={y}", POINT_FIELDS), YEARS))
where = {r[1]: r[2:] for p in points for r in p}                      # case number -> agency, longitude, latitude
rows = [r + where.get(r[1], [None, None, None]) for p in cases for r in p]
RAW.mkdir(exist_ok=True)
with gzip.open(RAW / "crime.json.gz", "wt") as f:
    json.dump({"fetched": date.today().isoformat(), "years": YEARS, "fields": CASE_FIELDS + POINT_FIELDS[2:], "rows": rows,
               "totals": {y: len(p) for y, p in zip(YEARS, cases)}, "nibrsFields": NIBRS, "nibrs": pull(SUMMARY, "1=1", NIBRS)}, f)
print({y: len(p) for y, p in zip(YEARS, cases)})
