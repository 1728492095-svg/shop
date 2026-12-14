"""外部购物平台。要接入实时价格：用你自己的联盟账号密钥调用官方接口，
把查到的价格和链接传给 server.py 里的 upsert_offer() 即可。"""
from urllib.parse import quote, urlparse

PLATFORMS = {
    "taobao": {"name": "淘宝/天猫", "search": "https://s.taobao.com/search?q={}", "domains": ("taobao.com", "tmall.com", "tb.cn")},
    "jd":     {"name": "京东", "search": "https://search.jd.com/Search?enc=utf-8&keyword={}", "domains": ("jd.com", "3.cn")},
    "pdd":    {"name": "拼多多", "search": "https://mobile.yangkeduo.com/search_result.html?search_key={}", "domains": ("yangkeduo.com", "pinduoduo.com")},
    "xianyu": {"name": "闲鱼（二手）", "search": "https://www.goofish.com/search?q={}", "domains": ("goofish.com", "2.taobao.com")},
}
# 仅用于演示界面的虚构价格系数，不代表任何平台的真实价格
DEMO_FACTORS = {"taobao": (0.95, 1.08, 1.02), "jd": (1.05, 0.97, 1.12), "pdd": (0.92, 1.10, 0.99),
                "xianyu": (0.62, 0.70, 0.55)}


def search_url(key, product_name):
    return PLATFORMS[key]["search"].format(quote(product_name))


def valid_link(key, url):
    """只接受该平台自己域名下的 https 链接，防止录入钓鱼地址。"""
    parts = urlparse(url)
    host = parts.hostname or ""
    return (parts.scheme == "https" and "\\" not in url and "@" not in parts.netloc
            and any(host == d or host.endswith("." + d) for d in PLATFORMS[key]["domains"]))
