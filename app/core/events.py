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
        if self.release_time_et == "00:00":
            dt = datetime.combine(self.date, time(0, 0), tzinfo=timezone.utc)
        else:
            hour, minute = (int(part) for part in self.release_time_et.split(":", 1))
            dt = datetime.combine(self.date, time(hour, minute), tzinfo=NY_TZ)
        payload["timestamp_cn"] = dt.astimezone(CN_TZ).isoformat()
        return payload


EVENT_DEFS = [
    EventDef("cpi", "CPI 通胀数据", "CPI", "宏观类", "美国 CPI 公布通常影响利率预期、股指和加密风险偏好。"),
    EventDef("fomc", "FOMC 利率决议", "FOMC", "宏观类", "美联储利率决议和发布会是跨资产波动率事件。"),
    EventDef("nfp", "非农就业数据", "NFP", "宏观类", "非农就业数据通常影响美元、利率预期和风险资产。"),
    EventDef("pce", "PCE 通胀数据", "PCE", "宏观类", "美联储更重视的通胀指标，来自 BEA Personal Income and Outlays。"),
    EventDef("gdp", "GDP 数据", "GDP", "宏观类", "GDP 初值和修正值会影响增长预期和风险资产定价。"),
    EventDef("jolts", "JOLTS 职位空缺", "JOLTS", "宏观类", "职位空缺数据用于观察劳动力市场松紧和降息预期变化。"),
    EventDef("ism_pmi", "ISM PMI", "ISM PMI", "宏观类", "ISM 制造业 PMI 常影响增长预期、美元和风险偏好。"),
    EventDef("monthly_opex", "月度 OPEX", "Monthly OPEX", "市场结构类", "普通月度期权到期，常影响短期期权仓位和 Gamma 结构。"),
    EventDef("quarterly_opex", "季度 OPEX / 三巫日四巫日", "Quarterly OPEX", "市场结构类", "季度期权、股指期货等集中到期，常伴随仓位再平衡。"),
    EventDef("btc_halving", "比特币减半", "BTC Halving", "加密货币类", "比特币区块奖励减半，是加密市场长期周期事件。"),
    EventDef("deribit_monthly_expiry", "Deribit 月度期权交割", "Deribit Monthly", "加密货币类", "Deribit 月末 BTC/ETH 期权交割，常影响加密期权仓位和波动率。"),
    EventDef("deribit_quarterly_expiry", "Deribit 季度期权交割", "Deribit Quarterly", "加密货币类", "Deribit 季度大交割，通常是加密期权市场的重要结构性事件。"),
    EventDef("christmas", "圣诞节", "Christmas", "重大节假日类", "圣诞节前后欧美市场休市和交易员休假较多，常出现流动性下降和仓位调整。"),
    EventDef("lunar_new_year", "中国农历新年", "Lunar New Year", "重大节假日类", "中国农历新年前后亚洲资金和加密市场交易节奏可能变化，适合单独观察。"),
    EventDef("thanksgiving", "美国感恩节", "Thanksgiving", "重大节假日类", "美国感恩节前后交易时间缩短，市场流动性和仓位管理可能变化。"),
    EventDef("independence_day", "美国独立日", "Independence Day", "重大节假日类", "美国独立日前后常伴随假期流动性下降。"),
    EventDef("new_year", "新年", "New Year", "重大节假日类", "新年前后涉及跨年仓位、流动性和风险预算重置。"),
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

PCE_DATES = [
    "2026-06-25", "2026-07-30", "2026-08-26", "2026-09-30", "2026-10-29", "2026-11-25", "2026-12-23",
]

GDP_DATES = [
    "2026-06-25", "2026-07-30", "2026-08-26", "2026-09-30", "2026-10-29", "2026-11-25", "2026-12-23",
]

LUNAR_NEW_YEAR_DATES = [
    "2021-02-12",
    "2022-02-01",
    "2023-01-22",
    "2024-02-10",
    "2025-01-29",
    "2026-02-17",
    "2027-02-06",
    "2028-01-26",
]


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


def next_month(year: int, month: int) -> tuple[int, int]:
    if month == 12:
        return year + 1, 1
    return year, month + 1


def first_business_day(year: int, month: int) -> date:
    day = date(year, month, 1)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def last_business_day(year: int, month: int) -> date:
    if month == 12:
        day = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        day = date(year, month + 1, 1) - timedelta(days=1)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


def last_friday(year: int, month: int) -> date:
    day = date(year, month, 1)
    if month == 12:
        day = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        day = date(year, month + 1, 1) - timedelta(days=1)
    while day.weekday() != 4:
        day -= timedelta(days=1)
    return day


def nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    day = date(year, month, 1)
    while day.weekday() != weekday:
        day += timedelta(days=1)
    return day + timedelta(days=7 * (n - 1))


def third_friday(year: int, month: int) -> date:
    return nth_weekday(year, month, 4, 3)


def first_tuesday(year: int, month: int) -> date:
    return nth_weekday(year, month, 1, 1)


def pce_release_dates(start_year: int, end_year: int) -> list[date]:
    dates = []
    for data_year in range(start_year - 1, end_year + 1):
        for data_month in range(1, 13):
            release_year, release_month = next_month(data_year, data_month)
            if release_year == 2026 and release_month >= 6:
                continue
            if start_year <= release_year <= end_year:
                dates.append(last_business_day(release_year, release_month))
    dates.extend(parse_date(value) for value in PCE_DATES if start_year <= parse_date(value).year <= end_year)
    return sorted(set(dates))


def gdp_release_dates(start_year: int, end_year: int) -> list[date]:
    dates = []
    for year in range(start_year, end_year + 1):
        for month in (1, 4, 7, 10):
            if year == 2026 and month >= 7:
                continue
            dates.append(last_business_day(year, month) - timedelta(days=1))
    dates.extend(parse_date(value) for value in GDP_DATES if start_year <= parse_date(value).year <= end_year)
    return sorted(set(dates))


def jolts_release_dates(start_year: int, end_year: int) -> list[date]:
    dates = []
    for year in range(start_year, end_year + 1):
        for month in range(1, 13):
            dates.append(first_tuesday(year, month))
    return dates


def ism_pmi_release_dates(start_year: int, end_year: int) -> list[date]:
    dates = []
    for year in range(start_year, end_year + 1):
        for month in range(1, 13):
            dates.append(first_business_day(year, month))
    return dates


def observed_fixed_holiday(year: int, month: int, day: int) -> date:
    d = date(year, month, day)
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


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
    for d in pce_release_dates(start_year, end_year):
        events.append(MarketEvent(f"pce-{d.isoformat()}", "pce", "PCE 通胀数据", d, "08:30", "BEA calendar rule seed"))
    for d in gdp_release_dates(start_year, end_year):
        events.append(MarketEvent(f"gdp-{d.isoformat()}", "gdp", "GDP 数据", d, "08:30", "BEA calendar rule seed"))
    for d in jolts_release_dates(start_year, end_year):
        events.append(MarketEvent(f"jolts-{d.isoformat()}", "jolts", "JOLTS 职位空缺", d, "10:00", "BLS calendar rule seed"))
    for d in ism_pmi_release_dates(start_year, end_year):
        events.append(MarketEvent(f"ism_pmi-{d.isoformat()}", "ism_pmi", "ISM PMI", d, "10:00", "ISM calendar rule seed"))
    for year in range(start_year, end_year + 1):
        for month in range(1, 13):
            d = third_friday(year, month)
            if month in (3, 6, 9, 12):
                events.append(MarketEvent(f"quarterly_opex-{d.isoformat()}", "quarterly_opex", "季度 OPEX / 三巫日四巫日", d, "16:00", "calendar rule"))
            else:
                events.append(MarketEvent(f"monthly_opex-{d.isoformat()}", "monthly_opex", "月度 OPEX", d, "16:00", "calendar rule"))
            deribit_expiry = last_friday(year, month)
            if month in (3, 6, 9, 12):
                events.append(MarketEvent(f"deribit_quarterly_expiry-{deribit_expiry.isoformat()}", "deribit_quarterly_expiry", "Deribit 季度期权交割", deribit_expiry, "08:00", "Deribit calendar rule"))
            else:
                events.append(MarketEvent(f"deribit_monthly_expiry-{deribit_expiry.isoformat()}", "deribit_monthly_expiry", "Deribit 月度期权交割", deribit_expiry, "08:00", "Deribit calendar rule"))
        christmas = date(year, 12, 25)
        events.append(MarketEvent(f"christmas-{christmas.isoformat()}", "christmas", "圣诞节", christmas, "00:00", "calendar rule"))
        thanksgiving = nth_weekday(year, 11, 3, 4)
        events.append(MarketEvent(f"thanksgiving-{thanksgiving.isoformat()}", "thanksgiving", "美国感恩节", thanksgiving, "00:00", "calendar rule"))
        independence = observed_fixed_holiday(year, 7, 4)
        events.append(MarketEvent(f"independence_day-{independence.isoformat()}", "independence_day", "美国独立日", independence, "00:00", "calendar rule"))
        new_year = observed_fixed_holiday(year, 1, 1)
        events.append(MarketEvent(f"new_year-{new_year.isoformat()}", "new_year", "新年", new_year, "00:00", "calendar rule"))
    for value in LUNAR_NEW_YEAR_DATES:
        d = parse_date(value)
        if start_year <= d.year <= end_year:
            events.append(MarketEvent(f"lunar_new_year-{value}", "lunar_new_year", "中国农历新年", d, "00:00", "calendar seed"))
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
