"""Build the data for /public-works (streets and public works) from public city map services.

  python3 _src/public-works-data/build.py            # uses cached downloads in raw/ if present
  python3 _src/public-works-data/build.py --fresh    # downloads again

Sources (public ArcGIS REST services and the city's road-closure feed, no key):
- Pavement: the year each street segment was last paved (DPW), OpenData_Transportation layer 18.
- Street repair requests to the Mayor's Action Center (311), "Streets and Alley Repair", August 2022 on.
- Road projects: the feed behind roadclosures.indy.gov (dotMaps). The page loads it live through /api/road-projects;
  this script saves a copy as a fallback and looks up each project's status in DPW's capital project tracker.

Council district outlines and councilors come from the election map (turnout-data/city/data.json).
Writes data.json (citywide and district totals), p/<n>.json (each district's street segments and requests, for the
map and the address lookup) and projects.json (the fallback copy of road projects, with tracker status).
"""
import json, re, sys, time, statistics, urllib.parse, urllib.request, datetime as dt
from zoneinfo import ZoneInfo
from collections import defaultdict, Counter
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "raw"
FRESH = "--fresh" in sys.argv
TZ = ZoneInfo("America/Indiana/Indianapolis")
GIS = "https://gis.indy.gov/server/rest/services"
PAVE = GIS + "/OpenData/OpenData_Transportation/MapServer/18"
REQ = GIS + "/OpenData/ODP_RIMACServiceRequests/MapServer/0"
CIP = "https://xmaps.indy.gov/arcgis/rest/services/InforPS/InforPS/MapServer"
DOTMAPS = "https://indianapolis-public.dotmapsapp.com/publicapi/temporal_entity/project/"
UA = {"User-Agent": "indy-ai-docs build"}


def fetch_json(url, timeout=120):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                d = json.load(r)
            if isinstance(d, dict) and "error" in d:
                raise RuntimeError(d["error"])
            return d
        except Exception as e:
            if attempt == 3:
                raise
            print("  retry:", e)
            time.sleep(3 * (attempt + 1))


def query(url, params):
    return fetch_json(url + "/query?" + urllib.parse.urlencode({**params, "f": "json"}))


def cached(name, fetch):
    path = RAW / name
    if path.exists() and not FRESH:
        return json.loads(path.read_text())
    data = fetch()
    RAW.mkdir(exist_ok=True)
    path.write_text(json.dumps(data))
    return data


def paged(url, where, fields, geometry=False, size=1000, extra=None):
    rows, off = [], 0
    while True:
        d = query(url, {"where": where, "outFields": fields, "returnGeometry": str(geometry).lower(), "outSR": 4326,
                        "orderByFields": "OBJECTID", "resultOffset": off, "resultRecordCount": size, **(extra or {})})
        rows += d["features"]
        if len(rows) % 20000 < size:
            print(f"  {len(rows):,}")
        if len(d["features"]) < size and not d.get("exceededTransferLimit"):
            return rows
        off += len(d["features"])


def count(url, where="1=1"):
    return query(url, {"where": where, "returnCountOnly": "true"})["count"]


# ---------- geometry ----------
def in_ring(pt, r):
    c, j = False, len(r) - 1
    for i in range(len(r)):
        (xi, yi), (xj, yj) = r[i], r[j]
        if (yi > pt[1]) != (yj > pt[1]) and pt[0] < (xj - xi) * (pt[1] - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def district_of(pt, dist_polys, boxes):
    """pt is [lon, lat]. Returns the council district number or None."""
    for n, polys in dist_polys.items():
        x0, y0, x1, y1 = boxes[n]
        if x0 <= pt[0] <= x1 and y0 <= pt[1] <= y1 and any(in_ring(pt, p[0]) and not any(in_ring(pt, h) for h in p[1:]) for p in polys):
            return n
    return None


def simplify(path, tol=0.00006):
    keep = [path[0]]
    for c in path[1:-1]:
        if abs(c[0] - keep[-1][0]) + abs(c[1] - keep[-1][1]) > tol:
            keep.append(c)
    keep.append(path[-1])
    return [[round(x, 5), round(y, 5)] for x, y in keep]


def main():
    city = json.loads((HERE.parent / "turnout-data" / "city" / "data.json").read_text())
    dist_polys = {x["n"]: x["polys"] for x in city["districts"]}
    boxes = {n: (min(c[0] for p in ps for c in p[0]), min(c[1] for p in ps for c in p[0]), max(c[0] for p in ps for c in p[0]), max(c[1] for p in ps for c in p[0]))
             for n, ps in dist_polys.items()}
    today = dt.datetime.now(TZ).date()

    # ---------- pavement: year last paved, per street segment ----------
    pave = cached("pavement.json", lambda: [{"y": f["attributes"]["YEAR"], "ft": f["attributes"]["SHAPE.STLength()"],
                                              "p": [simplify(p) for p in (f.get("geometry") or {}).get("paths", [])]}
                                             for f in paged(PAVE, "1=1", "OBJECTID,YEAR,SHAPE.STLength()", True, 1000, {"maxAllowableOffset": 0.00003})])
    n_server = count(PAVE)
    assert len(pave) == n_server, f"downloaded {len(pave)} pavement segments, server has {n_server} (run with --fresh)"
    seg_by_d, miles_d, miles_city = defaultdict(list), defaultdict(float), 0.0
    paved = defaultdict(lambda: defaultdict(float))  # district -> year -> miles
    outside = 0
    for s in pave:
        if not s["p"] or not s["p"][0]:
            continue
        path = max(s["p"], key=len)
        mid = path[len(path) // 2]
        n = district_of(mid, dist_polys, boxes)
        mi = (s["ft"] or 0) / 5280
        y = s["y"]
        yy = int(y) if (y or "").isdigit() else None
        if n is None:
            outside += 1
            continue
        miles_d[n] += mi
        miles_city += mi
        paved[n][yy] += mi
        seg_by_d[n].append([yy or 0, round(s["ft"] or 0), s["p"]])
    print(f"pavement: {len(pave):,} segments; {miles_city:,.0f} pavement miles inside council districts; {outside:,} segments outside them (most beyond the county line)")
    years_all = sorted({k for d in paved.values() for k in d if k})

    # ---------- street repair requests (311) ----------
    REQ_WHERE = "SERVICENAME='Streets and Alley Repair'"
    reqs = cached("requests2.json", lambda: [f["attributes"] for f in paged(REQ, REQ_WHERE, "OBJECTID,SERVICEREQUESTID,ACTIVITY,COUNCILDISTRICT,REQUESTEDDATETIME,CLOSEDDATETIME,STATUS,LAT,LONG_", False, 2000)])
    n_server = count(REQ, REQ_WHERE)
    assert abs(len(reqs) - n_server) <= 50, f"downloaded {len(reqs)} requests, server has {n_server} (run with --fresh)"
    # The city's open data has request and close dates only for recent requests (2026 on); older records keep their
    # status and location but no dates. The year is the first two digits of the request number (e.g. 25-00135144).
    def ryear(r):
        m = re.match(r"^(\d{2})-", r["SERVICEREQUESTID"] or "")
        y = 2000 + int(m.group(1)) if m else None
        return y if y and 2015 <= y <= today.year else None
    reqs = [r for r in reqs if ryear(r)]
    undated = sum(1 for r in reqs if not r["REQUESTEDDATETIME"])
    ACT = [a for a, _ in Counter(r["ACTIVITY"] or "Other" for r in reqs).most_common()]
    day = lambda v: dt.datetime.fromtimestamp(v / 1000, TZ).date()
    dated = [r for r in reqs if r["REQUESTEDDATETIME"]]
    first = min(day(r["REQUESTEDDATETIME"]) for r in dated)
    last = max(day(r["REQUESTEDDATETIME"]) for r in dated)
    TIMED = today.year  # close times are only reported for requests made this year
    assert sum(1 for r in dated if ryear(r) == TIMED) > 0.9 * sum(1 for r in reqs if ryear(r) == TIMED), "most of this year's requests should carry dates"

    def blank():
        return {"n": 0, "closed": 0, "open": 0, "days": [], "within7": 0, "within30": 0, "chuck": 0}
    by_y, by_dy = defaultdict(blank), defaultdict(lambda: defaultdict(blank))
    pts = defaultdict(list)
    for r in reqs:
        y = ryear(r)
        is_open = (r["STATUS"] or "").lower() != "closed"
        n = r["COUNCILDISTRICT"] if isinstance(r["COUNCILDISTRICT"], int) and 1 <= r["COUNCILDISTRICT"] <= 25 else None
        rq = day(r["REQUESTEDDATETIME"]) if r["REQUESTEDDATETIME"] else None
        cl = day(r["CLOSEDDATETIME"]) if r["CLOSEDDATETIME"] else None
        dd = (cl - rq).days if (rq and cl and not is_open and y == TIMED) else None
        for t in [by_y[y]] + ([by_dy[n][y]] if n else []):
            t["n"] += 1
            t["chuck"] += (r["ACTIVITY"] or "").endswith("Chuckhole")
            if is_open:
                t["open"] += 1
            else:
                t["closed"] += 1
                if dd is not None:
                    t["days"].append(dd)
                    t["within7"] += dd <= 7
                    t["within30"] += dd <= 30
        if n and r["LAT"] and r["LONG_"]:
            # [lat, lon, year requested, days to close (-1 still open, -2 closed but no dates), activity, days since Jan 1 of the year (-1 unknown)]
            pts[n].append([round(r["LAT"], 5), round(r["LONG_"], 5), y, -1 if is_open else (dd if dd is not None else -2), ACT.index(r["ACTIVITY"] or "Other"),
                           (rq - dt.date(rq.year, 1, 1)).days if rq else -1])

    def summ(t):
        d = sorted(t["days"])
        return {"n": t["n"], "open": t["open"], "closed": t["closed"], "chuck": t["chuck"], "timed": len(d),
                "median": statistics.median(d) if d else None, "p90": d[int(0.9 * (len(d) - 1))] if d else None,
                "within7": t["within7"], "within30": t["within30"]}
    print(f"requests: {len(reqs):,} street and alley repair requests; {undated:,} without dates (all before {TIMED}); "
          f"{sum(1 for r in reqs if (r['STATUS'] or '').lower() != 'closed'):,} open; close times for {TIMED}: {len(by_y[TIMED]['days']):,}")

    # ---------- road projects: fallback copy + status in DPW's tracker ----------
    def dot():
        rows, url = [], DOTMAPS
        while url:
            d = fetch_json(url)
            rows += d["results"]
            url = d.get("next")
        return rows
    projects_raw = dot()
    nums = set()
    projects = []
    for r in projects_raw:
        a = r.get("attrs") or {}
        name = (a.get("name") or "").strip()
        m = re.match(r"^\s*([A-Z]{2}-\d{2}-\d{3}[A-Z]?)", name)
        no = m.group(1) if m else None
        if no:
            nums.add(no)
        projects.append(slim_project(r, no))
    tracker = {}
    def tr_fetch():
        out = {}
        ns = sorted(nums)
        for i in range(0, len(ns), 80):
            chunk = ",".join("'" + x + "'" for x in ns[i:i + 80])
            for layer in (20, 21, 22):
                for f in query(f"{CIP}/{layer}", {"where": f"PPNUMBER IN ({chunk})", "outFields": "PPNUMBER,PPNAME,PPSTATUS,PCNSTART,PCNFINISH,EACSTART,EACFINISH", "returnGeometry": "false"})["features"]:
                    a = f["attributes"]
                    out.setdefault(a["PPNUMBER"], a)
        return out
    ymd = lambda v: dt.datetime.fromtimestamp(v / 1000, dt.timezone.utc).date().isoformat() if isinstance(v, (int, float)) else None
    for k, a in cached("tracker.json", tr_fetch).items():
        tracker[k] = {"status": (a["PPSTATUS"] or "").strip() or None, "finished": ymd(a["EACFINISH"]), "planFinish": ymd(a["PCNFINISH"]), "started": ymd(a["EACSTART"])}
    for p in projects:
        p["district"] = district_of(p["c"], dist_polys, boxes) if p["c"] else None
    print(f"road projects: {len(projects)} in the feed; {len(nums)} carry a DPW project number, {len(tracker)} found in the tracker")

    # ---------- write ----------
    out = {
        "built": today.isoformat(), "undated": undated, "reqFirst": first.isoformat(), "reqLast": last.isoformat(), "activities": ACT,
        "pave": {"miles": round(miles_city, 1), "years": years_all,
                 "city": {str(y or "unknown"): round(sum(paved[n][y] for n in paved), 1) for y in years_all + [None]}},
        "req": {"years": {str(y): summ(t) for y, t in sorted(by_y.items())}, "timedYear": TIMED},
        "districts": [{"n": x["n"], "member": x["member"], "polys": x["polys"], "miles": round(miles_d[x["n"]], 1),
                       "paved": {str(y or "unknown"): round(v, 2) for y, v in sorted(paved[x["n"]].items(), key=lambda kv: kv[0] or 0)},
                       "req": {str(y): summ(t) for y, t in sorted(by_dy[x["n"]].items())}} for x in city["districts"]],
        "freeways": city["freeways"],
        "tracker": tracker,
    }
    (HERE / "data.json").write_text(json.dumps(out, separators=(",", ":")))
    (HERE / "p").mkdir(exist_ok=True)
    for n in range(1, 26):
        (HERE / "p" / f"{n}.json").write_text(json.dumps({"n": n, "segs": seg_by_d[n], "req": pts[n]}, separators=(",", ":")))
    (HERE / "projects.json").write_text(json.dumps({"fetched": dt.datetime.now(TZ).isoformat(timespec="minutes"), "projects": projects}, separators=(",", ":")))
    sizes = sorted((len((HERE / "p" / f"{n}.json").read_bytes()) // 1024, n) for n in range(1, 26))
    print(f"data.json {len(json.dumps(out)) // 1024} KB; district files {sizes[0][0]}-{sizes[-1][0]} KB; projects.json {len((HERE / 'projects.json').read_bytes()) // 1024} KB")


def slim_project(r, no):
    """The fields the page shows. The feed's contact emails are left out on purpose. Same shape as /api/road-projects."""
    a = r.get("attrs") or {}
    shape, center = r.get("shape") or {}, r.get("center") or {}
    def line(g):
        if g.get("type") == "LineString":
            return [[[round(x, 5), round(y, 5)] for x, y in g["coordinates"]]]
        if g.get("type") == "MultiLineString":
            return [[[round(x, 5), round(y, 5)] for x, y in part] for part in g["coordinates"]]
        return []
    c = center.get("coordinates")
    return {"id": r.get("id"), "name": re.sub(r"\s+", " ", a.get("project_name") or a.get("name") or "").strip(), "full": (a.get("name") or "").strip(), "no": no,
            "from": a.get("from") or "", "to": a.get("to") or "", "agency": a.get("agency") or "", "start": (r.get("start") or "")[:10], "end": (r.get("end") or "")[:10],
            "cs": a.get("construction_start") or "", "ce": a.get("construction_end") or "", "c": [round(c[0], 5), round(c[1], 5)] if c else None, "l": line(shape)}


if __name__ == "__main__":
    main()
