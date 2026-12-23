#!/usr/bin/env python3
"""Public and charter schools by the council district they sit in -> data.json for /schools.

Run: python3 _src/schools-data/build.py   (needs openpyxl)
Sources:
- City of Indianapolis school map layer (OEI/OEICharterSchool/MapServer/1): location, type and charter authorizer.
  Principal names are never requested.
- Indiana Department of Education files, saved in raw/: enrollment by school (2006-27), ILEARN grades 3-8 by
  school (2026) and chronic absence by school (2013-26). Download from in.gov/doe/it/data-center-and-reports.
Method: schools are matched on the state's four-digit school ID, then by name. A school counts in the district
where its building is, not where its students live. Online schools are left out."""
import collections, datetime, json, re, sys, urllib.parse, urllib.request
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "police-data"))
from districts import district  # noqa: E402

RAW = HERE / "raw"
LAYER = "https://gis.indy.gov/server/rest/services/OEI/OEICharterSchool/MapServer/1/query"
ENROLL = "school-enrollment-ethnicity-and-free-reduced-price-meal-status-2006-27.xlsx"
SCORES = "ILEARN-2026-Grade3-8-Final-School.xlsx"
ABSENT = "DOE-Chronic-Absenteeism-SY2013-26.xlsx"
ONLINE = re.compile(r"virtual|online|digital|cyber", re.I)
# Online schools whose names don't say so: Hoosier College and Career Academy and the two Indiana Connections Academy records.
ONLINE_IDS = {"2528", "7947", "7944"}
# City layer name -> state school ID, where the city has an old or blank ID and a different spelling. Checked by hand.
ALIASES = {
    "Shortridge High School": "5492", "Arsenal Technical High School": "5462", "Crispus Attucks Medical Magnet High School": "5474",
    "George Washington High School": "5644", "Lillie Idella Kitley Intermediate School": "5207", "Edgewood Intermediate School": "5210",
    "Emma Donnan Elementary & Middle School": "9993", "J & R Phalen Leadership Academy Middle School": "4894",
    "Global Preparatory Academy @ Riverside 44": "1112", "Global Preparatory Middle Academy at the Monon": "9948",
    "The Excel Center - Southeast": "5170", "Douglas MacArthur Kindergaren": "5039", "IN Math & Science Academy Central": "9787",
    # The city layer carries another school's number, or an old one, for these
    "Mary Nicholson School 70": "5538", "Irvington Community Elementary School": "1531",
    "Irvington Community Middle School": "1532", "The Nature School of Central Indiana": "9707",
    "J & R Phalen Leadership Academy High School": "9961", "Phalen Virtual Leadership Academy": "9992",
    "Phalen Leadership Academy": "5496", "Northwest Community Middle School": "5516",
    "Hope Academy": "5304", "BELIEVE Accelerated": "9951",
}


def city_schools():
    f = RAW / "city_schools.json"
    if not f.exists():
        q = urllib.parse.urlencode({"where": "TYPE IN ('Public','Charter') OR CATEGORY='Public Charter'",
                                    "outFields": "SCHOOLNO,SCHOOLNAME,TYPE,CATEGORY,AUTHORIZE", "outSR": 4326, "f": "json"})
        d = json.load(urllib.request.urlopen(LAYER + "?" + q, timeout=120))
        assert not d.get("exceededTransferLimit")
        f.write_text(json.dumps(d["features"]))
    return json.loads(f.read_text())


def sheet(name, tab):
    return openpyxl.load_workbook(RAW / name, read_only=True, data_only=True)[tab].iter_rows(values_only=True)


def num(v):
    """A count from a cell, or None when the state suppressed it (*** or D) or left it blank."""
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


sid = lambda v: str(v or "").strip().zfill(4)
key = lambda name: re.sub(r"[^a-z0-9]|school|academy|the", "", str(name).lower())

rows = sheet(ENROLL, "2027")
head = list(next(rows))
col = {h: i for i, h in enumerate(head)}
enroll = {sid(r[col["Schl ID"]]): {"name": r[col["Schl Name"]], "students": int(r[col["TOTAL ENROLLMENT"]]),
                                    "meals": int(r[col["Free/Reduced Price Meals"]])} for r in rows if r[col["Schl ID"]]}
by_name = collections.defaultdict(list)
for i, e in enroll.items():
    by_name[key(e["name"])].append(i)

scores = {}
rows = list(sheet(SCORES, "ELA & Math"))
at = rows[4].index("School Total")  # three columns: proficient, tested, percent
for r in rows[6:]:
    passed, tested = num(r[at]), num(r[at + 1])
    if r[2] and passed is not None and tested:
        scores[sid(r[2])] = (passed, tested)

absence = {}
for r in sheet(ABSENT, "School"):
    if str(r[0]) == "2026":
        gone, total = num(r[5]), num(r[6])
        if gone is not None and total:
            absence[sid(r[3])] = (gone, total)
assert len(scores) > 1000 and len(absence) > 1500, (len(scores), len(absence))
# The state's own total includes private schools, so add up the public and charter schools instead
gone, total_counted = (sum(x[k] for i, x in absence.items() if i in enroll) for k in (0, 1))
state_absent = gone / total_counted

schools, seen, unmatched, online = [], set(), [], []
for f in city_schools():
    a, g = f["attributes"], f["geometry"]
    name = a["SCHOOLNAME"].strip()
    i = ALIASES.get(name, sid(a["SCHOOLNO"]))
    if i not in enroll:
        match = by_name.get(key(name), [])
        i = match[0] if len(match) == 1 else None
    if i is None:
        unmatched.append(name)
        continue
    if i in seen:
        continue
    seen.add(i)
    if i in ONLINE_IDS or ONLINE.search(enroll[i]["name"]):
        online.append(enroll[i]["name"])
        continue
    charter = a["TYPE"] == "Charter" or a["CATEGORY"] == "Public Charter"
    e = enroll[i]
    schools.append({"id": i, "name": e["name"], "charter": charter, "mayor": a["AUTHORIZE"] == "Office of Education Innovation",
                    "district": district({"Longitude": g["x"], "Latitude": g["y"]}), "students": e["students"], "meals": e["meals"],
                    "passed": scores.get(i, (None, None))[0], "tested": scores.get(i, (None, None))[1],
                    "absent": absence.get(i, (None, None))[0], "counted": absence.get(i, (None, None))[1]})


def total(group):
    t = {"schools": len(group), "charters": sum(s["charter"] for s in group),
         "students": sum(s["students"] for s in group), "meals": sum(s["meals"] for s in group)}
    for k in ("passed", "tested", "absent", "counted"):
        t[k] = int(sum(s[k] or 0 for s in group))
    return t


mayor = sorted(({k: s[k] for k in ("name", "district", "students", "passed", "tested", "absent", "counted")}
                for s in schools if s["mayor"] and s["charter"]), key=lambda s: s["name"])
out = {"fetched": datetime.date.fromtimestamp((RAW / "city_schools.json").stat().st_mtime).isoformat(), "unmatched": len(unmatched), "online": len(online), "stateAbsent": state_absent,
       "county": total(schools),
       "traditional": total([s for s in schools if not s["charter"]]),
       "charter": total([s for s in schools if s["charter"]]),
       "districts": [{"n": n, **total([s for s in schools if s["district"] == n])} for n in range(1, 26)],
       "mayor": mayor}
(HERE / "data.json").write_text(json.dumps(out, indent=1))

pct = lambda a, b: f"{a / b:.0%}" if b else "-"
for k in ("county", "traditional", "charter"):
    t = out[k]
    print(f"{k:<12} schools {t['schools']:>3} students {t['students']:>7,} meals {pct(t['meals'], t['students'])} proficient {pct(t['passed'], t['tested'])} chronic absence {pct(t['absent'], t['counted'])}")
for d in out["districts"]:
    print(f"  D{d['n']:>2} schools {d['schools']:>2} ({d['charters']} charter) students {d['students']:>6,} meals {pct(d['meals'], d['students'])} prof {pct(d['passed'], d['tested'])} absent {pct(d['absent'], d['counted'])}")
print("mayor-authorized", len(mayor), "| unmatched:", unmatched, "| online:", online)
print("no district:", [s["name"] for s in schools if not s["district"]])
