"""Pulls the yearly receipts of Indianapolis's TIF funds from the state's Gateway annual financial reports.

Run: python3 _src/tif-data/fetch_afr.py   (writes afr_tif_receipts.csv; raw files are kept in afr-raw/, gitignored)

Source: gateway.ifionline.org/public/download.aspx, Annual Financial Reports -> Detailed Receipts, unit type
Special (the city files as INDIANAPOLIS CONSOLIDATED CITY). Each statewide year file is a pipe-delimited text file;
only Indianapolis rows are kept in afr-raw/indy_rec_<year>.txt. Fund-level TIF detail starts in 2016: before that
the city reported TIF money in a few pooled funds ("REVENUE BONDS", "REDEVELOPMENT DISTRICT BONDS"), which can't be
split by district. afr_tif_funds.csv says which fund belongs to which district.
"""
import csv, re, sys, pathlib, urllib.request, urllib.parse, http.cookiejar, collections

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "afr-raw"
YEARS = range(2016, 2026)
URL = "https://gateway.ifionline.org/public/download.aspx"

def download(year):
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    op.addheaders = [("User-Agent", "Mozilla/5.0")]
    page = op.open(URL).read().decode("utf-8", "replace")
    form = {}
    for tag in re.findall(r'<input[^>]*type="hidden"[^>]*>', page):
        n, v = re.search(r'name="([^"]*)"', tag), re.search(r'value="([^"]*)"', tag)
        if n: form[n.group(1)] = v.group(1) if v else ""
    P = "ctl00$ContentPlaceHolder1$"
    state = '{"logEntries":[],"value":"%s","text":"%s","enabled":true,"checkedIndices":[],"checkedItemsTextOverflows":false}'
    form.update({P + "RadComboBox1": "Annual Financial Reports", P + "RadComboBox1_ClientState": state % (("Annual Financial Reports",) * 2),
                 P + "RadComboBox2": "Detailed Receipts", P + "RadComboBox2_ClientState": state % (("Detailed Receipts",) * 2),
                 P + "DropDownListUnitType": "Special", P + "DropDownListYear": str(year), P + "button_download1": "Download"})
    text = op.open(URL, urllib.parse.urlencode(form).encode()).read().decode("latin-1")
    lines = text.splitlines()
    keep = [lines[0]] + [l for l in lines[1:] if "|INDIANAPOLIS CONSOLIDATED CITY|" in l]
    assert len(keep) > 100, (year, len(keep))
    (RAW / f"indy_rec_{year}.txt").write_text("\n".join(keep) + "\n", encoding="latin-1")

RAW.mkdir(exist_ok=True)
for y in YEARS:
    if "--refresh" in sys.argv or not (RAW / f"indy_rec_{y}.txt").exists():
        print("downloading", y); download(y)

funds = {r["fund"] for r in csv.DictReader(open(HERE / "afr_tif_funds.csv"))}
tot = collections.Counter()
for y in YEARS:
    for r in csv.DictReader(open(RAW / f"indy_rec_{y}.txt", encoding="latin-1"), delimiter="|"):
        if r["unit_fund_number"] in funds:
            tot[(y, r["unit_fund_number"], r["unit_fund_name"].strip(), r["Receipt_Code"], r["receipt_name"].split("/")[0].strip())] += float(r["amount"] or 0)
with open(HERE / "afr_tif_receipts.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["year", "fund", "fund_name", "code", "receipt", "amount"])
    for k in sorted(tot): w.writerow([*k, f"{tot[k]:.2f}"])
print(len(tot), "rows")
