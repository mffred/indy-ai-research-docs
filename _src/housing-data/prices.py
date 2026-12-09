"""Builds _src/housing-data/prices.json: home values and rents against local incomes, by tract and council district.

Run: python3 _src/housing-data/prices.py   (needs _src/census-data/ built first; downloads cached in raw/)

Source: ACS 5-year table-based summary files (Census Bureau).
  B25077 median value of owner-occupied homes   B25075 the same homes by value bracket
  B19013 median household income                B19001 households by income bracket
  B25064 median gross rent                      B25070 rent as a share of income

Method
- Price-to-income ratio = median home value / median household income (all households, owners and renters).
  Its margin: sqrt(MOE_value^2 + ratio^2 * MOE_income^2) / income, the ACS handbook formula for a ratio.
- District medians are interpolated from bracket counts, with tracts weighted as on the census pages.
- Top-coded and annotated values are treated as missing.
"""
import json, math, pathlib, subprocess

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"
RAW.mkdir(exist_ok=True)
YEAR = 2024
COUNTY = "0500000US18097"
VALUE_BRACKETS = [0, 10e3, 15e3, 20e3, 25e3, 30e3, 35e3, 40e3, 50e3, 60e3, 70e3, 80e3, 90e3, 100e3, 125e3, 150e3, 175e3, 200e3,
                  250e3, 300e3, 400e3, 500e3, 750e3, 1e6, 1.5e6, 2e6]
INCOME_BRACKETS = [0, 10e3, 15e3, 20e3, 25e3, 30e3, 35e3, 40e3, 45e3, 50e3, 60e3, 75e3, 100e3, 125e3, 150e3, 200e3]


def table(t):
    f = RAW / f"{t}.dat"
    if not f.exists():
        u = f"https://www2.census.gov/programs-surveys/acs/summary_file/{YEAR}/table-based-SF/data/5YRData/acsdt5y{YEAR}-{t}.dat"
        cmd = f"curl -sfL '{u}' | awk 'NR==1 || /^(0500000US18097|1400000US18097)/'"
        f.write_text(subprocess.run(["bash", "-o", "pipefail", "-c", cmd], capture_output=True, text=True, check=True).stdout)
    lines = f.read_text().splitlines()
    head = lines[0].split("|")
    return {v[0]: dict(zip(head[1:], map(float, (x or "-1" for x in v[1:])))) for v in (ln.split("|") for ln in lines[1:])}


T = {t: table(t) for t in ("b25077", "b19013", "b25064", "b25075", "b19001", "b25070")}


def median(t, g, top):
    """A published median and its margin, or None where the Census gives an annotation or a top code."""
    r = T[t].get(g, {})
    e, m = r.get(f"{t.upper()}_E001", -1), r.get(f"{t.upper()}_M001", -1)
    return [round(e), round(m)] if 0 < e <= top and m >= 0 else None


def ratio(v, i):
    if not v or not i:
        return None
    r = v[0] / i[0]
    return [round(r, 2), round(math.sqrt(v[1] ** 2 + r ** 2 * i[1] ** 2) / i[0], 2)]


def counts(t, n, weights):
    return [sum(w * T[t][g][f"{t.upper()}_E{c:03d}"] for g, w in weights.items()) for c in range(1, n + 1)]


def from_brackets(hh, edges):
    half, run = sum(hh) / 2, 0
    for i, h in enumerate(hh):
        if h and run + h >= half:
            return None if i == len(hh) - 1 else edges[i] + (half - run) / h * (edges[i + 1] - edges[i])
        run += h
    return None


def burden(weights):
    """Share of renters paying 30%+ of income in gross rent, with its margin."""
    def total(cols, col):
        return sum(w * T["b25070"][g][f"B25070_{col}{c:03d}"] for g, w in weights.items() for c in cols)
    def moe(cols):
        return math.sqrt(sum((w * T["b25070"][g][f"B25070_M{c:03d}"]) ** 2 for g, w in weights.items() for c in cols))
    x, y = total([7, 8, 9, 10], "E"), total([1], "E") - total([11], "E")
    if y <= 0:
        return None
    p, mx, my = x / y, moe([7, 8, 9, 10]), math.hypot(moe([1]), moe([11]))
    u = mx ** 2 - p ** 2 * my ** 2
    return [round(p, 4), round(math.sqrt(u if u >= 0 else mx ** 2 + p ** 2 * my ** 2) / y, 4)]


def area(g):
    v, i = median("b25077", g, 2e6), median("b19013", g, 250000)
    return {"value": v, "income": i, "ratio": ratio(v, i), "rent": median("b25064", g, 3500), "burden": burden({g: 1}),
            "owned": round(T["b25075"][g]["B25075_E001"])}


census = HERE.parent / "census-data"
tracts = json.loads((census / "tracts.json").read_text())["tracts"]
districts = json.loads((census / "data.json").read_text())["districts"]
gid = lambda t: "1400000US18097" + t
assert all(gid(t["t"]) in T[k] for t in tracts for k in T), "a tract is missing from a table"

# tracts must add up to the county row for the counted tables
for t, n in (("b25075", 27), ("b19001", 17), ("b25070", 11)):
    got = counts(t, n, {gid(x["t"]): 1 for x in tracts})
    pub = counts(t, n, {COUNTY: 1})
    assert [round(v) for v in got] == [round(v) for v in pub], f"{t} tracts don't add up to the county"


def from_counts(weights):
    v = from_brackets(counts("b25075", 27, weights)[1:], VALUE_BRACKETS)
    i = from_brackets(counts("b19001", 17, weights)[1:], INCOME_BRACKETS)
    return v, i


county = area(COUNTY)
cv, ci = from_counts({COUNTY: 1})
county["bracketCheck"] = {"value": round(cv, -2), "income": round(ci, -2)}
for k, got in (("value", cv), ("income", ci)):
    print(f"county median {k}: published {county[k][0]:,} ± {county[k][1]:,}; from brackets {got:,.0f}")
    assert abs(got - county[k][0]) <= 0.02 * county[k][0], f"bracket median for {k} is more than 2% off"

dout = []
for d in districts:
    w = {gid(x["t"]): x["dw"][str(d["n"])] for x in tracts if str(d["n"]) in x["dw"]}
    v, i = from_counts(w)
    dout.append({"n": d["n"], "member": d["member"], "polys": d["polys"], "value": round(v, -2), "income": round(i, -2),
                 "ratio": round(v / i, 2), "burden": burden(w)})
tout = [{"t": x["t"], "dw": x["dw"], "rings": x["rings"], **area(gid(x["t"]))} for x in tracts]
out = {"built": __import__("datetime").date.today().isoformat(), "acs": f"{YEAR - 4}-{YEAR}", "county": county, "districts": dout, "tracts": tout}
(HERE / "prices.json").write_text(json.dumps(out, separators=(",", ":")))

print("county", {k: county[k] for k in ("value", "income", "ratio", "rent", "burden")})
for k in ("value", "income", "ratio", "rent"):
    have = [t[k] for t in tout if t[k]]
    wide = sum(m / 1.645 / e > 0.3 for e, m in have)
    print(f"{k}: {len(have)} of {len(tout)} tracts, {wide} with CV over 30%")
rs = sorted(t["ratio"][0] for t in tout if t["ratio"])
print("tract ratio min/median/max", rs[0], rs[len(rs) // 2], rs[-1])
for d in sorted(dout, key=lambda d: -d["ratio"]):
    print(d["n"], d["value"], d["income"], d["ratio"], d["burden"][0])
