#!/usr/bin/env python3
"""Download the FBI Crime Data Explorer's monthly offense and clearance counts for IMPD and the Marion County
city police departments, to raw/fbi.json, for /police/other-cities. Counts only. The same endpoints feed the
public site at cde.ucr.cjis.gov and need no key."""
import json, urllib.request
from datetime import date
from pathlib import Path

BASE = "https://cde.ucr.cjis.gov/LATEST"
RAW = Path(__file__).parent / "raw"
YEARS = (2023, 2024, 2025)
AGENCIES = {"IMPD": "INIPD0000", "Beech Grove": "IN0490100", "Lawrence": "IN0490200", "Speedway": "IN0490300"}
OFFENSES = ["V", "P", "HOM", "RPE", "ROB", "ASS", "BUR", "LAR", "MVT"]

def get(path):
    for attempt in range(4):
        try:
            return json.load(urllib.request.urlopen(f"{BASE}/{path}", timeout=120))
        except Exception:
            if attempt == 3:
                raise

listed = [a for county in get("agency/byStateAbbr/IN").values() for a in county]
names = {a["ori"]: a["agency_name"] for a in listed}
out = {"fetched": date.today().isoformat(), "years": YEARS, "agencies": {}, "southportListed": any("Southport" in n for n in names.values())}
for key, ori in AGENCIES.items():
    name, data = names[ori], {}
    for offense in OFFENSES:
        d = get(f"summarized/agency/{ori}/{offense}?from=01-{YEARS[0]}&to=12-{YEARS[-1]}")
        data[offense] = {"reports": d["offenses"]["actuals"][f"{name} Offenses"], "cleared": d["offenses"]["actuals"][f"{name} Clearances"]}
        out["refreshed"] = d["cde_properties"]["last_refresh_date"]["UCR"]
    staff = get(f"pe/IN/{ori}?from={YEARS[0]}&to={YEARS[-1]}")["actuals"]
    out["agencies"][key] = {"ori": ori, "name": name, "offenses": data, "population": d["populations"]["population"].get(name), "staff": staff}
RAW.mkdir(exist_ok=True)
(RAW / "fbi.json").write_text(json.dumps(out))
for key, a in out["agencies"].items():
    print(key, {y: sum(v for m, v in a["offenses"]["V"]["reports"].items() if m.endswith(str(y))) for y in YEARS},
          {y: sum(v for m, v in a["offenses"]["P"]["reports"].items() if m.endswith(str(y))) for y in YEARS})
