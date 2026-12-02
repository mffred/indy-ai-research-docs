"""Pull every Vision Zero Action Plan action item and its status out of the city's 2025 annual report.

  python3 _src/traffic-data/reports/extract_vz_report.py /path/to/VZ_Annual_Report.pdf

The report (City of Indianapolis Vision Zero Taskforce, "2025 Annual Report", published May 2026) is a 104 MB PDF:
https://us-east-1-indy.graphassets.com/ActDBC5rvRWeCZlNNnLrDz/cmovmxip4081e08lfjnxhhffu
It isn't kept in this repo. This script reads its "Safe Systems Implementation" tables (pages 26-48) with PyMuPDF and
writes vz-report-2025.json next to it. It stops if the totals don't match the report's own summary on page 25.
"""
import json, re, sys
from collections import Counter
from pathlib import Path
import fitz  # PyMuPDF

PILLAR = {"SR": "Safe Roads", "SS": "Safe Speeds", "SP": "Safe People", "PCC": "Post-Crash Care", "SV": "Safe Vehicles", "G": "General"}
STATUS = {"implemented": "Implemented", "on-going": "Ongoing", "on going": "Ongoing", "ongoing": "Ongoing", "in progress": "In progress",
          "in development": "In development", "initiated": "Initiated", "not started": "Not started", "not stated": "Not started",
          "on hold": "On hold", "on hold / delayed": "On hold"}
clean = lambda s: re.sub(r"\s+", " ", (s or "").replace("\n", " ")).replace("- ", "-").strip()

doc = fitz.open(sys.argv[1])
items, strategies, pillar_page = [], {}, None
for i in range(25, 48):
    for t in doc[i].find_tables().tables:
        for r in t.extract():
            r = [clean(c) for c in r]
            if len(r) < 5 or r[0] in ("", "Action Item"):
                continue
            code = r[0].replace(" ", "")
            m = re.match(r"^(SR|SS|SP|PCC|SV|G)(\d+)$", code)
            if m and not r[3]:
                # strategy header row. The report labels Safe Roads strategy 1 "SP1" by mistake; its text says Safe Roads.
                pre = "SR" if r[1].startswith("Safe Roads") else m.group(1)
                strategies[pre + m.group(2)] = re.sub(r"^.*?Strategy \d+ ?[-–] ?", "", r[1])
                continue
            m = re.match(r"^(SR|SS|SP|PCC|SV|G)(\d+)\.[\d.]+$", code)
            if not m:
                continue
            pre = m.group(1)
            st = STATUS[r[3].lower()]
            items.append({"id": code, "pillar": PILLAR[pre], "strategy": pre + m.group(2), "text": r[1], "lead": r[2], "status": st,
                          "notes": r[4] if len(r) > 4 else "", "page": i + 1})
# Safe Roads strategy 1 is printed "SP1" and Safe People has its own SP1: tell them apart by the action item codes
for it in items:
    it["strategyText"] = strategies.get(it["strategy"], "")
# The report prints two different SR3.3 rows (both "On-going"); its own total of 83 counts that code once.
seen, dup = set(), []
for it in items:
    if it["id"] in seen:
        dup.append(it["id"]); it["duplicateCode"] = True
    seen.add(it["id"])
assert dup == ["SR3.3"], dup
counted = [it for it in items if not it.get("duplicateCode")]
c = Counter(it["status"] for it in counted)
print(len(items), "rows,", len(counted), "action items;", dict(c))
assert len(counted) == 83, "the report says 83 action items (page 25)"
# page 25: Initiated 34.9%, In Progress 20.5%, On Going 18.1%, In Development 9.6%, Implemented 7.2%, Not Started 6%, On Hold 4%
for k, p in {"Initiated": 34.9, "In progress": 20.5, "Ongoing": 18.1, "In development": 9.6, "Implemented": 7.2, "Not started": 6, "On hold": 4}.items():
    assert abs(100 * c[k] / 83 - p) < 0.7, f"{k}: {c[k]} items is {100 * c[k] / 83:.1f}%, report says {p}%"
out = {"source": "City of Indianapolis Vision Zero Taskforce, 2025 Annual Report (May 2026)", "items": items,
       "strategies": {k: v for k, v in strategies.items()}}
(Path(__file__).parent / "vz-report-2025.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
