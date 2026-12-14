# 生成 iPhone 安装包（ipa）

这个 App 是一个外壳，打开的是你的商城服务器。**服务器必须一直运行**，手机要能访问到它。

1. 修改 ios 目录并推送后会自动打包；也可在仓库 Actions → Build IPA → Run workflow 手动运行。
2. 完成后在该次运行页面下方下载 Shop-ipa，解压得到 Shop-unsigned.ipa。
3. 首次打开 App 时填服务器地址。测试时在电脑上设置环境变量 HOST=0.0.0.0 后运行
   `python server.py`，手机连同一个 Wi-Fi，填 `http://电脑的局域网IP:8000`。
4. 正式使用请部署到有 HTTPS 域名的服务器。

这个包没有签名，不能直接安装。可以用 Sideloadly 或 AltStore 配合你的 Apple ID 签名安装。
   免费 Apple ID 签名 7 天后过期。要长期使用或上架 App Store，需要付费的苹果开发者账号。

注意：只套网页的 App 上架审核时常被拒；卖实物商品可以用微信、支付宝收款。

## 不想打包的替代办法
iPhone 用 Safari 打开商城地址 → 分享 → 添加到主屏幕，就能像 App 一样从桌面打开。
