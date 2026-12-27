"""Build excel/Hospital_Benchmarking_Model.xlsx: a formula-driven benchmarking model.

Only Raw_Data holds typed data (pasted from data/clean/analysis_table.csv and cagr.csv).
Every other number is an Excel formula; weights and assumptions sit in light-yellow input cells.
House style: Times New Roman, black text, fills only light brown / yellow / red / white.

Usage (from the project root):  python scripts/build_excel_model.py
Open the file in Excel (it recalculates on open).
"""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "excel" / "Hospital_Benchmarking_Model.xlsx"

# ---------------------------------------------------------------- style
FONT = "Times New Roman"
FILL = {"header": "D9C3A5", "input": "FFF2CC", "flag": "F4CCCC", "white": "FFFFFF"}
SIDE = Side(style="thin", color="FF000000")
BOX = Border(left=SIDE, right=SIDE, top=SIDE, bottom=SIDE)
CR, PCT, X, INT, DAYS, PTS, REF, SCORE = ('#,##0.0', '0.0%', '0.00"x"', '#,##0', '0.00', '0.0', '0.0000', '0.0')


def font(bold=False, size=11, italic=False):
    return Font(name=FONT, size=size, bold=bold, italic=italic, color="FF000000")


def fill(kind):
    return PatternFill("solid", start_color=FILL[kind], end_color=FILL[kind])


def put(ws, ref, value, kind="white", fmt=None, bold=False, box=True, wrap=False, h=None, size=11, italic=False):
    c = ws[ref]
    c.value = value
    c.font = font(bold, size, italic)
    c.fill = fill(kind)
    if box:
        c.border = BOX
    if fmt:
        c.number_format = fmt
    c.alignment = Alignment(wrap_text=wrap, horizontal=h, vertical="center")
    return c


def title(ws, text, sub=None):
    put(ws, "A1", text, bold=True, size=14, box=False)
    if sub:
        put(ws, "A2", sub, box=False, italic=True)


def widths(ws, spec):
    for col, w in spec.items():
        ws.column_dimensions[col].width = w


def cf(ws, rng, formula, kind):
    ws.conditional_formatting.add(rng, FormulaRule(formula=[formula], fill=fill(kind), font=font()))


def DIV(n, d):
    return f'IF({d}=0,"",{n}/{d})'


def XL(key, look, ret, nf=None):
    return f'_xlfn.XLOOKUP({key},{look},{ret}{"," + nf if nf else ""})'


# ---------------------------------------------------------------- data
a = pd.read_csv(ROOT / "data" / "clean" / "analysis_table.csv").sort_values(["company", "fy"]).reset_index(drop=True)
cagr = pd.read_csv(ROOT / "data" / "clean" / "cagr.csv").sort_values("company").reset_index(drop=True)
assert a.shape == (25, 77)
N = len(a)
R0, R1 = 5, 4 + N                      # data rows on row-wise sheets
COMPANIES = list(cagr["company"])
YEARS = sorted(a["fy"].unique())

wb = Workbook()
wb.remove(wb.active)
S = {n: wb.create_sheet(n) for n in ["Cover", "Raw_Data", "Data_Checks", "Ratios", "Ops_KPIs", "Benchmarking",
                                     "Executive_Summary", "Scorecard", "Sensitivity"]}
for ws in S.values():
    ws.sheet_view.showGridLines = False


def name(n, ref):
    wb.defined_names[n] = DefinedName(n, attr_text=ref)


# ================================================================= Raw_Data
ws = S["Raw_Data"]
RAW_FIELDS = [
    ("revenue", "revenue (Rs cr)", CR), ("other_income", "other_income (Rs cr)", CR),
    ("employee_cost", "employee_cost (Rs cr)", CR), ("finance_cost", "finance_cost (Rs cr)", CR),
    ("dep_amort", "dep_amort (Rs cr)", CR), ("exceptional_items", "exceptional_items (Rs cr)", CR),
    ("pbt", "pbt (Rs cr)", CR), ("total_tax", "total_tax (Rs cr)", CR), ("pat", "pat (Rs cr)", CR),
    ("pat_adj", "pat_adj (Rs cr)", CR), ("total_assets", "total_assets (Rs cr)", CR),
    ("total_equity", "total_equity (Rs cr)", CR), ("total_current_assets", "total_current_assets (Rs cr)", CR),
    ("total_current_liabilities", "total_current_liabilities (Rs cr)", CR),
    ("borrowings_noncurrent", "borrowings_noncurrent (Rs cr)", CR), ("borrowings_current", "borrowings_current (Rs cr)", CR),
    ("cash", "cash (Rs cr)", CR), ("other_bank_balances", "other_bank_balances (Rs cr)", CR),
    ("lease_liab_current", "lease_liab_current (Rs cr)", CR), ("lease_liab_noncurrent", "lease_liab_noncurrent (Rs cr)", CR),
    ("cfo", "cfo (Rs cr)", CR), ("capex", "capex (Rs cr)", CR), ("beds", "beds", INT),
    ("occupancy_pct", "occupancy_pct (%)", PTS), ("arpob_per_day", "arpob_per_day (Rs)", INT),
    ("alos_days", "alos_days (days)", DAYS), ("cash_pct", "cash_pct (%)", PTS), ("insurance_pct", "insurance_pct (%)", PTS),
    ("govt_pct", "govt_pct (%)", PTS), ("intl_pct", "intl_pct (%)", PTS),
    ("ebitda_margin", "ref_ebitda_margin (%)", REF), ("roce", "ref_roce (%)", REF), ("de_ratio", "ref_de_ratio (x)", REF),
]
title(ws, "Raw_Data: base data pasted from data/clean/analysis_table.csv and cagr.csv (the only typed values in the model)",
      "One row per company-year. Blank = not disclosed. % columns are stored as in the CSV (68.0 = 68%). "
      "ref_ columns are the Python results, used only by Data_Checks.")
RC = {"company": "A", "fy": "B", "key": "C"}
for i, (src, hdr, fmt) in enumerate(RAW_FIELDS):
    RC[src] = L(4 + i)
heads = [("company", "company"), ("fy", "fy"), ("key", "key (company&fy)")] + [(s, h) for s, h, _ in RAW_FIELDS]
for s, h in heads:
    put(ws, f"{RC[s]}4", h, "header", bold=True, wrap=True)
fmts = {s: f for s, _, f in RAW_FIELDS}
for i, row in a.iterrows():
    r = R0 + i
    put(ws, f"A{r}", row["company"])
    put(ws, f"B{r}", row["fy"])
    put(ws, f"C{r}", f"=A{r}&B{r}")
    for s, _, f in RAW_FIELDS:
        v = row[s]
        put(ws, f"{RC[s]}{r}", None if pd.isna(v) else float(v), fmt=f)
last = RC[RAW_FIELDS[-1][0]]
ws.add_table(Table(displayName="tblRaw", ref=f"A4:{last}{R1}",
                   tableStyleInfo=TableStyleInfo(showRowStripes=False, showColumnStripes=False)))
# cagr.csv and the year list, to the right
cc = L(4 + len(RAW_FIELDS) + 1)            # company col of CAGR table
c1, c2, yc = L(4 + len(RAW_FIELDS) + 2), L(4 + len(RAW_FIELDS) + 3), L(4 + len(RAW_FIELDS) + 5)
put(ws, f"{cc}3", "From data/clean/cagr.csv", box=False, italic=True)
for col, h in ((cc, "cagr_company"), (c1, "cagr_21_25 (%)"), (c2, "cagr_22_25 (%)")):
    put(ws, f"{col}4", h, "header", bold=True, wrap=True)
for i, row in cagr.iterrows():
    put(ws, f"{cc}{R0 + i}", row["company"])
    put(ws, f"{c1}{R0 + i}", float(row["cagr_21_25"]), fmt=REF)
    put(ws, f"{c2}{R0 + i}", float(row["cagr_22_25"]), fmt=REF)
ws.add_table(Table(displayName="tblCAGR", ref=f"{cc}4:{c2}{R0 + len(cagr) - 1}",
                   tableStyleInfo=TableStyleInfo(showRowStripes=False, showColumnStripes=False)))
put(ws, f"{yc}3", "Year list", box=False, italic=True)
put(ws, f"{yc}4", "fy_list", "header", bold=True)
for i, y in enumerate(YEARS):
    put(ws, f"{yc}{R0 + i}", y)
ws.add_table(Table(displayName="tblYears", ref=f"{yc}4:{yc}{R0 + len(YEARS) - 1}",
                   tableStyleInfo=TableStyleInfo(showRowStripes=False, showColumnStripes=False)))
ws.freeze_panes = "D5"
ws.row_dimensions[4].height = 45
widths(ws, {"A": 11, "B": 9, "C": 17, **{RC[s]: 13 for s, _, _ in RAW_FIELDS}, cc: 14, c1: 12, c2: 12, yc: 10})


def RAW(f):
    return f"Raw_Data!${RC[f]}${R0}:${RC[f]}${R1}"


RAWKEY = RAW("key")
CO_LIST = f"Raw_Data!${cc}${R0}:${cc}${R0 + len(COMPANIES) - 1}"
CAGR21 = f"Raw_Data!${c1}${R0}:${c1}${R0 + len(COMPANIES) - 1}"
CAGR22 = f"Raw_Data!${c2}${R0}:${c2}${R0 + len(COMPANIES) - 1}"
YEAR_LIST = f"Raw_Data!${yc}${R0}:${yc}${R0 + len(YEARS) - 1}"
CO = [f"Raw_Data!${cc}${R0 + i}" for i in range(len(COMPANIES))]

# ================================================================= Cover
ws = S["Cover"]
put(ws, "A1", "Hospital Profitability Benchmarking Model, India (FY2021–FY2025)", bold=True, size=16, box=False)
put(ws, "A2", "Sourabh Pandey, MBA, IIM Bodh Gaya", box=False, italic=True)
put(ws, "A4", "Purpose", bold=True, box=False)
put(ws, "B4", "Formula-driven benchmarking of five listed Indian hospital chains (Apollo, Fortis, Max, Medanta, Narayana): "
             "ratios, operating KPIs, FY ranks, a weighted scorecard and sensitivity tests. Change the yellow cells and every sheet updates.",
    box=False, wrap=True)
ws.row_dimensions[4].height = 48
put(ws, "A6", "Sheet map", bold=True, box=False)
SHEETMAP = [
    ("Cover", "Purpose, sheet map, colour legend, model-wide inputs."),
    ("Raw_Data", "Typed base data from analysis_table.csv and cagr.csv (Excel Tables). The only typed numbers in the model."),
    ("Data_Checks", "Row counts, years per company, duplicate keys, missing values, recomputation checks; one overall status."),
    ("Ratios", "One row per company-year: EBITDA, EBIT, debt, capital employed and all ratios, by formula."),
    ("Ops_KPIs", "Beds, occupancy, ARPOB, ALOS per company-year and payer mix for the benchmark year."),
    ("Benchmarking", "Benchmark-year KPI table with RANK.EQ, best/worst highlighting, and FY22–FY25 averages."),
    ("Executive_Summary", "Pick a company and year: KPI block, peer ranks and text lines update by formula."),
    ("Scorecard", "Weighted six-pillar scorecard (min-max 0–100) for the benchmark year and the multi-year average."),
    ("Sensitivity", "Ranks under five weight scenarios; inpatient revenue proxy and the effect of higher occupancy."),
]
put(ws, "A7", "Sheet", "header", bold=True)
put(ws, "B7", "What it does", "header", bold=True)
for i, (n, d) in enumerate(SHEETMAP):
    put(ws, f"A{8 + i}", n)
    put(ws, f"B{8 + i}", d, wrap=True)
put(ws, "A18", "Colour legend", bold=True, box=False)
for i, (k, t) in enumerate([("header", "Header rows"), ("input", "Input / assumption cell: change these"),
                             ("flag", "Flag: worst value, failed check or warning"), ("white", "Formula output")]):
    put(ws, f"A{19 + i}", "", k)
    put(ws, f"B{19 + i}", t)
put(ws, "A24", "Model inputs (used across sheets)", bold=True, box=False)
put(ws, "A25", "Input", "header", bold=True)
put(ws, "B25", "Description", "header", bold=True)
put(ws, "C25", "Value", "header", bold=True)
COVER_INPUTS = [
    ("PctScale", "Percent scale in source CSVs (68.0 means 68%)", 100, "0"),
    ("BenchYear", "Benchmark year for Benchmarking, Scorecard and Sensitivity", "FY2025", None),
    ("ExclYear", "Year excluded from multi-year averages (COVID-distorted base)", "FY2021", None),
    ("Tol", "Check tolerance (percentage points or x)", 0.01, "0.00"),
    ("ExpCompanies", "Expected number of companies", 5, "0"),
    ("ExpYears", "Expected years per company", 5, "0"),
]
for i, (n, d, v, f) in enumerate(COVER_INPUTS):
    r = 26 + i
    put(ws, f"A{r}", n)
    put(ws, f"B{r}", d, wrap=True)
    put(ws, f"C{r}", v, "input", fmt=f, h="right")
    name(n, f"Cover!$C${r}")
put(ws, "A33", "Data source", bold=True, box=False)
put(ws, "B33", "data/clean/analysis_table.csv (25 company-years x 77 columns) and data/clean/cagr.csv, built from audited consolidated "
              "annual reports, Medanta's RHP for FY2021, and Q4 investor presentations. Amounts in Rs crore.", box=False, wrap=True)
ws.row_dimensions[33].height = 48
put(ws, "A35", "Educational analysis using public data; not investment advice.", bold=True, box=False)
widths(ws, {"A": 22, "B": 95, "C": 14})

# ================================================================= Ratios
ws = S["Ratios"]
title(ws, "Ratios: line items and ratios per company-year (all formulas)",
      "EBITDA = PBT + finance cost + D&A − other income − exceptional items (blank = 0). ROCE and ROE use average balances, so FY2021 is blank.")
K = "$C{r}"


def xr(f):
    return XL(K, RAWKEY, RAW(f))


RATIO_COLS = [
    ("company", "Company", "=Raw_Data!A{r}", None),
    ("fy", "FY", "=Raw_Data!B{r}", None),
    ("key", "Key", "=A{r}&B{r}", None),
    ("prev_key", "Prior-year key", '=A{r}&"FY"&(VALUE(RIGHT(B{r},4))-1)', None),
    ("revenue", "Revenue", "=" + xr("revenue"), CR),
    ("other_income", "Other income", "=" + xr("other_income"), CR),
    ("pbt", "PBT", "=" + xr("pbt"), CR),
    ("finance_cost", "Finance cost", "=" + xr("finance_cost"), CR),
    ("dep_amort", "D&A", "=" + xr("dep_amort"), CR),
    ("exceptional_items", "Exceptional items (blank = 0)", f'=IF({xr("exceptional_items")}="",0,{xr("exceptional_items")})', CR),
    ("ebitda", "EBITDA", "={pbt}{r}+{finance_cost}{r}+{dep_amort}{r}-{other_income}{r}-{exceptional_items}{r}", CR),
    ("ebit", "EBIT", "={ebitda}{r}-{dep_amort}{r}", CR),
    ("pat", "PAT", "=" + xr("pat"), CR),
    ("pat_adj", "Adjusted PAT", "=" + xr("pat_adj"), CR),
    ("total_equity", "Total equity", "=" + xr("total_equity"), CR),
    ("gross_debt", "Gross debt", f'={xr("borrowings_noncurrent")}+{xr("borrowings_current")}', CR),
    ("cash", "Cash", "=" + xr("cash"), CR),
    ("other_bank_balances", "Other bank balances (blank = 0)", f'=IF({xr("other_bank_balances")}="",0,{xr("other_bank_balances")})', CR),
    ("net_debt", "Net debt", "={gross_debt}{r}-{cash}{r}-{other_bank_balances}{r}", CR),
    ("capital_employed", "Capital employed", "={total_equity}{r}+{gross_debt}{r}", CR),
    ("cfo", "CFO", "=" + xr("cfo"), CR),
    ("capex", "Capex", "=" + xr("capex"), CR),
    ("ebitda_margin", "EBITDA margin", "=" + DIV("{ebitda}{r}", "{revenue}{r}"), PCT),
    ("ebit_margin", "EBIT margin", "=" + DIV("{ebit}{r}", "{revenue}{r}"), PCT),
    ("pat_margin", "PAT margin", "=" + DIV("{pat}{r}", "{revenue}{r}"), PCT),
    ("pat_adj_margin", "Adjusted PAT margin", "=" + DIV("{pat_adj}{r}", "{revenue}{r}"), PCT),
    ("prev_ce", "Prior-year capital employed", '=' + XL("$D{r}", "$C$5:$C$29", "${capital_employed}$5:${capital_employed}$29", '""'), CR),
    ("avg_ce", "Average capital employed", '=IF({prev_ce}{r}="","",({capital_employed}{r}+{prev_ce}{r})/2)', CR),
    ("roce", "ROCE", '=IF({avg_ce}{r}="","",' + DIV("{ebit}{r}", "{avg_ce}{r}") + ")", PCT),
    ("prev_equity", "Prior-year equity", '=' + XL("$D{r}", "$C$5:$C$29", "${total_equity}$5:${total_equity}$29", '""'), CR),
    ("avg_equity", "Average equity", '=IF({prev_equity}{r}="","",({total_equity}{r}+{prev_equity}{r})/2)', CR),
    ("roe", "ROE", '=IF({avg_equity}{r}="","",' + DIV("{pat}{r}", "{avg_equity}{r}") + ")", PCT),
    ("de_ratio", "Debt / equity", "=" + DIV("{gross_debt}{r}", "{total_equity}{r}"), X),
    ("netdebt_ebitda", "Net debt / EBITDA", "=" + DIV("{net_debt}{r}", "{ebitda}{r}"), X),
    ("icr", "Interest cover", "=" + DIV("{ebit}{r}", "{finance_cost}{r}"), X),
    ("cash_conversion", "Cash conversion (CFO / PAT; blank if PAT <= 0)", '=IF({pat}{r}<=0,"",' + DIV("{cfo}{r}", "{pat}{r}") + ")", X),
    ("ocf_ebitda", "OCF / EBITDA", "=" + DIV("{cfo}{r}", "{ebitda}{r}"), X),
    ("capex_intensity", "Capex intensity", "=" + DIV("{capex}{r}", "{revenue}{r}"), PCT),
    ("prev_revenue", "Prior-year revenue", '=' + XL("$D{r}", "$C$5:$C$29", "${revenue}$5:${revenue}$29", '""'), CR),
    ("rev_growth", "Revenue growth YoY", '=IF(OR({prev_revenue}{r}="",{prev_revenue}{r}=0),"",{revenue}{r}/{prev_revenue}{r}-1)', PCT),
]
RT = {k: L(i + 1) for i, (k, *_ ) in enumerate(RATIO_COLS)}
put(ws, f"{RT['revenue']}3", "Line items (Rs crore)", "header", bold=True)
put(ws, f"{RT['ebitda_margin']}3", "Ratios (% or x)", "header", bold=True)
for k, hdr, tmpl, fmt in RATIO_COLS:
    put(ws, f"{RT[k]}4", hdr, "header", bold=True, wrap=True)
    for r in range(R0, R1 + 1):
        put(ws, f"{RT[k]}{r}", tmpl.format(r=r, **RT), fmt=fmt, h="right" if fmt else None)
ws.freeze_panes = "E5"
ws.row_dimensions[4].height = 48
widths(ws, {RT[k]: 12 for k in RT} | {"A": 11, "B": 9, "C": 15, "D": 15})


def RR(k):
    return f"Ratios!${RT[k]}${R0}:${RT[k]}${R1}"


RKEY, RFY, RCO = RR("key"), RR("fy"), RR("company")

# ================================================================= Ops_KPIs
ws = S["Ops_KPIs"]
title(ws, "Ops_KPIs: hospital operating KPIs per company-year (all formulas)",
      "Occupancy and payer mix are converted from CSV points to % with the PctScale input. Blank = not disclosed "
      "(Narayana does not disclose occupancy; Medanta reports average census beds).")
OPS_COLS = [
    ("company", "Company", "=Raw_Data!A{r}", None), ("fy", "FY", "=Raw_Data!B{r}", None), ("key", "Key", "=A{r}&B{r}", None),
    ("beds", "Beds", "=" + xr("beds"), INT),
    ("occupancy", "Occupancy", f'=IF({xr("occupancy_pct")}="","",{xr("occupancy_pct")}/PctScale)', PCT),
    ("arpob", "ARPOB (Rs per occupied bed per day)", "=" + xr("arpob_per_day"), INT),
    ("alos", "ALOS (days)", "=" + xr("alos_days"), DAYS),
]
OC = {k: L(i + 1) for i, (k, *_ ) in enumerate(OPS_COLS)}
for k, hdr, tmpl, fmt in OPS_COLS:
    put(ws, f"{OC[k]}4", hdr, "header", bold=True, wrap=True)
    for r in range(R0, R1 + 1):
        put(ws, f"{OC[k]}{r}", tmpl.format(r=r), fmt=fmt, h="right" if fmt else None)
# payer mix block
put(ws, "I3", '="Payer mix, "&BenchYear&" (share of the base each company reports)"', bold=True, box=False)
PAY = [("cash_pct", "Cash"), ("insurance_pct", "Insurance"), ("govt_pct", "Government"), ("intl_pct", "International")]
put(ws, "I4", "Company", "header", bold=True)
for j, (f, h) in enumerate(PAY):
    put(ws, f"{L(10 + j)}4", h, "header", bold=True)
put(ws, "N4", "Total disclosed", "header", bold=True, wrap=True)
for i in range(len(COMPANIES)):
    r = R0 + i
    put(ws, f"I{r}", f"={CO[i]}")
    for j, (f, h) in enumerate(PAY):
        x = XL(f"$I{r}&BenchYear", RAWKEY, RAW(f))
        put(ws, f"{L(10 + j)}{r}", f'=IF({x}="","",{x}/PctScale)', fmt=PCT, h="right")
    put(ws, f"N{r}", f"=SUM(J{r}:M{r})", fmt=PCT, h="right")
put(ws, "I11", "Medanta includes international patients in cash, so International is blank; other payers are not split out.",
    box=False, italic=True)
ws.freeze_panes = "D5"
ws.row_dimensions[4].height = 45
widths(ws, {"A": 11, "B": 9, "C": 15, "D": 10, "E": 11, "F": 16, "G": 10, "H": 3, "I": 12, "J": 10, "K": 11, "L": 12, "M": 13, "N": 11})


def OR_(k):
    return f"Ops_KPIs!${OC[k]}${R0}:${OC[k]}${R1}"


OKEY = OR_("key")

# KPI catalogue: key -> (label, source range, fmt, direction)
KPI = {
    "revenue": ("Revenue (Rs cr)", RR("revenue"), CR, "High"),
    "ebitda": ("EBITDA (Rs cr)", RR("ebitda"), CR, "High"),
    "ebitda_margin": ("EBITDA margin", RR("ebitda_margin"), PCT, "High"),
    "ebit_margin": ("EBIT margin", RR("ebit_margin"), PCT, "High"),
    "pat_margin": ("PAT margin", RR("pat_margin"), PCT, "High"),
    "pat_adj_margin": ("Adjusted PAT margin", RR("pat_adj_margin"), PCT, "High"),
    "roce": ("ROCE", RR("roce"), PCT, "High"),
    "roe": ("ROE", RR("roe"), PCT, "High"),
    "de_ratio": ("Debt / equity", RR("de_ratio"), X, "Low"),
    "net_debt": ("Net debt (Rs cr)", RR("net_debt"), CR, "Low"),
    "netdebt_ebitda": ("Net debt / EBITDA", RR("netdebt_ebitda"), X, "Low"),
    "icr": ("Interest cover", RR("icr"), X, "High"),
    "cash_conversion": ("Cash conversion (CFO / PAT)", RR("cash_conversion"), X, "High"),
    "ocf_ebitda": ("OCF / EBITDA", RR("ocf_ebitda"), X, "High"),
    "capex_intensity": ("Capex intensity", RR("capex_intensity"), PCT, "High"),
    "rev_growth": ("Revenue growth YoY", RR("rev_growth"), PCT, "High"),
    "beds": ("Beds", OR_("beds"), INT, "High"),
    "occupancy": ("Occupancy", OR_("occupancy"), PCT, "High"),
    "arpob": ("ARPOB (Rs/day)", OR_("arpob"), INT, "High"),
    "alos": ("ALOS (days)", OR_("alos"), DAYS, "Low"),
}


def key_range(k):
    return OKEY if KPI[k][1].startswith("Ops_KPIs") else RKEY


# ================================================================= Benchmarking
ws = S["Benchmarking"]
put(ws, "A1", '="Benchmarking: "&BenchYear&" KPIs, ranks and multi-year averages"', bold=True, size=14, box=False)
put(ws, "A2", "Rank 1 = best. Direction row (yellow) sets whether higher or lower is better. Best value light yellow, worst light red.",
    box=False, italic=True)
BM = ["revenue", "ebitda_margin", "pat_adj_margin", "roce", "roe", "de_ratio", "netdebt_ebitda", "icr", "ocf_ebitda",
      "rev_growth", "occupancy", "arpob"]
BC = {k: L(2 + i) for i, k in enumerate(BM)}
FY0, FY1 = 6, 5 + len(COMPANIES)               # value rows
put(ws, "A4", "Company", "header", bold=True)
put(ws, "A5", "Better is", "header", bold=True)
for k in BM:
    c = BC[k]
    put(ws, f"{c}4", KPI[k][0], "header", bold=True, wrap=True)
    put(ws, f"{c}5", KPI[k][3], "input", h="center")
    for i in range(len(COMPANIES)):
        r = FY0 + i
        put(ws, f"{c}{r}", "=" + XL(f"$A{r}&BenchYear", key_range(k), KPI[k][1]), fmt=KPI[k][2], h="right")
        best = f'IF({c}$5="Low",MIN({c}${FY0}:{c}${FY1}),MAX({c}${FY0}:{c}${FY1}))'
        worst = f'IF({c}$5="Low",MAX({c}${FY0}:{c}${FY1}),MIN({c}${FY0}:{c}${FY1}))'
    cf(ws, f"{c}{FY0}:{c}{FY1}", f'AND(ISNUMBER({c}{FY0}),{c}{FY0}={best})', "input")
    cf(ws, f"{c}{FY0}:{c}{FY1}", f'AND(ISNUMBER({c}{FY0}),{c}{FY0}={worst})', "flag")
for i in range(len(COMPANIES)):
    put(ws, f"A{FY0 + i}", f"={CO[i]}", bold=True)
# ranks
RK0 = FY1 + 3
put(ws, f"A{RK0 - 1}", '="Ranks, "&BenchYear&" (RANK.EQ; n/a = not disclosed)"', bold=True, box=False)
put(ws, f"A{RK0}", "Company", "header", bold=True)
for k in BM:
    c = BC[k]
    put(ws, f"{c}{RK0}", KPI[k][0], "header", bold=True, wrap=True)
    for i in range(len(COMPANIES)):
        r, v = RK0 + 1 + i, FY0 + i
        put(ws, f"{c}{r}", f'=IF(ISNUMBER({c}{v}),_xlfn.RANK.EQ({c}{v},{c}${FY0}:{c}${FY1},IF({c}$5="Low",1,0)),"n/a")', fmt="0", h="center")
    rr = f"{c}{RK0 + 1}:{c}{RK0 + len(COMPANIES)}"
    rabs = f"${c}${RK0 + 1}:${c}${RK0 + len(COMPANIES)}"
    cf(ws, rr, f"{c}{RK0 + 1}=1", "input")
    cf(ws, rr, f'AND(ISNUMBER({c}{RK0 + 1}),{c}{RK0 + 1}=MAX({rabs}))', "flag")
for i in range(len(COMPANIES)):
    put(ws, f"A{RK0 + 1 + i}", f"=A{FY0 + i}", bold=True)
# multi-year averages
AV = ["ebitda_margin", "pat_adj_margin", "roce", "roe", "de_ratio", "netdebt_ebitda", "icr", "ocf_ebitda", "cash_conversion",
      "rev_growth", "occupancy", "arpob"]
AC = {k: L(2 + i) for i, k in enumerate(AV)}
AV_T = RK0 + len(COMPANIES) + 3
put(ws, f"A{AV_T}", '="Average of each year except "&ExclYear&" (AVERAGEIFS; blanks ignored)"', bold=True, box=False)
AH, AD = AV_T + 1, AV_T + 2
AV0, AV1 = AV_T + 3, AV_T + 2 + len(COMPANIES)
put(ws, f"A{AH}", "Company", "header", bold=True)
put(ws, f"A{AD}", "Better is", "header", bold=True)
for k in AV:
    c = AC[k]
    put(ws, f"{c}{AH}", KPI[k][0], "header", bold=True, wrap=True)
    put(ws, f"{c}{AD}", KPI[k][3], "input", h="center")
    fy_rng = RFY if not KPI[k][1].startswith("Ops") else OR_("fy")
    co_rng = RCO if not KPI[k][1].startswith("Ops") else OR_("company")
    for i in range(len(COMPANIES)):
        r = AV0 + i
        put(ws, f"{c}{r}", f'=IFERROR(AVERAGEIFS({KPI[k][1]},{co_rng},$A{r},{fy_rng},"<>"&ExclYear),"")', fmt=KPI[k][2], h="right")
    best = f'IF({c}${AD}="Low",MIN({c}${AV0}:{c}${AV1}),MAX({c}${AV0}:{c}${AV1}))'
    worst = f'IF({c}${AD}="Low",MAX({c}${AV0}:{c}${AV1}),MIN({c}${AV0}:{c}${AV1}))'
    cf(ws, f"{c}{AV0}:{c}{AV1}", f'AND(ISNUMBER({c}{AV0}),{c}{AV0}={best})', "input")
    cf(ws, f"{c}{AV0}:{c}{AV1}", f'AND(ISNUMBER({c}{AV0}),{c}{AV0}={worst})', "flag")
for i in range(len(COMPANIES)):
    put(ws, f"A{AV0 + i}", f"={CO[i]}", bold=True)
ws.freeze_panes = "B6"
for r in (4, RK0, AH):
    ws.row_dimensions[r].height = 32
widths(ws, {"A": 13, **{L(2 + i): 12 for i in range(len(BM))}})


def BMV(k, comp):
    return f"INDEX(Benchmarking!${BC[k]}${FY0}:${BC[k]}${FY1},MATCH({comp},Benchmarking!$A${FY0}:$A${FY1},0))"


def BMA(k, comp):
    return f"INDEX(Benchmarking!${AC[k]}${AV0}:${AC[k]}${AV1},MATCH({comp},Benchmarking!$A${AV0}:$A${AV1},0))"


# ================================================================= Executive_Summary
ws = S["Executive_Summary"]
title(ws, "Executive summary", "Choose a company and a year in the yellow cells; everything below updates.")
put(ws, "A4", "Company", "header", bold=True)
put(ws, "B4", COMPANIES[-1], "input")
put(ws, "A5", "Year", "header", bold=True)
put(ws, "B5", YEARS[-1], "input")
for ref, lst in (("B4", CO_LIST), ("B5", YEAR_LIST)):
    dv = DataValidation(type="list", formula1="=" + lst, allow_blank=False, showDropDown=False)
    dv.error, dv.errorTitle = "Pick a value from the list.", "Invalid choice"
    ws.add_data_validation(dv)
    dv.add(ws[ref])
SK = "$B$4&$B$5"
rev = XL(SK, RKEY, RR("revenue"))
put(ws, "A7", f'=$B$4&" in "&$B$5&": revenue Rs "&TEXT({rev},"#,##0")&" crore, EBITDA margin "&TEXT({XL(SK, RKEY, RR("ebitda_margin"))},"0.0%")&"."',
    bold=True, box=False)
EX = ["revenue", "ebitda", "ebitda_margin", "ebit_margin", "pat_margin", "pat_adj_margin", "roce", "roe", "de_ratio", "net_debt",
      "netdebt_ebitda", "icr", "cash_conversion", "ocf_ebitda", "capex_intensity", "rev_growth", "beds", "occupancy", "arpob", "alos"]
put(ws, "A9", "KPI", "header", bold=True)
put(ws, "B9", "Value", "header", bold=True)
put(ws, "C9", "Peer average, same year", "header", bold=True, wrap=True)
for i, k in enumerate(EX):
    r = 10 + i
    lab, rng, fmt, _ = KPI[k]
    fy_rng = OR_("fy") if rng.startswith("Ops") else RFY
    x = XL(SK, key_range(k), rng)
    put(ws, f"A{r}", lab)
    put(ws, f"B{r}", f'=IF({x}="","n/a",{x})', fmt=fmt, h="right")
    put(ws, f"C{r}", f'=IFERROR(AVERAGEIFS({rng},{fy_rng},$B$5),"n/a")', fmt=fmt, h="right")
H0 = 10 + len(EX) + 2
put(ws, f"A{H0 - 1}", "Rank against peers in the chosen year (rank 1 = best)", bold=True, box=False)
for j, h in enumerate(["Headline KPI", "Value", "Rank", "Out of", "Better is", "Summary line"]):
    put(ws, f"{L(1 + j)}{H0}", h, "header", bold=True)
HL = [("ebitda_margin", '"0.0%"'), ("pat_adj_margin", '"0.0%"'), ("roce", '"0.0%"'), ("roe", '"0.0%"'),
      ("netdebt_ebitda", '"0.00""x"""'), ("rev_growth", '"0.0%"')]
for i, (k, tf) in enumerate(HL):
    r = H0 + 1 + i
    lab, rng, fmt, d = KPI[k]
    x = XL(SK, RKEY, rng)
    put(ws, f"A{r}", lab)
    put(ws, f"B{r}", f'=IF({x}="","n/a",{x})', fmt=fmt, h="right")
    put(ws, f"E{r}", d, "input", h="center")
    base = f"({RFY}=$B$5)*ISNUMBER({rng})"
    better = f'($E{r}="Low")*SUMPRODUCT({base}*({rng}<B{r}))+($E{r}<>"Low")*SUMPRODUCT({base}*({rng}>B{r}))'
    put(ws, f"C{r}", f'=IF(B{r}="n/a","n/a",1+{better})', fmt="0", h="center")
    put(ws, f"D{r}", f"=SUMPRODUCT(({RFY}=$B$5)*ISNUMBER({rng}))", fmt="0", h="center")
    put(ws, f"F{r}", f'=IF(B{r}="n/a",A{r}&" not available for "&$B$5,A{r}&" "&TEXT(B{r},{tf})&", rank "&C{r}&" of "&D{r})')
    cf(ws, f"C{r}", f"C{r}=1", "input")
    cf(ws, f"C{r}", f"AND(ISNUMBER(C{r}),C{r}=D{r})", "flag")
put(ws, f"A{H0 + 8}", "ROCE and ROE need an opening balance, so they are n/a in the first year.", box=False, italic=True)
widths(ws, {"A": 30, "B": 14, "C": 14, "D": 9, "E": 10, "F": 48})
ws.freeze_panes = "A6"

# ================================================================= Scorecard
ws = S["Scorecard"]
title(ws, "Scorecard: weighted six-pillar performance score",
      "Each KPI is min-max scaled to 0–ScoreMax across the five chains (inverted where lower is better); "
      "a pillar is the average of its available KPI scores; total = SUMPRODUCT(weights, pillar scores).")
PILLARS = [("Profitability", 0.30, "EBITDA margin; adjusted PAT margin"), ("Returns", 0.20, "ROCE; ROE"),
           ("Growth", 0.15, "Revenue CAGR FY22–FY25 (cagr.csv)"), ("Operational efficiency", 0.15, "Occupancy; ARPOB"),
           ("Financial health", 0.10, "Net debt / EBITDA (lower is better); interest cover"), ("Cash quality", 0.10, "OCF / EBITDA")]
for j, h in enumerate(["Pillar", "Weight", "KPIs used"]):
    put(ws, f"{L(1 + j)}4", h, "header", bold=True)
for i, (p, w, kp) in enumerate(PILLARS):
    put(ws, f"A{5 + i}", p)
    put(ws, f"B{5 + i}", w, "input", fmt="0%", h="right")
    put(ws, f"C{5 + i}", kp)
W0, W1 = 5, 4 + len(PILLARS)
put(ws, f"A{W1 + 1}", "Total weight", bold=True)
put(ws, f"B{W1 + 1}", f"=SUM(B{W0}:B{W1})", fmt="0%", h="right")
put(ws, f"C{W1 + 1}", f'=IF(ABS(B{W1 + 1}-1)<=WeightTol,"OK: weights sum to 100%","CHECK: weights must sum to 100%")')
cf(ws, f"C{W1 + 1}", f'LEFT(C{W1 + 1},5)="CHECK"', "flag")
put(ws, f"A{W1 + 3}", "Score scale (max)")
put(ws, f"B{W1 + 3}", 100, "input", fmt="0", h="right")
put(ws, f"A{W1 + 4}", "Weight tolerance")
put(ws, f"B{W1 + 4}", 0.0001, "input", fmt="0.0000", h="right")
name("ScoreMax", f"Scorecard!$B${W1 + 3}")
name("WeightTol", f"Scorecard!$B${W1 + 4}")

SC = [("ebitda_margin", "Profitability"), ("pat_adj_margin", "Profitability"), ("roce", "Returns"), ("roe", "Returns"),
      ("cagr_22_25", "Growth"), ("occupancy", "Operational efficiency"), ("arpob", "Operational efficiency"),
      ("netdebt_ebitda", "Financial health"), ("icr", "Financial health"), ("ocf_ebitda", "Cash quality")]
CCOL = [L(4 + i) for i in range(len(COMPANIES))]   # D..H
CF0, CFL = CCOL[0], CCOL[-1]


def scorecard(top, mode, heading):
    put(ws, f"A{top}", heading, bold=True, size=12, box=False)
    hdr = top + 1
    for j, h in enumerate(["KPI value", "Pillar", "Better is"]):
        put(ws, f"{L(1 + j)}{hdr}", h, "header", bold=True)
    for i, c in enumerate(CCOL):
        put(ws, f"{c}{hdr}", f"={CO[i]}", "header", bold=True, h="center")
    k0 = hdr + 1
    for i, (k, p) in enumerate(SC):
        r = k0 + i
        lab = "Revenue CAGR FY22–FY25" if k == "cagr_22_25" else KPI[k][0]
        fmt = PCT if k == "cagr_22_25" else KPI[k][2]
        d = "High" if k == "cagr_22_25" else KPI[k][3]
        put(ws, f"A{r}", lab)
        put(ws, f"B{r}", f"=$A${W0 + [x[0] for x in PILLARS].index(p)}")
        put(ws, f"C{r}", d, "input", h="center")
        for c in CCOL:
            comp = f"{c}${hdr}"
            if k == "cagr_22_25":
                f = f"=INDEX({CAGR22},MATCH({comp},{CO_LIST},0))/PctScale"
            else:
                f = "=" + (BMV(k, comp) if mode == "fy" else BMA(k, comp))
            put(ws, f"{c}{r}", f, fmt=fmt, h="right")
    k1 = k0 + len(SC) - 1
    s_hdr = k1 + 2
    put(ws, f"A{s_hdr}", "Score (0 to ScoreMax)", "header", bold=True)
    put(ws, f"B{s_hdr}", "Pillar", "header", bold=True)
    put(ws, f"C{s_hdr}", "Better is", "header", bold=True)
    for i, c in enumerate(CCOL):
        put(ws, f"{c}{s_hdr}", f"={c}{hdr}", "header", bold=True, h="center")
    s0 = s_hdr + 1
    for i in range(len(SC)):
        r, v = s0 + i, k0 + i
        put(ws, f"A{r}", f"=A{v}")
        put(ws, f"B{r}", f"=B{v}")
        put(ws, f"C{r}", f"=C{v}")
        for c in CCOL:
            row = f"${CF0}{v}:${CFL}{v}"
            mn, mx = f"MIN({row})", f"MAX({row})"
            put(ws, f"{c}{r}", f'=IF(ISNUMBER({c}{v}),IF({mx}={mn},ScoreMax,IF($C{r}="Low",({mx}-{c}{v})/({mx}-{mn}),({c}{v}-{mn})/({mx}-{mn}))*ScoreMax),"")',
                fmt=SCORE, h="right")
    s1 = s0 + len(SC) - 1
    p_hdr = s1 + 2
    put(ws, f"A{p_hdr}", "Pillar score", "header", bold=True)
    put(ws, f"B{p_hdr}", "Weight", "header", bold=True)
    put(ws, f"C{p_hdr}", "", "header")
    for c in CCOL:
        put(ws, f"{c}{p_hdr}", f"={c}{hdr}", "header", bold=True, h="center")
    p0 = p_hdr + 1
    for i in range(len(PILLARS)):
        r = p0 + i
        put(ws, f"A{r}", f"=$A${W0 + i}")
        put(ws, f"B{r}", f"=$B${W0 + i}", fmt="0%", h="right")
        put(ws, f"C{r}", "")
        for c in CCOL:
            put(ws, f"{c}{r}", f'=IFERROR(AVERAGEIFS({c}${s0}:{c}${s1},$B${s0}:$B${s1},$A{r}),"")', fmt=SCORE, h="right")
    p1 = p0 + len(PILLARS) - 1
    tot, rk = p1 + 1, p1 + 2
    put(ws, f"A{tot}", "Weighted total score", bold=True)
    put(ws, f"A{rk}", "Rank", bold=True)
    for r in (tot, rk):
        put(ws, f"B{r}", "")
        put(ws, f"C{r}", "")
    for c in CCOL:
        put(ws, f"{c}{tot}", f"=SUMPRODUCT($B${W0}:$B${W1},{c}{p0}:{c}{p1})", fmt=SCORE, h="right", bold=True)
        put(ws, f"{c}{rk}", f"=_xlfn.RANK.EQ({c}{tot},${CF0}${tot}:${CFL}${tot},0)", fmt="0", h="center", bold=True)
    cf(ws, f"{CF0}{rk}:{CFL}{rk}", f"{CF0}{rk}=1", "input")
    cf(ws, f"{CF0}{rk}:{CFL}{rk}", f"{CF0}{rk}=MAX(${CF0}${rk}:${CFL}${rk})", "flag")
    put(ws, f"A{rk + 1}", "Note: a company with no occupancy disclosure (Narayana) is scored on the KPIs it reports: its operational "
                         "efficiency pillar is the ARPOB score alone, i.e. the pillar is rescaled to the available KPIs.",
        box=False, italic=True)
    return dict(hdr=hdr, p0=p0, p1=p1, tot=tot, rk=rk, end=rk + 1)


FYS = scorecard(W1 + 7, "fy", '="Scorecard, "&BenchYear')
AVS = scorecard(FYS["end"] + 3, "avg", '="Scorecard, average of each year except "&ExclYear&" (growth uses CAGR FY22–FY25 in both)"')
ws.freeze_panes = "D1"
widths(ws, {"A": 30, "B": 22, "C": 46, **{c: 12 for c in CCOL}})

# ================================================================= Sensitivity
ws = S["Sensitivity"]
title(ws, "Sensitivity", "(a) Does the #1 rank survive different weights?  (b) What does higher occupancy do to inpatient revenue?")
put(ws, "A3", '="(a) Weight scenarios, scored on the "&BenchYear&" pillar scores from Scorecard"', bold=True, box=False)
SCN = [("Base", None), ("Profitability-heavy", [0.50, 0.15, 0.10, 0.10, 0.10, 0.05]),
       ("Returns-heavy", [0.20, 0.40, 0.10, 0.10, 0.10, 0.10]), ("Growth-heavy", [0.20, 0.15, 0.35, 0.10, 0.10, 0.10]),
       ("Equal weights", "equal")]
put(ws, "A4", "Pillar", "header", bold=True)
for j, (sn, w) in enumerate(SCN):
    c = L(2 + j)
    put(ws, f"{c}4", sn, "header", bold=True, wrap=True, h="center")
    for i in range(len(PILLARS)):
        r = 5 + i
        if w is None:
            put(ws, f"{c}{r}", f"=Scorecard!$B${W0 + i}", fmt="0%", h="right")
        elif w == "equal":
            put(ws, f"{c}{r}", f"=1/COUNTA($A$5:$A${4 + len(PILLARS)})", fmt="0.0%", h="right")
        else:
            put(ws, f"{c}{r}", w[i], "input", fmt="0%", h="right")
for i in range(len(PILLARS)):
    put(ws, f"A{5 + i}", f"=Scorecard!$A${W0 + i}")
SW1 = 4 + len(PILLARS)
put(ws, f"A{SW1 + 1}", "Total weight", bold=True)
put(ws, f"A{SW1 + 2}", "Weights check", bold=True)
for j in range(len(SCN)):
    c = L(2 + j)
    put(ws, f"{c}{SW1 + 1}", f"=SUM({c}5:{c}{SW1})", fmt="0%", h="right")
    put(ws, f"{c}{SW1 + 2}", f'=IF(ABS({c}{SW1 + 1}-1)<=WeightTol,"OK","CHECK")', h="center")
    cf(ws, f"{c}{SW1 + 2}", f'{c}{SW1 + 2}="CHECK"', "flag")
put(ws, "H4", "Base links to the Scorecard weights; Equal = 1 / number of pillars; the other scenarios are yellow inputs.",
    box=False, italic=True)
PB = f"Scorecard!${CF0}${FYS['p0']}:${CFL}${FYS['p1']}"
PH = f"Scorecard!${CF0}${FYS['hdr']}:${CFL}${FYS['hdr']}"
T0 = SW1 + 5
put(ws, f"A{T0 - 1}", "Weighted score by scenario", bold=True, box=False)
put(ws, f"A{T0}", "Company", "header", bold=True)
R_0 = T0 + len(COMPANIES) + 3
put(ws, f"A{R_0 - 1}", "Rank by scenario (1 = best)", bold=True, box=False)
put(ws, f"A{R_0}", "Company", "header", bold=True)
for j, (sn, _) in enumerate(SCN):
    c = L(2 + j)
    put(ws, f"{c}{T0}", f"={c}4", "header", bold=True, wrap=True, h="center")
    put(ws, f"{c}{R_0}", f"={c}4", "header", bold=True, wrap=True, h="center")
    for i in range(len(COMPANIES)):
        r, rr_ = T0 + 1 + i, R_0 + 1 + i
        put(ws, f"{c}{r}", f"=SUMPRODUCT({c}$5:{c}${SW1},INDEX({PB},0,MATCH($A{r},{PH},0)))", fmt=SCORE, h="right")
        put(ws, f"{c}{rr_}", f"=_xlfn.RANK.EQ({c}{r},{c}${T0 + 1}:{c}${T0 + len(COMPANIES)},0)", fmt="0", h="center")
    rng = f"{c}{R_0 + 1}:{c}{R_0 + len(COMPANIES)}"
    cf(ws, rng, f"{c}{R_0 + 1}=1", "input")
    cf(ws, rng, f"{c}{R_0 + 1}=MAX({c}${R_0 + 1}:{c}${R_0 + len(COMPANIES)})", "flag")
for i in range(len(COMPANIES)):
    put(ws, f"A{T0 + 1 + i}", f"={CO[i]}", bold=True)
    put(ws, f"A{R_0 + 1 + i}", f"={CO[i]}", bold=True)
TOPR = R_0 + len(COMPANIES) + 1
put(ws, f"A{TOPR}", "Ranked #1", bold=True)
LASTC = L(1 + len(SCN))
for j in range(len(SCN)):
    c = L(2 + j)
    put(ws, f"{c}{TOPR}", f"=INDEX($A${R_0 + 1}:$A${R_0 + len(COMPANIES)},MATCH(1,{c}{R_0 + 1}:{c}{R_0 + len(COMPANIES)},0))",
        h="center", bold=True)
put(ws, f"A{TOPR + 1}", "Is the #1 rank robust?", bold=True)
put(ws, f"B{TOPR + 1}", f'=IF(COUNTIF(B{TOPR}:{LASTC}{TOPR},B{TOPR})=COLUMNS(B{TOPR}:{LASTC}{TOPR}),"Yes: "&B{TOPR}&" is #1 under every scenario","No: #1 changes with the weights")')
cf(ws, f"B{TOPR + 1}", f'LEFT(B{TOPR + 1},2)="No"', "flag")

# (b) revenue sensitivity
B0 = TOPR + 4
put(ws, f"A{B0}", '="(b) Inpatient revenue proxy = beds x occupancy x ARPOB x days / Rs per crore, "&BenchYear', bold=True, box=False)
SENS_IN = [("OccUplift", "Occupancy uplift (percentage points)", 5, "0.0"), ("DaysPerYear", "Days per year", 365, "0"),
           ("RsPerCrore", "Rupees per crore", 10000000, "#,##0"), ("MaxOcc", "Maximum possible occupancy", 1, "0%")]
for i, (n, d, v, f) in enumerate(SENS_IN):
    r = B0 + 1 + i
    put(ws, f"A{r}", d)
    put(ws, f"B{r}", v, "input", fmt=f, h="right")
    name(n, f"Sensitivity!$B${r}")
H = B0 + 6
HEAD = ["Company", "Beds", "Occupancy", "ARPOB (Rs/day)", "Proxy inpatient revenue (Rs cr)", "Reported revenue (Rs cr)",
        "Proxy as % of reported", "Revised occupancy", "Revised proxy (Rs cr)", "Change (Rs cr)", "Change as % of reported revenue", "Flag"]
for j, h in enumerate(HEAD):
    put(ws, f"{L(1 + j)}{H}", h, "header", bold=True, wrap=True, h="center")
for i in range(len(COMPANIES)):
    r = H + 1 + i
    k = f"$A{r}&BenchYear"
    put(ws, f"A{r}", f"={CO[i]}", bold=True)
    put(ws, f"B{r}", "=" + XL(k, OKEY, OR_("beds")), fmt=INT, h="right")
    put(ws, f"C{r}", f'=IF({XL(k, OKEY, OR_("occupancy"))}="","n/a",{XL(k, OKEY, OR_("occupancy"))})', fmt=PCT, h="right")
    put(ws, f"D{r}", "=" + XL(k, OKEY, OR_("arpob")), fmt=INT, h="right")
    put(ws, f"E{r}", f'=IF(C{r}="n/a","n/a",B{r}*C{r}*D{r}*DaysPerYear/RsPerCrore)', fmt=CR, h="right")
    put(ws, f"F{r}", "=" + XL(k, RKEY, RR("revenue")), fmt=CR, h="right")
    put(ws, f"G{r}", f'=IF(C{r}="n/a","n/a",E{r}/F{r})', fmt=PCT, h="right")
    put(ws, f"H{r}", f'=IF(C{r}="n/a","n/a",C{r}+OccUplift/PctScale)', fmt=PCT, h="right")
    put(ws, f"I{r}", f'=IF(C{r}="n/a","n/a",B{r}*H{r}*D{r}*DaysPerYear/RsPerCrore)', fmt=CR, h="right")
    put(ws, f"J{r}", f'=IF(C{r}="n/a","n/a",I{r}-E{r})', fmt=CR, h="right")
    put(ws, f"K{r}", f'=IF(C{r}="n/a","n/a",J{r}/F{r})', fmt=PCT, h="right")
    put(ws, f"L{r}", f'=IF(C{r}="n/a","Skipped: occupancy not disclosed",IF(H{r}>MaxOcc,"Above maximum occupancy",""))')
    cf(ws, f"L{r}", f'L{r}<>""', "flag")
put(ws, f"A{H + len(COMPANIES) + 2}", "The proxy is a rough cross-check, not a forecast: bed counts and ARPOB definitions differ by chain (beds may include "
                                     "non-operational or managed beds), so it can sit above or below reported revenue. Read the change, not the level.",
    box=False, italic=True)
ws.row_dimensions[4].height = 32
ws.row_dimensions[H].height = 48
widths(ws, {"A": 26, **{L(2 + j): 13 for j in range(11)}, "L": 30})

# ================================================================= Data_Checks
ws = S["Data_Checks"]
title(ws, "Data_Checks: integrity of Raw_Data and recomputation against the Python results")
put(ws, "A3", "Overall status", "header", bold=True)
for j, h in enumerate(["Check", "Result", "Expected", "Status"]):
    put(ws, f"{L(1 + j)}6", h, "header", bold=True)
checks = [
    ("Row count", f"=COUNTA({RAW('company')})", "=ExpCompanies*ExpYears", "eq"),
    ("Distinct companies", f"=SUMPRODUCT(1/COUNTIF({RAW('company')},{RAW('company')}))", "=ExpCompanies", "eq"),
]
for i in range(len(COMPANIES)):
    checks.append((f'="Years for "&{CO[i]}', f"=COUNTIFS({RAW('company')},{CO[i]})", "=ExpYears", "eq"))
checks.append(("Duplicate company&fy keys", f"=SUMPRODUCT(--(COUNTIF({RAWKEY},{RAWKEY})>1))", "=0", "eq"))
r = 7
for lab, res, exp, _ in checks:
    put(ws, f"A{r}", lab)
    put(ws, f"B{r}", res, fmt="0", h="right")
    put(ws, f"C{r}", exp, fmt="0", h="right")
    put(ws, f"D{r}", f'=IF(B{r}=C{r},"OK","CHECK")', h="center")
    r += 1
# CAGR recomputation
for i in range(len(COMPANIES)):
    for lbl, rng in (("FY21–FY25", CAGR21), ("FY22–FY25", CAGR22)):
        s_fy = YEARS[0] if lbl.startswith("FY21") else YEARS[1]
        e_fy = YEARS[-1]
        put(ws, f"A{r}", f'="Revenue CAGR {lbl}, "&{CO[i]}&" (model vs cagr.csv, pp)"')
        rev_s = XL(f'{CO[i]}&"{s_fy}"', RKEY, RR("revenue"))
        rev_e = XL(f'{CO[i]}&"{e_fy}"', RKEY, RR("revenue"))
        yrs = f'(VALUE(RIGHT("{e_fy}",4))-VALUE(RIGHT("{s_fy}",4)))'
        put(ws, f"B{r}", f"=ABS((({rev_e}/{rev_s})^(1/{yrs})-1)*PctScale-INDEX({rng},MATCH({CO[i]},{CO_LIST},0)))", fmt="0.0000", h="right")
        put(ws, f"C{r}", "=Tol", fmt="0.00", h="right")
        put(ws, f"D{r}", f'=IF(B{r}<=C{r},"OK","CHECK")', h="center")
        r += 1
SUMROW = r
CHK0 = 7
# recomputation table (filled below), summary rows here
RT0 = SUMROW + 8 + len(RAW_FIELDS) + 4   # recompute table header row
RD0, RD1 = RT0 + 1, RT0 + N
for lab, col in (("EBITDA margin: max |model − Python| (pp)", "E"), ("ROCE: max |model − Python| (pp)", "H"),
                 ("D/E: max |model − Python| (x)", "K")):
    put(ws, f"A{r}", lab)
    put(ws, f"B{r}", f"=MAX({col}{RD0}:{col}{RD1})", fmt="0.0000", h="right")
    put(ws, f"C{r}", "=Tol", fmt="0.00", h="right")
    put(ws, f"D{r}", f'=IF(AND(B{r}<=C{r},COUNTIF({col}{RD0}:{col}{RD1},"MISMATCH")=0),"OK","CHECK")', h="center")
    r += 1
CHK1 = r - 1
cf(ws, f"D{CHK0}:D{CHK1}", f'D{CHK0}="CHECK"', "flag")
put(ws, "B3", f'=IF(COUNTIF(D{CHK0}:D{CHK1},"CHECK")=0,"OK","CHECK")', h="center", bold=True)
cf(ws, "B3", 'B3="CHECK"', "flag")
put(ws, "C3", f'=COUNTIF(D{CHK0}:D{CHK1},"OK")&" of "&ROWS(D{CHK0}:D{CHK1})&" checks OK"')
# missing values
MV = CHK1 + 3
put(ws, f"A{MV - 1}", "Missing values per Raw_Data column (light red = has blanks; expected for disclosures that are not reported)",
    bold=True, box=False)
put(ws, f"A{MV}", "Column", "header", bold=True)
put(ws, f"B{MV}", "Missing", "header", bold=True)
put(ws, f"C{MV}", "Rows", "header", bold=True)
for i, (s, h, _) in enumerate(RAW_FIELDS):
    rr_ = MV + 1 + i
    put(ws, f"A{rr_}", h)
    put(ws, f"B{rr_}", f"=COUNTBLANK({RAW(s)})", fmt="0", h="right")
    put(ws, f"C{rr_}", f"=ROWS({RAW(s)})", fmt="0", h="right")
    cf(ws, f"B{rr_}", f"B{rr_}>0", "flag")
assert MV + len(RAW_FIELDS) + 3 <= RT0
# recomputation table
put(ws, f"A{RT0 - 1}", "Recomputation: model ratios (Ratios sheet, x PctScale for %) vs the Python values in Raw_Data ref_ columns",
    bold=True, box=False)
RHEAD = ["Company", "FY", "EBITDA margin model (pp)", "EBITDA margin Python (pp)", "Diff", "ROCE model (pp)", "ROCE Python (pp)",
         "Diff", "D/E model (x)", "D/E Python (x)", "Diff"]
for j, h in enumerate(RHEAD):
    put(ws, f"{L(1 + j)}{RT0}", h, "header", bold=True, wrap=True, h="center")
for i in range(N):
    rr_ = RD0 + i
    k = f"$A{rr_}&$B{rr_}"
    put(ws, f"A{rr_}", f"=Raw_Data!A{R0 + i}")
    put(ws, f"B{rr_}", f"=Raw_Data!B{R0 + i}")
    for (m, ref, scale), (cm, cp, cd) in zip(
            [("ebitda_margin", "ebitda_margin", True), ("roce", "roce", True), ("de_ratio", "de_ratio", False)],
            [("C", "D", "E"), ("F", "G", "H"), ("I", "J", "K")]):
        mv = XL(k, RKEY, RR(m))
        pv = XL(k, RAWKEY, RAW(ref))
        put(ws, f"{cm}{rr_}", f'=IF({mv}="","",{mv}{"*PctScale" if scale else ""})', fmt=REF, h="right")
        put(ws, f"{cp}{rr_}", f'=IF({pv}="","",{pv})', fmt=REF, h="right")
        put(ws, f"{cd}{rr_}", f'=IF(AND({cm}{rr_}="",{cp}{rr_}=""),0,IF(OR({cm}{rr_}="",{cp}{rr_}=""),"MISMATCH",ABS({cm}{rr_}-{cp}{rr_})))',
            fmt="0.000000", h="right")
        cf(ws, f"{cd}{rr_}", f'OR({cd}{rr_}="MISMATCH",AND(ISNUMBER({cd}{rr_}),{cd}{rr_}>Tol))', "flag")
ws.row_dimensions[RT0].height = 45
widths(ws, {"A": 52, "B": 12, "C": 14, "D": 14, "E": 11, "F": 12, "G": 12, "H": 11, "I": 12, "J": 12, "K": 11})
ws.freeze_panes = "A4"

# ---------------------------------------------------------------- workbook settings
wb.calculation.fullCalcOnLoad = True
wb.active = 0
OUT.parent.mkdir(exist_ok=True)
wb.save(OUT)
print(f"Saved {OUT.relative_to(ROOT)}")
