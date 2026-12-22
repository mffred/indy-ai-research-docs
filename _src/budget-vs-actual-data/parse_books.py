"""Proposed vs. adopted vs. actual spending, by department, from the City of Indianapolis and Marion County budget books.
Run: python3 _src/budget-vs-actual-data/parse_books.py   (needs PyMuPDF: pip install pymupdf)

Every budget book has a "Budget by Department by Service" table with five columns: two years of actual spending,
last year's adopted and revised budgets, and the new year's budget (introduced in the proposed book, adopted in the
adopted book). Lining the books up gives, for each year:
  proposed  = the year's proposed (introduced) book, last column
  adopted   = the year's adopted book, last column
  revised   = the next year's book, "revised" column (the adopted budget plus changes the Council made during the year)
  actual    = the newest book that reports the year as an actual (the same rule /budget uses, so the two pages agree)
The books go in books/ (not committed; re-downloaded from BOOKS if missing).

The script stops unless every section adds up to its printed total and the departments add up to the printed
grand total, in every column of every book.
"""
import json, pathlib, re, urllib.request
import fitz

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "books"
XMAPS = "https://xmaps.indy.gov/ODP/Download/OFM/Budget/{k}/{y}%20{k}%20Budget.pdf"
GA = "https://us-east-1-indy.graphassets.com/ActDBC5rvRWeCZlNNnLrDz/"
BOOKS = {f"{y}-{k.lower()}": XMAPS.format(y=y, k=k) for y in range(2018, 2025) for k in ("Proposed", "Adopted")}
BOOKS.update({"2026-proposed": GA + "cme773xzx06mo07leee33ngbm", "2026-adopted": GA + "cmlbepoky0d9d07iqv9rd0eb4",
              "2027-proposed": GA + "cmt965kw511q707lc532lb3zf"})
NUM = re.compile(r"^\(?[\d,]+\)?$")
SECTIONS = ["ps", "cj", "ci", "ex", "db"]

def fetch(name):
    pdf = RAW / f"{name}.pdf"
    if not pdf.exists():
        RAW.mkdir(exist_ok=True)
        req = urllib.request.Request(BOOKS[name], headers={"User-Agent": "Mozilla/5.0"})
        pdf.write_bytes(urllib.request.urlopen(req).read())
    return fitz.open(pdf)

def rows(page):
    words = []
    for w in page.get_text("words"):
        r = fitz.Rect(w[:4]) * page.rotation_matrix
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
    t = t.lstrip("$")
    if t in ("-", "—", ""):
        return 0
    neg = t.startswith("(")
    v = int(t.strip("()").replace(",", ""))
    return -v if neg else v

def find_table(doc):
    """First page of the department table: it names the IMPD row and has the five-year header."""
    for i, p in enumerate(doc):
        t = " ".join(p.get_text().split())
        # The 2026 proposed book's copy has no heading, so also accept the table's own first rows
        titled = re.search(r"Budget [Bb]y Department [Bb]y Service", t) or re.search(r"Actual Actual Adopted Revised (Introduced|Adopted) Public Safety", t)
        if titled and re.search(r"Metro(politan)? Police", t) and "Actual Actual" in t:
            return i
    return None

def parse(name):
    doc = fetch(name)
    start = find_table(doc)
    if start is None:
        return None   # 2019 and 2023 proposed books have no department table
    years = None
    depts, totals, grand, pending, section = [], [], None, "", 0
    for n in (start, start + 1):
        for r in rows(doc[n]):
            toks = [t for t in r if t != "$"]
            yrs = [t for t in toks if re.fullmatch(r"20\d\d", t)]
            # The year header, sometimes after a page number or on the title line itself ("... by Service 2019 2020 ...")
            if len(toks) >= 5 and all(re.fullmatch(r"20\d\d", t) for t in toks[-5:]):
                years = years or [int(t) for t in toks[-5:]]; continue
            line = " ".join(toks)
            if re.match(r"Total ?- ?All", line):   # "Total - All Departments": its dash isn't a zero
                grand = [val(t) for t in toks[-5:]]; break
            # The amounts are the row's last five words; a dash in a name ("MC Prosecutor - Child Support") isn't one
            isnum = lambda t: bool(NUM.match(t.lstrip("$"))) or t in ("-", "—")
            if len(toks) > 5 and all(isnum(t) for t in toks[-5:]) and not isnum(toks[-6]):
                label, nums = " ".join(toks[:-5]).strip(), [val(t) for t in toks[-5:]]
            else:
                label, nums = line.strip(), []
            if len(nums) != 5:
                # A wrapped label ("Community Dev., Infrastructure," then "Governance Total ...") or a heading
                pending = label if label.endswith(",") else ""
                continue
            label = (pending + " " + label).strip() if pending else label
            pending = ""
            if re.match(r"Total ?- ?All", label):
                grand = nums; break
            if label.endswith("Total"):
                totals.append((label, nums)); section += 1; continue
            sec = SECTIONS[min(section, 4)]
            # Police and fire pensions: a separate "Pension Obligations" line until the 2024 adopted book folded them
            # into IMPD and IFD. Counting them as public safety in every year keeps the groups comparable.
            if re.search(r"pension", label, re.I):
                sec = "ps"
            depts.append({"name": label, "sec": sec, "printed": SECTIONS[min(section, 4)], "v": nums})
        if grand:
            break
    assert years and grand, (name, years, grand)
    # A column is usable only if every printed section total equals its departments and they add to the grand total.
    # (Some old books' oldest column doesn't: the 2018 book's 2015 public safety total is $11.3M more than its rows.)
    ok = []
    for c in range(5):
        # within $10: the books round each row to the dollar, so their printed totals can be a few dollars off
        good = abs(sum(d["v"][c] for d in depts) - grand[c]) <= 10
        for k, (label, nums) in enumerate(totals):
            good &= abs(sum(d["v"][c] for d in depts if d.get("printed", d["sec"]) == SECTIONS[k]) - nums[c]) <= 10
        ok.append(good)
    return {"years": years, "depts": depts, "grand": grand, "page": start + 1, "ok": ok}

# Department names change over the years ("Indpls Fire Dept" → "Indianapolis Fire Department"): one key per department
ALIAS = [
    (r"police", "impd"), (r"fire", "ifd"), (r"public health", "ophs"), (r"mesa|emergency serv|emergency mgmt", "mesa"),
    (r"sheriff", "sheriff"), (r"superior", "superior"), (r"circuit", "circuit"), (r"child support", "childsupport"),
    (r"prosecutor", "prosecutor"), (r"public defender", "pd"), (r"community corr", "mccc"), (r"forensic", "forensic"),
    (r"coroner", "coroner"), (r"parks", "parks"), (r"public works", "dpw"), (r"metropolitan dev|metro dev", "dmd"),
    (r"neighborhood", "bns"), (r"animal", "animal"), (r"cooperative|coop", "coop"), (r"mayor", "mayor"),
    (r"minority", "mwbd"), (r"equity", "equity"), (r"audit", "audit"), (r"council", "council"),
    (r"corporation counsel", "counsel"), (r"finance", "ofm"), (r"telecom", "telecom"), (r"information serv", "isa"),
    (r"auditor", "auditor"), (r"assessor", "assessor"), (r"treasurer", "treasurer"), (r"clerk", "clerk"),
    (r"election", "election"), (r"voter", "voter"), (r"recorder", "recorder"), (r"surveyor", "surveyor"),
    (r"non-?dep", "nondept"), (r"city debt|consolidated city debt", "citydebt"), (r"county debt", "countydebt"),
    (r"pension", "pension"),
]
def key(name):
    n = name.lower()
    if "audit" in n and "perform" in n: return "audit"
    for pat, k in ALIAS:
        if re.search(pat, n):
            return k
    raise SystemExit(f"unmapped department: {name}")

books = {name: t for name in sorted(BOOKS) if (t := parse(name))}
assert sorted(set(BOOKS) - set(books)) == ["2019-proposed", "2023-proposed"], set(BOOKS) - set(books)
order = sorted(books, key=lambda b: (int(b[:4]), b.endswith("adopted")))   # newest last; adopted after proposed
# 2016 and earlier: the only books reporting them (2018, 2019) print totals their rows don't add up to
YEARS = list(range(2017, 2028))
out = {"years": YEARS, "cats": {}, "depts": {}, "names": {}, "sec": {}, "sources": {}}

def pick(col_year, kind):
    """(book, column) holding a year's figure.
    actual: the newest book that reports the year as an actual. Later books restate earlier years: the 2024 adopted
      book added federal pandemic (ARPA) spending to 2021 and 2022 (2021 goes from $1.33B to $1.51B), so the newest
      copy is the most complete count of what was spent. Adopted beats proposed for the same year.
    revised: the next year's book, revised column (adopted version preferred)."""
    col = {"actual": (0, 1), "revised": (3,)}[kind]
    best = None
    for b in order:
        for c in col:
            if books[b]["years"][c] == col_year:
                best = (b, c)
    return best

def series(kind, y):
    if kind == "proposed":
        b = f"{y}-proposed"; return (b, 4) if b in books else None
    if kind == "adopted":
        b = f"{y}-adopted"
        if b in books: return (b, 4)
        # No adopted book: 2025 (not posted anywhere), use the next book's "adopted" column; 2027's adopted ordinance
        # matches the introduced one line for line (see /budget), so 2027 adopted = the 2027 introduced book.
        for nb in reversed(order):
            if books[nb]["years"][2] == y: return (nb, 2)
        return (f"{y}-proposed", 4) if y == 2027 else None
    return pick(y, kind)

for kind in ("proposed", "adopted", "revised", "actual"):
    out["cats"][kind], out["sources"][kind] = {}, {}
    for y in YEARS:
        src = series(kind, y)
        if not src: continue
        b, c = src
        assert books[b]["ok"][c], (kind, y, b, c, "column doesn't add up to the book's printed totals")
        out["sources"][kind][y] = {"book": b, "page": books[b]["page"], "url": BOOKS[b]}
        cats = {s: 0 for s in SECTIONS}
        for d in books[b]["depts"]:
            k = key(d["name"])
            cats[d["sec"]] += d["v"][c]
            out["depts"].setdefault(k, {}).setdefault(kind, {})[y] = out["depts"].get(k, {}).get(kind, {}).get(y, 0) + d["v"][c]
            out["names"][k] = d["name"]; out["sec"][k] = d["sec"]
        out["cats"][kind][y] = cats

# 2019's proposed book has no department table, only the "2019 Introduced Appropriations" chart (p. 8, $ millions):
P19 = {"ps": 439.1, "cj": 264.2, "ci": 295.8, "ex": 95.5, "db": 79.7}
pg8 = " ".join(fetch("2019-proposed")[7].get_text().split())
for label, v in [("Public Safety Initiatives", 439.1), ("Criminal Justice Services", 264.2), ("Other Public Svcs", 295.8), ("Exec., Leg., Admin. Svcs", 95.5), ("Debt Service & Pension", 79.7)]:
    assert f"{label}, {v}," in pg8, label
# Its "Debt Service & Pension" slice can't be split, so public safety and debt are left out; "psdb" keeps the total right.
out["cats"]["proposed"][2019] = {"cj": round(P19["cj"] * 1e6), "ci": round(P19["ci"] * 1e6), "ex": round(P19["ex"] * 1e6),
                                 "psdb": round((P19["ps"] + P19["db"]) * 1e6)}
out["sources"]["proposed"][2019] = {"book": "2019-proposed", "page": 8, "url": BOOKS["2019-proposed"], "rounded": True}

# 2023's proposed book has no department table either, but its "Revenues and Expenses by Function" summary (p. 15)
# has the 2023 introduced budget by group. Its 2022 adopted column must equal the 2022 adopted book's, group by group.
FN = {"Public Safety Initiatives": "ps", "Criminal Justice Services": "cj", "Other Public Services": "ci",
      "Executive, Legislative & Administrative": "ex", "Debt Service & Pension Obligations": "db"}
fn, uses = {}, False
for r in rows(fetch("2023-proposed")[14]):
    line = " ".join(t for t in r if t != "$")
    uses = uses or line.startswith("Uses")
    m = re.match(r"^(.+?) ([\d,() -]+)$", line)
    if uses and m and m.group(1) in FN | {"Total": 0}:
        fn[m.group(1)] = [val(t) for t in m.group(2).split()]
assert len(fn) == 6 and all(len(v) == 5 for v in fn.values()), fn
for c in range(5):
    assert abs(sum(fn[k][c] for k in FN) - fn["Total"][c]) <= 10
# Compare with the books' printed groups (pensions under debt, as this summary has them)
printed = lambda b, c: {sec: sum(d["v"][c] for d in books[b]["depts"] if d["printed"] == sec) for sec in SECTIONS}
p22, p23 = printed("2022-adopted", 4), printed("2023-adopted", 4)
for k, sec in FN.items():
    assert abs(fn[k][3] - p22[sec]) <= 10, (k, fn[k][3], p22[sec])
    # The Council adopted the 2023 budget exactly as proposed, group by group
    assert abs(fn[k][4] - p23[sec]) <= 10, (k, fn[k][4], p23[sec])
# So the 2023 proposal by group equals the adopted one (with pensions moved to public safety like every other year)
out["cats"]["proposed"][2023] = dict(out["cats"]["adopted"][2023])
out["sources"]["proposed"][2023] = {"book": "2023-proposed", "page": 15, "url": BOOKS["2023-proposed"], "summary": True}

# Cross-check: the adopted book's last column against the next year's "adopted" column (a restatement shows up here)
restated = []
for y in YEARS:
    b = f"{y}-adopted"
    if b in books:
        for nb in order:
            if books[nb]["years"][2] == y and nb != b:
                diff = books[nb]["grand"][2] - books[b]["grand"][4]
                if diff: restated.append({"year": y, "book": nb, "diff": diff})
out["restated_adopted"] = restated

# How these actuals compare with /budget's SPEND table ($ millions). They differ only by classification and restatement:
# /budget takes 2019-2021 from an earlier summary table, with police and fire pensions moved from debt to public safety.
BUDGET_PAGE = {2019: (490.4, 256.0, 287.1, 93.7, 106.2), 2020: (463.6, 262.6, 295.0, 91.1, 445.0), 2021: (512.8, 265.8, 320.8, 100.1, 309.3),
               2022: (538.9, 262.2, 322.2, 334.9, 142.9), 2023: (519.5, 290.9, 420.4, 317.1, 108.6), 2024: (608.3, 309.0, 398.8, 216.9, 179.1),
               2025: (672.9, 328.7, 433.2, 131.4, 110.3)}
out["budget_page_total"] = {y: round(sum(v), 1) for y, v in BUDGET_PAGE.items()}
for y in (2022, 2023, 2024, 2025):   # same books, same classification: these must match exactly
    got = tuple(round(out["cats"]["actual"][y][s] / 1e6, 1) for s in SECTIONS)
    assert got == BUDGET_PAGE[y] or y == 2022 and got[:2] + got[3:] == BUDGET_PAGE[y][:2] + BUDGET_PAGE[y][3:], (y, got)

(HERE / "data.json").write_text(json.dumps(out, separators=(",", ":")))
for kind in ("proposed", "adopted", "revised", "actual"):
    print(kind, {y: round(sum(v.values()) / 1e6, 1) for y, v in out["cats"][kind].items()})
print("restated adopted totals:", restated)
