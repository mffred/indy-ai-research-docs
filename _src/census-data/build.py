"""Builds _src/census-data/data.json: who lives in each Indianapolis City-County Council district, from the
Census Bureau's American Community Survey (ACS) 2020-2024 5-year estimates, by census tract, compared with Marion County.

Run: python3 _src/census-data/build.py   (downloads are cached in _src/census-data/raw/, which is gitignored)

Sources
- ACS 5-year table-based summary files, one file per table for every geography in the country
  (www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/). The Census API now asks for a key,
  so this reads the same published estimates from the bulk files instead, keeping only Marion County's rows.
- 2020 Census blocks with their population (POP100) and internal points, from Census TIGERweb
  (tigerWMS_Census2020, layer 10 "Census Blocks").
- Council district outlines and councilors from the election map (turnout-data/city/data.json).

Method
- Each 2020 census block is placed in the council district that contains its internal point. A tract's weight in a
  district is the share of the tract's 2020 population living in those blocks (population overlap, not area).
- District counts are the weighted sums of tract estimates. Margins of error (90%) are approximated the Census way:
  the square root of the sum of squared (weighted) tract margins. Rates use the Census formula for a proportion.
- Medians can't be added up, so the district's median household income is estimated from the household income
  brackets (table B19001) by linear interpolation, with the range of its tracts' published medians beside it.
"""
import json, math, pathlib, subprocess, urllib.parse, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"
RAW.mkdir(exist_ok=True)
YEAR = 2024
SF = f"https://www2.census.gov/programs-surveys/acs/summary_file/{YEAR}/table-based-SF/data/5YRData/acsdt5y{YEAR}-{{t}}.dat"
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/tigerWMS_Census2020/MapServer/10/query"
COUNTY_ID, TRACT_PRE = "0500000US18097", "1400000US18097"
TIGER_TRACTS = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/tigerWMS_Census2020/MapServer/6/query"
TABLES = ["b01003", "b01001", "b19001", "b19013", "b17001", "b25003", "b25070", "b08301", "b28002", "b03002"]


def table(t):
    """Marion County and its tracts from one summary file: {geo_id: {column: value}}."""
    f = RAW / f"{t}.dat"
    if not f.exists():
        # stream the national file and keep the header plus Marion County's rows
        cmd = f"curl -sfL '{SF.format(t=t)}' | awk 'NR==1 || /^({COUNTY_ID}|{TRACT_PRE})/'"
        out = subprocess.run(["bash", "-o", "pipefail", "-c", cmd], capture_output=True, text=True, check=True).stdout
        f.write_text(out)
    lines = f.read_text().splitlines()
    head = lines[0].split("|")
    rows = {}
    for ln in lines[1:]:
        v = ln.split("|")
        # negative values are Census annotation codes (e.g. -555555555: no margin, the estimate is fixed to an official count)
        rows[v[0]] = {h: (float(x) if x.replace(".", "", 1).isdigit() else None) for h, x in zip(head[1:], v[1:])}
    return rows


def blocks():
    f = RAW / "blocks2020.json"
    if not f.exists():
        out, off = [], 0
        while True:
            q = urllib.parse.urlencode({"where": "STATE='18' AND COUNTY='097'", "outFields": "GEOID,POP100,INTPTLAT,INTPTLON,AREALAND",
                                        "returnGeometry": "false", "f": "json", "resultOffset": off, "resultRecordCount": 5000, "orderByFields": "GEOID"})
            d = json.load(urllib.request.urlopen(TIGER + "?" + q, timeout=120))
            out += [x["attributes"] for x in d["features"]]
            if not d.get("exceededTransferLimit") and len(d["features"]) < 5000:
                break
            off += 5000
        f.write_text(json.dumps(out))
    return json.loads(f.read_text())


def in_ring(x, y, r):
    c = False
    j = len(r) - 1
    for i in range(len(r)):
        (xi, yi), (xj, yj) = r[i], r[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def in_poly(x, y, poly):
    return in_ring(x, y, poly[0]) and not any(in_ring(x, y, h) for h in poly[1:])


city = json.loads((HERE.parent / "turnout-data" / "city" / "data.json").read_text())
dists = city["districts"]
for d in dists:
    pts = [c for p in d["polys"] for c in p[0]]
    d["bb"] = (min(c[0] for c in pts), min(c[1] for c in pts), max(c[0] for c in pts), max(c[1] for c in pts))

# ---------- tract-to-district weights from 2020 block populations ----------
tract_pop, tract_dist, unplaced = {}, {}, 0
for b in blocks():
    tr, pop = b["GEOID"][:11], b["POP100"] or 0
    tract_pop[tr] = tract_pop.get(tr, 0) + pop
    if not pop:
        continue
    x, y = float(b["INTPTLON"]), float(b["INTPTLAT"])
    hit = next((d["n"] for d in dists if d["bb"][0] <= x <= d["bb"][2] and d["bb"][1] <= y <= d["bb"][3] and any(in_poly(x, y, p) for p in d["polys"])), None)
    if hit is None:
        unplaced += pop
        continue
    tract_dist.setdefault(tr, {}).setdefault(hit, 0)
    tract_dist[tr][hit] += pop
W = {}  # district -> {tract: weight}
for tr, by in tract_dist.items():
    for n, p in by.items():
        W.setdefault(n, {})["1400000US" + tr] = p / tract_pop[tr]
print(f"2020 blocks: {sum(tract_pop.values()):,} people in {len(tract_pop)} tracts; {unplaced:,} not inside a district outline")

T = {t: table(t) for t in TABLES}
tracts = sorted(g for g in T["b01003"] if g.startswith(TRACT_PRE))
print(f"ACS {YEAR - 4}-{YEAR}: {len(tracts)} tracts; county population {T['b01003'][COUNTY_ID]['B01003_E001']:,.0f}")


def cell(t, col, g):
    r = T[t].get(g, {})
    return r.get(f"{t.upper()}_E{col:03d}") or 0, r.get(f"{t.upper()}_M{col:03d}") or 0


def agg(t, cols, weights):
    """Sum of columns over weighted geographies: (estimate, 90% MOE)."""
    e = m2 = 0.0
    for g, w in weights.items():
        for c in cols:
            a, m = cell(t, c, g)
            e += w * a
            m2 += (w * m) ** 2
    return e, math.sqrt(m2)


def ratio(num, den):
    """Share and its 90% MOE for a part over a whole, the ACS handbook formula."""
    (x, mx), (y, my) = num, den
    if not y:
        return None, None
    p = x / y
    u = mx ** 2 - p ** 2 * my ** 2
    if u < 0:
        u = mx ** 2 + p ** 2 * my ** 2
    return p, math.sqrt(u) / y


AGES = {  # B01001 columns (male, female) for each age group
    "Under 18": [3, 4, 5, 6, 27, 28, 29, 30],
    "18 to 34": [7, 8, 9, 10, 11, 12, 31, 32, 33, 34, 35, 36],
    "35 to 64": [13, 14, 15, 16, 17, 18, 19, 37, 38, 39, 40, 41, 42, 43],
    "65 and older": [20, 21, 22, 23, 24, 25, 44, 45, 46, 47, 48, 49],
}
RACE = {"White": [3], "Black": [4], "Hispanic or Latino (any race)": [12], "Asian": [6], "Two or more races": [9], "Other": [5, 7, 8]}
COMMUTE = {"Drove alone": [3], "Carpooled": [4], "Worked from home": [21], "Public transit": [10], "Walked": [19], "Bike, taxi, motorcycle or other": [16, 17, 18, 20]}
BRACKETS = [0, 10e3, 15e3, 20e3, 25e3, 30e3, 35e3, 40e3, 45e3, 50e3, 60e3, 75e3, 100e3, 125e3, 150e3, 200e3]


def median_from_brackets(weights):
    hh = [agg("b19001", [c], weights)[0] for c in range(2, 18)]
    half, run = sum(hh) / 2, 0
    for i, h in enumerate(hh):
        if run + h >= half and h:
            if i == len(hh) - 1:
                return 200000
            lo, hi = BRACKETS[i], BRACKETS[i + 1]
            return lo + (half - run) / h * (hi - lo)
        run += h
    return None


def r1(v, k=1):
    return None if v is None else round(v, k)


def profile(weights):
    pop = agg("b01003", [1], weights)
    out = {"pop": [round(pop[0]), round(pop[1])]}
    age_tot = agg("b01001", [1], weights)
    out["age"] = [[k, *map(lambda v: r1(v, 4), ratio(agg("b01001", c, weights), age_tot))] for k, c in AGES.items()]
    race_tot = agg("b03002", [1], weights)
    out["race"] = [[k, *map(lambda v: r1(v, 4), ratio(agg("b03002", c, weights), race_tot))] for k, c in RACE.items()]
    out["hh"] = [round(v) for v in agg("b19001", [1], weights)]
    out["medInc"] = round(median_from_brackets(weights) or 0, -2)
    pov = ratio(agg("b17001", [2], weights), agg("b17001", [1], weights))
    out["poverty"] = [r1(pov[0], 4), r1(pov[1], 4)]
    ten = agg("b25003", [1], weights)
    own = ratio(agg("b25003", [2], weights), ten)
    out["owners"] = [r1(own[0], 4), r1(own[1], 4)]
    out["renterHH"] = [round(v) for v in agg("b25003", [3], weights)]
    rb_den = agg("b25070", [1], weights)
    nc = agg("b25070", [11], weights)  # rent burden not computed (no cash rent or no income)
    rb = ratio(agg("b25070", [7, 8, 9, 10], weights), (rb_den[0] - nc[0], math.hypot(rb_den[1], nc[1])))
    rb50 = ratio(agg("b25070", [10], weights), (rb_den[0] - nc[0], math.hypot(rb_den[1], nc[1])))
    out["rentBurden"] = [r1(rb[0], 4), r1(rb[1], 4)]
    out["rentBurden50"] = [r1(rb50[0], 4), r1(rb50[1], 4)]
    wk = agg("b08301", [1], weights)
    out["workers"] = [round(v) for v in wk]
    out["commute"] = [[k, *map(lambda v: r1(v, 4), ratio(agg("b08301", c, weights), wk))] for k, c in COMMUTE.items()]
    net = agg("b28002", [1], weights)
    bb = ratio(agg("b28002", [4], weights), net)
    no = ratio(agg("b28002", [13], weights), net)
    out["broadband"] = [r1(bb[0], 4), r1(bb[1], 4)]
    out["noInternet"] = [r1(no[0], 4), r1(no[1], 4)]
    return out


county = profile({COUNTY_ID: 1.0})
pub = {"pop": cell("b01003", 1, COUNTY_ID), "medInc": cell("b19013", 1, COUNTY_ID)}
county["pubMedInc"] = [round(v) for v in pub["medInc"]]
summed = profile({t: 1.0 for t in tracts})
county["sumCheck"] = summed["pop"][0]
# the same measures rebuilt from the 253 tracts, against the Bureau's published county row
county["tractCheck"] = {k: summed[k][0] for k in ("poverty", "owners", "rentBurden", "broadband")}
for k, v in county["tractCheck"].items():
    print(f"{k}: published county {county[k][0]:.4f}, summed tracts {v:.4f}")

districts = []
for d in dists:
    w = W.get(d["n"], {})
    p = profile(w)
    trs = []
    for g, wt in sorted(w.items(), key=lambda kv: -kv[1] * cell("b01003", 1, kv[0])[0]):
        tr = g[9:]
        inc = cell("b19013", 1, g)
        trs.append({"t": tr[5:], "w": round(wt, 3), "pop": round(cell("b01003", 1, g)[0]), "popM": round(cell("b01003", 1, g)[1]),
                    "inc": round(inc[0]) if inc[0] > 0 else None, "incM": round(inc[1]) if inc[0] > 0 else None})
    meds = [x["inc"] for x in trs if x["inc"] and x["w"] >= 0.5]
    p["incRange"] = [min(meds), max(meds)] if meds else None
    p["tracts"] = trs
    districts.append({"n": d["n"], "member": d["member"], "polys": d["polys"], **p})

tot = sum(x["pop"][0] for x in districts)
print(f"districts add up to {tot:,} of the county's {county['pop'][0]:,}; summed tracts {county['sumCheck']:,}")
print(f"county median household income: published ${pub['medInc'][0]:,.0f} ± {pub['medInc'][1]:,.0f}; from brackets ${county['medInc']:,.0f}")
data = {"built": __import__("datetime").date.today().isoformat(), "acs": f"{YEAR - 4}-{YEAR}", "county": county, "districts": districts,
        "unplaced2020": unplaced}
(HERE / "data.json").write_text(json.dumps(data, separators=(",", ":")))

# ---------- tract map: each tract's own published estimates and its outline ----------
def tract_shapes():
    f = RAW / "tracts2020.json"
    if not f.exists():
        q = urllib.parse.urlencode({"where": "STATE='18' AND COUNTY='097'", "outFields": "GEOID", "returnGeometry": "true", "outSR": 4326,
                                    "maxAllowableOffset": 0.0001, "geometryPrecision": 5, "f": "json"})
        f.write_text(urllib.request.urlopen(TIGER_TRACTS + "?" + q, timeout=120).read().decode())
    out = {}
    for x in json.loads(f.read_text())["features"]:
        rings = x["geometry"]["rings"]
        # ArcGIS rings: clockwise outer, counter-clockwise holes; Leaflet draws holes from a list of rings either way
        out[x["attributes"]["GEOID"]] = rings
    return out


shapes = tract_shapes()
main_d = {}
for n, w in W.items():
    for g, wt in w.items():
        if wt > main_d.get(g, (0, 0))[1]:
            main_d[g] = (n, wt)
tout = []
for g in tracts:
    p = profile({g: 1.0})
    inc = cell("b19013", 1, g)
    tout.append({"t": g[14:], "d": main_d.get(g, (None,))[0], "dw": {str(n): round(w[g], 3) for n, w in W.items() if g in w},
                 "rings": shapes[g[9:]], "pop": p["pop"], "hh": p["hh"][0], "inc": [round(inc[0]), round(inc[1])] if inc[0] > 0 else None,
                 **{k: p[k] for k in ("poverty", "owners", "rentBurden", "broadband", "noInternet")},
                 "age": [a[1:] for a in p["age"]], "race": [a[1:] for a in p["race"]], "commute": [a[1:] for a in p["commute"]]})
missing = [g for g in tracts if g[9:] not in shapes]
(HERE / "tracts.json").write_text(json.dumps({"acs": data["acs"], "built": data["built"], "labels": {"age": list(AGES), "race": list(RACE), "commute": list(COMMUTE)},
                                              "tracts": tout}, separators=(",", ":")))
print(f"wrote tracts.json ({(HERE / 'tracts.json').stat().st_size / 1e3:,.0f} kB); {len(missing)} tracts without an outline")
print(f"wrote data.json ({(HERE / 'data.json').stat().st_size / 1e3:,.0f} kB)")
