#!/usr/bin/env python3
"""Longer history for the three city police pages -> city-history.json. Totals only.

Crime, clearances, population and police employees from the FBI Crime Data Explorer; police department
spending from Indiana Gateway (same download as fetch_gateway.py). A year is kept only if all 12 months were
reported. Beech Grove starts in 2020 because 2018 and 2019 are incomplete."""
import csv, io, json, importlib.util
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent

def load(name):   # reuse a fetch script's functions without running its download loop
    code = (HERE / name).read_text()
    cut = code.index("\nlisted = [") if "\nlisted = [" in code else code.index("\nrows = []")
    scope = {"__file__": str(HERE / name)}
    exec(code[:cut], scope)
    return scope

fbi, gw = load("fetch_fbi.py"), load("fetch_gateway.py")
START = {"Beech Grove": 2020, "Lawrence": 2017, "Speedway": 2017}
END = 2025
names = {a["ori"]: a["agency_name"] for l in fbi["get"]("agency/byStateAbbr/IN").values() for a in l}

spend = {c: {} for c in START}
for year in range(min(START.values()), END + 1):
    reader = csv.DictReader(io.StringIO(gw["download"](year)), delimiter="|", quoting=csv.QUOTE_NONE)
    found = [(gw["UNITS"][r["unit_name"]], r["department_name"].upper(), float(r["amount"] or 0))
             for r in reader if r["cnty_description"] == "Marion" and r["unit_name"] in gw["UNITS"]]
    for city in START:
        total = round(sum(v for c, dep, v in found if c == city and "POLICE" in dep))
        spend[city][year] = total or None

out = {"fetched": date.today().isoformat(), "end": END, "cities": {}}
for city, first in START.items():
    ori = fbi["AGENCIES"][city]
    years = list(range(first, END + 1))
    off = {}
    for code in fbi["OFFENSES"]:
        d = fbi["get"](f"summarized/agency/{ori}/{code}?from=01-{first}&to=12-{END}")
        for kind, label in (("reports", "Offenses"), ("cleared", "Clearances")):
            months = d["offenses"]["actuals"][f"{names[ori]} {label}"]
            got = [[months.get(f"{m:02d}-{y}") for m in range(1, 13)] for y in years]
            assert all(None not in g for g in got), (city, code, kind)
            off.setdefault(code, {})[kind] = [sum(g) for g in got]
        if code == "P":
            assert all(d["offenses"]["actuals"][f"{names[ori]} Offenses"].values()), (city, "month with no property crime")
            population = [d["populations"]["population"][names[ori]][f"12-{y}"] for y in years]
    staff = fbi["get"](f"pe/IN/{ori}?from={first}&to={END}")["actuals"]
    officers = []
    for y in years:
        m, f = staff["Male Officers"].get(str(y)), staff["Female Officers"].get(str(y))
        officers.append(None if m is None or f is None else m + f)
    out["cities"][city] = {"ori": ori, "years": years, "offenses": off, "population": population,
                           "officers": officers, "spend": [spend[city][y] for y in years]}

# the overlapping years must agree with the comparison page's data
now = json.loads((HERE / "cities.json").read_text())
for city, c in out["cities"].items():
    for code in ("V", "P"):
        assert c["offenses"][code]["reports"][-3:] == now["agencies"][city]["offenses"][code]["reports"], (city, code)
    assert c["spend"][-3:] == now["spend"][city], (city, "spending")
(HERE / "city-history.json").write_text(json.dumps(out, indent=1))
for city, c in out["cities"].items():
    print(city, c["years"][0], "\n  V", c["offenses"]["V"]["reports"], "\n  P", c["offenses"]["P"]["reports"],
          "\n  officers", c["officers"], "\n  spend", c["spend"], "\n  pop", c["population"])
