#!/usr/bin/env python3
"""raw/crime.json.gz (from fetch_crime.py) -> crime.json for /police/crime. District totals only.

Counts are cases in the city's fuller NIBRS table, each with one offense class, placed by the map point the
incident table gives for the same case number. Rape is counted citywide only: those cases have no point, so it
is left out of the violent group to keep citywide and district figures on one basis. The build fails if any
kind is more than 5% away from the city's own yearly NIBRS summary table."""
import json, gzip, collections as C
from pathlib import Path
from districts import CITY, district

HERE = Path(__file__).parent
d = json.load(gzip.open(HERE / "raw" / "crime.json.gz", "rt"))
rows = [dict(zip(d["fields"], r)) for r in d["rows"]]
nibrs = [dict(zip(d["nibrsFields"], r)) for r in d["nibrs"]]
YEARS = d["years"]
assert len(rows) == sum(d["totals"].values())

LARCENY = ["23A", "23B", "23C", "23D", "23E", "23F", "23G", "23H"]
KINDS = [("violent", "Homicide", ["09A"]), ("violent", "Aggravated assault", ["13A"]), ("violent", "Robbery", ["120"]),
         ("property", "Burglary", ["220"]), ("property", "Theft (larceny)", LARCENY),
         ("property", "Motor vehicle theft", ["240"]), ("property", "Arson", ["200"])]
KIND = {"N" + c: (g, name) for g, name, codes in KINDS for c in codes}
GROUPS = ("violent", "property")

RAPE = ("N11A", "N11B", "N11C")                    # the FBI's rape definition; fondling (11D) is not in it
# a handful of case numbers repeat: keep one row each, a counted offense first
one = {}
for r in sorted(rows, key=lambda r: r["NIBRSClassCode"] not in KIND and r["NIBRSClassCode"] not in RAPE):
    one.setdefault(r["CaseNum"], r)
# the table is IMPD's; drop the few cases the incident table files under another agency
impd = [r for r in one.values() if r["Agency"] in ("IMPD", None)]
rape = [sum(1 for r in impd if r["iOccYr"] == y and r["NIBRSClassCode"] in RAPE) for y in YEARS]
repeated = [y for y in YEARS if all(n["Nov"] == n["Dec"] for n in nibrs if n["iOccYr"] == y)]
kept = [r for r in impd if r["NIBRSClassCode"] in KIND]

kinds = []
for group, name, codes in KINDS:
    mine = [sum(1 for r in kept if r["iOccYr"] == y and KIND[r["NIBRSClassCode"]][1] == name) for y in YEARS]
    city = [sum(n["Total"] for n in nibrs if n["iOccYr"] == y and n["NIBRSClassIBRcode"] in codes) for y in YEARS]
    for y, a, b in zip(YEARS, mine, city):
        assert abs(a - b) <= 0.05 * b, f"{name} {y}: {a} incident rows vs {b} in the city's summary"
    kinds.append({"group": group, "name": name, "counts": mine, "summary": city})
sex = [sum(n["Total"] for n in nibrs if n["iOccYr"] == y and n["NIBRSClassIBRcode"] == "11") for y in YEARS]

by_d = C.defaultdict(C.Counter)
for r in kept:
    by_d[district(r)][(KIND[r["NIBRSClassCode"]][0], r["iOccYr"])] += 1
census = {x["n"]: x for x in json.loads((HERE.parent / "census-data" / "data.json").read_text())["districts"]}
districts = [{"n": x["n"], "cities": x["cities"], "pop": census[x["n"]]["pop"][0],
              **{g: [by_d[x["n"]][(g, y)] for y in YEARS] for g in GROUPS}} for x in sorted(CITY["districts"], key=lambda x: x["n"])]
totals = {g: [sum(k["counts"][i] for k in kinds if k["group"] == g) for i in range(len(YEARS))] for g in GROUPS}
unplaced = {g: [by_d[None][(g, y)] for y in YEARS] for g in GROUPS}
for g in GROUPS:
    for i in range(len(YEARS)):
        assert sum(x[g][i] for x in districts) + unplaced[g][i] == totals[g][i]

out = {"fetched": d["fetched"], "years": YEARS, "reports": [d["totals"][str(y)] for y in YEARS],
       "impd": [sum(1 for r in impd if r["iOccYr"] == y) for y in YEARS],
       "kinds": kinds, "rape": rape, "summaryRepeats": repeated, "totals": totals, "unplaced": unplaced, "sexOffensesInSummary": sex,
       "acs": json.loads((HERE.parent / "census-data" / "data.json").read_text())["acs"], "districts": districts}
(HERE / "crime.json").write_text(json.dumps(out, indent=1))
print(totals, unplaced, sex, out["impd"], "rape", rape, "Nov=Dec", repeated)
for k in kinds:
    print(k["name"], k["counts"], k["summary"])
for x in districts:
    print(x["n"], x["pop"], x["cities"], x["violent"], x["property"], round(1000 * x["violent"][2] / x["pop"], 1), round(1000 * x["property"][2] / x["pop"], 1))
