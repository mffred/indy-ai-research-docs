#!/usr/bin/env python3
"""raw/*.json (from fetch.py) -> data.json for /police. Counts only: no names, no addresses.

Counting units. The city's tables repeat one event over many rows, so rows are never counted as events:
  force      incident = INCNUM; person = (INCNUM, CITNUM)
  complaints complaint = INCNUM; allegation = (INCNUM, OFFNUM, ALLEGATION, FINDING)
  shootings  incident = INCNUM; person = (INCNUM, CITNUM) where CITNUM is recorded
  discipline case = FILENUM; charge = one row
  awards     one row = one award entry"""
import json, collections as C, datetime
from pathlib import Path

HERE = Path(__file__).parent
YEARS = list(range(2015, 2027))   # 2014 force records start in August
FULL = [y for y in YEARS if y < 2026]

def load(name):
    d = json.loads((HERE / "raw" / f"{name}.json").read_text())
    assert len(d["rows"]) == d["total"]
    return d

def year(r):
    return int(r["OCCURRED_DT"][:4])

def by_year(items):
    """items: iterable of (year, key) -> distinct keys per year"""
    s = C.defaultdict(set)
    for y, k in items:
        s[y].add(k)
    return [len(s[y]) for y in YEARS]

RACE = {"Black": "Black", "B": "Black", "Blace": "Black", "White": "White", "Hispanic": "Hispanic", "H": "Hispanic",
        "Bi-racial": "Bi-racial", "Asian": "Asian"}

def race(v):
    if v in RACE:
        return RACE[v]
    return "Not recorded" if v in (None, "", "Unknown") else "Other"

def ranked(counter, n=None):
    out = [[k, v] for k, v in counter.most_common()]
    if n and len(out) > n:
        out = out[:n] + [["All others", sum(v for _, v in out[n:])]]
    return out

F, K, S, D, A = (load(n) for n in ("force", "complaints", "shootings", "discipline", "awards"))
out = {"fetched": F["fetched"], "years": YEARS, "rows": {n: d["total"] for n, d in
       (("force", F), ("complaints", K), ("shootings", S), ("discipline", D), ("awards", A))}}

# ---- use of force ----
f = F["rows"]
inc = {r["INCNUM"]: r for r in f}
people = {(r["INCNUM"], r["CITNUM"]): r for r in f if r["CITNUM"] is not None}
recent = [r for r in people.values() if year(r) in (2023, 2024, 2025)]
recent_keys = {(r["INCNUM"], r["CITNUM"]) for r in recent}

def force_group(t):
    if not t: return None
    low = t.lower()
    if "taser" in low: return "Taser"
    if "firearm" in low: return "Pointing a firearm"
    if low.startswith("lethal"): return "Firearm or other lethal force"
    if "canine" in low: return "Police dog bite"
    if "cs/oc" in low or "pepper" in low: return "Chemical spray or pepperball"
    if "strike" in low or "kick" in low or "fist" in low: return "Strikes and kicks"
    if "handcuff" in low: return "Handcuffing"
    if low.startswith("physical"): return "Holds, takedowns and other physical force"
    return "Other"

types = C.defaultdict(set)
injured = set()
reasons = C.defaultdict(set)
for r in f:
    k = (r["INCNUM"], r["CITNUM"])
    if k in recent_keys:
        g = force_group(r["UOF_FORCE_TYPE"])
        if g: types[g].add(k)
        if r["CIT_INJURED"] == "Yes": injured.add(k)
        if r["UOF_REASON"]: reasons[r["UOF_REASON"]].add(k)
months = C.Counter(r["OCCURRED_DT"][:7] for r in inc.values() if r["OCCURRED_DT"][:4] >= "2015")
last = max(r["OCCURRED_DT"] for r in f)
out["force"] = {
    "through": last,
    "incidents": by_year((year(r), r["INCNUM"]) for r in f),
    "people": by_year((year(r), (r["INCNUM"], r["CITNUM"])) for r in people.values()),
    "months": [[m, months[m]] for m in sorted(months) if m < last[:7]],
    "recent": {"years": "2023–2025", "people": len(recent), "injured": len(injured),
               "race": ranked(C.Counter(race(r["RACE"]) for r in recent)),
               "types": sorted(([k, len(v)] for k, v in types.items()), key=lambda x: -x[1]),
               "reasons": sorted(([k, len(v)] for k, v in reasons.items()), key=lambda x: -x[1])},
}

# ---- newer feed: one flag per report type. "uof" tracks the table above outside late 2020 to 2022. ----
R = load("reports")
rep = R["rows"]
FEED_YEARS = [y for y in YEARS if y >= 2019]

def flagged(flag):
    keys = {(r["iOccYr"], r["iOccMth"], r["CaseNum"].strip().upper()) for r in rep if r[flag]}
    return [len({c for y, _, c in keys if y == yr}) for yr in FEED_YEARS], C.Counter(f"{y}-{m:02d}" for y, m, _ in keys)

uof_y, uof_m = flagged("uof")
sof_y, _ = flagged("sof")
table_y = out["force"]["incidents"][-len(FEED_YEARS):]
out["rows"]["reports"] = R["total"]
out["feed"] = {"years": FEED_YEARS, "uof": uof_y, "sof": sof_y, "table": table_y,
               "months": [[m, uof_m[m]] for m in sorted(uof_m) if "2019-01" <= m < last[:7]]}
# the two sources must still agree for the years the page's detail figures cover
for y in (2023, 2024, 2025):
    a, b = uof_y[FEED_YEARS.index(y)], table_y[FEED_YEARS.index(y)]
    assert abs(a - b) / b < 0.05, (y, a, b)

# ---- complaints ----
k = K["rows"]
alleg = {(r["INCNUM"], r["OFFNUM"], r["ALLEGATION"], r["FINDING"]): r for r in k}
FIND = ["Sustained", "Not Sustained", "Exonerated", "Unfounded"]

def finding(v):
    return v if v in FIND else "Other or blank"

def findings(lo, hi):
    c = C.Counter(finding(r["FINDING"]) for r in alleg.values() if lo <= year(r) <= hi)
    return [[x, c[x]] for x in FIND + ["Other or blank"]]

classes = C.defaultdict(C.Counter)
for r in alleg.values():
    classes[r["ALG_CLASS"] or "Not recorded"][finding(r["FINDING"])] += 1
out["complaints"] = {
    "through": max(r["OCCURRED_DT"] for r in k),
    "complaints": by_year((year(r), r["INCNUM"]) for r in k),
    "allegations": len(alleg),
    "total": len({r["INCNUM"] for r in k}),
    "findings": {"2014–2018": findings(2014, 2018), "2020–2025": findings(2020, 2025)},
    "classes": sorted(([n, sum(c.values()), c["Sustained"]] for n, c in classes.items()), key=lambda x: -x[1])[:10],
}

# ---- for /police/data-inconsistencies: who took the complaint, and allegations with an empty finding ----
out["complaints"]["bySource"] = {n: by_year((year(r), r["INCNUM"]) for r in k if r["SOURCE"] == f"CPCO ({n})") for n in ("Formal", "Informal")}
assert [a + b for a, b in zip(*out["complaints"]["bySource"].values())] == out["complaints"]["complaints"]
out["complaints"]["noFinding"] = [[sum(1 for r in alleg.values() if year(r) == y and not r["FINDING"]), sum(1 for r in alleg.values() if year(r) == y)] for y in YEARS]

# ---- shootings ----
s = S["rows"]
sp = {(r["INCNUM"], r["CITNUM"]): r for r in s if r["CITNUM"] is not None}

# The condition field mixes "Death" and "Gunshot Wound" unevenly from year to year, so the two are counted together.
shot = {(r["INCNUM"], r["CITNUM"]) for r in s if r["CITNUM"] is not None and r["CIT_COND_TYPE"] in ("Death", "Gunshot Wound")}
disp = {}
for r in s:
    disp.setdefault(r["INCNUM"], set())
    if r["DISPOSITION"]: disp[r["INCNUM"]].add(r["DISPOSITION"])
out["shootings"] = {
    "through": max(r["OCCURRED_DT"] for r in s),
    "incidents": by_year((year(r), r["INCNUM"]) for r in s),
    "shot": by_year((year(sp[x]), x) for x in shot),
    "total": len({r["INCNUM"] for r in s}),
    "dispositions": ranked(C.Counter(", ".join(sorted(v)) or "Blank" for v in disp.values())),
}

# ---- discipline and awards ----
d = D["rows"]
fy = lambda r: int(r["FILENUM"][:4])
cases = {r["FILENUM"] for r in d}
action = {}
rank = {"Written Reprimand": 0, "Suspension": 1, "Demotion": 2}
for r in d:
    if rank[r["ACTIONTAKEN"]] >= rank.get(action.get(r["FILENUM"]), -1):
        action[r["FILENUM"]] = r["ACTIONTAKEN"]
out["discipline"] = {"cases": by_year((fy(r), r["FILENUM"]) for r in d), "total": len(cases), "charges": len(d),
                     "actions": ranked(C.Counter(action.values())),
                     "allegations": ranked(C.Counter(r["ALLEGATION"] or "Not recorded" for r in d), 8)}
a = A["rows"]
ay = C.Counter(datetime.datetime.fromtimestamp(r["RECEIVED_DT"] / 1000, datetime.timezone.utc).year for r in a if r["RECEIVED_DT"])
out["awards"] = {"byYear": [ay.get(y, 0) for y in YEARS], "total": len(a)}

# ---- comparison population (from the /census build) ----
census = json.loads((HERE.parent / "census-data" / "data.json").read_text())
out["county"] = {"acs": census["acs"], "race": [[n, v] for n, v, _ in census["county"]["race"]]}

# ---- checks ----
assert sum(out["force"]["incidents"]) == sum(1 for r in inc.values() if year(r) >= 2015)
assert sum(v for _, v in out["force"]["recent"]["race"]) == out["force"]["recent"]["people"]
assert sum(v for _, v in findings(0, 9999)) == out["complaints"]["allegations"]
assert sum(v for _, v in out["shootings"]["dispositions"]) == out["shootings"]["total"]
assert sum(v for _, v in out["discipline"]["actions"]) == out["discipline"]["total"]

(HERE / "data.json").write_text(json.dumps(out, separators=(",", ":")))
print(json.dumps(out))
