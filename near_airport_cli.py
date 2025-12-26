#!/usr/bin/env python3
"""调用携程微信小程序接口 /restapi/soa2/17909/getNearAirportInfo 的简单脚本。

用法示例（PowerShell）：

    python near_airport_cli.py 31.22114 121.54409

返回 JSON 会直接打印到标准输出。
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from typing import Any, Dict

import requests


@dataclass
class NearAirportClient:
    base_url: str = "https://m.ctrip.com/restapi/soa2/17909/getNearAirportInfo"

    # 这些默认头从抓包里简化而来，只保留必要字段
    headers: Dict[str, str] | None = None

    def __post_init__(self) -> None:
        if self.headers is None:
            self.headers = {
                "content-type": "application/json",
                "x-ctx-locale": "zh-CN",
                "x-ctx-currency": "CNY",
                "x-ctx-region": "CN",
                "x-ctx-personal-recommend": "1",
                "user-agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 "
                    "Safari/537.36 MicroMessenger/7.0.20.1781 MiniProgramEnv/Windows"
                ),
                "accept": "*/*",
            }

    def build_body(self, lati: float, longi: float) -> Dict[str, Any]:
        """构造请求 body，基于抓包内容做了精简。

        head 里的字段多数不是强校验，如果你抓了自己的小程序请求，
        可以按需替换 auth/cid/appId 等字段以提高成功率。
        """

        body: Dict[str, Any] = {
            "lati": lati,
            "longi": longi,
            "head": {
                "cid": "",
                "ctok": "",
                "cver": "101.921",
                "lang": "01",
                "sid": "",
                "syscode": "30",
                "auth": "",
                "sauth": "",
                "extension": [
                    {"name": "source", "value": "miniapp"},
                ],
            },
        }
        return body

    def get_near_airport_info(self, lati: float, longi: float) -> Dict[str, Any]:
        payload = self.build_body(lati, longi)
        resp = requests.post(self.base_url, headers=self.headers, json=payload, timeout=10)
        resp.raise_for_status()
        return resp.json()


def main(argv: list[str] | None = None) -> None:
    if argv is None:
        argv = sys.argv[1:]

    if len(argv) != 2:
        print("用法: python near_airport_cli.py <lati> <longi>")
        print("示例: python near_airport_cli.py 31.22114 121.54409")
        raise SystemExit(1)

    try:
        lati = float(argv[0])
        longi = float(argv[1])
    except ValueError:
        print("错误: 纬度/经度必须是数字，例如: 31.22114 121.54409")
        raise SystemExit(1)

    client = NearAirportClient()
    data = client.get_near_airport_info(lati, longi)

    # pretty-print JSON
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
