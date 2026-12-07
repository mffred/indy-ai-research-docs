#!/usr/bin/env python3
"""raw/calls-YYYY.json.gz (from fetch_calls.py) -> response.json for /police/response-times. Totals only.

Minutes run from when the call was received (RecDateTime) to when an officer was marked arrived
(ArrDateTime). Calls are placed in current council districts by their coordinates, because the table's own
Geo_Council field does not match the current map for many calls. "Urgent" is this site's own list of call
types: the city table has no priority field."""
import json, gzip, math, collections as C
from pathlib import Path
from districts import CITY as city, district

HERE = Path(__file__).parent
d = json.load(gzip.open(HERE / "raw" / "calls-2025.json.gz", "rt"))
calls = [dict(zip(d["fields"], r)) for r in d["rows"]]
assert len(calls) == d["total"]

URGENT = {
    "Shots fired": ["Shots - Shots Fired"],
    "Person shot or stabbed": ["Persht - Person Shot", "Perstb - Person Stabbed"],
    "Weapon involved": ["Perarm - Person Armed W/Weapon", "Disturweap - Disturbance W Weapon", "Fightweap - Fight W Weapon"],
    "Fight": ["Fight - Fight"],
    "Disturbance": ["Distur - Disturbance"],
    "Robbery or carjacking": ["Robbinper-Robbery Of A Person / In-Progress", "Robbinbus-Robbery Of A Business / In-Progress", "Vehjack - Vehicle / Carjacking"],
    "Burglary in progress": ["Burglary To Resd / In-Progress", "Burglary To Business / In-Progress", "Burgin - Burglary / In-Progress"],
    "Theft or vehicle theft in progress": ["Thefin - Theft / In-Prog", "Vehinstl-Vehicle Stolen / In-Progress"],
    "Holdup or panic alarm": ["Alarmhol - Alarm / Holdup", "Alarmpan - Alarm / Panic"],
    "Call for help": ["Callfh - Call For Help"],
    "Crash with injury": ["Accpi - Accident / Pi", "Accpihr - Accident / Pi Hit/Run", "Accsbi - Accident / Sbi/Poss Fatal", "Accfatal - Accident / Fatal"],
    "Overdose, person down or injured": ["Ovrdos - Overdose", "Perdwn - Person Down", "Perinj - Person Injured"],
    "Suicide threat or attempt": ["Suicidal- Suicidal Person", "Suiatt - Suicide / Attempt"],
}
GROUP = {t: g for g, ts in URGENT.items() for t in ts}
# Entries that are police work, not a resident waiting for an officer.
NOT_A_WAIT = {"Ode - Off Duty Employment", "Pwp - Patrol When Pos", "Directed Patrol", "Traffic Stop", "Schlpa - School Patrol"}
# Dispositions meaning no officer was expected to arrive.
CALLED_OFF = {"Request To Canc A Run", "Canc / Cancel Incident", "Cb / Cancel On Call Back", "Dup / Duplication Of Incident",
              "Duplicate Run", "Aoa / Disregard Auth Other Agency", "Fire / Disregard Auth Fire/Ems", "Isp / Disregard Auth Isp",
              "Test / Cancelling A Test Incident"}
missing = set(GROUP) - {c["IncidentType"] for c in calls}
assert not missing, f"urgent call types no longer in the data: {missing}"

# ---- what is left out, in order, so the counts add up ----
steps = [("officer", "Started by an officer", lambda c: c["CallSource"] != "Citizen Generated"),
         ("agency", "Logged by another police agency", lambda c: c["Agency"] != "IP"),
         ("notwait", "Patrols, traffic stops and off-duty jobs", lambda c: c["IncidentType"] in NOT_A_WAIT),
         ("off", "Cancelled, duplicate or handed to another agency", lambda c: c["PrimaryDisp"] in CALLED_OFF)]
left, kept = C.Counter(), []
for c in calls:
    for key, _, test in steps:
        if test(c):
            left[key] += 1
            break
    else:
        kept.append(c)
assert len(kept) + sum(left.values()) == d["total"]
assert {c["CallSource"] for c in calls} == {"Citizen Generated", "Unit Initiated"}
officer = [c for c in calls if c["CallSource"] == "Unit Initiated"]
officer_zero = sum(1 for c in officer if c["ArrDateTime"] == c["RecDateTime"])

def minutes(c, a="RecDateTime", b="ArrDateTime"):
    return None if c[a] is None or c[b] is None else (c[b] - c[a]) / 60000

def timed(c):
    m = minutes(c)
    return m is not None and 0 < m <= 1440

def pct(values, p):
    """nearest-rank percentile of a sorted list"""
    return round(values[math.ceil(p * len(values)) - 1], 1)

def stats(rows):
    v = sorted(minutes(c) for c in rows if timed(c))
    return {"calls": len(rows), "timed": len(v), "median": pct(v, .5) if v else None, "p90": pct(v, .9) if v else None}

quality = {"kept": len(kept),
           "noArrival": sum(1 for c in kept if c["ArrDateTime"] is None),
           "notPositive": sum(1 for c in kept if c["ArrDateTime"] is not None and minutes(c) <= 0),
           "overDay": sum(1 for c in kept if c["ArrDateTime"] is not None and minutes(c) > 1440),
           "underMinute": sum(1 for c in kept if timed(c) and minutes(c) < 1)}
assert sum(1 for c in kept if timed(c)) == quality["kept"] - quality["noArrival"] - quality["notPositive"] - quality["overDay"]

# ---- district by location ----
urgent = [c for c in kept if c["IncidentType"] in GROUP]
NARROW_DROPS = {"Disturbance", "Theft or vehicle theft in progress"}   # for the comparison stated on the page
narrow = stats([c for c in urgent if GROUP[c["IncidentType"]] not in NARROW_DROPS])
by_d = C.defaultdict(list)
for c in kept:
    by_d[district(c)].append(c)
assert sorted(k for k in by_d if k) == list(range(1, 26))

districts = []
for dist in sorted(city["districts"], key=lambda x: x["n"]):
    rows = by_d[dist["n"]]
    districts.append({"n": dist["n"], "cities": dist["cities"], "urgent": stats([c for c in rows if c["IncidentType"] in GROUP]), "all": stats(rows)})
unplaced = {"all": len(by_d[None]), "urgent": sum(1 for c in by_d[None] if c["IncidentType"] in GROUP)}
assert sum(x["all"]["calls"] for x in districts) + unplaced["all"] == len(kept)
assert sum(x["urgent"]["calls"] for x in districts) + unplaced["urgent"] == len(urgent)

compare = [c for c in kept if c["Geo_Council"] and district(c)]
mismatch = sum(1 for c in compare if int(c["Geo_Council"]) != district(c))

def stage(rows, a, b):
    v = sorted(minutes(c, a, b) for c in rows if timed(c) and c["DspDateTime"] is not None and minutes(c, a, b) >= 0)
    return {"median": pct(v, .5), "p90": pct(v, .9)}

out = {"year": d["year"], "fetched": d["fetched"], "total": d["total"],
       "left": [[label, left[key]] for key, label, _ in steps], "officerZero": [officer_zero, len(officer)],
       "quality": quality, "unplaced": unplaced, "districtFieldMismatch": [mismatch, len(compare)],
       "urgent": stats(urgent), "all": stats(kept), "narrow": narrow,
       "stages": {"urgent": {"wait": stage(urgent, "RecDateTime", "DspDateTime"), "travel": stage(urgent, "DspDateTime", "ArrDateTime")},
                  "all": {"wait": stage(kept, "RecDateTime", "DspDateTime"), "travel": stage(kept, "DspDateTime", "ArrDateTime")}},
       "types": [{"group": g, "codes": ts, **stats([c for c in urgent if GROUP[c["IncidentType"]] == g])} for g, ts in URGENT.items()],
       "districts": districts}
# ---- the same counting for each full year, to show change over time ----
def summary(year):
    d = json.load(gzip.open(HERE / "raw" / f"calls-{year}.json.gz", "rt"))
    rows = [dict(zip(d["fields"], r)) for r in d["rows"]]
    assert len(rows) == d["total"]
    assert {c["CallSource"] for c in rows} == {"Citizen Generated", "Unit Initiated"}, year
    left = C.Counter(next((key for key, _, test in steps if test(c)), "kept") for c in rows)
    kept = [c for c in rows if not any(test(c) for _, _, test in steps)]
    urgent = [c for c in kept if c["IncidentType"] in GROUP]
    by_d = C.defaultdict(list)
    for c in urgent:
        by_d[district(c)].append(c)
    groups = C.Counter(GROUP[c["IncidentType"]] for c in urgent)
    return {"year": year, "fetched": d["fetched"], "total": d["total"], "urgent": stats(urgent), "all": stats(kept),
            "narrow": stats([c for c in urgent if GROUP[c["IncidentType"]] not in NARROW_DROPS]),
            "groups": {g: groups[g] for g in URGENT},
            "left": [[label, left[key]] for key, label, _ in steps],
            "stages": {k: stage(urgent, a, b) for k, a, b in (("wait", "RecDateTime", "DspDateTime"), ("travel", "DspDateTime", "ArrDateTime"))},
            "districts": {n: stats(by_d[n]) for n in range(1, 26)}}

del calls, kept, urgent, by_d, compare, officer
out["years"] = [summary(y) for y in range(2020, d["year"] + 1)]
last = out["years"][-1]
assert last["urgent"] == out["urgent"] and last["all"] == out["all"], "the year table and the page disagree"
(HERE / "response.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k not in ("districts", "types", "years")}))
for y in out["years"]:
    print(y["year"], y["total"], y["urgent"], y["all"], y["narrow"]["median"], y["stages"], list(y["groups"].values()))
for t in out["types"]:
    print(t["group"], t["calls"], t["timed"], t["median"], t["p90"])
for x in districts:
    u, a = x["urgent"], x["all"]
    print(x["n"], x["cities"], u["calls"], u["timed"], u["median"], u["p90"], "|", a["calls"], a["median"], a["p90"])
