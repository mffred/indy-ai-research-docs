"""Build the data for /contracts from the City of Indianapolis and Marion County contract search.

  python3 _src/contracts-data/build.py            # uses the cached download in raw/ if present
  python3 _src/contracts-data/build.py --fresh    # downloads again (about a minute, a handful of requests)

Source: the search behind indy.gov's "View and Search Public Contracts" page
(https://www.indy.gov/workflow/view-and-search-public-contracts), which answers at /api/v1/indy_find_contracts.
Municipal code Sec. 141-105 requires city and county contracts to be posted there within 21 days of approval;
the search covers January 2007 on. One search for everything is too big for the service, so the build asks for
four amount ranges and checks the result against a separate search for 2021 on.

Each record is one document: a signed contract or an amendment. An amendment's amount is the contract's new
total, not the added money (checked against the PDFs, e.g. contract 20425: $365,189 + $26,600 = $391,789), so the
build groups documents by contract number and counts each contract once, at the largest total on file.

The records don't number the documents. They are ordered by start and expiration date, never by amount. When the
earliest documents share both dates but name different amounts, the first amount can't be known: the contract is
marked "order unknown" (unk), gets no first amount, and is left out of the growth counts and totals.

Writes data.json (totals by year, department, type and vendor) and contracts.json (every contract, for the
vendor lookup and the tables).
"""
import json, re, sys, time, urllib.parse, urllib.request, datetime as dt
from collections import defaultdict, Counter
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "raw"
FRESH = "--fresh" in sys.argv
API = "https://www.indy.gov/api/v1/indy_find_contracts"
DOC = "https://www.indy.gov/api/v1/indy_contract_document/"
UA = {"User-Agent": "Mozilla/5.0 (airesearch.myfriendfred.org build)"}
BINS = [(0, 50000), (50000, 250000), (250000, 1000000), (1000000, 10 ** 10)]


def search(params):
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=240) as r:
                return json.load(r)["data"]
        except Exception as e:
            if attempt == 3:
                raise
            print("  retry:", e)
            time.sleep(10 * (attempt + 1))


def download():
    rows = {}
    for lo, hi in BINS:
        got = search({"start_date": "01/01/2007", "amount_min": lo, "amount_max": hi})
        print(f"  ${lo:,}-${hi:,}: {len(got):,} documents")
        for r in got:
            rows[r["id"]] = r
        time.sleep(3)  # go easy on the city's server
    check = search({"start_date": "01/01/2021"})
    return {"fetched": dt.date.today().isoformat(), "rows": list(rows.values()), "check2021": [r["id"] for r in check],
            "noAmount2021": [r for r in check if not r.get("contract_amounts")]}


# ---------- names ----------
SUFFIX = r"\b(INCORPORATED|INC|LLC|L L C|LLP|PLLC|LTD|CORPORATION|CORP|CO|COMPANY|PC|P C|PSC|LP|NA|N A|THE|DBA|D B A)\b"


# Contracts posted under two numbers: same start date, description, department and amount. Counted once.
SAME_CONTRACT = {"21711": "15465"}  # fuel cards: Fleetcor, renamed Corpay
RENAMED = {"FLEETCOR TECHNOLOGIES": "CORPAY"}
RENAMED_LABEL = {"CORPAY": "Corpay Inc. (formerly Fleetcor Technologies)"}


def vendor_key(name):
    s = (name or "").upper().replace("&", " AND ").replace("+", " AND ")
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    s = re.sub(SUFFIX, " ", s)
    s = re.sub(r"\bINDPLS\b", "INDIANAPOLIS", s)
    s = re.sub(r"\s+", " ", s).strip()
    while True:  # "F A WILHELM" and "FA WILHELM" are the same company: join runs of single letters
        t = re.sub(r"\b([A-Z0-9]) ([A-Z0-9])\b", r"\1\2", s)
        if t == s:
            break
        s = t
    return RENAMED.get(s, s)


ACRO = {"LLC", "LLP", "PLLC", "PC", "INC", "II", "III", "IV", "USA", "US", "IU", "IUPUI", "IMPD", "DPW", "IT", "CDW", "HNTB", "CSX", "TKO", "IBM", "NA", "CPA", "DLZ", "RQAW", "AECOM", "WSP", "HWC", "GRW", "CHA", "CBRE", "JP", "ATC", "KSM", "IHCDA", "YMCA", "YWCA", "IPS", "AT&T", "MCCOY", "LTD"}
SMALL = {"AND", "OF", "THE", "FOR", "IN", "AT", "ON", "BY", "TO", "A"}


def nice(name):
    """INDY NEIGHBORHOOD HOUSING PARTNERSHIP INC -> Indy Neighborhood Housing Partnership Inc."""
    s = re.sub(r"\s+", " ", (name or "").strip().strip(",")).replace(" ,", ",")
    if not s:
        return ""
    if not (s.isupper() or s.islower()):  # already in mixed case: trust it
        return s
    def word(w, first):
        core = w.strip(",.()")
        u = core.upper()
        if u in ACRO or len(u) == 1 or (len(u) <= 4 and u.isalpha() and not re.search(r"[AEIOUY]", u)):
            out = u if u not in ("INC", "LTD") else u.title() + "."
        elif not first and u in SMALL:
            out = u.lower()
        else:
            out = "-".join(x[:1].upper() + x[1:].lower() for x in core.split("-"))
        return w.replace(core, out) if core else w
    words = s.split(" ")
    return " ".join(word(w, i == 0) for i, w in enumerate(words)).replace("Inc..", "Inc.").replace("Ltd..", "Ltd.")


# Older records use short names; newer ones a numbered code ("14DPW: DEPT OF PUBLIC WORKS"). Map both to the code.
DEPT_ALIAS = {"DPW": "14DPW", "DMD": "13DMD", "DP&R": "17DPR", "DPR": "17DPR", "E & L": "11EAL", "E&L": "11EAL", "ISA/CIO": "51ISA", "ISA": "51ISA",
              "IMPD": "12MPD", "12IMPD": "12MPD", "14DPPW": "14DPW", "DPS": "16DPS", "DCE": "18DCE", "IFD": "15IFD",
              "COUNTY": "COUNTY", "CITY/COUNTY": "CITY/COUNTY", "CITY/ COUNTY": "CITY/COUNTY"}
DEPT_NAME = {"14DPW": "Public Works", "13DMD": "Metropolitan Development", "11EAL": "Mayor's office and Council (Executive and Legislative)", "17DPR": "Parks and Recreation",
             "53PDO": "Public Defender Agency", "19PHS": "Office of Public Health and Safety", "15IFD": "Indianapolis Fire Department",
             "1ABNS": "Business and Neighborhood Services", "12MPD": "IMPD", "33SHF": "Sheriff's Office", "39CRT": "Marion Superior Courts",
             "51ISA": "Information Services Agency", "47COR": "Coroner's Office", "16DPS": "Department of Public Safety (former)", "18DCE": "Code Enforcement (former)",
             "DWW": "Department of Waterworks (former)", "MECA": "Metropolitan Emergency Communications Agency", "COUNTY": "County (no department given)",
             "CITY/COUNTY": "City and county (no department given)", "45ELC": "Election Board", "34COM": "Community Corrections", "52ASR": "Assessor's Office",
             "32FOR": "Forensic Services Agency", "49TRS": "Treasurer's Office", "55MSA": "Metro Emergency Services Agency", "44CLK": "Clerk's Office",
             "42AUD": "Auditor's Office", "1BACS": "Animal Care Services", "48REC": "Recorder's Office", "31CSP": "Child Support (Prosecutor)", "54COP": "Prosecutor's Office", "30PRO": "Prosecutor's Office", "30CRT": "Courts"}
# Misspelled department codes, where the intended one is plain, and codes that can't be read.
DEPT_TYPO = {"14DDPW": "14DPW", "14DPWN": "14DPW", "14FPW": "14DPW", "1DPW": "14DPW", "14": "14DPW", "13DMDM": "13DMD", "17DP": "17DPR",
             "CITY-COUNTY": "CITY/COUNTY", "CITY/ COUNTY WIDE": "CITY/COUNTY"}
DEPT_UNCLEAR = {"35CCT", "35CRT", "52ISAR", "PC", "TC"}
DEPT_NAME.update({"50SRV": "Surveyor's Office", "UNCLEAR": "Unclear in the city's record"})
_labels = {}


def dept_of(raw):
    s = re.sub(r"\s+", " ", (raw or "").strip().upper())
    s = re.sub(r"^RF[BPQ]-", "", s)  # a solicitation number: RFQ-14DPW-884
    s = re.sub(r"^(\d{1,2}) (?=[A-Z]{3})", r"\1", s)  # 14 DPW
    s = DEPT_TYPO.get(re.sub(r"\s+ONLY$", "", s).split("-7")[0], s)
    if re.sub(r"\s+ONLY$", "", s) in DEPT_UNCLEAR:
        return "UNCLEAR", DEPT_NAME["UNCLEAR"]
    m = re.match(r"^(\d{1,2}[A-Z]{3,5})\b", s)
    code = m.group(1) if m else None
    if code:
        code = DEPT_TYPO.get(code, DEPT_ALIAS.get(code, code))
        lab = re.sub(r"^\d{1,2}[A-Z]{3,5}\s*[:\-]?\s*", "", s).replace(" ONLY", "").strip(" :-")
        if lab and code not in DEPT_NAME:
            _labels.setdefault(code, lab)
    else:
        s = re.sub(r"\s+ONLY$", "", s)
        code = DEPT_ALIAS.get(s, s or "UNKNOWN")
    name = DEPT_NAME.get(code) or (nice(_labels[code]) if code in _labels else nice(code) if code != "UNKNOWN" else "Not given")
    return code, name


def ctype(raw):
    t = (raw or "").strip().lower()
    if "non-compet" in t or "non compet" in t or "noncompet" in t:
        return "Non-competable service"
    if "competable" in t or "competitive" in t:
        return "Competable service"
    if t.startswith("profession"):
        return "Professional service"
    if t.startswith("construct"):
        return "Construction"
    if "suppl" in t or "equip" in t or "outright" in t or "purchase" in t:
        return "Supplies, equipment and purchases"
    if t.startswith("term"):
        return "Term contract"
    if "grant" in t:
        return "Grant"
    return "Other or not given"


def money(s):
    v = re.sub(r"[^\d.]", "", s or "")
    return round(float(v)) if v else None


def dates(r):
    return (r.get("start_date") or "", r.get("current_expiration_date") or "")


def placeholder(v):
    """$999,000,000 or $9,999,999: a stand-in ceiling, not a contract amount."""
    return bool(v) and v >= 9_000_000 and str(v).startswith("999")


def main():
    raw = json.loads((RAW / "contracts.json").read_text()) if (RAW / "contracts.json").exists() and not FRESH else None
    if raw is None:
        raw = download()
        RAW.mkdir(exist_ok=True)
        (RAW / "contracts.json").write_text(json.dumps(raw))
    rows = raw["rows"]
    have = {r["id"] for r in rows}
    missing = [i for i in raw["check2021"] if i not in have]
    # documents with no amount can't come back from an amount search; the 2021-on check shows how many there are
    assert len(missing) <= len(raw["noAmount2021"]) + 5, f"{len(missing)} documents from the 2021-on search are missing from the amount searches"
    rows += [r for r in raw["noAmount2021"] if r["id"] not in have]
    print(f"{len(rows):,} documents; {len(missing)} of the 2021-on documents came only from the check search (no amount)")

    by_no = defaultdict(list)
    for r in rows:
        no = (r.get("contract_number") or r["id"]).strip()
        by_no[SAME_CONTRACT.get(no, no)].append(r)
    names = defaultdict(Counter)
    contracts = []
    for no, docs in by_no.items():
        docs.sort(key=lambda r: (dates(r), r["id"]))  # id only makes the listing repeatable; it says nothing about order
        # a $0 amendment usually only changes dates, so it isn't a new total
        dated = [(dates(r), money(r.get("contract_amounts"))) for r in docs]
        cap = any(placeholder(a) for _, a in dated)
        dated = [(d, a) for d, a in dated if a and not placeholder(a)]
        amts_k = [a for _, a in dated]
        # An amount more than 3 times every other document's, followed by a lower one, is almost surely a typo
        # (e.g. contract 12686: $1.4M, $1.4M, $118.6M, $1.4M). Leave it out and flag the contract.
        odd = False
        if len(amts_k) >= 3:
            m = max(amts_k); i = amts_k.index(m); rest = amts_k[:i] + amts_k[i + 1:]
            if any(d > dated[i][0] for d, _ in dated) and m > 3 * max(rest):
                odd, amts_k = True, rest
                del dated[i]
        opening = {a for d, a in dated if d == dated[0][0]}
        unk = len(opening) > 1
        first, top = (dated[0][1] if dated and not unk else None), (max(amts_k) if amts_k else None)
        vk = vendor_key(docs[-1].get("vendor_name"))
        for r in docs:
            names[vendor_key(r.get("vendor_name"))][(r.get("vendor_name") or "").strip()] += 1
        code, dname = dept_of(docs[-1].get("department_agency"))
        start = min((r.get("start_date") or "9999") for r in docs)
        contracts.append({
            "no": no, "v": vk, "dept": code, "deptName": dname, "type": ctype(docs[0].get("contract_type")), "typeRaw": (docs[0].get("contract_type") or "").strip(),
            "what": re.sub(r"\s+", " ", (docs[-1].get("commodity_description") or "")).strip().capitalize(),
            "start": start if start != "9999" else None, "year": int(start[:4]) if start[:4].isdigit() else None,
            "end": max((r.get("current_expiration_date") or "") for r in docs) or None,
            "first": first, "value": top, "cap": cap, "odd": odd, "unk": unk, "docs": len(docs), "amends": sum(1 for r in docs[1:]),
            "files": [{"id": r["id"], "kind": (r.get("document_type") or "").strip(), "amt": money(r.get("contract_amounts")), "date": r.get("start_date"), "exp": r.get("current_expiration_date")} for r in docs],
        })
    vendors = {}
    for k, c in names.items():
        vendors[k] = RENAMED_LABEL.get(k) or nice(c.most_common(1)[0][0])
    for c in contracts:
        c["vendor"] = vendors.get(c["v"], c["v"])
    contracts.sort(key=lambda c: (c["start"] or "", c["no"]))
    years = sorted({c["year"] for c in contracts if c["year"] and 2007 <= c["year"] <= dt.date.today().year})
    print(f"{len(contracts):,} contracts from {len(vendors):,} vendor names; years {years[0]}-{years[-1]}")
    print("types:", Counter(c["type"] for c in contracts).most_common())

    # ---------- totals ----------
    def tot(cs):
        return {"n": len(cs), "value": sum(c["value"] or 0 for c in cs), "grew": sum(1 for c in cs if c["value"] and c["first"] and c["value"] > c["first"]),
                "growth": sum((c["value"] - c["first"]) for c in cs if c["value"] and c["first"] and c["value"] > c["first"]),
                "unk": sum(1 for c in cs if c["unk"])}
    by_year = {y: tot([c for c in contracts if c["year"] == y]) for y in years}
    by_type_year = {t: {y: tot([c for c in contracts if c["year"] == y and c["type"] == t]) for y in years} for t in sorted({c["type"] for c in contracts})}
    dept_names = {}
    for c in contracts:
        dept_names.setdefault(c["dept"], c["deptName"])
    by_dept = []
    for d, nm in dept_names.items():
        cs = [c for c in contracts if c["dept"] == d]
        vt = defaultdict(float)
        for c in cs:
            vt[c["v"]] += c["value"] or 0
        by_dept.append({"code": d, "name": nm, **tot(cs), "years": {y: tot([c for c in cs if c["year"] == y]) for y in years},
                        "types": dict(Counter(c["type"] for c in cs)), "top": [[vendors.get(k, k), round(v)] for k, v in sorted(vt.items(), key=lambda kv: -kv[1])[:10]]})
    by_dept.sort(key=lambda d: -d["value"])
    by_vendor = []
    for k, nm in vendors.items():
        cs = [c for c in contracts if c["v"] == k]
        if not cs:
            continue
        by_vendor.append({"k": k, "name": nm, **tot(cs), "depts": dict(Counter(c["deptName"] for c in cs).most_common(4)), "first": min(c["start"] or "9" for c in cs), "last": max(c["start"] or "" for c in cs),
                          "spell": len(names[k]), "spellings": [s for s, _ in names[k].most_common(6)]})
    by_vendor.sort(key=lambda v: -v["value"])
    caps = [c for c in contracts if c["cap"]]
    print(f"{len(caps)} contracts carry a placeholder ceiling (left out of totals):", [(c["vendor"], c["no"]) for c in caps])
    print(f"{sum(c['unk'] for c in contracts)} contracts have no knowable first amount (order unknown; left out of growth)")
    odd = [c for c in contracts if c["odd"]]
    print(f"{len(odd)} contracts have one document with an out-of-line amount (left out):", [(c["vendor"], c["no"]) for c in odd])
    out = {"odd": [{"no": c["no"], "vendor": c["vendor"]} for c in odd], "caps": [{"no": c["no"], "vendor": c["vendor"], "what": c["what"], "start": c["start"]} for c in caps], "fetched": raw["fetched"], "years": years, "docs": len(rows), "n": len(contracts), "unk": sum(c["unk"] for c in contracts), "byYear": by_year, "byTypeYear": by_type_year,
           "byDept": by_dept, "vendors": by_vendor[:400], "nVendors": len(by_vendor), "docUrl": DOC}
    (HERE / "data.json").write_text(json.dumps(out, separators=(",", ":")))
    slim = [{k: c[k] for k in ("no", "v", "vendor", "dept", "type", "what", "start", "end", "first", "value", "cap", "odd", "unk", "amends", "files")} for c in contracts]
    (HERE / "contracts.json").write_text(json.dumps(slim, separators=(",", ":")))
    print(f"data.json {len(json.dumps(out)) // 1024} KB; contracts.json {len(json.dumps(slim)) // 1024} KB")
    for v in by_vendor[:12]:
        print(f"  {v['name'][:44]:44} ${v['value']/1e6:8.1f}M  {v['n']:4} contracts  spellings {v['spell']}")


if __name__ == "__main__":
    main()
