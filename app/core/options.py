from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import yfinance as yf

from app.core.deribit import fetch_btc_options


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
    try:
        market = await fetch_btc_options()
        deribit_spot = float(market["spot"] or spot)
        options = market["options"]
        expiry = _choose_deribit_expiry(options, event_date)
        legs = _build_deribit_legs(options, deribit_spot, expiry, strategy_name)
        return {
            "available": bool(legs),
            "symbol": "BTC",
            "spot": deribit_spot,
            "expiry": expiry,
            "expiry_label": legs[0]["expiry_label"] if legs else "",
            "multiplier": 1,
            "legs": legs,
            "message": "BTC 期权链来自 Deribit 公共接口；价格按 BTC 计价，并折算为约合美元展示。",
            "source": "Deribit public API",
            "updated_at": market["updated_at"],
        }
    except Exception as exc:
        return {
            "available": False,
            "symbol": "BTC",
            "expiry": (event_date + timedelta(days=7)).isoformat(),
            "multiplier": 1,
            "legs": [],
            "message": f"Deribit 期权链暂时不可用：{exc}",
        }


def _choose_deribit_expiry(options: list[dict[str, Any]], event_date: date) -> str:
    if not options:
        raise RuntimeError("Deribit 没有返回可用 BTC 期权。")
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in options:
        grouped.setdefault(row["expiry"], []).append(row)
    target = datetime.combine(event_date + timedelta(days=1), datetime.min.time(), tzinfo=UTC)
    candidates = []
    for expiry, rows in grouped.items():
        expiry_dt = datetime.fromisoformat(expiry)
        days_to_event_expiry = (expiry_dt - target).total_seconds() / 86400
        live_days = min(float(row["days"]) for row in rows)
        oi = sum(float(row.get("open_interest") or 0) for row in rows)
        candidates.append({"expiry": expiry, "expiry_dt": expiry_dt, "gap": days_to_event_expiry, "days": live_days, "oi": oi})
    covering = [row for row in candidates if row["gap"] >= 0]
    if covering:
        covering.sort(key=lambda row: (row["gap"], -row["oi"]))
        return str(covering[0]["expiry"])
    candidates.sort(key=lambda row: (abs(row["gap"]), -row["oi"]))
    return str(candidates[0]["expiry"])


def _deribit_rows(options: list[dict[str, Any]], expiry: str, option_type: str) -> list[dict[str, Any]]:
    return sorted([row for row in options if row["expiry"] == expiry and row["option_type"] == option_type], key=lambda row: row["strike"])


def _liquidity_score(row: dict[str, Any], side: str) -> float:
    bid = float(row.get("bid") or 0)
    ask = float(row.get("ask") or 0)
    preferred = ask if side == "buy" else bid
    spread_penalty = 0.0
    if bid > 0 and ask > 0:
        mid = (bid + ask) / 2
        spread_penalty = ((ask - bid) / mid) * 100 if mid else 50
    tradable_bonus = 20 if preferred > 0 else 0
    return float(row.get("open_interest") or 0) * 0.02 + float(row.get("volume") or 0) + tradable_bonus - spread_penalty


def _pick_by_delta(rows: list[dict[str, Any]], target_delta: float, side: str) -> dict[str, Any]:
    if not rows:
        raise RuntimeError("没有找到匹配 Delta 的 Deribit 合约。")
    return min(rows, key=lambda row: (abs(float(row["delta"]) - target_delta), -_liquidity_score(row, side)))


def _pick_by_strike(
    rows: list[dict[str, Any]],
    target: float,
    side: str,
    minimum: float | None = None,
    maximum: float | None = None,
) -> dict[str, Any]:
    candidates = rows
    if minimum is not None:
        candidates = [row for row in candidates if row["strike"] >= minimum]
    if maximum is not None:
        candidates = [row for row in candidates if row["strike"] <= maximum]
    if not candidates:
        raise RuntimeError("没有找到匹配行权价的 Deribit 合约。")
    return min(candidates, key=lambda row: (abs(float(row["strike"]) - target), -_liquidity_score(row, side)))


def _deribit_leg(row: dict[str, Any], action: str, side: str, spot: float, quantity: float = 0.1) -> dict[str, Any]:
    preferred = float(row.get("ask") or 0) if side == "buy" else float(row.get("bid") or 0)
    source = "ask" if side == "buy" else "bid"
    if preferred <= 0:
        preferred = float(row.get("mark") or 0)
        source = "mark"
    price_usd = preferred * spot
    return {
        "available": True,
        "action": action,
        "type": "CALL" if row["option_type"] == "call" else "PUT",
        "contract": row["instrument_name"],
        "instrument_name": row["instrument_name"],
        "strike": float(row["strike"]),
        "expiry": row["expiry"],
        "expiry_label": row["expiry_label"],
        "quantity": quantity,
        "price": price_usd,
        "price_usd": price_usd,
        "price_coin": preferred,
        "price_source": source,
        "bid": row.get("bid"),
        "ask": row.get("ask"),
        "mark": row.get("mark"),
        "iv": row.get("iv"),
        "delta": row.get("delta"),
        "open_interest": row.get("open_interest"),
        "volume": row.get("volume"),
    }


def _build_deribit_legs(options: list[dict[str, Any]], spot: float, expiry: str, strategy_name: str) -> list[dict[str, Any]]:
    calls = _deribit_rows(options, expiry, "call")
    puts = _deribit_rows(options, expiry, "put")
    if strategy_name == "Long Call":
        return [_deribit_leg(_pick_by_delta(calls, 0.45, "buy"), "BUY", "buy", spot)]
    if strategy_name == "Long Put":
        return [_deribit_leg(_pick_by_delta(puts, -0.45, "buy"), "BUY", "buy", spot)]
    if strategy_name == "Bull Call Spread":
        buy = _pick_by_delta(calls, 0.45, "buy")
        sell = _pick_by_strike(calls, spot * 1.06, "sell", minimum=buy["strike"] + 1)
        return [_deribit_leg(buy, "BUY", "buy", spot), _deribit_leg(sell, "SELL", "sell", spot)]
    if strategy_name == "Bull Put Spread":
        sell = _pick_by_delta(puts, -0.25, "sell")
        buy = _pick_by_strike(puts, sell["strike"] * 0.94, "buy", maximum=sell["strike"] - 1)
        return [_deribit_leg(sell, "SELL", "sell", spot), _deribit_leg(buy, "BUY", "buy", spot)]
    if strategy_name == "Bear Put Spread":
        buy = _pick_by_delta(puts, -0.45, "buy")
        sell = _pick_by_strike(puts, spot * 0.94, "sell", maximum=buy["strike"] - 1)
        return [_deribit_leg(buy, "BUY", "buy", spot), _deribit_leg(sell, "SELL", "sell", spot)]
    if strategy_name == "Bear Call Spread":
        sell = _pick_by_delta(calls, 0.25, "sell")
        buy = _pick_by_strike(calls, sell["strike"] * 1.06, "buy", minimum=sell["strike"] + 1)
        return [_deribit_leg(sell, "SELL", "sell", spot), _deribit_leg(buy, "BUY", "buy", spot)]
    if strategy_name == "Straddle":
        call = _pick_by_strike(calls, spot, "buy")
        put = _pick_by_strike(puts, spot, "buy")
        return [_deribit_leg(call, "BUY", "buy", spot), _deribit_leg(put, "BUY", "buy", spot)]
    if strategy_name == "Strangle":
        call = _pick_by_delta(calls, 0.25, "buy")
        put = _pick_by_delta(puts, -0.25, "buy")
        return [_deribit_leg(call, "BUY", "buy", spot), _deribit_leg(put, "BUY", "buy", spot)]
    put_sell = _pick_by_delta(puts, -0.18, "sell")
    put_buy = _pick_by_strike(puts, put_sell["strike"] * 0.94, "buy", maximum=put_sell["strike"] - 1)
    call_sell = _pick_by_delta(calls, 0.18, "sell")
    call_buy = _pick_by_strike(calls, call_sell["strike"] * 1.06, "buy", minimum=call_sell["strike"] + 1)
    return [
        _deribit_leg(put_buy, "BUY", "buy", spot),
        _deribit_leg(put_sell, "SELL", "sell", spot),
        _deribit_leg(call_sell, "SELL", "sell", spot),
        _deribit_leg(call_buy, "BUY", "buy", spot),
    ]
