"""Which current council district a point is in. Shared by response.py and crime.py: the city tables' own
Geo_Council field does not match the current map for many rows, so rows are placed by coordinates."""
import json
from pathlib import Path

CITY = json.loads((Path(__file__).parent.parent / "turnout-data" / "city" / "data.json").read_text())

def _in_ring(x, y, ring):
    inside = False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i - 1], ring[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside

_shapes = []
for _d in CITY["districts"]:
    for _poly in _d["polys"]:
        _xs, _ys = [p[0] for p in _poly[0]], [p[1] for p in _poly[0]]
        _shapes.append((_d["n"], min(_xs), max(_xs), min(_ys), max(_ys), _poly))
_seen = {}

def district(row):
    """District number for a row with Longitude and Latitude, or None."""
    x, y = xy = (row["Longitude"], row["Latitude"])
    if xy not in _seen:
        _seen[xy] = next((n for n, a, b, lo, hi, poly in _shapes
                          if x and a <= x <= b and lo <= y <= hi and sum(_in_ring(x, y, r) for r in poly) % 2), None)
    return _seen[xy]
