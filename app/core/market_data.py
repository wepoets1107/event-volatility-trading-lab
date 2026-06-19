from __future__ import annotations

import math
import time
from datetime import date, datetime, timedelta, timezone
from typing import Any

import httpx
import pandas as pd
import yfinance as yf


YAHOO_SYMBOLS = {
    "SPY": "SPY",
    "QQQ": "QQQ",
    "BTC": "BTC-USD",
    "VIX": "^VIX",
}

_CACHE: dict[str, tuple[float, Any]] = {}
CACHE_TTL_SECONDS = 300


def _cache_get(key: str):
    item = _CACHE.get(key)
    if not item:
        return None
    created, value = item
    if time.time() - created > CACHE_TTL_SECONDS:
        return None
    return value


def _cache_set(key: str, value):
    _CACHE[key] = (time.time(), value)
    return value


def _clean_history(frame: pd.DataFrame, symbol: str) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=["date", "close", "symbol"])
    if isinstance(frame.columns, pd.MultiIndex):
        close = frame["Close"]
        if isinstance(close, pd.DataFrame):
            series = close.iloc[:, 0]
        else:
            series = close
    else:
        series = frame["Close"]
    out = pd.DataFrame({"date": pd.to_datetime(series.index).date, "close": series.astype(float).values})
    out["symbol"] = symbol
    out = out.dropna().drop_duplicates("date").sort_values("date")
    return out


async def fetch_yahoo_history(symbol: str, start: date, end: date) -> pd.DataFrame:
    key = f"yahoo:{symbol}:{start}:{end}"
    cached = _cache_get(key)
    if cached is not None:
        return cached.copy()
    ticker = YAHOO_SYMBOLS[symbol]
    frame = yf.download(ticker, start=start.isoformat(), end=(end + timedelta(days=1)).isoformat(), auto_adjust=False, progress=False, threads=False)
    return _cache_set(key, _clean_history(frame, symbol)).copy()


async def fetch_dvol_history(start: date, end: date) -> pd.DataFrame:
    key = f"dvol:{start}:{end}"
    cached = _cache_get(key)
    if cached is not None:
        return cached.copy()
    start_ts = int(datetime.combine(start, datetime.min.time(), tzinfo=timezone.utc).timestamp() * 1000)
    end_ts = int(datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc).timestamp() * 1000)
    url = "https://www.deribit.com/api/v2/public/get_volatility_index_data"
    params = {"currency": "BTC", "start_timestamp": start_ts, "end_timestamp": end_ts, "resolution": "1D"}
    rows: list[dict[str, Any]] = []
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
        data = payload.get("result", {}).get("data", [])
        for row in data:
            if not isinstance(row, list) or len(row) < 5:
                continue
            ts = int(row[0])
            close = float(row[4])
            if math.isfinite(close):
                rows.append({"date": datetime.fromtimestamp(ts / 1000, tz=timezone.utc).date(), "close": close, "symbol": "DVOL"})
    except Exception:
        rows = []
    frame = pd.DataFrame(rows, columns=["date", "close", "symbol"])
    if not frame.empty:
        frame = frame.dropna().drop_duplicates("date").sort_values("date")
    return _cache_set(key, frame).copy()


async def fetch_market_bundle(start: date, end: date) -> dict[str, pd.DataFrame]:
    bundle: dict[str, pd.DataFrame] = {}
    for symbol in ("SPY", "QQQ", "BTC", "VIX"):
        try:
            bundle[symbol] = await fetch_yahoo_history(symbol, start, end)
        except Exception:
            bundle[symbol] = pd.DataFrame(columns=["date", "close", "symbol"])
    bundle["DVOL"] = await fetch_dvol_history(start, end)
    return bundle


def nearest_on_or_before(frame: pd.DataFrame, target: date):
    if frame.empty:
        return None
    subset = frame[frame["date"] <= target]
    if subset.empty:
        return None
    return subset.iloc[-1]


def nearest_on_or_after(frame: pd.DataFrame, target: date):
    if frame.empty:
        return None
    subset = frame[frame["date"] >= target]
    if subset.empty:
        return None
    return subset.iloc[0]


def close_at(frame: pd.DataFrame, target: date, prefer: str = "before") -> float | None:
    row = nearest_on_or_before(frame, target) if prefer == "before" else nearest_on_or_after(frame, target)
    if row is None:
        return None
    value = float(row["close"])
    return value if math.isfinite(value) else None


def latest_close(frame: pd.DataFrame) -> float | None:
    if frame.empty:
        return None
    value = float(frame.iloc[-1]["close"])
    return value if math.isfinite(value) else None

