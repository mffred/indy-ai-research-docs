# Page inventory

Every public route, its source, its data and how it is built. Checked against origin/main on 2026-12-08. Paths are relative to `_src/` unless they start with `/`. "Built by" names the script that writes the page's `data.json` or CSV beside it.

Pages marked **not on main** are in a local or unpushed branch. Check `git log origin/main..<branch>` before you rely on them.

## Home

| Route | Source | Notes |
| --- | --- | --- |
| `/` | `build.py` (`HOME_GROUPS`) | Campaign-aligned home page. Topic cards mirror the site menu. |

The home page leads with guided tour questions (`_src/tours.json`). A tour runs on the normal pages with `?tour=ID&stop=N` (`_src/tour-guide.js`, built into `assets/tours.js`).

## City Council

| Route | Source | Data / built by | Notes |
| --- | --- | --- | --- |
| `/council-votes` | `council-votes.html` | `council-data/tools/parse_votes.py`, `build.py` writes `council-votes/data.json` and search index | Every full-council roll call 2021 to Sept 2026. Each councilor's profile (votes by topic, plus sourced items from `council-data/profiles.json`, checked with `council-data/tools/verify_profile_items.py`). |
| `/council-votes/focus` | `council-focus.html` | `council-data/focus.py`, `topics.py` | What the Council acts on: proposals by kind, year, committee and No-vote rate. Zoning cases section from `council-data/zoning.py` (`zoning.json`). |
| `/council-quiz` | `council-quiz.html` | `council-data/quiz.json` (generated in the separate `mffred-district19` repo, then copied here) | Quiz of councilor votes. |
| `/find-my-district` | `find-district.html` (`_fd()` in `build.py`) | `council-data/contacts.json` (hand-copied, re-check it) | Address to district, councilor contacts and six figures. Uses `locate.js`. |
| `/turnout` | `turnout-city.html` | `turnout-data/build_city.py` (raw in gitignored `raw/`) | Countywide election map. `/turnout?district=19` opens one district. Earlier-elections table from `turnout-data/history.py`. |
| `/district-19-turnout` | redirect | `vercel.json` | Redirects to `/turnout?district=19`. |

## Flock

| Route | Source | Data / built by | Notes |
| --- | --- | --- | --- |
| `/flock` | `flock-home.html`, `flock-lookup.js` | `flock-data/build.py --fetch` (OpenStreetMap volunteers, not official) | Start page: camera map and district counts. |
| `/flock/proposal-395` | `flock-395.html` | | Proposal 395 and its 13 report items. Date-bound text: refresh after the January 2027 council vote. |
| `/flock/options` | `flock-options.html` | | Safeguard options (neutral wording). |
| `/flock/experts` | `flock-experts.html` | | Experts and organisations, quoted. Quote popups from `flock-quotes.html`. |
| `/flock/get-involved` | `flock-involved.html` | | How to take part. |
| `/flock/prices` | `flock-prices.html`, `flock-data/prices.json` | | Contract 21416 price list. |
| `/flock/record` | `flock.md` | | Full timeline. |
| `/flock-cancellations` | `flock-cancellations.html` | | Other cities that dropped Flock. |

## Money

| Route | Source | Data / built by | Notes |
| --- | --- | --- | --- |
| `/budget` | `budget.html` | `build.py` (budget data, `budget_subpage`) | Budget explorer, nine years, all departments. |
| `/budget/vs-actual` | `budget-vs-actual.html` | `budget-vs-actual-data/parse_books.py` | Proposed, adopted and actual, 2017 to 2027. |
| `/budget/annual-report` | `city-finances.html` | `city-finance-data/parse_acfr.py` (ACFR PDF gitignored) | Audited finances, ten years. |
| `/budget/contribute` | `budget-contribute.html` | | Open tasks. |
| `/beech-grove-budget` | `beech-grove.html` | `beech-grove-data/make_data.py`, `make_history.py` | Beech Grove civil city budget, 2020 to 2027. |
| `/tif` | `tif.html` (`TIF_PAGES`) | `tif-data/make_data.py`, `fetch_boundaries.py`, `fetch_afr.py`, `parse_acfr.py` | Overview, map and scorecard. Also copies `_src/tif-data/*.csv` to `/tif/data/`. |
| `/tif/money` | `tif.html` | as above | TIF money in and out, 2016 to 2025. |
| `/tif/debt` | `tif.html` | as above | Borrowing, what is still owed, and repayment. |
| `/tif/research` | `tif.html` | | Research reviews, static text. |
| `/tif/findings` | `tif.html` | | Draft, not in the subnav. |
| `/tif/contribute` | `tif.html` | | Open tasks. |

## Streets

| Route | Source | Data / built by | Notes |
| --- | --- | --- | --- |
| `/traffic-safety` | `traffic.html` (`TS_PAGES`) | `traffic-data/build.py` | Deaths and serious crashes by year and council district, against the 2035 goal. |
| `/traffic-safety/map` | `traffic.html` | as above | Crash map and address lookup. |
| `/traffic-safety/streets` | `traffic.html` | as above | High Injury Network streets, ranked. |
| `/traffic-safety/walking-biking` | `traffic.html` | as above, plus sun and weather from Open-Meteo | Pedestrian and cyclist deaths. |
| `/traffic-safety/decisions` | `traffic.html` | as above, DPW capital tracker | Council safety votes and project status. |
| `/traffic-safety/plan` | `traffic.html` | `traffic-data/reports/extract_vz_report.py` | Vision Zero action plan statuses. |
| `/traffic-safety/intersection-studies` | `traffic.html` | `traffic-data/reports/rsa-2026.json` (hand summaries) | IMPO 2026 road safety audits. |
| `/traffic-safety/interstates` | `traffic.html` | `traffic-data/propel.py` writes `propel.json` | ProPEL, the I-65/I-70/I-465 plan, and other interstate plans. |
| `/traffic-safety/about` | `traffic.html` | | Method and sources. |
| `/traffic-safety/contribute` | `traffic.html` | | Open tasks. |

## Public works

| Route | Source | Data / built by | Notes |
| --- | --- | --- | --- |
| `/public-works` | `public-works.html` (`PW_PAGES`) | `public-works-data/build.py` | Is the city keeping up? Paving and repair-request closure. |
| `/public-works/my-street` | `public-works.html` | as above, plus `api/road-projects.js` | Address lookup for paving, repairs and projects. |
| `/public-works/repairs` | `public-works.html` | as above | Repair requests by district. Pothole-record section from `public-works-data/potholes.py`. |
| `/public-works/paving` | `public-works.html` | as above | Paving by district. |
| `/public-works/road-projects` | `public-works.html` | `api/road-projects.js` (live, cached) | Road closures and projects. |
| `/public-works/about` | `public-works.html` | | Method and sources. |
| `/public-works/contribute` | `public-works.html` | | Open tasks. |
| `/road-funding` | `road-funding.html` | `road-funding-data/build.py` writes `data.json` | How roads are funded. Six in-page tabs. Gas-tax note has a date to recheck. |
| `/transit`, `/transit/map`, `/transit/districts`, `/transit/other-cities`, `/transit/studies` | `transit.html` (`data-page`) | `transit-data/build.py`, `history.py`, `routes.py`, `route_ridership.json`, `peers.py`. Tabs: ridership, route map, council districts (sortable). In the Streets menu under Transit. |

## Neighborhoods

| Route | Source | Data / built by | Notes |
| --- | --- | --- | --- |
| `/schools` | `schools.html` | `schools-data/build.py` writes `data.json` | Public and charter schools by the council district they sit in. |
| `/jobs` | `jobs.html` | `jobs-data/build.py` writes `data.json` | Jobs by council district and distance to a frequent bus. |
| `/census/change` | `census-change.html` | `change-data/build.py` writes `data.json` | 2015-2019 vs 2020-2024 by council district. `?district=19` preselects a district. |
| `/health` | `health.html` | `health-data/build.py` writes `data.json` | CDC PLACES estimates by council district. `?district=19` preselects a district. |
| `/census` | `census.html` (`CE_PAGES`) | `census-data/build.py` (ACS 2020 to 2024 5-year, raw gitignored) | Who lives in each council district. |
| `/census/tracts` | `census.html` | as above | Tract map. |
| `/census/about` | `census.html` | | Method and margins of error. |
| `/census/contribute` | `census.html` | | Open tasks. |
| `/housing` | `housing.html` | `housing-data/build.py`, `housing-icons.py` | Vacant and blighted homes. Tax sale section from `housing-data/taxsale.py`. |
| `/housing/prices` | `housing-prices.html`, `housing-common.js` | `housing-data/prices.py` | Home prices and incomes. |
| `/housing/owners` | `housing-owners.html`, `housing-common.js` | `housing-data/owners.py` | Out-of-state owners. |
| `/housing/rent` | `housing-need.html` (`data-page="rent"`), `housing-common.js` | `housing-data/need.py` | Evictions, affordable-rental gap, subsidized units. |
| `/housing/homelessness` | `housing-need.html` (`data-page="homeless"`) | `housing-data/need.py` | Homeless counts, shelter beds, students, federal grants. |
| `/housing/camping` | `housing-need.html` (`data-page="camping"`) | none (text) | State camping law, city rules, Streets to Home, Housing Hub. |

## Police

Source pages are `police-*.html`. Data scripts are in `police-data/`. `police-data/fetch*.py` download raw files (gitignored). Each page's `<!--PNAV:key-->` marker sets its subnav tab. Subnav: `POLICE_PAGES` in `build.py`.

| Route | Source | Data / built by | Notes |
| --- | --- | --- | --- |
| `/police` | `police-overview.html` | `police-data/build.py`, `districts.py` | Overview, with a council district picker (`?district=N`). |
| `/police/records` | `police.html` | `fetch.py` and `build.py` write `data.json`; `ois.py` writes `ois.json` (shooting counts from the city's yearly files) | Accountability records: force, complaints, shootings. Counts only. |
| `/police/funding` | `police-funding.html` | `police-data/funding.py` writes `funding.json` | Budget and FTE, comparing same-basis figures only. |
| `/police/response-times` | `police-response.html` | `fetch_calls.py` (about 20 min for all years), `response.py` writes `response.json` | Median and slowest 10% by district, urgent list stated on the page. |
| `/police/crime` | `police-crime.html` | `fetch_crime.py`, `crime.py` (NIBRS layer, district by CaseNum join) | Violent and property crime by district. |
| `/police/traffic-tickets` | `police-tickets.html` | `fetch_citations.py`, `citations.py` writes `citations.json` | Traffic tickets and warnings by year, reason, race and district, 2024 on. |
| `/police/clearance` | `police-clearance.html` | `clearance.py` (run `crime.py` first) | Cases cleared (arrest plus exceptional). |
| `/police/force-by-district` | `police-force.html` | `fetch_force.py`, `force.py` | Use-of-force cases by district, placed by geocoding the block. |
| `/police/other-cities` | `police-cities.html` | `fetch_fbi.py`, `fetch_gateway.py`, `cities.py` writes `cities.json` | Beech Grove, Lawrence, Speedway police next to IMPD. Lawrence section from `lawrence-review.json`. |
| `/police/beech-grove`, `/police/lawrence`, `/police/speedway` | `police-city.html` | `city_history.py` | One template, three cities. Not on the site menu. |
| `/police/sheriff` | `police-sheriff.html` | `sheriff.py` | Sheriff budget (from the budget data) plus jail facts typed from news and the budget book. Recheck after the new sheriff. |
| `/police/data-inconsistencies` | `police-concerns.html` | `ois.py` | Where the city's records disagree. |
| `/police/records-request` | `police-request.html` | none | How to ask for police records (APRA), copyable letter. Recheck addresses, fees and IC 5-14-3. |

## Other

| Route | Source | Data / built by | Notes |
| --- | --- | --- | --- |
| `/desktop` | `desktop.html` | `desktop-icons.py`, `make-cursors.py` | Retro desktop. Each public page opens in a window. Tours at `/desktop?tour=ID` (same list as the home page: `tours.json`). Dark mode and retro cursors. Camera and music windows. |
| `/year-in-review` | `year-in-review.html` | `year-in-review-data/thumbs/` | Instagram deck, self-contained. `build.py` adds the site bar and "Paid for by". No AI notice. |
| `/crew` | `build.py` (`crew_body`) | `lib/crew-options.json`, `api/crew.js` | Crew interest form. Setup: `_src/SETUP.md`. |
| `/indy-pulse` | hand-written `indy-pulse/index.html` | gated by `middleware.js` (Google sign-in, one account) | Private. Not in the menu. |
| `/wn-04ba4ae7` | hand-written, not built | none | Locked, `noindex`, not linked from anywhere. Do not list its contents here. |
| `/games/2048`, `/games/freecell`, `/games/snake`, `/games/zork` | hand-written in `games/` | none | Not built. Linked from the Games folder on the desktop. |

## API

| Route | File | Notes |
| --- | --- | --- |
| `/api/crew` | `api/crew.js` (`lib/crew-sheets.js`, `lib/crew-validate.js`) | Appends a row to the crew Sheet. Rate limit per warm instance. |
| `/api/feedback` | `api/feedback.js` (`lib/feedback-validate.js`) | Appends a row to the feedback Sheet. The page falls back to the GitHub form. |
| `/api/road-projects` | `api/road-projects.js` | Proxies the city road-closure feed (only the feed's own pages), cached one hour. |

## Desktop folders

`FOLDERS` in `_src/desktop.html` mirrors the site menu. Folder keys: `council` (City Council), `moneyF` (Money), `censusF` (Neighborhoods), `flockF` (Police), `streetsF` (Streets), `gamesF` (Games), plus `hd`, `tours`, `home`, `readme`, `mff`, `mail`. Folders with `sections` use the same headings as the site menu. Add a page to the matching section.

## Site menu

`NAV_GROUPS` in `_src/build.py` lists the menu. `NAV_FIRST` puts the section overview page first. Items are sorted A to Z. Social links are external.
