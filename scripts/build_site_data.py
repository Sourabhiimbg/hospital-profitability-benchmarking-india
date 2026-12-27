"""Build docs/data.js for the project website.

Reads (never writes) the clean data and writes one JavaScript file:
    window.SITE_DATA = {...}
A .js file rather than .json so docs/index.html also works when opened
straight from disk (file://), where browsers block fetch().

Inputs
    data/clean/analysis_table.csv   25 company-years x 77 columns (from 02_analysis)
    data/clean/cagr.csv             revenue CAGR per company
    data/raw/extraction/combined_long.csv   count of extracted figures
    outputs/sql/validation.csv      SQL vs Python checks (from 03_sql)
    data/hospitals.db               company names, payer-mix basis (opened read-only)

Usage (from the project root):
    python scripts/build_site_data.py
"""
from __future__ import annotations

import json
import math
import sqlite3
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "docs" / "data.js"

YEARS = ["FY2021", "FY2022", "FY2023", "FY2024", "FY2025"]

# Columns published per company-year (site name -> analysis_table column)
FIELDS = {
    "revenue": "revenue",
    "ebitda": "ebitda",
    "ebitda_margin": "ebitda_margin",
    "ebit_margin": "ebit_margin",
    "pat": "pat",
    "pat_adj": "pat_adj",
    "pat_margin": "pat_margin",
    "pat_adj_margin": "pat_adj_margin",
    "roce": "roce",
    "roe": "roe",
    "de_ratio": "de_ratio",
    "gross_debt": "gross_debt",
    "net_debt": "net_debt",
    "netdebt_ebitda": "netdebt_ebitda",
    "icr": "icr",
    "cash_conversion": "cash_conversion",
    "ocf_ebitda": "ocf_ebitda",
    "capex_intensity": "capex_intensity",
    "rev_growth": "rev_growth",
    "beds": "beds",
    "occupancy_pct": "occupancy_pct",
    "arpob_per_day": "arpob_per_day",
    "alos_days": "alos_days",
    "lease_liab": "lease_liab",
    "emp_cost_pct": "emp_cost_pct",
}
PAYER = ["cash_pct", "insurance_pct", "govt_pct", "intl_pct"]


def clean(v, nd=4):
    """NaN/inf -> None (JSON null); floats rounded to keep the file small."""
    if v is None:
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        if math.isnan(v) or math.isinf(v):
            return None
        return round(float(v), nd)
    return v


def corr(df: pd.DataFrame, x: str, y: str) -> dict:
    """Same as corr_test() in 02_analysis: drop rows missing x or y, then Pearson + Spearman."""
    d = df[[x, y, "company"]].dropna()
    r, p = stats.pearsonr(d[x], d[y])
    rho, p_s = stats.spearmanr(d[x], d[y])
    return {"x": x, "y": y, "n": int(len(d)),
            "pearson_r": clean(r), "pearson_p": clean(p),
            "spearman_rho": clean(rho), "spearman_p": clean(p_s)}


def main() -> None:
    a = pd.read_csv(CLEAN / "analysis_table.csv")
    assert a.shape == (25, 77), f"analysis_table.csv is {a.shape}, expected (25, 77)"
    a = a.sort_values(["company", "fy"]).reset_index(drop=True)

    # Recomputed here as defined in the brief (and checked against the CSV columns)
    a["emp_cost_pct_chk"] = a["employee_cost"] / a["revenue"] * 100
    a["occ_change_chk"] = a.groupby("company")["occupancy_pct"].diff()
    for col in ("emp_cost_pct", "occ_change"):
        diff = (a[col] - a[f"{col}_chk"]).abs().max()
        assert (a[col].isna() == a[f"{col}_chk"].isna()).all() and (np.isnan(diff) or diff < 1e-9), col
    a["emp_cost_pct"] = a["emp_cost_pct_chk"]
    a["occ_change"] = a["occ_change_chk"]

    cagr = pd.read_csv(CLEAN / "cagr.csv")

    con = sqlite3.connect(f"file:{(ROOT / 'data' / 'hospitals.db').as_posix()}?mode=ro", uri=True)
    names = pd.read_sql("SELECT company_id, company_name, listed_name FROM companies", con)
    basis = pd.read_sql("SELECT company_id, fy, basis, cash_incl_intl, other_pct FROM payer_mix", con)
    con.close()

    companies = sorted(a["company"].unique())
    assert len(companies) == 5 and sorted(a["fy"].unique()) == YEARS

    # ---------------- hypothesis tests ----------------
    no21 = a[a["fy"] != "FY2021"]
    fy23_25 = a[a["fy"].isin(["FY2023", "FY2024", "FY2025"])]
    fy25 = a[a["fy"] == "FY2025"]
    tests = {
        "H1a": (a, "occupancy_pct", "revenue", "all years"),
        "H1b": (a, "occ_change", "rev_growth", "all years"),
        "H1c": (a[a["fy"] != "FY2022"], "occ_change", "rev_growth", "excluding FY2022"),
        "H2_arpob": (a, "arpob_per_day", "ebitda_margin", "all years"),
        "H2_occupancy": (a, "occupancy_pct", "ebitda_margin", "all years"),
        "H2_empcost": (a, "emp_cost_pct", "ebitda_margin", "all years"),
        "H3_netdebt": (no21, "ocf_ebitda", "netdebt_ebitda", "excluding FY2021"),
        "H3_icr": (no21, "ocf_ebitda", "icr", "excluding FY2021"),
        "H4": (fy23_25, "rev_growth", "pat_adj_margin", "FY2023-FY2025"),
        "H5_occupancy": (a, "occupancy_pct", "roce", "rows with ROCE"),
        "H5_arpob": (a, "arpob_per_day", "roce", "rows with ROCE"),
        "H6_govt": (fy25, "govt_pct", "arpob_per_day", "FY2025 only"),
        "H6_intl": (fy25, "intl_pct", "arpob_per_day", "FY2025 only"),
    }
    hyp = {}
    for key, (d, x, y, scope) in tests.items():
        hyp[key] = {**corr(d, x, y), "scope": scope}

    # ---------------- per company-year rows ----------------
    rows = []
    for _, r in a.iterrows():
        rows.append({"company": r["company"], "fy": r["fy"],
                     **{k: clean(r[c]) for k, c in FIELDS.items()}})

    payer = []
    for _, r in fy25.iterrows():
        b = basis[(basis.company_id == r["company"]) & (basis.fy == "FY2025")]
        payer.append({"company": r["company"], **{k: clean(r[k]) for k in PAYER},
                      "other_pct": clean(b["other_pct"].iloc[0]) if len(b) else None,
                      "basis": b["basis"].iloc[0] if len(b) else None,
                      "cash_incl_intl": b["cash_incl_intl"].iloc[0] if len(b) else None})

    # ---------------- facts quoted in the text ----------------
    max23 = a[(a.company == "Max") & (a.fy == "FY2023")].iloc[0]
    val = pd.read_csv(ROOT / "outputs" / "sql" / "validation.csv")
    long = pd.read_csv(ROOT / "data" / "raw" / "extraction" / "combined_long.csv")

    data = {
        "meta": {
            "generated": date.today().isoformat(),
            "source": "data/clean/analysis_table.csv, data/clean/cagr.csv",
            "years": YEARS,
            "companies": companies,
            "company_years": int(len(a)),
            "unit": "Rs crore",
        },
        "companies": {r.company_id: {"name": r.company_name, "listed_name": r.listed_name}
                      for r in names.itertuples()},
        "rows": rows,
        "cagr": {r.company: {"cagr_21_25": clean(r.cagr_21_25), "cagr_22_25": clean(r.cagr_22_25)}
                 for r in cagr.itertuples()},
        "payer_mix_fy2025": payer,
        "hypotheses": hyp,
        "facts": {
            "max_fy23_tax_credit": clean(max23["pat"] - max23["pat_adj"], 1),
            "max_fy23_pat_margin": clean(max23["pat_margin"]),
            "max_fy23_pat_adj_margin": clean(max23["pat_adj_margin"]),
            "extracted_figures": int(len(long)),
            "sql_checks_total": int(len(val)),
            "sql_checks_passed": int((val["result"] == "PASS").sum()),
            "occupancy_not_disclosed": sorted(a.groupby("company")["occupancy_pct"]
                                              .apply(lambda s: s.isna().all()).pipe(lambda s: s[s].index)),
        },
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    js = ("// Generated by scripts/build_site_data.py - do not edit by hand.\n"
          f"window.SITE_DATA = {json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False)};\n")
    OUT.write_text(js, encoding="utf-8")

    # ---------------- printout for checking against 02_analysis ----------------
    print(f"Wrote {OUT.relative_to(ROOT)}  ({OUT.stat().st_size / 1024:.1f} KB, {len(rows)} company-years)\n")
    t = pd.DataFrame([{"test": k, "x": v["x"], "y": v["y"], "scope": v["scope"], "n": v["n"],
                       "pearson_r": v["pearson_r"], "p": v["pearson_p"],
                       "spearman_rho": v["spearman_rho"], "p_s": v["spearman_p"]} for k, v in hyp.items()])
    print(t.to_string(index=False, formatters={c: "{:.2f}".format for c in ["pearson_r", "spearman_rho"]}
                      | {c: "{:.3f}".format for c in ["p", "p_s"]}))
    f = data["facts"]
    print(f"\nMax FY23 tax credit: {f['max_fy23_tax_credit']} cr | extracted figures: {f['extracted_figures']}"
          f" | SQL checks: {f['sql_checks_passed']}/{f['sql_checks_total']}"
          f" | occupancy not disclosed: {f['occupancy_not_disclosed']}")


if __name__ == "__main__":
    main()
