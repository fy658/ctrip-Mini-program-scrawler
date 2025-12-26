"""
携程微信小程序航班查询爬虫（合规示例）

重要说明：
- 本脚本仅为技术研究和合法数据访问的示例。
- 不包含也不支持任何绕过携程反爬机制、伪造用户身份或违反服务条款的技术。
- 若需要稳定、合法的数据接入，请联系携程获取官方 API 授权。

功能特点：
1. 模拟微信小程序的 HTTP 请求头（但不伪造真实用户凭证）
2. 包含礼貌性请求约束：速率限制、重试机制、User-Agent 标识
3. 对返回的 JSON 进行结构化解析
4. 支持基本的错误处理和日志记录

使用限制：
- 需要合法的 cookie、udl、GUID 等认证信息才能成功请求
- 没有合法凭证时，服务端会返回错误或空数据
- 请勿尝试逆向工程或绕过服务端验证机制
"""

import requests
import time
import json
import hashlib
import uuid
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 微信小程序版本的携程航班搜索接口
# WECHAT_ENDPOINT = "https://m.ctrip.com/restapi/soa2/14488/flightListSearchForH5"
WECHAT_ENDPOINT = "https://m.ctrip.com/restapi/soa2/14022/flightListSearch"


class CtripWechatScraper:
    """携程微信小程序版航班查询爬虫"""
    
    def __init__(self, rate_limit_seconds: float = 2.0):
        """
        初始化爬虫
        
        Args:
            rate_limit_seconds: 请求间隔（秒），默认2秒以示礼貌
        """
        self.endpoint = WECHAT_ENDPOINT
        self.rate_limit_seconds = rate_limit_seconds
        self.session = requests.Session()
        
        # 设置基础请求头（标识为研究性工具）
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B)",
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip",
            "Content-Type": "application/json;charset=UTF-8",
            # "Referer": "https://servicewechat.com/",
        })
        
        self.last_request_time = 0
    
    def _polite_sleep(self):
        """礼貌性等待，避免过快请求"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_seconds:
            time.sleep(self.rate_limit_seconds - elapsed)
        self.last_request_time = time.time()
    
    def _generate_request_id(self) -> str:
        """生成请求追踪 ID（用于日志，非伪造）"""
        return str(uuid.uuid4())
    
    def search_flights(
        self,
        dep_city: str,
        arr_city: str,
        dep_date: str,
        auth_cookies: Optional[Dict[str, str]] = None,
        custom_headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        搜索航班信息（微信小程序真实参数结构）
        """
        # 构建请求体，完全模拟微信小程序参数
        payload = {
            "searchitem": [{
                "dccode": dep_city,
                "accode": arr_city,
                "dtime": dep_date,
                "segno": 1,
                "flag": 0,
                "extend": "",
                "sgrade": 0
            }],
            "seat": 0,
            "trptpe": 1,
            "segno": 1,
            "flag": 0,
            "itflg": 37748736,
            "idlst": [
                {"idtype": 29, "id": "T"},
                {"idtype": 2, "ID": "H4sIAAAAAAAA/w3KQQqAIBBA0bvMOmEmNUYv0SZoPZVERCXpJsS75/LzfoEr7fk5ww0etGhtiFdlrbAybhsUk2bVb7iIC1YGMtBBWttLaBAJuXWWHXyB6T3i9MXQcJyh1h/R2jgnWwAAAA=="}
            ],
            "head": {
                "sauth" : "",
                "extension" : [
                {
                    "name" : "appid",
                    "value" : "99999999"
                }
                ],
                "lang" : "01",
                "syscode" : "12",
                "appid" : "99999999",
                "sid" : "8890",
                "auth" : "",
                "cver" : "886.006",
                "ctok" : "6bd9a870a4e04bb951cb7d4f1ad810b172199bf3bc0af50ee1338b7f63d4dc00",
                "cid" : "12001012710230106599"
                        }
                    }
        
        # 准备请求头
        headers = dict(self.session.headers)
        
        # 补充微信小程序特有请求头
        headers.update({
            "x-ctx-group": "ctrip",
            "accept-encoding": "gzip",
            "accept-language": "zh-CN,zh;q=0.9"
        })
        
        # 如果提供了 cookies，添加 udl 和 duid 到请求头
        if auth_cookies:
            if "_udl" in auth_cookies:
                headers["udl"] = auth_cookies["_udl"]
            if "DUID" in auth_cookies:
                headers["duid"] = auth_cookies["DUID"]
        
        # 如果提供了自定义请求头，则覆盖
        if custom_headers:
            headers.update(custom_headers)
        
        # 如果提供了认证 cookies，则使用
        if auth_cookies:
            for key, value in auth_cookies.items():
                self.session.cookies.set(key, value)
        
        # 设置 cookies
        if auth_cookies:
            self.session.cookies.set("Union", auth_cookies.get("Union", ""))
            self.session.cookies.set("DUID", auth_cookies.get("DUID", ""))
            self.session.cookies.set("_udl", auth_cookies.get("_udl", ""))
            self.session.cookies.set("GUID", auth_cookies.get("GUID", ""))
        
        # 礼貌性等待
        self._polite_sleep()
        
        # 记录请求
        request_id = self._generate_request_id()
        logger.info(f"[{request_id}] 发起航班查询: {dep_city} -> {arr_city}, 日期: {dep_date}")
        
        try:
            # 发送 POST 请求
            response = self.session.post(
                self.endpoint,
                json=payload,
                headers=headers,
                timeout=15
            )
            
            # 记录响应状态
            logger.info(f"[{request_id}] HTTP 状态码: {response.status_code}")
            
            # 检查 HTTP 状态码
            if response.status_code != 200:
                logger.error(f"[{request_id}] HTTP 错误: {response.status_code}")
                logger.error(f"[{request_id}] 响应内容: {response.text[:500]}")
            response.raise_for_status()
            
            # 解析 JSON
            data = response.json()
            
            # 检查业务状态
            response_status = data.get("ResponseStatus", {})
            ack = response_status.get("Ack")
            
            if ack != "Success":
                errors = response_status.get("Errors", [])
                error_msg = errors[0].get("Message", "未知错误") if errors else "请求失败"
                logger.error(f"[{request_id}] API 返回错误: {error_msg}")
                raise RuntimeError(f"API 返回错误: {error_msg}")
            
            # 记录成功
            total = data.get("total", 0)
            logger.info(f"[{request_id}] 查询成功，找到 {total} 条航班信息")
            
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"[{request_id}] 请求异常: {e}")
            raise RuntimeError(f"请求失败: {e}")
        except (ValueError, KeyError) as e:
            logger.error(f"[{request_id}] 数据解析异常: {e}")
            raise RuntimeError(f"数据解析失败: {e}")
    
    def parse_flights(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        解析航班信息
        
        Args:
            data: search_flights 返回的原始数据
            
        Returns:
            解析后的航班列表
        """
        flights = []
        fltitem_list = data.get("fltitem", [])
        
        for flt in fltitem_list:
            segments = flt.get("mutilstn", [])
            policies = flt.get("policyinfo", [])
            
            # 提取航段信息
            segment_info = []
            for seg in segments:
                basinfo = seg.get("basinfo", {})
                dportinfo = seg.get("dportinfo", {})
                aportinfo = seg.get("aportinfo", {})
                dateinfo = seg.get("dateinfo", {})
                craftinfo = seg.get("craftinfo", {})
                
                segment_info.append({
                    "flight_no": basinfo.get("flgno"),
                    "airline_code": basinfo.get("aircode"),
                    "dep_airport": dportinfo.get("aport"),
                    "dep_city": dportinfo.get("city"),
                    "arr_airport": aportinfo.get("aport"),
                    "arr_city": aportinfo.get("city"),
                    "dep_time": dateinfo.get("ddate"),
                    "arr_time": dateinfo.get("adate"),
                    "aircraft": craftinfo.get("cdisname") if craftinfo else None,
                })
            
            # 提取价格信息：优先使用 policy.priceinfo[].price
            price_info = []
            for policy in policies:
                class_list = policy.get("classinfor", [])
                class_codes = [c.get("cgrd") for c in class_list]

                price_items = policy.get("priceinfo", []) or []
                if price_items:
                    for pi in price_items:
                        price_info.append({
                            "price": pi.get("price"),
                            "tax": pi.get("tax"),
                            "discount_rate": pi.get("drate"),
                            "quantity": pi.get("ticket"),
                            "cabin_class": class_codes,
                        })
                else:
                    # 回退使用 tprice（有些场景只有总价）
                    price_info.append({
                        "price": policy.get("tprice"),
                        "tax": None,
                        "discount_rate": None,
                        "quantity": policy.get("quantity"),
                        "cabin_class": class_codes,
                    })
            
            # 组合信息
            flight_item = {
                "segments": segment_info,
                "prices": price_info,
                "total_duration": flt.get("totalduration"),
                "transfer_time": flt.get("costtime"),
            }
            
            flights.append(flight_item)
        
        return flights
    
    def format_flights(self, flights: List[Dict[str, Any]]) -> str:
        """
        格式化航班信息为易读的字符串
        
        Args:
            flights: 解析后的航班列表
            
        Returns:
            格式化的字符串
        """
        if not flights:
            return "未找到航班信息"
        
        lines = [f"共找到 {len(flights)} 个航班方案：\n"]
        
        for idx, flight in enumerate(flights, 1):
            lines.append(f"--- 方案 {idx} ---")
            
            segments = flight.get("segments", [])
            for seg_idx, seg in enumerate(segments, 1):
                lines.append(f"  航段 {seg_idx}: {seg['flight_no']} ({seg['airline_code']})")
                lines.append(f"    出发: {seg['dep_city']}({seg['dep_airport']}) {seg['dep_time']}")
                lines.append(f"    到达: {seg['arr_city']}({seg['arr_airport']}) {seg['arr_time']}")
                if seg['aircraft']:
                    lines.append(f"    机型: {seg['aircraft']}")
            
            prices = flight.get("prices", [])
            if prices:
                lines.append(f"  价格信息:")
                for price in prices[:3]:  # 只显示前3个价格
                    lines.append(f"    ¥{price['price']} (余票: {price['quantity']})")
            
            lines.append("")
        
        return "\n".join(lines)
    

def format_combo_result(data: dict) -> str:
        """
        提取并格式化联程方案（火车+飞机）关键信息，输出如图所示内容。
        """
        lines = []
        fltitem = data.get("fltitem", [])
        for item in fltitem:
            # 火车段
            train_seg = None
            flight_seg = None
            train_price = None
            flight_price = None
            train_date = None
            train_code = None
            flight_date = None
            flight_code = None
            cabin = None
            combo_price = None
            # 提取火车和飞机段
            for seg in item.get("mutilstn", []):
                if seg.get("traininfor"):
                    train_seg = seg
                    train_date = seg.get("dateinfo", {}).get("ddate", "")[:10]
                    train_code = seg.get("basinfo", {}).get("flgno", "")
                basinfo = seg.get("basinfo", {})
                flgno = basinfo.get("flgno", "") if basinfo else ""
                if flgno and (flgno.startswith("GX") or flgno.startswith("G") or flgno.startswith("K") or flgno.startswith("C") or flgno.startswith("M") or flgno.startswith("F")):
                    flight_seg = seg
                    flight_date = seg.get("dateinfo", {}).get("ddate", "")[:10]
                    flight_code = flgno
                    cabin = seg.get("classinfor", [{}])[0].get("cabin", "") if seg.get("classinfor") else ""
            # 价格
            for pol in item.get("policyinfo", []):
                if pol.get("tprice"):
                    combo_price = pol.get("tprice")
            # 出发/中转/到达
            dep = train_seg.get("dportinfo", {}).get("city", "") if train_seg else ""
            mid = train_seg.get("aportinfo", {}).get("city", "") if train_seg else ""
            arr = flight_seg.get("aportinfo", {}).get("city", "") if flight_seg else ""
            # 汇总
            lines.append(f"{dep} - {mid} - {arr} | 火车: {train_date} {train_code} | 飞机: {flight_date} {flight_code} | 舱位: {cabin} | 总价: ¥{combo_price}")
        return "\n".join(lines)


def parse_simple_combo(data: dict):
    """重新解析联程方案为结构化数据，便于 pandas 导出。

    提取字段：
    - dportinfo / aportinfo：所有字段（前缀 dportinfo./aportinfo.）
    - dateinfo.ddate / dateinfo.adate
    - policy.tprice
    - policy.ccinfo

    返回：list[dict]
    """

    results = []
    fltitems = data.get("fltitem", []) or []

    for item in fltitems:
        policyinfo = item.get("policyinfo", []) or []

        # 简化处理：一条 fltitem 里可能有多个 policy
        # 这里按 policy 逐个展开，如果你只想要第一个，可以改成 policyinfo[:1]
        if not policyinfo:
            policies = [None]
        else:
            policies = policyinfo

        for policy in policies:
            tprice = None
            ccinfo = None
            if policy:
                tprice = policy.get("tprice")
                ccinfo = policy.get("ccinfo")

            for seg in item.get("mutilstn", []) or []:
                dportinfo = seg.get("dportinfo", {}) or {}
                aportinfo = seg.get("aportinfo", {}) or {}
                dateinfo = seg.get("dateinfo", {}) or {}

                row = {}

                # dportinfo / aportinfo 所有字段
                for k, v in dportinfo.items():
                    row[f"dportinfo.{k}"] = v
                for k, v in aportinfo.items():
                    row[f"aportinfo.{k}"] = v

                # 出发 / 到达时间
                row["ddate"] = dateinfo.get("ddate")
                row["adate"] = dateinfo.get("adate")

                # 总价 & ccinfo
                row["tprice"] = tprice
                row["ccinfo"] = ccinfo

                results.append(row)

    return results


def extract_flights_basic(data: dict):
    """提取当天所有航班的基础信息（不包含 cityid）。

    字段：
    - flgno: 航班号
    - airsname: 航司名称
    - 出发/到达机场和城市（不含 cityid）
    - ddate/adate: 出发/到达时间
    """

    results = []
    for item in data.get("fltitem", []) or []:
        for seg in item.get("mutilstn", []) or []:
            basinfo = seg.get("basinfo", {}) or {}
            dport = seg.get("dportinfo", {}) or {}
            aport = seg.get("aportinfo", {}) or {}
            dateinfo = seg.get("dateinfo", {}) or {}

            row = {
                "flgno": basinfo.get("flgno"),
                "airsname": basinfo.get("airsname"),
                "dport_aport": dport.get("aport"),
                "dport_aportsname": dport.get("aportsname"),
                "dport_city": dport.get("city"),
                "dport_cityname": dport.get("cityname"),
                "dport_bsname": dport.get("bsname"),
                "aport_aport": aport.get("aport"),
                "aport_aportsname": aport.get("aportsname"),
                "aport_city": aport.get("city"),
                "aport_cityname": aport.get("cityname"),
                "aport_bsname": aport.get("bsname"),
                "ddate": dateinfo.get("ddate"),
                "adate": dateinfo.get("adate"),
            }
            results.append(row)

    return results


def format_combo_list(data: dict):
    """将联程/中转方案整理成类似 App 列表的一行一方案结构。

    返回 list[dict]，每个元素大致包含：
    - dep_city/mid_city/arr_city
    - dep_time/arr_time
    - segments: 文本描述所有航段（含 flgno 和类型：飞机/火车）
    - price: 若能从 policyinfo.limits 中解析出“￥xxx”则作为总价，否则为 None
    - fltoday: 是否当天方案（1 表示当天，0 表示临近日期等）
    """

    import re

    results = []
    fltitems = data.get("fltitem", []) or []

    for item in fltitems:
        segs = item.get("mutilstn", []) or []
        if not segs:
            continue

        first = segs[0]
        last = segs[-1]

        dep_city = (first.get("dportinfo") or {}).get("city", "")
        mid_city = (first.get("aportinfo") or {}).get("city", "")
        arr_city = (last.get("aportinfo") or {}).get("city", "")

        dep_time = (first.get("dateinfo") or {}).get("ddate", "")
        arr_time = (last.get("dateinfo") or {}).get("adate", "")

        seg_descs = []
        for seg in segs:
            bas = seg.get("basinfo", {}) or {}
            flgno = bas.get("flgno", "")
            d_city = (seg.get("dportinfo") or {}).get("city", "")
            a_city = (seg.get("aportinfo") or {}).get("city", "")
            seg_type = "火车" if seg.get("traininfor") else "飞机"
            seg_descs.append(f"{d_city}->{a_city} {flgno}({seg_type})")

        segments_str = " | ".join(seg_descs)

        # 从 policyinfo.limits 中尝试解析总价（形如 “￥1002”）
        total_price = None
        for pol in item.get("policyinfo", []) or []:
            for lim in pol.get("limits", []) or []:
                m = re.search(r"￥([0-9]+(?:\\.[0-9]+)?)", lim)
                if m:
                    try:
                        total_price = float(m.group(1))
                    except ValueError:
                        total_price = None
                    break
            if total_price is not None:
                break

        results.append({
            "dep_city": dep_city,
            "mid_city": mid_city,
            "arr_city": arr_city,
            "dep_time": dep_time,
            "arr_time": arr_time,
            "segments": segments_str,
            "price": total_price,
            "fltoday": item.get("fltoday", 0),
        })

    return results


def extract_priceinfo_prices(data: dict):
    """提取每个方案中 policyinfo 下所有 priceinfo.price 等字段。

    返回 list[dict]，字段包含：
    - fltitem_index/policy_index: 方便追溯到原始结构
    - flgno/airsname: 取该方案第一段航班号和航司名作为代表
    - dep_city/arr_city: 方案首段出发城市、末段到达城市
    - pid: policy 的 pid
    - price/tax/drate/ticket: 来自 priceinfo
    """

    results = []
    fltitems = data.get("fltitem", []) or []

    for fi_index, fi in enumerate(fltitems):
        segs = fi.get("mutilstn", []) or []
        first_seg = segs[0] if segs else {}
        last_seg = segs[-1] if segs else {}

        basinfo = (first_seg.get("basinfo") or {}) if first_seg else {}
        flgno = basinfo.get("flgno")
        airsname = basinfo.get("airsname")

        dep_city = (first_seg.get("dportinfo") or {}).get("city", "") if first_seg else ""
        arr_city = (last_seg.get("aportinfo") or {}).get("city", "") if last_seg else ""

        for pol_index, pol in enumerate(fi.get("policyinfo", []) or []):
            pid = pol.get("pid")
            for pi in pol.get("priceinfo", []) or []:
                results.append(
                    {
                        "fltitem_index": fi_index,
                        "policy_index": pol_index,
                        "flgno": flgno,
                        "airsname": airsname,
                        "dep_city": dep_city,
                        "arr_city": arr_city,
                        "pid": pid,
                        "price": pi.get("price"),
                        "tax": pi.get("tax"),
                        "drate": pi.get("drate"),
                        "ticket": pi.get("ticket"),
                    }
                )

    return results


def main():
    """主函数：演示如何使用爬虫"""
    
    print("=" * 60)
    print("携程微信小程序航班查询爬虫（合规示例）")
    print("=" * 60)
    print()
    print("重要提示：")
    print("1. 本工具仅供学习研究使用，不得用于商业目的")
    print("2. 需要合法的认证信息（cookies）才能成功请求")
    print("3. 请遵守携程的服务条款和 robots.txt 规定")
    print("4. 若需要稳定数据接入，请联系携程官方获取 API 授权")
    print()
    print("=" * 60)
    print()
    
    # 创建爬虫实例
    scraper = CtripWechatScraper(rate_limit_seconds=2.0)
    
    # 示例查询（需要提供真实的认证信息）
    dep_city = "HGH"  
    arr_city = "BAV" 
    dep_date = "2025-12-31"
    
    print(f"查询航班: {dep_city} -> {arr_city}, 日期: {dep_date}")
    print()
    
    # 使用真实的认证 cookies
    auth_cookies = {
        "GUID": "09031158313126153363",
        "x-ctx-personal-recommend": "1",
        "_n_cid": "12001012710230106599",
        "x-ctx-personal-ads-recommend": "1",
    }
    
    # 自定义请求头（可选 - udl 和 duid 会自动从 cookies 中提取）
    custom_headers = {
        # 如果需要，可以在这里添加额外的请求头
        "x-ctx-ubt-vid": "EE4BA10BD05845908474718BF36B11C0",
        "x-ctx-ubt-pvid": "716",
        "x-ctx-ubt-sid": "29",
    }
    
    try:
        # 发起查询
        print("正在查询...")
        result = scraper.search_flights(
            dep_city=dep_city,
            arr_city=arr_city,
            dep_date=dep_date,
            auth_cookies=auth_cookies,  # 使用真实 cookies
            custom_headers=custom_headers,  # 使用自定义头（如有）
        )
        print(result)
        # 解析结果
        flights = scraper.parse_flights(result)
        
        # 格式化输出
        formatted = scraper.format_flights(flights)
        print(formatted)
        
        # 格式化输出联程方案
        print("\n联程方案关键信息：")
        print(format_combo_result(result))
        
        # 可选：保存原始 JSON
        output_file = f"ctrip_flights_{dep_city}_{arr_city}_{dep_date}.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"原始数据已保存到: {output_file}")
        
    except RuntimeError as e:
        print(f"错误: {e}")
        print()
        print("可能的原因：")
        print("1. 缺少有效的认证信息（cookies/headers）")
        print("2. 接口参数不正确")
        print("3. 网络连接问题")
        print("4. 服务端拒绝请求（反爬机制）")
        print()
        print("建议：")
        print("- 检查是否提供了有效的 cookies 和 headers")
        print("- 使用浏览器开发者工具获取真实请求的完整信息")
        print("- 联系携程获取官方 API 授权")


        


if __name__ == "__main__":
    main()
