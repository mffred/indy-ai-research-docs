"""Download the city's TIF district boundaries into tif_boundaries.geojson.

Source: City of Indianapolis GIS, OpenData_PlanningZoning MapServer, layer 15
("TIF Districts"). The shapes are simplified (about 5 m) to keep the page small.
Which shape belongs to which state district is set by hand in
tif_boundary_links.csv, not here.

Run: python3 _src/tif-data/fetch_boundaries.py
"""
import json, pathlib, urllib.parse, urllib.request

LAYER = "https://gis.indy.gov/server/rest/services/OpenData/OpenData_PlanningZoning/MapServer/15"
FIELDS = "OBJECTID,TIF_NAME,TIF_NO,TIF_TYPE,DIST_TYPE,STATUS,ACRES,BASE_YR,EXPIRE_YR,RESOLUTION"
OUT = pathlib.Path(__file__).with_name("tif_boundaries.geojson")


def get(params):
    url = LAYER + "/query?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "indy-ai-research-docs data build"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


count = get({"where": "1=1", "returnCountOnly": "true", "f": "json"})["count"]
d = get({"where": "1=1", "outFields": FIELDS, "outSR": 4326, "geometryPrecision": 5,
         "maxAllowableOffset": 0.00005, "orderByFields": "OBJECTID", "f": "geojson"})
feats = d["features"]
assert len(feats) == count, (len(feats), count)
for f in feats:
    p = f["properties"]
    for k, val in list(p.items()):
        if isinstance(val, str):
            p[k] = " ".join(val.split())
    f.pop("id", None)
OUT.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
print(f"wrote {OUT.name}: {len(feats)} shapes, {OUT.stat().st_size // 1024} KB")
