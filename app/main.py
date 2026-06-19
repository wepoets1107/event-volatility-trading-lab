from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import STATIC_DIR, get_settings, write_llm_config
from app.core.analyzer import analyze_event
from app.core.events import event_defs_payload, list_events, next_event
from app.llm.client import chat_text
from app.llm.prompts import EXPLANATION_SYSTEM_PROMPT


app = FastAPI(title="Event Volatility Trading Lab")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class AnalyzeRequest(BaseModel):
    event_type: str = "cpi"
    asset: str = "SPY"
    window: str = "7d"
    use_ai: bool = True


class LlmConfigRequest(BaseModel):
    base_url: str = ""
    api_key: str = ""
    model: str = ""


def mask_api_key(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 10:
        return value[:2] + "****"
    return f"{value[:3]}****{value[-5:]}"


def llm_status_payload() -> dict[str, Any]:
    settings = get_settings()
    return {
        "configured": settings.llm_enabled,
        "base_url": settings.llm_base_url,
        "model": settings.llm_model,
        "api_key_masked": mask_api_key(settings.llm_api_key),
    }


def fallback_explanation(payload: dict[str, Any]) -> str:
    strategy = payload["strategy"]
    selected = payload["selected"]
    vol = payload["volatility"]
    stat = payload["stats"][selected["asset"]]
    return (
        f"## 结论\n当前更接近“{strategy['direction_label']} + {strategy['volatility_label']}”的组合，"
        f"系统建议优先看 {strategy['name']}。\n\n"
        f"## 市场依据\n过去 5 年同类事件样本数为 {payload['sample_count']} 次，"
        f"{selected['asset']} 在所选窗口里的中位涨跌为 {stat.get('median')}%，胜率为 {stat.get('win_rate')}%。"
        f"{vol['symbol']} 当前分位为 {vol.get('current_percentile')}%。\n\n"
        f"## 策略解释\n这个策略的核心是用事件窗口表达观点，同时控制权利金和最大亏损。"
        f"如果事件后波动率快速回落，裸买期权可能会遇到方向对了但期权不涨的情况。\n\n"
        f"## 观察重点\n重点看事件公布前一天到公布后三天：价格有没有突破、波动率有没有回落、成交量是否放大。"
    )


@app.middleware("http")
async def no_store_assets(request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
async def index_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health() -> JSONResponse:
    return JSONResponse({"ok": True, "service": "Event Volatility Trading Lab", "port": 8030})


@app.get("/api/events")
async def events(event_type: str | None = None) -> JSONResponse:
    return JSONResponse({
        "event_defs": event_defs_payload(),
        "events": [item.to_dict() for item in list_events(event_type)],
        "next": next_event(event_type).to_dict() if next_event(event_type) else None,
    })


@app.get("/api/llm/config")
async def get_llm_config() -> JSONResponse:
    return JSONResponse(llm_status_payload())


@app.post("/api/llm/config")
async def save_llm_config(request: LlmConfigRequest) -> JSONResponse:
    current = get_settings()
    base_url = request.base_url.strip().rstrip("/") or current.llm_base_url
    api_key = request.api_key.strip() or current.llm_api_key
    model = request.model.strip() or current.llm_model
    if not (base_url and api_key and model):
        raise HTTPException(status_code=400, detail="请填写完整的 Base URL、模型名称和 API Key。")
    write_llm_config(base_url, api_key, model)
    return JSONResponse({**llm_status_payload(), "message": "模型配置已保存。"})


@app.post("/api/analyze")
async def analyze(request: AnalyzeRequest) -> JSONResponse:
    try:
        payload = await analyze_event(request.event_type, request.asset, request.window)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    settings = get_settings()
    explanation = None
    if request.use_ai and settings.llm_enabled:
        try:
            explanation = await chat_text(settings, EXPLANATION_SYSTEM_PROMPT, str(payload))
        except Exception:
            explanation = None
    payload["ai"] = {
        "enabled": settings.llm_enabled,
        "model": settings.llm_model,
        "explanation": explanation or fallback_explanation(payload),
        "source": "llm" if explanation else "rules",
    }
    return JSONResponse(payload)

