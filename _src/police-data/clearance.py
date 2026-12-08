#!/usr/bin/env python3
"""raw/crime.json.gz (from fetch_crime.py) + crime.json -> clearance.json for /police/clearance. Totals only.

Same reports as /police/crime (run crime.py first). "Cleared" is the FBI's meaning: cleared by arrest or by
exceptional means. A filed warrant with no arrest recorded is shown on its own and not counted as cleared.
The status is whatever the table showed on the day it was downloaded."""
import json, gzip, collections as C
from pathlib import Path
from districts import district

HERE = Path(__file__).parent
d = json.load(gzip.open(HERE / "raw" / "crime.json.gz", "rt"))
crime = json.loads((HERE / "crime.json").read_text())
assert d["fetched"] == crime["fetched"], "run crime.py first"
rows = [dict(zip(d["fields"], r)) for r in d["rows"]]
RAPE = ("N11A", "N11B", "N11C")
YEARS = crime["years"]
OUTCOME = {"Cleared by Arrest/Summons/UTT/Emergency Detention": "arrest",
           "Cleared by Arrest/Summons/UTT/Immediate Detention": "arrest",
           "Exceptionally Cleared": "exceptional", "Warrant Filed": "warrant", "Active- Open": "open"}
OUTCOMES = ["arrest", "exceptional", "warrant", "open"]
CODE = {"N09A": "Homicide", "N13A": "Aggravated assault", "N120": "Robbery", "N220": "Burglary",
        "N240": "Motor vehicle theft", "N200": "Arson", **{f"N23{c}": "Theft (larceny)" for c in "ABCDEFGH"}}
GROUP = {k["name"]: k["group"] for k in crime["kinds"]}

one = {}                                                     # same de-duplication as crime.py
for r in sorted(rows, key=lambda r: r["NIBRSClassCode"] not in CODE and r["NIBRSClassCode"] not in RAPE):
    one.setdefault(r["CaseNum"], r)
impd = [r for r in one.values() if r["Agency"] in ("IMPD", None)]
kept = [dict(r, kind=CODE[r["NIBRSClassCode"]]) for r in impd if r["NIBRSClassCode"] in CODE]
unknown = {r["Disposition"] for r in kept} - set(OUTCOME)
assert not unknown, f"new case statuses, decide how to count them: {unknown}"

def tally(subset):
    c = C.Counter(OUTCOME[r["Disposition"]] for r in subset)
    return {"reports": len(subset), **{o: c[o] for o in OUTCOMES}}

kinds = []
for k in crime["kinds"]:
    per = [tally([r for r in kept if r["kind"] == k["name"] and r["iOccYr"] == y]) for y in YEARS]
    assert [p["reports"] for p in per] == k["counts"], f"{k['name']}: counts differ from the crime page"
    kinds.append({"group": k["group"], "name": k["name"], "years": per})
groups = {g: [tally([r for r in kept if GROUP[r["kind"]] == g and r["iOccYr"] == y]) for y in YEARS] for g in ("violent", "property")}
shop = tally([r for r in kept if r["NIBRSClassCode"] == "N23C" and r["iOccYr"] == YEARS[-1]])

latest = [r for r in kept if r["iOccYr"] == YEARS[-1]]
by_d = C.defaultdict(list)
for r in latest:
    by_d[district(r)].append(r)
districts = [{"n": x["n"], **{g: tally([r for r in by_d[x["n"]] if GROUP[r["kind"]] == g]) for g in groups}} for x in crime["districts"]]
for g in groups:
    assert [x[g]["reports"] for x in districts] == [x[g][-1] for x in crime["districts"]], "district counts differ from the crime page"

rape = [tally([r for r in impd if r["NIBRSClassCode"] in RAPE and r["iOccYr"] == y]) for y in YEARS]
assert [t["reports"] for t in rape] == crime["rape"]

out = {"fetched": d["fetched"], "years": YEARS, "rape": rape, "groups": groups, "kinds": kinds, "shoplifting": shop, "districts": districts}
(HERE / "clearance.json").write_text(json.dumps(out, indent=1))
pc = lambda t: round(100 * (t["arrest"] + t["exceptional"]) / t["reports"], 1) if t["reports"] else None
for g, v in groups.items():
    print(g, [pc(t) for t in v], v[-1])
for k in kinds:
    print(k["name"], [pc(t) for t in k["years"]])
print("shoplifting", pc(shop), shop)
for x in districts:
    print(x["n"], x["violent"]["reports"], pc(x["violent"]), x["property"]["reports"], pc(x["property"]))
