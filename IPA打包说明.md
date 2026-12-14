# 生成 iPhone 安装包（ipa）

这个 App 是一个外壳，打开的是你的商城服务器。**服务器必须一直运行**，手机要能访问到它。

1. 准备服务器地址。
   - 测试：电脑上设置环境变量 HOST=0.0.0.0 后运行 `python server.py`，
     地址填 `http://电脑的局域网IP:8000`，手机和电脑连同一个 Wi-Fi。
   - 正式使用：部署到有 HTTPS 域名的服务器。
2. 在 GitHub 新建一个私有仓库，把 shop 文件夹**里面的内容**上传到仓库根目录
   （确认包含隐藏的 .github 文件夹；不要上传 shop.db）。
3. 仓库页面 → Actions → Build IPA → Run workflow，填服务器地址。
4. 完成后在该次运行页面下载 Shop-ipa，解压得到 Shop-unsigned.ipa。
5. 这个包没有签名，不能直接安装。可以用 Sideloadly 或 AltStore 配合你的 Apple ID 签名安装。
   免费 Apple ID 签名 7 天后过期。要长期使用或上架 App Store，需要付费的苹果开发者账号。

注意：只套网页的 App 上架审核时常被拒；卖实物商品可以用微信、支付宝收款。
GitHub 私有仓库使用 macOS 打包会消耗免费额度，且计费倍率较高。

## 不想打包的替代办法
iPhone 用 Safari 打开商城地址 → 分享 → 添加到主屏幕，就能像 App 一样从桌面打开。
