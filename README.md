# MT5 Backtest ECN Commission Auditor & Strategy Tester HTML Parser (Python)

A zero-dependency Python 3.8+ CLI utility that parses MetaTrader 5 Strategy Tester HTML reports (`UTF-16` / `UTF-8`, EN/ES/DE/RU headers) and audits them for hidden backtest distortions before running an Expert Advisor on live or prop firm capital.

## Why This Tool Exists

![MT5 Backtest ECN Commission Auditor Demo](assets/demo_mt5_ecn_audit.gif)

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

## AI Agent Skills (Agensi.io)

Integrate automated MT5 and MQL5 forensic checks into Claude Code / coding agents:

- **Creator Storefront:** [AIPID on Agensi.io](https://www.agensi.io/creators/aipid)
- **Skill (`$12`):** [MT5 Backtest ECN Auditor](https://www.agensi.io/skills/mt5-backtest-ecn-auditor)
- **Skill (`$19`):** [MQL5 EA Forensic Auditor](https://www.agensi.io/skills/mql5-ea-forensic-auditor)
- **Skill (`$9`):** [MT5 Live vs Backtest Slippage Reconciler](https://www.agensi.io/skills/mt5-live-vs-backtest-slippage-reconciler)
- **Skill (`$0` Free):** [Trading Strategy Overfitting & DSR Validator](https://www.agensi.io/skills/trading-strategy-overfitting-dsr-validator)

## Full Browser & Windows Desktop Suite (Microsoft Store Live `5/5`)

![MT5/MT4 Backtest & Portfolio Forensics Overview](preview_forensic_score.png)

- **Free Online Browser Checker:** [MT5 Backtest Checker (`100%` Client-Side)](https://mt5-forensics-tools.pages.dev/mt5-backtest-checker/)

| Windows Offline Utility (by AIPID) | Key Capabilities | Microsoft Store (Live) | Gumroad Free |
| :--- | :--- | :--- | :--- |
| **MT5/MT4 Backtest & Portfolio Forensics** | 2-20 EA Risk-Parity Combiner, 2-Phase Prop Simulator, Live Parity, 5,000 Monte Carlo | [Microsoft Store (`9P76PR240BHM`)](https://apps.microsoft.com/detail/9P76PR240BHM) | [Gumroad](https://aipid.gumroad.com/l/aipid-forensics-free) |
| **MT4/MT5/cTrader Tax FIFO & Prop Payout Ledger** | Chronological FIFO tax lots, ECB/Fed FX 2015-2026, 7-tab CPA `.xlsx` | [Microsoft Store (`9NVSWJXGX051`)](https://apps.microsoft.com/detail/9NVSWJXGX051) | [Gumroad](https://aipid.gumroad.com/l/tradetax-ledger-free) |
| **PDF Bank Statement to XLSX & QBO Offline** | Native + RapidOCR ONNX bank PDFs to Excel/QBO with `0.00 diff` check | [Microsoft Store (`9P7ZL1J95X1X`)](https://apps.microsoft.com/detail/9P7ZL1J95X1X) | [Gumroad](https://aipid.gumroad.com/l/statement-reconcile-free) |
| **Futures Backtest & Prop Firm Evaluator** | TradingView/Tradovate/NT8/TopstepX Apex vs Topstep Prop Simulator | [Microsoft Store (`9NP8DQZ70T4V`)](https://apps.microsoft.com/detail/9NP8DQZ70T4V) | [Gumroad](https://aipid.gumroad.com/l/tv-futures-prop-free) |
| **DemoForge Offline** | Windows click recorder, permanent PII blur, HTML5/GIF/MP4 export | [Microsoft Store (`9P4XTPWSZ0N5`)](https://apps.microsoft.com/detail/9P4XTPWSZ0N5) | [Gumroad](https://aipid.gumroad.com/l/demoforge-offline-free) |

## Recommended GitHub Topics SEO

`agent-skills`, `claude-code`, `metatrader5`, `mql5`, `backtesting`, `quant-trading`, `python`

## Feedback, Broken Formats & Ratings

- **Report a broken MT5/MT4 HTML or CSV trade report:** Open a [Broken Format Issue](.github/ISSUE_TEMPLATE/broken_format.md) with the sanitized header row (no account numbers) or a [Feature Request](.github/ISSUE_TEMPLATE/feature_request.md).
- **Found this useful?** Star this repository so other quants can find it, and if you use the Windows offline utility (**MT5/MT4 Backtest & Portfolio Forensics**), an honest rating on [Microsoft Store (`9P76PR240BHM`)](https://apps.microsoft.com/detail/9P76PR240BHM) helps guide the next release.
- **Windows Terminal Install (WinGet / Microsoft Store):** `winget install 9P76PR240BHM --source msstore`
