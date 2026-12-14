import SwiftUI
import WebKit

@main
struct ShopApp: App {
    var body: some Scene {
        WindowGroup { ShopView() }
    }
}

// 单机版：直接显示打包在应用里的页面，不需要服务器
struct ShopView: UIViewRepresentable {
    func makeCoordinator() -> Coordinator { Coordinator() }

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.userContentController.add(context.coordinator, name: "jump")
        let web = WKWebView(frame: .zero, configuration: config)
        web.uiDelegate = context.coordinator
        if let file = Bundle.main.url(forResource: "offline", withExtension: "html"),
           let html = try? String(contentsOf: file, encoding: .utf8) {
            // 固定的 baseURL 让购物车和订单能持续保存
            web.loadHTMLString(html, baseURL: URL(string: "https://jackshop.local/"))
        }
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKUIDelegate, WKScriptMessageHandler {
        // 先打开对应的购物 App；没安装就打开它的网页
        func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
            guard let body = message.body as? [String: String],
                  let app = body["app"].flatMap({ URL(string: $0) }),
                  let web = body["web"].flatMap({ URL(string: $0) }),
                  let scheme = app.scheme, ["taobao", "openjd", "pinduoduo", "fleamarket"].contains(scheme),
                  web.scheme == "https" else { return }
            UIPasteboard.general.string = body["keyword"]
            UIApplication.shared.open(app, options: [:]) { opened in
                if !opened { UIApplication.shared.open(web) }
            }
        }

        // 淘宝、京东等外部链接交给系统浏览器打开
        func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                     for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
            if let url = action.request.url, url.scheme == "https" { UIApplication.shared.open(url) }
            return nil
        }
    }
}
