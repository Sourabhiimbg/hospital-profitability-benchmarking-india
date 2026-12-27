/* Hospital benchmarking site. Every number shown is computed here from window.SITE_DATA
   (docs/data.js, written by scripts/build_site_data.py). Nothing is typed by hand. */
(() => {
  'use strict';
  const status = (window.__siteStatus = { charts: 0, missing: [], errors: [] });
  const D = window.SITE_DATA;
  if (!D || !window.Chart) {
    status.errors.push(!D ? 'data.js not loaded' : 'Chart.js not loaded');
    document.querySelector('main').insertAdjacentHTML('afterbegin',
      '<p class="wrap" style="padding:16px 0;color:#FF6B70">Charts could not load. Check your internet connection (Chart.js is loaded from a CDN) and that data.js sits next to index.html.</p>');
    if (!D) return;
  }

  /* ---------- data helpers ---------- */
  const COLORS = { Apollo: '#1f4e79', Fortis: '#e07b00', Max: '#2e8b57', Medanta: '#c0392b', Narayana: '#7d3c98' };
  const YEARS = D.meta.years, CO = D.meta.companies, N = D.meta.company_years, LAST = YEARS[YEARS.length - 1];
  const short = fy => 'FY' + fy.slice(-2);
  const idx = {};
  D.rows.forEach(r => { idx[r.company + '|' + r.fy] = r; });
  const get = (c, fy) => idx[c + '|' + fy] || {};
  const fy25 = CO.map(c => ({ company: c, ...get(c, LAST) }));
  const H = D.hypotheses;

  /* ---------- formatting (Indian digit grouping, true minus sign) ---------- */
  const num = (v, dp = 1) => v == null ? 'ND'
    : v.toLocaleString('en-IN', { minimumFractionDigits: dp, maximumFractionDigits: dp }).replace('-', '−');
  const F = {
    pct: (v, dp = 1) => v == null ? 'ND' : num(v, dp) + '%',
    x: (v, dp = 2) => v == null ? 'ND' : num(v, dp) + 'x',
    inr: v => v == null ? 'ND' : '₹' + num(v, 0),
    cr: v => v == null ? 'ND' : '₹' + num(v, 0) + ' cr',
    days: v => v == null ? 'ND' : num(v, 2) + ' days',
    int: v => v == null ? 'ND' : num(v, 0),
  };
  const T = { // axis ticks
    pct: v => num(v, 0) + '%', x: v => num(v, 1) + 'x', inr: v => '₹' + num(v / 1000, 0) + 'k',
    cr: v => num(v, 0), days: v => num(v, 1), int: v => num(v, 0),
  };
  const rTxt = h => `r = ${num(h.pearson_r, 2)}`;
  const pTxt = p => p < 0.001 ? 'p < 0.001' : `p = ${p.toFixed(3)}`;
  const rhoTxt = h => `ρ = ${num(h.spearman_rho, 2)}`;
  const ordinal = n => n + ({ 1: 'st', 2: 'nd', 3: 'rd' }[n % 10 > 3 || [11, 12, 13].includes(n % 100) ? 0 : n % 10] || 'th');

  const METRICS = {
    ebitda_margin: { label: 'EBITDA margin', unit: '% of revenue', f: 'pct' },
    ebit_margin: { label: 'EBIT margin', unit: '% of revenue', f: 'pct' },
    pat_margin: { label: 'PAT margin (reported)', unit: '% of revenue', f: 'pct' },
    pat_adj_margin: { label: 'PAT margin (adjusted)', unit: '% of revenue, Max FY2023 tax credit removed', f: 'pct' },
    roce: { label: 'ROCE', unit: '% EBIT ÷ average capital employed', f: 'pct' },
    roe: { label: 'ROE', unit: '% PAT ÷ average equity', f: 'pct' },
    revenue: { label: 'Revenue', unit: '₹ crore', f: 'cr' },
    ebitda: { label: 'EBITDA', unit: '₹ crore', f: 'cr' },
    rev_growth: { label: 'Revenue growth', unit: '% year on year', f: 'pct' },
    arpob_per_day: { label: 'ARPOB', unit: '₹ per occupied bed per day', f: 'inr' },
    occupancy_pct: { label: 'Occupancy', unit: '% of operational beds', f: 'pct' },
    alos_days: { label: 'ALOS', unit: 'days', f: 'days' },
    beds: { label: 'Beds', unit: 'operational beds', f: 'int' },
    de_ratio: { label: 'Debt to equity', unit: 'x', f: 'x' },
    netdebt_ebitda: { label: 'Net debt to EBITDA', unit: 'x', f: 'x' },
    icr: { label: 'Interest cover', unit: 'x, EBIT ÷ finance cost', f: 'x' },
    cash_conversion: { label: 'Cash conversion', unit: 'x, operating cash flow ÷ PAT', f: 'x' },
    ocf_ebitda: { label: 'OCF to EBITDA', unit: 'x, operating cash flow ÷ EBITDA', f: 'x' },
    capex_intensity: { label: 'Capex intensity', unit: '% of revenue', f: 'pct' },
    lease_liab: { label: 'Lease liabilities', unit: '₹ crore (Ind AS 116, kept out of debt)', f: 'cr' },
  };
  const fmtOf = k => F[METRICS[k].f];

  /* ---------- glossary: the only place a term is defined ----------
     Keys match the data fields. The first line is also the footer of the chart tooltips. */
  const GLOSSARY = {
    revenue: { name: 'Revenue', lines: ['Revenue from operations, consolidated, Rs crore.'] },
    ebitda: { name: 'EBITDA', lines: ['Operating profit before interest, tax, depreciation and amortisation.',
      'Formula: PBT + finance cost + D&A - other income - exceptional items.', 'Leases follow Ind AS 116, so rent is not in EBITDA.'] },
    ebitda_margin: { name: 'EBITDA margin', lines: ['EBITDA / revenue.', 'Higher = more operating profit per rupee of revenue.'] },
    ebit_margin: { name: 'EBIT margin', lines: ['(EBITDA - D&A) / revenue.', 'Profit after the cost of using assets.'] },
    pat_margin: { name: 'PAT margin', lines: ['Profit after tax / revenue.',
      'Adjusted PAT margin removes one-off items (Max FY2023 deferred tax credit of Rs 244 cr).'] },
    roce: { name: 'ROCE', lines: ['EBIT / average capital employed (equity + gross debt, average of this and last year).',
      'Return on all money invested by owners and lenders.', 'FY2021 not shown (no opening balance).'] },
    roe: { name: 'ROE', lines: ['PAT / average total equity.', "Return on shareholders' money."] },
    de_ratio: { name: 'Debt / equity', lines: ['Gross borrowings / total equity, leases excluded.', 'Lower = less reliance on debt.'] },
    netdebt_ebitda: { name: 'Net debt / EBITDA', lines: ['(Gross debt - cash - bank balances) / EBITDA.',
      'Years of operating profit needed to repay debt; negative = net cash.'] },
    icr: { name: 'Interest cover', lines: ['EBIT / finance cost.',
      'How many times operating profit covers interest; finance cost includes lease interest, so this is conservative.'] },
    cash_conversion: { name: 'Cash conversion', lines: ['Cash from operations / PAT.', 'Above 1x means profit is backed by cash.',
      'Not shown when PAT <= 0; FY2021 distorted by tiny profits.'] },
    ocf_ebitda: { name: 'OCF / EBITDA', lines: ['Cash from operations / EBITDA.',
      'Share of operating profit that became cash after tax and working capital.'] },
    capex_intensity: { name: 'Capex intensity', lines: ['Capital expenditure / revenue.', 'How much of revenue is reinvested in new assets.'] },
    rev_growth: { name: 'Revenue growth (YoY)', lines: ['Change in revenue vs the previous year.', 'FY2022 is inflated by the COVID base effect.'] },
    cagr: { name: 'CAGR', lines: ['Compound annual growth rate, FY21-25 (4 years) and FY22-25 (3 years, excludes the COVID base).'] },
    arpob_per_day: { name: 'ARPOB', lines: ['Average revenue per occupied bed per day (Rs).',
      'Price and case mix per patient-day, as reported by each company (Fortis converted from annual to daily).'] },
    occupancy_pct: { name: 'Occupancy', lines: ['Share of available beds that were occupied.',
      'Narayana does not disclose it; Medanta reports average census beds, so its figure is not fully comparable.'] },
    alos_days: { name: 'ALOS', lines: ['Average length of stay in days.', 'Lower usually means faster, more efficient care.'] },
    beds: { name: 'Beds', lines: ['Operational beds as reported (definitions differ slightly by company).'] },
    payer_mix: { name: 'Payer mix', lines: ['Share of FY2025 revenue by who pays: cash/self-pay, insurance/TPA (incl. private corporates), government (CGHS, ECHS, schemes, PSU), international.',
      'Bases differ by company, so compare directionally.'] },
    correlation: { name: 'Pearson r and Spearman rho', lines: ['Pearson r: correlation from -1 to +1; p < 0.05 means unlikely to be chance.',
      'Spearman rho: rank-based version, less affected by outliers.'] },
    dupont: { name: 'DuPont', lines: ['ROCE = EBIT margin x capital turnover (revenue / average capital employed).'] },
    lease_liab: { name: 'Lease liabilities', lines: ['Ind AS 116 lease liabilities, Rs crore.', 'Kept out of debt and shown separately.'] },
  };
  const termOf = k => k === 'pat_adj_margin' ? 'pat_margin' : k;

  const leader = (key, dir = 'high', rows = fy25) => rows.filter(r => r[key] != null)
    .sort((a, b) => dir === 'high' ? b[key] - a[key] : a[key] - b[key])[0];
  const rankOf = (company, key) => fy25.filter(r => r[key] != null)
    .sort((a, b) => b[key] - a[key]).findIndex(r => r.company === company) + 1;

  /* ---------- text values ---------- */
  const revL = leader('revenue'), mL = leader('ebitda_margin'), aL = leader('arpob_per_day'),
    aLow = leader('arpob_per_day', 'low'), rL = leader('roce'), eL = leader('ebit_margin');
  const turnover = r => r.roce != null && r.ebit_margin ? r.roce / r.ebit_margin : null; // = revenue ÷ avg capital employed
  const fx = D.facts;
  const nd = fx.occupancy_not_disclosed;
  const revRank = rankOf(revL.company, 'ebitda_margin');
  const gdUp = CO.filter(c => get(c, LAST).gross_debt > get(c, YEARS[YEARS.length - 2]).gross_debt);
  const gdChg = c => (get(c, LAST).gross_debt / get(c, YEARS[YEARS.length - 2]).gross_debt - 1) * 100;
  const netCash = CO.filter(c => get(c, LAST).net_debt < 0).map(c => {
    const first = YEARS.find((fy, i) => YEARS.slice(i).every(y => get(c, y).net_debt < 0));
    return { c, first, nd: get(c, LAST).net_debt };
  });
  const list = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1];

  const V = {
    eyebrow: `Case study · ${CO.length} listed Indian hospital chains · ${YEARS[0]}–${LAST}`,
    heroLead: `${CO.length} listed chains, ${YEARS[0]}–${LAST}, ${N} company-years from audited consolidated statements. ` +
      `In ${LAST}, ${revL.company} was the largest by revenue but ${revRank === fy25.length ? 'last' : ordinal(revRank)} of ${fy25.length} on EBITDA margin; ` +
      `${mL.company} had the highest margin${rL.company === mL.company ? ' and the highest ROCE' : `, yet ${rL.company} earned the highest ROCE`}.`,
    t1: F.inr(revL.revenue), t1s: `₹ crore · ${revL.company}`,
    t2: F.pct(mL.ebitda_margin), t2s: mL.company,
    t3: F.inr(aL.arpob_per_day), t3s: `per occupied bed per day · ${aL.company}`,
    t4: F.pct(rL.roce), t4s: rL.company,
    bigStat: rTxt(H.H5_arpob),
    bigSub: `Pearson correlation over ${H.H5_arpob.n} company-years: the higher the price per bed, the lower the return`,
    bigFinal: `ARPOB vs ROCE across ${H.H5_arpob.n} company-years: premium pricing did not buy higher returns.`,
    scopeChains: CO.map(c => `${D.companies[c].name} (${D.companies[c].listed_name})`).join(' · '),
    scopeChainsTag: `${CO.length} chains`,
    scopePeriod: `${YEARS[0]} to ${LAST}: Indian financial years ending 31 March. ${YEARS.length} years for each chain.`,
    scopePeriodTag: `${N} company-years`,
    maxCredit: `₹${num(fx.max_fy23_tax_credit, 0)} crore`,
    maxRep: F.pct(fx.max_fy23_pat_margin), maxAdj: F.pct(fx.max_fy23_pat_adj_margin),
    sc1Cap: `Each dot is one company-year. Pearson ${rTxt(H.H2_arpob)} (${pTxt(H.H2_arpob.pearson_p)}, n = ${H.H2_arpob.n}).`,
    sc2Cap: `Each dot is one company-year with ROCE. Pearson ${rTxt(H.H5_arpob)} (${pTxt(H.H5_arpob.pearson_p)}, n = ${H.H5_arpob.n}).`,
    dupontText1: `${aL.company} charges the most per occupied bed (${F.inr(aL.arpob_per_day)} a day) and earns ` +
      `${eL.company === aL.company ? 'the widest' : 'an'} EBIT margin (${F.pct(aL.ebit_margin)}), but its capital turns over only ` +
      `${F.x(turnover(aL))} a year, so ROCE is ${F.pct(aL.roce)}. Premium hospitals need costly sites, equipment and new capacity.`,
    dupontText2: `${aLow.company} has the lowest ARPOB (${F.inr(aLow.arpob_per_day)}) but turns its capital over ${F.x(turnover(aLow))} a year, ` +
      `giving ${aLow.company === rL.company ? 'the highest ROCE of the five' : 'a ROCE of'} (${F.pct(aLow.roce)}). A low-price, high-volume model works its capital harder.`,
    findStat: F.pct(rL.roce),
    findSub: `${LAST} ROCE, ${rL.company}${rL.company === aLow.company ? `, with the lowest ARPOB of the five (${F.inr(rL.arpob_per_day)} a day)` : ''}`,
    findText: `${rL.company}'s low-price, high-volume model earned the best return on capital. ${mL.company} has the richest EBITDA margin ` +
      `(${F.pct(mL.ebitda_margin)}) but ties up more capital per rupee of revenue, so its ROCE was ${F.pct(mL.roce)}. ` +
      `Across all company-years ARPOB and ROCE moved in opposite directions (${rTxt(H.H5_arpob)}). For a hospital manager: price sets the margin, capital intensity sets the return.`,
    occNote: nd.length ? `${list(nd)} ${nd.length > 1 ? 'do' : 'does'} not disclose occupancy, so ${nd.length > 1 ? 'their lines are' : 'its line is'} missing.` : '',
    levNote: `${LAST} was a debt-funded expansion year: gross debt rose at ${gdUp.length} of ${CO.length} chains ` +
      `(${gdUp.map(c => `${c} ${gdChg(c) > 0 ? '+' : ''}${num(gdChg(c), 0)}%`).join(', ')}). ` +
      netCash.map(n => `${n.c} has been net cash since ${n.first} after its November 2022 IPO (net debt ${F.cr(n.nd)} in ${LAST}).`).join(' '),
    methExtract: `${num(fx.extracted_figures, 0)} figures extracted from the financial statements, converted to ₹ crore and tie-out checked ` +
      `(assets = equity + liabilities; PAT = PBT − tax). Every figure is traced to a document and page in the source log.`,
    methSql: `All KPIs rebuilt independently in SQLite from the raw tables (window functions, CTEs, a KPI view); ` +
      `${fx.sql_checks_passed} of ${fx.sql_checks_total} metric checks matched the Python results.`,
    limitSample: `${CO.length} companies and ${YEARS.length} years (${N} company-years): a small sample with repeated companies.`,
    generated: `Data built on ${D.meta.generated} from ${D.meta.source}.`,
  };
  document.querySelectorAll('[data-v]').forEach(el => {
    const v = V[el.dataset.v];
    if (v == null || v === '') { status.missing.push(el.dataset.v); return; }
    el.textContent = v;
  });

  /* ---------- explanations: hover, tap or focus anything with data-term ---------- */
  const tip = document.createElement('div');
  tip.className = 'tip'; tip.id = 'tip'; tip.hidden = true;
  document.body.append(tip);
  const defs = document.createElement('div');
  defs.hidden = true;
  defs.innerHTML = Object.keys(GLOSSARY).map(k => `<p id="def-${k}"></p>`).join('');
  Object.values(GLOSSARY).forEach((g, i) => { defs.children[i].textContent = g.lines.join(' '); });
  document.body.append(defs);

  let tipHost = null, pinned = false, hideTimer = 0;
  function setTerm(host, term) {
    host.dataset.term = term;
    const b = host.querySelector('.info');
    b.setAttribute('aria-label', `What is ${GLOSSARY[term].name}?`);
    b.setAttribute('aria-describedby', 'def-' + term);
    if (host === tipHost) showTip(host, pinned);
  }
  function addInfo(root) {
    root.querySelectorAll('[data-term]').forEach(host => {
      if (host.querySelector('.info')) return;
      (host.querySelector('dt') || host).insertAdjacentHTML('beforeend', '<button type="button" class="info">i</button>');
      setTerm(host, host.dataset.term);
    });
  }
  function showTip(host, pin) {
    clearTimeout(hideTimer);
    const g = GLOSSARY[host.dataset.term];
    tip.replaceChildren(...[g.name, ...g.lines].map((t, i) => {
      const el = document.createElement(i ? 'p' : 'b'); el.textContent = t; return el;
    }));
    tipHost = host; pinned = pin; tip.hidden = false;
    placeTip();
  }
  function hideTip() { clearTimeout(hideTimer); tip.hidden = true; tipHost = null; pinned = false; }
  function placeTip() {
    if (!tipHost) return;
    const b = tipHost.querySelector('.info');
    const r = b && b.getBoundingClientRect();
    if (!r || !r.width || r.bottom < 0 || r.top > innerHeight || !tipHost.checkVisibility({ visibilityProperty: true, opacityProperty: true })) return hideTip();
    const box = (b.closest('th, .tile') || b).getBoundingClientRect(); // keep header neighbours and card numbers uncovered
    const w = document.documentElement.clientWidth, above = box.top - tip.offsetHeight - 10;
    tip.style.left = Math.max(8, Math.min(w - tip.offsetWidth - 8, r.left + r.width / 2 - tip.offsetWidth / 2)) + 'px';
    tip.style.top = (above > 68 ? above : Math.min(box.bottom + 10, innerHeight - tip.offsetHeight - 8)) + 'px';
  }
  const hostOf = el => el instanceof Element ? el.closest('[data-term]') : null;
  document.addEventListener('pointerover', e => {
    if (e.pointerType !== 'mouse') return;
    if (tip.contains(e.target)) { clearTimeout(hideTimer); return; }
    const host = hostOf(e.target);
    if (host && host === tipHost) clearTimeout(hideTimer);
    else if (host && !pinned) showTip(host, false);
  });
  document.addEventListener('pointerout', e => {
    if (e.pointerType !== 'mouse' || !tipHost || pinned) return;
    clearTimeout(hideTimer);
    hideTimer = setTimeout(hideTip, 150); // time to move the pointer onto the explanation
  });
  document.addEventListener('focusin', e => {
    if (e.target.matches('.info') && e.target.matches(':focus-visible')) showTip(hostOf(e.target), false);
  });
  document.addEventListener('focusout', e => { if (e.target.matches('.info')) hideTip(); });
  document.addEventListener('click', e => {
    const b = e.target.closest('.info');
    if (b) { const host = hostOf(b); if (pinned && host === tipHost) hideTip(); else showTip(host, true); }
    else if (!tip.contains(e.target)) hideTip();
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') hideTip(); });

  /* ---------- hero bars and ticker ---------- */
  const heroGroups = [['revenue', 'Revenue, ₹ crore', F.int], ['ebitda_margin', 'EBITDA margin', F.pct], ['roce', 'ROCE', F.pct]];
  document.getElementById('hero-bars').innerHTML = heroGroups.map(([k, title, f]) => {
    const rows = fy25.filter(r => r[k] != null).sort((a, b) => b[k] - a[k]);
    const max = rows[0][k];
    return `<div class="bargroup"><h4 data-term="${k}">${title}</h4>${rows.map((r, i) =>
      `<div class="bar${i === 0 ? ' lead-bar' : ''}"><span>${r.company}</span><i style="--v:${(r[k] / max * 100).toFixed(1)}"></i><b>${f(r[k])}</b></div>`).join('')}</div>`;
  }).join('');
  document.getElementById('ticker').innerHTML = CO.map(c => `<span>${D.companies[c].name}<small>${D.companies[c].listed_name}</small></span>`).join('');

  /* ---------- snapshot table (sortable) ---------- */
  const SNAP = [
    ['revenue', 'Revenue (₹\u00a0cr)', F.int, 'high'], ['ebitda_margin', 'EBITDA margin', F.pct, 'high'],
    ['pat_adj_margin', 'PAT margin', F.pct, 'high'], ['roce', 'ROCE', F.pct, 'high'], ['roe', 'ROE', F.pct, 'high'],
    ['de_ratio', 'Debt / equity', F.x, 'low'], ['netdebt_ebitda', 'Net debt / EBITDA', F.x, 'low'],
    ['arpob_per_day', 'ARPOB (₹/\u00a0day)', F.int, 'high'], ['occupancy_pct', 'Occupancy', F.pct, 'high'], ['beds', 'Beds', F.int, 'high'],
  ];
  const snap = document.getElementById('snapshot-table');
  let sortKey = 'revenue', sortDir = 'descending';
  const best = Object.fromEntries(SNAP.map(([k, , , dir]) => [k, leader(k, dir).company]));
  function renderSnap() {
    snap.tHead.innerHTML = '<tr><th scope="col"><button class="sort" data-k="company">Chain</button></th>' +
      SNAP.map(([k, label]) => `<th scope="col" data-term="${termOf(k)}"${k === sortKey ? ` aria-sort="${sortDir}"` : ''}><button class="sort" data-k="${k}">${label}</button></th>`).join('') + '</tr>';
    if (sortKey === 'company') snap.tHead.rows[0].cells[0].setAttribute('aria-sort', sortDir);
    const rows = [...fy25].sort((a, b) => {
      if (sortKey === 'company') return (sortDir === 'ascending' ? 1 : -1) * a.company.localeCompare(b.company);
      if (a[sortKey] == null) return 1; if (b[sortKey] == null) return -1;
      return (sortDir === 'ascending' ? 1 : -1) * (a[sortKey] - b[sortKey]);
    });
    snap.tBodies[0].innerHTML = rows.map(r => `<tr><th scope="row">${r.company}</th>` +
      SNAP.map(([k, , f]) => `<td${best[k] === r.company ? ' class="best"' : ''}>${f(r[k])}</td>`).join('') + '</tr>').join('');
    addInfo(snap.tHead);
    snap.tHead.querySelectorAll('.sort').forEach(b => b.addEventListener('click', () => {
      const k = b.dataset.k;
      sortDir = k === sortKey ? (sortDir === 'descending' ? 'ascending' : 'descending') : (k === 'company' ? 'ascending' : 'descending');
      sortKey = k; renderSnap();
      snap.tHead.querySelector(`[data-k="${k}"]`).focus();
    }));
  }
  renderSnap();
  snap.querySelector('caption').textContent += ' Highlighted = best in column (lowest for debt ratios). PAT margin is adjusted.';

  /* ---------- DuPont table ---------- */
  const dup = document.getElementById('dupont-table');
  dup.tHead.innerHTML = '<tr><th scope="col">Chain</th><th scope="col" data-term="arpob_per_day">ARPOB (₹/day)</th><th scope="col" data-term="ebit_margin">EBIT margin</th><th scope="col" data-term="dupont">× Turnover</th><th scope="col" data-term="roce">= ROCE</th></tr>';
  dup.tBodies[0].innerHTML = [...fy25].sort((a, b) => b.roce - a.roce).map(r =>
    `<tr><th scope="row">${r.company}</th><td>${F.int(r.arpob_per_day)}</td><td>${F.pct(r.ebit_margin)}</td><td>${F.x(turnover(r))}</td><td${r.company === rL.company ? ' class="best"' : ''}>${F.pct(r.roce)}</td></tr>`).join('');

  /* ---------- payer table ---------- */
  const PAY = [['cash_pct', 'Cash'], ['insurance_pct', 'Insurance'], ['govt_pct', 'Government'], ['intl_pct', 'International'], ['other_pct', 'Other / not split']];
  const pt = document.getElementById('payer-table');
  pt.tHead.innerHTML = '<tr><th scope="col">Chain</th>' + PAY.map(([, l]) => `<th scope="col">${l}</th>`).join('') + '<th scope="col" class="basis">Basis</th></tr>';
  pt.tBodies[0].innerHTML = D.payer_mix_fy2025.map(p => `<tr><th scope="row">${p.company}</th>` +
    PAY.map(([k]) => `<td>${p[k] == null ? (k === 'intl_pct' && p.cash_incl_intl === 'Y' ? 'in cash' : 'ND') : num(p[k], 1)}</td>`).join('') +
    `<td class="basis">${p.basis || 'ND'}</td></tr>`).join('');

  /* ---------- hypothesis cards ---------- */
  const HYP = [
    { id: 'H1', title: 'Higher occupancy drives revenue growth', v: 'Partially supported', cls: 'v-part',
      stat: rTxt(H.H1b), label: `change in occupancy vs revenue growth, n = ${H.H1b.n} (${pTxt(H.H1b.pearson_p)})`,
      more: `Excluding FY2022: ${rTxt(H.H1c)} (${pTxt(H.H1c.pearson_p)}, n = ${H.H1c.n}). Occupancy level vs revenue: ${rTxt(H.H1a)} (n = ${H.H1a.n}).`,
      text: 'Occupancy explains the FY2022 rebound, when patients came back after COVID. In normal years growth came from new beds and pricing, which often diluted occupancy.' },
    { id: 'H2', title: 'Operating efficiency lifts EBITDA margin', v: 'Supported (ARPOB, occupancy)', cls: 'v-yes',
      stat: rTxt(H.H2_arpob), label: `ARPOB vs EBITDA margin, n = ${H.H2_arpob.n} (${pTxt(H.H2_arpob.pearson_p)})`,
      more: `Occupancy vs margin: ${rTxt(H.H2_occupancy)} (${pTxt(H.H2_occupancy.pearson_p)}, n = ${H.H2_occupancy.n}). Employee cost % vs margin: ${rTxt(H.H2_empcost)} (${pTxt(H.H2_empcost.pearson_p)}), not supported.`,
      text: 'Higher prices and fuller hospitals spread fixed costs over more revenue. Employee cost % is not comparable across chains (pharmacy revenue, how doctor fees are booked).' },
    { id: 'H3', title: 'Better cash conversion means a healthier balance sheet', v: 'Weakly supported', cls: 'v-weak',
      stat: rhoTxt(H.H3_icr), label: `OCF/EBITDA vs interest cover, Spearman, n = ${H.H3_icr.n} (${pTxt(H.H3_icr.spearman_p)})`,
      more: `Pearson ${rTxt(H.H3_icr)} (${pTxt(H.H3_icr.pearson_p)}). OCF/EBITDA vs net debt/EBITDA: ${rTxt(H.H3_netdebt)} (${pTxt(H.H3_netdebt.pearson_p)}). FY2021 excluded.`,
      text: 'The direction is right but mostly not significant. Leverage was set by capital decisions, such as IPO proceeds and debt-funded expansion, more than by cash generation.' },
    { id: 'H4', title: 'Faster growth does not guarantee a higher net margin', v: 'Supported', cls: 'v-yes',
      stat: rTxt(H.H4), label: `revenue growth vs adjusted PAT margin, FY2023–FY2025, n = ${H.H4.n} (${pTxt(H.H4.pearson_p)})`,
      more: `Spearman ${rhoTxt(H.H4)} (${pTxt(H.H4.spearman_p)}). No significant link between growth and margin.`,
      text: 'Margins cluster by business model, whatever the growth rate. Expansion years often came with lower margins while new hospitals ramped up.' },
    { id: 'H5', title: 'Higher occupancy and ARPOB raise ROCE', v: 'Not supported', cls: 'v-no',
      stat: rTxt(H.H5_occupancy), label: `occupancy vs ROCE, n = ${H.H5_occupancy.n} (${pTxt(H.H5_occupancy.pearson_p)})`,
      more: `Bonus finding: ARPOB vs ROCE ${rTxt(H.H5_arpob)} (${pTxt(H.H5_arpob.pearson_p)}, n = ${H.H5_arpob.n}), a strong negative link.`,
      text: 'Neither lifts returns. Premium pricing comes with expensive, capital-heavy hospitals, so higher ARPOB went with lower ROCE.' },
    { id: 'H6', title: 'Payer mix explains ARPOB', v: 'Not supported (descriptive)', cls: 'v-no',
      stat: rTxt(H.H6_govt), label: `government share vs ARPOB, ${LAST}, n = ${H.H6_govt.n}`,
      more: `International share vs ARPOB: ${rTxt(H.H6_intl)} (n = ${H.H6_intl.n}; Medanta does not split out international). Too few points to test.`,
      text: 'With so few data points and different payer bases this is descriptive only. Case mix and location probably matter more than who pays.' },
  ];
  document.getElementById('hyp-cards').innerHTML = HYP.map(h => `<article class="hcard rise">
      <header><span class="hid">${h.id}</span><span class="verdict ${h.cls}">${h.v}</span></header>
      <h3>${h.title}</h3>
      <div><div class="stat" data-term="correlation">${h.stat}</div><div class="statlabel">${h.label}</div></div>
      <p>${h.text}</p><div class="more">${h.more}</div></article>`).join('');

  addInfo(document);

  /* ---------- downloads ---------- */
  const REPO = document.documentElement.dataset.repo.replace(/\/$/, '');
  const RAW = REPO.replace('https://github.com', 'https://raw.githubusercontent.com');
  const DL = [
    ['Cleaning notebook', 'notebooks/01_cleaning.ipynb'], ['Analysis and hypotheses notebook', 'notebooks/02_analysis.ipynb'],
    ['SQL notebook', 'notebooks/03_sql.ipynb'], ['SQL schema', 'sql/schema.sql'], ['SQL analysis queries', 'sql/analysis_queries.sql'],
    ['Analysis table (CSV)', 'data/clean/analysis_table.csv'], ['Company-year table (CSV)', 'data/clean/company_year.csv'],
    ['Revenue CAGR (CSV)', 'data/clean/cagr.csv'], ['SQL KPI view export (CSV)', 'outputs/sql/v_kpis.csv'],
    ['SQL vs Python validation (CSV)', 'outputs/sql/validation.csv'], ['Site data builder', 'scripts/build_site_data.py'],
    ['Excel benchmarking model', 'excel/Hospital_Benchmarking_Model.xlsx'],
  ];
  document.getElementById('downloads').innerHTML = DL.map(([l, p]) => `<div class="dl"><b>${l}</b><span>${p}</span><p>
      <a href="${REPO}/blob/main/${p}" aria-label="View ${l} on GitHub">View on GitHub</a>
      <a href="${RAW}/main/${p}" download="${p.split('/').pop()}" aria-label="Download ${l}">Download</a>
      ${p.endsWith('.ipynb') ? `<a href="${REPO.replace('https://github.com', 'https://nbviewer.org/github')}/blob/main/${p}" aria-label="Open ${l} in nbviewer">Open in nbviewer</a>` : ''}</p></div>`).join('');
  // Browsers ignore the download attribute on other domains, so fetch the file and save it; if that fails, open the link.
  document.getElementById('downloads').addEventListener('click', async e => {
    const a = e.target.closest('a[download]');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    try {
      const res = await fetch(a.href);
      if (!res.ok) throw new Error(res.status);
      const url = URL.createObjectURL(await res.blob());
      Object.assign(document.createElement('a'), { href: url, download: a.download }).click();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    } catch { location.href = a.href; }
  });
  document.getElementById('github-link').href = REPO;

  /* ---------- charts ---------- */
  if (window.Chart) {
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    Object.assign(Chart.defaults, { color: '#3A3A3A', borderColor: '#E4E4E4', maintainAspectRatio: false, responsive: true });
    Chart.defaults.font.family = '"IBM Plex Sans","Segoe UI",system-ui,sans-serif';
    Chart.defaults.font.size = 13;
    if (still) Chart.defaults.animation = false;
    Object.assign(Chart.defaults.plugins.legend.labels, { usePointStyle: true, boxWidth: 8, boxHeight: 8, padding: 14 });
    Object.assign(Chart.defaults.plugins.tooltip, { backgroundColor: '#111', footerColor: '#D0D0D0', footerFont: { size: 11, weight: 'normal' }, footerMarginTop: 8 });
    // first glossary line of each term, wrapped to the chart width (canvas text does not wrap by itself)
    const foot = (...terms) => items => {
      if (!items.length) return [];
      const max = Math.max(24, Math.min(56, Math.floor(items[0].chart.width / 8)));
      return terms.flatMap(t => `${GLOSSARY[t].name}: ${GLOSSARY[t].lines[0]}`.split(' ').reduce((out, w) => {
        const last = out.length - 1;
        if (last >= 0 && (out[last] + ' ' + w).length <= max) out[last] += ' ' + w; else out.push(w);
        return out;
      }, []));
    };

    const visible = new Set(CO);
    const registry = [];
    const zeroGrid = { color: c => c.tick && c.tick.value === 0 ? '#8C8C8C' : '#E4E4E4' };
    const legendClick = (e, item) => toggle(item.company || item.text.replace(/ \(.*\)$/, ''));

    function lineChart(id, key, opts = {}) {
      const years = opts.from ? YEARS.slice(YEARS.indexOf(opts.from)) : YEARS;
      const fmt = () => fmtOf(opts.keyRef ? opts.keyRef() : key);
      const ds = CO.map(c => ({
        label: c, company: c, data: years.map(fy => get(c, fy)[key] ?? null),
        borderColor: COLORS[c], backgroundColor: COLORS[c], borderWidth: 2.5, pointRadius: 3.5, pointHoverRadius: 6, cubicInterpolationMode: 'monotone',
      }));
      if (opts.extra) ds.push(...opts.extra(years));
      const chart = new Chart(document.getElementById(id), {
        type: 'line',
        data: { labels: years.map(short), datasets: ds },
        options: {
          interaction: { mode: 'index', intersect: false },
          plugins: {
            legend: { position: 'bottom', onClick: legendClick },
            tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${fmt()(c.raw)}`, footer: items => foot(termOf(opts.keyRef ? opts.keyRef() : key))(items) } },
          },
          scales: {
            x: { grid: { display: false } },
            y: { grid: zeroGrid, ticks: { callback: v => T[METRICS[opts.keyRef ? opts.keyRef() : key].f](v) } },
          },
        },
      });
      return register(chart, 'datasets');
    }
    function register(chart, mode, rebuild) {
      registry.push({ chart, mode, rebuild });
      status.charts++;
      return chart;
    }
    function apply() {
      registry.forEach(({ chart, mode, rebuild }) => {
        if (mode === 'datasets') chart.data.datasets.forEach((d, i) => chart.setDatasetVisibility(i, visible.has(d.company)));
        if (mode === 'labels') rebuild(chart);
        chart.update();
      });
      document.querySelectorAll('.chip[data-c]').forEach(b => b.setAttribute('aria-pressed', visible.has(b.dataset.c)));
    }
    function toggle(c) {
      if (!CO.includes(c)) return;
      if (visible.has(c)) { if (visible.size === 1) return; visible.delete(c); } else visible.add(c);
      apply();
    }

    // company chips
    const chips = document.getElementById('chips');
    chips.insertAdjacentHTML('beforeend', CO.map(c =>
      `<button type="button" class="chip" data-c="${c}" aria-pressed="true" style="--c:${COLORS[c]}"><i aria-hidden="true"></i>${c}</button>`).join('') +
      '<button type="button" class="chip all">Show all</button>');
    chips.addEventListener('click', e => {
      const b = e.target.closest('.chip'); if (!b) return;
      if (b.classList.contains('all')) { CO.forEach(c => visible.add(c)); apply(); } else toggle(b.dataset.c);
    });

    // main chart with metric dropdown
    let mainKey = 'ebitda_margin';
    const sel = document.getElementById('metric-select');
    sel.innerHTML = Object.entries(METRICS).map(([k, m]) => `<option value="${k}">${m.label}</option>`).join('');
    const main = lineChart('c-main', mainKey, { keyRef: () => mainKey });
    sel.addEventListener('change', () => {
      mainKey = sel.value;
      main.data.datasets.forEach(d => { d.data = YEARS.map(fy => get(d.company, fy)[mainKey] ?? null); });
      document.getElementById('main-title').textContent = METRICS[mainKey].label;
      document.getElementById('main-unit').textContent = METRICS[mainKey].unit;
      setTerm(document.getElementById('main-title').parentElement, termOf(mainKey));
      main.update();
    });
    document.getElementById('main-unit').textContent = METRICS[mainKey].unit;

    lineChart('c-pat', 'pat_adj_margin', {
      extra: years => [{
        label: 'Max (reported)', company: 'Max', data: years.map(fy => get('Max', fy).pat_margin ?? null),
        borderColor: COLORS.Max, backgroundColor: '#fff', borderDash: [6, 4], borderWidth: 2, pointRadius: 3.5, pointStyle: 'rectRot', cubicInterpolationMode: 'monotone',
      }],
    });
    lineChart('c-roce', 'roce');
    lineChart('c-roe', 'roe');
    lineChart('c-rev', 'revenue');
    lineChart('c-yoy', 'rev_growth');
    lineChart('c-occ', 'occupancy_pct');
    lineChart('c-arpob', 'arpob_per_day');
    lineChart('c-alos', 'alos_days');
    lineChart('c-de', 'de_ratio');
    lineChart('c-nde', 'netdebt_ebitda');
    lineChart('c-icr', 'icr');
    lineChart('c-cc', 'cash_conversion', { from: 'FY2022' });

    // scatter: ARPOB vs margin / ROCE
    function scatter(id, yKey) {
      const ds = CO.map(c => ({
        label: c, company: c, backgroundColor: COLORS[c], borderColor: '#fff', borderWidth: 1, pointRadius: 6, pointHoverRadius: 8,
        data: YEARS.map(fy => ({ x: get(c, fy).arpob_per_day, y: get(c, fy)[yKey], fy })).filter(p => p.x != null && p.y != null),
      }));
      return register(new Chart(document.getElementById(id), {
        type: 'scatter', data: { datasets: ds },
        options: {
          plugins: {
            legend: { position: 'bottom', onClick: legendClick },
            tooltip: { callbacks: { label: c => {
              const parts = [` ${c.dataset.label} ${c.raw.fy}: ARPOB ${F.inr(c.raw.x)}`, `${METRICS[yKey].label} ${F.pct(c.raw.y)}`];
              return c.chart.width < 400 ? parts : parts.join(', ');
            }, footer: foot('arpob_per_day', yKey) } },
          },
          scales: {
            x: { title: { display: true, text: 'ARPOB, ₹ per occupied bed per day' }, ticks: { callback: T.inr } },
            y: { title: { display: true, text: METRICS[yKey].label + ', %' }, ticks: { callback: T.pct }, grid: zeroGrid },
          },
        },
      }), 'datasets');
    }
    scatter('c-sc1', 'ebitda_margin');
    scatter('c-sc2', 'roce');

    // CAGR bars: one bar per company and period, company colours
    const cagrData = () => CO.filter(c => visible.has(c));
    const alpha = h => h + '59';
    const cagr = new Chart(document.getElementById('c-cagr'), {
      type: 'bar',
      data: { labels: [], datasets: [] },
      options: {
        plugins: {
          legend: { position: 'bottom', labels: { usePointStyle: false, boxWidth: 18, generateLabels: () => [
            { text: `${short(YEARS[0])}–${short(LAST)}`, fillStyle: '#555', strokeStyle: '#555', lineWidth: 2 },
            { text: `${short(YEARS[1])}–${short(LAST)}`, fillStyle: '#55555559', strokeStyle: '#555', lineWidth: 2 }] }, onClick: () => {} },
          tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${F.pct(c.raw)} a year`, footer: foot('cagr') } },
        },
        scales: { x: { grid: { display: false } }, y: { beginAtZero: true, ticks: { callback: T.pct } } },
      },
    });
    const rebuildCagr = ch => {
      const cs = cagrData();
      ch.data.labels = cs;
      ch.data.datasets = [
        { label: `${short(YEARS[0])}–${short(LAST)}`, data: cs.map(c => D.cagr[c].cagr_21_25), backgroundColor: cs.map(c => COLORS[c]), borderColor: cs.map(c => COLORS[c]), borderWidth: 2 },
        { label: `${short(YEARS[1])}–${short(LAST)}`, data: cs.map(c => D.cagr[c].cagr_22_25), backgroundColor: cs.map(c => alpha(COLORS[c])), borderColor: cs.map(c => COLORS[c]), borderWidth: 2 },
      ];
    };
    rebuildCagr(cagr); cagr.update();
    register(cagr, 'labels', rebuildCagr);

    // payer mix: stacked horizontal bars (not affected by the company toggle)
    const PCOL = { cash_pct: '#3B3B3B', insurance_pct: '#8E8E8E', govt_pct: '#D6112A', intl_pct: '#F29AA2', other_pct: '#DADADA' };
    const pm = D.payer_mix_fy2025;
    register(new Chart(document.getElementById('c-payer'), {
      type: 'bar',
      data: { labels: pm.map(p => p.company), datasets: PAY.map(([k, l]) => ({
        label: l, data: pm.map(p => p[k] ?? 0), backgroundColor: PCOL[k], borderColor: '#fff', borderWidth: 1, stack: 's' })) },
      options: {
        indexAxis: 'y',
        plugins: { legend: { position: 'bottom' }, tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${num(c.raw, 1)}%`, footer: foot('payer_mix') } } },
        scales: { x: { stacked: true, max: 100, ticks: { callback: T.pct } }, y: { stacked: true, grid: { display: false } } },
      },
    }), 'static');
  }

  /* ---------- nav: highlight the current section ---------- */
  const links = [...document.querySelectorAll('.navlinks a')];
  const secObs = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    links.forEach(a => a.toggleAttribute('aria-current', a.getAttribute('href') === '#' + e.target.id));
    const cur = links.find(a => a.hasAttribute('aria-current'));
    if (cur) { cur.setAttribute('aria-current', 'true'); cur.parentElement.scrollTo({ left: cur.offsetLeft - 40, behavior: 'smooth' }); }
  }), { rootMargin: '-45% 0px -50% 0px' });
  links.forEach(a => { const s = document.querySelector(a.getAttribute('href')); if (s) secObs.observe(s); });

  /* ---------- scroll effects (from the starter) ---------- */
  const bar = document.querySelector('.progress'), fly = document.querySelector('.fly');
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const clamp = v => Math.min(1, Math.max(0, v));
  if (!still) document.documentElement.classList.add('motion');
  const stage = fly.querySelector('.stage'), head = fly.querySelector('.head');
  const big = fly.querySelector('.tile.big'), end = fly.querySelector('.final');
  const small = [...fly.querySelectorAll('.tile:not(.big)')];
  let shown = null;

  function draw(p) {
    small.forEach((el, i) => {
      const q = clamp((p - .06 - i * .12) / .24);
      el.style.transform = `translateZ(${q * q * 800}px)`;
      el.style.opacity = 1 - clamp((q - .6) / .4);
      el.style.visibility = q === 1 ? 'hidden' : 'visible';
    });
    head.style.opacity = 1 - clamp(p / .12);
    const z = clamp((p - .6) / .22);
    const cover = Math.max(stage.clientWidth / big.offsetWidth, stage.clientHeight / big.offsetHeight) * 1.25;
    big.style.transform = `scale(${1 + z * z * (cover - 1)})`;
    for (const el of big.children) el.style.opacity = 1 - clamp((z - .1) / .35);
    const f = clamp((p - .76) / .07);
    end.style.opacity = f;
    end.style.visibility = f ? 'visible' : 'hidden';
  }
  function tick() {
    const root = document.documentElement;
    bar.style.transform = `scaleX(${clamp(scrollY / (root.scrollHeight - innerHeight))})`;
    if (!still) {
      const r = fly.getBoundingClientRect();
      const goal = clamp((64 - r.top) / (r.height - stage.clientHeight));
      if (shown === null) shown = goal;
      shown += (goal - shown) * .14;
      if (Math.abs(goal - shown) < .0005) shown = goal;
      draw(shown);
    }
    placeTip();
    requestAnimationFrame(tick);
  }
  tick();
  const seen = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('in'); seen.unobserve(e.target); }
  }));
  document.querySelectorAll('.rise').forEach(el => seen.observe(el));
  status.ready = true;
})();
