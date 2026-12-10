#!/usr/bin/env python3
"""Rezoning and variance decisions -> zoning.json for the "Zoning cases" section of /council-votes/focus.

Run: python3 _src/council-data/zoning.py   (downloads to raw/zoning.json, gitignored; delete it to refresh)
Sources: OpenData/OpenData_PlanningZoning/MapServer/8 (rezoning, outlines) and MapIndy/Zoning/MapServer/1
(variances, points). Petitioner and planner names are never requested. Cases are counted once per case number,
by the year of DECISION_DATE; rows with no decision date are not counted. District is the case's map location."""
import collections as C, datetime, json, sys, time, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "police-data"))
from districts import CITY, district

GIS = "https://gis.indy.gov/server/rest/services/"
LAYERS = {"rezoning": (GIS + "OpenData/OpenData_PlanningZoning/MapServer/8", "CASENO"),
          "variance": (GIS + "MapIndy/Zoning/MapServer/1", "CASE_NUM")}
FIRST, THIS = 2021, 2026
RAW = HERE / "raw" / "zoning.json"

def post(url, **q):
    q["f"] = "json"
    for attempt in range(6):
        try:
            d = json.load(urllib.request.urlopen(url + "/query", urllib.parse.urlencode(q).encode(), timeout=90))
            assert "error" not in d, d["error"]
            return d
        except Exception:
            if attempt == 5:
                raise
            time.sleep(5 * (attempt + 1))

if not RAW.exists():
    out = {"fetched": datetime.date.today().isoformat()}
    for kind, (url, key) in LAYERS.items():
        where = f"DECISION_DATE>=DATE '{FIRST}-01-01' AND DECISION_DATE<DATE '{THIS + 1}-01-01'"
        total = post(url, where=where, returnCountOnly="true")["count"]
        rows, offset = [], 0
        while True:
            got = post(url, where=where, outFields=f"OBJECTID,{key},STATUS,DECISION_DATE", orderByFields="OBJECTID", resultOffset=offset,
                       resultRecordCount=1000, returnGeometry="true", outSR=4326, geometryPrecision=5, maxAllowableOffset=0.0002)["features"]
            if not got:
                break
            offset += len(got)
            for f in got:
                a, g = f["attributes"], f.get("geometry") or {}
                if "rings" in g:
                    ring = g["rings"][0]
                    pt = [sum(p[i] for p in ring) / len(ring) for i in (0, 1)]
                else:
                    pt = [g.get("x"), g.get("y")]
                pt = [v if isinstance(v, (int, float)) else None for v in pt]
                rows.append([a[key], a["STATUS"], a["DECISION_DATE"], *pt])
        assert abs(len(rows) - total) <= 0.002 * total, f"{kind}: {len(rows)} of {total}"
        out[kind] = rows
    RAW.parent.mkdir(exist_ok=True)
    RAW.write_text(json.dumps(out))
d = json.loads(RAW.read_text())

OUTCOMES = ["Approved", "Denied", "Withdrawn", "Dismissed"]
result = {"fetched": d["fetched"], "years": list(range(FIRST, THIS + 1)), "outcomes": OUTCOMES + ["Other"], "kinds": {}}
latest = 0
districts = {x["n"]: {"n": x["n"]} for x in CITY["districts"]}
for kind in LAYERS:
    cases = {}
    for i, (case, status, when, lon, lat) in enumerate(sorted(d[kind], key=lambda r: r[2])):
        cases[(case or "").strip() or f"row{i}"] = (status, when, lon, lat)     # the latest decision on a case wins
        latest = max(latest, when)
    by_year, per = C.defaultdict(C.Counter), C.Counter()
    for status, when, lon, lat in cases.values():
        year = (datetime.datetime(1970, 1, 1) + datetime.timedelta(milliseconds=when)).year
        by_year[year][status if status in OUTCOMES else "Other"] += 1
        per[district({"Longitude": lon, "Latitude": lat})] += 1
    result["kinds"][kind] = {"rows": len(d[kind]), "cases": len(cases), "unplaced": per[None],
                             "byYear": [[by_year[y][o] for o in OUTCOMES + ["Other"]] for y in result["years"]]}
    for n in districts:
        districts[n][kind] = per[n]
    assert sum(x[kind] for x in districts.values()) + per[None] == len(cases) == sum(map(sum, result["kinds"][kind]["byYear"]))
result["latest"] = (datetime.datetime(1970, 1, 1) + datetime.timedelta(milliseconds=latest)).date().isoformat()
result["districts"] = [districts[n] for n in sorted(districts)]
(HERE / "zoning.json").write_text(json.dumps(result, indent=1))
for k, v in result["kinds"].items():
    print(k, v)
print(result["latest"], result["districts"])
