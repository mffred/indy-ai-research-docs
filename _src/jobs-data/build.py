#!/usr/bin/env python3
"""Where Marion County's jobs are, by council district and distance to a bus -> data.json for /jobs.

Run: python3 _src/transit-data/build.py && python3 _src/jobs-data/build.py
Sources:
- Census LEHD LODES version 8, workplace file for Indiana, all jobs, 2024: job counts by 2020 census block.
  Delete raw/ to download a fresh copy.
- 2020 Census blocks with internal points, from Census TIGERweb (same as census-data/build.py).
- Bus stops from transit-data/build.py (it writes transit-data/raw/stops.json).
- Working residents per district from census/data.json (American Community Survey).
Method: each block's jobs go to the district containing its internal point. A job is "near" a stop if that
point is within a quarter mile, straight line."""
import collections, csv, datetime, gzip, io, json, math, sys, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "police-data"))
from districts import district  # noqa: E402

RAW = HERE / "raw"
YEAR = 2024
LODES = f"https://lehd.ces.census.gov/data/lodes/LODES8/in/wac/in_wac_S000_JT00_{YEAR}.csv.gz"
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/tigerWMS_Census2020/MapServer/10/query"
QUARTER_MILE = 402.3  # meters
INDUSTRIES = ["Farming", "Mining", "Utilities", "Construction", "Manufacturing", "Wholesale", "Retail",
              "Transportation and warehouses", "Information", "Finance and insurance", "Real estate",
              "Professional and technical", "Company headquarters", "Office support and temp agencies", "Education",
              "Health care and social services", "Arts and recreation", "Hotels and restaurants", "Other services", "Government"]


def blocks():
    f = RAW / "blocks2020.json"
    if not f.exists():
        out, off = [], 0
        while True:
            q = urllib.parse.urlencode({"where": "STATE='18' AND COUNTY='097'", "outFields": "GEOID,POP100,INTPTLAT,INTPTLON",
                                        "returnGeometry": "false", "f": "json", "resultOffset": off, "resultRecordCount": 5000, "orderByFields": "GEOID"})
            d = json.load(urllib.request.urlopen(TIGER + "?" + q, timeout=120))
            out += [x["attributes"] for x in d["features"]]
            if not d.get("exceededTransferLimit") and len(d["features"]) < 5000:
                break
            off += 5000
        f.write_text(json.dumps(out))
    return {b["GEOID"]: (float(b["INTPTLON"]), float(b["INTPTLAT"])) for b in json.loads(f.read_text())}


def jobs():
    f = RAW / LODES.rsplit("/", 1)[1]
    if not f.exists():
        f.write_bytes(urllib.request.urlopen(LODES, timeout=120).read())
    with gzip.open(f, "rt") as fh:
        return [r for r in csv.DictReader(fh) if r["w_geocode"].startswith("18097")]


RAW.mkdir(exist_ok=True)
stops = json.loads((HERE.parent / "transit-data" / "raw" / "stops.json").read_text())
K = math.cos(math.radians(39.8))
xy = lambda lon, lat: (lon * 111320 * K, lat * 110950)
CELL = 500


def grid(points):
    g = collections.defaultdict(list)
    for p in points:
        x, y = xy(*p)
        g[int(x // CELL), int(y // CELL)].append((x, y))
    return g


def near(g, x, y):
    cx, cy = int(x // CELL), int(y // CELL)
    return any(math.hypot(x - a, y - b) <= QUARTER_MILE
               for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in g.get((cx + i, cy + j), ()))


any_g, freq_g = grid(stops["served"]), grid(stops["frequent"])
where = blocks()
county, dist = collections.Counter(), collections.defaultdict(collections.Counter)
dist_ind = collections.defaultdict(collections.Counter)
ind = [collections.Counter() for _ in INDUSTRIES]
unplaced = 0
for r in jobs():
    lon, lat = where[r["w_geocode"]]
    x, y = xy(lon, lat)
    n_jobs, high = int(r["C000"]), int(r["CE03"])
    by_ind = [int(r[f"CNS{i:02d}"]) for i in range(1, 21)]
    assert sum(by_ind) == n_jobs == int(r["CE01"]) + int(r["CE02"]) + high, r["w_geocode"]
    is_any, is_freq = near(any_g, x, y), near(freq_g, x, y)
    row = {"jobs": n_jobs, "high": high, "any": n_jobs * is_any, "frequent": n_jobs * is_freq,
           "highFrequent": high * is_freq, "lowFrequent": (n_jobs - high) * is_freq}
    county.update(row)
    for i, v in enumerate(by_ind):
        ind[i].update({"jobs": v, "frequent": v * is_freq})
    n = district({"Longitude": lon, "Latitude": lat})
    if n:
        dist[n].update(row)
        for i, v in enumerate(by_ind):
            dist_ind[n][i] += v
    else:
        unplaced += n_jobs
assert 500_000 < county["jobs"] < 900_000, county["jobs"]
assert len(dist) == 25 and unplaced < county["jobs"] * .01, unplaced

census = json.loads((HERE.parent.parent / "census" / "data.json").read_text())
workers = {int(d["n"]): d["workers"][0] for d in census["districts"]}
districts = []
for n in range(1, 26):
    d = dist[n]
    top, top_jobs = dist_ind[n].most_common(1)[0]
    districts.append({"n": n, "jobs": d["jobs"], "workers": workers[n], "high": d["high"], "frequent": d["frequent"], "any": d["any"],
                      "top": INDUSTRIES[top], "topJobs": top_jobs})
industries = sorted(({"name": name, "jobs": c["jobs"], "frequent": c["frequent"]} for name, c in zip(INDUSTRIES, ind)), key=lambda i: -i["jobs"])
out = {"year": YEAR, "fetched": datetime.date.fromtimestamp((RAW / LODES.rsplit("/", 1)[1]).stat().st_mtime).isoformat(), "acs": census["acs"], "county": dict(county), "unplaced": unplaced,
       "districts": districts, "industries": industries}
(HERE / "data.json").write_text(json.dumps(out, indent=1))

c = county
print(f"jobs {c['jobs']:,}; over $40k {c['high'] / c['jobs']:.0%}; near any {c['any'] / c['jobs']:.0%}; near frequent {c['frequent'] / c['jobs']:.0%}; "
      f"higher-pay near frequent {c['highFrequent'] / c['high']:.0%}, lower-pay {c['lowFrequent'] / (c['jobs'] - c['high']):.0%}; unplaced {unplaced:,}")
for d in sorted(districts, key=lambda d: -d["jobs"]):
    print(f"  D{d['n']:>2} jobs {d['jobs']:>7,} per100 {100 * d['jobs'] / d['workers']:5.0f} freq {d['frequent'] / d['jobs']:4.0%} high {d['high'] / d['jobs']:4.0%} {d['top']} {d['topJobs']:,}")
for i in industries[:8]:
    print(f"  {i['name']:<34}{i['jobs']:>7,} {i['frequent'] / i['jobs']:.0%}")
