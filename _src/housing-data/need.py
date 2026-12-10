"""Builds _src/housing-data/need.json: the affordable-rental gap, eviction filings, subsidized housing and homelessness.

Run: python3 _src/housing-data/need.py   (needs _src/census-data/ built first; downloads cached in raw/, delete to refresh)

Fetched
- HUD CHAS 2016-2020, Marion County (HUD open data, ACS_5YR_CHAS_Estimate_Data_by_County).
- HUD Low-Income Housing Tax Credit, assisted multifamily and public housing layers (HUD open data).
- Eviction Lab, Eviction Tracking System monthly file, Indianapolis rows by census tract.

Typed in by hand (published only in PDFs): the homeless count, shelter beds, school counts, state tax-credit awards.

Only totals are written out: no addresses, property names or owners.
"""
import collections, csv, datetime, io, json, pathlib, urllib.parse, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"
RAW.mkdir(exist_ok=True)
HUD = "https://services.arcgis.com/VTyQ9soqVukalItT/arcgis/rest/services/"
EVICTIONS = "https://eviction-lab-data-downloads.s3.amazonaws.com/ets/all_sites_monthly.csv"
FIRST_YEAR = 2020


def cached(name, make):
    f = RAW / name
    if not f.exists():
        f.write_text(json.dumps(make()))
    return json.loads(f.read_text())


def hud(service, layer, where, fields):
    q = {"where": where, "outFields": fields, "returnGeometry": "false", "resultRecordCount": 2000, "f": "json"}
    d = json.load(urllib.request.urlopen(f"{HUD}{service}/FeatureServer/{layer}/query?{urllib.parse.urlencode(q)}", timeout=180))
    if "error" in d:
        raise RuntimeError(d["error"])
    assert d["features"] and not d.get("exceededTransferLimit"), f"{service}: empty or cut off"
    return [x["attributes"] for x in d["features"]]


def evictions():
    text = io.TextIOWrapper(urllib.request.urlopen(EVICTIONS, timeout=600), encoding="utf-8")
    return [r for r in csv.DictReader(text) if r["city"] == "Indianapolis, IN"]


# ---------- the gap: renter households against rentals they can afford that are free or already theirs ----------
c = cached("chas.json", lambda: hud("ACS_5YR_CHAS_Estimate_Data_by_County", 4, "GEOID='18097'",
           "T8_EST68,T8_EST69,T8_EST82,T8_EST95,AFF_AVAIL_30_R,AFF_AVAIL_50_R,AFF_AVAIL_80_R,T8_LE30_CB_R"))[0]
bands, run = [], 0
for limit, households, units in ((30, "T8_EST69", "AFF_AVAIL_30_R"), (50, "T8_EST82", "AFF_AVAIL_50_R"), (80, "T8_EST95", "AFF_AVAIL_80_R")):
    run += c[households]
    bands.append({"limit": limit, "households": run, "homes": c[units]})
assert run < c["T8_EST68"], "income bands exceed all renter households"
assert bands[0]["homes"] < bands[0]["households"] and c["T8_LE30_CB_R"] < bands[0]["households"]
gap = {"years": "2016-2020", "renters": c["T8_EST68"], "bands": bands, "burdened30": c["T8_LE30_CB_R"]}

# ---------- areas ----------
census = HERE.parent / "census-data"
tracts = json.loads((census / "tracts.json").read_text())["tracts"]
cdata = json.loads((census / "data.json").read_text())
D = cdata["districts"]
weights = {"18097" + t["t"]: t["dw"] for t in tracts}


def inside(x, y, rings):
    hit = False
    for r in rings:
        j = len(r) - 1
        for i in range(len(r)):
            (xi, yi), (xj, yj) = r[i][:2], r[j][:2]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                hit = not hit
            j = i
    return hit


def district(lon, lat):
    if lon is None or lat is None:
        return None
    return next((d["n"] for d in D if inside(float(lon), float(lat), [r for p in d["polys"] for r in p])), None)


# ---------- eviction filings ----------
E = cached("evictions.json", evictions)
updated = max(r["last_updated"] for r in E)
last_full = datetime.date.fromisoformat(updated).replace(day=1) - datetime.timedelta(days=1)
by_month, by_district = collections.Counter(), collections.defaultdict(float)
county_year, unplaced = collections.Counter(), 0
rate_year = last_full.year - 1
for r in E:
    m, y = map(int, r["month"].split("/"))
    if y < FIRST_YEAR or (y, m) > (last_full.year, last_full.month):
        continue
    n = int(float(r["filings_2020"] or 0))  # the column holds the month's filings, whatever its year
    county_year[y] += n
    by_month[(y, m)] += n
    if y == rate_year:
        if r["GEOID"] in weights:
            for k, w in weights[r["GEOID"]].items():
                by_district[int(k)] += w * n
        else:
            unplaced += n
assert set(weights) <= {r["GEOID"] for r in E}, "a census tract is missing from the eviction file"
assert unplaced < 0.05 * county_year[rate_year], "too many filings without a tract"
assert 15000 < county_year[rate_year] < 40000, "yearly filings look wrong"
ytd = lambda y: sum(v for (yy, mm), v in by_month.items() if yy == y and mm <= last_full.month)

# ---------- subsidized housing ----------
lihtc = cached("lihtc.json", lambda: hud("LIHTC", 0, "COUNTY_LEVEL='18097'", "N_UNITS,LI_UNITS,YR_PIS,LAT,LON"))
assisted = cached("assisted.json", lambda: hud("MULTIFAMILY_PROPERTIES_ASSISTED", 0, "STATE2KX='18' AND CNTY2KX='097'", "TOTAL_ASSISTED_UNIT_COUNT,LAT,LON"))
public = cached("public.json", lambda: hud("Public_Housing_Developments", 0, "STATE2KX='18' AND CNTY2KX='097'", "TOTAL_UNITS,LAT,LON"))
programs = {}
dunits = {d["n"]: {"lihtc": 0, "assisted": 0} for d in D}
for key, rows, field in (("lihtc", lihtc, "LI_UNITS"), ("assisted", assisted, "TOTAL_ASSISTED_UNIT_COUNT"), ("public", public, "TOTAL_UNITS")):
    units = lambda x: max(x[field] or 0, 0)  # HUD writes negative numbers for "not reported"
    placed = 0
    for x in rows:
        n = district(x["LON"], x["LAT"])
        if n:
            placed += units(x)
            if key in dunits[n]:
                dunits[n][key] += units(x)
    programs[key] = {"places": len(rows), "units": sum(map(units, rows)), "placed": placed}
    assert placed >= 0.9 * programs[key]["units"], f"too many {key} units couldn't be placed in a district"
years = [int(x["YR_PIS"]) for x in lihtc if str(x["YR_PIS"]).isdigit() and int(x["YR_PIS"]) < 3000]
programs["lihtc"]["newest"] = max(years)

districts = []
for d in D:
    renters = d["renterHH"][0]
    filings = by_district[d["n"]]
    districts.append({"n": d["n"], "member": d["member"], "polys": d["polys"], "renters": renters, "filings": round(filings),
                      "rate": round(100 * filings / renters, 1), **dunits[d["n"]]})

# ---------- typed in from PDFs ----------
# CHIP, "Indianapolis State of Homelessness", July 28, 2026: slides 17-20 (count) and 61, 67, 75 (system)
COUNT = [[2020, 1588, 1402, 186], [2021, 1928, 1665, 263], [2022, 1761, 1559, 202], [2023, 1619, 1262, 357],
         [2024, 1701, 1362, 339], [2025, 1815, 1484, 331], [2026, 1821, 1549, 272]]  # year, total, sheltered, unsheltered
assert all(t == s + u for _, t, s, u in COUNT), "a homeless count doesn't add up"
assert 1346 + 203 + 272 == COUNT[-1][1]
# HUD Housing Inventory Count reports, CoC IN-503 (Indianapolis), January of each year
# files.hudexchange.info/reports/published/CoC_HIC_CoC_IN-503-<year>_IN_<year>.pdf
BEDS = [[2024, 1143, 390, 0], [2025, 1240, 395, 8]]  # year, year-round, seasonal, overflow or voucher (emergency shelter only)
# 2025 report, page 2: emergency shelter beds by provider, all sites, seasonal and overflow included
PROVIDERS = [["Wheeler Mission (3 sites)", 829], ["Good News Ministries", 150], ["Aspire Indiana (winter shelter)", 125],
             ["Salvation Army", 104], ["The Julian Center", 100], ["Family Promise of Greater Indianapolis", 79], ["Dayspring Center", 60],
             ["Horizon House", 52], ["Holy Family", 43], ["Coalition for Homelessness Intervention and Prevention (winter shelter)", 36],
             ["Volunteers of America", 23], ["Missionaries of Charity", 15], ["St. Vincent de Paul", 15], ["Gennesaret Free Clinic (2 programs)", 12]]
assert sum(n for _, n in PROVIDERS) == sum(BEDS[-1][1:]) == 1643, "provider beds don't add up to the report's total"
# Brightlane Learning, Homeless Education 2024 report, tables 1 and 3 (Indiana Department of Education data)
STUDENTS = [[2021, 3604], [2022, 4035], [2023, 4988]]
SCHOOLS = [["Indianapolis Public Schools", 460, 613, 731], ["Warren Township", 682, 782, 720], ["Wayne Township", 460, 314, 692],
           ["Lawrence Township", 294, 408, 513], ["Washington Township", 392, 453, 485], ["Pike Township", 211, 229, 287],
           ["Perry Township", 234, 314, 283], ["Decatur Township", 152, 113, 188]]
# IHCDA Rental Housing Tax Credit award summaries: [round, Indianapolis projects, units, file]
AWARDS = [["2020A-C", 5, 240, "2020A-C-Round-Awarded-Applicants.pdf"], ["2023A-B", 1, 144, "2023A-B-Awarded-List-Feb2024.pdf"],
          ["2023A-C", 3, 129, "2023A-C-Awarded-List_Feb-updated.pdf"], ["2024A-C", 3, 177, "2024-A-C-Awarded-List.pdf"],
          ["2025B-C", 1, 98, "2025B-C-Awarded-List.pdf"], ["2026A-C", 2, 80, "2026A-C-Awarded-List.pdf"]]
assert (sum(a[1] for a in AWARDS), sum(a[2] for a in AWARDS)) == (15, 868)

out = {
    "built": datetime.date.today().isoformat(),
    "gap": gap,
    "evictions": {"updated": updated, "through": last_full.isoformat(), "years": sorted([y, n] for y, n in county_year.items()),
                  "ytd": [ytd(last_full.year - 1), ytd(last_full.year)], "rateYear": rate_year, "unplaced": unplaced,
                  "renters": cdata["county"]["renterHH"][0], "renterYears": "2020-2024"},
    "programs": programs,
    "districts": districts,
    "count": COUNT,
    "beds": BEDS,
    "providers": PROVIDERS,
    "students": STUDENTS,
    "schools": SCHOOLS,
    "awards": AWARDS,
}
(HERE / "need.json").write_text(json.dumps(out, separators=(",", ":")))

for b in bands:
    print(f"renters at or below {b['limit']}%: {b['households']:,}; affordable and available {b['homes']:,}; {100 * b['homes'] / b['households']:.0f} per 100")
print("evictions", out["evictions"]["years"], "same months", out["evictions"]["ytd"], "through", last_full, "unplaced", unplaced)
print("programs", programs)
for d in sorted(districts, key=lambda d: -d["rate"]):
    print({k: v for k, v in d.items() if k != "polys"})
