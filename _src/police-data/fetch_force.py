#!/usr/bin/env python3
"""Download the city's newer use-of-force table to raw/force-feed.json, for /police/force-by-district.
No officer fields. The only address is the city's own rounded block address
(Gen_Address), used to place the report and kept in the gitignored raw/ folder. Fails if the row count doesn't match the server's own count."""
import json, urllib.request, urllib.parse
from datetime import date
from pathlib import Path

URL = "https://gis.indy.gov/server/rest/services/IMPD/IMPD_UseOfForce_Public/MapServer/0/query"
RAW = Path(__file__).parent / "raw"
FIELDS = ["OBJECTID", "Gen_Address", "Geo_Zip", "CaseNum", "uof", "dof", "sof", "fd", "k9", "vp", "fp", "Subjects", "Sub_Injured", "iOccYr", "iOccMth", "Geo_Council"]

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

total = query(where="1=1", returnCountOnly="true")["count"]
rows, last = [], 0
while True:
    page = query(where=f"OBJECTID>{last}", outFields=",".join(FIELDS), orderByFields="OBJECTID")["features"]
    if not page:
        break
    rows += [[f["attributes"][k] for k in FIELDS] for f in page]
    last = rows[-1][0]
# OBJECTID repeats in this table, so only the count can be checked.
assert len(rows) == total, (len(rows), total)
RAW.mkdir(exist_ok=True)
(RAW / "force-feed.json").write_text(json.dumps({"fetched": date.today().isoformat(), "total": total, "fields": FIELDS, "rows": rows}))
print(total)

# ---- place each use-of-force block address with the city's own street locator ----
GEO = "https://gis.indy.gov/server/rest/services/Locators/IndyStreets/GeocodeServer/geocodeAddresses"
i = {k: n for n, k in enumerate(FIELDS)}

def block(r):
    """Middle of the hundred block, plus ZIP."""
    number, _, street = (r[i["Gen_Address"]] or "").partition(" ")
    return (f"{int(number) + 50} {street}", r[i["Geo_Zip"]] or "") if number.isdigit() and street else None

wanted = sorted({b for r in rows if r[i["uof"]] and r[i["iOccYr"]] in (2023, 2024, 2025) for b in [block(r)] if b})
points = {}
for start in range(0, len(wanted), 200):
    part = wanted[start:start + 200]
    records = {"records": [{"attributes": {"OBJECTID": n, "Address": a, "Postal": z}} for n, (a, z) in enumerate(part)]}
    data = urllib.parse.urlencode({"addresses": json.dumps(records), "outSR": 4326, "f": "json"}).encode()
    out = json.load(urllib.request.urlopen(GEO, data, timeout=180))
    assert "error" not in out, out["error"]
    for loc in out["locations"]:
        a, z = part[loc["attributes"]["ResultID"]]
        if loc["attributes"]["Status"] != "U" and loc["score"] >= 85:
            points[f"{a}|{z}"] = [loc["location"]["x"], loc["location"]["y"]]
(RAW / "force-points.json").write_text(json.dumps(points))
print(len(points), "of", len(wanted), "blocks placed")
