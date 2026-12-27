"""Combine per-report extraction CSVs into one long dataset.
- Primary value = the year's own annual report.
- Gap fill = prior-year column of the next year's report (flagged).
- Restatement: if next year's comparative differs by >1%, the RESTATED value is used (comparable across years) and the original is kept in the flag.
Writes data/raw/extraction/combined_long.csv and restatements.csv, and rebuilds Figure_Log in source_log.xlsx."""
import csv, glob, os, openpyxl
from openpyxl.styles import Font
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); EX = os.path.join(ROOT, "data", "raw", "extraction")
own, prior, page = {}, {}, {}
for f in glob.glob(os.path.join(EX, "*_FY20??.csv")):
    for r in csv.DictReader(open(f)):
        k = (r["company"], r["fy"], r["metric"]); st = r["statement"]
        if r["value_current"]: own[k] = (float(r["value_current"]), st, r["pdf_page"])
        if r["value_prior_year"]:
            py = "FY%d" % (int(r["fy"][2:]) - 1); prior[(r["company"], py, r["metric"])] = (float(r["value_prior_year"]), st, r["pdf_page"], r["fy"])
for (co_, fy_, m_), v_ in list(own.items()):   # PAT fallback: continuing-ops 'Profit after tax' only if no 'Profit for the year'
    if m_ == "pat_after_tax" and (co_, fy_, "pat") not in own: own[(co_, fy_, "pat")] = v_
own = {k: v for k, v in own.items() if k[2] != "pat_after_tax"}; prior = {k: v for k, v in prior.items() if k[2] != "pat_after_tax"}
keys = sorted(set(own) | set(prior))
out, rest = [], []
for k in keys:
    co, fy, m = k
    if int(fy[2:]) < 2021: continue
    if k in own:
        v, st, pg = own[k]; src = f"{co} {fy} AR p.{pg}"; flag = ""
        if k in prior:
            pv = prior[k][0]
            if abs(v - pv) > max(1, abs(v) * 0.01):
                rest.append([co, fy, m, v, pv, round(pv - v, 2), f"restated in {prior[k][3]} AR"])
                flag = f"Restated value used (from {prior[k][3]} AR); originally reported {v}"
                v, src = pv, f"{co} {prior[k][3]} AR p.{prior[k][2]} (prior-year column, restated)"
    else:
        v, st, pg, nfy = prior[k]; src = f"{co} {nfy} AR p.{pg} (prior-year column)"; flag = "Filled from next year's comparatives"
    out.append([co, fy, st, m, round(v, 2), "Rs crore", src, flag])
with open(os.path.join(EX, "combined_long.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["company", "fy", "statement", "metric", "value", "unit", "source", "flag"]); w.writerows(out)
with open(os.path.join(EX, "restatements.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["company", "fy", "metric", "as_reported", "as_restated_next_year", "difference", "note"]); w.writerows(rest)
# rebuild Figure_Log
wb = openpyxl.load_workbook(os.path.join(ROOT, "data", "raw", "source_log.xlsx")); ws = wb["Figure_Log"]
ws.delete_rows(2, ws.max_row)
docid = {(r[1], r[2]): r[0] for r in wb["Document_Register"].iter_rows(min_row=2, values_only=True) if r[3] == "Annual Report"}
stmap = {"PL": "P&L", "BS": "Balance Sheet", "CF": "Cash Flow"}
for i, (co, fy, st, m, v, u, src, flag) in enumerate(out, 1):
    srcfy = src.split()[1]; pg = src.split("p.")[1].split()[0]
    ws.append([f"S{i:04d}", co, fy, stmap.get(st, st), m, v, "₹ crore", "Consolidated", docid.get((co, srcfy)), int(pg), "2026-11-29",
               ("Auto-extracted; " + (flag or "checks passed") + "; verify=pending")])
    for c in ws[ws.max_row]: c.font = Font(name="Arial", size=10, color="C00000" if flag else "000000")
wb.save(os.path.join(ROOT, "data", "raw", "source_log.xlsx"))
cos = sorted({k[0] for k in keys}); 
print("rows:", len(out), "| filled from comparatives:", sum(1 for r in out if r[7].startswith("Filled")), "| restatements:", len(rest))
for co in cos:
    print(co, {fy: sum(1 for r in out if r[0] == co and r[1] == fy) for fy in ["FY2021", "FY2022", "FY2023", "FY2024", "FY2025"]})
