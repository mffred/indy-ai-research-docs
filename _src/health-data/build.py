#!/usr/bin/env python3
"""Health estimates by council district -> data.json for /health.

Run: python3 _src/health-data/build.py   (delete raw/ first to download fresh copies)
Sources:
- CDC PLACES, census tract data, 2025 release (data.cdc.gov dataset cwsq-ngmh). Model-based estimates, not counts.
- 2020 Census blocks with population and internal points, from Census TIGERweb (same as census-data/build.py).
Method: a district's figure is the average of its tracts' estimates, weighted by the adults of each tract who live
in the district (the tract's adults times the share of its 2020 population in blocks inside the district).
The county figure is the same average over every tract."""
import collections, datetime, json, sys, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "police-data"))
from districts import district  # noqa: E402

RAW = HERE / "raw"
PLACES = "https://data.cdc.gov/resource/cwsq-ngmh.json"
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/tigerWMS_Census2020/MapServer/10/query"
# measure id, short label, what the figure counts
MEASURES = [
    ("DIABETES", "Diabetes", "Adults who have been told they have diabetes"),
    ("BPHIGH", "High blood pressure", "Adults who have been told they have high blood pressure"),
    ("CASTHMA", "Asthma", "Adults who have asthma now"),
    ("OBESITY", "Obesity", "Adults with a body mass index of 30 or more"),
    ("MHLTH", "Frequent mental distress", "Adults whose mental health was not good on 14 or more of the past 30 days"),
    ("CSMOKING", "Smoking", "Adults who smoke cigarettes now"),
    ("ACCESS2", "No health insurance", "Adults aged 18 to 64 with no health insurance"),
    ("CHECKUP", "Yearly checkup", "Adults who had a routine checkup in the past year"),
    ("DENTAL", "Dental visit", "Adults who saw a dentist in the past year"),
    ("FOODINSECU", "Food insecurity", "Adults who ran short of food, or money for it, in the past year"),
    ("LACKTRPT", "No ride", "Adults who went without something in the past year because they had no reliable transportation"),
]


def cached(name, fetch):
    f = RAW / name
    if not f.exists():
        RAW.mkdir(exist_ok=True)
        f.write_text(json.dumps(fetch()))
    return json.loads(f.read_text())


def places():
    ids = ",".join(f"'{m[0]}'" for m in MEASURES)
    q = urllib.parse.urlencode({"$where": f"countyfips='18097' AND measureid in({ids}) AND datavaluetypeid='CrdPrv'",
                                "$select": "locationid,measureid,year,data_value,totalpop18plus", "$limit": 20000})
    return json.load(urllib.request.urlopen(PLACES + "?" + q, timeout=120))


def blocks():
    out, off = [], 0
    while True:
        q = urllib.parse.urlencode({"where": "STATE='18' AND COUNTY='097'", "outFields": "GEOID,POP100,INTPTLAT,INTPTLON",
                                    "returnGeometry": "false", "f": "json", "resultOffset": off, "resultRecordCount": 5000, "orderByFields": "GEOID"})
        d = json.load(urllib.request.urlopen(TIGER + "?" + q, timeout=120))
        out += [x["attributes"] for x in d["features"]]
        if not d.get("exceededTransferLimit") and len(d["features"]) < 5000:
            return out
        off += 5000


tract_pop, overlap = collections.Counter(), collections.Counter()
for b in cached("blocks2020.json", blocks):
    pop, tract = b["POP100"] or 0, b["GEOID"][:11]
    tract_pop[tract] += pop
    n = district({"Longitude": float(b["INTPTLON"]), "Latitude": float(b["INTPTLAT"])}) if pop else None
    if n:
        overlap[tract, n] += pop
assert sum(tract_pop.values()) == 977203, "2020 county population"

values, adults, years = collections.defaultdict(dict), {}, {}
for r in cached("places.json", places):
    values[r["measureid"]][r["locationid"]] = float(r["data_value"])
    adults[r["locationid"]] = int(r["totalpop18plus"])
    years[r["measureid"]] = int(r["year"])
assert len(values) == len(MEASURES) and len(adults) > 240, f"{len(values)} measures, {len(adults)} tracts"
assert set(adults) <= set(tract_pop), "PLACES tracts don't match the 2020 Census tracts"

measures = []
for mid, label, meaning in MEASURES:
    v = values[mid]
    county = sum(v[t] * adults[t] for t in v) / sum(adults[t] for t in v)
    by_district = []
    for n in range(1, 26):
        weights = {t: adults[t] * overlap[t, n] / tract_pop[t] for t in v if overlap[t, n]}
        by_district.append(round(sum(v[t] * w for t, w in weights.items()) / sum(weights.values()), 1))
    measures.append({"id": mid, "label": label, "meaning": meaning, "year": years[mid], "county": round(county, 1), "districts": by_district})

(HERE / "data.json").write_text(json.dumps({"fetched": datetime.date.fromtimestamp((RAW / "places.json").stat().st_mtime).isoformat(), "release": 2025, "tracts": len(adults), "measures": measures}, indent=1))
for m in measures:
    d = m["districts"]
    print(f'{m["label"]:<26} {m["year"]} county {m["county"]:5.1f}  low D{d.index(min(d)) + 1} {min(d):5.1f}  high D{d.index(max(d)) + 1} {max(d):5.1f}  D19 {d[18]}')
