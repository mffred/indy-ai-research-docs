#!/usr/bin/env python3
"""Download the city's IMPD tables to raw/. Only the fields the page uses: no officer or resident names,
no street addresses. Fails if the row count doesn't match the city server's own count."""
import json, urllib.request, urllib.parse
from pathlib import Path
from datetime import date
from functools import partial

BASE = "https://gis.indy.gov/server/rest/services/OpenData/OpenData_NonSpatial/MapServer"
RAW = Path(__file__).parent / "raw"
TABLES = {
    "complaints": (5, "INCNUM,INCIDENT_TYPE,SOURCE,OCCURRED_DT,ALG_CLASS,ALLEGATION,FINDING,CITNUM,OFFNUM"),
    "shootings": (6, "INCNUM,OCCURRED_DT,DISPOSITION,CITNUM,RACE,CIT_WEAPON,CIT_COND_TYPE,OFFNUM"),
    "force": (7, "INCNUM,OCCURRED_DT,UOF_FORCE_TYPE,UOF_REASON,SERVICE_TYPE,CIT_INJURED,OFF_INJURED,CITNUM,RACE,UDTEXT24B"),
    "awards": (10, "RECEIVED_DT,FILENUM,ALLEGATION,INCNUM"),
    "discipline": (11, "FILENUM,INCIDENT_TYPE,ALLEGATION,ACTIONTAKEN,DAYSSUSPENDED,INCNUM"),
}

def query(layer, base=BASE, **params):
    params["f"] = "json"
    url = f"{base}/{layer}/query?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            out = json.load(urllib.request.urlopen(url, timeout=120))
            assert "error" not in out, out["error"]
            return out
        except Exception:
            if attempt == 3:
                raise

# The newer feed has one row per report, flagged by type. Same rule: no names, no addresses.
FEED = "https://gis.indy.gov/server/rest/services/IMPD/IMPD_UseOfForce_Public/MapServer"
TABLES["reports"] = (0, "CaseNum,uof,sof,iOccYr,iOccMth", FEED)

RAW.mkdir(exist_ok=True)
for name, (layer, fields, *base) in TABLES.items():
    get = partial(query, base=base[0] if base else BASE)
    total = get(layer, where="1=1", returnCountOnly="true")["count"]
    rows, last = [], 0
    while True:
        page = get(layer, where=f"OBJECTID>{last}", outFields="OBJECTID," + fields, orderByFields="OBJECTID")["features"]
        if not page:
            break
        rows += [f["attributes"] for f in page]
        last = rows[-1]["OBJECTID"]
    assert len(rows) == total, (name, len(rows), total)
    (RAW / f"{name}.json").write_text(json.dumps({"fetched": date.today().isoformat(), "total": total, "rows": rows}))
    print(name, total)
