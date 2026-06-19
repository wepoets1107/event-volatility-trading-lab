# 冰火岛事件波动率实验室

Event Volatility Trading Lab is a local-first, open-source research dashboard for event-driven volatility trading. It studies how recurring market events affected `SPY`, `QQQ`, `BTC`, `VIX`, and BTC DVOL over historical event windows, then maps the current regime to an educational options strategy.

冰火岛事件波动率实验室是一个本地运行、浏览器查看的开源研究工具。它用于观察固定周期性事件前后，`SPY`、`QQQ`、`BTC`、`VIX` 与 BTC DVOL 的历史表现，并根据“方向 + 波动率状态”生成教育用途的期权策略建议。

## Features / 功能

- Recurring event calendar:
  - Macro: CPI, FOMC, NFP, PCE, GDP, JOLTS, ISM PMI.
  - Market structure: monthly OPEX and quarterly OPEX / triple witching.
  - Crypto: BTC halving, Deribit monthly expiry, Deribit quarterly expiry.
  - Holidays: Christmas, Chinese Lunar New Year, U.S. Thanksgiving, U.S. Independence Day, New Year.
- Historical event window analysis: `T-1 ~ T+1`, `T-3 ~ T+3`, `T-7 ~ T+7`.
- Assets: `SPY`, `QQQ`, `BTC`.
- Volatility lens: `VIX` for US equities and BTC DVOL for BTC.
- BTC option chain: concrete Deribit contracts, strikes, bid/ask/mark-derived prices, IV and Delta.
- Strategy matrix:
  - Bullish + cheap vol: `Long Call`
  - Bullish + expensive vol: `Bull Put Spread` or `Bull Call Spread`
  - Bearish + cheap vol: `Long Put`
  - Bearish + expensive vol: `Bear Call Spread` or `Bear Put Spread`
  - Direction unclear + cheap vol: `Straddle` or `Strangle`
  - Direction unclear + expensive vol: `Iron Condor`
- Optional AI explanation through any OpenAI-compatible model endpoint.

## Local Setup / 本地安装

Requirements:

- Python 3.10+
- Windows PowerShell or Terminal

Install dependencies:

```powershell
cd "C:\Users\YOUR_NAME\Desktop\Sober工作室\event-volatility-trading-lab"
python -m pip install -r requirements.txt
```

Run:

```powershell
python run_server.py
```

Open:

```text
http://127.0.0.1:8030
```

Windows users can also double-click:

```text
start-background.bat
```

To stop the local service:

```text
stop.bat
```

## AI Model Config / 大模型配置

The project supports OpenAI-compatible model endpoints. Copy `.env.example` to `.env` and fill your own values:

```env
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=your_api_key_here
LLM_MODEL=deepseek-v4-flash
```

You can also configure the model in the browser page. The `.env` file is ignored by Git and should never be committed.

本项目支持 OpenAI 兼容接口。你可以复制 `.env.example` 为 `.env`，填写自己的模型服务：

```env
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=你的_API_Key
LLM_MODEL=deepseek-v4-flash
```

也可以直接在页面里的“模型配置”模块填写。`.env` 已经被 `.gitignore` 忽略，不应该上传到 GitHub。

## Project Structure / 项目结构

```text
event-volatility-trading-lab/
  app/
    core/
      analyzer.py       # event window stats and strategy selection
      events.py         # recurring event calendar
      market_data.py    # price and volatility data loaders
      options.py        # option contract plan helper
    llm/
      client.py         # OpenAI-compatible chat client
      prompts.py
    static/
      index.html
      styles.css
      app.js
    main.py
  run_server.py
  requirements.txt
```

## Notes / 说明

- This is a research and education tool, not investment advice.
- Historical event behavior does not guarantee future market behavior.
- Event dates for CPI, NFP and FOMC are seeded for the P0 release and can be extended or replaced by official calendar connectors later.
- BTC DVOL is best-effort; if the remote endpoint is unavailable, the dashboard still works with price statistics.

本工具仅用于研究和教育，不构成投资建议。历史事件统计不能保证未来重复。P0 版本内置了 CPI、非农和 FOMC 的近年事件日期，后续可以继续扩展为自动抓取官方日历。
