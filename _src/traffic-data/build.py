"""Build the data for /traffic-safety from two public map services.

  python3 _src/traffic-data/build.py            # uses cached downloads in raw/ if present
  python3 _src/traffic-data/build.py --fresh    # downloads again

Sources (both public ArcGIS REST services, no key):
- City of Indianapolis DPW Vision Zero crash layer (every IMPD-reported crash since 2016):
  https://gis.indy.gov/server/rest/services/DPW/DPW_VisionZero/MapServer/0
- Indianapolis MPO High Injury Network, 2026 Safety Action Plan update:
  https://services5.arcgis.com/qVN2o0aio8BMbwcJ/arcgis/rest/services/High_Injury_Network_2026/FeatureServer/0

Council district outlines, councilors and freeway lines are reused from the election map (turnout-data/city/data.json).

Writes data.json (citywide and district totals, every fatal crash, the High Injury Network) and d/<n>.json
(every crash in a district since 2023, for the map). The script checks its totals against the city's own
server-side counts and stops if anything disagrees.
"""
import json, sys, time, urllib.parse, urllib.request, datetime as dt
from zoneinfo import ZoneInfo
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "raw"
CRASH = "https://gis.indy.gov/server/rest/services/DPW/DPW_VisionZero/MapServer/0"
HIN = "https://services5.arcgis.com/qVN2o0aio8BMbwcJ/arcgis/rest/services/High_Injury_Network_2026/FeatureServer/0"
FIELDS = ["OBJECTID", "CrashDate", "Year", "Latitude", "Longitude", "Fatalities", "Injuries", "Pedestrians", "Bicycle",
          "CrashType", "Severity", "HitandRun", "MannerofCollision", "RoadwayClass", "geo_council_int"]
MAP_FROM = 2023  # the map's point files hold every crash from this year on
FRESH = "--fresh" in sys.argv


def get(url, params):
    q = url + "/query?" + urllib.parse.urlencode({**params, "f": "json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(q, headers={"User-Agent": "indy-ai-docs build"}), timeout=90) as r:
                d = json.load(r)
            if "error" in d:
                raise RuntimeError(d["error"])
            return d
        except Exception as e:
            if attempt == 3:
                raise
            print("  retry:", e)
            time.sleep(3 * (attempt + 1))


def fetch_crashes():
    path = RAW / "crashes.json"
    if path.exists() and not FRESH:
        return json.loads(path.read_text())
    rows, off = [], 0
    while True:
        d = get(CRASH, {"where": "1=1", "outFields": ",".join(FIELDS), "returnGeometry": "false",
                        "orderByFields": "OBJECTID", "resultOffset": off, "resultRecordCount": 4000})
        batch = [f["attributes"] for f in d["features"]]
        rows += batch
        print(f"  crashes {len(rows):,}")
        if len(batch) < 4000:
            break
        off += 4000
    RAW.mkdir(exist_ok=True)
    path.write_text(json.dumps({"fetched": dt.date.today().isoformat(), "rows": rows}))
    return json.loads(path.read_text())


def fetch_hin():
    path = RAW / "hin.json"
    if path.exists() and not FRESH:
        return json.loads(path.read_text())
    d = get(HIN, {"where": "1=1", "outFields": "*", "returnGeometry": "true", "outSR": 4326})
    RAW.mkdir(exist_ok=True)
    path.write_text(json.dumps({"fetched": dt.date.today().isoformat(), "features": d["features"]}))
    return json.loads(path.read_text())


def server_stats(by=None, where="1=1"):
    """The city server's own counts, to check our sums against."""
    stats = [{"statisticType": "count", "onStatisticField": "OBJECTID", "outStatisticFieldName": "n"},
             {"statisticType": "sum", "onStatisticField": "Fatalities", "outStatisticFieldName": "f"},
             {"statisticType": "sum", "onStatisticField": "Injuries", "outStatisticFieldName": "i"}]
    p = {"where": where, "outStatistics": json.dumps(stats)}
    if by:
        p["groupByFieldsForStatistics"] = by
    return [f["attributes"] for f in get(CRASH, p)["features"]]


# ---------- geometry ----------
def in_ring(pt, r):
    c = False
    j = len(r) - 1
    for i in range(len(r)):
        (xi, yi), (xj, yj) = r[i], r[j]
        if (yi > pt[1]) != (yj > pt[1]) and pt[0] < (xj - xi) * (pt[1] - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def in_polys(pt, polys):
    return any(in_ring(pt, p[0]) and not any(in_ring(pt, h) for h in p[1:]) for p in polys)


def miles(a, b):
    import math
    lat = math.radians((a[1] + b[1]) / 2)
    return math.hypot((b[0] - a[0]) * 69.172 * math.cos(lat), (b[1] - a[1]) * 69.0)


def street(name):
    """KEYSTONE AV -> Keystone Ave, 30TH ST -> 30th St."""
    import re
    w = re.sub(r"\b(\d+)(St|Nd|Rd|Th)\b", lambda m: m.group(1) + m.group(2).lower(), name.strip().title())
    return re.sub(r"\bAv\b", "Ave", w)


def main():
    crashes = fetch_crashes()
    hin = fetch_hin()
    rows = crashes["rows"]
    city = json.loads((HERE.parent / "turnout-data" / "city" / "data.json").read_text())

    # ---------- check the download against the server's own totals ----------
    by_year = {a["Year"]: a for a in server_stats("Year")}
    total = server_stats()[0]
    assert total["n"] == len(rows), f"downloaded {len(rows)} crashes, server says {total['n']} (run with --fresh)"
    assert total["f"] == sum(r["Fatalities"] or 0 for r in rows), "deaths don't match the server"
    assert total["i"] == sum(r["Injuries"] or 0 for r in rows), "injuries don't match the server"

    def day(r):
        return dt.datetime.fromtimestamp(r["CrashDate"] / 1000, ZoneInfo("America/Indiana/Indianapolis")).date()  # stored in UTC

    last = max(day(r) for r in rows)
    first = min(day(r) for r in rows)
    years = sorted({r["Year"] for r in rows})
    cutoff = (last.month, last.day)  # year-to-date comparisons run through the same month and day

    # ---------- per-year and per-district totals ----------
    def blank():
        return {"crashes": 0, "fatal": 0, "deaths": 0, "injuryCrashes": 0, "injuries": 0, "ped": 0, "pedFatal": 0,
                "pedDeaths": 0, "bike": 0, "bikeFatal": 0, "bikeDeaths": 0, "hitRun": 0, "ytdDeaths": 0, "ytdFatal": 0}

    cityY = defaultdict(blank)
    distY = defaultdict(lambda: defaultdict(blank))
    fatal_pts, fatal_ids, dpts = [], [], defaultdict(list)
    MAN = sorted({r["MannerofCollision"] or "Unknown" for r in rows})
    ROAD = sorted({r["RoadwayClass"] or "Unknown" for r in rows})
    TYPE = {"Vehicle": "V", "Pedestrian": "P", "Bicycle": "B", "Other": "O"}
    SEV = {"None": 0, "Injury": 1, "Fatal": 2}
    for r in rows:
        y, n, d = r["Year"], r["geo_council_int"], day(r)
        assert 1 <= (n or 0) <= 25, f"crash {r['OBJECTID']} has no council district"
        assert d.year == y, f"crash {r['OBJECTID']} dated {d} filed under {y}"
        f, inj = r["Fatalities"] or 0, r["Injuries"] or 0
        ped, bike = r["CrashType"] == "Pedestrian", r["CrashType"] == "Bicycle"
        ytd = (d.month, d.day) <= cutoff
        for t in (cityY[y], distY[n][y]):
            t["crashes"] += 1
            t["fatal"] += f > 0
            t["deaths"] += f
            t["injuryCrashes"] += r["Severity"] == "Injury"
            t["injuries"] += inj
            t["ped"] += ped
            t["pedFatal"] += ped and f > 0
            t["pedDeaths"] += f if ped else 0
            t["bike"] += bike
            t["bikeFatal"] += bike and f > 0
            t["bikeDeaths"] += f if bike else 0
            t["hitRun"] += r["HitandRun"] == "Yes"
            t["ytdDeaths"] += f if ytd else 0
            t["ytdFatal"] += (f > 0) if ytd else 0
        lat, lon = round(r["Latitude"], 5), round(r["Longitude"], 5)
        days = (d - first).days
        typ = TYPE.get(r["CrashType"], "O")
        if f > 0:
            fatal_ids.append(r["OBJECTID"])
            fatal_pts.append([lat, lon, days, f, typ, MAN.index(r["MannerofCollision"] or "Unknown"),
                              ROAD.index(r["RoadwayClass"] or "Unknown"), 1 if r["HitandRun"] == "Yes" else 0, n,
                              dt.datetime.fromtimestamp(r["CrashDate"] / 1000, ZoneInfo("America/Indiana/Indianapolis")).hour])
        if y >= MAP_FROM:
            # [lat, lon, days since first, severity 0/1/2, type, manner, hit-and-run, deaths, injuries]
            dpts[n].append([lat, lon, days, SEV.get(r["Severity"], 0), typ, MAN.index(r["MannerofCollision"] or "Unknown"),
                            1 if r["HitandRun"] == "Yes" else 0, f, inj])

    for y in years:
        s, c = by_year[y], cityY[y]
        assert (s["n"], s["f"], s["i"]) == (c["crashes"], c["deaths"], c["injuries"]), f"{y} totals differ from the server"
        assert sum(distY[n][y]["crashes"] for n in range(1, 26)) == c["crashes"]
    sev = {(a["Year"], a["Severity"]): a["n"] for a in get(CRASH, {"where": "1=1", "groupByFieldsForStatistics": "Year,Severity",
           "outStatistics": json.dumps([{"statisticType": "count", "onStatisticField": "OBJECTID", "outStatisticFieldName": "n"}])})["features"]
           for a in [a["attributes"]]}
    for y in years:
        assert sev.get((y, "Fatal"), 0) == cityY[y]["fatal"], f"{y}: fatal crashes by Severity ({sev.get((y, 'Fatal'))}) != crashes with a death ({cityY[y]['fatal']})"

    # ---------- High Injury Network ----------
    dist_polys = {x["n"]: x["polys"] for x in city["districts"]}
    segs = []
    for f in hin["features"]:
        a = f["attributes"]
        if a["County"] != "Marion":
            continue
        paths = [[[round(x, 5), round(y, 5)] for x, y in p] for p in f["geometry"]["paths"]]
        pts = [c for p in paths for c in p]
        length = sum(miles(p[i], p[i + 1]) for p in paths for i in range(len(p) - 1))
        # council districts the segment runs through, by share of its points
        cnt = defaultdict(int)
        for c in pts:
            for n, polys in dist_polys.items():
                if in_polys(c, polys):
                    cnt[n] += 1
                    break
        # keep a district only if a real share of the stretch runs through it, not just a corner at an intersection
        tot = sum(cnt.values())
        ds = [n for n in sorted(cnt, key=lambda n: -cnt[n]) if cnt[n] / tot >= 0.2] if tot else []
        assert a["Crash_Scor"] == 3 * a["Fatal_Cras"] + a["SSI_Crashe"], f"segment {a['SegmentID']}: score isn't 3 x fatal + serious"
        segs.append({
            "id": a["SegmentID"], "name": street(a["ROUTE_NAME"]), "mi": round(a["SUM_Segmen"], 2),
            "community": a["Community"].strip(), "fatal": a["Fatal_Cras"], "serious": a["SSI_Crashe"], "score": a["Crash_Scor"],
            "perMi": round(a["KSI_per_Mi"], 2), "pct": a["KSI_per__2"].strip(),
            "people": {"vehK": a["Vehicle_Fa"], "vehS": a["Vehicle"], "pedK": a["Pedestriam"], "pedS": a["Pedestrian"], "bikeK": a["Cyclist_Fa"], "bikeS": a["Cyclist_In"]},
            "trend": a["Crash_Tren"].strip(), "trendWord": a["Crash_Tr_1"].strip(), "vru": a["VRU_Crashe"], "vruNote": a["Percent_VR"].strip(),
            "movement": a["Crash_Move"].strip(), "was2022": a["HIN2022_Ov"].strip() == "Yes", "districts": ds, "paths": paths,
        })
        assert abs(length - a["SUM_Segmen"]) / a["SUM_Segmen"] < 0.08, f"segment {a['SegmentID']} length {length:.2f} vs {a['SUM_Segmen']:.2f}"
    segs.sort(key=lambda s: -s["perMi"])
    for i, s in enumerate(segs):
        s["rank"] = i + 1
    assert len(segs) == 166, f"expected 166 Marion County segments, got {len(segs)}"

    out = {
        "updated": crashes["fetched"], "first": first.isoformat(), "last": last.isoformat(), "years": years,
        "ytdThrough": last.strftime("%B %-d"), "manners": MAN, "roads": ROAD,
        "city": {y: cityY[y] for y in years},
        "districts": [{"n": x["n"], "member": x["member"], "polys": x["polys"], "years": {y: distY[x["n"]][y] for y in years}} for x in city["districts"]],
        "freeways": city["freeways"],
        "fatal": fatal_pts,
        "hin": segs,
        "hinFetched": hin["fetched"],
    }
    (HERE / "data.json").write_text(json.dumps(out, separators=(",", ":")))
    (HERE / "d").mkdir(exist_ok=True)
    for n in range(1, 26):
        (HERE / "d" / f"{n}.json").write_text(json.dumps({"n": n, "pts": dpts[n]}, separators=(",", ":")))
    print(f"{len(rows):,} crashes {first} to {last}; {len(fatal_pts)} fatal crashes; {len(segs)} HIN segments;",
          f"data.json {len(json.dumps(out, separators=(',', ':'))) // 1024} KB")
    meta = light_and_weather(rows, day)
    meta["fatal"] = [meta["crash"][i] for i in fatal_ids]  # lines up with out["fatal"]
    walking(out, meta)
    decisions(out)
    studies(out)
    plan()


# ======================= Daylight and weather at each crash =======================
TZ = ZoneInfo("America/Indiana/Indianapolis")
# Hourly weather for downtown Indianapolis from Open-Meteo's historical archive (ERA5 reanalysis, about a 10 km grid).
WEATHER = ("https://archive-api.open-meteo.com/v1/archive?latitude=39.7684&longitude=-86.1581&start_date=2016-01-01&end_date={end}"
           "&hourly=temperature_2m,precipitation,snowfall&timezone=America%2FIndiana%2FIndianapolis")


def sun_alt(t, lat, lon):
    """Sun's height above the horizon in degrees at UTC time t (NOAA solar position equations, good to about 0.1 degree)."""
    import math
    r = math.radians
    jd = t.timestamp() / 86400 + 2440587.5
    T = (jd - 2451545) / 36525
    L0 = (280.46646 + T * (36000.76983 + 0.0003032 * T)) % 360
    M = 357.52911 + T * (35999.05029 - 0.0001537 * T)
    e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T)
    C = (1.914602 - T * (0.004817 + 0.000014 * T)) * math.sin(r(M)) + (0.019993 - 0.000101 * T) * math.sin(r(2 * M)) + 0.000289 * math.sin(r(3 * M))
    om = 125.04 - 1934.136 * T
    lam = L0 + C - 0.00569 - 0.00478 * math.sin(r(om))
    eps = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60 + 0.00256 * math.cos(r(om))
    dec = math.degrees(math.asin(math.sin(r(eps)) * math.sin(r(lam))))
    y = math.tan(r(eps / 2)) ** 2
    eq = 4 * math.degrees(y * math.sin(2 * r(L0)) - 2 * e * math.sin(r(M)) + 4 * e * y * math.sin(r(M)) * math.cos(2 * r(L0))
                          - 0.5 * y * y * math.sin(4 * r(L0)) - 1.25 * e * e * math.sin(2 * r(M)))
    tst = (t.hour * 60 + t.minute + t.second / 60 + eq + 4 * lon) % 1440
    ha = tst / 4 - 180
    cz = math.sin(r(lat)) * math.sin(r(dec)) + math.cos(r(lat)) * math.cos(r(dec)) * math.cos(r(ha))
    return 90 - math.degrees(math.acos(max(-1, min(1, cz))))


def light_of(alt):
    """0 daylight, 1 twilight (sun up to 6 degrees below the horizon), 2 dark."""
    return 0 if alt > -0.833 else 1 if alt > -6 else 2


def sunset_min(d):
    """Minutes after local midnight when the sun sets downtown on date d."""
    t0 = dt.datetime(d.year, d.month, d.day, 15, 0, tzinfo=TZ)
    lo, hi = 0, 7 * 60  # bisect between 3 p.m. and 10 p.m.
    for _ in range(12):
        mid = (lo + hi) / 2
        if sun_alt((t0 + dt.timedelta(minutes=mid)).astimezone(dt.timezone.utc), 39.7684, -86.1581) > -0.833:
            lo = mid
        else:
            hi = mid
    return round(15 * 60 + lo)


def light_and_weather(rows, day):
    """For every crash: daylight, twilight or dark at its time and place, and rain or snow that hour. Returns
    per-fatal-crash details (keyed by OBJECTID) and citywide baselines to compare against."""
    last = max(day(r) for r in rows)
    W = cached("weather_hourly.json", lambda: json.loads(urllib.request.urlopen(urllib.request.Request(
        WEATHER.format(end=last.isoformat()), headers={"User-Agent": "indy-ai-docs build"}), timeout=180).read()))["hourly"]
    assert W["time"][0] == "2016-01-01T00:00" and W["time"][-1] >= last.isoformat() + "T23:00", "weather download doesn't cover the crash dates (run with --fresh)"
    idx = {}
    for i, t in enumerate(W["time"]):
        idx.setdefault(t, i)
    wx_of = lambda i: 2 if (W["snowfall"][i] or 0) > 0 else 1 if (W["precipitation"][i] or 0) >= 0.1 else 0
    hours = [0, 0, 0]
    for i in range(len(W["time"])):
        hours[wx_of(i)] += 1
    base = {k: [0, 0, 0] for k in ("lightAll", "wxAll", "lightPed", "wxPed", "lightOther", "wxOther")}
    meta, ss = {}, {}
    for r in rows:
        t = dt.datetime.fromtimestamp(r["CrashDate"] / 1000, dt.timezone.utc)
        lt = t.astimezone(TZ)
        i = idx[lt.strftime("%Y-%m-%dT%H:00")]
        lg, wx = light_of(sun_alt(t, r["Latitude"], r["Longitude"])), wx_of(i)
        base["lightAll"][lg] += 1
        base["wxAll"][wx] += 1
        if (r["Fatalities"] or 0) > 0:
            k = "Ped" if r["CrashType"] == "Pedestrian" else "Other"
            base["light" + k][lg] += 1
            base["wx" + k][wx] += 1
            d = lt.date()
            if d not in ss:
                ss[d] = sunset_min(d)
            # [minute of the day, light 0/1/2, weather 0 dry / 1 rain / 2 snow, temperature F, that day's sunset in minutes]
            meta[r["OBJECTID"]] = [lt.hour * 60 + lt.minute, lg, wx, round(W["temperature_2m"][i] * 9 / 5 + 32), ss[d]]
    base["wxHours"] = hours
    print(f"daylight and weather: {sum(base['lightAll']):,} crashes; pedestrian fatal crashes in the dark {base['lightPed'][2]} of {sum(base['lightPed'])}")
    return {"crash": meta, "base": base}


# ======================= Walking and biking page (walk.json) =======================
CITY = "https://gis.indy.gov/server/rest/services"
SIDEWALKS = CITY + "/OpenData/OpenData_Transportation/MapServer/16"   # the city's mapped sidewalks (Pedestrian Network)
BUS_STOPS = CITY + "/OpenData/OpenData_Transportation/MapServer/4"
BIKEWAYS = CITY + "/OpenData/OpenData_Transportation/MapServer/20"    # existing and planned bike lanes, greenways, multi-use paths


def cached(name, fetch):
    path = RAW / name
    if path.exists() and not FRESH:
        return json.loads(path.read_text())
    data = fetch()
    RAW.mkdir(exist_ok=True)
    path.write_text(json.dumps(data))
    return data


def all_features(url, fields, geometry=True):
    rows, off = [], 0
    while True:
        d = get(url, {"where": "1=1", "outFields": fields, "returnGeometry": str(geometry).lower(), "outSR": 4326,
                      "resultOffset": off, "resultRecordCount": 1000, "orderByFields": "OBJECTID"})
        rows += d["features"]
        if len(d["features"]) < 1000:
            return rows
        off += 1000


def near_ft(a, b):
    """Feet between two [lat, lon] points (fine at city scale)."""
    import math
    return 5280 * math.hypot((b[1] - a[1]) * 69.172 * math.cos(math.radians(a[0])), (b[0] - a[0]) * 69.0)


def seg_ft(p, a, b):
    """Feet from point p to segment a-b, all [lat, lon]."""
    import math
    k = math.cos(math.radians(p[0]))
    ax, ay, bx, by, px, py = a[1] * k, a[0], b[1] * k, b[0], p[1] * k, p[0]
    dx, dy = bx - ax, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return 5280 * 69.0 * math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def walking(out, meta):
    keep = [i for i, f in enumerate(out["fatal"]) if f[4] in ("P", "B")]
    fatal = [out["fatal"][i] for i in keep]
    extra = [meta["fatal"][i] for i in keep]
    # Is there a mapped sidewalk within 100 feet of where the police report put the crash? One query per crash, cached.
    def sidewalk_counts():
        res = {}
        for i, f in enumerate(fatal):
            g = json.dumps({"x": f[1], "y": f[0], "spatialReference": {"wkid": 4326}})
            res[f"{f[0]},{f[1]}"] = get(SIDEWALKS, {"geometry": g, "geometryType": "esriGeometryPoint", "distance": 100,
                                                     "units": "esriSRUnit_Foot", "returnCountOnly": "true"})["count"]
            if i % 50 == 0:
                print(f"  sidewalk checks {i}/{len(fatal)}")
        return res
    sw = cached("sidewalk_near_deaths.json", sidewalk_counts)
    stops = cached("bus_stops.json", lambda: all_features(BUS_STOPS, "OBJECTID", True))
    stop_pts = [[f["geometry"]["y"], f["geometry"]["x"]] for f in stops]
    ways = cached("bikeways.json", lambda: all_features(BIKEWAYS, "OBJECTID,TYPE,STATUS,STREET_NAME,LENGTH_MILES,COMPLETED_DATE", True))
    assert len(stop_pts) > 2000, "bus stops missing"

    hin_lines = [[[c[1], c[0]] for c in p] for s in out["hin"] for p in s["paths"]]
    deaths = []
    for f, x in zip(fatal, extra):
        p = [f[0], f[1]]
        stop = min(near_ft(p, q) for q in stop_pts)
        on_hin = any(seg_ft(p, l[i], l[i + 1]) <= 150 for l in hin_lines for i in range(len(l) - 1))
        lanes = [w for w in ways if w["attributes"]["STATUS"] == "Existing"]
        lane = min((seg_ft(p, [c[1], c[0]], [d[1], d[0]]) for w in lanes for path in w["geometry"]["paths"] for c, d in zip(path, path[1:])), default=1e9)
        # [lat, lon, days, deaths, type, manner, road, hit-run, district, hour, sidewalk within 100 ft, ft to bus stop, on HIN, ft to bike facility,
        #  minute of day, light 0 day / 1 twilight / 2 dark, weather 0 dry / 1 rain / 2 snow, temperature F, sunset minute]
        deaths.append(f + [1 if sw[f"{f[0]},{f[1]}"] else 0, round(stop), 1 if on_hin else 0, round(min(lane, 99999))] + x)

    def simplify(path, tol=0.00008):
        keep = [path[0]]
        for c in path[1:-1]:
            if abs(c[0] - keep[-1][0]) + abs(c[1] - keep[-1][1]) > tol:
                keep.append(c)
        keep.append(path[-1])
        return [[round(x, 5), round(y, 5)] for x, y in keep]
    lanes_out = []
    for w in ways:
        a = w["attributes"]
        if a["STATUS"] != "Existing":
            continue
        lanes_out.append({"t": a["TYPE"], "n": (a["STREET_NAME"] or "").title(), "l": [simplify(p) for p in w["geometry"]["paths"]]})
    miles = defaultdict(float)
    for w in ways:
        a = w["attributes"]
        miles[(a["TYPE"], "existing" if a["STATUS"] == "Existing" else "planned")] += a["LENGTH_MILES"] or 0
    walk = {"deaths": deaths, "stops": [[round(y, 5), round(x, 5)] for y, x in stop_pts], "lanes": lanes_out,
            "miles": {f"{t}|{s}": round(m, 1) for (t, s), m in sorted(miles.items())}, "base": meta["base"]}
    (HERE / "walk.json").write_text(json.dumps(walk, separators=(",", ":")))
    ped = [d for d in deaths if d[4] == "P"]
    print(f"walk.json: {len(deaths)} pedestrian/cyclist deaths; {sum(d[10] for d in ped)} of {len(ped)} pedestrian deaths near a mapped sidewalk;",
          f"{len(walk['stops'])} bus stops; {len(lanes_out)} bikeway pieces; {len(json.dumps(walk)) // 1024} KB")


# ======================= Decisions and money page (decisions.json) =======================
TIP = "https://services5.arcgis.com/qVN2o0aio8BMbwcJ/arcgis/rest/services/TIP_Safety_Map_WFL1/FeatureServer"
STUDIES = "https://services5.arcgis.com/qVN2o0aio8BMbwcJ/arcgis/rest/services/IMPO_Intersection_Safety_Study_Locations___2026_WFL1/FeatureServer/0"
# Policy votes picked by hand from the Council records on this site (council-data/votes.json); every count is checked below.
POLICY = {
    "339-2021": "Bus-and-turn lanes",
    "175-2022": "Complete Streets policy update",
    "106-2023": "$8 million for DPW, including design for the Safe Streets for All grant application",
    "162-2023": "Lets the city set lower speed limits where greenways cross streets",
    "224-2024": "Vision Zero resolution: zero deaths and serious injuries by 2035",
    "370-2025": "World Day of Remembrance for Road Traffic Victims",
}


def decisions(out):
    import re
    cd = HERE.parent / "council-data"
    votes = json.loads((cd / "votes.json").read_text())
    P, V = votes["proposals"], votes["votes"]
    by_prop = defaultdict(list)
    for v in V:
        for k in v["proposals"]:
            by_prop[k].append(v)

    def final(k):
        vs = [v for v in by_prop[k] if v["outcome"] in ("Passed", "Failed", "Defeated")]
        assert vs, f"no final vote for {k}"
        v = vs[-1]
        return {"date": v["date"], "outcome": v["outcome"], "yes": v["counts"].get("Yes", 0), "no": v["counts"].get("No", 0)}

    policy = []
    for k, label in POLICY.items():
        p = P[k]
        policy.append({"k": k, "label": label, "title": re.sub(r"\s+", " ", p["title"]).replace("Fis cal", "Fiscal").replace("appropri ation", "appropriation"),
                       "url": p.get("documentUrl"), **final(k)})
    # Neighborhood speed-limit cuts: every ordinance reducing a speed limit with a final vote, by year passed and district named in the title
    speed = []
    for k, p in P.items():
        t = p.get("title") or ""
        if not re.search(r"speed limit", t, re.I) or not re.search(r"reduc|lower", t, re.I) or not by_prop.get(k):
            continue
        f = final(k)
        m = re.findall(r"District[s]? ([\d, and]+)\)", t)
        ds = sorted({int(x) for x in re.findall(r"\d+", m[-1])}) if m else []
        mph = re.search(r"(\d+) ?mph", t)
        speed.append({"k": k, "date": f["date"], "outcome": f["outcome"], "yes": f["yes"], "no": f["no"], "districts": ds,
                      "mph": int(mph.group(1)) if mph else None, "title": re.sub(r"\s+", " ", t)})
    speed.sort(key=lambda x: x["date"])
    assert all(s["outcome"] == "Passed" for s in speed), "a speed-limit ordinance failed; check the page text"

    # Federally funded safety projects in the regional plan, 2021-2023 (the IMPO's TIP safety map), Marion County lead agencies
    def tip():
        rows = []
        for layer in (0, 1):
            rows += [f["attributes"] for f in get(TIP + f"/{layer}", {"where": "1=1", "outFields": "*", "returnGeometry": "false"})["features"]]
        return rows
    projects = {}
    for a in cached("tip_safety.json", tip):
        if a["LEAD_AGENC"] not in ("Indianapolis DPW", "IndyGo"):
            continue
        key = a["DES_NUM"] or a["TITLE"]
        cost = int(float(a["TOTAL_TIP"])) if (a["TOTAL_TIP"] or "").strip().replace(".", "").isdigit() else None
        projects.setdefault(key, {"title": re.sub(r"\s+", " ", a["TITLE"]).strip(), "agency": a["LEAD_AGENC"], "type": (a["Proj_Type"] or a["THE_TYPE"] or "").strip(),
                                  "funding": (a["FUNDING_SO"] or "").strip(), "cost": cost, "year": a["Year"], "des": a["DES_NUM"]})
    cip = federal_projects()
    # status of each 2021-2023 plan project in the city's own project tracker, matched by name
    def norm(s):
        s = re.sub(r"\b(hsip|stbg|stp|tap|cmaq|crrsaa|ta|fy ?\d{2,4}|cn|ins|bid by state|phase|ph)\b|[^a-z0-9 ]", " ", s.lower().replace("&", " and "))
        return " ".join(w for w in s.split() if w not in ("and", "the", "of", "rd", "st", "street", "road", "intersection", "improvement", "improvements"))
    for pr in projects.values():
        n = norm(pr["title"])
        alias = TRACKER_ALIAS.get((pr["des"] or "").strip())
        hits = [c for c in cip if c["no"] == alias] or [c for c in cip if norm(c["name"]) == n] or [c for c in cip if n and (n in norm(c["name"]) or norm(c["name"]) in n)]
        pr["tracker"] = {"no": hits[0]["no"], "status": hits[0]["status"], "finished": hits[0]["finished"]} if len(hits) == 1 else None
    # DPW budget: adopted vs. actual, straight from the budget vs. actual page's data
    bva = json.loads((HERE.parent / "budget-vs-actual-data" / "data.json").read_text())["depts"]["dpw"]
    dpw = {y: {"adopted": bva["adopted"].get(y), "actual": bva.get("actual", {}).get(y)} for y in sorted(bva["adopted"])}

    # Bikeways completed by year, from the city's bikeways layer
    ways = json.loads((RAW / "bikeways.json").read_text())
    built = defaultdict(float)
    for w in ways:
        a = w["attributes"]
        if a["STATUS"] == "Existing" and a["COMPLETED_DATE"]:
            y = dt.datetime.fromtimestamp(a["COMPLETED_DATE"] / 1000, dt.timezone.utc).year if isinstance(a["COMPLETED_DATE"], (int, float)) else int(str(a["COMPLETED_DATE"])[:4])
            built[y] += a["LENGTH_MILES"] or 0
    dec = {"through": max(v["date"] for v in V), "miles": json.loads((HERE / "walk.json").read_text())["miles"], "policy": policy, "speed": speed, "projects": sorted(projects.values(), key=lambda p: (p["year"], p["title"])), "federal": cip,
           "dpw": dpw, "built": {y: round(m, 1) for y, m in sorted(built.items())},
           "undated": round(sum((w["attributes"]["LENGTH_MILES"] or 0) for w in ways if w["attributes"]["STATUS"] == "Existing" and not w["attributes"]["COMPLETED_DATE"]), 1)}
    (HERE / "decisions.json").write_text(json.dumps(dec, separators=(",", ":")))
    print(f"decisions.json: {len(policy)} policy votes; {len(speed)} speed-limit ordinances; {len(dec['projects'])} plan safety projects "
          f"({sum(1 for p in dec['projects'] if p['tracker'])} found in the city tracker); {len(cip)} federally funded projects in the tracker")


# City DPW's capital project tracker (Infor), as published on the city's map server. Every project, with its status and dates.
CIP = "https://xmaps.indy.gov/arcgis/rest/services/InforPS/InforPS/MapServer"
FED = [("HSIP", r"\bHSIP\b"), ("STBG", r"\bSTBG\b|\bSTP\b"), ("TAP", r"\bTAP\b|\bTA\b"), ("CMAQ", r"\bCMAQ\b"),
       ("CRRSAA", r"\bCRRSAA\b"), ("SS4A", r"\bSS4A\b"), ("Let by INDOT", r"(?<!non-)(?<!non )bid by state")]
# plan projects whose names differ from the tracker's, matched by hand
TRACKER_ALIAS = {"1700931": "PA-24-001"}  # White River & 10th Street Connection = "White River Trail -10th Street connection TAP FY2022"


def federal_projects():
    """DPW projects whose names carry a federal program (HSIP, STBG/STP, TAP, CMAQ, CRRSAA, SS4A) or say they were let
    by the state, which is how federal-aid local projects are bid. Their names are how the city labels funding."""
    import re
    where = " OR ".join("UPPER(PPNAME) LIKE '%" + w + "%'" for w in ("HSIP", "STBG", " STP ", " STP", " TAP ", " TAP", " TA ", "CMAQ", "CRRSAA", "SS4A", "BID BY STATE"))
    def fetch():
        rows = []
        for layer in (20, 21, 22):  # lines, points, areas: a project can be drawn in more than one
            off = 0
            while True:
                d = get(f"{CIP}/{layer}", {"where": where, "outFields": "PPNUMBER,PPNAME,PPSTATUS,PCNSTART,PCNFINISH,EACSTART,EACFINISH",
                                           "returnGeometry": "true", "outSR": 4326, "resultOffset": off, "resultRecordCount": 1000, "orderByFields": "OBJECTID"})
                for f in d["features"]:
                    g = f.get("geometry") or {}
                    pts = [c for part in (g.get("paths") or g.get("rings") or []) for c in part] or ([[g["x"], g["y"]]] if "x" in g else [])
                    rows.append({**f["attributes"], "pt": [round(sum(c[1] for c in pts) / len(pts), 5), round(sum(c[0] for c in pts) / len(pts), 5)] if pts else None})
                if len(d["features"]) < 1000:
                    break
                off += 1000
        return rows
    ymd = lambda v: dt.datetime.fromtimestamp(v / 1000, dt.timezone.utc).date().isoformat() if isinstance(v, (int, float)) else None
    by = {}
    for a in cached("cip_federal.json", fetch):
        k = a["PPNUMBER"]
        if k in by:
            if a["pt"] and not by[k]["pt"]:
                by[k]["pt"] = a["pt"]
            continue
        name = re.sub(r"\s+", " ", a["PPNAME"]).strip()
        progs = [p for p, rx in FED if re.search(rx, name, re.I)]
        if not progs:
            continue
        fy = re.search(r"FY ?(20\d\d)", name) or re.search(r"\(HSIP (20\d\d)\)", name)
        short = re.sub(r"\s*\(?(?:CN[/ ,]*)?(?:INS)?\s*(?:STBG|STP|HSIP|TAP|TA|CMAQ|CRRSAA|SS4A)(?:[/ ,]+(?:STBG|STP|HSIP|TAP|CMAQ))*\s*(?:FY ?)?(?:20\d\d|\d\d)?\)?\s*$", "", name)
        short = re.sub(r"\s*\((?:Bid by State)\)\s*", " ", short).strip(" ,-")
        by[k] = {"no": k, "name": name, "short": short or name, "programs": progs, "fy": int(fy.group(1)) if fy else None,
                 "status": (a["PPSTATUS"] or "").strip() or "Not given", "started": ymd(a["EACSTART"]), "finished": ymd(a["EACFINISH"]),
                 "planStart": ymd(a["PCNSTART"]), "planFinish": ymd(a["PCNFINISH"]), "pt": a["pt"]}
    out = sorted(by.values(), key=lambda p: (p["finished"] or p["planFinish"] or "9999", p["short"]))
    assert len(out) > 150, f"only {len(out)} federally funded projects in the tracker"
    return out


# ======================= Intersection studies page (studies.json) =======================
def studies(out):
    """The planning agency's 25 road safety audits from 2026: its map points plus this site's summaries of each report
    (reports/rsa-2026.json, written by hand from the reports), and the city's own fatal crash count nearby."""
    pts = {f["attributes"]["FID"]: f["attributes"] for f in cached("studies_2026.json", lambda: get(STUDIES, {"where": "1=1", "outFields": "*", "returnGeometry": "false"})["features"])}
    R = json.loads((HERE / "reports" / "rsa-2026.json").read_text())
    assert len(R["sites"]) == 25 == len(pts), "expected the study's 25 sites"
    sites = []
    for s in R["sites"]:
        a = pts[s["fid"]]
        lat, lon = a["Latitude"], a["Longtiude"]
        for k in s["fixes"]:
            assert k in R["fixes"], f"{s['name']}: unknown fix {k}"
        for k in s["patterns"]:
            assert k in R["patterns"], f"{s['name']}: unknown pattern {k}"
        # fatal crashes in the city's IMPD records within 250 feet, all years (the audits used 2022-2024 and 250 feet)
        near = [f for f in out["fatal"] if near_ft([lat, lon], [f[0], f[1]]) <= 250]
        sites.append({**s, "lpa": a["LPA"].strip(), "pedBike": (a["Ped_BikeNe"] or "").strip() == "Yes", "lat": lat, "lon": lon,
                      "link": (a["RSA_Link"] or "").strip(), "cityKilled": sum(f[3] for f in near), "cityFatal": len(near),
                      "marion": a["LPA"].strip() in ("Indianapolis", "Lawrence/Indianapolis", "Lawrence")})
    (HERE / "studies.json").write_text(json.dumps({"source": R["source"], "method": R["method"], "patterns": R["patterns"], "fixes": R["fixes"], "sites": sites}, separators=(",", ":")))
    print(f"studies.json: {len(sites)} audited intersections, {sum(1 for s in sites if s['marion'])} in Marion County")


# ======================= Vision Zero plan page (plan.json) =======================
def plan():
    """Every action item in the Vision Zero Action Plan with its status, from the city's 2025 annual report
    (reports/vz-report-2025.json, pulled from the report's tables by reports/extract_vz_report.py)."""
    R = json.loads((HERE / "reports" / "vz-report-2025.json").read_text())
    n = sum(1 for i in R["items"] if not i.get("duplicateCode"))
    assert n == 83, n
    (HERE / "plan.json").write_text(json.dumps(R, separators=(",", ":"), ensure_ascii=False))
    print(f"plan.json: {n} action items in {len(R['strategies'])} strategies")


if __name__ == "__main__":
    main()
