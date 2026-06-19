from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import yfinance as yf


def _price_from_row(row, side: str) -> float | None:
    bid = float(row.get("bid") or 0)
    ask = float(row.get("ask") or 0)
    last = float(row.get("lastPrice") or 0)
    if side == "buy":
        value = ask or last or bid
    else:
        value = bid or last or ask
    return value if value > 0 else None


def _choose_expiry(options: list[str], event_date: date) -> str | None:
    candidates: list[tuple[int, str]] = []
    for value in options:
        try:
            expiry = date.fromisoformat(value)
        except ValueError:
            continue
        days = (expiry - event_date).days
        if 1 <= days <= 45:
            candidates.append((days, value))
    if not candidates:
        return options[0] if options else None
    return sorted(candidates)[0][1]


def _nearest_strike(frame, target: float):
    if frame.empty:
        return None
    idx = (frame["strike"] - target).abs().idxmin()
    return frame.loc[idx]


def _contract(row, action: str, option_type: str, side: str) -> dict[str, Any]:
    return {
        "action": action,
        "type": option_type,
        "contract": str(row.get("contractSymbol", "")),
        "strike": float(row["strike"]),
        "price": _price_from_row(row, side),
        "iv": float(row.get("impliedVolatility") or 0) if row.get("impliedVolatility") is not None else None,
    }


async def build_us_option_plan(symbol: str, spot: float, event_date: date, strategy_name: str) -> dict[str, Any]:
    ticker = yf.Ticker(symbol)
    expiries = list(getattr(ticker, "options", []) or [])
    expiry = _choose_expiry(expiries, event_date)
    if not expiry:
        return {"available": False, "message": "没有找到可用到期日。"}
    chain = ticker.option_chain(expiry)
    calls = chain.calls.sort_values("strike")
    puts = chain.puts.sort_values("strike")
    width = max(1.0, round(spot * 0.03))
    legs: list[dict[str, Any]] = []
    if strategy_name == "Long Call":
        legs = [_contract(_nearest_strike(calls, spot * 1.01), "BUY", "CALL", "buy")]
    elif strategy_name == "Long Put":
        legs = [_contract(_nearest_strike(puts, spot * 0.99), "BUY", "PUT", "buy")]
    elif strategy_name == "Bull Call Spread":
        legs = [
            _contract(_nearest_strike(calls, spot), "BUY", "CALL", "buy"),
            _contract(_nearest_strike(calls, spot + width), "SELL", "CALL", "sell"),
        ]
    elif strategy_name == "Bull Put Spread":
        legs = [
            _contract(_nearest_strike(puts, spot * 0.97), "SELL", "PUT", "sell"),
            _contract(_nearest_strike(puts, spot * 0.94), "BUY", "PUT", "buy"),
        ]
    elif strategy_name == "Bear Put Spread":
        legs = [
            _contract(_nearest_strike(puts, spot), "BUY", "PUT", "buy"),
            _contract(_nearest_strike(puts, spot - width), "SELL", "PUT", "sell"),
        ]
    elif strategy_name == "Bear Call Spread":
        legs = [
            _contract(_nearest_strike(calls, spot * 1.03), "SELL", "CALL", "sell"),
            _contract(_nearest_strike(calls, spot * 1.06), "BUY", "CALL", "buy"),
        ]
    elif strategy_name in ("Straddle", "Strangle"):
        if strategy_name == "Straddle":
            legs = [
                _contract(_nearest_strike(calls, spot), "BUY", "CALL", "buy"),
                _contract(_nearest_strike(puts, spot), "BUY", "PUT", "buy"),
            ]
        else:
            legs = [
                _contract(_nearest_strike(calls, spot * 1.03), "BUY", "CALL", "buy"),
                _contract(_nearest_strike(puts, spot * 0.97), "BUY", "PUT", "buy"),
            ]
    elif strategy_name == "Iron Condor":
        legs = [
            _contract(_nearest_strike(puts, spot * 0.95), "BUY", "PUT", "buy"),
            _contract(_nearest_strike(puts, spot * 0.97), "SELL", "PUT", "sell"),
            _contract(_nearest_strike(calls, spot * 1.03), "SELL", "CALL", "sell"),
            _contract(_nearest_strike(calls, spot * 1.05), "BUY", "CALL", "buy"),
        ]
    legs = [leg for leg in legs if leg and leg.get("contract")]
    return {
        "available": bool(legs),
        "symbol": symbol,
        "expiry": expiry,
        "multiplier": 100,
        "legs": legs,
        "message": "美股期权估算按 1 张 = 100 股展示。",
    }


async def build_btc_option_plan(spot: float, event_date: date, strategy_name: str) -> dict[str, Any]:
    return {
        "available": True,
        "symbol": "BTC",
        "expiry": (event_date + timedelta(days=7)).isoformat(),
        "multiplier": 1,
        "legs": [],
        "message": "BTC 合约选择将在下一版接入 Deribit 期权链；当前先给出事件策略类型和行权价逻辑。",
    }

