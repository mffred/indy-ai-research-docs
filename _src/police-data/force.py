#!/usr/bin/env python3
"""raw/force-feed.json + force-points.json (fetch_force.py) -> force.json for /police/force-by-district.

Unit: a case with at least one report marked `uof` in the city's newer use-of-force table (the same unit as
the monthly chart on /police). Reports are placed by the city's rounded block address, because the table's
Geo_Council field follows an older map. District totals only."""
import json, collections as C
from pathlib import Path
from districts import CITY, district

HERE = Path(__file__).parent
d = json.loads((HERE / "raw" / "force-feed.json").read_text())
points = json.loads((HERE / "raw" / "force-points.json").read_text())
rows = [dict(zip(d["fields"], r)) for r in d["rows"]]
assert len(rows) == d["total"]
YEARS = [2023, 2024, 2025]

def place(r):
    number, _, street = (r["Gen_Address"] or "").partition(" ")
    p = points.get(f"{int(number) + 50} {street}|{r['Geo_Zip'] or ''}") if number.isdigit() and street else None
    return district({"Longitude": p[0], "Latitude": p[1]}) if p else None

cases = {}
for r in sorted((r for r in rows if r["uof"] and r["iOccYr"] in YEARS), key=lambda r: (r["iOccYr"], r["iOccMth"])):
    c = cases.setdefault(r["CaseNum"].strip().upper(), {"year": r["iOccYr"], "district": None, "injured": False})
    c["district"] = c["district"] or place(r)
    c["injured"] = c["injured"] or r["Sub_Injured"] == "Yes"

total = [sum(1 for c in cases.values() if c["year"] == y) for y in YEARS]
page = json.loads((HERE / "data.json").read_text())["feed"]
for y, n in zip(YEARS, total):
    other = page["uof"][page["years"].index(y)]
    assert abs(n - other) <= 0.01 * other, f"{y}: {n} cases here, {other} on /police"

census = {x["n"]: x for x in json.loads((HERE.parent / "census-data" / "data.json").read_text())["districts"]}
calls = {x["n"]: x["all"]["calls"] for x in json.loads((HERE / "response.json").read_text())["districts"]}

def tally(subset):
    return {"years": [sum(1 for c in subset if c["year"] == y) for y in YEARS], "cases": len(subset),
            "injured": sum(c["injured"] for c in subset)}

districts = [{"n": x["n"], "cities": x["cities"], "pop": census[x["n"]]["pop"][0], "calls": calls[x["n"]],
              **tally([c for c in cases.values() if c["district"] == x["n"]])} for x in sorted(CITY["districts"], key=lambda x: x["n"])]
unplaced = tally([c for c in cases.values() if c["district"] is None])
every = tally(list(cases.values()))
# how much of each district's total comes from its three busiest blocks (the blocks themselves are not saved)
by_block = C.defaultdict(C.Counter)
for r in rows:
    if r["uof"] and r["iOccYr"] in YEARS and place(r):
        by_block[place(r)][(r["Gen_Address"], r["Geo_Zip"])] += 1
for x in districts:
    x["topThree"] = round(sum(v for _, v in by_block[x["n"]].most_common(3)) / max(1, sum(by_block[x["n"]].values())), 3)
assert sum(x["cases"] for x in districts) + unplaced["cases"] == every["cases"] == sum(total)

# reports filed under other codes without a `uof` mark: firearm discharges and police dogs
other = {k: sum(1 for r in rows if r[k] and not r["uof"] and r["iOccYr"] in YEARS) for k in ("fd", "k9")}
out = {"fetched": d["fetched"], "years": YEARS, "otherCodes": other, "total": every, "unplaced": unplaced, "districts": districts,
       "calls": json.loads((HERE / "response.json").read_text())["all"]["calls"],
       "acs": json.loads((HERE.parent / "census-data" / "data.json").read_text())["acs"]}
(HERE / "force.json").write_text(json.dumps(out, indent=1))
print(every, unplaced)
for x in districts:
    print(x["n"], x["cities"], x["years"], x["cases"], x["injured"], round(1000 * x["cases"] / 3 / x["pop"], 2), round(1000 * x["years"][-1] / x["calls"], 1))
