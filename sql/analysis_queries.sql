-- analysis_queries.sql
-- Hospital profitability benchmarking: Apollo, Fortis, Max, Medanta, Narayana (FY2021-FY2025)
-- Database: data/hospitals.db (SQLite). Tables: companies, financials, operations, payer_mix.
-- Key on every table: (company_id, fy). Amounts in Rs crore.
--
-- Formulas are the same as notebooks/01_cleaning.ipynb:
--   EBITDA           = PBT + finance cost + D&A - other income - exceptional items (NULL -> 0 here only)
--   EBIT             = EBITDA - D&A
--   Gross debt       = non-current + current borrowings (lease liabilities excluded)
--   Net debt         = gross debt - cash - other bank balances (NULL -> 0)
--   Capital employed = total equity + gross debt
--   ROCE             = EBIT / average(opening, closing) capital employed; FY2021 = NULL
--   D/E              = gross debt / total equity
--   Net debt/EBITDA  = net debt / EBITDA
--   Interest cover   = EBIT / finance cost
--   Cash conversion  = CFO / PAT, NULL when PAT <= 0
--   Revenue growth   = revenue / previous-year revenue - 1
--   CAGR             = (end revenue / start revenue)^(1/years) - 1
-- Run in notebooks/03_sql.ipynb. Each query is marked with "-- name:".

-- name: q1_ebitda_rank_fy25
-- Q1. Which chain had the best EBITDA margin in FY2025?
SELECT
    f.company_id,
    ROUND(f.revenue, 1)                          AS revenue,
    ROUND((f.pbt + f.finance_cost + f.dep_amort - f.other_income - COALESCE(f.exceptional_items, 0)), 1)  AS ebitda,
    ROUND(100.0 * (f.pbt + f.finance_cost + f.dep_amort - f.other_income - COALESCE(f.exceptional_items, 0)) / f.revenue, 1) AS ebitda_margin_pct
FROM financials AS f
WHERE f.fy = 'FY2025'
ORDER BY ebitda_margin_pct DESC;

-- name: q2_ebitda_rank_by_year
-- Q2. How did each chain rank on EBITDA margin in every year?
WITH m AS (
    SELECT
        f.company_id,
        f.fy,
        100.0 * (f.pbt + f.finance_cost + f.dep_amort - f.other_income - COALESCE(f.exceptional_items, 0)) / f.revenue AS ebitda_margin_pct
    FROM financials AS f
)
SELECT
    fy,
    company_id,
    ROUND(ebitda_margin_pct, 1) AS ebitda_margin_pct,
    RANK() OVER (PARTITION BY fy ORDER BY ebitda_margin_pct DESC) AS margin_rank
FROM m
ORDER BY fy, margin_rank;

-- name: q3_revenue_yoy
-- Q3. How fast did revenue grow each year?
SELECT
    company_id,
    fy,
    ROUND(revenue, 1)                                  AS revenue,
    ROUND(LAG(revenue) OVER w, 1)                      AS prev_revenue,
    ROUND(100.0 * (revenue / LAG(revenue) OVER w - 1), 1) AS rev_growth_pct
FROM financials
WINDOW w AS (PARTITION BY company_id ORDER BY fy)
ORDER BY company_id, fy;

-- name: q4_revenue_cagr
-- Q4. Which chain grew revenue fastest over the whole period (CAGR)?
WITH rev AS (
    SELECT
        company_id,
        MAX(CASE WHEN fy = 'FY2021' THEN revenue END) AS rev_fy21,
        MAX(CASE WHEN fy = 'FY2022' THEN revenue END) AS rev_fy22,
        MAX(CASE WHEN fy = 'FY2025' THEN revenue END) AS rev_fy25
    FROM financials
    GROUP BY company_id
)
SELECT
    company_id,
    ROUND(rev_fy21, 1) AS rev_fy21,
    ROUND(rev_fy22, 1) AS rev_fy22,
    ROUND(rev_fy25, 1) AS rev_fy25,
    ROUND(100.0 * (POWER(rev_fy25 / rev_fy21, 1.0 / 4) - 1), 1) AS cagr_21_25_pct,
    ROUND(100.0 * (POWER(rev_fy25 / rev_fy22, 1.0 / 3) - 1), 1) AS cagr_22_25_pct
FROM rev
ORDER BY cagr_21_25_pct DESC;

-- name: q5_roce
-- Q5. How much operating profit does each chain earn on the capital it uses (ROCE)?
WITH ce AS (
    SELECT
        f.company_id,
        f.fy,
        (f.pbt + f.finance_cost + f.dep_amort - f.other_income - COALESCE(f.exceptional_items, 0)) - f.dep_amort AS ebit,
        f.total_equity + f.borrowings_noncurrent + f.borrowings_current AS capital_employed
    FROM financials AS f
),
w AS (
    SELECT
        *,
        LAG(capital_employed) OVER (PARTITION BY company_id ORDER BY fy) AS prev_ce
    FROM ce
)
SELECT
    company_id,
    fy,
    ROUND(ebit, 1)                                        AS ebit,
    ROUND(capital_employed, 1)                            AS capital_employed,
    ROUND(prev_ce, 1)                                     AS prev_ce,
    ROUND((capital_employed + prev_ce) / 2.0, 1)          AS avg_ce,
    ROUND(100.0 * ebit / ((capital_employed + prev_ce) / 2.0), 1) AS roce_pct
FROM w
ORDER BY company_id, fy;

-- name: q6_leverage
-- Q6. How leveraged is each chain, and can it service its interest?
WITH b AS (
    SELECT
        f.company_id,
        f.fy,
        f.total_equity,
        f.finance_cost,
        (f.pbt + f.finance_cost + f.dep_amort - f.other_income - COALESCE(f.exceptional_items, 0)) AS ebitda,
        (f.pbt + f.finance_cost + f.dep_amort - f.other_income - COALESCE(f.exceptional_items, 0)) - f.dep_amort AS ebit,
        f.borrowings_noncurrent + f.borrowings_current AS gross_debt,
        f.borrowings_noncurrent + f.borrowings_current
            - f.cash - COALESCE(f.other_bank_balances, 0) AS net_debt
    FROM financials AS f
)
SELECT
    company_id,
    fy,
    ROUND(gross_debt, 1)              AS gross_debt,
    ROUND(net_debt, 1)                AS net_debt,
    ROUND(gross_debt / total_equity, 2) AS de_ratio,
    ROUND(net_debt / ebitda, 2)       AS netdebt_ebitda,
    ROUND(ebit / finance_cost, 2)     AS interest_cover
FROM b
ORDER BY company_id, fy;

-- name: q7_fy25_ops_payer
-- Q7. In FY2025, how do operating KPIs and payer mix line up with profitability?
SELECT
    f.company_id,
    o.beds,
    o.occupancy_pct,
    o.arpob_per_day,
    ROUND(100.0 * (f.pbt + f.finance_cost + f.dep_amort - f.other_income - COALESCE(f.exceptional_items, 0)) / f.revenue, 1) AS ebitda_margin_pct,
    p.govt_pct,
    p.basis AS payer_mix_basis
FROM financials AS f
JOIN operations AS o
    ON o.company_id = f.company_id AND o.fy = f.fy
LEFT JOIN payer_mix AS p
    ON p.company_id = f.company_id AND p.fy = f.fy
WHERE f.fy = 'FY2025'
ORDER BY ebitda_margin_pct DESC;

-- name: q8_avg_fy22_fy25
-- Q8. What does each chain look like on average, ignoring the COVID year FY2021?
WITH base AS (
    SELECT
        f.company_id,
        f.fy,
        f.revenue,
        f.pat,
        f.cfo,
        f.total_equity,
        f.finance_cost,
        (f.pbt + f.finance_cost + f.dep_amort - f.other_income - COALESCE(f.exceptional_items, 0)) AS ebitda,
        (f.pbt + f.finance_cost + f.dep_amort - f.other_income - COALESCE(f.exceptional_items, 0)) - f.dep_amort AS ebit,
        f.borrowings_noncurrent + f.borrowings_current AS gross_debt,
        f.borrowings_noncurrent + f.borrowings_current
            - f.cash - COALESCE(f.other_bank_balances, 0) AS net_debt,
        f.total_equity + f.borrowings_noncurrent + f.borrowings_current AS capital_employed
    FROM financials AS f
),
w AS (
    SELECT
        *,
        LAG(capital_employed) OVER (PARTITION BY company_id ORDER BY fy) AS prev_ce,
        LAG(revenue)          OVER (PARTITION BY company_id ORDER BY fy) AS prev_revenue
    FROM base
),
r AS (
    SELECT
        company_id,
        fy,
        100.0 * ebitda / revenue                               AS ebitda_margin,
        100.0 * pat / revenue                                  AS pat_margin,
        100.0 * ebit / ((capital_employed + prev_ce) / 2.0)    AS roce,
        100.0 * (revenue / prev_revenue - 1)                   AS rev_growth,
        gross_debt / total_equity                              AS de_ratio,
        net_debt / ebitda                                      AS netdebt_ebitda,
        ebit / finance_cost                                    AS icr,
        CASE WHEN pat > 0 THEN cfo / pat END                   AS cash_conversion
    FROM w
)
SELECT
    company_id,
    COUNT(*)                         AS years,
    ROUND(AVG(ebitda_margin), 1)     AS avg_ebitda_margin_pct,
    ROUND(AVG(pat_margin), 1)        AS avg_pat_margin_pct,
    ROUND(AVG(roce), 1)              AS avg_roce_pct,
    ROUND(AVG(rev_growth), 1)        AS avg_rev_growth_pct,
    ROUND(AVG(de_ratio), 2)          AS avg_de_ratio,
    ROUND(AVG(netdebt_ebitda), 2)    AS avg_netdebt_ebitda,
    ROUND(AVG(icr), 2)               AS avg_interest_cover,
    ROUND(AVG(cash_conversion), 2)   AS avg_cash_conversion
FROM r
WHERE fy <> 'FY2021'
GROUP BY company_id
ORDER BY avg_ebitda_margin_pct DESC;

-- name: v_kpis
-- Q9. One clean table with every ratio per company-year, for Power BI / Excel.
-- CAGR is per company, so it repeats on each of that company's 5 rows. govt_pct exists for FY2025 only.
DROP VIEW IF EXISTS v_kpis;

CREATE VIEW v_kpis AS
WITH base AS (
    SELECT
        f.company_id,
        f.fy,
        f.revenue,
        f.pat,
        f.pat_adj,
        f.cfo,
        f.capex,
        f.total_equity,
        f.finance_cost,
        f.dep_amort,
        (f.pbt + f.finance_cost + f.dep_amort - f.other_income - COALESCE(f.exceptional_items, 0)) AS ebitda,
        f.borrowings_noncurrent + f.borrowings_current AS gross_debt,
        f.cash,
        f.other_bank_balances
    FROM financials AS f
),
b2 AS (
    SELECT
        *,
        ebitda - dep_amort                                    AS ebit,
        gross_debt - cash - COALESCE(other_bank_balances, 0)  AS net_debt,
        total_equity + gross_debt                             AS capital_employed
    FROM base
),
w AS (
    SELECT
        *,
        LAG(capital_employed) OVER (PARTITION BY company_id ORDER BY fy) AS prev_ce,
        LAG(revenue)          OVER (PARTITION BY company_id ORDER BY fy) AS prev_revenue
    FROM b2
),
g AS (
    SELECT
        company_id,
        100.0 * (POWER(MAX(CASE WHEN fy = 'FY2025' THEN revenue END)
                     / MAX(CASE WHEN fy = 'FY2021' THEN revenue END), 1.0 / 4) - 1) AS cagr_21_25,
        100.0 * (POWER(MAX(CASE WHEN fy = 'FY2025' THEN revenue END)
                     / MAX(CASE WHEN fy = 'FY2022' THEN revenue END), 1.0 / 3) - 1) AS cagr_22_25
    FROM financials
    GROUP BY company_id
)
SELECT
    w.company_id,
    c.company_name,
    w.fy,
    w.revenue,
    w.ebitda,
    100.0 * w.ebitda / w.revenue                                AS ebitda_margin,
    w.ebit,
    w.pat,
    100.0 * w.pat / w.revenue                                   AS pat_margin,
    w.pat_adj,
    100.0 * w.pat_adj / w.revenue                               AS pat_adj_margin,
    w.cfo,
    w.capex,
    w.cfo - w.capex                                             AS fcf,
    w.gross_debt,
    w.net_debt,
    w.capital_employed,
    w.prev_ce,
    (w.capital_employed + w.prev_ce) / 2.0                      AS avg_ce,
    100.0 * w.ebit / ((w.capital_employed + w.prev_ce) / 2.0)   AS roce,
    w.gross_debt / w.total_equity                               AS de_ratio,
    w.net_debt / w.ebitda                                       AS netdebt_ebitda,
    w.ebit / w.finance_cost                                     AS icr,
    CASE WHEN w.pat > 0 THEN w.cfo / w.pat END                  AS cash_conversion,
    100.0 * (w.revenue / w.prev_revenue - 1)                    AS rev_growth,
    g.cagr_21_25,
    g.cagr_22_25,
    o.beds,
    o.occupancy_pct,
    o.arpob_per_day,
    o.alos_days,
    p.govt_pct
FROM w
JOIN companies       AS c ON c.company_id = w.company_id
JOIN g                    ON g.company_id = w.company_id
LEFT JOIN operations AS o ON o.company_id = w.company_id AND o.fy = w.fy
LEFT JOIN payer_mix  AS p ON p.company_id = w.company_id AND p.fy = w.fy;
