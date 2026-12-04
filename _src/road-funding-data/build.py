"""Builds data.json for /road-funding from state records, and stops if a total doesn't tie out.

Run: python3 _src/road-funding-data/build.py   (needs openpyxl and PyMuPDF; downloads are kept in raw/, gitignored)
"""
import csv, json, re, pathlib, collections, urllib.request, urllib.parse, http.cookiejar
import openpyxl, fitz

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"; RAW.mkdir(exist_ok=True)
CO = "https://www.in.gov/comptroller"
FILES = {
    # The Comptroller's worksheet for September 2026 gas-tax-holiday reimbursements: same MVH and LRS formulas, every unit's factors
    "reimb_sep2026.xlsx": CO + "/files/Step%203%20-%20LRS%20and%20MVH%20GTH%20Reimbursement%20Report%20(2026-11-10).xlsx",
    "lanemiles_2026.xlsx": CO + "/files/Lane-Mile-Direct-Distribution-Senate-Enrolled-Act-179-Model-June-26,-2026.xlsx",
    "handbook_fy2026.pdf": "https://iga.in.gov/publications/handbook/Handbook2026_12.1.pdf",
}
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/140 Safari/537.36",
      "Accept": "*/*", "Accept-Language": "en-US,en", "Referer": "https://iga.in.gov/publications"}
for name, url in FILES.items():
    if not (RAW / name).exists():
        body = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        assert body[:2] == b"PK" or body[:4] == b"%PDF", (name, "not the file; the site returned a web page")
        (RAW / name).write_bytes(body)

def close(a, b, tol, what):
    assert abs(a - b) <= tol, f"{what}: {a} vs {b}"

# ---------- 1. The two local formulas, recomputed for Marion County, Indianapolis and Beech Grove ----------
wb = openpyxl.load_workbook(RAW / "reimb_sep2026.xlsx", data_only=True, read_only=True)
def rows(sheet):
    return [list(r) for r in wb[sheet].iter_rows(values_only=True)]
NAMES = {"county": "MARION CTY TREASURER", "city": "INDIANAPOLIS CITY CONTROLLER", "bg": "BEECH GROVE CLERK-TREASURER"}
mvh_s, lrs_s, main = rows("Support - MVH"), rows("Support - LRS"), rows("Main - Gas Tax Holiday Reimb")
def find(sheet, name):
    return next(r for r in sheet if r and r[0] == name)
mvh_county_pool = next(r for r in mvh_s if r[0] == "MVH County Portion")[1]
mvh_city_pool = next(r for r in mvh_s if r[0] == "MVH City Town Portion")[1]
lrs_pool = next(r for r in lrs_s if r[0] == "Distribution Amount")[1]
paid = {k: {"mvh": find(main, n)[3], "lrs": find(main, n)[4]} for k, n in NAMES.items()}
units = [r for r in mvh_s if r[1] and str(r[1]).startswith("0000")]
tot_miles = sum(r[9] for r in units if r[2] == "C"); tot_regs = sum(r[8] for r in units if r[2] == "C")
tot_citypop = sum(r[6] or r[5] for r in units if r[2] != "C")
c = find(mvh_s, NAMES["county"]); city = find(mvh_s, NAMES["city"]); bg = find(mvh_s, NAMES["bg"])
mvh_county = mvh_county_pool * (0.05 / 92 + 0.65 * c[9] / tot_miles + 0.30 * c[8] / tot_regs)
mvh_city = mvh_city_pool * city[6] / tot_citypop
mvh_bg = mvh_city_pool * bg[5] / tot_citypop
close(mvh_county, paid["county"]["mvh"], 5, "MVH Marion County"); close(mvh_city, paid["city"]["mvh"], 5, "MVH Indianapolis")
close(mvh_bg, paid["bg"]["mvh"], 5, "MVH Beech Grove")
close(mvh_county_pool / (mvh_county_pool + mvh_city_pool), 25.87 / 38, 0.0001, "county/city split of local MVH")

def lrs_row(name):
    r = find(lrs_s, name)
    # columns: ..., 5 census pop, 6 current pop, 7 consolidated pop, 9 passenger cars, 10 miles, 11 county pop, 12 county miles
    return {"census_pop": r[5], "pop": r[6], "cons_pop": r[7], "cars": r[9], "miles": r[10], "county_pop": r[11], "county_miles": r[12]}
lc, li, lb = (lrs_row(NAMES[k]) for k in ("county", "city", "bg"))
tot_cars = sum(r[9] for r in lrs_s if r[1] and str(r[1]).startswith("0000") and r[3] == "C")
marion_lrs = lrs_pool * lc["cars"] / tot_cars
def lrs_share(u):
    return marion_lrs * (0.6 * u["pop"] / u["county_pop"] + 0.4 * u["miles"] / u["county_miles"])
for k, u in (("county", lc), ("city", li), ("bg", lb)):
    # the worksheet adds a small adjustment to Marion County (about $94 in this run)
    close(lrs_share(u), paid[k]["lrs"], 100 if k == "county" else 5, "LRS " + k)

indy_mvh = paid["county"]["mvh"] + paid["city"]["mvh"]; indy_lrs = paid["county"]["lrs"] + paid["city"]["lrs"]
formula = {
    "mvhPool": mvh_county_pool + mvh_city_pool, "lrsPool": lrs_pool,
    "indyMvh": indy_mvh, "indyLrs": indy_lrs, "bgMvh": paid["bg"]["mvh"], "bgLrs": paid["bg"]["lrs"],
    "marion": {"miles": c[9], "milesState": tot_miles, "vehicles": c[8], "vehiclesState": tot_regs, "cars": lc["cars"], "carsState": tot_cars,
               "lrs": marion_lrs, "countyPop": lc["county_pop"], "countyMiles": lc["county_miles"]},
    "indy": {"mvhPop": city[6], "lrsPop": li["pop"], "censusPop": li["census_pop"], "miles": li["miles"]},
    "countyUnit": {"pop": lc["pop"], "miles": lc["miles"]},
    "bg": {"pop": lb["pop"], "miles": lb["miles"], "cityPopState": tot_citypop},
}

# ---------- 2. Lane-mile direct distribution, June 2026 ----------
lm = openpyxl.load_workbook(RAW / "lanemiles_2026.xlsx", data_only=True, read_only=True)["Main - LMDD Calculation"]
lm = [list(r) for r in lm.iter_rows(values_only=True) if r and r[4]]
paid_lm = [r for r in lm if r[8] == "YES"]
total_lm = sum(r[11] for r in paid_lm)
close(total_lm, 32616117.56, 1, "lane-mile total vs the Comptroller memo"); assert len(paid_lm) == 104, len(paid_lm)
def lmu(code):
    r = next(r for r in lm if str(r[3]) == code)
    return {"miles": r[5], "eligible": r[8] == "YES", "amount": r[11] if r[8] == "YES" else 0}
lane = {"total": total_lm, "units": len(paid_lm), "marion": lmu("4910000"), "bg": lmu("4930312"), "lawrence": lmu("4930306")}

# ---------- 3. Statewide FY2026, from the legislature's tax handbook ----------
doc = fitz.open(RAW / "handbook_fy2026.pdf")
def page_with(*needles):
    for i, p in enumerate(doc):
        t = p.get_text(sort=True)
        if all(n in t for n in needles): return i, re.sub(r"[ \t]+", " ", t)
    raise AssertionError(needles)
i, t = page_with("DISTRIBUTION OF MOTOR VEHICLE HIGHWAY FUND")
def money(label):
    return float(re.search(re.escape(label) + r"\s*\$?([\d,]+)", t).group(1).replace(",", ""))
mvh = {"indot": money("Indiana Department of Transportation"), "counties": money("Counties"), "cities": None,
       "total": money("Net Distributions Total"), "gross": money("Total Gross Receipts"), "page": i + 1}
mvh["counties"] = float(re.search(r"\nCounties ([\d,]+)", t.replace("\n ", "\n")).group(1).replace(",", ""))
mvh["cities"] = money("Cities and Towns")
close(mvh["indot"] + mvh["counties"] + mvh["cities"], mvh["total"], 2, "MVH distributions add up")
close(mvh["indot"] / mvh["total"], 0.62, 0.001, "INDOT share"); close(mvh["counties"] / mvh["total"], 0.2587, 0.001, "county share")
close(mvh["cities"] / mvh["total"], 0.1213, 0.001, "city share")
i, flow = page_with("Indiana Transportation Funding", "FY 2026")
for fig in ("$1668.8M", "$1,639.9M", "$454.3M", "$213.8M", "$87.9M", "$98.8M", "$15.5M", "$11.6M", "$286.3M", "$168M", "$175M", "$32.6M", "$82.4M"):
    assert fig in flow, ("flowchart figure missing", fig)
close(87.9 + 98.8 + 15.5 + 11.6, 213.8, 0.05, "matching grant fund sources"); close(454.3 * 0.37, 168, 0.5, "37% of the road and street fund")
state = {"mvh": mvh, "flowPage": i + 1}

# ---------- 4. What Indianapolis and Beech Grove reported receiving (Gateway annual financial reports) ----------
URL = "https://gateway.ifionline.org/public/download.aspx"
def gateway(unit_type, unit, year):
    f = RAW / f"receipts_{unit.split()[0].lower()}_{year}.txt"
    if not f.exists():
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        op.addheaders = [("User-Agent", "Mozilla/5.0")]
        page = op.open(URL).read().decode("utf-8", "replace")
        form = {}
        for tag in re.findall(r'<input[^>]*type="hidden"[^>]*>', page):
            n, v = re.search(r'name="([^"]*)"', tag), re.search(r'value="([^"]*)"', tag)
            if n: form[n.group(1)] = v.group(1) if v else ""
        P = "ctl00$ContentPlaceHolder1$"
        st = '{"logEntries":[],"value":"%s","text":"%s","enabled":true,"checkedIndices":[],"checkedItemsTextOverflows":false}'
        form.update({P + "RadComboBox1": "Annual Financial Reports", P + "RadComboBox1_ClientState": st % (("Annual Financial Reports",) * 2),
                     P + "RadComboBox2": "Detailed Receipts", P + "RadComboBox2_ClientState": st % (("Detailed Receipts",) * 2),
                     P + "DropDownListUnitType": unit_type, P + "DropDownListYear": str(year), P + "button_download1": "Download"})
        lines = op.open(URL, urllib.parse.urlencode(form).encode(), timeout=300).read().decode("latin-1").splitlines()
        keep = [lines[0]] + [l for l in lines[1:] if f"|{unit}|" in l]
        assert len(keep) > 40, (unit, year, len(keep))
        f.write_text("\n".join(keep) + "\n", encoding="latin-1")
    return list(csv.DictReader(open(f, encoding="latin-1"), delimiter="|"))

def total(rs, funds, test=lambda r: True):
    return round(sum(float(r["amount"] or 0) for r in rs if r["unit_fund_number"] in funds and test(r)), 2)
indy, beech = [], []
for y in (2023, 2024, 2025):
    r = gateway("Special", "INDIANAPOLIS CONSOLIDATED CITY", y)
    gas = lambda x: "GASOLINE TAX" in x["receipt_name"]
    row = {"year": y, "mvhOpen": total(r, {"15152"}, gas), "mvhRestricted": total(r, {"15156"}, gas),
           "lrs": total(r, {"15153"}, gas), "wheel": total(r, {"15151"}, lambda x: x["Receipt_Code"] == "R137")}
    # state law: at least 50% of MVH for construction through 2023, 65% for Indianapolis after
    close(row["mvhRestricted"] / (row["mvhOpen"] + row["mvhRestricted"]), 0.5 if y == 2023 else 0.65, 0.005, f"Indianapolis restricted MVH share {y}")
    indy.append(row)
    b = gateway("City/Town", "BEECH GROVE CIVIL CITY", y)
    beech.append({"year": y,
                  "mvhState": total(b, {"2201"}, lambda x: x["Receipt_Code"] == "R116"),
                  "mvhWheel": total(b, {"2201"}, lambda x: "WHEEL TAX" in x["receipt_name"]),
                  "mvhRestricted": total(b, {"2203"}, lambda x: "RESTRICTED" in x["receipt_name"]),
                  "lrs": total(b, {"2202"}, lambda x: x["Receipt_Code"] == "R113"),
                  "grant": total(b, {"4600"}, lambda x: x["Receipt_Code"] == "R414")})
assert all(v > 0 for row in indy + beech for v in row.values())

(HERE / "data.json").write_text(json.dumps({"formula": formula, "lane": lane, "state": state, "indy": indy, "beech": beech}, indent=1) + "\n")
print("ok", json.dumps({"mvh": mvh, "indy": indy, "beech": beech, "lane": lane["marion"]})[:1500])
