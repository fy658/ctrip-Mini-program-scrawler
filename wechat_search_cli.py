#!/usr/bin/env python3
"""
简单命令行工具：基于携程微信小程序接口查询航班（含临近航班）。

使用：
  python wechat_search_cli.py "杭州" "包头" 2025-11-29

注意：
- 需要你自己提供合法的 cookies（Union, DUID, _udl, GUID 等），
  可从微信抓包中复制，然后填到脚本里或通过环境变量传入。
"""

import json
import argparse
from typing import Dict, Any, List
import requests
import pandas as pd

from ctrip_wechat_scraper import (
    CtripWechatScraper,
    format_combo_result,
    parse_simple_combo,
    format_combo_list,
    extract_priceinfo_prices,
)

AIRPORT_FUZZY_ENDPOINT = "https://m.ctrip.com/restapi/soa2/19691/airportFuzzySearch"


def airport_fuzzy_search(keyword: str, auth_cookies: Dict[str, str]) -> List[Dict[str, Any]]:
    """
    调用 airportFuzzySearch，把城市名/拼音/三字码转成城市/机场列表。
    返回解析后的列表（已经把返回里的 JSON 字符串 data 解析好）。
    """
    # 这里复用 wechat_ctrip_flight_api.md 中的典型 head 结构，简化了一下
    payload = {
        "data": json.dumps({"key": keyword}, ensure_ascii=False),
        "head": {
            "cid": auth_cookies.get("GUID", ""),
            "ctok": "",
            "cver": "101.921",
            "lang": "01",
            "sid": "",
            "syscode": "30",
            "auth": auth_cookies.get("AUTH", ""),  # 可选：如果你从抓包里拿到
            "sauth": "",
            "extension": [
                {"name": "Flt_SubChannel", "value": ""},
                {"name": "env", "value": "weapp"},
                {"name": "version", "value": "2025.11.13"},
                {"name": "platform.source", "value": "H5"},
                {"name": "appId", "value": "wx0e6ed4f51db9d078"},
            ],
        },
    }

    headers = {
        "Content-Type": "application/json",
        "xweb_xhr": "1",
        "x-ctx-locale": "zh-CN",
        "x-ctx-currency": "CNY",
        "x-ctx-region": "CN",
        "x-ctx-personal-recommend": "1",
        "x-wx-include-credentials": "env",
        "x-ctx-group": "ctrip",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI MiniProgramEnv/Windows WindowsWechat/WMPF",
    }

    session = requests.Session()
    # 设置 cookies（从抓包中复制）
    for k, v in auth_cookies.items():
        session.cookies.set(k, v)

    resp = session.post(AIRPORT_FUZZY_ENDPOINT, json=payload, headers=headers, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    raw = data.get("data") or "[]"
    try:
        lst = json.loads(raw)
    except json.JSONDecodeError:
        lst = []
    return lst


def pick_city_code(keyword: str, auth_cookies: Dict[str, str]) -> str:
    """
    根据关键字（中文城市名、机场名或三字码）选一个城市三字码（cityCode / airportCode）。
    简单策略：优先 CITY poi，其次 AIRPORT。
    """
    candidates = airport_fuzzy_search(keyword, auth_cookies)
    if not candidates:
        raise ValueError(f"未找到城市/机场：{keyword}")

    # 优先 CITY，再退而求其次 AIRPORT
    for poi in candidates:
        if poi.get("poiType") == "CITY":
            return poi.get("cityCode")

    for poi in candidates:
        if poi.get("poiType") == "AIRPORT":
            return poi.get("airportCode")

    # 实在不行就取第一个
    return candidates[0].get("cityCode") or candidates[0].get("airportCode")


def main():
    parser = argparse.ArgumentParser(description="携程微信小程序航班查询 CLI")
    parser.add_argument("dep", help="出发地（城市名/机场名/三字码，例如 杭州 或 HGH）")
    parser.add_argument("arr", help="到达地（城市名/机场名/三字码，例如 包头 或 BAV）")
    parser.add_argument("date", help="出发日期，例如 2025-11-29")
    args = parser.parse_args()

    # TODO：这里的 cookies 请你按自己的抓包结果填好
    auth_cookies = {
        # 下面这些 key 名与 wechat_ctrip_flight_api.md 中一致
        "Union": "OUID=&AllianceID=262684&SID=711465&SourceID=55552689",
        "DUID": "u=3DA5CD79D4C6B55C5A91804582BE0812&v=0",
        "_udl": "708D70C2B179E2F91CC5ED1C2CCE362D",
        "GUID": "52271069196582209961",
        # 如果你抓到 auth，也可以放进 AUTH 里给 airportFuzzySearch 用
        "AUTH": "680B5170E3FE6498AD23A32CE8A87E576C8AF9FCEAFD3580B2CAD0528D096DF9",
    }

    # 1. 把中文地名 / 三字码 转成城市 code
    print(f"正在解析出发地：{args.dep}  和  到达地：{args.arr} ...")
    dep_code = pick_city_code(args.dep, auth_cookies)
    arr_code = pick_city_code(args.arr, auth_cookies)
    print(f"使用城市代码: {dep_code} -> {arr_code}")

    # 2. 调用微信 flightListSearch 接口（含临近航班）
    scraper = CtripWechatScraper(rate_limit_seconds=1.5)
    data = scraper.search_flights(dep_code, arr_code, args.date, auth_cookies=auth_cookies)

    # 可选：保存原始 JSON
    output_file = f"ctrip_flights_{dep_code}_{arr_code}_{args.date}.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"原始数据已保存到: {output_file}")
    # 生成类似 App 列表的联程/中转方案表
    combo_rows = format_combo_list(data)
    combo_df = pd.DataFrame(combo_rows)
    out_combo = f"wechat_combo_{dep_code}_{arr_code}_{args.date}.xlsx"
    combo_df.to_excel(out_combo, index=False)
    print(f"已导出组合方案列表到: {out_combo}")

    # 导出每个 policyinfo 下 priceinfo.price 等价格明细
    price_rows = extract_priceinfo_prices(data)
    price_df = pd.DataFrame(price_rows)
    out_price = f"wechat_priceinfo_{dep_code}_{arr_code}_{args.date}.xlsx"
    price_df.to_excel(out_price, index=False)
    print(f"已导出 priceinfo.price 明细到: {out_price}")


if __name__ == "__main__":
    main()