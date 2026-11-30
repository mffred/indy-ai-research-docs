"""Builds data.json for /tif from the three CSVs in this folder. Run: python3 _src/tif-data/make_data.py

The CSVs were copied from Fred's "Indianapolis TIF Districts: 2024 Data" Sheet (tabs Gateway 2024,
Gateway 2025 and 2024 Spending), which in turn came from:
  - Indiana Gateway TIF District Viewer, Marion County, calendar years 2024 and 2025
  - City of Indianapolis/Marion County 2024 TIF Reporting Presentation (Office of Finance and Management)
The checks below stop the build if a transcription slips: the city report's column totals must match
the Sheet's own totals, and its revenue for each area must match the state's to the dollar.
"""
import csv, json, pathlib, collections

HERE = pathlib.Path(__file__).resolve().parent
COLS = ["gross_av", "net_av", "base_av", "incremental_av", "revenues", "expenses"]

def read_gateway(year):
    rows = {}
    for r in csv.DictReader(open(HERE / f"gateway_{year}.csv")):
        assert r["tif_id"] not in rows, r["tif_id"]
        rows[r["tif_id"]] = {"name": r["name"] or None, **{c: int(r[c]) for c in COLS}}
    return rows

g24, g25 = read_gateway(2024), read_gateway(2025)
assert len(g24) == 89 and len(g25) == 82, (len(g24), len(g25))

city = [dict(r, revenue=float(r["revenue"]), debt_service=int(r["debt_service"]), non_debt_service=int(r["non_debt_service"]))
        for r in csv.DictReader(open(HERE / "city_report_2024.csv"))]
assert len(city) == 39
# Totals row of the city's table, as the Sheet's 2024 Spending tab adds it up
assert round(sum(r["revenue"] for r in city), 2) == 249828372.43
assert sum(r["debt_service"] for r in city) == 202311482
assert sum(r["non_debt_service"] for r in city) == 35198405

expense_differs = []
for r in city:
    g = g24[r["tif_id"]]
    assert abs(g["revenues"] - r["revenue"]) <= 1, (r["name"], g["revenues"], r["revenue"])
    total = r["debt_service"] + r["non_debt_service"]
    if abs(g["expenses"] - total) > 1:
        expense_differs.append({"tif_id": r["tif_id"], "city": total, "state": g["expenses"]})

# Type, read from the district's name: "housing" (HoTIF), "flood" (FCID), "project" (named for one company,
# building or development, listed in district_types.csv) and "area" for everything else (neighborhoods, corridors).
project = {r["tif_id"] for r in csv.DictReader(open(HERE / "district_types.csv")) if r["type"] == "project"}
def dtype(i, name):
    name = name or ""
    if "HoTIF" in name: return "housing"
    if "FCID" in name: return "flood"
    return "project" if i in project else "area"

ids = sorted(set(g24) | set(g25))
assert project <= set(ids), project - set(ids)
in_city = {r["tif_id"]: r for r in city}
districts = []
for i in ids:
    name = (g25.get(i) or g24.get(i))["name"]
    d = {"id": i, "name": name, "type": dtype(i, name)}
    for y, g in (("2024", g24), ("2025", g25)):
        if i in g:
            d[y] = [g[i][c] for c in COLS]
    if i in in_city:
        r = in_city[i]
        d["city"] = {"name": r["name"], "debt": r["debt_service"], "other": r["non_debt_service"]}
    districts.append(d)

# TIF bonds the City-County Council approved since 2021, from the proposal texts in _src/council-data/proposals/
# (the "not to exceed" principal in each special ordinance). These are caps; the amount actually sold may be lower.
bonds = []
for r in csv.DictReader(open(HERE / "council_bonds.csv")):
    ids_ = [x for x in r["tif_ids"].split(";") if x]
    assert all(x in set(ids) for x in ids_), r
    assert (HERE.parent / "council-data" / "proposals" / f"{r['proposal']}.txt").exists(), r["proposal"]
    bonds.append({"proposal": r["proposal"], "date": r["date"], "project": r["project"], "ids": ids_, "max": int(r["max_principal"]), "note": r["note"]})

# Every TIF bond the city still owed at the end of 2023 and 2024, from its audited annual financial reports
# (acfr_tif_bonds.csv, built by parse_acfr.py, which checks the report's own subtotals). Dollars in thousands.
# A bond gets a district only where the report, a Council ordinance or the bond's own name says which one
# (acfr_bond_districts.csv); the rest stay blank rather than guessed.
acfr = list(csv.DictReader(open(HERE / "acfr_tif_bonds.csv")))
maps = list(csv.DictReader(open(HERE / "acfr_bond_districts.csv")))
debt = []
for r in acfr:
    hit = [m for m in maps if m["match"] in r["name"]]
    assert len(hit) <= 1, r["name"]
    ids_ = hit[0]["tif_ids"].split(";") if hit else []
    assert all(x in set(ids) for x in ids_), r
    k = lambda c: int(r[c]) if r[c] else None
    debt.append({"name": r["name"], "kind": r["section"], "issued": r["issued"], "matures": r["matures"], "rate": r["rate"],
                 "y2023": k("out_2023_k"), "y2024": k("out_2024_k"), "ids": ids_,
                 "basis": hit[0]["basis"] if hit else "", "source": hit[0]["source"] if hit else ""})
assert len(maps) == sum(1 for d in debt if d["ids"]), "a match line hit nothing"

# The state's Gateway Debt Management filings (gateway_tif_debt.csv: every outstanding Indianapolis bond whose
# source of repayment is TIF revenue, read from the public Bond/Lease report on 2026-11-29) name the allocation
# area each bond is repaid from, its purpose and its payment schedule. gateway_acfr_links.csv ties each one to its
# row in the city's report. Where Gateway's schedule is complete, the balance left after 2024 must match the
# report; where an earlier source already named a district, Gateway must agree with it.
gw = {r["name"]: r for r in csv.DictReader(open(HERE / "gateway_tif_debt.csv"))}
area_ids = {r["area"]: r["tif_ids"].split(";") for r in csv.DictReader(open(HERE / "gateway_areas.csv"))}
assert all(x in set(ids) for v in area_ids.values() for x in v)
groups = {}
for l in csv.DictReader(open(HERE / "gateway_acfr_links.csv")):
    a = [d for d in debt if l["acfr_match"] in d["name"]]
    g = [[n for n in gw if m in n] for m in l["gateway_match"].split(";")]
    assert len(a) == 1 and all(len(x) == 1 for x in g), l
    d, g = a[0], [gw[x[0]] for x in g]
    gids = sorted({i for r in g if r["area"] for i in area_ids[r["area"]]})
    if d["ids"]:
        assert not gids or sorted(d["ids"]) == gids, (d["name"], d["ids"], gids)
    elif gids:
        d["ids"], d["basis"], d["source"] = gids, "gateway", l["note"] or "The state Gateway debt filing names the allocation area"
    d["purpose"] = "; ".join(sorted({r["purpose"] for r in g if r["purpose"]}))
    d["gw"] = [r["name"] for r in g]  # Gateway record names, so readers can look each bond up
    complete = all(int(r["years"]) > 1 for r in g)
    d["interestLeft"] = round(sum(int(r["interest_after_2024"]) for r in g) / 1000) if complete else None
    groups.setdefault(tuple(r["name"] for r in g), {"rows": g, "acfr": [], "complete": complete})["acfr"].append(d)
for key, grp in groups.items():
    if not grp["complete"]:
        continue
    gw_k = sum(int(r["principal_after_2024"]) for r in grp["rows"]) / 1000
    # 1999A is a capital appreciation bond: the report lists the full amount due at maturity, principal plus accreted interest
    if "CABs" in key[0]:
        gw_k += sum(int(r["interest_after_2024"]) for r in grp["rows"]) / 1000
    acfr_k = sum(d["y2024"] or 0 for d in grp["acfr"])
    # Two known gaps: bonds the report shows paid off or refinanced during 2024, which Gateway still lists, and
    # developer-backed draw bonds, which are paid only from the tax increment actually collected, so their
    # balances drift from the planned schedule
    if all(d["y2024"] is None for d in grp["acfr"]) or all(d["kind"] == "developer" for d in grp["acfr"]):
        continue
    assert abs(gw_k - acfr_k) <= 2, (key, gw_k, acfr_k)
# Which Council-approved bonds (council_bonds.csv) show up in the 2024 report: a bond for the same district, or,
# where the ordinance names no district the state lists (Elanco, Motto), a bond named for the project
for b in bonds:
    word = b["project"].split()[0].lower()
    b["inAcfr"] = any(d["y2024"] and (set(b["ids"]) & set(d["ids"]) if b["ids"] else f"({word}" in d["name"].lower()) for d in debt)
# Totals before the 1999B discount: report prints 567,885 + 228,744 = 796,629 for 2024 and 643,509 + 219,655 = 863,164 for 2023
assert sum(d["y2024"] or 0 for d in debt) == 796629
assert sum(d["y2023"] or 0 for d in debt) == 863164

# Can each district repay what it still owes? For every district (or pair of districts sharing a bond) with debt
# left at the end of 2024: the balance, the interest still to come where Gateway's schedule covers every bond, the
# last payment year, and its 2024 and 2025 TIF revenue. "Years of revenue" = (balance + interest left) / 2025
# revenue; compare with the years left until the last payment. A rough test: revenue can grow or shrink, and a
# district can have other claims on its money.
byd = {}
for d in debt:
    if not d["y2024"] or not d["ids"]:
        continue
    k = ";".join(d["ids"])
    g = byd.setdefault(k, {"ids": d["ids"], "owed": 0, "city": 0, "developer": 0, "interest": 0, "interestKnown": True, "last": 0, "bonds": 0})
    g["owed"] += d["y2024"]; g["bonds"] += 1
    g["developer" if d["kind"] == "developer" else "city"] += d["y2024"]
    il = d.get("interestLeft")
    if "capital appreciation" in d["name"]:
        il = 0  # the report's balance already includes the interest that has built up
    if il is None:
        g["interestKnown"] = False
    else:
        g["interest"] += il
    g["last"] = max(g["last"], int(d["matures"][-4:]))
dist_by_id = {x["id"]: x for x in districts}
repay = []
for k, g in byd.items():
    rev = {y: sum(dist_by_id[i].get(y, [0] * 6)[4] for i in g["ids"]) for y in ("2024", "2025")}
    g.update({"rev2024": round(rev["2024"] / 1000), "rev2025": round(rev["2025"] / 1000)})
    repay.append(g)
repay.sort(key=lambda g: -g["owed"])

# What the city has borrowed TIF money for, 1992-2025 (tif_borrowing_history.csv): every new-money borrowing in the
# state's Gateway debt filings (outstanding and retired, gateway_tif_debt*.csv), plus a few the city's report lists
# that Gateway doesn't. Refinancings are left out so nothing is counted twice. The category is a hand reading of
# each record's stated purpose. Amounts are principal from Gateway's schedule where it is complete, otherwise the
# report's balance or Gateway's "total project cost", as the amount_basis column says.
gw_ret = {r["name"] for r in csv.DictReader(open(HERE / "gateway_tif_debt_retired.csv"))}
CATS = {"hotel", "corporate", "retail", "housing", "mixed", "reuse", "infrastructure", "public", "parking", "unclear"}
history = []
for r in csv.DictReader(open(HERE / "tif_borrowing_history.csv")):
    recs = r["record"].split(";")
    pool = None if r["source"] == "acfr" else set(gw) | gw_ret
    if pool is None:
        assert all(sum(m in d["name"] for d in debt) == 1 for m in recs), r
    else:
        assert all(x in pool for x in recs), r
    ids_ = [x for x in r["tif_ids"].split(";") if x]
    assert all(x in set(ids) for x in ids_) and r["category"] in CATS, r
    history.append({"year": int(r["year"]), "project": r["project"], "cat": r["category"], "ids": ids_, "amount": int(r["amount"]),
                    "basis": r["amount_basis"], "status": r["status"], "record": recs, "src": r["source"]})

# Ten years of TIF property taxes (afr_tif_receipts.csv, from fetch_afr.py): the "General Property Taxes" (R101)
# each district's fund(s) reported receiving in the city's annual financial report, 2016-2025. Gateway's district
# revenue is these taxes plus interest and a few other receipts, so the check is that the fund's non-transfer,
# non-borrowing receipts match Gateway's revenue for 2024 and 2025. Developer payments (R913) and PILOTs (R119) are
# left out of the trend, since they aren't TIF taxes; transfers (R910) and borrowing (R904) never count.
fund_rows = list(csv.DictReader(open(HERE / "afr_tif_funds.csv")))
fund_ids = {r["fund"]: [x for x in r["tif_ids"].split(";") if x] for r in fund_rows}
fund_name = {r["fund"]: r["fund_name"] for r in fund_rows}
rec = list(csv.DictReader(open(HERE / "afr_tif_receipts.csv")))
assert all(r["fund"] in fund_ids for r in rec)
YRS = list(range(2016, 2026))
fgroups = {}
for f, i in fund_ids.items():
    if i: fgroups.setdefault(tuple(i), set()).add(f)
assert all(i in set(ids) for g in fgroups for i in g), fgroups
taxes, recv = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
for r in rec:
    g = tuple(fund_ids[r["fund"]])
    if not g: continue
    y, a = int(r["year"]), float(r["amount"])
    if r["code"] == "R101": taxes[g][y] += a
    if r["code"] not in ("R910", "R904"): recv[g][y] += a
# Known differences from Gateway, each checked by hand: Consolidated 2024 (Gateway's figure includes about $108M of
# one-time receipts, mostly the $77.0M CityWay payoff below), Harding Street 2024 (the city reported less to Gateway
# than the fund received), Central State (fund also takes PILOTs), and recent developer-backed districts where the
# developer paid into the fund or Gateway counts a second fund.
KNOWN = {("T49100", 2024), ("T49141", 2024), ("T49961", 2024), ("T49961", 2025), ("T49160", 2024), ("T49160", 2025),
         ("T49149", 2024), ("T49111", 2025), ("T49131", 2025), ("T49173", 2025), ("T49182", 2025), ("T49193", 2025),
         ("T49802", 2025), ("T49803", 2025)}
matched, checked = 0, 0
for g in fgroups:
    for y, gw_y in ((2024, g24), (2025, g25)):
        if len(g) != 1 or g[0] not in gw_y: continue
        gv, s = gw_y[g[0]]["revenues"], recv[g][y]
        if not gv and not s: continue
        checked += 1
        ok = abs(s - gv) <= max(1000, 0.1 * gv)
        matched += abs(s - gv) <= max(1000, 0.01 * gv)
        assert ok or (g[0], y) in KNOWN, (g, y, s, gv)
        assert taxes[g][y] <= gv * 1.02 + 1000 or (g[0], y) in KNOWN, (g, y, taxes[g][y], gv)
cw = sum(float(r["amount"]) for r in rec if r["fund"] == "35906" and r["year"] == "2024" and r["code"] == "R913")
cw_paid = 74889325  # 2024 principal paid from fund 35938 (AFR disbursements by fund, D403)
assert round(cw) == 76995310, cw
cons_tax = {y: round(taxes[("T49100",)][y]) for y in YRS}
assert cons_tax[2024] == 82195898 and cons_tax[2025] == 90314806, cons_tax
trend = [{"ids": list(g), "tax": [round(taxes[g][y]) for y in YRS], "funds": [[f, fund_name[f]] for f in sorted(fgroups[g])]} for g in fgroups if any(taxes[g].values())]
trend.sort(key=lambda t: -t["tax"][-1])
trends = {"years": YRS, "rows": trend, "matched": matched, "checked": checked,
          "consolidated2024": {"gateway": g24["T49100"]["revenues"], "afr": round(recv[("T49100",)][2024]), "cityway": round(cw), "citywayPaid": cw_paid}}

# District boundaries: the city's GIS "TIF Districts" layer (fetch_boundaries.py), with each shape tied to a state
# district by hand in tif_boundary_links.csv (by district number where the city gives one, else by name). Shapes
# marked "part" are older districts merged into Consolidated; "none" have no district in the state's list.
geo = {f["properties"]["OBJECTID"]: f for f in json.load(open(HERE / "tif_boundaries.geojson"))["features"]}
links = list(csv.DictReader(open(HERE / "tif_boundary_links.csv")))
assert {int(l["objectid"]) for l in links} == set(geo), "every shape needs a row in tif_boundary_links.csv"
known = {x["id"] for x in districts}
shapes = []
for l in links:
    f, ids = geo[int(l["objectid"])], [i for i in l["tif_ids"].split(";") if i]
    assert all(i in known for i in ids), (l, ids)
    assert bool(ids) == (l["basis"] in ("number", "name", "part")), l
    if l["basis"] == "duplicate":
        assert f["geometry"] == geo[int(l["note"].split()[-1])]["geometry"], l
        continue
    if not f["geometry"]:
        continue
    p = f["properties"]
    shapes.append({"oid": p["OBJECTID"], "name": p["TIF_NAME"], "no": p["TIF_NO"], "ids": ids, "basis": l["basis"],
                   "note": l["note"], "status": p["STATUS"], "base": p["BASE_YR"], "expire": p["EXPIRE_YR"] or None,
                   "geom": f["geometry"]})
mapped = {i for s in shapes for i in s["ids"]}
boundaries = {"shapes": shapes, "unmapped": sorted(known - mapped)}

def tot(g, c): return sum(v[c] for v in g.values())
out = {
    "cols": COLS,
    "districts": districts,
    "totals": {y: {c: tot(g, c) for c in COLS} for y, g in (("2024", g24), ("2025", g25))},
    # Share of all 2024 TIF expenses by category, all city allocation areas combined (city report)
    "categories": [["Debt service", 85.06], ["Redevelopment contribution", 10.25], ["Land acquisition", 2.86],
                   ["Tourism", 0.84], ["Infrastructure", 0.70], ["Interlocal contribution", 0.27], ["Environmental remediation", 0.02]],
    "expenseDiffers": expense_differs,
    "bonds": bonds,
    "debt": debt,
    "repay": repay,
    "history": history,
    "trends": trends,
    "boundaries": boundaries,
    # ACFR 2024, note E "Pledged Revenues" and the TIF debt service schedule ($ thousands). The remaining-payments
    # figure leaves out developer-backed bonds, which the developer repays.
    "debtFacts": {"owed2024": 785486, "owed2023": 845696, "discount2024": 11143, "piRemaining": 1225045,
                  "pi2024": 85539, "pledged2024": 126042, "principal2025": 51455, "interest2025": 30055,
                  "interestRemaining": 424137},
}
(HERE / "data.json").write_text(json.dumps(out, separators=(",", ":")))
print("ok:", len(districts), "districts;", len(expense_differs), "expense differences:", expense_differs)
print({y: {c: f"{v:,}" for c, v in t.items()} for y, t in out["totals"].items()})
