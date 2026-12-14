# iPhone 安装包（单机版）

单机版不需要服务器：商品和价格是内置示例数据，付款时跳转到淘宝、京东、拼多多或闲鱼，本应用不收款、不记录订单。

1. 改了网页或示例商品后运行 `python build_offline.py`，提交并推送，会自动打包。
2. 在仓库的 Releases 页面下载 Shop-unsigned.ipa。
3. 用 Sideloadly 或 AltStore 配合 Apple ID 签名安装。免费账号 7 天后过期。

服务器版（server.py、deploy.sh）保留在仓库里，当前安装包不连接它。
