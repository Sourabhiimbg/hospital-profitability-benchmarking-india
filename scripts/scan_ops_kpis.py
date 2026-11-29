"""Scan Q4 investor decks (and annual-report MD&A pages) for hospital operating KPIs.
Writes candidate lines with page numbers to data/raw/extraction/ops_kpi_candidates.csv for analyst confirmation."""
import subprocess, re, csv, glob, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RAW = os.path.join(ROOT, "data", "raw")
KPI = {"occupancy": r"occupancy|\bocc\.?\b|occupied beds", "arpob": r"arpob|revenue per occupied bed|average revenue per", "beds": r"operational beds|bed capacity|census beds|operating beds|no\.? of beds|\bbeds\b",
       "alos": r"\balos\b|average length of stay", "ip_volume": r"in-?patient (volume|admissions|discharges)|ip volume|ip discharges|admissions", "op_volume": r"out-?patient|op volume|op footfall"}
rows = []
for f in sorted(glob.glob(os.path.join(RAW, "*", "*_Q4Deck.pdf"))):
    co, fy = os.path.basename(f).split("_")[:2]
    pages = subprocess.run(["pdftotext", "-layout", f, "-"], capture_output=True, text=True, errors="ignore").stdout.split("\f")
    for i, p in enumerate(pages, 1):
        for ln in p.splitlines():
            s = re.sub(r"\s{2,}", "  ", ln.strip())
            if not re.search(r"\d", s) or len(s) > 220: continue
            for k, rx in KPI.items():
                if re.search(rx, s, re.I):
                    rows.append([co, fy, k, i, s[:200]])
out = os.path.join(RAW, "extraction", "ops_kpi_candidates.csv")
with open(out, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["company", "fy", "kpi", "deck_page", "line"]); w.writerows(rows)
from collections import Counter
c = Counter((r[0], r[1], r[2]) for r in rows)
for co in ["Apollo", "Fortis", "Max", "Narayana", "Medanta"]:
    for fy in ["FY2021", "FY2022", "FY2023", "FY2024", "FY2025"]:
        line = {k: c.get((co, fy, k), 0) for k in KPI}
        if sum(line.values()): print(co, fy, line)
print("saved", out, len(rows), "candidate lines")
