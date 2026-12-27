"""Extract consolidated P&L, Balance Sheet and Cash Flow line items from an annual report
using the page map, convert to Rs crore, run tie-out checks, and write a long-format CSV.
Usage: python scripts/extract_financials.py Apollo_FY2025_AR.pdf [PL=157 BS=157 CF=159]
Output: data/raw/extraction/<Company>_<FY>.csv  (+ printed checks)"""
import subprocess, re, csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
NUM = r"\(?-?[\d,]+(?:\.\d+)?\)?|(?<!\w)-(?!\w)"
def to_num(t):
    t = t.strip()
    if not re.search(r"\d", t) and t != "-": raise ValueError(t)
    if t == "-": return 0.0
    neg = t.startswith("(") or t.startswith("-")
    v = float(t.strip("()-").replace(",", ""))
    return -v if neg else v
def page_text(pdf, p):
    info = subprocess.run(["pdfinfo", "-f", str(p), "-l", str(p), pdf], capture_output=True, text=True).stdout
    m = re.search(r"Page\s+%d size:\s+([\d.]+) x ([\d.]+)" % p, info)
    w, h = (float(m.group(1)), float(m.group(2))) if m else (600, 800)
    def run(x, W):
        return subprocess.run(["pdftotext", "-layout", "-r", "72", "-f", str(p), "-l", str(p), "-x", str(int(x)), "-y", "0",
                               "-W", str(int(W)), "-H", str(int(h)), pdf, "-"], capture_output=True, text=True, errors="ignore").stdout
    if w > h * 1.15:   # two-page spread: read left and right halves separately
        return run(0, w / 2) + "\n" + run(w / 2, w / 2)
    return run(0, w)
def unit_factor(txt):
    t = txt.lower()
    hits = re.findall(r"(?:in|amounts?|figures?)[^\n()]{0,25}?\b(lakhs?|lacs?|millions?|crores?)\b", t)
    if not hits: return None, "UNKNOWN"
    u = max(set(hits), key=hits.count)
    if u.startswith("lak") or u.startswith("lac"): return 0.01, "lakh"
    if u.startswith("mill"): return 0.1, "million"
    return 1.0, "crore"
END = r"(\s*\((?![\d,.\s-]+\))[^)]*\))?(\s*=\s*\([^)]*\))?(\s{2,}|\s*$)"   # a bracketed label note, but never a bracketed (negative) number
SPEC = [
 ("revenue","PL",r"revenue from operations",1), ("other_income","PL",r"other income",1),
 ("total_income","PL",r"total income",1), ("employee_cost","PL",r"employee benefits? expenses?",1),
 ("finance_cost","PL",r"finance costs?",1), ("dep_amort","PL",r"depreciation(,| and) amorti[sz]ation( and impairment)?( expenses?)?",1),
 ("total_expenses","PL",r"total expenses",1), ("share_of_associates","PL",r"share (in |of )(net )?(profit|loss|\(loss\)|profit\s*/\s*\(loss\))[^\n]{0,120}?",1),
 ("exceptional_items","PL",r"exceptional (items?|\(loss\)\s*/\s*gain|gain\s*/\s*\(loss\)|item|gain|loss|income|\(?expense\)?s?)",1),
 ("pbt","PL",r"profit\s*(/\s*\(loss\)\s*)?before tax(es)?",1),
 ("total_tax","PL",r"(total )?tax expenses?|total income tax expenses?",1),
 ("pat","PL",r"(net )?profit\s*(/\s*\(loss\)\s*)?for the year",1),
 ("pat_after_tax","PL",r"(net )?profit\s*(/\s*\(loss\)\s*)?after tax",1),
 ("pat_owners","PL",r"(equity holders|owners) of the (company|parent)",-1),
 ("ppe","BS",r"property,? plant and equipment",1), ("cwip","BS",r"capital work[- ]in[- ]progress",1),
 ("total_current_assets","BS",r"total current assets",1), ("total_assets","BS",r"total assets",1),
 ("cash","BS",r"cash and cash equivalents",1), ("other_bank_balances","BS",r"(other )?bank balances other than[^\n]{0,40}?",1),
 ("current_investments","BS",r"investments",2),
 ("total_equity","BS",r"total equity",1), ("nci","BS",r"non[- ]controlling interests?",1),
 ("borrowings_noncurrent","BS",r"borrowings",1), ("borrowings_current","BS",r"borrowings",2),
 ("lease_liab_noncurrent","BS",r"lease liabilities",1), ("lease_liab_current","BS",r"lease liabilities",2),
 ("total_current_liabilities","BS",r"total current liabilities",1), ("total_liabilities","BS",r"total liabilities",1),
 ("total_equity_and_liabilities","BS",r"total equity and liabilities",1),
 ("cfo","CF",r"net cash[^\n]{0,60}?operating activities",1),
 ("cfi","CF",r"net cash[^\n]{0,60}?investing activities",1),
 ("cff","CF",r"net cash[^\n]{0,60}?financing activities",1),
 ("capex_ppe","CF",r"(payments? for |purchase of |acquisition of |expenditure on )[^\n]{0,30}?property,? plant and equipment[^\n]{0,120}?",1),
]
PREFIX = re.compile(r"^\s*((\(?[ivxlIVXL]{1,5}\)|[ivxlIVXL]{1,5}\.?|\(?[a-zA-Z]\)|\d{1,2}[.)]|[A-H])\s+)+")
LIGATURES = {"\ufb01": "fi", "\ufb02": "fl", "\ufb00": "ff", "\ufb03": "ffi", "\ufb04": "ffl"}
def norm(ln):
    for a, b in LIGATURES.items(): ln = ln.replace(a, b)
    s = PREFIX.sub("", ln.strip()).strip()
    s = re.sub(r"^\(loss\)\s*/\s*profit", "profit", s, flags=re.I)       # '(Loss)/ profit for the year' -> 'profit for the year'
    s = re.sub(r"^profit\s*/\s*\(loss\)", "profit", s, flags=re.I)       # 'Profit/(loss) before tax' -> 'profit before tax'
    s = re.sub(r"^loss (for the year|before tax|after tax)", r"profit \1", s, flags=re.I)
    return s
def find(lines, rx, occ, loose=False):
    if occ == -1:   # owners' share of profit: first match after a 'profit ... attributable to' heading
        for i, ln in enumerate(lines):
            if re.search(r"profit[^\n]{0,40}attributable to", norm(ln), re.I) and not re.search(r"comprehensive", ln, re.I):
                return find(lines[i + 1:], rx, 1, loose)
        occ = 1
    hits = 0
    full = re.compile("^" + rx + END, re.I)
    for ln in lines:
        s = norm(ln)
        m = full.match(s)
        if not m: continue
        nums = [n for n in re.findall(NUM, s[m.end():]) if re.search(r"\d", n) or n.strip() == "-"]
        if len(nums) >= 2:
            hits += 1
            if hits == occ:
                if IS_RHP and len(nums) == 4:   # prospectus line wrapped: Jun22, Jun21, FY22, FY21 | FY20 on next line
                    return to_num(nums[3]), None, ln.strip()[:90]
                return to_num(nums[-2]), to_num(nums[-1]), ln.strip()[:90]
    # loose fallback (capex only): label anywhere in line, numbers may sit on the same or next line
    if not loose: return None, None, ""
    hits = 0
    L = [norm(x) for x in lines]
    for i, s in enumerate(L):
        m = re.search(rx, s, re.I)
        if not m: continue
        nums = [n for n in re.findall(NUM, s[m.end():]) if re.search(r"\d", n) and not re.fullmatch(r"\d{1,2}(\.\d+)?", n)]
        if len(nums) < 2 and i + 1 < len(L):
            nums = [n for n in re.findall(NUM, L[i + 1]) if re.search(r"\d", n) or n.strip() == "-"]
        if len(nums) >= 2:
            hits += 1
            if hits == occ:
                if IS_RHP and len(nums) == 4: return to_num(nums[3]), None, ("LOOSE: " + lines[i].strip())[:90]
                return to_num(nums[-2]), to_num(nums[-1]), ("LOOSE: " + lines[i].strip())[:90]
    return None, None, ""
IS_RHP = False
def main():
    global IS_RHP
    pdf_name = sys.argv[1]
    IS_RHP = "_RHP" in pdf_name   # IPO prospectus: columns Jun-22, Jun-21, FY22, FY21, FY20 -> FY21 is second-last
    co, fy = pdf_name.split("_")[0], pdf_name.split("_")[1]
    pdf = os.path.join(RAW, co, pdf_name)
    pm = {r["file"]: r for r in csv.DictReader(open(os.path.join(RAW, "page_map.csv")))}.get(pdf_name, {})
    pages = {k: int(pm.get(k)) for k in ("PL", "BS", "CF") if pm.get(k, "").isdigit()}
    for a in sys.argv[2:]:
        k, v = a.split("="); pages[k] = int(v)
    texts = {}
    for k, p in pages.items():
        texts[k] = page_text(pdf, p) + ("\n" + page_text(pdf, p + 1) if k == "CF" else "")
    f, unit = unit_factor(" ".join(texts.values()))
    out, vals = [], {}
    for m, st, rx, occ in SPEC:
        if st not in texts: continue
        # restrict BS/PL search to the right half when spread holds both
        cur, pri, src = find(texts[st].splitlines(), rx, occ, loose=(m == "capex_ppe"))
        if cur is None:
            out.append([co, fy, st, m, "", "", unit, pages[st], "NOT FOUND - enter manually"]); continue
        cc, pc = round(cur * f, 2), (round(pri * f, 2) if pri is not None else "")
        vals[m] = cc
        out.append([co, fy, st, m, cc, pc, "Rs crore", pages[st], src])
    os.makedirs(os.path.join(RAW, "extraction"), exist_ok=True)
    fn = os.path.join(RAW, "extraction", f"{co}_{fy}.csv")
    with open(fn, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["company", "fy", "statement", "metric", "value_current", "value_prior_year", "unit", "pdf_page", "source_line"]); w.writerows(out)
    g = lambda k: vals.get(k)
    checks = []
    def chk(name, a, b, tol=1.0):
        if a is None or b is None: checks.append((name, "SKIP", a, b)); return
        checks.append((name, "PASS" if abs(a - b) <= tol else "FAIL", round(a, 2), round(b, 2)))
    chk("Assets = Equity + Liabilities", g("total_assets"), (g("total_equity") or 0) + (g("total_liabilities") or 0) if g("total_liabilities") else g("total_equity_and_liabilities"))
    chk("Total income = Revenue + Other income", g("total_income"), (g("revenue") or 0) + (g("other_income") or 0))
    if g("pbt") is not None and g("total_tax") is not None: chk("PAT = PBT - Tax", g("pat"), g("pbt") - g("total_tax"))
    if g("total_expenses") is not None and g("pbt") is not None:
        base = (g("total_income") or 0) - g("total_expenses") + (g("share_of_associates") or 0)
        ex = g("exceptional_items") or 0
        best = min([base + ex, base - ex], key=lambda v: abs(v - g("pbt")))
        chk("PBT = Income - Expenses + Associates +/- Exceptional", g("pbt"), best, tol=2)
    print(f"{co} {fy}: unit={unit}, pages={pages}, found {len(vals)}/{len(out)} metrics -> {fn}")
    for c in checks: print("  CHECK", *c)
    for r in out: print("  ", r[3].ljust(28), str(r[4]).rjust(12), str(r[5]).rjust(12), "|", r[8][:70])
main()
