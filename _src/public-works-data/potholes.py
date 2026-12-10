#!/usr/bin/env python3
"""The city's pothole records -> potholes.json for the "second record" section of /public-works/repairs.

Run: python3 _src/public-works-data/potholes.py
Source: PotholeViewer/PotholeViewer_version2/MapServer/1. Only the reference number and the two times are
requested: no inspector name or address. One record per reference number, by the year of the call."""
import collections as C, datetime, json, statistics, time, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://gis.indy.gov/server/rest/services/PotholeViewer/PotholeViewer_version2/MapServer/1/query"

def post(**q):
    q["f"] = "json"
    for attempt in range(6):
        try:
            d = json.load(urllib.request.urlopen(URL, urllib.parse.urlencode(q).encode(), timeout=90))
            assert "error" not in d, d["error"]
            return d
        except Exception:
            if attempt == 5:
                raise
            time.sleep(5 * (attempt + 1))

total = post(where="1=1", returnCountOnly="true")["count"]
rows = []
while True:
    got = post(where="1=1", outFields="ReferenceNumber,PrimaryCallDateTime,ResolvedDateTime", orderByFields="OBJECTID",
               resultOffset=len(rows), resultRecordCount=1000, returnGeometry="false")["features"]
    if not got:
        break
    rows += [f["attributes"] for f in got]
assert abs(len(rows) - total) <= 100, f"{len(rows)} of {total}"
one = {r["ReferenceNumber"]: r for r in rows}
when = lambda ms: datetime.datetime(1970, 1, 1) + datetime.timedelta(milliseconds=ms)
latest = max(r["PrimaryCallDateTime"] for r in one.values())
years = []
for y in sorted({when(r["PrimaryCallDateTime"]).year for r in one.values()}):
    mine = [r for r in one.values() if when(r["PrimaryCallDateTime"]).year == y]
    days = sorted((r["ResolvedDateTime"] - r["PrimaryCallDateTime"]) / 86400000 for r in mine if r["ResolvedDateTime"])
    years.append({"year": y, "n": len(mine), "resolved": len(days), "median": round(statistics.median(days)),
                  "p90": round(days[int(.9 * len(days))]), "within7": sum(x <= 7 for x in days)})
out = {"fetched": datetime.date.today().isoformat(), "latest": when(latest).date().isoformat(), "rows": len(rows), "years": years}
(HERE / "potholes.json").write_text(json.dumps(out, indent=1))
print(out)
