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
        let web = WKWebView()
        web.uiDelegate = context.coordinator
        if let file = Bundle.main.url(forResource: "offline", withExtension: "html"),
           let html = try? String(contentsOf: file, encoding: .utf8) {
            // 固定的 baseURL 让购物车和订单能持续保存
            web.loadHTMLString(html, baseURL: URL(string: "https://jackshop.local/"))
        }
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKUIDelegate {
        // 淘宝、京东等外部链接交给系统浏览器打开
        func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                     for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
            if let url = action.request.url, url.scheme == "https" { UIApplication.shared.open(url) }
            return nil
        }
    }
}
