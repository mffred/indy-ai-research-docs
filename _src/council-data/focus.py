"""Sorts every proposal in the city's proposal database into one kind of item, for /council-votes/focus.
The kinds are this site's own grouping, made from each proposal's type and the first words of its summary.

Two things about the city's database (city-proposals/YYYY.json):
- it files some late-year proposals under the next year, so the year here is the year introduced;
- it cuts summaries off at about 74 characters, so the fuller title from the minutes is used where one exists.
"""
import json, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent

# (key, label). The first four are the recurring kinds the page shows one by one; the rest are grouped as "rest".
KINDS = [
    ("rezoning", "Rezonings"),
    ("appoint", "Appointments"),
    ("streets", "Street and parking rules"),
    ("honor", "Ceremonial recognitions"),
    ("budget", "Budgets, appropriations and taxes"),
    ("other", "Contracts, property and other approvals"),
    ("devfin", "Development finance and bonds"),
    ("code", "Other ordinances, mostly city code"),
    ("stance", "Statements of position"),
]
RECURRING = ("rezoning", "appoint", "streets", "honor")
# What each kind holds, in plain words, shown when a reader opens it
DEFINITIONS = {
    "rezoning": "Proposals to change the zoning of a particular property. Each comes to the Council with the Metropolitan Development Commission's recommendation.",
    "appoint": "Naming or renaming people to city and county boards and commissions, and approving some of the mayor's picks to lead departments.",
    "streets": "Ordinances that set rules for particular streets: speed limits, parking, stop signs and other intersection controls, crosswalk signals, weight and truck limits and one-way streets.",
    "honor": "Special resolutions that recognize or honor a person, group, anniversary or awareness month.",
    "budget": "Annual budgets and tax levies, added spending during the year, moving money from one budget line to another, and tax rates. Some fiscal ordinances here also deal with bond money.",
    "other": "Approvals that fit no other group, such as buying property, agreements, street namings and meeting schedules.",
    "devfin": "Tax increment financing (TIF), borrowing through bonds, tax abatements and payments in lieu of taxes.",
    "code": "Ordinances that change the city-county code or set up programs and special districts, apart from street and parking rules.",
    "stance": "Resolutions saying the Council supports, urges or condemns something.",
}


def kind_of(ptype, text):
    t = text.lower()
    if ptype == "Rezoning Ordinance" or t.startswith("rezoning"):
        return "rezoning"
    if re.match(r"(re-?)?appoint|reappoint|reconfirm|renominat|nominat|confirm|(approves|confirms) the (mayor's |)(re)?appointment|approves the mayor", t):
        return "appoint"
    if ptype == "Special Resolution":
        if re.match(r"(urge|support|oppos|request|calls|encourag|declar|endors|affirm|express|condemn|denounc)", t) and not re.match(r"declares .*\b(day|week|month)\b", t):
            return "stance"
        if re.match(r"(a special resolution )?(recogni[sz]|honou?r|celebrat|commend|congratulat|memorializ|proclaim|pays|remember|mourn|salut|declares)", t):
            return "honor"
    if ptype in ("General Ordinance", "Loading Zone Ordinance1") and re.search(r"intersection control|parking|speed limit|traffic|stop sign|loading zone|one-way|one way|weight limit|school zone|turn lane|lane restriction|turn restriction|truck restriction|signal removal|crosswalk", t):
        return "streets"
    if "Fiscal" in ptype or re.search(r"appropriat|budget|transfers? and|tax lev|tax rate|income tax", t):
        return "budget"
    if re.search(r"tax increment|\btif\b|allocation area|economic development|economic revitalization|abatement|payment in lieu|pilot\)|revenue bonds|redevelopment|\bbonds?\b|inducement|development area|declaratory resolution", t):
        return "devfin"
    return "code" if ptype in ("General Ordinance", "Special Ordinance") else "other"


def _result(actions):
    """(decided?, number of No votes or None) from the database's Council actions. The result words are typed
    by hand and often misspelled ("Adotped"). "Adopted UVV" (unanimous voice vote) and a bare "Adopted" mean 0."""
    for a in reversed([a["action_description"].strip() for a in actions if a["action_type"] == "Council"]):
        if re.match(r"(?i)(ad(?!dit)\w+|ratified|denial|denied|defeated|failed|report received|overturned)", a):
            m = re.search(r"\b(\d{1,2})-+(\d{1,2})\b", a)
            return True, int(m[2]) if m else 0
    return False, None


def load():
    """One dict per proposal: year introduced, number, kind, committee, whether decided, No votes, text."""
    votes = json.loads((HERE / "votes.json").read_text())
    final = {}  # No votes on the last final-passage roll call; this wins over the database's typed result
    for v in votes["votes"]:
        if v["action"] == "Final passage" and not v.get("cityTally"):
            for key in v["proposals"]:
                final[key] = (v["counts"].get("Yes", 0), v["counts"].get("No", 0), v["outcome"])
    out, files = [], sorted((HERE / "city-proposals").glob("*.json"))
    for f in files:
        for p in json.loads(f.read_text())["data"]:
            year = int(p["introduced"][:4])
            key = f"{p['proposal_number']}-{year}"
            short = re.sub(r"\s+", " ", p["digest"] or "").strip()
            full = re.sub(r"\s+", " ", (votes["proposals"].get(key) or {}).get("title") or "")
            head = short.rstrip(". ").lower()[:25]
            at = full.lower().find(head) if head else -1
            text = full[at:] if at >= 0 else short
            decided, noes = _result(p["action_list"])
            yes = outcome = None  # set only where a final-passage roll call is on file
            if key in final:
                decided, (yes, noes, outcome) = True, final[key]
            out.append({"year": year, "no": p["proposal_number"], "key": key, "type": p["proposal_type"], "text": text,
                        "kind": kind_of(p["proposal_type"], text), "committee": p.get("committee_name"),
                        "introduced": p["introduced"], "decided": decided, "noes": noes, "yes": yes, "outcome": outcome})
    assert len({p["key"] for p in out}) == len(out), "focus: two proposals share a number and year"
    return sorted(out, key=lambda p: (p["year"], p["no"]))
