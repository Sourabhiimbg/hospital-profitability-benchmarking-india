# Hospital Profitability & Financial Performance Benchmarking (India, FY2021–FY2025)

**Live site:** https://sourabhiimbg.github.io/hospital-profitability-benchmarking-india/

**Research objective:** evaluate and compare the financial and operational performance of Apollo Hospitals, Fortis Healthcare, Max Healthcare, Narayana Health and Medanta (Global Health) over FY2021–FY2025, and identify which chain shows the strongest combination of profitability, efficiency, sustainable growth and financial stability.

**Tools:** Python (Pandas, NumPy, SciPy, Matplotlib) · SQL (SQLite) · Excel · project website (HTML, CSS, JavaScript, Chart.js)
**Data:** audited annual reports, Q4 investor presentations, Medanta IPO prospectus (FY21–22). Every figure is traced to a document and page in `data/raw/source_log.xlsx`.

## Status
- [x] Phase 0 – scope, folder structure, data dictionary
- [x] Phase 1 – 43 source documents collected (24 annual reports, Medanta IPO prospectus, 18 Q4 decks)
- [x] Phase 2 – 747 financial figures extracted with tie-out checks; 150 operating KPIs and FY2025 payer mix added
- [x] Phase 3 – Python cleaning (`notebooks/01_cleaning.ipynb`), outlier and duplicate checks, Ind AS 116 note
- [x] Phase 4 – SQLite database (4 tables), 8 analysis queries and a `v_kpis` view; 19/19 metrics match Python
- [x] Phase 5–6 – KPIs and hypotheses H1–H6 (`notebooks/02_analysis.ipynb`)
- [x] Phase 7–8 – Excel benchmarking model and weighted scorecard (`excel/Hospital_Benchmarking_Model.xlsx`)
- [x] Project website (replaces the planned Power BI dashboard)
- [ ] Findings report and LinkedIn post

## Key findings (FY2021–FY2025)
- **The biggest chain is not the most profitable.** Apollo has the highest revenue but the lowest EBITDA margin (14.0% in FY2025), as pharmacy and digital businesses dilute consolidated margins.
- **Margin leader is not the return leader.** Max has the highest EBITDA margin (24.2%), while Narayana earns the highest ROCE (19.6%) and ROE (24.3%).
- **Premium pricing needs heavier capital.** Across 20 company-years, higher ARPOB goes with higher EBITDA margin (r = 0.56) but lower ROCE (r = −0.69).
- **FY2025 was a debt-funded expansion year** for four of the five chains; Medanta has been net cash since its Nov 2022 IPO.
- **Payer mix alone does not explain ARPOB:** Max and Narayana both have ~19% government share but ARPOB of ₹73.9k vs ₹43.6k per day.

All results are exploratory (small sample, the same five chains across years). Educational analysis using public data; not investment advice.

## Project website
The case study site lives in `docs/` and is served by GitHub Pages (the website replaces the planned Power BI dashboard).

- `scripts/build_site_data.py` reads `data/clean/analysis_table.csv` and `data/clean/cagr.csv`, recomputes the H1–H6 correlation tests with SciPy and writes `docs/data.js`. Every number on the site comes from this file.
- `docs/index.html`, `docs/style.css`, `docs/app.js` – plain HTML/CSS/JS, with Chart.js 4.5.1 pinned from a CDN.

Rebuild and preview locally:
```
python scripts/build_site_data.py
cd docs
python -m http.server 8000
```
then open http://localhost:8000. Opening `docs/index.html` directly also works (internet needed for Chart.js and fonts).

## Data pipeline
1. `scripts/page_map.py` – finds the consolidated P&L, balance sheet, cash flow and segment-note pages in every annual report → `data/raw/page_map.csv`
2. `scripts/extract_financials.py` – reads those pages, detects the reporting unit (₹ lakh / million / crore), converts to ₹ crore and runs tie-out checks (assets = equity + liabilities; PAT = PBT − tax; PBT bridge)
3. `scripts/compile_extraction.py` – combines all reports, fills gaps from next-year comparatives, and flags restated figures → `data/raw/extraction/combined_long.csv`, `restatements.csv`
4. `scripts/scan_ops_kpis.py` – lists every occupancy / ARPOB / beds / ALOS mention in investor decks for analyst confirmation
5. Every figure is traceable to document + page in `data/raw/source_log.xlsx` (Figure_Log)

Source PDFs are not committed (size and copyright); `download_reports.bat` and the Document_Register list where each one comes from.

## Folder structure
| Folder | Contents |
|---|---|
| `data/raw` | Source PDFs (not pushed to GitHub), `source_log.xlsx`, raw extraction sheet |
| `data/clean` | Clean CSVs written only by Python |
| `notebooks` | 01_cleaning, 02_kpis, 03_eda |
| `sql` | schema, load and analysis queries |
| `excel` | Benchmarking model, data dictionary |
| `powerbi` | Dashboard (.pbix) |
| `reports` | Findings report and methodology note |
| `images` | Charts and dashboard screenshots |
| `docs` | Project website (GitHub Pages), scope & charter, project mind map |
| `scripts` | Extraction pipeline |

## Disclaimer
Educational analysis of public disclosures. Not investment advice.
