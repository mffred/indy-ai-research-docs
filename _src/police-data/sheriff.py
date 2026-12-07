#!/usr/bin/env python3
"""Marion County Sheriff budget figures -> sheriff.json for /police/sheriff. Reuses data /budget and
/budget/vs-actual already check; reads nothing new from the web."""
import json, re
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE.parent
b = json.loads((SRC / "budget-vs-actual-data" / "data.json").read_text())
d = b["depts"]["sheriff"]
years = [y for y in range(2017, 2026)]

# 2027 budget book detail, as /budget shows it. Columns: 2024 actual, 2025 actual, 2026 adopted, 2026 revised, 2027
html = (SRC / "budget.html").read_text()
block = html[html.index('{id:"sheriff",'):html.index('{id:"superior",')]
rows = lambda key: json.loads(re.search(key + r":(\[\[.*?\]\]),", block).group(1))
funds, spend = rows("src"), rows("exp")
for col, (kind, y) in zip((1, 2, 3, 5), (("actual", 2024), ("actual", 2025), ("adopted", 2026), ("adopted", 2027))):
    for part in (funds, spend):
        assert abs(sum(r[col] for r in part) - d[kind][str(y)]) <= 5, (kind, y)
src = lambda kind, y: {k: b["sources"][kind][str(y)][k] for k in ("url", "page", "book")}

out = {"years": years, "actual": [d["actual"][str(y)] for y in years],
       "adopted2025": d["adopted"]["2025"], "revised2025": d["revised"]["2025"], "budget2027": d["adopted"]["2027"],
       "funds2027": sorted(([r[0], r[5]] for r in funds), key=lambda r: -r[1]),
       "spend2027": [[r[0], r[5]] for r in spend],
       "sources": {"actual": {str(y): src("actual", y) for y in years}, "adopted2025": src("adopted", 2025), "book2027": src("adopted", 2027)}}
(HERE / "sheriff.json").write_text(json.dumps(out, indent=1))
print(out["actual"], out["adopted2025"], out["revised2025"], out["budget2027"])
