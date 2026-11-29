# Hospital Profitability & Financial Performance Benchmarking (India, FY2021–FY2025)

**Research objective:** evaluate and compare the financial and operational performance of Apollo Hospitals, Fortis Healthcare, Max Healthcare, Narayana Health and Medanta (Global Health) over FY2021–FY2025, and identify which chain shows the strongest combination of profitability, efficiency, sustainable growth and financial stability.

**Tools:** Python (Pandas, NumPy, Matplotlib) · SQL · Excel · Power BI
**Data:** audited annual reports, Q4 investor presentations, Medanta IPO prospectus (FY21–22). Every figure is traced to a document and page in `data/raw/source_log.xlsx`.

## Status
- [x] Phase 0 – scope, folder structure, data dictionary
- [x] Phase 1 – 43 source documents collected (24 annual reports, Medanta IPO prospectus, 18 Q4 decks); 5 decks no longer published
- [x] Phase 2a – financial statements extracted: 746 data points, 25 company-years, balance-sheet tie-outs pass
- [ ] Phase 2b – operating KPIs (beds, occupancy, ARPOB, ALOS) and analyst verification
- [ ] Phase 3–5 – cleaning, SQL, KPIs
- [ ] Phase 6 – EDA, hypotheses H1–H5 (correlation, ANOVA, regression, DuPont)
- [ ] Phase 7–9 – Excel model, scorecard, Power BI dashboard
- [ ] Phase 10–13 – findings report, LinkedIn post (target 15 Dec 2026)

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
| `docs` | Scope & charter, project mind map, timeline |
| `scripts` | Extraction pipeline |

## Disclaimer
Educational analysis of public disclosures. Not investment advice.
