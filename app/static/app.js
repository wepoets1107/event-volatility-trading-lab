const state = {
  eventType: "cpi",
  asset: "SPY",
  window: "7d",
};

const eventLabels = {
  cpi: "CPI",
  nfp: "非农 NFP",
  fomc: "FOMC",
  opex: "三巫日/四巫日",
  btc_halving: "BTC 减半",
  holiday: "节假日",
};

function $(id) {
  return document.getElementById(id);
}

function formatNumber(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "--";
  return Number(value).toLocaleString("en-US", { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

function formatPercent(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "--";
  const cls = Number(value) >= 0 ? "positive" : "negative";
  return `<span class="${cls}">${Number(value) >= 0 ? "+" : ""}${formatNumber(value, 2)}%</span>`;
}

function renderMarkdown(markdown) {
  const safe = String(markdown || "").replace(/[&<>]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[ch]));
  const lines = safe.split(/\r?\n/);
  let html = "";
  let inList = false;
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) {
      if (inList) {
        html += "</ul>";
        inList = false;
      }
      continue;
    }
    if (trimmed.startsWith("## ")) {
      if (inList) {
        html += "</ul>";
        inList = false;
      }
      html += `<h2>${trimmed.slice(3)}</h2>`;
    } else if (trimmed.startsWith("- ")) {
      if (!inList) {
        html += "<ul>";
        inList = true;
      }
      html += `<li>${trimmed.slice(2).replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")}</li>`;
    } else {
      if (inList) {
        html += "</ul>";
        inList = false;
      }
      html += `<p>${trimmed.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")}</p>`;
    }
  }
  if (inList) html += "</ul>";
  return html;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.detail || "请求失败");
  }
  return payload;
}

function drawChart(path) {
  const canvas = $("pathChart");
  const ctx = canvas.getContext("2d");
  const width = canvas.width;
  const height = canvas.height;
  ctx.clearRect(0, 0, width, height);
  ctx.fillStyle = "#0b0d10";
  ctx.fillRect(0, 0, width, height);

  const margin = { left: 80, right: 34, top: 36, bottom: 56 };
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const values = path.map((p) => p.median_return).filter((v) => v !== null && v !== undefined);
  const maxAbs = Math.max(1, ...values.map((v) => Math.abs(v))) * 1.2;
  const xFor = (offset) => margin.left + ((offset + 7) / 14) * plotW;
  const yFor = (value) => margin.top + (0.5 - value / (2 * maxAbs)) * plotH;

  ctx.strokeStyle = "#252b33";
  ctx.lineWidth = 1;
  ctx.font = "22px Microsoft YaHei";
  ctx.fillStyle = "#9ba4af";
  for (let i = -2; i <= 2; i++) {
    const y = margin.top + (i + 2) * plotH / 4;
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(width - margin.right, y);
    ctx.stroke();
    const val = maxAbs - i * maxAbs / 2;
    ctx.fillText(`${formatNumber(val, 1)}%`, 12, y + 7);
  }

  const zeroY = yFor(0);
  ctx.strokeStyle = "#d7ad5f";
  ctx.setLineDash([8, 8]);
  ctx.beginPath();
  ctx.moveTo(margin.left, zeroY);
  ctx.lineTo(width - margin.right, zeroY);
  ctx.stroke();
  ctx.setLineDash([]);

  ctx.strokeStyle = "#67a5ff";
  ctx.lineWidth = 4;
  ctx.beginPath();
  let started = false;
  for (const point of path) {
    if (point.median_return === null || point.median_return === undefined) continue;
    const x = xFor(point.offset);
    const y = yFor(point.median_return);
    if (!started) {
      ctx.moveTo(x, y);
      started = true;
    } else {
      ctx.lineTo(x, y);
    }
  }
  ctx.stroke();

  ctx.fillStyle = "#f3f0e7";
  ctx.font = "24px Microsoft YaHei";
  for (const offset of [-7, -3, -1, 0, 1, 3, 7]) {
    const x = xFor(offset);
    ctx.fillText(offset === 0 ? "T" : `T${offset > 0 ? "+" : ""}${offset}`, x - 18, height - 22);
  }

  ctx.strokeStyle = "#d45959";
  ctx.setLineDash([6, 6]);
  ctx.beginPath();
  ctx.moveTo(xFor(0), margin.top);
  ctx.lineTo(xFor(0), height - margin.bottom);
  ctx.stroke();
  ctx.setLineDash([]);
}

function renderAnalysis(data) {
  const event = data.upcoming_event || {};
  $("nextEventName").textContent = event.name || "暂无事件";
  $("nextEventMeta").textContent = event.date ? `${event.date} · ${event.release_time_et} ET · ${event.source}` : "--";
  $("countdownDays").textContent = data.countdown_days ?? "--";
  $("sampleMeta").textContent = `${eventLabels[data.selected.event_type]} · 样本 ${data.sample_count} 次`;

  $("spotPrice").textContent = `$${formatNumber(data.market.spot, 2)}`;
  $("volSymbol").textContent = data.volatility.symbol;
  $("volNow").textContent = formatNumber(data.volatility.current, 2);
  $("volPercentile").textContent = data.volatility.current_percentile === null ? "--" : `${formatNumber(data.volatility.current_percentile, 1)}%`;
  $("volMeter").style.width = `${Math.max(0, Math.min(100, data.volatility.current_percentile || 0))}%`;

  $("spyMedian").innerHTML = formatPercent(data.stats.SPY.median);
  $("spyWin").textContent = `胜率 ${formatNumber(data.stats.SPY.win_rate, 1)}%`;
  $("qqqMedian").innerHTML = formatPercent(data.stats.QQQ.median);
  $("qqqWin").textContent = `胜率 ${formatNumber(data.stats.QQQ.win_rate, 1)}%`;
  $("btcMedian").innerHTML = formatPercent(data.stats.BTC.median);
  $("btcWin").textContent = `胜率 ${formatNumber(data.stats.BTC.win_rate, 1)}%`;
  $("volChange").innerHTML = formatPercent(data.volatility.change_summary.median);
  $("volSample").textContent = `${data.volatility.symbol} 样本 ${data.volatility.change_summary.sample} 次`;

  drawChart(data.path || []);

  const strategy = data.strategy;
  $("strategyName").textContent = strategy.name;
  $("strategyRegime").textContent = `${strategy.direction_label} · ${strategy.volatility_label}`;
  const plan = strategy.option_plan || {};
  if (plan.legs && plan.legs.length) {
    $("legs").innerHTML = plan.legs.map((leg) => `
      <div class="leg">
        <span class="tag ${leg.action === "BUY" ? "buy" : "sell"}">${leg.action}</span>
        <strong>${leg.contract || `${leg.type} ${formatNumber(leg.strike, 0)}`}</strong>
        <span>$${formatNumber(leg.strike, 2)}</span>
        <span>${leg.price ? `$${formatNumber(leg.price, 2)}` : "--"}</span>
      </div>
    `).join("");
  } else {
    $("legs").innerHTML = `<p class="muted">${plan.message || "暂无具体合约，先展示策略类型。"}</p>`;
  }
  $("rationale").innerHTML = strategy.rationale.map((item) => `<p>${item}</p>`).join("");
  $("aiSource").textContent = data.ai.source === "llm" ? `由 ${data.ai.model} 解读` : "规则解读";
  $("aiText").innerHTML = renderMarkdown(data.ai.explanation);
}

async function loadEvents() {
  const data = await api("/api/events");
  const container = $("eventSelector");
  const categoryOrder = ["宏观类", "市场结构类", "加密货币类", "重大节假日类"];
  const grouped = data.event_defs.reduce((acc, item) => {
    const category = item.category || "其他";
    if (!acc[category]) acc[category] = [];
    acc[category].push(item);
    return acc;
  }, {});
  const categories = [
    ...categoryOrder.filter((category) => grouped[category]),
    ...Object.keys(grouped).filter((category) => !categoryOrder.includes(category)),
  ];
  container.innerHTML = categories.map((category) => {
    const options = grouped[category].map((item) => `
      <option value="${item.id}" ${item.id === state.eventType ? "selected" : ""}>${item.short_name} · ${item.name}</option>
    `).join("");
    const hasSelected = grouped[category].some((item) => item.id === state.eventType);
    return `
      <label class="event-select">
        <span>${category}</span>
        <select data-category="${category}">
          <option value="" ${hasSelected ? "" : "selected"}>请选择事件</option>
          ${options}
        </select>
      </label>
    `;
  }).join("");
  container.querySelectorAll("select").forEach((select) => {
    select.addEventListener("change", () => {
      if (!select.value) return;
      state.eventType = select.value;
      container.querySelectorAll("select").forEach((item) => {
        if (item !== select) item.value = "";
      });
      refresh();
    });
  });
}

async function loadLlmStatus() {
  const data = await api("/api/llm/config");
  $("modelStatus").textContent = data.configured ? `模型已配置 · ${data.model}` : "模型未配置";
  $("llmBaseUrl").value = data.base_url || "https://api.deepseek.com/v1";
  $("llmModel").value = data.model || "deepseek-v4-flash";
}

async function refresh() {
  $("refreshButton").disabled = true;
  $("refreshButton").textContent = "生成中...";
  try {
    const data = await api("/api/analyze", {
      method: "POST",
      body: JSON.stringify({
        event_type: state.eventType,
        asset: state.asset,
        window: state.window,
        use_ai: true,
      }),
    });
    renderAnalysis(data);
  } catch (error) {
    $("aiText").innerHTML = `<p>${error.message}</p>`;
  } finally {
    $("refreshButton").disabled = false;
    $("refreshButton").textContent = "刷新分析";
  }
}

function bindControls() {
  $("assetButtons").querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      state.asset = button.dataset.asset;
      $("assetButtons").querySelectorAll("button").forEach((item) => item.classList.toggle("active", item === button));
      refresh();
    });
  });
  $("windowButtons").querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      state.window = button.dataset.window;
      $("windowButtons").querySelectorAll("button").forEach((item) => item.classList.toggle("active", item === button));
      refresh();
    });
  });
  $("refreshButton").addEventListener("click", refresh);
  $("configToggle").addEventListener("click", () => $("configPanel").classList.toggle("hidden"));
  $("saveConfig").addEventListener("click", async () => {
    try {
      const data = await api("/api/llm/config", {
        method: "POST",
        body: JSON.stringify({
          base_url: $("llmBaseUrl").value,
          model: $("llmModel").value,
          api_key: $("llmApiKey").value,
        }),
      });
      $("configMessage").textContent = data.message || "已保存";
      $("llmApiKey").value = "";
      await loadLlmStatus();
    } catch (error) {
      $("configMessage").textContent = error.message;
    }
  });
}

async function init() {
  bindControls();
  await loadLlmStatus();
  await loadEvents();
  await refresh();
}

init();
