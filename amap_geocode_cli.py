#!/usr/bin/env python3
"""调用高德地图地理编码 API 的简易 CLI。

用法（PowerShell）：
    $env:AMAP_KEY="你的key"; python amap_geocode_cli.py "北京市朝阳区阜通东大街6号"
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict

import requests

AMAP_GEOCODE_URL = "https://restapi.amap.com/v3/geocode/geo"


def amap_geocode(address: str) -> Dict[str, Any]:
    """调用高德地理编码 API 并返回 JSON。"""

    params = {
        "address": address,
        "key": "5b577f8f25a0d5e1db1eeaeeaa9e1221",
        "output": "JSON" # 建议直接用 JSON，方便解析
    }

    resp = requests.get(AMAP_GEOCODE_URL, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()


def main(argv: list[str] | None = None) -> None:
    if argv is None:
        argv = sys.argv[1:]

    if not argv:
        print("用法: python amap_geocode_cli.py <address>")
        print('示例: python amap_geocode_cli.py "北京市朝阳区阜通东大街6号"')
        raise SystemExit(1)


    address = " ".join(argv)  # 支持地址里有空格

    data = amap_geocode(address)

    # pretty-print JSON
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()