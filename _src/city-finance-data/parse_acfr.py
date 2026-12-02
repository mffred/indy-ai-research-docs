"""Reads the City of Indianapolis's 2025 Annual Comprehensive Financial Report (ACFR) into data.json for /city-finances.
Run: python3 _src/city-finance-data/parse_acfr.py   (needs PyMuPDF: pip install pymupdf)

Source: the city's audited annual financial report for the year ended December 31, 2025 (issued June 24, 2026),
published by the Office of Finance and Management. Most tables come from its statistical section, which repeats
ten years (2016-2025) of figures, so one report gives the whole trend. Dollars are in thousands, as printed.
The PDF is downloaded to acfr-2025.pdf (not committed) if it isn't already there.

The script stops unless every table adds up to the report's own printed total, so a misread row can't slip through.
"""
import json, pathlib, re, urllib.request
import fitz

HERE = pathlib.Path(__file__).resolve().parent
URL = "https://us-east-1-indy.graphassets.com/ActDBC5rvRWeCZlNNnLrDz/cmqz9gufm2d0s07lil6trn2it"
PDF = HERE / "acfr-2025.pdf"
YEARS = list(range(2016, 2026))
NUM = re.compile(r"^\(?-?[\d,]+(\.\d+)?\)?$")

if not PDF.exists():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    PDF.write_bytes(urllib.request.urlopen(req).read())
doc = fitz.open(PDF)

def rows(n):
    """Words on PDF page n regrouped into printed rows. The pages are stored rotated, so undo that first."""
    p = doc[n - 1]
    words = []
    for w in p.get_text("words"):
        r = fitz.Rect(w[:4]) * p.rotation_matrix
        words.append((round((r.y0 + r.y1) / 2), r.x0, w[4]))
    words.sort()
    out = []
    for y, x, t in words:
        if out and abs(out[-1][0] - y) <= 3:
            out[-1][1].append((x, t))
        else:
            out.append([y, [(x, t)]])
    return [[t for _, t in sorted(items)] for _, items in out]

def val(t):
    if t in ("—", "-"):
        return 0
    neg = t.startswith("(")
    v = float(t.strip("()").replace(",", ""))
    v = int(v) if v.is_integer() else v
    return -v if neg else v

def split(tokens):
    """A row as (label, numbers): the label is everything before the first number or dash."""
    clean = lambda t: t.lstrip("$").rstrip("%")   # "$248,597" and "15%" are single words on some pages
    toks = [clean(t) if NUM.match(clean(t)) else t for t in tokens if t not in ("$", "%")]
    for i, t in enumerate(toks):
        if NUM.match(t) or t in ("—",):
            return " ".join(toks[:i]), [val(x) for x in toks[i:] if NUM.match(x) or x in ("—", "-")]
    return " ".join(toks), []

def table(n, labels, width=10, start=None, stop=None):
    """{label: numbers} for each wanted row on page n, searched between the rows starting with start and stop."""
    found, on = {}, start is None
    for r in rows(n):
        label, nums = split(r)
        if start and label.startswith(start):
            on = True
        if stop and on and label.startswith(stop) and label not in labels:
            break
        if on and label in labels and label not in found:
            assert len(nums) == width, (n, label, nums)
            found[label] = nums
    missing = [l for l in labels if l not in found]
    assert not missing, (n, missing)
    return found

def check_sum(name, parts, total):
    for i in range(len(total)):
        s = sum(p[i] for p in parts)
        assert s == total[i], (name, i, s, total[i])

def by_year(series):
    return dict(zip(YEARS, series))

data = {"source": URL, "years": YEARS}

# ---------- Schedule 5: Changes in fund balances, governmental funds (report p. 148) ----------
P5 = 200
REV = ["Taxes", "Licenses and permits", "Charges for services", "Intergovernmental revenues", "Intragovernmental revenues",
       "Traffic violations and court fees", "Interest and other operating revenues"]
EXP = ["General government", "Public safety", "Public works", "Health and welfare", "Cultural and recreation",
       "Urban redevelopment and housing", "Economic development and assistance", "Capital outlays",
       "Redemption of bonds, notes and financed purchase and subscription obligations", "Interest on bonds and notes",
       "Bond and note issuance costs", "Lease payments and other"]
OTHER = ["Bonds and notes issued", "Premium on bonds and notes issued", "Refunding bonds issued", "Transfers in",
         "Total other financing sources (uses)", "Net change in fund balances (deficits)", "Debt service expenditures",
         "Noncapital expenditures", "Debt service as a percentage of noncapital expenditures"]
s5 = table(P5, REV + ["Total revenues"] + EXP + ["Total expenditures"] + OTHER)
check_sum("revenues", [s5[k] for k in REV], s5["Total revenues"])
check_sum("expenditures", [s5[k] for k in EXP], s5["Total expenditures"])
# The report counts principal and interest as debt service (not issuance costs or lease payments)
check_sum("debt service", [s5[EXP[8]], s5[EXP[9]]], s5["Debt service expenditures"])
data["revenue"] = {k: s5[k] for k in REV}
data["revenue_total"] = s5["Total revenues"]
data["spending"] = {k: s5[k] for k in EXP}
data["spending_total"] = s5["Total expenditures"]
data["bonds_issued"] = s5["Bonds and notes issued"]
data["net_change"] = s5["Net change in fund balances (deficits)"]
data["debt_service"] = s5["Debt service expenditures"]
data["debt_service_pct"] = s5["Debt service as a percentage of noncapital expenditures"]

# ---------- Schedule 6: Tax revenues by source (report p. 149) ----------
taxes = {}
for r in rows(201):
    if r and re.fullmatch(r"20\d\d", r[0]):
        nums = [val(t) for t in r[1:] if NUM.match(t)]
        assert len(nums) == 5, r
        y = int(r[0])
        # Components add to the printed total, give or take a thousand dollars of the report's own rounding
        assert abs(sum(nums[:4]) - nums[4]) <= 1, (y, nums)
        taxes[y] = nums
assert sorted(taxes) == YEARS
data["taxes"] = {k: [taxes[y][i] for y in YEARS] for i, k in enumerate(["Property", "Local income tax", "Wheel tax", "Other"])}
data["taxes_total"] = [taxes[y][4] for y in YEARS]

# ---------- Schedule 4: Fund balances (report p. 147) ----------
GF = ["Restricted", "Committed", "Assigned", "Unassigned"]
s4 = table(199, GF + ["Total General Fund"], stop="All other")
check_sum("general fund balance", [s4[k] for k in GF], s4["Total General Fund"])
data["gf_balance"] = {k: s4[k] for k in GF}
data["gf_balance_total"] = s4["Total General Fund"]
s4o = table(199, ["Total all other governmental funds"], start="All other")
data["other_balance_total"] = s4o["Total all other governmental funds"]

# ---------- Schedule 1: Net position (report p. 144) ----------
NP = ["Net investment in capital assets", "Restricted", "Unrestricted (deficit)"]
s1 = table(196, NP + ["Total governmental activities net position (deficit)"])
check_sum("net position", [s1[k] for k in NP], s1["Total governmental activities net position (deficit)"])
data["net_position"] = {k: s1[k] for k in NP}

# ---------- Schedule 11: Ratios of outstanding debt (report p. 154) ----------
debt = {}
for r in rows(206):
    if r and re.fullmatch(r"20\d\d", r[0]):
        nums = [val(t.rstrip("%")) for t in r[1:] if NUM.match(t.rstrip("%")) or t == "—"]
        assert len(nums) == 11, r   # 8 debt types, total, % of personal income, per capita
        assert sum(nums[:8]) == nums[8], (r[0], sum(nums[:8]), nums[8])
        debt[int(r[0])] = nums
assert sorted(debt) == YEARS
DT = ["General obligation bonds", "Tax increment bonds", "Revenue bonds", "Notes and certificates of participation",
      "Capital leases (before 2022)", "Lease liabilities", "Software subscriptions", "Financed purchases"]
data["debt"] = {k: [debt[y][i] for y in YEARS] for i, k in enumerate(DT)}
data["debt_total"] = [debt[y][8] for y in YEARS]
data["debt_pct_income"] = [debt[y][9] for y in YEARS]
data["debt_per_capita"] = [debt[y][10] for y in YEARS]

# ---------- Schedule 7: Assessed value (report p. 150) ----------
av = {}
for r in rows(202):
    if r and re.fullmatch(r"20\d\d", r[0]):
        nums = [val(t) for t in r[1:] if NUM.match(t)]
        # row: index, residential, commercial, industrial, personal, other, total, tax rate, est. actual, %
        assert len(nums) == 10, r
        assert sum(nums[1:6]) == nums[6], (r[0], sum(nums[1:6]), nums[6])
        av[int(r[0])] = nums
assert sorted(av) == YEARS
AV = ["Residential", "Commercial", "Industrial", "Personal property", "Other"]
data["av"] = {k: [av[y][i + 1] for y in YEARS] for i, k in enumerate(AV)}
data["av_total"] = [av[y][6] for y in YEARS]
data["tax_rate"] = [av[y][7] for y in YEARS]

# ---------- Schedule 9: Principal property taxpayers, 2025 (report p. 152) ----------
PAY = re.compile(r"^(.+?) ([\d,]+) (\d+) ([\d.]+) (.+?) ([\d,]+) (\d+) ([\d.]+)$")
payers = []
for r in rows(204):
    m = PAY.match(" ".join(t for t in r if t not in ("$", "%")))
    if m:
        payers.append({"name": m.group(1).strip(), "av": val(m.group(2)), "pct": float(m.group(4))})
assert len(payers) == 20, len(payers)
assert sum(p["av"] for p in payers) == 4440125
# The report's own typo, fixed for display
for p in payers:
    p["name"] = p["name"].replace("Soutwest", "Southwest")
data["taxpayers"] = payers

# ---------- Schedule 16: Population (report p. 161) ----------
pop = {}
for r in rows(213):
    if r and re.fullmatch(r"20\d\d", r[0]):
        pop[int(r[0])] = val(r[1])
assert sorted(pop) == YEARS
data["population"] = [pop[y] for y in YEARS]

# ---------- Schedule 18: City employees (report p. 163) ----------
FTE = ["General Government", "Police Department", "Fire Department", "Other (Civilian)", "Public Works",
       "Parks and Recreation", "Redevelopment"]
s18 = table(215, FTE + ["Total full-time City employees"])
check_sum("employees", [s18[k] for k in FTE], s18["Total full-time City employees"])
data["fte"] = {k: s18[k] for k in FTE}

# ---------- General Fund, 2025 budget vs. actual (report p. 94) ----------
GREV = REV[:1] + ["Licenses and permits", "Charges for services", "Intergovernmental revenues", "Traffic violations and court fees",
                  "Intragovernmental revenues", "Interest and other operating revenues"]
GEXP = EXP[:8]
gb = table(134, GREV + ["Total revenues"] + GEXP + ["Total expenditures", "Fund balance at end of year"], width=4)
for col in range(4):
    assert sum(gb[k][col] for k in GREV) == gb["Total revenues"][col], ("GF revenue", col)
    assert sum(gb[k][col] for k in GEXP) == gb["Total expenditures"][col], ("GF spending", col)
data["gf_budget"] = {"revenue": {k: gb[k][:3] for k in GREV}, "spending": {k: gb[k][:3] for k in GEXP},
                     "revenue_total": gb["Total revenues"][:3], "spending_total": gb["Total expenditures"][:3]}

# ---------- Pensions: net pension liability by plan, 2024-2025 (MD&A, report p. 16) ----------
plans = {}
for r in rows(52):
    # "1977 Police & Fire" starts with a number, so take the plan name off before reading the amounts
    lead = ["1977 Police & Fire"] if r[:3] == ["1977", "Police", "&"] else []
    label, nums = split(r[4:] if lead else r)
    label = lead[0] if lead else label
    label = label.rstrip(" *")
    if label in ("Pre-1977 Police", "Pre-1977 Fire", "PERF", "1977 Police & Fire") and len(nums) == 2:
        plans[label] = {"2025": nums[0], "2024": nums[1]}
assert len(plans) == 4, plans
state = [v for k, v in plans.items() if k.startswith("Pre-1977")]
assert sum(p["2025"] for p in state) == 478719 and sum(p["2024"] for p in state) == 503568
# The MD&A text: "an unfunded net pension liability of $755.6 million"
assert round(sum(p["2025"] for p in plans.values()) / 100) == 7556
data["pensions"] = plans

# Pre-1977 plans, ten-year net pension liability (report p. 100)
pre = {"Police": {}, "Fire": {}}
cur = None
for r in rows(140):
    t = " ".join(r)
    if t.startswith("Police Pre-1977"): cur = "Police"; continue
    if t.startswith("Firefighters"): cur = "Fire"; continue
    m = re.match(r"^12/31/(20\d\d)", t)
    if cur and m:
        nums = [val(x) for x in r[1:] if NUM.match(x)]
        assert nums[0] - nums[1] == nums[2], t   # total liability minus plan assets = net liability
        pre[cur][int(m.group(1))] = nums[2]
assert all(sorted(v) == YEARS for v in pre.values())
data["pre1977"] = {k: [v[y] for y in YEARS] for k, v in pre.items()}

# ---------- Headline facts quoted from the MD&A (report p. 4), checked against the page text ----------
md = " ".join(doc[39].get_text().split())
for phrase in ["unfunded postemployment benefit obligation of $153.8 million", "$156.8 million or 18% of total general fund expenditures",
               "at least 10% of total general fund expenditures", "these internal targets are 15% for unassigned and 22% for unrestricted",
               "$224.4 million or 26% of total general fund expenditures", "at least 17% of total general fund expenditures"]:
    assert phrase in md, phrase

(HERE / "data.json").write_text(json.dumps(data, separators=(",", ":")))
print("data.json written:", len(json.dumps(data)), "bytes; every table ties to its printed total")
