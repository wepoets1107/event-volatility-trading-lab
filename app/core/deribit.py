from __future__ import annotations

import asyncio
import math
from datetime import UTC, datetime
from typing import Any

import httpx


DERIBIT_API = "https://www.deribit.com/api/v2"


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        output = float(value)
        if math.isnan(output) or math.isinf(output):
            return default
        return output
    except (TypeError, ValueError):
        return default


def normal_cdf(value: float) -> float:
    return 0.5 * (1.0 + math.erf(value / math.sqrt(2.0)))


def bs_delta(spot: float, strike: float, years: float, vol: float, option_type: str) -> float:
    if spot <= 0 or strike <= 0 or years <= 0 or vol <= 0:
        return 0.0
    d1 = (math.log(spot / strike) + 0.5 * vol * vol * years) / (vol * math.sqrt(years))
    if option_type == "call":
        return normal_cdf(d1)
    return normal_cdf(d1) - 1.0


async def deribit_public(client: httpx.AsyncClient, method: str, params: dict[str, Any] | None = None) -> Any:
    response = await client.get(f"{DERIBIT_API}/public/{method}", params=params or {})
    response.raise_for_status()
    payload = response.json()
    if "error" in payload:
        raise RuntimeError(payload["error"])
    return payload.get("result")


def instrument_meta(instruments: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    meta = {}
    for item in instruments:
        name = item.get("instrument_name")
        expiry_ts = safe_float(item.get("expiration_timestamp")) / 1000
        expiry = datetime.fromtimestamp(expiry_ts, UTC) if expiry_ts else None
        if not name or not expiry:
            continue
        meta[name] = {
            "instrument_name": name,
            "strike": safe_float(item.get("strike")),
            "option_type": "call" if item.get("option_type") == "call" else "put",
            "expiry": expiry,
        }
    return meta


def enrich_options(summaries: list[dict[str, Any]], meta: dict[str, dict[str, Any]], spot: float) -> list[dict[str, Any]]:
    now = datetime.now(UTC)
    rows = []
    for item in summaries:
        name = item.get("instrument_name")
        info = meta.get(name or "")
        if not info:
            continue
        expiry = info["expiry"]
        days = (expiry - now).total_seconds() / 86400
        if days <= 0:
            continue
        strike = safe_float(info["strike"])
        option_type = info["option_type"]
        iv_decimal = safe_float(item.get("mark_iv")) / 100
        years = max(days / 365.0, 1 / 365 / 24)
        rows.append(
            {
                "instrument_name": name,
                "strike": strike,
                "expiry": expiry.isoformat(timespec="seconds"),
                "expiry_label": expiry.strftime("%d%b%y").upper(),
                "days": days,
                "option_type": option_type,
                "bid": safe_float(item.get("bid_price")),
                "ask": safe_float(item.get("ask_price")),
                "mark": safe_float(item.get("mark_price")),
                "iv": iv_decimal * 100,
                "delta": bs_delta(spot, strike, years, iv_decimal, option_type),
                "open_interest": safe_float(item.get("open_interest")),
                "volume": safe_float(item.get("volume")),
            }
        )
    return rows


async def fetch_btc_options() -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=20) as client:
        index_task = deribit_public(client, "get_index_price", {"index_name": "btc_usd"})
        instruments_task = deribit_public(client, "get_instruments", {"currency": "BTC", "kind": "option", "expired": "false"})
        summaries_task = deribit_public(client, "get_book_summary_by_currency", {"currency": "BTC", "kind": "option"})
        index, instruments, summaries = await asyncio.gather(index_task, instruments_task, summaries_task)
    spot = safe_float(index.get("index_price"))
    options = enrich_options(summaries, instrument_meta(instruments), spot)
    return {"spot": spot, "options": options, "updated_at": datetime.now(UTC).isoformat(timespec="seconds")}

