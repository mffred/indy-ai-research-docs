#!/usr/bin/env python3
"""How each council district changed between the 2015-2019 and 2020-2024 American Community Surveys
-> data.json for /census/change.

Run: python3 _src/change-data/build.py
Downloads are cached in raw/ (gitignored). The Census files cover the whole country (about 440 MB in all);
only Marion County's rows are saved.

Sources
- ACS 5-year table-based summary files: 2019 (the Bureau's "prototype" folder) and 2024.
- 2010 and 2020 Census blocks with population and internal points, from Census TIGERweb. The 2015-2019 survey
  uses 2010 tracts and the 2020-2024 survey uses 2020 tracts, so each period is weighted with its own blocks.
- Consumer Price Index for All Urban Consumers, U.S. city average, annual: 255.657 (2019), 313.689 (2024), BLS.

Method: as in census-data/build.py. Both periods are placed on today's council district map. Medians are
estimated from brackets. 2019 dollars are converted to 2024 dollars. A change in a count or share is marked
"clear" only if it is larger than the two margins of error combined (90% confidence)."""
import json, math, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "police-data"))
from districts import district  # noqa: E402

RAW = HERE / "raw"
RAW.mkdir(exist_ok=True)
BASE = "https://www2.census.gov/programs-surveys/acs/summary_file"
FILES = {2019: BASE + "/2019/prototype/5YRData/acsdt5y2019-{t}.dat",
         2024: BASE + "/2024/table-based-SF/data/5YRData/acsdt5y2024-{t}.dat"}
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/"
BLOCKS = {2019: TIGER + "tigerWMS_Census2010/MapServer/18/query", 2024: TIGER + "tigerWMS_Census2020/MapServer/10/query"}
BLOCK_POP = {2019: 903393, 2024: 977203}  # Marion County in the 2010 and 2020 censuses
COUNTY = "0500000US18097"
TRACT_PRE = "1400000US18097"
TABLES = ["b01003", "b19001", "b17001", "b25003", "b25070", "b25063"]
INFLATION = 313.689 / 255.657
INCOME = [0, 10e3, 15e3, 20e3, 25e3, 30e3, 35e3, 40e3, 45e3, 50e3, 60e3, 75e3, 100e3, 125e3, 150e3, 200e3]
RENT = [0, 100, 150, 200, 250, 300, 350, 400, 450, 500, 550, 600, 650, 700, 750, 800, 900, 1000, 1250, 1500, 2000, 2500, 3000, 3500]


def table(year, t):
    f = RAW / f"{year}-{t}.dat"
    if not f.exists():
        cmd = f"curl -sfL --retry 3 '{FILES[year].format(t=t)}' | awk 'NR==1 || /^({COUNTY}|{TRACT_PRE})/'"
        out = subprocess.run(["bash", "-o", "pipefail", "-c", cmd], capture_output=True, text=True, check=True).stdout
        f.write_text(out)
        print("downloaded", f.name, flush=True)
    lines = f.read_text().splitlines()
    head = [h.strip() for h in lines[0].split("|")]
    rows = {}
    for line in lines[1:]:
        v = line.split("|")
        # negative values are Census annotation codes
        rows[v[0]] = {h: (float(x) if x.replace(".", "", 1).isdigit() else None) for h, x in zip(head[1:], v[1:])}
    assert COUNTY in rows and len(rows) > 200, f"{f.name}: {len(rows)} rows"
    return rows


def blocks(year):
    f = RAW / f"blocks-{year}.json"
    if not f.exists():
        out, off = [], 0
        while True:
            q = urllib.parse.urlencode({"where": "STATE='18' AND COUNTY='097'", "outFields": "GEOID,POP100,INTPTLAT,INTPTLON",
                                        "returnGeometry": "false", "f": "json", "resultOffset": off, "resultRecordCount": 5000, "orderByFields": "GEOID"})
            d = json.load(urllib.request.urlopen(BLOCKS[year] + "?" + q, timeout=180))
            out += [x["attributes"] for x in d["features"]]
            if not d.get("exceededTransferLimit") and len(d["features"]) < 5000:
                break
            off += 5000
        f.write_text(json.dumps(out))
    return json.loads(f.read_text())


def weights(year):
    """{district: {tract geo id: share of the tract's people who live in the district}}"""
    tract, overlap = {}, {}
    for b in blocks(year):
        pop, g = int(b["POP100"] or 0), TRACT_PRE[:9] + b["GEOID"][:11]
        tract[g] = tract.get(g, 0) + pop
        n = district({"Longitude": float(b["INTPTLON"]), "Latitude": float(b["INTPTLAT"])}) if pop else None
        if n:
            overlap[n, g] = overlap.get((n, g), 0) + pop
    assert sum(tract.values()) == BLOCK_POP[year], f"{year} blocks add to {sum(tract.values()):,}"
    W = {}
    for (n, g), p in overlap.items():
        W.setdefault(n, {})[g] = p / tract[g]
    assert len(W) == 25
    return W


def profile(T, w):
    def agg(t, cols):
        e = m2 = 0.0
        for g, share in w.items():
            row = T[t].get(g)
            assert row is not None, f"{g} missing from {t}"
            for c in cols:
                e += share * (row.get(f"{t.upper()}_E{c:03d}") or 0)
                m2 += (share * (row.get(f"{t.upper()}_M{c:03d}") or 0)) ** 2
        return e, math.sqrt(m2)

    def ratio(num, den):
        (x, mx), (y, my) = num, den
        p = x / y
        u = mx ** 2 - p ** 2 * my ** 2
        if u < 0:
            u = mx ** 2 + p ** 2 * my ** 2
        return [round(p, 4), round(math.sqrt(u) / y, 4)]

    def median(t, first, edges):
        counts = [agg(t, [first + i])[0] for i in range(len(edges))]
        half, run = sum(counts) / 2, 0
        for i, c in enumerate(counts):
            if run + c >= half and c:
                assert i < len(edges) - 1, "median falls in the open top bracket"
                return edges[i] + (half - run) / c * (edges[i + 1] - edges[i])
            run += c

    rent_total, rent_none = agg("b25070", [1]), agg("b25070", [11])
    return {"pop": [round(v) for v in agg("b01003", [1])],
            "income": median("b19001", 2, INCOME),
            "poverty": ratio(agg("b17001", [2]), agg("b17001", [1])),
            "owners": ratio(agg("b25003", [2]), agg("b25003", [1])),
            "rent": median("b25063", 3, RENT),
            "burden": ratio(agg("b25070", [7, 8, 9, 10]), (rent_total[0] - rent_none[0], math.hypot(rent_total[1], rent_none[1])))}


periods = {}
for year in (2019, 2024):
    T = {t: table(year, t) for t in TABLES}
    W = weights(year)
    county = profile(T, {COUNTY: 1.0})
    districts = [profile(T, W[n]) for n in range(1, 26)]
    for p in [county, *districts]:
        factor = INFLATION if year == 2019 else 1  # to 2024 dollars
        p["income"] = round(p["income"] * factor, -2)
        p["rent"] = round(p["rent"] * factor)
    periods[year] = {"county": county, "districts": districts}


def clear(a, b):
    return abs(b[0] - a[0]) > math.hypot(a[1], b[1])


def compare(a, b):
    out = {k: {"then": a[k], "now": b[k]} for k in ("income", "rent")}
    for k in ("pop", "poverty", "owners", "burden"):
        out[k] = {"then": a[k][0], "now": b[k][0], "thenMoe": a[k][1], "nowMoe": b[k][1], "clear": clear(a[k], b[k])}
    return out


old, new = periods[2019], periods[2024]
census = json.loads((HERE.parent / "census-data" / "data.json").read_text())
# the 2020-2024 side should agree with the figures already on /census
assert abs(new["county"]["pop"][0] - census["county"]["pop"][0]) < 5
assert abs(new["county"]["income"] - census["county"]["medInc"]) <= 100, (new["county"]["income"], census["county"]["medInc"])
data = {"fetched": __import__("datetime").date.fromtimestamp((RAW / "2024-b19001.dat").stat().st_mtime).isoformat(), "then": "2015-2019", "now": "2020-2024", "inflation": round(INFLATION, 4),
        "county": compare(old["county"], new["county"]),
        "districts": [{"n": n, **compare(old["districts"][n - 1], new["districts"][n - 1])} for n in range(1, 26)]}
(HERE / "data.json").write_text(json.dumps(data, indent=1))


def line(label, c):
    star = lambda k: "*" if c[k]["clear"] else " "
    pct = lambda k: f"{(c[k]['now'] / c[k]['then'] - 1):+.0%}"
    return (f"{label:<7} pop {pct('pop')}{star('pop')} income ${c['income']['then']:,.0f}->${c['income']['now']:,.0f} ({pct('income')}) "
            f"rent ${c['rent']['then']}->${c['rent']['now']} ({pct('rent')}) poverty {c['poverty']['then']:.0%}->{c['poverty']['now']:.0%}{star('poverty')} "
            f"owners {c['owners']['then']:.0%}->{c['owners']['now']:.0%}{star('owners')} burden {c['burden']['then']:.0%}->{c['burden']['now']:.0%}{star('burden')}")


print(line("County", data["county"]))
for d in data["districts"]:
    print(line(f"D{d['n']}", d))
