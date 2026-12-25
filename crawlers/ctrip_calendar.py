"""携程官方小程序 15380 低价日历爬虫（纯 HTTP JSON，单次请求直接拿满未来全年每天的含税底价）。

优势：
1. 完美覆盖东航/南航/春秋/厦航及东南亚本土航司（如金边 KTI、曼谷、巴厘岛、科伦坡等中航信直连特价舱），
   彻底解决 Google Flights 缺失部分国内/东南亚航司舱位、只剩天价绕路票的问题。
2. 单条航线仅需 1 次 POST 请求（约 0.3 秒）即可返回未来全部 90 天每日含税最低价（totalPrice）。
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
import random
import re
import time
from typing import Dict, List

import httpx

from core.models import FlightPrice, Route
from .base import BaseCrawler

BASE_URL = "https://m.ctrip.com/restapi/soa2/15380/bjjson/FlightIntlAndInlandLowestPriceSearch"

CHINA_TZ = timezone(timedelta(hours=8))

# 携程 15380 接口要求传入「城市三字码」而非单个机场码（如 TFU->CTU, PVG->SHA, DMK->BKK）；西安近期已切回 XIY
CTRIP_CITY_CODE_MAP: Dict[str, str] = {
    "TFU": "CTU",
    "PEK": "BJS",
    "PKX": "BJS",
    "PVG": "SHA",
    "DMK": "BKK",
    "NRT": "TYO",
    "HND": "TYO",
    "KIX": "OSA",
    "ITM": "OSA",
    "ICN": "SEL",
    "GMP": "SEL",
}

# 主码返回 0 条有效报价时的备选兜底映射（防止携程再次切换 XIY/SIA 等代码）
FALLBACK_CITY_CODE_MAP: Dict[str, str] = {
    "XIY": "SIA",
}

MAINLAND_CITY_CODES = {
    "BJS", "SHA", "CAN", "SZX", "CTU", "HGH", "WUH", "SIA", "XIY", "CKG", "TAO",
    "CSX", "NKG", "XMN", "KMG", "DLC", "TSN", "CGO", "SYX", "TNA", "FOC",
    "HAK", "URC", "HRB", "CGQ", "SHE", "NAN", "NNG", "KWE", "KWL", "LJG",
    "LHW", "TYN", "SJW", "HFE", "KHN", "NGB", "WNZ", "JJN", "ZUH", "SWA",
}

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "*/*",
    "Referer": "https://servicewechat.com/wx0e6ed4f51db9d078/1022/page-frame.html",
    "x-ctx-currency": "CNY",
    "x-ctx-locale": "zh-CN",
    "x-ctx-region": "CN",
    "x-ctx-group": "ctrip",
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 14; wv) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Version/4.0 Chrome/112.0.5615.136 "
        "Mobile Safari/537.36 MicroMessenger/8.0.49 NetType/WIFI "
        "Language/zh_CN miniProgram/wx0e6ed4f51db9d078"
    ),
}


def _to_ctrip_city(code: str) -> str:
    c = code.strip().upper()
    return CTRIP_CITY_CODE_MAP.get(c, c)


def _parse_ctrip_date(val) -> str:
    s = str(val or "")
    m = re.fullmatch(r"/Date\((-?\d+)(?:[+-]\d{4})?\)/", s)
    if m:
        return datetime.fromtimestamp(int(m.group(1)) / 1000, CHINA_TZ).strftime("%Y-%m-%d")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s
    if re.fullmatch(r"\d{8}", s):
        return f"{s[:4]}-{s[4:6]}-{s[6:]}"
    return ""


class CtripCalendarCrawler(BaseCrawler):
    name = "ctrip_cal"
    use_mobile = True

    def login_url(self) -> str:
        return "https://m.ctrip.com/webapp/passenger/login"

    def fetch(self, from_city: str, to_city: str, dates: List[str]) -> List[FlightPrice]:
        route = Route(
            from_code=from_city,
            from_name=from_city,
            to_code=to_city,
            to_name=to_city,
            dates=dates,
        )
        return self.fetch_route(route, full_dates=dates)

    def _query_calendar(
        self,
        client: httpx.Client,
        dep_city: str,
        arr_city: str,
        target_dates: set[str],
        is_intl: bool,
    ) -> Dict[str, dict]:
        selections = [{"selectionType": 8, "selectionContent": ["1"]}]
        if is_intl:
            selections.append({"selectionType": 2, "selectionContent": ["1"]})

        payload = {
            "searchType": 2 if is_intl else 1,
            "departNewCityCode": dep_city,
            "arriveNewCityCode": arr_city,
            "startDate": min(target_dates),
            "passengerList": [{"passengerType": "Adult", "passengerCount": 1}],
            "grade": 1,
            "calendarSelections": selections,
            "flag": 1 if is_intl else 0,
            "channelName": "MobileH5",
            "lowPriceExtendInfo": [],
        }

        resp = client.post(BASE_URL, json=payload)
        if resp.status_code != 200:
            self.logger.warning(
                "[ctrip_cal] %s->%s HTTP %d",
                dep_city, arr_city, resp.status_code,
            )
            return {}
        data = resp.json()

        status = data.get("responseStatus") or data.get("ResponseStatus") or {}
        if status.get("Ack") != "Success":
            self.logger.warning("[ctrip_cal] %s->%s 接口未返回 Success", dep_city, arr_city)
            return {}

        rows = data.get("priceList") or []
        best_by_day: Dict[str, dict] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            day = _parse_ctrip_date(row.get("departDate"))
            if not day or day not in target_dates:
                continue
            tp = row.get("totalPrice")
            if not isinstance(tp, (int, float)) or not math.isfinite(tp) or tp <= 50 or tp > 50000:
                continue
            cur = best_by_day.get(day)
            if cur is None or float(tp) < cur["price"]:
                direct_txt = str(row.get("directCalendarText") or "").strip()
                best_by_day[day] = {
                    "price": float(tp),
                    "airline": str(row.get("airLine") or "携程特惠").strip() or "携程特惠",
                    "flight_no": str(row.get("flightNo") or direct_txt or "含税低价").strip(),
                }
        return best_by_day

    def fetch_route(self, route: Route, full_dates: List[str] | None = None) -> List[FlightPrice]:
        target_dates = set(full_dates or route.dates or [])
        if not target_dates:
            return []

        raw_from = route.from_code.strip().upper()
        raw_to = route.to_code.strip().upper()
        dep_primary = _to_ctrip_city(raw_from)
        arr_primary = _to_ctrip_city(raw_to)

        raw_candidates = [
            (dep_primary, arr_primary),
            (raw_from, raw_to),
            (
                FALLBACK_CITY_CODE_MAP.get(raw_from, dep_primary),
                FALLBACK_CITY_CODE_MAP.get(raw_to, arr_primary),
            ),
        ]
        candidates: List[tuple[str, str]] = []
        for pair in raw_candidates:
            if pair not in candidates:
                candidates.append(pair)

        is_intl = not (dep_primary in MAINLAND_CITY_CODES and arr_primary in MAINLAND_CITY_CODES)

        best_by_day: Dict[str, dict] = {}
        used_dep, used_arr = dep_primary, arr_primary
        try:
            with httpx.Client(headers=HEADERS, timeout=20.0, follow_redirects=True) as client:
                for idx, (dc, ac) in enumerate(candidates):
                    best_by_day = self._query_calendar(client, dc, ac, target_dates, is_intl)
                    used_dep, used_arr = dc, ac
                    if best_by_day:
                        if idx > 0:
                            self.logger.info(
                                "[ctrip_cal] %s->%s 主码无数据，自动兜底命中 %s->%s (%d 天)",
                                dep_primary, arr_primary, dc, ac, len(best_by_day),
                            )
                        break
        except Exception as e:
            self.logger.warning("[ctrip_cal] %s->%s 请求异常: %s", used_dep, used_arr, e)
            return []

        results: List[FlightPrice] = []
        for day, info in sorted(best_by_day.items()):
            results.append(
                FlightPrice(
                    platform=self.name,
                    from_city=raw_from,
                    to_city=raw_to,
                    depart_date=day,
                    price=info["price"],
                    airline=info["airline"],
                    flight_no=info["flight_no"],
                    extra=used_arr,
                )
            )

        time.sleep(random.uniform(0.25, 0.55))
        if results:
            win = min(results, key=lambda x: x.price)
            self.logger.info(
                "[ctrip_cal] %s(%s)->%s(%s) 一次拿满 %d/%d 天含税价，最低 %s ¥%.0f",
                route.from_name, used_dep, route.to_name, used_arr,
                len(results), len(target_dates), win.depart_date, win.price,
            )
        else:
            self.logger.warning(
                "[ctrip_cal] %s(%s)->%s(%s) 暂无日历报价 (已尝试: %s)",
                route.from_name, dep_primary, route.to_name, arr_primary, candidates,
            )
        return results
