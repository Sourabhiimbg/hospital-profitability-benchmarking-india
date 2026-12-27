-- schema.sql
-- Tables in data/hospitals.db, as created in notebooks/03_sql.ipynb.
-- Every table is keyed on company_id (+ fy); child tables reference companies(company_id).
-- The v_kpis view is defined in analysis_queries.sql.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS companies (
    company_id    TEXT PRIMARY KEY,
    company_name  TEXT,
    listed_name   TEXT,
    hq_city       TEXT
);

CREATE TABLE IF NOT EXISTS financials (
    company_id                 TEXT,
    fy                         TEXT,
    revenue                    REAL,
    other_income               REAL,
    employee_cost              REAL,
    total_expenses             REAL,
    finance_cost               REAL,
    dep_amort                  REAL,
    exceptional_items          REAL,
    pbt                        REAL,
    total_tax                  REAL,
    pat                        REAL,
    pat_adj                    REAL,
    total_assets               REAL,
    total_equity               REAL,
    total_current_assets       REAL,
    total_current_liabilities  REAL,
    borrowings_noncurrent      REAL,
    borrowings_current         REAL,
    cash                       REAL,
    other_bank_balances        REAL,
    lease_liab_current         REAL,
    lease_liab_noncurrent      REAL,
    cfo                        REAL,
    capex                      REAL,
    PRIMARY KEY (company_id, fy),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

CREATE TABLE IF NOT EXISTS operations (
    company_id     TEXT,
    fy             TEXT,
    beds           INTEGER,
    occupancy_pct  REAL,
    arpob_per_day  REAL,
    alos_days      REAL,
    ip_volume      INTEGER,
    op_volume      INTEGER,
    PRIMARY KEY (company_id, fy),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

CREATE TABLE IF NOT EXISTS payer_mix (
    company_id      TEXT,
    fy              TEXT,
    cash_pct        REAL,
    insurance_pct   REAL,
    govt_pct        REAL,
    intl_pct        REAL,
    other_pct       REAL,
    basis           TEXT,
    cash_incl_intl  TEXT,
    source          TEXT,
    PRIMARY KEY (company_id, fy),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);
