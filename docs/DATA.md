# Data sources and gotchas

What each dataset is, where it comes from, and the traps that have already cost time. Read the section for the page you are changing. The page list is in [PAGES.md](PAGES.md).

**General rules**

- Raw downloads go in a `raw/` folder that is gitignored. Each script can re-download what it needs. Say where the source is in the topic's README or the page's sources footer.
- Parsers assert the printed totals in the source (subtotals, the "Adopted N-N" tally, the city's own report totals). A failed assertion means the parse is wrong, not the source. Fix the parse.
- Pages are served with no trailing slash. Fetch data by absolute path.
- When a city site returns a 403 or blocks curl, try a browser-like header first (iga.in.gov PDFs need them). If it still fails, use the built-in browser. Do not work around bot checks.

## City budget and finances

- **Budget books** (`budget-vs-actual-data/parse_books.py`): 15 books, 2018 to 2024 at `xmaps.indy.gov/ODP/Download/OFM/Budget/{Proposed,Adopted}/`, and 2026 to 2027 on graphassets. The 2019 and 2023 proposed books have no department table. The 2025 books are not posted.
- Actuals are the newest restated copy, which includes ARPA spending. Pensions count as public safety in every year. 2016 and earlier are dropped because their rows do not add up.
- Pre-1977 police pensions (about $27M) moved into the IMPD line in the 2024 adopted book, which restated 2021 and 2022. Compare same-basis figures only.
- The 2023 IMPD actual ($245.6M against $313.3M revised) is still unexplained.
- `/budget` 2020 and 2021 actuals come from a "by Function" summary that shows $189M and $183.5M more debt than the department tables.
- **ACFR** (`city-finance-data/parse_acfr.py`): the city's annual financial report PDF is gitignored. Ten-year schedules.

## Beech Grove budget

- Source: the city's public Dropbox budget archive (linked from beechgrove.com). Zip downloads need `dl=1`.
- Form 4 ordinances for 2022, 2023, 2024 and 2026 are scans. They are OCR'd with tesseract. `make_history.py` asserts each year ties to the printed ordinance total.
- The Fire line is a payment to IFD under the 2021 merger (20 years, $3,246,610 in 2022, rising 3% a year).
- The city's "2026 Budget Ordinance" link is really the 2025 Form 4.
- Known problem: the `#spendChart` SVG overflows about 60px at 375px width. Not yet rechecked.

## Council votes and proposals (`council-data/`)

- Roll-call sheets win over minutes for names. The city proposal database's "Adopted N-N" is the tally check.
- `council-data/city-proposals/YYYY.json` files late-year proposals under the next year. Key on the `introduced` year plus `proposal_number`. That makes all 2,864 unique (53 numbers repeat across years otherwise).
- Proposal digests are cut at about 74 characters. Full titles are in `votes.json`. Some results have typos such as "Adotped".
- Guilford is Proposal 368-2022 (passed 2023-01-09, 19 to 5). The database files it as 368-2023, so its saved text is `368-2023.txt` (see `PROPOSAL_TEXT` in `make_data.py`).
- News links are hand-verified and links only, in `news/news-links.json`, with a `searched` list. Reader suggestions come through the `news-link` form. IndyStar is not reachable by the web search tool.
- Committee minutes are on each committee's indy.gov page by year (a JavaScript page). Not yet collected.
- **Councilor quiz**: `_src/council-data/quiz.json` is written by `scripts/build_council_quiz.py` in the separate `mffred-district19` repo, then copied here. That script must match the council roster. The District 11 change (Wells former, Fries current) is in the script; re-run after any roster change. Rerunning an old copy of the script undoes the change.
- **Councilor roster**: District 11 is Jaclyn Fries (chosen 2026-11-23 to succeed Crista Lee Wells). On a roster change update `members.json`, `contacts.json`, `quiz.json` and the `member` names in each dashboard's data; `_src/tests/roster.test.js` checks they agree.
- Older records: "Brown" in 2021 to 2023 is Ali Brown; "Carlino" is Crista Lee Wells (`members.json`).

## TIF districts (`tif-data/`)

- **Core data**: Fred's Google claude.ai Sheet "Indianapolis TIF Districts: 2024 Data", copied to `_src/tif-data/*.csv` (each file's source is in `_src/tif-data/README.md`).
- **Revenue check**: `make_data.py` checks the city's 2024 report revenue against Gateway's to the dollar.
- **2025 drop**: Consolidated's 2025 drop ($196.7M to $98.3M on Gateway) is explained. 2024 included about $108M of one-time receipts, mostly a $77.0M "debt service subsidy" into fund 35906 that paid off the 2021 CityWay refunding bonds. Its property taxes rose $82.2M to $90.3M.
- Speedway's 2025 data is missing from Gateway.
- **Ten-year trend** (`fetch_afr.py`): Gateway keeps two years and is not in the Wayback Machine. Long-run data comes from the city's annual financial reports (Detailed Receipts, unit type Special). Per-district funds start in 2016; 2012 to 2015 are pooled. The "Ertel debt service" fund matches no district.
- **Debt sources**: the ACFR bond table (note 11C) for 2023 and 2024 (`parse_acfr.py`; PDF pages are rotated, so word boxes go through `rotation_matrix`). The best source is Gateway's Bond/Lease report (`gateway.ifionline.org`, Special, Indianapolis Consolidated City, TIF Revenue). It is an SSRS ReportViewer, so scrape it in the browser by setting the selects and clicking View Report. Curl postbacks do not work.
- Infosys 2020B is Airport TIF, not Consolidated. Stutz 1 and Indy Innovation bonds are missing from the 2024 ACFR table but in the 2025 one.
- The Bond Bank investor site (BondLink) needs a login. Do not create an account without Fred's OK.
- **Map**: the city layer `OpenData/OpenData_PlanningZoning/MapServer/15` has 100 shapes. `tif_boundary_links.csv` maps each shape to a state ID (the city's TIF_NO is the state ID minus "T49", and some are matched by name). 70 of 89 districts are mapped, covering 98% of 2025 revenue. Shape 1703 "Elevator Hill Expansion" has no state number and is left unmatched.
- **Council bonds**: `council_bond_tracker.csv` has every Council TIF bond ordinance 2021 to 2025 against the 2025 ACFR (PDF pages 99 to 101).
- **Opportunity cost**: `taxing_unit_impact.csv` comes from the city's IC 36-7-25-8 table (2019 and 2024). $77.9M is the 2024 upper bound.
- **Research links**: WebFetch is blocked for lincolninst.edu, insideindianabusiness.com and ipm.org. Read them in the built-in browser. Navigating the preview tab to outside sites stops the preview server, so use a separate tab.

## Traffic safety (`traffic-data/`)

- **Sources**: city `DPW/DPW_VisionZero/MapServer/0` (IMPD-only crashes from 2016; timestamps in UTC, so convert to America/Indiana/Indianapolis). The MPO's `High_Injury_Network_2026` (score is 3 times fatal plus serious, per mile).
- **Record breaks** (the page states these): bicycle crashes are missing for 2024 and 2025. Pedestrian crashes fall by two-thirds in 2024. Injury crashes fall about 70% in 2025. Hit-and-run records stop after 2023. Only deaths are treated as a trend.
- The goal is Council Resolution 57 (Prop 224, Aug 12, 2024, 22 to 3): eliminate all fatal and serious injury crashes by 2035.
- NHTSA's FARS API blocks curl (Akamai). The FARS cross-check is an open task on `/traffic-safety/contribute`.
- **Intersection audits** (`reports/rsa-2026.json`): crash counts come from each audit's summary table, not its narrative. The narratives have copy-paste errors.
- **ProPEL** (`propel.py`): Report Tables 14 and 15 mark kept and eliminated segments by colour only, so check the rendered image. Costs are in Appendix G, in 2025 dollars. Segments come from city centerline layer 13. Both directions are drawn, so use shares, not miles. No ProPEL segment touches District 19. The two southern segments are 100% in District 18.
- bateshendricks.org is the Bates-Hendricks neighborhood association, not the consultant. Do not cite it as the consultant.
- **Walking page**: sunset drives the pedestrian-death peak (winter 6 p.m., summer 10 p.m.). Weather has little effect. Sun position uses the NOAA equations; weather is Open-Meteo.
- **Propel and safety projects**: DPW's capital tracker is `xmaps.indy.gov/arcgis/rest/services/InforPS/InforPS/MapServer` layers 20 to 22. The federal program is read from project names.

## Public works (`public-works-data/`)

- The city's 311 open data (`ODP_RIMACServiceRequests`) has request and close dates only for 2026. The year for older requests comes from the `SERVICEREQUESTID` prefix.
- 57% of 2025 requests are still "open". That is probably record-keeping. Show the open count as a floor.
- The pavement layer (`OpenData_Transportation/18`) runs about 1.7 times the centerline miles (streets are drawn in halves and lanes). "1986" means 1986 or earlier, or unrecorded. It stops at 2024. It probably undercounts DPW paving (0.4 to 0.7% a year in 2019 to 2023; 1.8% in 2024). Show shares, and call totals a floor.
- Road projects load live from the dotMaps feed through `api/road-projects.js` (cached one hour, contact emails dropped). `projects.json` is the fallback.

## Contracts (`contracts-data/`)

- Source: indy.gov contract search API (`/api/v1/indy_find_contracts`). Search since 2007 times out, so download in four amount ranges. PDFs are at `/api/v1/indy_contract_document/<id>`.
- Each amendment restates the contract's new total (checked on contract 20425). Group by contract number and take the maximum. $0 amendments are date-only.
- The records don't number documents. Order them by start and expiration date, never by amount. If the earliest ones share both dates but differ in amount, the contract is "order unknown" (`unk`): no first amount, not counted as grown. 705 contracts as of the 2026-12-02 download.
- Excluded: placeholders ($999,000,000 JP Morgan, $9,999,999 CBRE) and isolated spikes (more than three times the others, and not the last).
- Posting is thin in 2007 to 2008 and 2014 to 2016. "Competable" and "Non-competable" labels appear only from about 2020.
- Campaign finance for city offices is still PDFs at the Election Board, so the politics page is links only.
- No posting threshold is confirmed in Sec. 141-105 (only the 21-day rule).

## Census neighborhoods (`census-data/`)

- ACS 2020 to 2024, 5-year, from the www2 table-based summary files (`acsdt5y2024-{table}.dat`), filtered to Marion County and its tracts. The Census API now needs a key, so do not use it. The 2025 5-year was not out as of 2026-12-02.
- Negative values are annotation codes. Treat them as missing.
- Tracts split across council districts by 2020 block population (TIGERweb layer 10 internal points). MOEs combine per the ACS handbook.
- Median income is interpolated from B19001 brackets ($66,600 against the published $66,346 ± 943). The county rebuilt from tracts matches the published county row.
- To refresh: bump `YEAR` in the data script and `CE_UPDATED` in `build.py`.

## Road funding (`road-funding-data/`)

- The script reproduces the Comptroller's MVH and LRS formulas for Marion, Indianapolis and Beech Grove, checked against the reimbursement worksheet.
- Handbook p.295's flowchart MVH ($1,639.9M) does not match its p.293 table. The Community Crossings cap is $1.0M (INDOT FAQ) or $1.5M (handbook). Check which is current.
- The Comptroller counts Indianapolis as 887,642 (MVH) and 691,032 (LRS). The legal basis is not found.
- Road miles are as of 2013. Beech Grove's Gateway filings mix MVH and wheel tax lines.
- **Gas tax**: suspended through December 4, 2026; both gas taxes resumed December 5, 2026 (Department of Revenue). Check `_src/road-funding.html` (the note near line 12) against the current state before publishing.
- Refresh: update the URLs in the data script, run it, then build.

## Flock (`flock-data/`, Gateway, Proposal 395)

- Camera locations come from OpenStreetMap volunteers. They are not official. Say so on the page.
- The 2024 Flock contract is public: indy.gov contract number 21416 (price list on `/flock/prices`, pages 23 to 25). The contract search with `vendor_name=flock` lists six Flock records back to 2020.
- Date-bound text (meetings, the Prop 395 council vote and House Bill 1054) must be refreshed after each meeting.
- `flock-data/build.py --fetch` pulls the camera data. Run it with `python3 -I`.

## Police (`police-data/`)

- **Newer IMPD feeds** at `gis.indy.gov/server/rest/services/IMPD/`: calls for service from 2019, incidents from 2020, citations from 2024, NIBRS monthly from 2020, use-of-force reports from 2019. Check these before the older OpenData tables.
- **IMPD_NIBRS_Public layer 1** lacks most of December 2024 and December 2025. Layer 2 is complete. `/police/crime` and `/police/clearance` count cases from layer 2, with the district placed by a CaseNum join to `IMPD_Public_Data/MapServer/1` points.
- **Monthly NIBRS summary** (`MapServer/4`) repeats November as December in 2023, 2024 and 2025. `crime.py` asserts the summary within 5% per kind per year.
- Incidents have no sex-offense rows. `Agency` includes the sheriff and others, so filter to IMPD.
- **Use of force**: the older force table runs far above the feed's `uof` reports from late 2020 to 2022. `sof` (show of force) may explain it; the city does not define it. A unit of force is a case with a `uof` report. Police shootings (`fd`) and some K9 reports are not `uof`.
- `IMPD_UseOfForce_Public` has no lat/lon and repeating OBJECTIDs. Placement is by geocoding the hundred-block address (plus 50) with `Locators/IndyStreets`: 96% placed, and 94% in the same district as the incident point when within 200 m.
- `Geo_Council` in the feed is the old council map. Place calls by lat/lon with the `turnout-data` outlines.
- **Shootings**: the city's yearly files (`ois.py`, names removed, counts only) lead the shootings figures. The old OpenData table is far off.
- **Complaints** fall from about 200 a year to 30 or fewer after 2019. Informal complaints stop after 2020. No 2025 to 2026 allegation has a finding.
- **Response times** (`CFS_Public`): `CallSource` splits Citizen Generated from Unit Initiated. 99% of unit-initiated calls show 0 minutes, so drop them. There is no priority field, so "urgent" is our own list of `IncidentType` codes. The broader list was chosen on 2026-12-06 (disturbances, theft and vehicle theft in progress). 34% of kept resident calls (16% of urgent) have no arrival time. Times are local clock stored as UTC. District 10 has too few timed urgent calls and shows none.
- 2026 is excluded from the trend because it is partial, and its share of missing arrival times is lower (about 26% against 36%). Cause unknown.
- **Other cities**: FBI Crime Data Explorer (`cde.ucr.cjis.gov/LATEST/...`, no key). Its counts do not match the city's table, so do not mix them. Gateway's "Disbursements by Fund and Department" gives police spending by city. Southport is not on the FBI list and its filing has no police line. `cities.py` asserts both, so a change fails loudly.
- **Lawrence**: its department counts are higher than the FBI's in every year. The reason is unknown, and the page says so. `cityoflawrence.org` is Indiana's Lawrence; `cityoflawrence.com` is another state's.
- **Beech Grove** reports no police employee counts to the FBI. Its history starts in 2020 (2018 and 2019 are partial months).
- **Speedway** switched to NIBRS in June 2019. The page warns about it.
- **Clearance**: cleared means arrest plus exceptional clearance (FBI). Warrant filed is shown, not counted. The table shows 41% of 2023 homicides cleared against IMPD's reported 50% (WIBC, June 2024). The arrest label differs between 2023 and 2024, so do not make year-on-year claims.
- **Sheriff**: jail facts are typed into `police-sheriff.html` from news (January and September 2026) and the 2027 budget book (pages 84 to 86). Jail capacity, per-day costs and the ICE change rest on news reports. Recheck after the new sheriff takes office. Not found: a daily jail population series and deaths in custody.
- **Records request** (`/police/records-request`): recheck addresses and fees, and IC 5-14-3 (changed July 2026, HEA 1360). The city-county portal is indy.mycusthelp.com. iga.in.gov code text is readable only by walking the shadow DOM. indy.gov pages need a few seconds of JavaScript.
- **Data inconsistencies** is the page for records that disagree. Keep it factual.

## Open data added December 2026

- **Traffic citations** (`police-data/citations.py`): `IMPD_Public_Data/MapServer/2`, 2024 on. One row per offense, so group by `CitationNumber`. Only the fields counted are downloaded (the layer also holds age, height, home ZIP and vehicle). Not every stop is in it. The race field has no Hispanic category.
- **Tax sale parcels** (`housing-data/taxsale.py`): `TaxSaleViewer/TaxSaleParcels_BuildingBlocks/MapServer/0`. Statuses are today's. 2019 taxes mostly "Not Sold" and 2021 mostly "Unknown". A few OBJECTIDs repeat.
- **Zoning cases** (`council-data/zoning.py`): rezonings `OpenData_PlanningZoning/MapServer/8`, variances `MapIndy/Zoning/MapServer/1`. About half the rows have no decision date. Variances have several rows per case. Never request petitioner names.
- **Pothole records** (`public-works-data/potholes.py`): `PotholeViewer/PotholeViewer_version2/MapServer/1`, 2025 on. Roughly agrees with 311 for 2026 (median 14 days against 12) but counts differ.
- **Older elections** (`turnout-data/history.py`): `MapIndy/VotingPrecinctsElectionResults/MapServer/0`. No 2020, 2022 or 2023 November general; 2020 and 2022 are typed in from the Indiana Secretary of State turnout reports (`STATE` in the script). Its 2023 primary total matches the Election Board file.
- **Looked at and left out:** tax abatements (end 2017), sidewalk and curb ratings (2013), landlord registry (no dates), monthly revenue PDFs, surplus parcels.

## Housing

- **Vacant and blighted homes**: the city vacant layer (`OpenData_Infrastructure/2`) has no dates and 18 duplicate parcel rows. Code cases (`OpenData_NonSpatial/1`) have no coordinates, so they are batch-geocoded with IndyAddresses. Building-case types start in 2014. The parcel layer has no year built.
- **Prices**: ACS 2020 to 2024. County value $224,000, income $66,346, ratio 3.4. District medians come from brackets with no margin, so do not claim them precisely. Use "expensive or affordable for local incomes", not "over or under valued".
- **Owners**: `MapIndy/MapIndyProperty/MapServer/10` has no "as of" date. It ignores `returnCentroid`. Home class is the code at the end of `PROPERTY_SUB_CLASS_DESCRIPTION`. Some duplicate `PARCEL_I` rows. 293,214 homes; 7.6% have a mailing address outside Indiana.
- Historical sources checked: FHFA county and tract HPI, Census permits (www2 econ/bps/County, 1990 on), Zillow ZHVI (2003 on) and ZORI (2015 on).
- **Rent and homelessness** (`need.py`): HUD's open-data ArcGIS layers (huduser.gov blocks scripts). CHAS is ACS 2016 to 2020. LIHTC stops at 2020. Voucher tracts are about half suppressed, so no county total. Eviction Lab's monthly file is 71 MB, its `filings_2020` column holds each month's filings for every year, and the latest month is partial. Homeless counts, school counts, state awards and city grants are typed into `need.py` or the page from PDFs. Awards cover six rounds only. Shelter beds come from HUD's Housing Inventory Count PDFs (`files.hudexchange.info/reports/published/CoC_HIC_CoC_IN-503-<year>_IN_<year>.pdf`); 2025 was the newest on 2026-12-09.

## Local governments (not yet on main)

- `local-gov-data/fetch.py` downloads from Gateway (the budget data needs a category postback first). Raw files are gitignored.
- Remove transfers, investment trades and clearing funds (at least 95% of R909 receipts). Otherwise totals double count. School files put every line in one fund, so use codes 6550 and 60900.
- Non-school detail ties to the Cash and Investments report to the dollar. Six school districts do not. Warren Township schools' 2025 report is incomplete and is left out.
- No 2025 report for Health & Hospital, Capital Improvement Board, Tri-County Conservancy or the MPO.
- City budget is unit codes 0820 to 0822, 0938 and 0939. Forms total $1.50B for city and county, against $1.71B in the budget book.

## Address lookups

- `Locators/IndyAddresses` can return a same-named street in another place. "806 Main St, Beech Grove" resolves to 46220, District 7, but the address is District 19. It also misses many Beech Grove addresses.
- `Locators/IndyComposite` finds them but has no `/suggest`. Use `_src/locate.js`: IndyComposite for matching, IndyAddresses for suggestions only.
- `/turnout`, `/census` and some other lookups still use IndyAddresses. Check before you rely on them.
- The CORS policy of IndyAddresses allows the site.

## Turnout

- Leaflet is loaded from cdnjs. CARTO basemaps now need an API key, so do not use them.
- The city's 2024 aerial is `Imagery/2024_Spring_WebMercator`.

## Transit (`transit-data/`)

- A trip can pass one stop twice (route 38 loops at its end), so count each (trip, stop) once.
- Routes sharing a stop may use different `direction_id` values: add routes together per stop, and take only the busier direction of any one route.

- IndyGo GTFS: `https://realtime.indygo.net/InfoPoint/gtfs-zip.ashx` (4.8 MB zip). IndyGo's developer and terms pages returned 404 on 2026-12-10, so terms were not read. The old `indygo.net/.../wp-gtfs` copies are stale.
- Ridership: `history.py` reads the National Transit Database (data.transportation.gov `8bui-9xvu`, NTD ID 50050). Rows are split by type of service (`tos`: run by IndyGo or contracted), so add them by mode. Delete `raw/ntd.json` to refresh.
- Route ridership: `route_ridership.json` was typed from IndyGo's March 2026 board book, page 55 (Jan–Feb 2025 and 2026). Its year-to-date headings are mislabeled 2024/2025. The PDF is 19 MB; `pdftotext` is not installed, PDFKit from Swift reads it.
- Other cities: `peers.py` reads NTD annual metrics (`ekg5-frzt`) and 2024 reporter information (`ccvf-fykn`, service area population). The service often answers "Service unavailable"; the script retries. The agency list is hand-picked.
- Studies tab: figures are typed into `build.py` from the MARC 2024 peer report summary (pages 5, 10, 12, 14, 15; its totals include demand response, ours don't). Link to studies, don't repost their files. AllTransit's terms bar redistributing its data.
- Map: run `routes.py` after `build.py`; it draws the sample day's shapes.
- No `calendar.txt`: service days are all in `calendar_dates.txt`. The feed only covers about three months, so move `DAY` in `build.py` when refreshing.
- The city's `sde_AlternativeTransit` bus stop layer has no dates; not used.
- Frequent = 48 or more boardable departures from a stop, all routes added, 7 a.m. to 7 p.m.

## Health (`health-data/`)

- CDC PLACES tract data, 2025 release: `https://data.cdc.gov/resource/cwsq-ngmh.json`, `countyfips='18097'`, `datavaluetypeid='CrdPrv'`. 252 Marion County tracts, no key needed.
- Model-based estimates. Most are 2023 survey data; dental, screening, sleep and teeth measures are 2022.
- District figures are weighted by adults times the share of the tract's 2020 population in the district.
- The county line is the same tract average, not CDC's county estimate (dataset `swc5-untb`), which differs most for food insecurity (18.6%) and transportation (9.5%).
- The model uses age, sex, race/ethnicity, education and poverty, not individual income.

## Jobs (`jobs-data/`)

- Census LEHD LODES8 workplace file: `https://lehd.ces.census.gov/data/lodes/LODES8/in/wac/in_wac_S000_JT00_2024.csv.gz` (1.3 MB). `w_geocode` is the 2020 block; `CE03` is jobs over $3,333 a month; `CNS01`-`CNS20` are industries.
- Employers may report many sites at one address. Self-employed are not counted.
- Run `transit-data/build.py` first: it writes the bus stop list to `transit-data/raw/stops.json`.

## Schools (`schools-data/`)

- State files from `https://www.in.gov/doe/it/data-center-and-reports/`: enrollment by school 2006-27, `ILEARN-2026-Grade3-8-Final-School.xlsx`, chronic absenteeism 2013-26. `***` and `D` are suppressed cells.
- Locations and charter authorizer: `OEI/OEICharterSchool/MapServer/1`. It has principal names (never request them), blank or old school numbers, and closed schools. `ALIASES` in the script holds hand-checked matches; recheck the unmatched list when refreshing.
- Many city numbers are wrong or old, so a number match can land on another school. Check any pair whose names differ, and any state school claimed by two map entries.
- `ONLINE_IDS` lists online schools whose names don't say so.
- The state sheet's absence total includes private schools; the script sums public and charter rows instead.
- Online schools are excluded. Chronically absent = missed 10% or more of school days (IDOE).

## Neighborhood change (`change-data/`)

- 2019 five-year tables are at `www2.census.gov/programs-surveys/acs/summary_file/2019/prototype/5YRData/` (same pipe format as 2024). National files, about 440 MB for the six tables across both years; the script keeps Marion County rows only.
- 2019 uses 2010 tracts: weight with 2010 blocks (`tigerWMS_Census2010/MapServer/18`).
- Inflation factor is CPI-U annual average 2024/2019, typed into the script.

## Retro desktop, music and camera

- These are not data sets. See `CLAUDE.md` and the comments in `_src/desktop.html`, `assets/ambient.js`.
- Dark mode and retro cursors are in `desktop.html` and `make-cursors.py`.
- The camera uses the local webcam only. Nothing is sent or recorded.
