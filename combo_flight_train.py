#!/usr/bin/env python3
"""本地简化版 “飞机 + 火车” 组合算法。

思路：
- 输入：已抓取好的机票 JSON 和火车 JSON（结构类似携程返回）。
- 输出：按照出发时间、换乘时间、总价筛选后的组合方案列表，导出为 Excel。

当前实现做了一些假设，方便你先跑通：
- 机票 JSON 结构与 `ctrip_flights_*.json` 一致（顶层 fltitem -> mutilstn -> basinfo/dateinfo/...）。
- 火车 JSON 结构简化为一个列表，每条记录至少包含：
  - dep_city, arr_city, dep_time, arr_time, train_no, price

你可以后续把火车部分替换为真实接口的返回解析。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any

import json
import pandas as pd

TIME_FMT = "%Y-%m-%d %H:%M:%S"


# 全局城市标准化映射：三字码 / 中文站名 / 变体 -> 统一城市名
CITY_ALIAS: Dict[str, str] = {
    # 上海 / 西安
    "SHA": "上海",
    "PVG": "上海",
    "上海": "上海",
    "SIA": "西安",
    "XIY": "西安",
    "西安": "西安",
    # 包头
    "BAV": "包头",
    "包头": "包头",
    "包头东": "包头",
    # 达州
    "DZH": "达州",
    "达州": "达州",
    "达州东": "达州",
}


def norm_city(value: str) -> str:
    """统一城市/站名/三字码到一个标准城市名，用于匹配。"""

    if not value:
        return ""
    return CITY_ALIAS.get(value, value)


@dataclass
class FlightSeg:
    dep_city: str
    arr_city: str
    dep_time: datetime
    arr_time: datetime
    flgno: str
    airsname: str | None
    price: float | None
    has_ticket: bool
    sharedairsname: str | None


@dataclass
class TrainSeg:
    dep_city: str
    arr_city: str
    dep_time: datetime
    arr_time: datetime
    train_no: str
    price: float
    has_seat: bool


def parse_flight_json(data: Dict[str, Any]) -> List[FlightSeg]:
    """从携程机票 JSON 中抽取“到达中转城市”的单段航班信息。

    简化策略：
    - 每个 fltitem 看作一个方案，使用最后一段作为“飞到中转城市”的段。
    - 价格取该方案下第一个 policyinfo.priceinfo.price（若存在）。
    """

    flights: List[FlightSeg] = []
    for fi in data.get("fltitem", []) or []:
        segs = fi.get("mutilstn", []) or []
        if not segs:
            continue

        seg = segs[-1]  # 最后一段到中转城市
        dport = seg.get("dportinfo", {}) or {}
        aport = seg.get("aportinfo", {}) or {}
        bas = seg.get("basinfo", {}) or {}
        date = seg.get("dateinfo", {}) or {}

        # 对于机票直飞判断，直接用中文城市名 cityname
        dep_city = dport.get("cityname", "") or dport.get("city", "")
        arr_city = aport.get("cityname", "") or aport.get("city", "")
        ddate = date.get("ddate")
        adate = date.get("adate")
        if not ddate or not adate:
            continue

        try:
            d_dt = datetime.strptime(ddate, TIME_FMT)
            a_dt = datetime.strptime(adate, TIME_FMT)
        except ValueError:
            continue

        # 取一个代表价格，并记录是否存在可售机票
        price = None
        has_ticket = False
        for pol in fi.get("policyinfo", []) or []:
            for pi in pol.get("priceinfo", []) or []:
                ticket_left = pi.get("ticket")
                try:
                    has_ticket = has_ticket or (ticket_left is None or int(ticket_left) > 0)
                except (TypeError, ValueError):
                    pass
                price = pi.get("price")
                if price is not None:
                    break
            if price is not None:
                break

        flights.append(
            FlightSeg(
                dep_city=dep_city,
                arr_city=arr_city,
                dep_time=d_dt,
                arr_time=a_dt,
                flgno=bas.get("flgno", ""),
                airsname=bas.get("airsname"),
                price=float(price) if price is not None else None,
                has_ticket=has_ticket,
                sharedairsname=bas.get("sharedairsname"),
            )
        )

    return flights


def parse_train_json(data: Dict[str, Any], base_date: str | None = None) -> List[TrainSeg]:
    """从携程火车查询原始 JSON 中解析直达火车段。

    目前兼容 `GetBookingByStationV3` 的结构：
    - 顶层包含 `ResponseBody.TrainInfoList` 数组。
    - 每个元素包含 `TrainNumber`/`TrainNo`, `DepartStation`, `ArriveStation`,
      `DepartTime`, `ArriveTime`, `SeatList` 等。

    为了和本地组合算法对接，这里：
    - `dep_city` 使用 `DepartStation`，`arr_city` 使用 `ArriveStation`；
    - `dep_time`/`arr_time` 统一转为 TIME_FMT；
    - `price` 选取第一个可售席别的 `ShowSeatPrice`/`SeatPrice`。
    """

    body = data.get("ResponseBody", {}) or {}
    info_list = body.get("TrainInfoList", []) or []

    trains: List[TrainSeg] = []

    # 优先使用外部传入的日期，否则尽量从接口里推断，最后才退回到今天
    if base_date is None:
        # GetBookingByStationV3 没有直接给查询日期，这里可以从 TicketLeftTime 或文件名传入；
        # 为了不猜错，这里如果没有传就保守用今天。
        base_date = datetime.today().strftime("%Y-%m-%d")

    def normalize_time(t_str: str) -> datetime | None:
        if not t_str:
            return None
        # 14 位纯数字：20251129205100
        if len(t_str) == 14 and t_str.isdigit():
            try:
                return datetime.strptime(t_str, "%Y%m%d%H%M%S")
            except ValueError:
                return None
        # "HH:MM" 格式，拼接日期
        if len(t_str) == 5 and ":" in t_str:
            try:
                return datetime.strptime(f"{base_date} {t_str}", "%Y-%m-%d %H:%M")
            except ValueError:
                return None
        # 兜底：尝试按 TIME_FMT 解析
        try:
            return datetime.strptime(t_str, TIME_FMT)
        except ValueError:
            return None

    for t in info_list:
        dep_station = t.get("DepartStation", "")
        arr_station = t.get("ArriveStation", "")

        # 从 TrainInfoList 里一般拿不到具体日期，这里默认当天；
        # 如果未来你希望精确跨天，可以在调用时传入日期专门处理。
        dep_dt = normalize_time(t.get("DepartTime", ""))
        arr_dt = normalize_time(t.get("ArriveTime", ""))
        if not dep_dt or not arr_dt:
            continue

        # 选择一个代表性的价格，并记录是否存在可售座位
        price = 0.0
        has_seat = False
        for seat in t.get("SeatList", []) or []:
            if seat.get("SeatBookable"):
                price = float(seat.get("ShowSeatPrice") or seat.get("SeatPrice") or 0.0)
                has_seat = True
                break
        if price == 0.0 and t.get("SeatList"):
            first = t["SeatList"][0]
            price = float(first.get("ShowSeatPrice") or first.get("SeatPrice") or 0.0)

        trains.append(
            TrainSeg(
                dep_city=dep_station,
                arr_city=arr_station,
                dep_time=dep_dt,
                arr_time=arr_dt,
                train_no=t.get("TrainNumber") or t.get("TrainNo") or "",
                price=price,
                has_seat=has_seat,
            )
        )

    return trains


def generate_combos(
    flights: List[FlightSeg],
    trains: List[TrainSeg],
    mid_city: str,
    min_transfer_minutes: int = 40,
    max_transfer_hours: int = 4,
    ignore_time_window: bool = False,
) -> pd.DataFrame:
    """根据出发时间 + 换乘时间 + 总价生成“飞+火车”组合方案。

    筛选逻辑：
    - 飞机到达城市 == 火车出发城市（中转城市匹配）。
    - 火车出发时间在 [flight.arr_time + min_transfer, flight.arr_time + max_transfer] 区间内。
    - 总价 = 航班 price(如无则 0) + 火车 price。

    返回值：组合方案的 DataFrame，列包括：
    - dep_city / mid_city / arr_city
    - flight_no / airline / train_no
    - flight_dep_time / flight_arr_time / train_dep_time / train_arr_time
    - transfer_minutes / total_minutes / total_price
    """

    # 标准化中转城市（优先按调用方传入的名字作为“前缀”，辅以映射表）
    mid_city_input = mid_city.strip()
    mid_city_norm = norm_city(mid_city_input)

    min_delta = timedelta(minutes=min_transfer_minutes)
    max_delta = timedelta(hours=max_transfer_hours)

    rows: List[Dict[str, Any]] = []

    # 简单 O(N*M) 穷举组合，数据量不大时足够
    for f in flights:
        # 航班必须是“飞到中转城市”的航段（用标准化城市比对）
        if norm_city(f.arr_city) != mid_city_norm:
            continue

        for t in trains:
            dep_norm = norm_city(t.dep_city)

            # 火车必须是“从中转城市出发”的车次：
            # 1）车站名以传入的 mid_city 文本开头，例如 "北京丰台" 以 "北京" 开头；
            # 2）或者标准化后等于 mid_city_norm（兼容三字码等场景）。
            if not (t.dep_city.startswith(mid_city_input) or dep_norm == mid_city_norm):
                continue

            transfer = t.dep_time - f.arr_time
            transfer_minutes = int(transfer.total_seconds() // 60)

            # 严格过滤：换乘时间必须为正，且至少 150 分钟
            if transfer_minutes <= 0:
                continue
            if transfer_minutes < 150:
                continue

            # 如果不忽略时间窗口，再套一层上下限（防止换乘过久）
            if not ignore_time_window:
                if transfer < min_delta or transfer > max_delta:
                    continue

            total_price = (f.price or 0.0) + t.price
            total_minutes = int((t.arr_time - f.dep_time).total_seconds() // 60)

            # 总时长也必须为正，避免跨日计算异常导致的负数
            if total_minutes <= 0:
                continue

            rows.append(
                {
                    "dep_city": f.dep_city,
                    "mid_city": f.arr_city,
                    "arr_city": t.arr_city,
                    "flight_no": f.flgno,
                    "airline": f.airsname,
                    "train_no": t.train_no,
                    "flight_dep_time": f.dep_time.strftime(TIME_FMT),
                    "flight_arr_time": f.arr_time.strftime(TIME_FMT),
                    "train_dep_time": t.dep_time.strftime(TIME_FMT),
                    "train_arr_time": t.arr_time.strftime(TIME_FMT),
                    "transfer_minutes": transfer_minutes,
                    "total_minutes": total_minutes,
                    "flight_price": f.price,
                    "train_price": t.price,
                    "total_price": total_price,
                }
            )

    df = pd.DataFrame(rows)

    if not df.empty:
        df = df.sort_values(
            by=["total_price", "flight_dep_time", "total_minutes"],
            ascending=[True, True, True],
        ).reset_index(drop=True)

    return df


def main():
    import argparse

    parser = argparse.ArgumentParser(description="生成简化版 飞机+火车 组合方案")
    parser.add_argument("flight_json", help="机票 JSON 文件路径（如 ctrip_flights_*.json）")
    parser.add_argument("train_json", help="火车 JSON 文件路径（自定义结构，见代码说明）")
    parser.add_argument(
        "--mid-city",
        required=True,
        help="中转城市（中文名，例如 包头 / 西安）",
    )
    parser.add_argument(
        "--min-transfer",
        type=int,
        default=40,
        help="最小换乘时间（分钟），默认 40",
    )
    parser.add_argument(
        "--max-transfer-hours",
        type=int,
        default=4,
        help="最大换乘时间（小时），默认 4",
    )
    parser.add_argument(
        "--ignore-time-window",
        action="store_true",
        help="忽略换乘时间窗口，只要城市连得上就组合",
    )
    parser.add_argument(
        "--output",
        default="combo_flight_train.xlsx",
        help="输出 Excel 文件名，默认 combo_flight_train.xlsx",
    )

    args = parser.parse_args()

    flight_path = Path(args.flight_json)
    train_path = Path(args.train_json)

    flight_data = json.loads(flight_path.read_text(encoding="utf-8"))
    train_data = json.loads(train_path.read_text(encoding="utf-8"))

    flights = parse_flight_json(flight_data)

    # 直接以机票首段的出发日期作为整条行程的出行日期，
    # 避免被 TicketLeftTime 这类“查询时间”干扰。
    if flights:
        base_date = flights[0].dep_time.strftime("%Y-%m-%d")
    else:
        base_date = None

    trains = parse_train_json(train_data, base_date=base_date)

    print(f"解析到航班条数: {len(flights)}，火车条数: {len(trains)}")

    df = generate_combos(
        flights,
        trains,
        mid_city=args.mid_city,
        min_transfer_minutes=args.min_transfer,
        max_transfer_hours=args.max_transfer_hours,
        ignore_time_window=args.ignore_time_window,
    )

    df.to_excel(args.output, index=False)
    print(f"生成组合方案 {len(df)} 条，已导出到: {args.output}")


if __name__ == "__main__":
    main()
