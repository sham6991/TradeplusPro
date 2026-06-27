# Paper Report Exports

Reports are written under `reports/paper_trading/YYYY-MM-DD/` or the configured project-local
folder. CSV files cover summary, orders, trades, and ledger. JSON contains the safe audit trail.

The combined Excel workbook has Summary, Trades, Orders, Ledger, Charges, Rejected Orders, Missed
Trades, Risk Metrics, Real Readiness, Settings, and Audit Log sheets. `openpyxl` is a declared
runtime dependency. If Excel fails, CSV/JSON still save and the API returns a warning; CSV failure
is surfaced as an error.
