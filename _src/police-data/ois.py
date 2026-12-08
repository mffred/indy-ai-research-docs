#!/usr/bin/env python3
"""IMPD's yearly police-shooting spreadsheets (linked from indy.gov) and the OI_Shooting flag in the use-of-force
feed -> ois.json. The spreadsheets name officers and residents: they stay in raw/ (gitignored) and only counts
are written out."""
import json, re, zipfile, datetime, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "raw" / "ois"
A, B = "https://us-east-1-indy.graphassets.com/ActDBC5rvRWeCZlNNnLrDz/", "https://citybase-cms-prod.s3.amazonaws.com/"
FILES = {2015: B + "5488cf528eae4aad8de49e1c8e28e2da.xlsx", 2016: B + "ae361e9aa2364c1fa66a0497b72662ff.xlsx",
         2017: B + "a8648af07d8e4f658a13c89b8e0e2fd9.xlsx", 2018: B + "12709a320bb54f29b5353f458f61af4f.xlsx",
         2019: B + "3675bcaef07740f793bb633a9369c0af.xlsx", 2020: A + "vvSXdwk1SMCltC94HXov", 2021: A + "tV7j5IcNSXK2sbGKNiDH",
         2022: A + "61PIrLmYSISFpktWH9w9", 2023: A + "cmcng0d2q1d8407lh4j5sncf2", 2024: A + "cmi3aiq5d1vwm07k18htu3ac6",
         2025: A + "cmm12636n0tb407lbsdf7zjoj", 2026: A + "cmt7gbfvu3n0c07ln4xqiyxeg"}
FEED = "https://gis.indy.gov/server/rest/services/IMPD/IMPD_UseOfForce_Public/MapServer/0/query?"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

def incident_dates(path):
    """One incident per row with a date in column A. Rows below it, for more officers, leave A empty."""
    sheet = ET.fromstring(zipfile.ZipFile(path).read("xl/worksheets/sheet1.xml"))
    out = []
    for c in sheet.iter(NS + "c"):
        v = c.find(NS + "v")
        if re.fullmatch(r"A\d+", c.get("r")) and c.get("t") is None and v is not None:
            out.append(datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(v.text))))
    return out

RAW.mkdir(parents=True, exist_ok=True)
files, other_year, latest = [], {}, None
for y, url in FILES.items():
    p = RAW / f"{y}.xlsx"
    if not p.exists():
        p.write_bytes(urllib.request.urlopen(url, timeout=120).read())
    dates = incident_dates(p)
    files.append(len(dates))
    if n := sum(d.year != y for d in dates):
        other_year[y] = n
    latest = max(dates)

q = urllib.parse.urlencode(dict(where="OI_Shooting='Yes'", outFields="CaseNum,iOccYr", returnGeometry="false", f="json"))
res = json.load(urllib.request.urlopen(FEED + q, timeout=120))
assert not res.get("exceededTransferLimit")
cases = {(r["attributes"]["iOccYr"], r["attributes"]["CaseNum"].strip().upper()) for r in res["features"]}
feed = [sum(1 for yr, _ in cases if yr == y) if y >= 2019 else None for y in FILES]

out = {"fetched": datetime.date.today().isoformat(), "years": list(FILES), "files": files, "feed": feed,
       "otherYear": other_year, "latest": latest.isoformat()}
(HERE / "ois.json").write_text(json.dumps(out, separators=(",", ":")))
print(out)
