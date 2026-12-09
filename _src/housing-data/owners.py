"""Builds _src/housing-data/owners.json: homes whose owner's mailing address is outside Indiana, by tract and district.

Run: python3 _src/housing-data/owners.py   (needs _src/census-data/ built first; downloads cached in raw/)

Source: City of Indianapolis GIS parcel layer, MapIndy/MapIndyProperty/MapServer/10. It carries no "as of" date.
Only the property class, owner mailing state and country, parcel number and shape are downloaded.
Owner names and street addresses are never requested.

Method
- Homes: one- to three-family houses, mobile homes and condo units (property class codes in HOMES). Apartment
  buildings, vacant lots, condo common areas and "other residential structures" are left out. One count per parcel.
- Outside Indiana: a U.S. state or territory code other than IN, or a foreign country. Blank or unreadable states are
  "unknown" and left out of the share.
- Each parcel is placed by the middle of its (simplified) outline.
"""
import collections, concurrent.futures, datetime, json, pathlib, time, urllib.parse, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"
RAW.mkdir(exist_ok=True)
URL = "https://gis.indy.gov/server/rest/services/MapIndy/MapIndyProperty/MapServer/10/query"
HOMES = "510 511 512 513 514 515 520 521 522 523 524 530 531 541 545 550 551 552".split()
STATES = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK "
             "OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR GU VI AS MP".split())
WHERE = " OR ".join(f"PROPERTY_SUB_CLASS_DESCRIPTION LIKE '%-{c}'" for c in HOMES)


def post(**q):
    q["f"] = "json"
    for attempt in range(4):
        try:
            d = json.load(urllib.request.urlopen(URL, data=urllib.parse.urlencode(q).encode(), timeout=180))
            if "error" not in d:
                return d
        except OSError:
            pass
        time.sleep(5 * (attempt + 1))
    raise RuntimeError("the parcel service kept failing")


def middle(geometry):
    pts = max(geometry["rings"], key=len)[:-1] or geometry["rings"][0]
    return [round(sum(p[0] for p in pts) / len(pts), 5), round(sum(p[1] for p in pts) / len(pts), 5)]


def download():
    ids = sorted(post(where=WHERE, returnIdsOnly="true")["objectIds"])

    def page(part):
        d = post(objectIds=",".join(map(str, part)), outFields="OBJECTID,PARCEL_I,OWNERSTATE,OWNERFOREIGNCOUNTRY",
                 returnGeometry="true", outSR=4326, geometryPrecision=5, maxAllowableOffset=0.0002)["features"]
        assert len(d) == len(part), "a page came back short"
        return [[x["attributes"]["PARCEL_I"], x["attributes"]["OWNERSTATE"], x["attributes"]["OWNERFOREIGNCOUNTRY"],
                 middle(x["geometry"]) if x.get("geometry") else None] for x in d]

    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        out = [r for p in pool.map(page, [ids[i:i + 1000] for i in range(0, len(ids), 1000)]) for r in p]
    assert len(out) == len(ids) == post(where=WHERE, returnCountOnly="true")["count"]
    return {"downloaded": datetime.date.today().isoformat(), "rows": out}


f = RAW / "homes.json"
if not f.exists():
    f.write_text(json.dumps(download()))
src = json.loads(f.read_text())


def inside(x, y, rings):
    c = False
    for r in rings:
        j = len(r) - 1
        for i in range(len(r)):
            (xi, yi), (xj, yj) = r[i][:2], r[j][:2]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                c = not c
            j = i
    return c


def locator(shapes):
    boxed = []
    for k, rings in shapes:
        pts = [p for r in rings for p in r]
        boxed.append((k, rings, min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)))
    return lambda x, y: next((k for k, r, a, b, c, d in boxed if a <= x <= b and c <= y <= d and inside(x, y, r)), None)


census = HERE.parent / "census-data"
T = json.loads((census / "tracts.json").read_text())["tracts"]
D = json.loads((census / "data.json").read_text())["districts"]
in_tract = locator([(t["t"], t["rings"]) for t in T])
in_dist = locator([(d["n"], [r for p in d["polys"] for r in p]) for d in D])

blank = lambda: {"homes": 0, "known": 0, "out": 0}
by_t = {t["t"]: blank() for t in T}
by_d = {d["n"]: blank() for d in D}
county, states, seen, placed = blank(), collections.Counter(), set(), 0
for parcel, state, country, pt in src["rows"]:
    if parcel in seen:
        continue
    seen.add(parcel)
    state, country = (state or "").strip().upper(), (country or "").strip()
    where = "abroad" if country and country.upper() not in ("US", "USA", "UNITED STATES") else state if state in STATES else None
    t, d = (in_tract(*pt), in_dist(*pt)) if pt else (None, None)
    placed += bool(t)
    for area in (county, by_t.get(t), by_d.get(d)):
        if area is None:
            continue
        area["homes"] += 1
        area["known"] += where is not None
        area["out"] += where not in (None, "IN")
    if where not in (None, "IN"):
        states[where] += 1

assert placed >= 0.99 * county["homes"], "too many homes couldn't be placed in a tract"
assert sum(states.values()) == county["out"]
out = {"built": datetime.date.today().isoformat(), "downloaded": src["downloaded"], "county": {**county, "placed": placed},
       "states": states.most_common(10),
       "districts": [{"n": d["n"], "member": d["member"], "polys": d["polys"], **by_d[d["n"]]} for d in D],
       "tracts": [{"t": t["t"], "dw": t["dw"], "rings": t["rings"], **by_t[t["t"]]} for t in T]}
(HERE / "owners.json").write_text(json.dumps(out, separators=(",", ":")))

share = lambda a: a["out"] / a["known"] if a["known"] else 0
print("rows", len(src["rows"]), "parcels", len(seen), "placed", placed)
print("county", county, f"{share(county):.1%}")
print("states", states.most_common(10))
for d in sorted(by_d, key=lambda n: -share(by_d[n])):
    print(d, by_d[d], f"{share(by_d[d]):.1%}")
ts = sorted((share(v) for v in by_t.values() if v["known"] >= 300))
print("tracts with 300+ homes", len(ts), "min/median/max", ts[0], ts[len(ts) // 2], ts[-1])
