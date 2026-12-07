"""Builds _src/flock-data/data.json: license plate readers that volunteers have mapped in Marion County,
counted by City-County Council district.

Sources
- OpenStreetMap nodes tagged surveillance:type=ALPR (© OpenStreetMap contributors, ODbL), the same tags
  DeFlock.me uses. Volunteer-mapped: not an agency list, includes private and other agencies' cameras,
  and misses unmapped ones. Raw reply saved in raw/ (git-ignored).
- Council district outlines and councilors from the election map (turnout-data/city/data.json).

Refresh: python3 _src/flock-data/build.py --fetch, then python3 _src/build.py
"""
import collections, json, sys, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "raw" / "osm_alpr.json"
QUERY = '[out:json][timeout:90];node["surveillance:type"="ALPR"](39.62,-86.34,39.93,-85.93);out meta;'

if "--fetch" in sys.argv:
    req = urllib.request.Request("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": QUERY}).encode(),
                                 {"User-Agent": "indy-research-docs-build"})
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read()
    json.loads(body)  # the server sometimes answers with an HTML error page
    RAW.parent.mkdir(exist_ok=True)
    RAW.write_bytes(body)

osm = json.loads(RAW.read_text())
city = json.loads((HERE.parent / "turnout-data" / "city" / "data.json").read_text())

def in_ring(pt, ring):
    x, y = pt
    inside, j = False, len(ring) - 1
    for i in range(len(ring)):
        (xi, yi), (xj, yj) = ring[i], ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside

def district_of(pt):
    for d in city["districts"]:
        if any(in_ring(pt, p[0]) and not any(in_ring(pt, h) for h in p[1:]) for p in d["polys"]):
            return d["n"]
    return None

points, counts, flock_counts = [], collections.Counter(), collections.Counter()
for e in osm["elements"]:
    t = e.get("tags", {})
    flock = "flock" in (t.get("manufacturer", "") + t.get("brand", "")).lower()
    n = district_of((e["lon"], e["lat"]))
    if n is None:
        continue  # outside every council district: outside the county, or in an excluded city
    points.append([round(e["lat"], 5), round(e["lon"], 5), int(flock), n])
    counts[n] += 1
    flock_counts[n] += flock

data = {
    "asOf": osm["osm3s"]["timestamp_osm_base"][:10],
    "total": len(points),
    "flock": sum(p[2] for p in points),
    "outside": len(osm["elements"]) - len(points),
    "districts": [{"n": d["n"], "member": d["member"], "all": counts[d["n"]], "flock": flock_counts[d["n"]], "polys": d["polys"]}
                  for d in city["districts"]],
    "points": points,
}
assert len(data["districts"]) == 25 and sum(d["all"] for d in data["districts"]) == data["total"]
(HERE / "data.json").write_text(json.dumps(data, separators=(",", ":")))
print(data["asOf"], "mapped in council districts:", data["total"], "flock:", data["flock"], "outside:", data["outside"])
print(sorted(((d["all"], d["n"]) for d in data["districts"]), reverse=True))
