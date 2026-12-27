#!/usr/bin/env python3
"""IndyGo route lines and service details from the schedule file build.py downloaded -> routes.json for the /transit map.

Run after build.py: python3 _src/transit-data/routes.py
Uses the shapes of trips scheduled on build.py's sample weekday, simplified to about 25 meters."""
import collections, csv, datetime, io, json, math, re, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
day = json.loads((HERE / "data.json").read_text())
z = zipfile.ZipFile(HERE / "raw" / "google_transit.zip")
table = lambda n: list(csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig")))

services = {r["service_id"] for r in table("calendar_dates.txt") if r["date"] == day["day"] and r["exception_type"] == "1"}
short = {r["route_id"]: r["route_short_name"] for r in table("routes.txt")}
used = collections.defaultdict(set)
for t in table("trips.txt"):
    if t["service_id"] in services:
        used[short[t["route_id"]]].add(t["shape_id"])
pts = collections.defaultdict(list)
for r in table("shapes.txt"):
    pts[r["shape_id"]].append((int(r["shape_pt_sequence"]), float(r["shape_pt_lon"]), float(r["shape_pt_lat"])))

K = math.cos(math.radians(39.8))


def simplify(line, tol=25):
    """Douglas-Peucker on (lon, lat), tolerance in meters."""
    if len(line) < 3:
        return line
    xy = lambda p: (p[0] * 111320 * K, p[1] * 110950)
    (ax, ay), (bx, by) = xy(line[0]), xy(line[-1])
    dx, dy = bx - ax, by - ay
    size = dx * dx + dy * dy

    def off(p):
        x, y = xy(p)
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / size)) if size else 0
        return math.hypot(x - ax - t * dx, y - ay - t * dy)
    i = max(range(1, len(line) - 1), key=lambda i: off(line[i]))
    if off(line[i]) <= tol:
        return [line[0], line[-1]]
    return simplify(line[:i + 1], tol)[:-1] + simplify(line[i:], tol)


# Service details: the same sample weekday, plus the Saturday and Sunday after it.
calendar = table("calendar_dates.txt")
trips = table("trips.txt")
times = collections.defaultdict(list)
for r in table("stop_times.txt"):
    times[r["trip_id"]].append((int(r["stop_sequence"]), r["departure_time"], r["stop_id"], r["pickup_type"]))


def service(date):
    on = {r["service_id"] for r in calendar if r["date"] == date and r["exception_type"] == "1"}
    assert on, f"no service listed for {date}"
    n, starts, stops, at = collections.Counter(), collections.defaultdict(list), collections.defaultdict(set), collections.Counter()
    for t in trips:
        if t["service_id"] not in on:
            continue
        route, rows, seen = short[t["route_id"]], sorted(times[t["trip_id"]]), set()
        n[route] += 1
        h, m, _ = (int(x) for x in rows[0][1].split(":"))
        starts[route].append(h * 60 + m)
        for seq, dep, stop, pickup in rows:
            if pickup == "1" or seq == rows[-1][0]:
                continue
            stops[route].add(stop)
            h, m, _ = (int(x) for x in dep.split(":"))
            if 7 * 60 <= h * 60 + m < 19 * 60 and stop not in seen:
                seen.add(stop)
                at[route, t["direction_id"], stop] += 1
    every = {}
    for route in n:
        best = collections.defaultdict(int)
        for (r, direction, _), c in at.items():
            if r == route:
                best[direction] = max(best[direction], c)
        if best:
            every[route] = round(720 / (sum(best.values()) / len(best)))
    return n, starts, stops, every


when = datetime.datetime.strptime(day["day"], "%Y%m%d")
assert when.weekday() == 2, "the sample day should be a Wednesday"
sat, sun = ((when + datetime.timedelta(days=d)).strftime("%Y%m%d") for d in (3, 4))
week, saturday, sunday = service(day["day"]), service(sat), service(sun)
assert all(week[3][r["route"]] == r["minutes"] for r in day["routes"]), "weekday frequency differs from build.py"
clock = lambda v: f"{(v // 60 - 1) % 12 + 1}:{v % 60:02d} {'a.m.' if v % 1440 < 720 else 'p.m.'}"

url = {r["route_short_name"]: r["route_url"] for r in table("routes.txt")}
# Destination signs (trip_headsign) and where trips showing each one usually end.
stop_name = {s["stop_id"]: s["stop_name"] for s in table("stops.txt")}
on = {r["service_id"] for r in calendar if r["date"] == day["day"] and r["exception_type"] == "1"}
ends = collections.defaultdict(collections.Counter)
for t in trips:
    if t["service_id"] in on:
        assert t["trip_headsign"], f"trip {t['trip_id']} has no sign"
        ends[short[t["route_id"]], t["trip_headsign"]][max(times[t["trip_id"]])[2]] += 1


def place(stop):
    n = stop_name[stop]
    if n.startswith("CTC-"):  # the bays of the downtown Julia M. Carson Transit Center
        return "Downtown Transit Center"
    return re.sub(r"( EOL)?( [NS]B)?$", "", n)


signs = collections.defaultdict(list)
for (route, sign), c in sorted(ends.items(), key=lambda x: -sum(x[1].values())):
    if sum(c.values()) >= 3:  # leave out one-off trips
        signs[route].append([sign, place(c.most_common(1)[0][0]), sum(c.values())])

out = {}
for route, shapes in used.items():
    lines = []
    for s in sorted(shapes):
        line = [[round(x, 4), round(y, 4)] for x, y in simplify([(x, y) for _, x, y in sorted(pts[s])])]
        if line not in lines and line[::-1] not in lines:
            lines.append(line)
    assert url[route].startswith("https://www.indygo.net/"), url[route]
    out[route] = {"lines": lines, "url": url[route], "signs": signs[route], "trips": week[0][route], "stops": len(week[2][route]), "first": clock(min(week[1][route])), "last": clock(max(week[1][route])),
                  "sat": saturday[3].get(route), "sun": sunday[3].get(route)}
missing = {r["route"] for r in day["routes"]} - set(out)
assert not missing, f"no shape for {missing}"
(HERE / "routes.json").write_text(json.dumps(out, separators=(",", ":")))
print(len(out), "routes,", sum(len(l) for v in out.values() for l in v["lines"]), "points")
