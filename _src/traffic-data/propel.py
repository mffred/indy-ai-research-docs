"""Builds propel.json for /traffic-safety/interstates ("Interstate plans"): INDOT's ProPEL Indy study of I-65 and I-70
inside I-465 in detail, plus four other plans in PLANS (I-65 Safety and Efficiency, the Southeast Gateway cap study,
the south-side I-465 Reconfiguration and the Raymond Street interchange), each with its documents listed in "docs".
Their source PDFs are in raw/i65se/ and raw/segateway/ (gitignored).

The study's findings are typed in by hand below from the official report and its Appendix G, each with the page
it comes from (PDF page numbers). The interstate lines are the city's street centerline (OpenData_Transportation
layer 13, cached in raw/propel/centerline.json; delete it to fetch again), cut into the study's segments ("spokes")
where the report says each one ends.
The cut points are placed by hand from the report's descriptions and its Figure 1, so a segment's ends can be off
by a block or so. Council districts come from traffic-data/data.json.

Sources (downloaded to raw/propel/, which is gitignored):
  REPORT  https://propelindy.com/wp-content/uploads/2025/12/ProPELIndy_PELStudyReport_RP_INDOT.pdf  (57 pages, Dec. 15, 2025)
  APPX_G  https://propelindy.com/wp-content/uploads/2025/12/ProPELIndy_PELStudyReportAppendixG_RP_INDOT.pdf  (248 pages)
  REVENUE https://propelindy.com/wp-content/uploads/2026/01/ProPEL_Indy_Revenue_Capacity_Analysis.pdf  (27 pages, Oct. 28, 2025)
Run: python3 _src/traffic-data/propel.py
"""
import json
import math
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
WEB = "https://propelindy.com/wp-content/uploads/"
SRC = {
    "report": WEB + "2025/12/ProPELIndy_PELStudyReport_RP_INDOT.pdf",
    "appxG": WEB + "2025/12/ProPELIndy_PELStudyReportAppendixG_RP_INDOT.pdf",
    "revenue": WEB + "2026/01/ProPEL_Indy_Revenue_Capacity_Analysis.pdf",
    "site": "https://propelindy.com/resources/",
    "i65": "https://i65safetyandefficiency.com/",
}

# Other ideas per segment are from report Table 15 (PDF p. 42), shaded the same way.
# Alternatives per segment (report Table 14, PDF p. 41; kept = carried forward, shown green in the table) and their
# planning-level costs in billions of 2025 dollars (Appendix G sections 6.8.3 to 11.8.3). A "*" in Table 14 marks the
# "transformative" alternatives, which the report says "will be required to meet the mobility and safety needs at the location".
A = lambda n, name, cost, kept, transf=False: {"n": n, "name": name, "cost": cost, "kept": kept, "transf": transf}
SPOKES = [
    {"k": "65", "name": "I-65 northwest", "short": "65 Spoke",
     "limits": "I-65 from I-465 on the northwest side to the 21st Street interchange",
     "costPage": 87,
     "alts": [A(0, "No build (maintenance only)", None, True), A(1, "Rebuild as is, with modern design and materials", 1.98, False),
              A(2, "Rebuild, plus small safety and traffic fixes", 2.11, True), A(3, "Add a travel lane each way", 2.20, True),
              A(4, "Shoulders that open as lanes at rush hour", 2.18, True), A(5, "Reversible lane", 2.21, False),
              A(6, "Recessed below street level", 4.09, True, True), A(7, "Viaduct, 45 to 65 feet up", 3.95, True, True)],
     "concepts": [("Signature bridge", True)],
     "heard": ["Drivers find the 38th Street interchanges uncomfortable: highway traffic merges quickly with slower 38th Street traffic.",
               "Traffic from Kessler Boulevard to southbound I-65 has to cross three lanes in a short distance.",
               "I-65 is highly congested between 38th Street and downtown.",
               "The 29th and 30th Street exits encourage speeding through neighborhoods, including near the Children's Museum."]},
    {"k": "65d", "name": "I-65 downtown", "short": "65 Downtown",
     "limits": "I-65 from 21st Street south to Alabama Street, the west end of the North Split",
     "costPage": 124,
     "alts": [A(0, "No build (maintenance only)", None, True), A(1, "Rebuild as is, with modern design and materials", 1.11, False),
              A(2, "Rebuild, plus West Street interchange changes", 1.35, True), A(3, "Add a travel lane each way", 1.29, True),
              A(4, "Recessed, plus West Street interchange changes", 3.22, True, True), A(5, "Viaduct, plus West Street interchange changes", 2.41, True, True)],
     "concepts": [("ReThink 65/70 Coalition design for the West Street interchange", False), ("Remove the West Street interchange", False),
                  ("Rush-hour shoulder lanes and a reversible lane", False)],
     "heard": ["Purdue University and IU Health supported the recessed and viaduct options, and raised concerns about walking access and local streets around West, 10th and 11th streets.",
               "The Indy Chamber supported a recessed design at West Street and urged against a like-for-like rebuild.",
               "Daily rush-hour backups at the Martin Luther King Jr. Street and West Street interchanges.",
               "The West Street entrance ramp to southbound I-65 is too short to merge safely."]},
    {"k": "6570", "name": "I-65/I-70 east of downtown and the South Split", "short": "65/70 Downtown",
     "limits": "I-65/I-70 from Washington Street south through the South Split interchange",
     "costPage": 150,
     "alts": [A(0, "No build (maintenance only)", None, True), A(1, "Rebuild as is, with modern design and materials", 0.38, False),
              A(2, "Rebuild, plus low-impact South Split changes", 0.63, True), A(3, "Rebuild the South Split interchange", 1.92, True)],
     "concepts": [("Rush-hour shoulder lanes and a reversible lane", False), ("Viaduct", False)],
     "heard": ["The ReThink 65/70 Coalition supported a compact, recessed design, especially here.",
               "The Calvary Street entrance ramp causes safety concerns and congestion.",
               "Signs at the South Split should show more clearly which lanes go to I-65 and which to I-70.",
               "Eastbound I-70 drivers have a short distance to merge to northbound I-65 to exit at Washington Street."]},
    {"k": "70d", "name": "I-70 south of downtown", "short": "70 Downtown",
     "limits": "I-70 from just west of the West Street interchange east to the South Split",
     "costPage": 181,
     "alts": [A(0, "No build (maintenance only)", None, True), A(1, "Rebuild as is, with modern design and materials", 0.75, False),
              A(2, "Rebuild, plus small safety and traffic fixes", 0.81, True), A(3, "Add a travel lane each way", 0.91, True),
              A(4, "Add a lane each way, plus new local roads", 0.93, True), A(5, "Recessed below street level", 2.02, True, True),
              A(6, "Viaduct", 2.99, True, True)],
     "concepts": [("Rush-hour shoulder lanes and a reversible lane", False), ("Reversible lane", False), ("Signature bridge", True)],
     "heard": ["The Indiana Rail Road asked INDOT to keep the West Street interchange, warning that trucks to its Senate Avenue terminal would otherwise reroute through neighborhoods.",
               "Exits for West, Meridian and Illinois streets on westbound I-70 are close together, which forces quick lane changes.",
               "Connections between neighborhoods south of I-70 and downtown need improving."]},
    {"k": "70w", "name": "I-70 west", "short": "70 West",
     "limits": "I-70 from I-465 on the west side to just west of the West Street interchange",
     "costPage": 210,
     "alts": [A(0, "No build (maintenance only)", None, True), A(1, "Rebuild as is, with modern design and materials", 1.85, False),
              A(2, "Rebuild, plus small safety and traffic fixes", 1.93, True), A(3, "Add a travel lane each way", 2.54, True),
              A(4, "Viaduct, plus rush-hour shoulder lanes", 3.99, True, True), A(5, "Reversible lane", 2.35, False)],
     "concepts": [("Recessed interstate", False), ("Bus-only lanes between I-465 and Holt Road", False), ("Signature bridge", True)],
     "heard": ["Several people said the view of the city along the interstate from the airport to downtown is poor; some suggested a signature bridge over the White River.",
               "Safety and congestion concerns at the Holt Road interchange.",
               "Little or no safe walking route along Harding Street under the interstate, from Morris Street to Oliver Avenue."]},
    {"k": "70e", "name": "I-70 east", "short": "70 East",
     "limits": "I-70 from just west of the Keystone Avenue/Rural Street interchange, the east end of the North Split, to I-465 on the east side",
     "costPage": 239,
     "alts": [A(0, "No build (maintenance only)", None, True), A(1, "Rebuild as is, with modern design and materials", 2.28, False),
              A(2, "Rebuild, plus small safety and traffic fixes", 2.28, True), A(3, "Add a travel lane each way", 2.50, False),
              A(4, "Shoulders that open as lanes at rush hour", 2.28, True)],
     "concepts": [("Reversible lane", False), ("Eastbound collector-distributor lanes at Shadeland Avenue", False)],
     "heard": ["Traffic exiting I-70 to Rural Street overwhelms the city street.",
               "Westbound I-70 at Shadeland Avenue backs up regularly.",
               "People walking and biking feel unsafe crossing I-70 at several interchanges and underpasses, and there is no good crossing at Rural/Keystone."]},
]

# Public comments by phase (report section 5.8, PDF pp. 49-50)
COMMENTS = [["Vision and data collection", "through Jan. 2024", 1100], ["Purpose and need", "Feb.–June 2024", 200],
            ["Universe of concepts", "July 2024–Jan. 2025", 250], ["Alternatives", "Jan.–Oct. 2025", 300]]
COMMENTS_TOTAL = 1850  # "approximately 1,850 public comments" (PDF p. 50)

# Things said about every segment (report section 6.3, PDF pp. 51-52)
ALL_HEARD = ["Multiple members of the public did not support added travel lanes or a wider interstate footprint.",
             "There was general support for the recessed alternatives, for more connections across and near the interstates, for better-looking interstates and for better public transit.",
             "Multiple members of the public expressed fatigue from years of construction.",
             "The regional planning agency (IMPO) asked that any option put walking, biking and transit connections first, and supports rebuilding with modern design, traffic-management technology and fixing geometric deficiencies.",
             "Downtown stakeholders said enough access points into downtown are critical for large conventions and truck deliveries."]

# Value capture analysis for the recessed and viaduct options (Revenue Capacity Analysis, PDF p. 26): present value of
# 25 years of revenue at a 5% discount rate, low- and high-density development, in millions
REVENUE = {"recessed": [151.7, 243.6], "viaduct": [132.5, 216.6]}


CENTERLINE = "https://gis.indy.gov/server/rest/services/OpenData/OpenData_Transportation/MapServer/13/query"


def centerline():
    """I-65, I-70 and I-465 main lines from the city's street centerline, as {name: [polyline, ...]}."""
    cache = HERE / "raw" / "propel" / "centerline.json"
    if not cache.exists():
        feats, off = [], 0
        while True:
            q = urllib.parse.urlencode({"where": "FULL_STNAME IN ('I-65','I-70','I-465')", "outFields": "FULL_STNAME", "outSR": 4326,
                                        "f": "json", "resultOffset": off, "resultRecordCount": 1000})
            d = json.loads(urllib.request.urlopen(CENTERLINE + "?" + q, timeout=120).read())
            feats += d["features"]
            if not d.get("exceededTransferLimit"): break
            off += 1000
        out = {}
        for f in feats:
            for path in f["geometry"]["paths"]:
                out.setdefault(f["attributes"]["FULL_STNAME"], []).append([[round(x, 5), round(y, 5)] for x, y in path])
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(out))
    return json.loads(cache.read_text())


def simplify(path, tol=0.00006):  # Douglas-Peucker, in degrees (about 6 m)
    if len(path) < 3: return path
    a, b = path[0], path[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1e-12
    i, dmax = 0, 0
    for k in range(1, len(path) - 1):
        dd = abs(dy * (path[k][0] - a[0]) - dx * (path[k][1] - a[1])) / n
        if dd > dmax: i, dmax = k, dd
    if dmax <= tol: return [a, b]
    return simplify(path[:i + 1], tol)[:-1] + simplify(path[i:], tol)


def ll_dist(a, b):  # miles between two [lon, lat] points
    x = (b[0] - a[0]) * math.cos(math.radians((a[1] + b[1]) / 2)) * 69.17
    y = (b[1] - a[1]) * 69.05
    return math.hypot(x, y)


def in_ring(pt, r):
    x, y, c = pt[0], pt[1], False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i], r[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def in_polys(pt, polys):
    return any(in_ring(pt, p[0]) and not any(in_ring(pt, h) for h in p[1:]) for p in polys)


# Where each segment ends, from the report's descriptions (PDF pp. 5-6) and Figure 1 (PDF p. 7)
ST21 = 39.7945       # 21st Street
ALABAMA = -86.1527   # Alabama Street, west end of the North Split
WASH = 39.7675       # Washington Street, south end of the North Split
MORRIS = 39.7488     # south of Morris Street on I-65, where the I-65 Safety and Efficiency project takes over
WEST_ST = -86.1700   # just west of the West Street interchange on I-70
RURAL = -86.1290     # just west of the Keystone/Rural interchange, east end of the North Split
SPLIT_LON = -86.1460 # west edge of the South Split interchange on I-70

# ---------- The other interstate plans on the page ----------
# Where each one runs, from its own documents; cross-street points are where the city centerline puts them.
FLETCHER = 39.7605   # just north of Fletcher Avenue on I-65/I-70 (north end of I-65 Safety and Efficiency)
PROSPECT = 39.7516   # Prospect Street on I-65 (south end of the Southeast Gateway study area)
WASH_65 = 39.7669    # Washington Street on I-65/I-70
US31_W = -86.1544    # 0.3 mile west of the US 31 (East Street) interchange on I-465
I65_465 = -86.1080   # the I-465/I-65 interchange
I70W_S = 39.7127     # south end of the I-465/I-70 interchange on the west side
MANN = -86.2440      # just west of the Mann Road interchange on I-465
RAYMOND = [-86.13722, 39.73767]  # Raymond Street at I-65

PLANS = [
    {"k": "i65se", "name": "I-65 Safety and Efficiency", "kind": "Project, under construction", "by": "INDOT",
     "when": "Final environmental document December 16, 2024; construction began in spring 2025 and is expected to last about two years",
     "cost": "About $113 million", "costNote": "Reported by Construction Equipment Guide; INDOT's environmental document doesn't give the construction cost.",
     "goal": "Ease rush-hour congestion on I-65 on the southeast side and make the road and its bridges last at least 10 more years.",
     "what": ["Adds a fourth travel lane each way from I-465 to I-70, mostly by paving the inside shoulder; the southern third widens to the outside.",
              "Replaces the Hanna Avenue bridge, widens three northbound bridges (Naomi Street, Pleasant Run and Morris/Prospect) and resurfaces 18 others.",
              "Replaces the pavement on I-65/I-70 from just north of Fletcher Avenue to just south of Washington Street in 2026, removes the closed ramp between Virginia Avenue and Calvary Street, and took out the abandoned railroad bridge north of Fletcher Avenue.",
              "New and repaired sidewalks, new lighting, and 10-foot sidewalks on both sides of the Morris/Prospect bridge."],
     "why": ["In 2020 parts of the corridor ran at level of service E at rush hour, one step above stop-and-go; INDOT forecast F by 2045. The goal is level D in 2045.",
             "The pavement dates from about 1970 and most bridges from 1973; both are sound overall but cracked and patched."],
     "heard": ["At the 2024 hearing INDOT received 101 comments, and the majority opposed the project: people said I-65 isn't congested, that more lanes won't fix traffic, and that the work would further divide neighborhoods and add noise and pollution.",
               "INDOT answered that the work stays inside its existing right-of-way, that it 'understands that the project will not be a permanent solution to congestion,' and that added lanes typically relieve congestion for up to 10 years.",
               "A noise study recommended seven noise walls; after three rounds of surveys with few responses and some opposition, one will be built."],
     "rel": "INDOT says this project doesn't rule out any ProPEL Indy option; the two teams shared public comments.",
     "docs": [["INDOT environmental document (Categorical Exclusion), Dec. 16, 2024", "https://i65safetyandefficiency.com/wp-content/uploads/2024/12/CENarrative.pdf"],
              ["Project improvements page", "https://i65safetyandefficiency.com/improvements/"],
              ["All project documents", "https://i65safetyandefficiency.com/project-documents/"],
              ["Construction Equipment Guide on the budget", "https://www.constructionequipmentguide.com/improving-congestion-on-indianapolis-corridor/71017"]]},
    {"k": "gateway", "name": "Southeast Gateway (South Split cap)", "kind": "Study, not adopted", "by": "Rethink Coalition, with the City of Indianapolis; INDOT supported it",
     "when": "Final draft March 16, 2026; paid for with a $2 million U.S. DOT Reconnecting Communities planning grant",
     "cost": "Not in the report's main text", "costNote": "The construction cost estimate is in an attachment (Opinion of Probable Cost) that this page doesn't summarize.",
     "goal": "Cover the sunken stretch of I-65/I-70 at Virginia Avenue (the South Split) with a cap, to reconnect neighborhoods and make land for housing, parks and businesses.",
     "what": ["Three cap designs. Concept 1 is the simplest, built over the interstate as it is; Concept 3, the preferred one, is the most complex and changes the interstate's layout, with effects beyond the study area such as the Washington Street interchange.",
              "Initial benefit-cost analysis over 30 years: $1.10 to $1.40 of benefits for every dollar spent, a net present value of $60 million to $270 million.",
              "Benefits counted: property values up 10 to 20 percent within half a mile ($222 million to $444 million), 15 to 21 acres of new land to develop, and about $30.7 million a year in avoided crash costs.",
              "Recommends an 'innovation corridor' along West Street and the interstates, using the state's Innovation Development District law to help pay for the work."],
     "why": ["The report says 645 homes were demolished to build the interstate, and that Concept 3 could restore more than the equivalent."],
     "heard": ["The study ran three community workshops; the five priorities from them were quality of life, connectivity, safety, environmental effects and economic development."],
     "rel": "ProPEL Indy kept a full rebuild of the South Split interchange and a lower-cost version as options, and listed the Rethink Coalition's support for a compact, recessed design. The cap itself would need INDOT's agreement and more study.",
     "docs": [["Rethink Coalition: Southeast Gateway", "https://rethink65-70.org/work/southeast-gateway"],
              ["The report (as posted in parts by the Rethink Coalition)", "https://rethink65-70.org/work/southeast-gateway/report"]]},
    {"k": "i465", "name": "I-465 Reconfiguration, south side", "kind": "Project", "by": "INDOT",
     "when": "Construction was scheduled to begin in 2021, bundled with the I-69 Finish Line's Section 6 Contract 5; INDOT's page doesn't give an end date",
     "cost": "Not stated on INDOT's project page", "costNote": "",
     "goal": "Smooth merging and add capacity on I-465 on the south and southwest sides, alongside the work tying I-69 into I-465.",
     "what": ["Section A/B, from just west of US 31 (East Street) to I-65: auxiliary lanes both ways, a reworked exit to northbound US 31, longer merges from southbound US 31, and new Madison Avenue, Keystone Avenue and Carson Avenue bridges.",
              "Section C, from the I-70 interchange on the west side to just west of Mann Road: added travel lanes, new shoulder pavement and a new Mooresville Road bypass bridge."],
     "why": [], "heard": [], "rel": "",
     "docs": [["INDOT project page and environmental documents", "https://www.in.gov/indot/projects/i-465-reconfiguration-project"]]},
    {"k": "raymond", "name": "Raymond Street interchange", "kind": "Future project, not yet scheduled", "by": "INDOT",
     "when": "Mentioned in INDOT's December 2024 environmental document for I-65 Safety and Efficiency",
     "cost": "About $50 million", "costNote": "INDOT's estimate, in that document.",
     "goal": "Rebuild the I-65 interchange at Raymond Street.",
     "what": ["People asked INDOT to fold the interchange into the I-65 Safety and Efficiency project. INDOT said it knows the interchange needs to be rebuilt and will program it as a separate project in the future."],
     "why": [], "heard": [], "rel": "",
     "docs": [["INDOT environmental document for I-65 Safety and Efficiency, page 6", "https://i65safetyandefficiency.com/wp-content/uploads/2024/12/CENarrative.pdf#page=6"]]},
]


def classify(road, mid, cross):
    """Which segment a short piece of interstate belongs to, or None if it's outside the study."""
    lon, lat = mid
    if road == "I-65":
        if lat > 39.775:  # north of downtown
            if lat > cross["65nw"][1]: return None
            if lat >= ST21: return "65"
            return "65d" if lon < ALABAMA else "north"
        if lat >= WASH: return "north"
        if lat >= MORRIS: return "6570"
        return "i65se" if lat > cross["65se"][1] else None
    if road == "I-70":
        if lon < cross["70w"][0] or lon > cross["70e"][0]: return None
        if lon < WEST_ST: return "70w"
        if lon < SPLIT_LON: return "70d"
        if lat < WASH and lon < -86.130: return "6570"
        if lon < RURAL: return "north"
        return "70e"
    return None


def crossing(a, b):
    """The point of line set a nearest to line set b (where two interstates meet)."""
    best = None
    for la in a:
        for p in la:
            for lb in b:
                for q in lb:
                    d = ll_dist(p, q)
                    if best is None or d < best[0]: best = (d, p)
    return best[1]


def main():
    fw = centerline()
    districts = json.load(open(HERE / "data.json"))["districts"]
    i465 = fw["I-465"]
    near = lambda lines, test: [[p for p in l if test(p)] for l in lines]
    cross = {"65nw": crossing(near(fw["I-65"], lambda p: p[1] > 39.80), i465),
             "65se": crossing(near(fw["I-65"], lambda p: p[1] < 39.73), i465),
             "70w": crossing(near(fw["I-70"], lambda p: p[0] < -86.20), i465),
             "70e": crossing(near(fw["I-70"], lambda p: p[0] > -86.10), i465)}
    pieces = {}   # segment -> list of [a, b] pieces
    for road in ("I-65", "I-70"):
        for line in fw[road]:
            for a, b in zip(line, line[1:]):
                k = classify(road, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], cross)
                if k: pieces.setdefault(k, []).append([a, b])

    def join(ps):  # stitch consecutive pieces back into polylines, then thin them
        out = []
        for a, b in ps:
            if out and out[-1][-1] == a: out[-1].append(b)
            else: out.append([a, b])
        return [simplify(l) for l in out]

    def by_district(ps):
        miles = {}
        for a, b in ps:
            m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
            d = next((x["n"] for x in districts if in_polys(m, x["polys"])), None)
            miles[d] = miles.get(d, 0) + ll_dist(a, b)
        tot = sum(miles.values())
        return [{"n": n, "share": round(v / tot, 3)} for n, v in sorted(miles.items(), key=lambda kv: -kv[1]) if n and v / tot >= 0.02]

    for s in SPOKES:
        ps = pieces[s["k"]]
        s["lines"] = join(ps)
        s["districts"] = by_district(ps)
        s["concepts"] = [{"name": n, "kept": k} for n, k in s["concepts"]]
        costs = [a["cost"] for a in s["alts"] if a["cost"] is not None]
        assert len(costs) == len(s["alts"]) - 1, s["k"]  # every alternative but no-build has a cost
        assert s["alts"][0]["kept"] and not s["alts"][1]["kept"], s["k"]  # Table 14: no-build kept, as-is rebuild eliminated everywhere
    # Table 14 counts: 8, 6, 4, 7, 6, 5 alternatives (with no-build); 9 eliminated: every as-is rebuild, two reversible lanes, one added-lanes
    assert [len(s["alts"]) for s in SPOKES] == [8, 6, 4, 7, 6, 5]
    assert sum(not a["kept"] for s in SPOKES for a in s["alts"]) == 9
    # Table 15: 3 signature bridges kept (65, 70 Downtown, 70 West), 11 other ideas eliminated
    assert [c["name"] for s in SPOKES for c in s["concepts"] if c["kept"]] == ["Signature bridge"] * 3
    assert sum(not c["kept"] for s in SPOKES for c in s["concepts"]) == 11
    context = {k: {"lines": join(pieces[k]), "districts": by_district(pieces[k])} for k in ("north", "i65se")}
    # other plans: pick the pieces of interstate each one covers
    extra = {"i65se": [], "gateway": [], "i465": []}
    for line in fw["I-65"]:
        for a, b in zip(line, line[1:]):
            lon, lat = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if lon > -86.16 and cross["65se"][1] < lat <= FLETCHER: extra["i65se"].append([a, b])
            if lon > -86.16 and PROSPECT <= lat <= WASH_65: extra["gateway"].append([a, b])
    for line in fw["I-465"]:
        for a, b in zip(line, line[1:]):
            lon, lat = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if lat < 39.71 and US31_W <= lon <= I65_465: extra["i465"].append([a, b])     # Section A/B
            if lat < I70W_S and lon <= MANN and lon > -86.30: extra["i465"].append([a, b])  # Section C
    for p in PLANS:
        if p["k"] in extra:
            p["lines"], p["districts"] = join(extra[p["k"]]), by_district(extra[p["k"]])
        else:
            p["point"] = RAYMOND
            p["districts"] = [{"n": next(x["n"] for x in districts if in_polys(RAYMOND, x["polys"])), "share": 1}]
    out = {"src": SRC, "plans": PLANS, "spokes": SPOKES, "context": context, "comments": COMMENTS, "commentsTotal": COMMENTS_TOTAL,
           "allHeard": ALL_HEARD, "revenue": REVENUE}
    (HERE / "propel.json").write_text(json.dumps(out, separators=(",", ":")))
    for s in SPOKES:
        print(s["k"], s["districts"], round(sum(ll_dist(a, b) for l in s["lines"] for a, b in zip(l, l[1:])), 1), "mi")
    for k, v in context.items(): print(k, v["districts"])
    for p in PLANS: print("plan", p["k"], p["districts"])
    print("crossings", cross)


if __name__ == "__main__":
    main()
