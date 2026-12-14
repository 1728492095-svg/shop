"""优选商城后台：只用 Python 标准库 + SQLite，运行 `python server.py` 即可。"""
import hashlib, hmac, json, os, re, secrets, sqlite3, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from platforms import DEMO_FACTORS, PLATFORMS, search_url, valid_link

BASE = Path(__file__).resolve().parent
DB = os.environ.get("SHOP_DB", str(BASE / "shop.db"))
SESSION_TTL = 7 * 86400

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
  salt TEXT NOT NULL, pwhash TEXT NOT NULL, is_admin INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
  price INTEGER NOT NULL, stock INTEGER NOT NULL, emoji TEXT NOT NULL, description TEXT NOT NULL,
  active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, total INTEGER NOT NULL,
  status TEXT NOT NULL, receiver TEXT NOT NULL, phone TEXT NOT NULL, address TEXT NOT NULL, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS order_items(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL,
  product_id INTEGER NOT NULL, name TEXT NOT NULL, price INTEGER NOT NULL, qty INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS offers(product_id INTEGER NOT NULL, platform TEXT NOT NULL, price INTEGER NOT NULL,
  url TEXT NOT NULL, demo INTEGER NOT NULL, updated REAL NOT NULL, PRIMARY KEY(product_id, platform));
"""

# 价格一律用“分”存储，避免小数误差
SEED = [
    ("无线蓝牙耳机", "数码", 19900, 50, "🎧", "主动降噪，续航 30 小时"),
    ("智能手表", "数码", 39900, 30, "⌚", "心率监测，运动记录"),
    ("机械键盘", "数码", 25900, 40, "⌨️", "热插拔轴体，三模连接"),
    ("纯棉 T 恤", "服饰", 5900, 200, "👕", "新疆长绒棉，宽松版型"),
    ("轻便跑步鞋", "服饰", 23900, 80, "👟", "透气网面，缓震中底"),
    ("保湿面霜", "美妆", 12900, 60, "🧴", "温和配方，敏感肌可用"),
    ("阳光玫瑰葡萄", "生鲜", 3990, 100, "🍇", "2 斤装，产地直发"),
    ("手冲咖啡豆", "食品", 6800, 70, "☕", "中度烘焙，250g"),
    ("每日坚果", "食品", 8900, 90, "🥜", "30 包独立装"),
    ("不粘炒锅", "家居", 15900, 35, "🍳", "燃气灶电磁炉通用"),
    ("护眼台灯", "家居", 9900, 45, "💡", "三档色温，无频闪"),
    ("儿童积木", "母婴", 11900, 25, "🧸", "大颗粒，适合 3 岁以上"),
    ("连帽卫衣", "服饰", 12900, 120, "🧥", "加绒保暖，男女同款"),
    ("直筒牛仔裤", "服饰", 14900, 100, "👖", "弹力面料，中腰直筒"),
    ("收腰连衣裙", "服饰", 16900, 60, "👗", "垂感面料，通勤百搭"),
]


def connect():
    con = sqlite3.connect(DB, timeout=10, isolation_level=None)
    con.row_factory = sqlite3.Row
    return con


def hash_pw(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()


def add_user(con, username, password, is_admin=0):
    salt = secrets.token_hex(16)
    return con.execute("INSERT INTO users(username,salt,pwhash,is_admin) VALUES(?,?,?,?)",
                       (username, salt, hash_pw(password, salt), is_admin)).lastrowid


def init_db():
    con = connect()
    con.executescript(SCHEMA)
    if not con.execute("SELECT 1 FROM products").fetchone():
        con.executemany("INSERT INTO products(name,category,price,stock,emoji,description) VALUES(?,?,?,?,?,?)", SEED)
        for p in con.execute("SELECT id,price FROM products").fetchall():
            for key, factors in DEMO_FACTORS.items():
                upsert_offer(con, p["id"], key, round(p["price"] * factors[p["id"] % 3]), "", demo=1)
    if not con.execute("SELECT 1 FROM users WHERE is_admin=1").fetchone():
        password = os.environ.get("ADMIN_PASSWORD") or secrets.token_urlsafe(9)
        add_user(con, "admin", password, 1)
        print(f"\n  已创建商家账号  用户名: admin  密码: {password}\n  （只显示这一次，请记下来）\n", flush=True)
    con.close()


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message, self.status = message, status


def text(body, key, label, maximum=200):
    value = body.get(key)
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
        raise ApiError(f"请正确填写{label}")
    return value.strip()


def integer(value, label, low=0, high=10**9):
    if type(value) is not int or not low <= value <= high:
        raise ApiError(f"{label}不正确")
    return value


def new_session(con, user_id):
    token = secrets.token_urlsafe(32)
    con.execute("DELETE FROM sessions WHERE expires<?", (time.time(),))
    con.execute("INSERT INTO sessions VALUES(?,?,?)", (token, user_id, time.time() + SESSION_TTL))
    user = con.execute("SELECT username,is_admin FROM users WHERE id=?", (user_id,)).fetchone()
    return {"token": token, **dict(user)}


# ---------- 账号 ----------
def register(con, user, body, **_):
    username = text(body, "username", "用户名", 20)
    password = body.get("password")
    if len(username) < 3 or not isinstance(password, str) or not 6 <= len(password) <= 64:
        raise ApiError("用户名至少 3 位，密码 6–64 位")
    try:
        return new_session(con, add_user(con, username, password))
    except sqlite3.IntegrityError:
        raise ApiError("用户名已被使用")


def login(con, user, body, **_):
    row = con.execute("SELECT * FROM users WHERE username=?", (str(body.get("username", "")),)).fetchone()
    password = str(body.get("password", ""))[:64]
    if not row or not hmac.compare_digest(row["pwhash"], hash_pw(password, row["salt"])):
        raise ApiError("用户名或密码错误", 401)
    return new_session(con, row["id"])


def logout(con, user, body, token, **_):
    con.execute("DELETE FROM sessions WHERE token=?", (token,))
    return {"ok": True}


# ---------- 商品 ----------
def list_products(con, user, body, query, **_):
    sql, args = "SELECT * FROM products WHERE active=1", []
    if query.get("category"):
        sql += " AND category=?"
        args.append(query["category"])
    if query.get("q"):
        sql += " AND (instr(lower(name),lower(?)) OR instr(lower(description),lower(?)))"
        args += [query["q"]] * 2
    order = {"price_asc": "price,id", "price_desc": "price DESC,id"}.get(query.get("sort"), "id")
    items = [dict(r) for r in con.execute(f"{sql} ORDER BY {order}", args)]
    cats = [r[0] for r in con.execute("SELECT DISTINCT category FROM products WHERE active=1 ORDER BY category")]
    return {"products": items, "categories": cats}


def admin_products(con, user, body, **_):
    return [dict(r) for r in con.execute("SELECT * FROM products ORDER BY id DESC")]


def save_product(con, user, body, args, **_):
    values = (text(body, "name", "商品名称", 60), text(body, "category", "分类", 20),
              integer(body.get("price"), "价格", 1), integer(body.get("stock"), "库存"),
              text(body, "emoji", "图标", 8), text(body, "description", "描述", 500),
              1 if body.get("active", True) else 0)
    if args:
        done = con.execute("UPDATE products SET name=?,category=?,price=?,stock=?,emoji=?,description=?,active=? "
                           "WHERE id=?", values + (int(args[0]),))
        if not done.rowcount:
            raise ApiError("商品不存在", 404)
        return {"id": int(args[0])}
    cur = con.execute("INSERT INTO products(name,category,price,stock,emoji,description,active) "
                      "VALUES(?,?,?,?,?,?,?)", values)
    return {"id": cur.lastrowid}


# ---------- 比价 ----------
def upsert_offer(con, product_id, platform, price, url, demo=0):
    con.execute("INSERT OR REPLACE INTO offers VALUES(?,?,?,?,?,?)", (product_id, platform, price, url, demo, time.time()))


def compare(con, user, body, args, **_):
    p = con.execute("SELECT * FROM products WHERE id=? AND active=1", (int(args[0]),)).fetchone()
    if not p:
        raise ApiError("商品不存在", 404)
    saved = {r["platform"]: r for r in con.execute("SELECT * FROM offers WHERE product_id=?", (p["id"],))}
    offers = [{"platform": "self", "name": "本店", "price": p["price"], "url": "", "demo": 0, "updated": None}]
    for key, info in PLATFORMS.items():
        row = saved.get(key)
        offers.append({"platform": key, "name": info["name"], "price": row["price"] if row else None,
                       "url": (row and row["url"]) or search_url(key, p["name"]),
                       "exact": bool(row and row["url"]), "demo": row["demo"] if row else 0,
                       "updated": row["updated"] if row else None})
    offers.sort(key=lambda o: (o["price"] is None, o["price"] or 0))
    return {"product": dict(p), "offers": offers}


def save_offer(con, user, body, **_):
    pid = integer(body.get("product_id"), "商品编号", 1)
    platform = body.get("platform")
    if platform not in PLATFORMS or not con.execute("SELECT 1 FROM products WHERE id=?", (pid,)).fetchone():
        raise ApiError("平台或商品不存在")
    price = integer(body.get("price"), "价格")
    url = str(body.get("url") or "").strip()[:500]
    if url and not valid_link(platform, url):
        raise ApiError("链接必须是该平台的 https 地址")
    if price == 0:  # 价格填 0 表示删除记录
        con.execute("DELETE FROM offers WHERE product_id=? AND platform=?", (pid, platform))
    else:
        upsert_offer(con, pid, platform, price, url)
    return {"ok": True}


# ---------- 订单 ----------
def create_order(con, user, body, **_):
    receiver = text(body, "receiver", "收货人", 30)
    phone = text(body, "phone", "手机号", 20)
    address = text(body, "address", "收货地址", 200)
    if not re.fullmatch(r"1\d{10}", phone):
        raise ApiError("请填写 11 位手机号")
    items = body.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= 50:
        raise ApiError("购物车是空的")
    wanted = {}
    for item in items:
        if not isinstance(item, dict):
            raise ApiError("商品数据不正确")
        pid = integer(item.get("id"), "商品编号", 1)
        wanted[pid] = wanted.get(pid, 0) + integer(item.get("qty"), "数量", 1, 999)

    # 价格和库存以数据库为准；IMMEDIATE 事务防止并发超卖
    con.execute("BEGIN IMMEDIATE")
    total, lines = 0, []
    for pid, qty in wanted.items():
        p = con.execute("SELECT * FROM products WHERE id=? AND active=1", (pid,)).fetchone()
        if not p:
            raise ApiError("有商品已下架，请移出购物车")
        if p["stock"] < qty:
            raise ApiError(f"“{p['name']}”库存不足，仅剩 {p['stock']} 件")
        con.execute("UPDATE products SET stock=stock-? WHERE id=?", (qty, pid))
        total += p["price"] * qty
        lines.append((pid, p["name"], p["price"], qty))
    oid = con.execute("INSERT INTO orders(user_id,total,status,receiver,phone,address,created) VALUES(?,?,?,?,?,?,?)",
                      (user["id"], total, "待付款", receiver, phone, address, time.time())).lastrowid
    con.executemany("INSERT INTO order_items(order_id,product_id,name,price,qty) VALUES(?,?,?,?,?)",
                    [(oid, *line) for line in lines])
    con.execute("COMMIT")
    return {"id": oid, "total": total}


def with_items(con, rows):
    result = []
    for row in rows:
        order = dict(row)
        order["items"] = [dict(i) for i in con.execute("SELECT * FROM order_items WHERE order_id=?", (row["id"],))]
        result.append(order)
    return result


def my_orders(con, user, body, **_):
    return with_items(con, con.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall())


def admin_orders(con, user, body, **_):
    return with_items(con, con.execute("SELECT o.*,u.username FROM orders o JOIN users u ON u.id=o.user_id "
                                       "ORDER BY o.id DESC").fetchall())


def change_status(con, order_id, allowed_from, new_status, user_id=None):
    con.execute("BEGIN IMMEDIATE")
    order = con.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if not order or (user_id is not None and order["user_id"] != user_id):
        raise ApiError("订单不存在", 404)
    if order["status"] not in allowed_from:
        raise ApiError(f"当前状态为“{order['status']}”，不能执行此操作")
    con.execute("UPDATE orders SET status=? WHERE id=?", (new_status, order_id))
    if new_status == "已取消":
        for i in con.execute("SELECT product_id,qty FROM order_items WHERE order_id=?", (order_id,)).fetchall():
            con.execute("UPDATE products SET stock=stock+? WHERE id=?", (i["qty"], i["product_id"]))
    con.execute("COMMIT")
    return {"status": new_status}


def order_action(con, user, body, args, **_):
    allowed, new = {"pay": (["待付款"], "待发货"),  # 模拟支付：接入微信/支付宝时改这里
                    "cancel": (["待付款"], "已取消"),
                    "receive": (["待收货"], "已完成")}[args[1]]
    return change_status(con, int(args[0]), allowed, new, user["id"])


def ship(con, user, body, args, **_):
    return change_status(con, int(args[0]), ["待发货"], "待收货")


# (方法, 路径, 处理函数, 权限: None=游客 / user=登录 / admin=商家)
ROUTES = [
    ("POST", r"/api/register", register, None),
    ("POST", r"/api/login", login, None),
    ("POST", r"/api/logout", logout, "user"),
    ("GET", r"/api/products", list_products, None),
    ("GET", r"/api/products/(\d{1,12})/offers", compare, None),
    ("POST", r"/api/admin/offers", save_offer, "admin"),
    ("POST", r"/api/orders", create_order, "user"),
    ("GET", r"/api/orders", my_orders, "user"),
    ("POST", r"/api/orders/(\d{1,12})/(pay|cancel|receive)", order_action, "user"),
    ("GET", r"/api/admin/products", admin_products, "admin"),
    ("POST", r"/api/admin/products", save_product, "admin"),
    ("PUT", r"/api/admin/products/(\d{1,12})", save_product, "admin"),
    ("GET", r"/api/admin/orders", admin_orders, "admin"),
    ("POST", r"/api/admin/orders/(\d{1,12})/ship", ship, "admin"),
]
PAGES = {"/": "index.html", "/admin": "admin.html", "/common.js": "common.js", "/style.css": "style.css"}
TYPES = {"html": "text/html", "js": "text/javascript", "css": "text/css"}


class Handler(BaseHTTPRequestHandler):
    timeout = 30  # 防止慢连接长期占用线程
    def send(self, status, data, ctype="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def handle_api(self, method):
        url = urlparse(self.path)
        if method == "GET" and url.path in PAGES:
            name = PAGES[url.path]
            return self.send(200, (BASE / "static" / name).read_bytes(), TYPES[name.rsplit(".", 1)[1]])
        con = None
        try:
            for m, pattern, func, role in ROUTES:
                match = re.fullmatch(pattern, url.path)
                if m == method and match:
                    break
            else:
                raise ApiError("接口不存在", 404)
            body = {}
            if method != "GET":
                length = int(self.headers.get("Content-Length") or 0)
                if not 0 <= length <= 65536:
                    raise ApiError("请求过大", 413)
                body = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(body, dict):
                    raise ApiError("请求格式错误")
            con = connect()
            token = (self.headers.get("Authorization") or "").removeprefix("Bearer ")
            user = con.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id "
                               "WHERE s.token=? AND s.expires>?", (token, time.time())).fetchone()
            if role and not user:
                raise ApiError("请先登录", 401)
            if role == "admin" and not user["is_admin"]:
                raise ApiError("没有商家权限", 403)
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            result, status = func(con, user, body, args=match.groups(), query=query, token=token), 200
        except ApiError as e:
            result, status = {"error": e.message}, e.status
        except ValueError:
            result, status = {"error": "请求格式错误"}, 400
        except Exception:
            self.log_error("%s", __import__("traceback").format_exc())
            result, status = {"error": "服务器错误"}, 500
        finally:
            if con:
                con.close()  # 未提交的事务在此自动回滚
        self.send(status, json.dumps(result, ensure_ascii=False).encode())

    def do_GET(self): self.handle_api("GET")
    def do_POST(self): self.handle_api("POST")
    def do_PUT(self): self.handle_api("PUT")


if __name__ == "__main__":
    init_db()
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8000"))
    print(f"商城:     http://localhost:{port}\n商家后台: http://localhost:{port}/admin", flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()
