#!/usr/bin/env python3
"""Police budget, staffing and contracts -> funding.json for /police/funding. Reuses data other pages already check.

Old police pensions (officers hired before 1977) sat in a separate "Pension Obligations" line until the 2024
adopted budget book moved them into IMPD, which also restated earlier years. So every comparison here pairs a
budget and an actual that are on the same basis, and the long-run growth figure leaves pensions out."""
import ast, json, re
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE.parent
b = json.loads((SRC / "budget-vs-actual-data" / "data.json").read_text())
impd = b["depts"]["impd"]

# the same parser as /budget/vs-actual, for the figures a later book restated
code = (SRC / "budget-vs-actual-data" / "parse_books.py").read_text().split("books = {name: t for name")[0]
pb = {"__file__": str(SRC / "budget-vs-actual-data" / "parse_books.py")}
exec(code, pb)

def printed(book, year, col):
    t = pb["parse"](book)
    assert t["years"][col] == year and t["ok"][col], (book, year, col)
    v = [d["v"][col] for d in t["depts"] if re.search("police", d["name"], re.I)]
    assert len(v) == 1
    return v[0], {"url": pb["BOOKS"][book], "page": t["page"], "book": book}

def src(kind, y):
    s = b["sources"][kind][str(y)]
    return {"url": s["url"], "page": s["page"], "book": s["book"]}

# year, budget, which budget, actual, pensions included?, book for the actual
compare = []
for y in range(2017, 2026):
    kind = "revised" if str(y) in impd["revised"] else "adopted"
    budget, actual, asrc = impd[kind][str(y)], impd["actual"][str(y)], src("actual", y)
    if y in (2021, 2022):   # use the figure printed before pensions were moved in, to match that year's budget
        actual, asrc = printed("2023-adopted" if y == 2021 else "2024-proposed", y, 1)
    compare.append({"year": y, "budget": budget, "kind": kind, "actual": actual, "pensions": y >= 2023, "src": asrc})

# 2027 book detail for IMPD, as /budget shows it. Columns: 2024 actual, 2025 actual, 2026 adopted, 2026 revised, 2027
html = (SRC / "budget.html").read_text()
block = html[html.index('{id:"impd",'):html.index('{id:"ifd",')]

def lines(key):
    return json.loads(re.search(key + r":(\[\[.*?\]\]),", block).group(1))

funds, spend = lines("src"), lines("exp")
for col, (kind, y) in zip((0, 1, 2, 4), (("actual", 2024), ("actual", 2025), ("adopted", 2026), ("adopted", 2027))):
    for rows in (funds, spend):
        assert abs(sum(r[col + 1] for r in rows) - impd[kind][str(y)]) <= 5, (kind, y)
pension = next(r for r in funds if r[0] == "Police Pension Trust Fund")[5]   # 2027
positions = re.search(r"funds ([\d,]+) officer positions; about ([\d,]+) are filled", block).groups()

cf = json.loads((SRC / "city-finance-data" / "data.json").read_text())
ct = json.loads((SRC / "contracts-data" / "data.json").read_text())
dept = next(d for d in ct["byDept"] if d["name"] == "IMPD")
city27 = sum(b["cats"]["adopted"]["2027"].values())

out = {
    "b2017": impd["adopted"]["2017"], "b2027": impd["adopted"]["2027"], "pension2027": pension, "city2027": city27,
    "compare": compare,
    "funds": [[r[0], r[5]] for r in funds], "spend": [[r[0], r[2], r[5]] for r in spend],
    "positions": {"funded": int(positions[0].replace(",", "")), "filled": int(positions[1].replace(",", ""))},
    "fte": {"years": cf["years"], "police": cf["fte"]["Police Department"], "source": cf["source"]},
    "contracts": {"n": dept["n"], "value": dept["value"], "grew": dept["grew"], "growth": dept["growth"], "unk": dept["unk"], "top": dept["top"], "fetched": ct["fetched"]},
    "book2027": src("adopted", 2027), "book2017": src("adopted", 2017),
}
(HERE / "funding.json").write_text(json.dumps(out, separators=(",", ":")))
print(json.dumps({k: v for k, v in out.items() if k != "compare"}))
for c in compare:
    print(c["year"], c["kind"], c["budget"], c["actual"], c["pensions"], c["src"]["book"])
