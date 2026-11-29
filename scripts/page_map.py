"""Build a page map: which page of each annual report holds each consolidated statement / key note.
Usage: python scripts/page_map.py  (run from project root). Needs pdftotext (poppler) on PATH.
Output: data/raw/page_map.csv"""
import subprocess, re, csv, sys, os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
TARGETS = {
 "PL":  r"consolidated statement of profit (and|&) loss",
 "BS":  r"consolidated balance sheet",
 "CF":  r"consolidated (statement of )?cash ?flows?( statement)?",
 "SEGMENT": r"segment (information|reporting)|operating segments",
 "BORROWINGS": r"^\s*\d{1,2}[a-z]?\s*\.?\s*(non-current |current )?borrowings",
 "LEASES": r"lease liabilities",
 "EXCEPTIONAL": r"exceptional items?",
 "MDA_OPS": r"occupancy|arpob|average revenue per occupied bed",
}
NUM = re.compile(r"\(?\d{1,3}(,\d{2,3})+(\.\d+)?\)?|\b\d+\.\d{2}\b")
def pages(pdf):
    t = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, errors="ignore").stdout
    return t.split("\f")
def score(page):  # numeric density = table-like page
    return len(NUM.findall(page))
rows = []
files = sorted(glob.glob(os.path.join(RAW, "*", "*_AR.pdf")) + glob.glob(os.path.join(RAW, "*", "*_RHP.pdf")))
only = sys.argv[1:]  # optional company filter
for f in files:
    name = os.path.basename(f)
    if only and not any(name.startswith(o) for o in only): continue
    pg = pages(f)
    # consolidated statements usually sit after the auditor's report on consolidated FS
    consol_start = next((i for i, p in enumerate(pg) if re.search(r"independent auditors?'? ?report", p, re.I) and re.search(r"consolidated financial statements", p, re.I)), 0)
    rec = {"file": name, "pages": len(pg), "consol_section_from": consol_start + 1}
    for key, pat in TARGETS.items():
        rx = re.compile(pat, re.I | re.M)
        cands = []
        for i, p in enumerate(pg):
            head = "\n".join(p.strip().splitlines()[:12])
            hit_head = rx.search(head)
            if key in ("PL", "BS", "CF"):
                if hit_head and i >= consol_start: cands.append((score(p), i + 1))
            elif key == "MDA_OPS":
                if rx.search(p) and i < consol_start: cands.append((len(rx.findall(p)), i + 1))
            else:
                if rx.search(p) and i >= consol_start: cands.append((score(p) + (50 if hit_head else 0), i + 1))
        cands.sort(reverse=True)
        rec[key] = cands[0][1] if cands else ""
        rec[key + "_alt"] = ";".join(str(c[1]) for c in cands[1:4])
        text_ok = sum(len(p.strip()) for p in pg) > 2000 * max(1, len(pg) // 10)
    rec["text_layer"] = "OK" if sum(len(p.strip()) for p in pg) / max(1, len(pg)) > 300 else "SCANNED? check"
    rows.append(rec); print(name, {k: rec[k] for k in ("pages", "PL", "BS", "CF", "SEGMENT", "text_layer")}, flush=True)
out = os.path.join(RAW, "page_map.csv")
exists = os.path.exists(out) and only
with open(out, "a" if exists else "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    if not exists: w.writeheader()
    w.writerows(rows)
print("saved", out)
