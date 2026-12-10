#!/usr/bin/env python3
"""raw/citations.json.gz (from fetch_citations.py) -> citations.json for /police/traffic-tickets. Totals only.

The table has one row per offense. Rows are grouped by citation number. Only rows typed "Traffic Citation" or
"Traffic Warning" are counted. A number with at least one citation row is a ticket; one with warning rows only
is a warning. District is the map point of the first row, on the current council map."""
import json, gzip, datetime, collections as C
from pathlib import Path
from districts import CITY, district

HERE = Path(__file__).parent
d = json.load(gzip.open(HERE / "raw" / "citations.json.gz", "rt"))
rows = [dict(zip(d["fields"], r)) for r in d["rows"]]
YEARS = [2024, 2025, 2026]
LAST = 2025                                              # newest complete year
TRAFFIC = ("Traffic Citation", "Traffic Warning")

def reason(r):
    code, desc = r["OffenseCode"] or "", (r["Violation_Desc"] or "").lower()
    if "speed" in desc: return "Speeding"
    if "intoxicat" in desc: return "Driving while intoxicated"
    if code.startswith("9-18"): return "License plate or registration"
    if code.startswith("9-24"): return "Driver's license (none, suspended or not carried)"
    if code.startswith("9-25"): return "No insurance"
    if "safety belt" in desc or "seat belt" in desc or "child restraint" in desc: return "Seat belt or child seat"
    if "telecommunications" in desc: return "Holding a phone"
    if "signal -" in desc or "stop sign" in desc or "red light" in desc or "lighted signal" in desc: return "Red light or stop sign"
    return "Other"

docs = {}
for r in sorted(rows, key=lambda r: r["OBJECTID"]):
    if r["CitationType"] not in TRAFFIC:
        continue
    x = docs.setdefault(r["CitationNumber"], {"year": r["iYear"], "race": r["Race"], "ticket": False, "reasons": set(),
                                              "district": district({"Longitude": r["Long"], "Latitude": r["Lat"]})})
    x["ticket"] |= r["CitationType"] == "Traffic Citation"
    x["reasons"].add(reason(r))
docs = list(docs.values())
by_year = {y: [x for x in docs if x["year"] == y] for y in YEARS}
assert sum(map(len, by_year.values())) == len(docs), "a citation outside the years shown"
now = by_year[LAST]

def split(xs):
    return {"all": len(xs), "tickets": sum(x["ticket"] for x in xs), "warnings": sum(not x["ticket"] for x in xs)}

REASONS = [k for k, _ in C.Counter(k for x in now for k in x["reasons"]).most_common() if k != "Other"] + ["Other"]
reasons = [{"name": k, "counts": [sum(k in x["reasons"] for x in by_year[y]) for y in YEARS]} for k in REASONS]
RACES = [("W", "White"), ("B", "Black"), ("A", "Asian"), ("I", "American Indian"), ("U", "Unknown")]
known = {c for c, _ in RACES}
race = [{"name": name, **split([x for x in now if (x["race"] if x["race"] in known else "U") == code])} for code, name in RACES]
assert sum(x["all"] for x in race) == len(now)
census = json.loads((HERE.parent / "census-data" / "data.json").read_text())
county_race = {k: v for k, v, _ in census["county"]["race"]}
districts = []
for x in sorted(CITY["districts"], key=lambda x: x["n"]):
    mine = [t for t in now if t["district"] == x["n"]]
    districts.append({"n": x["n"], "cities": x["cities"], **split(mine), "speeding": sum("Speeding" in t["reasons"] for t in mine)})
unplaced = split([t for t in now if t["district"] is None])
assert sum(x["all"] for x in districts) + unplaced["all"] == len(now)

latest = datetime.datetime.fromtimestamp(d["latest"] / 1000, datetime.timezone.utc).date().isoformat()
out = {"fetched": d["fetched"], "latest": latest, "years": YEARS, "last": LAST,
       "byYear": [split(by_year[y]) for y in YEARS], "reasons": reasons, "race": race,
       "countyRace": county_race, "acs": census["acs"], "districts": districts, "unplaced": unplaced,
       "rows": len(rows), "otherRows": sum(r["CitationType"] not in TRAFFIC for r in rows)}
(HERE / "citations.json").write_text(json.dumps(out, indent=1))
print(out["byYear"], unplaced, out["otherRows"])
for r in reasons: print(r)
for r in race: print(r, f'{r["all"]/len(now):.1%}')
print(county_race)
for x in districts: print(x)
