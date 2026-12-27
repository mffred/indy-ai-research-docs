#!/usr/bin/env python3
"""IndyGo boardings, miles and hours by month since 2002 -> history.json for /transit.

Run: python3 _src/transit-data/history.py   (delete raw/ntd.json first to download a fresh copy)
Source: National Transit Database, "Complete Monthly Ridership" (data.transportation.gov 8bui-9xvu), NTD ID 50050.
Modes: MB is bus, RB is rapid transit (Red and Purple lines), DR is demand response (paratransit)."""
import collections, datetime, json, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "ntd.json"
API = "https://data.transportation.gov/resource/8bui-9xvu.json"

if not RAW.exists():
    q = urllib.parse.urlencode({"$select": "date,mode,tos,upt,vrm,vrh", "$where": "ntd_id='50050'", "$order": "date,mode,tos", "$limit": 5000})
    data = urllib.request.urlopen(API + "?" + q, timeout=120).read()
    RAW.parent.mkdir(exist_ok=True)
    RAW.write_bytes(data)
rows = json.loads(RAW.read_text())
assert 600 < len(rows) < 5000, len(rows)

# A mode has one row per type of service: run by IndyGo (DO) or bought from a contractor (PT), so add them.
months, seen = collections.defaultdict(dict), set()
for r in rows:
    key = (r["date"][:7], r["mode"], r["tos"])
    assert r["mode"] in ("MB", "RB", "DR"), r["mode"]
    assert key not in seen, f"two rows for {key}"
    seen.add(key)
    m = months[key[0]].setdefault(r["mode"], {"upt": 0, "vrm": 0, "vrh": 0})
    for k in m:
        m[k] += int(float(r.get(k) or 0))
keys = sorted(months)
assert keys[0] == "2002-01"
for i, k in enumerate(keys):
    assert k == f"{2002 + i // 12}-{i % 12 + 1:02d}", f"gap before {k}"
    assert months[k]["MB"]["upt"] > 0, k

last = int(keys[-1][5:])
years = []
for y in range(2002, int(keys[-1][:4]) + 1):
    ms = [months[k] for k in keys if k.startswith(str(y))]
    row = {"year": y, "months": len(ms)}
    for f in ("upt", "vrm", "vrh"):
        row[f] = {mode: sum(m.get(mode, {}).get(f, 0) for m in ms) for mode in ("MB", "RB", "DR")}
    row["sameMonths"] = sum(v["upt"] for k in keys if k.startswith(str(y)) and int(k[5:]) <= last for v in months[k].values())
    years.append(row)
assert all(y["months"] == 12 for y in years[:-1])
assert sum(years[2025 - 2002]["upt"].values()) == 6822199, "2025 boardings changed"

out = {"fetched": datetime.date.fromtimestamp(RAW.stat().st_mtime).isoformat(), "through": keys[-1], "years": years,
       "months": [[k, sum(v["upt"] for v in months[k].values())] for k in keys]}
(HERE / "history.json").write_text(json.dumps(out, separators=(",", ":")))
for y in years:
    print(y["year"], sum(y["upt"].values()), y["upt"]["RB"], y["vrm"]["MB"] + y["vrm"]["RB"], y["sameMonths"])
print(out["through"], out["fetched"])
