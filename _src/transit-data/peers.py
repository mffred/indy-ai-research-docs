#!/usr/bin/env python3
"""IndyGo next to agencies in urban areas of a similar size -> peers.json for /transit/other-cities.

Run: python3 _src/transit-data/peers.py   (delete raw/peers_*.json first to download fresh copies)
Sources, National Transit Database on data.transportation.gov:
- ekg5-frzt, annual metrics by agency, mode and type of service (boardings, hours, operating cost, urban area population).
- ccvf-fykn, 2024 reporter information (the population of each agency's service area, as the agency reports it).
The list of agencies is hand-picked: the main bus agency in each urban area of about 1 to 1.7 million people below.
Demand response (DR), vanpools (VP) and taxi service (DT) are left out."""
import collections, datetime, json, time, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
YEAR = "2025"
PEERS = {"50050": ("Indianapolis", "IndyGo"), "50008": ("Milwaukee", "Milwaukee County Transit System"), "40008": ("Charlotte", "CATS"),
         "50012": ("Cincinnati", "Metro (SORTA)"), "50016": ("Columbus", "COTA"), "70005": ("Kansas City", "KCATA"),
         "40004": ("Nashville", "WeGo"), "40040": ("Jacksonville", "JTA"), "40018": ("Louisville", "TARC"),
         "60017": ("Oklahoma City", "EMBARK"), "40003": ("Memphis", "MATA")}


def fetch(name, dataset, where):
    f = RAW / name
    if not f.exists():
        q = urllib.parse.urlencode({"$where": where, "$limit": 1000})
        for attempt in range(6):  # the service often answers "unavailable"
            try:
                data = urllib.request.urlopen(f"https://data.transportation.gov/resource/{dataset}.json?{q}", timeout=90).read()
                break
            except OSError:
                if attempt == 5:
                    raise
                time.sleep(25)
        RAW.mkdir(exist_ok=True)
        f.write_bytes(data)
    rows = json.loads(f.read_text())
    assert isinstance(rows, list) and 0 < len(rows) < 1000, f"{name}: bad response"
    return rows


ids = ",".join(f"'{i}'" for i in PEERS)
metrics = fetch("peers_metrics.json", "ekg5-frzt", f"report_year='{YEAR}' AND ntd_id in({ids})")
agency = {r["ntd_id"]: r for r in fetch("peers_agency.json", "ccvf-fykn", f"ntd_id in({ids})")}

sums, urban = collections.defaultdict(collections.Counter), {}
for r in metrics:
    urban[r["ntd_id"]] = int(r["primary_uza_population"])
    if r["mode"] in ("DR", "VP", "DT"):
        continue
    for k, f in (("trips", "unlinked_passenger_trips"), ("hours", "vehicle_revenue_hours"), ("cost", "total_operating_expenses")):
        sums[r["ntd_id"]][k] += float(r.get(f) or 0)
assert set(sums) == set(PEERS) == set(agency), "an agency is missing"
assert 6_400_000 < sums["50050"]["trips"] < 6_900_000, "IndyGo boardings differ from the monthly reports"

rows = [{"id": i, "city": c, "agency": a, "service": int(agency[i]["service_area_pop"]), "urban": urban[i],
         **{k: round(v) for k, v in sums[i].items()}} for i, (c, a) in PEERS.items()]
assert all(r["service"] > 100_000 and r["trips"] and r["hours"] and r["cost"] for r in rows)
out = {"year": int(YEAR), "serviceYear": 2024, "fetched": datetime.date.fromtimestamp((RAW / "peers_metrics.json").stat().st_mtime).isoformat(), "agencies": rows}
(HERE / "peers.json").write_text(json.dumps(out, indent=1))
for r in sorted(rows, key=lambda r: -r["trips"] / r["service"]):
    print(f'{r["city"]:14} service {r["service"]:>9,} urban {r["urban"]:>9,} per_service {r["trips"]/r["service"]:5.1f} per_urban {r["trips"]/r["urban"]:5.1f} hrs {r["hours"]/r["service"]:.2f} per_hr {r["trips"]/r["hours"]:5.1f} cost {r["cost"]/r["trips"]:5.2f}')
