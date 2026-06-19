from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from statistics import median
from typing import Any

import pandas as pd

from app.core.events import event_defs_payload, list_events, next_event
from app.core.market_data import close_at, fetch_market_bundle, latest_close
from app.core.options import build_btc_option_plan, build_us_option_plan


WINDOWS = {
    "1d": (-1, 1),
    "3d": (-3, 3),
    "7d": (-7, 7),
}


def pct_change(before: float | None, after: float | None) -> float | None:
    if before is None or after is None or before == 0:
        return None
    return (after / before - 1) * 100


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def percentile_rank(values: list[float], value: float | None) -> float | None:
    if value is None or not values:
        return None
    clean = sorted(v for v in values if math.isfinite(v))
    if not clean:
        return None
    below = sum(1 for item in clean if item <= value)
    return round(below / len(clean) * 100, 1)


def summarize(values: list[float]) -> dict[str, Any]:
    clean = [v for v in values if v is not None and math.isfinite(v)]
    if not clean:
        return {"sample": 0, "mean": None, "median": None, "win_rate": None, "min": None, "max": None}
    return {
        "sample": len(clean),
        "mean": round(mean(clean), 3),
        "median": round(median(clean), 3),
        "win_rate": round(sum(1 for v in clean if v > 0) / len(clean) * 100, 1),
        "min": round(min(clean), 3),
        "max": round(max(clean), 3),
    }


def get_event_samples(event_type: str, today: date) -> list:
    start = today - timedelta(days=365 * 5 + 14)
    return [item for item in list_events(event_type) if start <= item.date < today]


def classify_direction(asset_summary: dict[str, Any]) -> str:
    if int(asset_summary.get("sample") or 0) < 5:
        return "neutral"
    med = asset_summary.get("median")
    win = asset_summary.get("win_rate")
    if med is None or win is None:
        return "neutral"
    if med > 0.3 and win >= 55:
        return "bullish"
    if med < -0.3 and win <= 45:
        return "bearish"
    return "neutral"


def classify_volatility(vol_summary: dict[str, Any], current_percentile: float | None) -> str:
    if current_percentile is not None:
        if current_percentile >= 60:
            return "expensive"
        if current_percentile <= 40:
            return "cheap"
    med = vol_summary.get("median")
    if med is not None and med < 0:
        return "expensive"
    return "cheap"


def choose_strategy(direction: str, volatility: str, vol_crush_bias: bool) -> tuple[str, list[str]]:
    matrix = {
        ("bullish", "cheap"): ("Long Call", []),
        ("bullish", "expensive"): ("Bull Put Spread" if vol_crush_bias else "Bull Call Spread", ["Bull Put Spread", "Bull Call Spread"]),
        ("bearish", "cheap"): ("Long Put", []),
        ("bearish", "expensive"): ("Bear Call Spread" if vol_crush_bias else "Bear Put Spread", ["Bear Call Spread", "Bear Put Spread"]),
        ("neutral", "cheap"): ("Straddle", ["Straddle", "Strangle"]),
        ("neutral", "expensive"): ("Iron Condor", []),
    }
    return matrix.get((direction, volatility), ("Iron Condor", []))


def readable_direction(value: str) -> str:
    return {"bullish": "方向偏多", "bearish": "方向偏空", "neutral": "方向不明"}.get(value, value)


def readable_vol(value: str) -> str:
    return {"cheap": "波动率便宜", "expensive": "波动率偏贵"}.get(value, value)


def build_median_path(bundle: dict[str, pd.DataFrame], events: list, asset: str, days: int = 7) -> list[dict[str, Any]]:
    frame = bundle[asset]
    paths: dict[int, list[float]] = {offset: [] for offset in range(-days, days + 1)}
    for item in events:
        base = close_at(frame, item.date - timedelta(days=1), "before")
        if base is None:
            continue
        for offset in range(-days, days + 1):
            current = close_at(frame, item.date + timedelta(days=offset), "before")
            change = pct_change(base, current)
            if change is not None:
                paths[offset].append(change)
    return [{"offset": offset, "median_return": round(median(values), 3) if values else None} for offset, values in paths.items()]


async def analyze_event(event_type: str = "cpi", asset: str = "SPY", window: str = "7d") -> dict[str, Any]:
    asset = asset if asset in ("SPY", "QQQ", "BTC") else "SPY"
    event_type = event_type if event_type in {item["id"] for item in event_defs_payload()} else "cpi"
    window = window if window in WINDOWS else "7d"
    today = datetime.now().date()
    historical_events = get_event_samples(event_type, today)
    upcoming = next_event(event_type, today) or next_event(None, today)
    start = min([item.date for item in historical_events] + [today]) - timedelta(days=14)
    end = max([item.date for item in historical_events] + [upcoming.date if upcoming else today, today]) + timedelta(days=14)
    bundle = await fetch_market_bundle(start, end)
    left, right = WINDOWS[window]

    stats: dict[str, Any] = {}
    for symbol in ("SPY", "QQQ", "BTC"):
        values: list[float] = []
        for item in historical_events:
            before = close_at(bundle[symbol], item.date + timedelta(days=left), "before")
            after = close_at(bundle[symbol], item.date + timedelta(days=right), "before")
            change = pct_change(before, after)
            if change is not None:
                values.append(change)
        stats[symbol] = summarize(values)

    vol_symbol = "DVOL" if asset == "BTC" else "VIX"
    vol_values: list[float] = []
    pre_vol_values: list[float] = []
    for item in historical_events:
        before = close_at(bundle[vol_symbol], item.date + timedelta(days=left), "before")
        after = close_at(bundle[vol_symbol], item.date + timedelta(days=right), "before")
        if before is not None:
            pre_vol_values.append(before)
        change = None if before is None or after is None else after - before
        if change is not None and math.isfinite(change):
            vol_values.append(change)
    vol_summary = summarize(vol_values)

    current_spot = latest_close(bundle[asset])
    current_vol = latest_close(bundle[vol_symbol])
    current_percentile = percentile_rank(pre_vol_values, current_vol)
    direction = classify_direction(stats[asset])
    volatility = classify_volatility(vol_summary, current_percentile)
    vol_crush_bias = bool(vol_summary.get("median") is not None and vol_summary["median"] < 0)
    strategy_name, alternatives = choose_strategy(direction, volatility, vol_crush_bias)
    option_plan = (
        await build_btc_option_plan(float(current_spot or 0), upcoming.date if upcoming else today, strategy_name)
        if asset == "BTC"
        else await build_us_option_plan(asset, float(current_spot or 0), upcoming.date if upcoming else today, strategy_name)
    )

    event_payload = upcoming.to_dict() if upcoming else None
    countdown_days = (upcoming.date - today).days if upcoming else None
    result = {
        "event_defs": event_defs_payload(),
        "selected": {"event_type": event_type, "asset": asset, "window": window},
        "upcoming_event": event_payload,
        "countdown_days": countdown_days,
        "sample_count": len(historical_events),
        "stats": stats,
        "volatility": {
            "symbol": vol_symbol,
            "current": round(current_vol, 3) if current_vol is not None else None,
            "current_percentile": current_percentile,
            "pre_event_mean": round(mean(pre_vol_values), 3) if pre_vol_values else None,
            "pre_event_median": round(median(pre_vol_values), 3) if pre_vol_values else None,
            "change_summary": vol_summary,
            "state": volatility,
        },
        "market": {
            "spot": round(current_spot, 2) if current_spot is not None else None,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        },
        "path": build_median_path(bundle, historical_events, asset),
        "strategy": {
            "name": strategy_name,
            "alternatives": alternatives,
            "direction": direction,
            "direction_label": readable_direction(direction),
            "volatility_label": readable_vol(volatility),
            "option_plan": option_plan,
            "rationale": [
                f"{asset} 在同类事件窗口里的历史中位表现为 {stats[asset].get('median')}%。",
                f"{vol_symbol} 当前处于同类事件前样本的 {current_percentile}% 分位。" if current_percentile is not None else f"{vol_symbol} 当前分位暂不可用。",
                "历史上事件后波动率更容易回落，优先考虑控制权利金或收权利金结构。" if vol_crush_bias else "历史上事件后波动率回落并不稳定，优先用买方结构表达事件波动。",
            ],
        },
    }
    return result
