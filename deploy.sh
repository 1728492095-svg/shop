#!/bin/bash
# 在 Ubuntu 22.04 / 24.04 服务器上一键部署Jack Shop。用法：sudo bash deploy.sh
# 重复运行即为更新代码，数据库会保留。
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "请用 sudo bash deploy.sh 运行"; exit 1; }
SRC="$(cd "$(dirname "$0")" && pwd)"
command -v python3 >/dev/null || { apt-get update && apt-get install -y python3; }

id shop >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin shop
install -d /opt/shop /opt/shop/static
install -d -o shop -g shop -m 700 /var/lib/shop
install -m 644 "$SRC"/server.py "$SRC"/platforms.py /opt/shop/
install -m 644 "$SRC"/static/* /opt/shop/static/

# 初始化数据库；第一次会打印商家账号密码
(cd /opt/shop && runuser -u shop -- env SHOP_DB=/var/lib/shop/shop.db python3 -B -c "import server; server.init_db()")

cat > /etc/systemd/system/shop.service <<'UNIT'
[Unit]
Description=Youxuan Shop
After=network.target

[Service]
User=shop
WorkingDirectory=/opt/shop
Environment=HOST=0.0.0.0 PORT=8000 SHOP_DB=/var/lib/shop/shop.db PYTHONDONTWRITEBYTECODE=1
ExecStart=/usr/bin/python3 server.py
Restart=always

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --quiet shop
systemctl restart shop
sleep 2
systemctl is-active --quiet shop || { journalctl -u shop -n 20 --no-pager; exit 1; }
echo "部署完成。请在云控制台放行 TCP 8000 端口，然后访问 http://服务器公网IP:8000"
