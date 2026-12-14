import SwiftUI
import WebKit

@main
struct ShopApp: App {
    var body: some Scene {
        WindowGroup { RootView() }
    }
}

struct RootView: View {
    // 打包时可预填地址；没填就在首次打开时输入
    @AppStorage("serverURL") private var saved = Bundle.main.object(forInfoDictionaryKey: "ServerURL") as? String ?? ""
    @State private var input = ""
    @State private var failed = false

    var body: some View {
        if let url = URL(string: saved), url.host != nil, !failed {
            ShopView(url: url) { failed = true }
        } else {
            VStack(spacing: 16) {
                Text("连接商城服务器").font(.title2)
                if failed { Text("连接失败，请检查地址和服务器").foregroundColor(.red) }
                TextField("例如 http://192.168.1.10:8000", text: $input)
                    .textFieldStyle(.roundedBorder)
                    .keyboardType(.URL)
                    .autocapitalization(.none)
                    .disableAutocorrection(true)
                Button("连接") {
                    saved = input.trimmingCharacters(in: .whitespacesAndNewlines)
                    failed = false
                }
            }
            .padding(32)
            .onAppear { input = saved }
        }
    }
}

struct ShopView: UIViewRepresentable {
    let url: URL
    let onFail: () -> Void

    func makeCoordinator() -> Coordinator { Coordinator(onFail: onFail) }

    func makeUIView(context: Context) -> WKWebView {
        let web = WKWebView()
        web.uiDelegate = context.coordinator
        web.navigationDelegate = context.coordinator
        web.load(URLRequest(url: url))
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKUIDelegate, WKNavigationDelegate {
        let onFail: () -> Void
        init(onFail: @escaping () -> Void) { self.onFail = onFail }

        // 淘宝、京东等外部链接交给系统浏览器打开
        func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                     for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
            if let url = action.request.url, url.scheme == "https" { UIApplication.shared.open(url) }
            return nil
        }

        func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
            onFail()
        }
    }
}
