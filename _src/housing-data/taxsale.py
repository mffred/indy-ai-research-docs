#!/usr/bin/env python3
"""Tax sale parcels -> taxsale.json for the "Tax sales" section of /housing. Counts only: no address or parcel number.

Run: python3 _src/housing-data/taxsale.py   (downloads to raw/taxsale.json, gitignored; delete it to refresh)
Source: TaxSaleViewer/TaxSaleParcels_BuildingBlocks/MapServer/0. One row per parcel per tax year. The status is
the parcel's status on the day of download, so older years have had longer to be settled.
A parcel is placed in a council district by the average of its outline's corners."""
import collections as C, datetime, json, sys, time, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "police-data"))
from districts import CITY, district

URL = "https://gis.indy.gov/server/rest/services/TaxSaleViewer/TaxSaleParcels_BuildingBlocks/MapServer/0/query"
FIRST = 2018                       # first "payable" year shown is FIRST + 1
RAW = HERE / "raw" / "taxsale.json"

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

if not RAW.exists():
    where = f"TAXYEAR>='{FIRST}'"
    rows, last = [], 0
    while True:
        got = post(where=f"{where} AND OBJECTID>{last}", orderByFields="OBJECTID", outFields="OBJECTID,TAXYEAR,STATUSNAME",
                   returnGeometry="true", outSR=4326, maxAllowableOffset=0.0002, geometryPrecision=5)["features"]
        if not got:
            break
        for f in got:
            ring = (f.get("geometry") or {}).get("rings", [[]])[0]
            pt = [sum(p[i] for p in ring) / len(ring) for i in (0, 1)] if ring else [None, None]
            rows.append([f["attributes"]["TAXYEAR"], f["attributes"]["STATUSNAME"], *pt])
        last = got[-1]["attributes"]["OBJECTID"]
    n = post(where=where, returnCountOnly="true")["count"]
    # the layer repeats a few OBJECTIDs, so walking them can skip a row at a page edge
    assert abs(len(rows) - n) <= 0.001 * n, f"downloaded {len(rows)} of {n}"
    print("downloaded", len(rows), "of", n)
    RAW.parent.mkdir(exist_ok=True)
    RAW.write_text(json.dumps({"fetched": datetime.date.today().isoformat(), "rows": rows}))
d = json.loads(RAW.read_text())

OUTCOMES = [("Paid off (\"Satisfied\")", {"Satisfied"}), ("Redeemed by owner", {"Owner Redeemed"}),
            ("On a payment plan", {"Payment Plan"}), ("Sold, or deed issued", {"Sold", "Sold Lien", "Deed Issued"})]
years = sorted({r[0] for r in d["rows"]})
by_year = []
for y in years:
    st = C.Counter(r[1] for r in d["rows"] if r[0] == y)
    counts = [sum(st[s] for s in names) for _, names in OUTCOMES]
    by_year.append({"taxYear": y, "listed": sum(st.values()), "counts": counts + [sum(st.values()) - sum(counts)]})

recent = years[-3:]
per = C.Counter(district({"Longitude": lon, "Latitude": lat}) for y, status, lon, lat in d["rows"] if y in recent)
districts = [{"n": x["n"], "listed": per[x["n"]]} for x in sorted(CITY["districts"], key=lambda x: x["n"])]
unplaced = per[None]
assert sum(x["listed"] for x in districts) + unplaced == sum(b["listed"] for b in by_year if b["taxYear"] in recent)

out = {"fetched": d["fetched"], "outcomes": [n for n, _ in OUTCOMES] + ["Other or unknown"], "byYear": by_year,
       "recent": recent, "districts": districts, "unplaced": unplaced}
(HERE / "taxsale.json").write_text(json.dumps(out, indent=1))
for b in by_year: print(b)
print("unplaced", unplaced)
for x in districts: print(x)
