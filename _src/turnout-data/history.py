#!/usr/bin/env python3
"""Countywide turnout, 2008 to 2022 -> history.json for the "Earlier elections" table on /turnout.

Run: python3 _src/turnout-data/history.py
Source: MapIndy/VotingPrecinctsElectionResults/MapServer/0, one row per precinct, contest and candidate, each
carrying the precinct's registered voters and ballots cast. Each precinct is counted once per election.
Check: the May 2023 primary from this layer must equal the Election Board file that /turnout already uses.
Special elections are left out. The layer has no November 2020 or November 2022 general, so those two come from
the Indiana Secretary of State's "General Election Turnout and Registration" reports (Marion County row), typed in
below. For November 2018 the state report has the same registration as the layer and 66 fewer ballots."""
import datetime, json, time, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://gis.indy.gov/server/rest/services/MapIndy/VotingPrecinctsElectionResults/MapServer/0/query"
ELECTIONS = ["2008-Primary", "2008-General", "2010-Primary", "2010-General", "2011-Primary", "2011-General", "2012-Primary",
             "2012-General", "2014-Primary", "2014-General", "2015-Primary", "2015-General", "2016-Primary", "2016-General",
             "2018-Primary", "2018-General", "2019-Primary", "2019-General", "2020-Primary", "2022-Primary"]
CHECK = ("2023-Primary", 79217)
STATE = [{"year": 2020, "type": "general", "registered": 670086, "ballots": 394554,
          "source": "https://in.gov/sos/elections/voter-information/files/Election_Turnout_and_Registration_20201202_052923PM.pdf"},
         {"year": 2022, "type": "general", "registered": 658578, "ballots": 224149,
          "source": "https://www.in.gov/dA/a52134672a/Election_Turnout_and_Registration-2022-General.pdf?language_id=1"}]

def post(**q):
    q["f"] = "json"
    for attempt in range(6):
        try:
            d = json.load(urllib.request.urlopen(URL, urllib.parse.urlencode(q).encode(), timeout=120))
            assert "error" not in d, d["error"]
            return d
        except Exception:
            if attempt == 5:
                raise
            time.sleep(5 * (attempt + 1))

def totals(election):
    stats = [{"statisticType": "max", "onStatisticField": f, "outStatisticFieldName": a} for f, a in (("REGISTEREDVOTERS", "reg"), ("BALLOTSCAST", "bal"))]
    rows = [{k.lower(): v for k, v in f["attributes"].items()}
            for f in post(where=f"ELECTIONID='{election}'", groupByFieldsForStatistics="PRECINCTNAME", outStatistics=json.dumps(stats))["features"]]
    assert 550 <= len(rows) <= 650, f"{election}: {len(rows)} precincts"
    return {"precincts": len(rows), "registered": sum(r["reg"] or 0 for r in rows), "ballots": sum(r["bal"] or 0 for r in rows)}

assert totals(CHECK[0])["ballots"] == CHECK[1], "the layer no longer matches the Election Board's 2023 primary"
out = {"fetched": datetime.date.today().isoformat(),
       "elections": sorted([{"year": int(e[:4]), "type": e[5:].lower(), **totals(e)} for e in ELECTIONS] + STATE,
                           key=lambda e: (e["year"], e["type"] == "general"))}
(HERE / "history.json").write_text(json.dumps(out, indent=1))
for e in out["elections"]:
    print(e, f'{e["ballots"] / e["registered"]:.1%}')
