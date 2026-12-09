"""Builds _src/housing-data/data.json: vacant, abandoned and blighted homes by census tract and council district.

Run: python3 _src/housing-data/build.py   (downloads are cached in _src/housing-data/raw/, gitignored; delete it to refresh)
Needs _src/census-data/ built first (tract outlines and district weights).

Sources
- City "Abandoned and Vacant Houses" layer: OpenData/OpenData_Infrastructure/MapServer/2. It carries no dates.
- City code enforcement cases: OpenData/OpenData_NonSpatial/MapServer/1. No coordinates, so each address is located with
  the city's IndyAddresses locator. Owner names are never downloaded.
- Housing units and survey vacancy: ACS 5-year table B25002, by tract.

Only totals are written out: no addresses, parcels or owners.
"""
import collections, datetime, json, pathlib, subprocess, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"
RAW.mkdir(exist_ok=True)
GIS = "https://gis.indy.gov/server/rest/services/"
VACANT = GIS + "OpenData/OpenData_Infrastructure/MapServer/2/query"
CASES = GIS + "OpenData/OpenData_NonSpatial/MapServer/1/query"
LOCATOR = GIS + "Locators/IndyAddresses/GeocodeServer/geocodeAddresses"
ACS_YEAR = 2024
SINCE = 2024        # the map counts cases opened from January 1 of this year
FIRST_YEAR = 2015   # first full year with all three kinds of case
LOCAL = ZoneInfo("America/Indiana/Indianapolis")
KINDS = {  # (record stage, subject) in casetype "Enforcement/<stage>/<subject>/..."
    "boarded": {("Violation", "Vacant Board Order")},
    "unsafe": {("Investigation", "Unsafe Buildings"), ("Violation", "Unsafe Buildings")},
    "repair": {("Violation", "Building"), ("Violation", "Repair No Hearing")},
}


def post(url, **q):
    q["f"] = "json"
    d = json.load(urllib.request.urlopen(url, data=urllib.parse.urlencode(q).encode(), timeout=180))
    if "error" in d:
        raise RuntimeError(d["error"])
    return d


def cached(name, make):
    f = RAW / name
    if not f.exists():
        f.write_text(json.dumps(make()))
    return json.loads(f.read_text())


def paged(url, where, **q):
    """Every feature, walking OBJECTID, checked against the server's own count."""
    out, last = [], 0
    while True:
        d = post(url, where=f"({where}) AND OBJECTID>{last}", orderByFields="OBJECTID", **q)["features"]
        if not d:
            break
        out += d
        last = d[-1]["attributes"]["OBJECTID"]
    n = post(url, where=where, returnCountOnly="true")["count"]
    assert len(out) == n, f"downloaded {len(out)} of {n} from {url}"
    return out


def vacant():
    return paged(VACANT, "1=1", outFields="OBJECTID,PARCEL_I,STATUS", returnGeometry="true", outSR=4326)


def cases():
    where = " OR ".join(f"casetype LIKE 'Enforcement/{s}/{t}/%'" for k in KINDS.values() for s, t in sorted(k))
    where = f"({where}) AND opendate>=DATE '{FIRST_YEAR}-01-01'"
    return [x["attributes"] for x in paged(CASES, where, returnGeometry="false",
            outFields="OBJECTID,casenumber,casetype,casestatus,opendate,streetaddress,zip")]


def key(a):
    return f"{' '.join((a['streetaddress'] or '').upper().split())}|{(a['zip'] or '')[:5]}"


def geocode(keys):
    f = RAW / "geocoded.json"
    have = json.loads(f.read_text()) if f.exists() else {}
    todo = sorted(k for k in keys if k not in have)
    for i in range(0, len(todo), 500):
        part = todo[i:i + 500]
        recs = [{"attributes": {"OBJECTID": j, "Address": k.split("|")[0], "Postal": k.split("|")[1]}} for j, k in enumerate(part)]
        d = post(LOCATOR, addresses=json.dumps({"records": recs}), outSR=4326)
        got = {x["attributes"]["ResultID"]: x for x in d["locations"]}
        for j, k in enumerate(part):
            x = got.get(j)
            ok = x and x.get("score", 0) >= 80 and isinstance(x.get("location", {}).get("x"), (int, float))
            have[k] = [round(x["location"]["x"], 6), round(x["location"]["y"], 6)] if ok else None
        f.write_text(json.dumps(have))
        print(f"  located {min(i + 500, len(todo)):,} of {len(todo):,}", flush=True)
    return have


def inside(x, y, rings):
    """Even-odd rule over every ring, so holes and multiple parts both work."""
    c = False
    for r in rings:
        j = len(r) - 1
        for i in range(len(r)):
            (xi, yi), (xj, yj) = r[i][:2], r[j][:2]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                c = not c
            j = i
    return c


def locator(shapes):
    boxed = []
    for k, rings in shapes:
        pts = [p for r in rings for p in r]
        boxed.append((k, rings, min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)))
    return lambda x, y: next((k for k, r, a, b, c, d in boxed if a <= x <= b and c <= y <= d and inside(x, y, r)), None)


def centroid(rings):
    best = (0, None)
    for r in rings:
        a = cx = cy = 0.0
        x0, y0 = r[0][:2]
        for p, q in zip(r, r[1:]):
            f = (p[0] - x0) * (q[1] - y0) - (q[0] - x0) * (p[1] - y0)
            a += f
            cx += (p[0] + q[0] - 2 * x0) * f
            cy += (p[1] + q[1] - 2 * y0) * f
        if abs(a) > best[0]:
            best = (abs(a), (x0 + cx / (3 * a), y0 + cy / (3 * a)))
    return best[1] or tuple(rings[0][0][:2])


def units():
    """Housing units and survey-vacant units for Marion County's tracts (ACS table B25002)."""
    f = RAW / "b25002.dat"
    if not f.exists():
        u = f"https://www2.census.gov/programs-surveys/acs/summary_file/{ACS_YEAR}/table-based-SF/data/5YRData/acsdt5y{ACS_YEAR}-b25002.dat"
        cmd = f"curl -sfL '{u}' | awk 'NR==1 || /^(0500000US18097|1400000US18097)/'"
        f.write_text(subprocess.run(["bash", "-o", "pipefail", "-c", cmd], capture_output=True, text=True, check=True).stdout)
    lines = f.read_text().splitlines()
    head = lines[0].split("|")
    return {v[0]: dict(zip(head, v)) for v in (ln.split("|") for ln in lines[1:])}


# ---------- areas ----------
census = HERE.parent / "census-data"
T = json.loads((census / "tracts.json").read_text())["tracts"]
D = json.loads((census / "data.json").read_text())["districts"]
in_tract = locator([(t["t"], t["rings"]) for t in T])
in_dist = locator([(d["n"], [r for p in d["polys"] for r in p]) for d in D])

U = units()
cell = lambda g, c: int(float(U[g][c]))
tract_units = {}
for g in U:
    if g.startswith("1400000US"):
        tract_units[g[14:]] = (cell(g, "B25002_E001"), cell(g, "B25002_E003"), cell(g, "B25002_M003"))
county_row = (cell("0500000US18097", "B25002_E001"), cell("0500000US18097", "B25002_E003"))
assert sum(v[0] for v in tract_units.values()) == county_row[0], "tract housing units don't add up to the county"
assert sum(v[1] for v in tract_units.values()) == county_row[1], "tract vacant units don't add up to the county"
assert set(tract_units) == {t["t"] for t in T}, "ACS tracts and tract outlines differ"

MEASURES = ["listed", "boarded", "unsafe", "repair"]
by_t = {t["t"]: dict.fromkeys(MEASURES, 0) for t in T}
by_d = {d["n"]: dict.fromkeys(MEASURES, 0) for d in D}
county = dict.fromkeys(MEASURES, 0)


def count(measure, pt):
    """Add one property to the county, and to its tract and district where the point falls in one."""
    county[measure] += 1
    t, d = (in_tract(*pt), in_dist(*pt)) if pt else (None, None)
    if t:
        by_t[t][measure] += 1
    if d:
        by_d[d][measure] += 1
    return bool(t)


# ---------- the city's vacant and abandoned list: one per parcel ----------
rows = cached("vacant.json", vacant)
parcels = {}
for x in rows:
    a = x["attributes"]
    if a["PARCEL_I"] not in parcels or a["STATUS"] == "Abandoned":
        parcels[a["PARCEL_I"]] = (a["STATUS"], x["geometry"]["rings"])
status = collections.Counter(s for s, _ in parcels.values())
placed = {"listed": sum(count("listed", centroid(r)) for _, r in parcels.values())}

# ---------- code cases: distinct addresses per kind ----------
C = cached("cases.json", cases)
addr = {k: set() for k in KINDS}              # since SINCE
years = {k: collections.defaultdict(set) for k in KINDS}
dropped, latest = 0, 0
for a in C:
    st = (a["casestatus"] or "").lower()
    latest = max(latest, a["opendate"])
    if "void" in st or "no violation" in st or not (a["streetaddress"] or "").strip():
        dropped += 1
        continue
    part = tuple(a["casetype"].split("/")[1:3])
    y = datetime.datetime.fromtimestamp(a["opendate"] / 1000, LOCAL).year
    for k, types in KINDS.items():
        if part in types:
            years[k][y].add(key(a))
            if y >= SINCE:
                addr[k].add(key(a))
pts = geocode(set().union(*addr.values()))
for k, keys in addr.items():
    placed[k] = sum(count(k, pts[a]) for a in keys)
for m in MEASURES:
    print(f"{m}: {county[m]:,} properties, {placed[m]:,} placed in a tract ({placed[m] / county[m]:.1%})")
    assert placed[m] >= 0.95 * county[m], f"too many {m} properties couldn't be placed"
    assert sum(v[m] for v in by_t.values()) == placed[m]

# ---------- districts' housing units: tracts split by the census pages' population weights ----------
du = {d["n"]: [0.0, 0.0] for d in D}
for t in T:
    for n, w in t["dw"].items():
        du[int(n)][0] += w * tract_units[t["t"]][0]
        du[int(n)][1] += w * tract_units[t["t"]][1]

last = datetime.datetime.fromtimestamp(latest / 1000, LOCAL).date()
out = {
    "built": datetime.date.today().isoformat(), "acs": f"{ACS_YEAR - 4}-{ACS_YEAR}", "since": SINCE, "latestCase": last.isoformat(),
    "county": {**county, "units": county_row[0], "vacantSurvey": county_row[1], "status": dict(status), "placed": placed},
    "years": [[y, *(len(years[k][y]) for k in KINDS)] for y in range(FIRST_YEAR, last.year + 1)],
    "yearKinds": list(KINDS),
    "districts": [{"n": d["n"], "member": d["member"], "polys": d["polys"], "units": round(du[d["n"]][0]),
                   "vacantSurvey": round(du[d["n"]][1]), **by_d[d["n"]]} for d in D],
    "tracts": [{"t": t["t"], "dw": t["dw"], "rings": t["rings"], "units": tract_units[t["t"]][0],
                "vacantSurvey": tract_units[t["t"]][1], "vacantMoe": tract_units[t["t"]][2], **by_t[t["t"]]} for t in T],
}
(HERE / "data.json").write_text(json.dumps(out, separators=(",", ":")))
print("vacant list rows", len(rows), "parcels", len(parcels), dict(status))
print("cases", len(C), "dropped (void, no violation, no address)", dropped, "latest", last)
print("years", out["years"])
print("county units", county_row)
