import SwiftUI
import WebKit

@main
struct ShopApp: App {
    var body: some Scene {
        WindowGroup { ShopView() }
    }
}

struct ShopView: UIViewRepresentable {
    func makeCoordinator() -> Coordinator { Coordinator() }

    func makeUIView(context: Context) -> WKWebView {
        let web = WKWebView()
        web.uiDelegate = context.coordinator
        web.navigationDelegate = context.coordinator
        context.coordinator.load(web)
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKUIDelegate, WKNavigationDelegate {
        func load(_ web: WKWebView) {
            let address = Bundle.main.object(forInfoDictionaryKey: "ServerURL") as? String ?? ""
            if let url = URL(string: address) { web.load(URLRequest(url: url)) }
        }

        // 淘宝、京东等外部链接交给系统浏览器打开
        func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                     for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
            if let url = action.request.url, url.scheme == "https" { UIApplication.shared.open(url) }
            return nil
        }

        func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
            webView.loadHTMLString("""
            <meta name="viewport" content="width=device-width,initial-scale=1">
            <body style="font-family:-apple-system;text-align:center;padding-top:40vh">
            连接不到商城服务器<br><br>请确认服务器已启动，然后重新打开应用。</body>
            """, baseURL: nil)
        }
    }
}
