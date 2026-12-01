# Data for /tif (Marion County TIF Explorer)

Everything here is public record or a documented reading of public records. `make_data.py` combines the files into
`data.json` and stops the build if any two sources that should agree don't. The CSVs are also published at
`/tif/data/<file>.csv` and linked from the page's Sources list, which explains how to find each record at its source.

| File | What it is | Source |
|---|---|---|
| `gateway_2024.csv`, `gateway_2025.csv` | Assessed value, revenue and spending per district | Indiana Gateway TIF District Viewer (gateway.ifionline.org/TIFviewer), via Fred's Sheet "Indianapolis TIF Districts: 2024 Data" |
| `city_report_2024.csv` | Revenue, debt service and other spending, 39 districts | City/County 2024 TIF Reporting Presentation (IC 36-7-25-8) |
| `acfr_tif_bonds.csv` | TIF bonds outstanding at the end of 2023 and 2024 | City ACFR 2024 (PDF pp. 102–103) and 2023 (pp. 103–104), read by `parse_acfr.py` |
| `gateway_tif_debt.csv`, `gateway_tif_debt_retired.csv` | Each TIF bond's allocation area, purpose, cost and schedule | Gateway Debt Management, Bond/Lease report (Marion → Special → Indianapolis Consolidated City → TIF Revenue), read 2026-11-29 |
| `gateway_areas.csv` | Gateway allocation-area names → state district IDs | Hand match |
| `gateway_acfr_links.csv` | Gateway bond records → ACFR rows | Hand match; balances checked in `make_data.py` |
| `acfr_bond_districts.csv` | Which record names each bond's district, with a quote or reason | Bond names, Council ordinances, ACFR note 9, MDC Resolution 2024-B-002, Gateway |
| `council_bonds.csv` | Council TIF bond ordinances 2021–2025 and their caps | `_src/council-data/proposals` (city proposal database) |
| `district_types.csv` | Districts named for one company or building | This page's own classification |
| `tif_borrowing_history.csv` | Every new-money TIF borrowing 1992–2025 and the kind of project | Gateway debt filings (outstanding + retired) and the ACFR; the kind of project is this page's reading of each stated purpose |
| `afr_tif_receipts.csv` | Receipts of each TIF fund, 2016–2025 | City annual financial reports on Gateway (Download Data → Annual Financial Reports → Detailed Receipts → Special), pulled by `fetch_afr.py` |
| `afr_tif_funds.csv` | City fund number → district | Hand match; checked against Gateway revenue in `make_data.py` |
| `tif_boundaries.geojson` | District boundary shapes (simplified) | City of Indianapolis GIS, OpenData_PlanningZoning MapServer layer 15 "TIF Districts", pulled by `fetch_boundaries.py` |
| `tif_boundary_links.csv` | Boundary shape → state district ID | Hand match, by the city's district number (state ID minus "T49") or by name, with a note wherever the lists disagree; checked in `make_data.py` |

Raw downloads (`acfr-raw/`, `afr-raw/`) are gitignored and can be fetched again with the scripts.
