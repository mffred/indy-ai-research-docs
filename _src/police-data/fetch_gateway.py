#!/usr/bin/env python3
"""Download the state's Gateway "Disbursements by Fund and Department" files for cities and towns and keep the
rows for Beech Grove, Lawrence, Speedway and Southport, to raw/gateway-cities.json, for /police/other-cities.
Source: gateway.ifionline.org/public/download.aspx, Annual Financial Reports (self-reported by each city)."""
import csv, io, json, re, urllib.request, urllib.parse, http.cookiejar
from datetime import date
from pathlib import Path

URL = "https://gateway.ifionline.org/public/download.aspx"
RAW = Path(__file__).parent / "raw"
YEARS = (2023, 2024, 2025)
UNITS = {"BEECH GROVE CIVIL CITY": "Beech Grove", "LAWRENCE CIVIL CITY": "Lawrence",
         "SPEEDWAY CIVIL TOWN": "Speedway", "SOUTHPORT CIVIL CITY": "Southport"}

def download(year):
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    op.addheaders = [("User-Agent", "Mozilla/5.0")]
    page = op.open(URL, timeout=120).read().decode("utf-8", "replace")
    form = {}
    for tag in re.findall(r'<input[^>]*type="hidden"[^>]*>', page):
        n, v = re.search(r'name="([^"]*)"', tag), re.search(r'value="([^"]*)"', tag)
        if n:
            form[n.group(1)] = v.group(1) if v else ""
    P = "ctl00$ContentPlaceHolder1$"
    state = '{"logEntries":[],"value":"%s","text":"%s","enabled":true,"checkedIndices":[],"checkedItemsTextOverflows":false}'
    report, table = "Annual Financial Reports", "Disbursements by Fund and Department"
    form.update({P + "RadComboBox1": report, P + "RadComboBox1_ClientState": state % (report, report),
                 P + "RadComboBox2": table, P + "RadComboBox2_ClientState": state % (table, table),
                 P + "DropDownListUnitType": "City/Town", P + "DropDownListYear": str(year), P + "button_download1": "Download"})
    return op.open(URL, urllib.parse.urlencode(form).encode(), timeout=300).read().decode("latin-1")

rows = []
for year in YEARS:
    reader = csv.DictReader(io.StringIO(download(year)), delimiter="|", quoting=csv.QUOTE_NONE)
    found = [[year, UNITS[r["unit_name"]], r["department_name"], r["disburse_class_name"], float(r["amount"] or 0)]
             for r in reader if r["cnty_description"] == "Marion" and r["unit_name"] in UNITS]
    assert {r[1] for r in found} == set(UNITS.values()), (year, {r[1] for r in found})
    rows += found
RAW.mkdir(exist_ok=True)
(RAW / "gateway-cities.json").write_text(json.dumps({"fetched": date.today().isoformat(), "years": YEARS, "rows": rows}))
print(len(rows), "rows")
