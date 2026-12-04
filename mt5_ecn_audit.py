#!/usr/bin/env python3
"""
MT5 Backtest ECN Commission Auditor (CLI)
Zero-dependency Python 3.8+ parser for MetaTrader 5 Strategy Tester HTML reports.
Detects $0.00 commission bias, recalculates net expectancy at $7/$8 per lot ECN drag,
checks Martingale lot ratios, and measures Ex-Top-5 trade dependency.
"""

import argparse
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from typing import Dict, List, Optional, Tuple


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: List[List[str]] = []
        self._in_row = False
        self._in_cell = False
        self._current_row: List[str] = []
        self._current_cell: List[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        t = tag.lower()
        if t == "tr":
            self._in_row = True
            self._current_row = []
        elif t in ("td", "th") and self._in_row:
            self._in_cell = True
            self._current_cell = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("td", "th") and self._in_cell:
            text = " ".join("".join(self._current_cell).split())
            self._current_row.append(text)
            self._in_cell = False
        elif t == "tr" and self._in_row:
            if any(c for c in self._current_row):
                self._rows_append(self._current_row)
            self._in_row = False

    def _rows_append(self, row: List[str]) -> None:
        self.rows.append(row)

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._current_cell.append(data)


def read_html_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    if raw[:3] == b"\xef\xbb\xbf":
        return raw.decode("utf-8-sig", errors="replace")
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def parse_decimal(cell: str) -> Decimal:
    cleaned = cell.replace("\xa0", "").replace(" ", "").strip()
    if not cleaned:
        return Decimal("0")
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    cleaned = re.sub(r"[^0-9.\-+]", "", cleaned)
    if not cleaned or cleaned in ("+", "-", "."):
        return Decimal("0")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return Decimal("0")


HEADER_ALIASES = {
    "time": {"time", "tiempo", "hora", "zeit", "время"},
    "deal": {"deal", "transacción", "transaccion", "сделка"},
    "symbol": {"symbol", "símbolo", "simbolo", "символ"},
    "type": {"type", "tipo", "typ", "тип"},
    "direction": {"direction", "dirección", "direccion", "richtung", "направление"},
    "volume": {"volume", "volumen", "объем", "объём"},
    "commission": {"commission", "comisión", "comision", "kommission", "комиссия"},
    "swap": {"swap", "своп"},
    "profit": {"profit", "beneficio", "gewinn", "прибыль"},
}

CLOSE_DIRECTIONS = {"out", "in/out", "out by"}
NON_TRADE_TYPES = {"balance", "deposit", "withdrawal", "credit", "bonus", "charge", "correction"}


def map_header(row: List[str]) -> Optional[Dict[str, int]]:
    mapping: Dict[str, int] = {}
    for idx, cell in enumerate(row):
        norm = cell.strip().lower()
        for key, aliases in HEADER_ALIASES.items():
            if norm in aliases and key not in mapping:
                mapping[key] = idx
    required = {"time", "volume", "commission", "swap", "profit"}
    if required.issubset(mapping.keys()) and ("deal" in mapping or "direction" in mapping):
        return mapping
    return None


def calc_profit_factor(pnls: List[Decimal]) -> Optional[Decimal]:
    gross_win = sum((p for p in pnls if p > 0), Decimal("0"))
    gross_loss = sum((-p for p in pnls if p < 0), Decimal("0"))
    if gross_loss == 0:
        return None if gross_win == 0 else Decimal("999.99")
    return (gross_win / gross_loss).quantize(Decimal("0.01"))


def audit_report(path: Path, ecn_per_lot: Decimal) -> Dict[str, object]:
    html_text = read_html_text(path)
    parser = _TableParser()
    parser.feed(html_text)

    col_map: Optional[Dict[str, int]] = None
    closed_trades: List[Tuple[Decimal, Decimal, Decimal]] = []
    reported_commission = Decimal("0")
    total_trade_rows = 0

    for row in parser.rows:
        maybe_header = map_header(row)
        if maybe_header is not None:
            col_map = maybe_header
            continue

        if col_map is None:
            continue

        if len(row) <= max(col_map.values()):
            if len(row) <= 3:
                col_map = None
            continue

        time_val = row[col_map["time"]].strip()
        if not re.match(r"^\d{4}\.\d{2}\.\d{2}", time_val):
            continue

        trade_type = row[col_map["type"]].strip().lower() if "type" in col_map else ""
        if trade_type in NON_TRADE_TYPES:
            continue

        comm = parse_decimal(row[col_map["commission"]])
        swap = parse_decimal(row[col_map["swap"]])
        profit = parse_decimal(row[col_map["profit"]])
        vol = parse_decimal(row[col_map["volume"]])

        reported_commission += comm
        total_trade_rows += 1

        direction = row[col_map["direction"]].strip().lower() if "direction" in col_map else ""
        is_close = direction in CLOSE_DIRECTIONS if direction else (profit != 0 or swap != 0)
        if is_close and vol > 0:
            closed_trades.append((vol, profit, swap))

    if not closed_trades:
        raise ValueError(f"No closed deals found in {path}")

    total_volume = sum((t[0] for t in closed_trades), Decimal("0"))
    gross_profit = sum((t[1] for t in closed_trades), Decimal("0"))
    reported_swap = sum((t[2] for t in closed_trades), Decimal("0"))
    reported_net = gross_profit + reported_commission + reported_swap

    vols = [t[0] for t in closed_trades]
    min_vol = min(vols)
    max_vol = max(vols)
    lot_ratio = (max_vol / min_vol).quantize(Decimal("0.01")) if min_vol > 0 else Decimal("0")
    martingale_flag = lot_ratio >= Decimal("1.35")

    reported_pnls = [t[1] + t[2] for t in closed_trades]
    # Approximate reported PF using closed deal profit + swap when commission is split across in/out deals.
    if reported_commission != 0 and total_volume > 0:
        avg_comm_per_lot = reported_commission / total_volume
        reported_pnls = [t[1] + t[2] + (t[0] * avg_comm_per_lot) for t in closed_trades]
    reported_pf = calc_profit_factor(reported_pnls)

    ecn_pnls = [t[1] + t[2] - (t[0] * ecn_per_lot) for t in closed_trades]
    ecn_net = sum(ecn_pnls, Decimal("0"))
    ecn_pf = calc_profit_factor(ecn_pnls)

    micro_rate = Decimal("8.00")
    micro_pnls = [t[1] + t[2] - (t[0] * micro_rate) for t in closed_trades]
    micro_net = sum(micro_pnls, Decimal("0"))
    micro_pf = calc_profit_factor(micro_pnls)

    breakeven_cost_per_lot = (
        ((gross_profit + reported_swap) / total_volume).quantize(Decimal("0.01"))
        if total_volume > 0
        else Decimal("0.00")
    )

    if len(ecn_pnls) > 5:
        ex5_pnls = sorted(ecn_pnls, reverse=True)[5:]
    else:
        ex5_pnls = list(ecn_pnls)
    ex5_net = sum(ex5_pnls, Decimal("0"))
    ex5_pf = calc_profit_factor(ex5_pnls)

    return {
        "file": str(path),
        "total_trade_rows": total_trade_rows,
        "closed_deals": len(closed_trades),
        "total_volume_lots": float(total_volume.quantize(Decimal("0.01"))),
        "zero_commission_warning": reported_commission == 0,
        "gross_profit": float(gross_profit.quantize(Decimal("0.01"))),
        "reported_commission": float(reported_commission.quantize(Decimal("0.01"))),
        "reported_swap": float(reported_swap.quantize(Decimal("0.01"))),
        "reported_net_profit": float(reported_net.quantize(Decimal("0.01"))),
        "reported_pf": float(reported_pf) if reported_pf is not None else None,
        "ecn_rate_per_lot": float(ecn_per_lot),
        "ecn_net_profit": float(ecn_net.quantize(Decimal("0.01"))),
        "ecn_pf": float(ecn_pf) if ecn_pf is not None else None,
        "micro_rate_per_lot": float(micro_rate),
        "micro_net_profit": float(micro_net.quantize(Decimal("0.01"))),
        "micro_pf": float(micro_pf) if micro_pf is not None else None,
        "breakeven_cost_per_lot": float(breakeven_cost_per_lot),
        "min_lot": float(min_vol),
        "max_lot": float(max_vol),
        "lot_ratio": float(lot_ratio),
        "martingale_flag": martingale_flag,
        "ex_top5_net_at_ecn": float(ex5_net.quantize(Decimal("0.01"))),
        "ex_top5_pf_at_ecn": float(ex5_pf) if ex5_pf is not None else None,
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Audit MT5 Strategy Tester HTML reports for $0 commission bias, ECN drag, Martingale lot ratios, and Ex-Top-5 dependency."
    )
    ap.add_argument("report", type=Path, help="Path to MT5 Strategy Tester HTML report")
    ap.add_argument(
        "--ecn-per-lot",
        type=Decimal,
        default=Decimal("7.00"),
        help="Round-turn ECN commission per 1.00 lot in account currency (default: 7.00)",
    )
    ap.add_argument("--json", action="store_true", help="Output JSON summary")
    args = ap.parse_args()

    if not args.report.is_file():
        print(f"Error: file not found: {args.report}", file=sys.stderr)
        return 1

    try:
        res = audit_report(args.report, args.ecn_per_lot)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(res, indent=2))
        return 0

    print("=== MT5 Backtest ECN Commission Audit ===")
    print(f"Report:                  {res['file']}")
    print(f"Closed Deals:            {res['closed_deals']} (total deal rows: {res['total_trade_rows']})")
    print(f"Total Volume (lots):     {res['total_volume_lots']:.2f}")
    if res["zero_commission_warning"]:
        print("[!] Zero commissions detected ($0.00) in report")
    print(f"Gross Profit:            ${res['gross_profit']:.2f}")
    print(f"Reported Commission:     ${res['reported_commission']:.2f}")
    print(f"Reported Swap:           ${res['reported_swap']:.2f}")
    print(f"Reported Net Profit:     ${res['reported_net_profit']:.2f} (PF: {res['reported_pf']})")
    print(
        f"Recalculated @ ${res['ecn_rate_per_lot']:.2f}/lot: Net ${res['ecn_net_profit']:.2f} | PF: {res['ecn_pf']}"
    )
    print(
        f"Micro-Lot Stress @ $8.00/lot: Net ${res['micro_net_profit']:.2f} | PF: {res['micro_pf']}"
    )
    print(f"Breakeven Cost/Lot:      ${res['breakeven_cost_per_lot']:.2f}")
    flag_txt = "FLAG (>= 1.35x)" if res["martingale_flag"] else "OK (< 1.35x)"
    print(
        f"Martingale Lot-Ratio:    {res['lot_ratio']:.2f}x (min {res['min_lot']}, max {res['max_lot']}) [{flag_txt}]"
    )
    print(
        f"Ex-Top-5 @ ${res['ecn_rate_per_lot']:.2f}/lot:   Net ${res['ex_top5_net_at_ecn']:.2f} | PF: {res['ex_top5_pf_at_ecn']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
