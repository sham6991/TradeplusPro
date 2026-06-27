# Paper Charges and P&L

Closed gross P&L uses actual weighted paper fills:

`(exit average - entry average) × quantity`

Net P&L subtracts an explicitly estimated Zerodha-like option charge model: brokerage, STT,
exchange transaction charges, SEBI charges, GST, and stamp duty. The rates are configurable-code
estimates, not a broker contract or tax statement, and may change. The report marks them
`estimated`.

The account posts net—not gross—P&L. This is essential for scalping, where charges can consume a
large share of small gross profits.
