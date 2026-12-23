#!/usr/bin/env python3
"""Who lives near an IndyGo bus stop, and how often the bus comes -> data.json for /transit.

Run: python3 _src/transit-data/build.py   (delete raw/ first to download fresh copies)
Sources:
- IndyGo's GTFS schedule file (realtime.indygo.net). IndyGo's developer page returned "not found" on
  2026-12-10, so its terms of use were not read. Only summaries are published, not the file.
- 2020 Census blocks with population and internal points, from Census TIGERweb (same as census-data/build.py).
Method: a block counts as near a stop if its internal point is within a quarter mile, straight line.
A stop is "frequent" if at least 48 buses, all routes added, leave it from 7 a.m. to 7 p.m. on the sample
weekday, which averages one every 15 minutes or better."""
import collections, csv, io, json, math, sys, urllib.parse, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "police-data"))
from districts import district  # noqa: E402

RAW = HERE / "raw"
GTFS_URL = "https://realtime.indygo.net/InfoPoint/gtfs-zip.ashx"
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/tigerWMS_Census2020/MapServer/10/query"
DAY = "20261209"  # a Wednesday with no holiday
START, END, FREQUENT = 7 * 60, 19 * 60, 48
QUARTER_MILE = 402.3  # meters
COUNTY_POP = 977203  # 2020 Census, Marion County


def gtfs():
    f = RAW / "google_transit.zip"
    if not f.exists():
        RAW.mkdir(exist_ok=True)
        f.write_bytes(urllib.request.urlopen(GTFS_URL, timeout=120).read())
    z = zipfile.ZipFile(f)
    return lambda name: list(csv.DictReader(io.TextIOWrapper(z.open(name), "utf-8-sig")))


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
        RAW.mkdir(exist_ok=True)
        f.write_text(json.dumps(out))
    return json.loads(f.read_text())


table = gtfs()
info = table("feed_info.txt")[0]
assert info["feed_start_date"] <= DAY <= info["feed_end_date"], f"pick a new DAY: the feed covers {info['feed_start_date']} to {info['feed_end_date']}"
assert not table("frequencies.txt"), "the feed now uses frequencies.txt, which this script ignores"
# This feed has no calendar.txt: every service day is listed in calendar_dates.txt
services = {r["service_id"] for r in table("calendar_dates.txt") if r["date"] == DAY and r["exception_type"] == "1"}
trips = {t["trip_id"]: t for t in table("trips.txt") if t["service_id"] in services}
assert len(trips) > 500, f"only {len(trips)} trips on {DAY}"
times = [r for r in table("stop_times.txt") if r["trip_id"] in trips]
last_seq = collections.defaultdict(int)
for r in times:
    last_seq[r["trip_id"]] = max(last_seq[r["trip_id"]], int(r["stop_sequence"]))

by_stop = collections.Counter()    # (stop, route, direction) -> daytime departures
by_route = collections.Counter()   # (route, direction, stop) -> daytime departures
served = set()                     # stops where you can board at any hour of the day
counted = set()                    # (trip, stop): a bus that loops past a stop twice counts once
repeats = 0
for r in times:
    t = trips[r["trip_id"]]
    if r["pickup_type"] == "1" or int(r["stop_sequence"]) == last_seq[r["trip_id"]]:
        continue  # nobody can board here
    served.add(r["stop_id"])
    h, m, _ = (int(x) for x in r["departure_time"].split(":"))
    if START <= h * 60 + m < END:
        if (r["trip_id"], r["stop_id"]) in counted:
            repeats += 1
            continue
        counted.add((r["trip_id"], r["stop_id"]))
        by_stop[r["stop_id"], t["route_id"], t["direction_id"]] += 1
        by_route[t["route_id"], t["direction_id"], r["stop_id"]] += 1

stops = {s["stop_id"]: (float(s["stop_lon"]), float(s["stop_lat"])) for s in table("stops.txt")}
# A stop is one pole on one side of the street, so routes that share it add up, whatever each calls its direction.
# A route that lists both its directions at one pole (a turnaround) counts only the busier one.
per_route = collections.defaultdict(int)
for (s, route, _), n in by_stop.items():
    per_route[s, route] = max(per_route[s, route], n)
total = collections.Counter()
for (s, _), n in per_route.items():
    total[s] += n
frequent = {s for s, n in total.items() if n >= FREQUENT}

# stops in a grid of cells about 500 m across, so each block only checks its neighbors
K = math.cos(math.radians(39.8))
xy = lambda lon, lat: (lon * 111320 * K, lat * 110950)
CELL = 500


def grid(ids):
    g = collections.defaultdict(list)
    for i in ids:
        x, y = xy(*stops[i])
        g[int(x // CELL), int(y // CELL)].append((x, y))
    return g


def near(g, x, y):
    cx, cy = int(x // CELL), int(y // CELL)
    return any(math.hypot(x - a, y - b) <= QUARTER_MILE
               for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in g.get((cx + i, cy + j), ()))


any_g, freq_g = grid(served), grid(frequent)
# for jobs-data/build.py
(RAW / "stops.json").write_text(json.dumps({"served": [stops[i] for i in sorted(served)], "frequent": [stops[i] for i in sorted(frequent)]}))
county = collections.Counter()
dist = collections.defaultdict(collections.Counter)
for b in blocks():
    pop = b["POP100"] or 0
    if not pop:
        continue
    lon, lat = float(b["INTPTLON"]), float(b["INTPTLAT"])
    x, y = xy(lon, lat)
    row = {"pop": pop, "any": pop if near(any_g, x, y) else 0, "frequent": pop if near(freq_g, x, y) else 0}
    county.update(row)
    n = district({"Longitude": lon, "Latitude": lat})
    if n:
        dist[n].update(row)
assert county["pop"] == COUNTY_POP, f"block population {county['pop']:,}"
assert len(dist) == 25

census = json.loads((HERE.parent.parent / "census" / "data.json").read_text())
transit_commute = {int(d["n"]): next(c[1] for c in d["commute"] if c[0] == "Public transit") for d in census["districts"]}

routes = []
for r in table("routes.txt"):
    # busiest boarding stop in each direction, so short trips and branches don't distort the count
    best = collections.defaultdict(int)
    for (route, direction, _), n in by_route.items():
        if route == r["route_id"]:
            best[direction] = max(best[direction], n)
    if best:
        routes.append({"route": r["route_short_name"], "name": r["route_long_name"],
                       "minutes": round((END - START) / (sum(best.values()) / len(best)))})
routes.sort(key=lambda r: (r["minutes"], r["route"]))

out = {"feedStart": info["feed_start_date"], "feedEnd": info["feed_end_date"], "day": DAY, "fetched": "2026-12-10",
       "acs": census["acs"], "stops": len(served), "frequentStops": len(frequent),
       "county": {k: county[k] for k in ("pop", "any", "frequent")},
       "unplaced": county["pop"] - sum(d["pop"] for d in dist.values()),
       "districts": [{"n": n, **{k: dist[n][k] for k in ("pop", "any", "frequent")}, "commute": transit_commute[n]} for n in sorted(dist)],
       "routes": routes}
(HERE / "data.json").write_text(json.dumps(out, indent=1))

c = out["county"]
print(f"repeat visits skipped: {repeats}")
print(f"stops {out['stops']}, frequent {out['frequentStops']}; county {c['pop']:,}: near any {c['any'] / c['pop']:.1%}, near frequent {c['frequent'] / c['pop']:.1%}; unplaced {out['unplaced']:,}")
for d in sorted(out["districts"], key=lambda d: d["frequent"] / d["pop"]):
    print(f"  D{d['n']:>2} pop {d['pop']:>6,} any {d['any'] / d['pop']:5.0%} frequent {d['frequent'] / d['pop']:5.0%} commute {d['commute']:.1%}")
for r in routes:
    print(f"  {r['route']:>4} {r['name']:<35} {r['minutes']} min")
