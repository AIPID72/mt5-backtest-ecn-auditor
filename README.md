# MT5 Backtest ECN Commission Auditor & Strategy Tester HTML Parser (Python)

A zero-dependency Python 3.8+ CLI utility that parses MetaTrader 5 Strategy Tester HTML reports (`UTF-16` / `UTF-8`, EN/ES/DE/RU headers) and audits them for hidden backtest distortions before running an Expert Advisor on live or prop firm capital.

## Why This Tool Exists

Many MT5 backtests (especially custom tick data feeds) are exported with `$0.00` round-turn commissions. A micro-scalper that shows `PF 1.30` at `$0.00` commission often turns negative once standard `$7.00/lot` ECN fees (or `$8.00/lot` at `0.01` micro-lots due to broker per-side rounding) are applied.

This CLI extracts the closed deals table locally and computes:
- **Zero-Commission Warning:** Flags reports with `$0.00` reported commissions.
- **ECN Drag Recalculation:** Replaces reported commissions with `$7.00/lot` round-turn (configurable via `--ecn-per-lot`) and `$8.00/lot` micro-lot stress.
- **Breakeven Cost per Lot:** Exact dollar commission ceiling per lot before net expectancy turns negative.
- **Martingale Lot-Ratio Check:** Flags `max_lot / min_lot >= 1.35x`.
- **Ex-Top-5 Dependency:** Net profit and Profit Factor after removing the 5 largest winning trades.

## Quick Start (1 Command, Zero Dependencies)

```bash
python mt5_ecn_audit.py sample_mt5_report.html
```

Custom ECN rate and JSON output:

```bash
python mt5_ecn_audit.py path/to/ReportTester.html --ecn-per-lot 7.00 --json
```

## Example Output

```text
=== MT5 Backtest ECN Commission Audit ===
Report:                  sample_mt5_report.html
Closed Deals:            12 (total deal rows: 24)
Total Volume (lots):     1.20
[!] Zero commissions detected ($0.00) in report
Gross Profit:            $82.00
Reported Commission:     $0.00
Reported Swap:           $-0.82
Reported Net Profit:     $81.18 (PF: 2.66)
Recalculated @ $7.00/lot: Net $72.78 | PF: 2.41
Micro-Lot Stress @ $8.00/lot: Net $71.58 | PF: 2.37
Breakeven Cost/Lot:      $67.65
Martingale Lot-Ratio:    1.00x (min 0.1, max 0.1) [OK (< 1.35x)]
Ex-Top-5 @ $7.00/lot:   Net $-13.90 | PF: 0.73
```

## Full Browser & Windows Desktop Suite

![MT5/MT4 Backtest & Portfolio Forensics Overview](preview_forensic_score.png)

| Edition | Cost | Key Capabilities | Link |
| :--- | :--- | :--- | :--- |
| **This CLI (`mt5_ecn_audit.py`)** | Free (MIT) | Terminal audit of MT5 Deals HTML, `$7/$8` ECN drag, Breakeven Cost/Lot, Martingale ratio, Ex-Top-5 | Included in this repo |
| **Free Online Browser Checker** | Free (`€0`) | 100% client-side drag-and-drop MT5/MT4 HTML forensic checker with charts and 6-pillar score | [MT5 Backtest Checker Online](https://mt5-forensics-tools.pages.dev/mt5-backtest-checker/) |
| **Windows Desktop App (`MT5/MT4 Backtest & Portfolio Forensics`)** | Freemium | Offline desktop suite: 2-20 EA Risk-Parity Portfolio Combiner, 2-Phase Prop Firm Simulator, 5,000-Run Monte Carlo, Live Parity | [Microsoft Store](https://apps.microsoft.com/detail/9P76PR240BHM) / [Gumroad Free](https://aipid.gumroad.com/l/aipid-forensics-free) |
