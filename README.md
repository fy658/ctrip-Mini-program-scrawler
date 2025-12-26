# Ctrip Flight Scraper (合规模板)

本仓库包含合规模板，用于演示如何以审计、可控的方式访问携程对外可见的航班查询接口或网页。

重要说明
- 本项目不包含也不支持任何绕过携程移动 App 或服务端安全保护（如 SSL pinning、反爬检测、指纹绕过等）的技术。请勿要求或实施此类操作。
- 若需稳定数据，请联系携程官方或使用官方合作渠道/开放平台。

文件说明
- `ctrip_scraper.py`：Android App 版本的 REST 请求模板与 JSON 解析示例
- `ctrip_wechat_scraper.py`：微信小程序版本的航班查询爬虫示例（本次新增）
- `requirments.txt`：Python 依赖列表（包含 requests/beautifulsoup4）
- `ctrip.md`：Android App 接口样例与返回示例（仅供调研参考）
- `ctrip_wechat.md`：微信小程序接口样例与返回示例（仅供调研参考）
- `ctrip_android_ssl.js`：Frida 脚本示例（仅供研究；不要用于非法绕过）

运行（Windows PowerShell）

### Android App 版本
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirments.txt
python ctrip_scraper.py
```

### 微信小程序版本
```powershell
# 使用同样的虚拟环境
.\.venv\Scripts\Activate.ps1
python ctrip_wechat_scraper.py
```

使用说明

**重要提示：**
1. 两个版本都需要提供有效的认证信息（cookies、headers）才能成功请求
2. 请勿尝试伪造或窃取他人的认证凭证
3. 本工具仅用于技术学习和研究，不得用于商业目的或违反携程服务条款

**微信小程序版本特点：**
- 模拟微信小程序的请求头结构
- 需要提供真实的 `GUID`、`DUID`、`udl` 等 cookie 值
- 需要提供 `x-wx-openid` 等微信特定的认证头
- 包含礼貌性的请求间隔和完整的日志记录

**如何获取认证信息：**
1. 在微信中打开携程小程序
2. 使用微信开发者工具或抓包工具（如 Fiddler、Charles）
3. 查看网络请求，找到 `flightListSearchForH5` 接口
4. 复制请求头中的 cookies 和自定义 headers
5. 修改 `ctrip_wechat_scraper.py` 中的 `auth_cookies` 和 `custom_headers`

下一步建议
- 若需要合法接入高质量数据：联系携程商务/技术支持申请 API 权限。
- 如果只是做简单的数据抓取：优先抓取公开网页（遵守 robots.txt、降低请求速率、缓存结果）。
- 微信小程序版本的认证凭证通常有时效性，过期后需要重新获取。
