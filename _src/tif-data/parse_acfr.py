"""Pulls every tax increment bond out of the City of Indianapolis's audited annual financial reports (ACFR)
into acfr_tif_bonds.csv. Run: python3 _src/tif-data/parse_acfr.py   (needs PyMuPDF: pip install pymupdf)

Source: the city's Annual Comprehensive Financial Report, as filed with the Indiana State Board of Accounts.
The table is in the notes to the financial statements, "C. Tax Increment Revenue Bonds" (dollars in thousands).
The PDFs go in acfr-raw/ (not committed; re-downloaded from REPORTS if missing).

The build stops unless the rows add up to the report's own printed subtotals, so a misread row can't slip through.
"""
import csv, pathlib, re, urllib.request
import fitz

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "acfr-raw"
REPORTS = {
    # year: (url, table pages, printed totals in $ thousands: public before discount, discount, direct+developer, grand total)
    2024: ("https://audit.sboa.in.gov/WebReports/14620A.pdf", [102, 103], (567885, -11143, 228744, 785486)),
    2023: ("https://www.in.gov/sboa/WebReports/84081A.pdf", [103, 104], (643509, -17468, 219655, 845696)),
}
DATE = re.compile(r"^\d\d/\d\d/\d{4}$")
AMT = re.compile(r"^\(?[\d,]+\)?$")

def num(s):
    return int(s.replace(",", "").replace("(", "-").replace(")", ""))

def lines(doc, pages):
    """Words regrouped into printed rows. The pages are stored rotated, so undo that first."""
    for n in pages:
        p = doc[n - 1]
        words = []
        for w in p.get_text("words"):
            r = fitz.Rect(w[:4]) * p.rotation_matrix
            words.append((round((r.y0 + r.y1) / 2), r.x0, w[4]))
        words.sort()
        rows = []
        for y, x, t in words:
            if rows and abs(rows[-1][0] - y) <= 3:
                rows[-1][1].append((x, t))
            else:
                rows.append([y, [(x, t)]])
        for _, items in rows:
            yield n, sorted(items)

def parse(year):
    url, pages, (pub_total, discount, other_total, grand) = REPORTS[year]
    pdf = RAW / f"city-{year}.pdf"
    if not pdf.exists():
        RAW.mkdir(exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        pdf.write_bytes(urllib.request.urlopen(req).read())
    doc = fitz.open(pdf)
    out, totals, section, held = [], {}, None, None
    for n, items in lines(doc, pages):
        text = " ".join(t for _, t in items)
        name = " ".join(t for x, t in items if x < 460 and not DATE.match(t)).strip()
        dates = [t for _, t in items if DATE.match(t)]
        amts = [t for x, t in items if x > 680 and AMT.match(t)]
        if text.startswith("Redevelopment District, Series 1999B"):
            held = "Redevelopment District, Series 1999B (capital appreciation)"; continue
        if "Direct Borrowings and Direct Placement Bonds" in text: section = "direct"; continue
        if text.strip() == "Developer Backed Bonds": section = "developer"; continue
        if "Issue Date" in text: section = section or "public"; continue
        if re.match(r"(Total|Less:)", name) and amts and not dates:
            totals[name] = num(amts[-1]); continue
        if len(dates) == 2 and amts:
            if name == "Capital appreciation": name = held
            rate = " ".join(t for x, t in items if 590 < x < 680 and t != "$")
            out.append({"name": re.sub(r"\(\s+", "(", name), "section": section, "issued": dates[0],
                        "matures": dates[1], "rate": rate, "outstanding_k": num(amts[-1]), "page": n})
    s = lambda sec: sum(r["outstanding_k"] for r in out if r["section"] == sec)
    assert s("public") == pub_total, (year, s("public"), pub_total)
    assert totals["Less: discount"] == discount
    assert s("direct") + s("developer") == other_total, (year, s("direct") + s("developer"))
    assert pub_total + discount + other_total == grand == totals["Total tax increment revenue bonds (direct and public offerings)"]
    return out

def key(name):
    """Same bond, both years: the series and project in parentheses, ignoring small wording changes."""
    k = re.sub(r"Federally Taxable\s*-\s*|Taxable\s*", "", name)
    k = re.sub(r"Project-\s*Draw", "Project-Draw", k)
    return re.sub(r"[^a-z0-9]", "", k.lower())

rows = {}
for year in (2023, 2024):
    for r in parse(year):
        k = key(r["name"])
        row = rows.setdefault(k, {"name": r["name"], "section": r["section"], "issued": r["issued"], "matures": r["matures"],
                                  "rate": r["rate"], "out_2023_k": "", "out_2024_k": ""})
        assert not row[f"out_{year}_k"], ("two rows share a key", r["name"])
        row[f"out_{year}_k"] = r["outstanding_k"]
        row.update(name=r["name"], section=r["section"], rate=r["rate"], matures=r["matures"])

with open(HERE / "acfr_tif_bonds.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["name", "section", "issued", "matures", "rate", "out_2023_k", "out_2024_k"])
    w.writeheader()
    for r in sorted(rows.values(), key=lambda r: (r["section"] != "public", r["section"], r["issued"][-4:] + r["issued"][:5])):
        w.writerow(r)
print(len(rows), "bonds written to acfr_tif_bonds.csv")
