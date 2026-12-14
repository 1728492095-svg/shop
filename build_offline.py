"""把网页和示例数据合成单个文件，打进 iOS 单机版。改了 static/ 后重新运行。"""
import json
from pathlib import Path

from platforms import DEMO_FACTORS, PLATFORMS, search_url
from server import SEED

base = Path(__file__).resolve().parent
read = lambda name: (base / name).read_text(encoding="utf-8")

products = []
for pid, (name, category, price, stock, emoji, description) in enumerate(SEED, 1):
    offers = [{"platform": "self", "name": "本店", "price": price, "url": "", "demo": 0, "updated": None}]
    offers += [{"platform": key, "name": info["name"], "price": round(price * DEMO_FACTORS[key][pid % 3]),
                "url": search_url(key, name), "exact": False, "demo": 1, "updated": None}
               for key, info in PLATFORMS.items()]
    offers.sort(key=lambda o: o["price"])
    products.append(dict(id=pid, name=name, category=category, price=price, stock=stock,
                         emoji=emoji, description=description, offers=offers))

data = "const DATA = " + json.dumps({"products": products}, ensure_ascii=False) + ";\n"
html = read("static/index.html")
for old, new in [
    ('<link rel="stylesheet" href="/style.css">', f"<style>\n{read('static/style.css')}</style>"),
    ('<script src="/common.js"></script>',
     f"<script>\n{read('static/common.js')}</script>\n<script>\n{data}{read('offline.js')}</script>"),
    ("<main>", '<main>\n  <p class="muted">单机演示版：支付为模拟，订单只保存在本机。</p>'),
]:
    assert html.count(old) == 1, old
    html = html.replace(old, new)
(base / "ios/Sources/offline.html").write_text(html, encoding="utf-8")
