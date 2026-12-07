#!/usr/bin/env python3
"""raw/fbi.json + raw/gateway-cities.json -> cities.json for /police/other-cities. Totals only."""
import json
from pathlib import Path

HERE = Path(__file__).parent
fbi = json.loads((HERE / "raw" / "fbi.json").read_text())
gw = json.loads((HERE / "raw" / "gateway-cities.json").read_text())
YEARS = fbi["years"]
assert YEARS == gw["years"]

def total(months, year):
    got = [v for m, v in months.items() if m.endswith(str(year))]
    assert len(got) == 12 and None not in got, (year, got)
    return sum(got)

agencies = {}
for key, a in fbi["agencies"].items():
    off = {o: {k: [total(v[k], y) for y in YEARS] for k in ("reports", "cleared")} for o, v in a["offenses"].items()}
    for kind, parts in (("V", ["HOM", "RPE", "ROB", "ASS"]), ("P", ["BUR", "LAR", "MVT"])):
        for i in range(len(YEARS)):
            s = sum(off[p]["reports"][i] for p in parts)
            assert abs(s - off[kind]["reports"][i]) <= 0.02 * off[kind]["reports"][i], (key, kind, i, s, off[kind]["reports"][i])
    # a month with no property crime at all would suggest the agency did not report that month
    assert all(a["offenses"]["P"]["reports"].values()), (key, "missing month?")
    staff = {k: [a["staff"][f"Male {k}"].get(str(y)) for y in YEARS] for k in ("Officers", "Civilians")}
    for k in staff:
        staff[k] = [None if m is None else m + a["staff"][f"Female {k}"][str(y)] for m, y in zip(staff[k], YEARS)]
    agencies[key] = {"ori": a["ori"], "name": a["name"], "offenses": off, "staff": staff,
                     "population": [a["population"][f"12-{y}"] for y in YEARS]}

spend = {}
for city in ("Beech Grove", "Lawrence", "Speedway", "Southport"):
    police = [[r for r in gw["rows"] if r[0] == y and r[1] == city and "POLICE" in r[2].upper()] for y in YEARS]
    spend[city] = [round(sum(r[4] for r in rs)) or None for rs in police]
    spend[city + " salaries and benefits"] = [round(sum(r[4] for r in rs if r[3] == "Personal Services")) or None for rs in police]
assert spend["Southport"] == [None] * len(YEARS), "Southport now reports a police line: show it"
assert not fbi["southportListed"], "the FBI now lists Southport police: add it"

out = {"fetched": {"fbi": fbi["fetched"], "gateway": gw["fetched"]}, "fbiRefreshed": fbi["refreshed"], "years": YEARS,
       "agencies": agencies, "spend": spend}
(HERE / "cities.json").write_text(json.dumps(out, indent=1))
for k, a in agencies.items():
    print(k, a["population"], a["staff"], a["offenses"]["V"], a["offenses"]["P"])
print(spend)
