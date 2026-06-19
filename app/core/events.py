from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


NY_TZ = ZoneInfo("America/New_York")
CN_TZ = ZoneInfo("Asia/Shanghai")


@dataclass(frozen=True)
class EventDef:
    id: str
    name: str
    short_name: str
    category: str
    description: str


@dataclass(frozen=True)
class MarketEvent:
    id: str
    type: str
    name: str
    date: date
    release_time_et: str
    source: str

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["date"] = self.date.isoformat()
        dt = datetime.combine(self.date, time(8, 30), tzinfo=NY_TZ)
        if self.release_time_et == "14:00":
            dt = datetime.combine(self.date, time(14, 0), tzinfo=NY_TZ)
        elif self.release_time_et == "16:00":
            dt = datetime.combine(self.date, time(16, 0), tzinfo=NY_TZ)
        elif self.release_time_et == "00:00":
            dt = datetime.combine(self.date, time(0, 0), tzinfo=timezone.utc)
        payload["timestamp_cn"] = dt.astimezone(CN_TZ).isoformat()
        return payload


EVENT_DEFS = [
    EventDef("cpi", "CPI 通胀数据", "CPI", "宏观类", "美国 CPI 公布通常影响利率预期、股指和加密风险偏好。"),
    EventDef("fomc", "FOMC 利率决议", "FOMC", "宏观类", "美联储利率决议和发布会是跨资产波动率事件。"),
    EventDef("nfp", "非农就业数据", "NFP", "宏观类", "非农就业数据通常影响美元、利率预期和风险资产。"),
    EventDef("opex", "三巫日/四巫日", "OPEX", "市场结构类", "季度期权、股指期货等集中到期，常伴随仓位再平衡。"),
    EventDef("btc_halving", "比特币减半", "BTC Halving", "加密货币类", "比特币区块奖励减半，是加密市场长期周期事件。"),
    EventDef("holiday", "重大节假日", "Holiday", "重大节假日类", "圣诞和新年前后常出现流动性下降和仓位调整。"),
]


CPI_DATES = [
    "2021-01-13", "2021-02-10", "2021-03-10", "2021-04-13", "2021-05-12", "2021-06-10",
    "2021-07-13", "2021-08-11", "2021-09-14", "2021-10-13", "2021-11-10", "2021-12-10",
    "2022-01-12", "2022-02-10", "2022-03-10", "2022-04-12", "2022-05-11", "2022-06-10",
    "2022-07-13", "2022-08-10", "2022-09-13", "2022-10-13", "2022-11-10", "2022-12-13",
    "2023-01-12", "2023-02-14", "2023-03-14", "2023-04-12", "2023-05-10", "2023-06-13",
    "2023-07-12", "2023-08-10", "2023-09-13", "2023-10-12", "2023-11-14", "2023-12-12",
    "2024-01-11", "2024-02-13", "2024-03-12", "2024-04-10", "2024-05-15", "2024-06-12",
    "2024-07-11", "2024-08-14", "2024-09-11", "2024-10-10", "2024-11-13", "2024-12-11",
    "2025-01-15", "2025-02-12", "2025-03-12", "2025-04-10", "2025-05-13", "2025-06-11",
    "2025-07-15", "2025-08-12", "2025-09-11", "2025-10-15", "2025-11-13", "2025-12-10",
    "2026-01-13", "2026-02-13", "2026-03-11", "2026-04-10", "2026-05-12", "2026-06-10",
    "2026-07-14", "2026-08-12", "2026-09-11", "2026-10-14", "2026-11-10", "2026-12-10",
]

NFP_DATES = [
    "2021-01-08", "2021-02-05", "2021-03-05", "2021-04-02", "2021-05-07", "2021-06-04",
    "2021-07-02", "2021-08-06", "2021-09-03", "2021-10-08", "2021-11-05", "2021-12-03",
    "2022-01-07", "2022-02-04", "2022-03-04", "2022-04-01", "2022-05-06", "2022-06-03",
    "2022-07-08", "2022-08-05", "2022-09-02", "2022-10-07", "2022-11-04", "2022-12-02",
    "2023-01-06", "2023-02-03", "2023-03-10", "2023-04-07", "2023-05-05", "2023-06-02",
    "2023-07-07", "2023-08-04", "2023-09-01", "2023-10-06", "2023-11-03", "2023-12-08",
    "2024-01-05", "2024-02-02", "2024-03-08", "2024-04-05", "2024-05-03", "2024-06-07",
    "2024-07-05", "2024-08-02", "2024-09-06", "2024-10-04", "2024-11-01", "2024-12-06",
    "2025-01-10", "2025-02-07", "2025-03-07", "2025-04-04", "2025-05-02", "2025-06-06",
    "2025-07-03", "2025-08-01", "2025-09-05", "2025-10-03", "2025-11-07", "2025-12-05",
    "2026-01-09", "2026-02-11", "2026-03-06", "2026-04-03", "2026-05-08", "2026-06-05",
    "2026-07-02", "2026-08-07", "2026-09-04", "2026-10-02", "2026-11-06", "2026-12-04",
]

FOMC_DATES = [
    "2021-01-27", "2021-03-17", "2021-04-28", "2021-06-16", "2021-07-28", "2021-09-22", "2021-11-03", "2021-12-15",
    "2022-01-26", "2022-03-16", "2022-05-04", "2022-06-15", "2022-07-27", "2022-09-21", "2022-11-02", "2022-12-14",
    "2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20", "2023-11-01", "2023-12-13",
    "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18", "2024-11-07", "2024-12-18",
    "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10",
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09",
]


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


def third_friday(year: int, month: int) -> date:
    day = date(year, month, 1)
    days_until_friday = (4 - day.weekday()) % 7
    first_friday = day + timedelta(days=days_until_friday)
    return first_friday + timedelta(days=14)


def build_events(start_year: int = 2021, end_year: int = 2027) -> list[MarketEvent]:
    events: list[MarketEvent] = []
    for value in CPI_DATES:
        d = parse_date(value)
        events.append(MarketEvent(f"cpi-{value}", "cpi", "CPI 通胀数据", d, "08:30", "BLS schedule seed"))
    for value in NFP_DATES:
        d = parse_date(value)
        events.append(MarketEvent(f"nfp-{value}", "nfp", "非农就业数据", d, "08:30", "BLS schedule seed"))
    for value in FOMC_DATES:
        d = parse_date(value)
        events.append(MarketEvent(f"fomc-{value}", "fomc", "FOMC 利率决议", d, "14:00", "Federal Reserve calendar seed"))
    for year in range(start_year, end_year + 1):
        for month in (3, 6, 9, 12):
            d = third_friday(year, month)
            events.append(MarketEvent(f"opex-{d.isoformat()}", "opex", "三巫日/四巫日", d, "16:00", "calendar rule"))
        for d, name in ((date(year, 12, 25), "圣诞节"), (date(year, 1, 1), "新年")):
            events.append(MarketEvent(f"holiday-{d.isoformat()}", "holiday", name, d, "00:00", "calendar rule"))
    for value in ("2020-05-11", "2024-04-20", "2028-04-20"):
        d = parse_date(value)
        events.append(MarketEvent(f"btc_halving-{value}", "btc_halving", "比特币减半", d, "00:00", "Bitcoin protocol schedule"))
    return sorted(events, key=lambda item: item.date)


def event_defs_payload() -> list[dict]:
    return [asdict(item) for item in EVENT_DEFS]


def list_events(event_type: str | None = None) -> list[MarketEvent]:
    events = build_events()
    if event_type:
        events = [item for item in events if item.type == event_type]
    return events


def next_event(event_type: str | None = None, today: date | None = None) -> MarketEvent | None:
    current = today or datetime.now(CN_TZ).date()
    for item in list_events(event_type):
        if item.date >= current:
            return item
    return None
