import UIKit
import WebKit

final class WebViewController: UIViewController, WKNavigationDelegate, WKUIDelegate {
    private var web: WKWebView!
    private let spinner = UIActivityIndicatorView(style: .large)
    private let brand = UIColor(named: "Brand") ?? UIColor(red: 0.055, green: 0.369, blue: 0.435, alpha: 1)
    private var bridge: NativeBridge!
    private var pendingRoute: String?

    /// Full URL the app opens, from Info.plist ("$(APP_BASE)/app?app=patient").
    private lazy var startURL: URL = {
        let s = (Bundle.main.object(forInfoDictionaryKey: "AppURL") as? String) ?? ""
        return URL(string: s) ?? URL(string: "https://swansetu.com/app?app=all")!
    }()

    private var siteHost: String { Self.bare(startURL.host) }

    static func bare(_ h: String?) -> String {
        let h = (h ?? "").lowercased()
        return h.hasPrefix("www.") ? String(h.dropFirst(4)) : h
    }

    override var preferredStatusBarStyle: UIStatusBarStyle { .lightContent }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = brand

        let config = WKWebViewConfiguration()
        config.allowsInlineMediaPlayback = true            // camera preview for QR scanning
        config.mediaTypesRequiringUserActionForPlayback = []
        config.websiteDataStore = .default()               // keeps the login between launches
        config.applicationNameForUserAgent = "SwansetuApp/3.0 iOS calls/1"
        bridge = NativeBridge(siteHost: siteHost)
        bridge.host = self
        config.userContentController.addUserScript(NativeBridge.script)
        config.userContentController.add(bridge, name: NativeBridge.name)

        web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = self
        web.uiDelegate = self
        web.allowsBackForwardNavigationGestures = true
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.backgroundColor = .white
        web.isOpaque = false
        web.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(web)
        NSLayoutConstraint.activate([
            web.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            web.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            web.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            web.trailingAnchor.constraint(equalTo: view.trailingAnchor),
        ])

        let refresh = UIRefreshControl()
        refresh.addTarget(self, action: #selector(reload(_:)), for: .valueChanged)
        web.scrollView.refreshControl = refresh

        spinner.color = .white
        spinner.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(spinner)
        NSLayoutConstraint.activate([
            spinner.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            spinner.centerYAnchor.constraint(equalTo: view.centerYAnchor),
        ])
        spinner.startAnimating()
        web.load(URLRequest(url: url(for: pendingRoute)))
        pendingRoute = nil
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        WelcomeViewController.presentIfNeeded(from: self)
    }

    // MARK: routes (quick actions and reminder taps)

    /// Only in-app hash routes such as "#/p/book" or "#/p/b/42".
    static func isRoute(_ r: String) -> Bool {
        r.range(of: "^#/[A-Za-z0-9/_-]*$", options: .regularExpression) != nil
    }

    private func url(for route: String?) -> URL {
        guard let route, Self.isRoute(route),
              var c = URLComponents(url: startURL, resolvingAgainstBaseURL: false) else { return startURL }
        c.fragment = String(route.dropFirst())
        return c.url ?? startURL
    }

    /// Opens a screen of the web app; before the web view exists, the route is kept for the first load.
    func open(route: String) {
        guard Self.isRoute(route) else { return }
        guard isViewLoaded, let web else { pendingRoute = route; return }
        if !web.isLoading, let u = web.url, Self.bare(u.host) == siteHost, u.path == startURL.path {
            web.evaluateJavaScript("location.hash = '\(route)';", completionHandler: nil)
        } else {
            web.load(URLRequest(url: url(for: route)))
        }
    }

    @objc private func reload(_ sender: UIRefreshControl) {
        NativeBridge.haptic("light")
        if web.url == nil || web.url?.scheme == "about" {
            web.load(URLRequest(url: startURL))
        } else {
            web.reload()
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) { sender.endRefreshing() }
    }

    // MARK: navigation

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { return decisionHandler(.allow) }
        let scheme = (url.scheme ?? "").lowercased()
        if scheme == "about" || scheme == "blob" || scheme == "data" {
            return decisionHandler(.allow)
        }
        if (scheme == "https" || scheme == "http") && Self.bare(url.host) == siteHost {
            return decisionHandler(.allow)
        }
        // payment gateway pages load inside the app's own frames
        if action.targetFrame != nil && !(action.targetFrame!.isMainFrame) {
            return decisionHandler(.allow)
        }
        // tel:, mailto:, upi:, maps and any other site open in the right app
        UIApplication.shared.open(url, options: [:], completionHandler: nil)
        decisionHandler(.cancel)
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        spinner.stopAnimating()
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        showOffline(error)
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        if (error as NSError).code != NSURLErrorCancelled { showOffline(error) }
    }

    private func showOffline(_ error: Error) {
        spinner.stopAnimating()
        if (error as NSError).code == NSURLErrorCancelled { return }
        let html = """
        <html><head><meta name='viewport' content='width=device-width,initial-scale=1'></head>
        <body style='font-family:-apple-system,sans-serif;padding:40px 24px;color:#10262B;text-align:center'>
        <h2>No internet connection</h2><p style='color:#5B6F74'>Check your mobile data or Wi-Fi, then pull down to try again.</p>
        <p><a href='\(startURL.absoluteString)' style='display:inline-block;margin-top:12px;padding:12px 22px;
        background:#0E5E6F;color:#fff;border-radius:10px;text-decoration:none;font-weight:700'>Try again</a></p></body></html>
        """
        web.loadHTMLString(html, baseURL: startURL)
    }

    // MARK: windows, dialogs and permissions

    /// Links with target="_blank" (reports, receipts, tracking): same site opens in place, others in Safari.
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = action.request.url {
            if Self.bare(url.host) == siteHost { webView.load(URLRequest(url: url)) }
            else { UIApplication.shared.open(url) }
        }
        return nil
    }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let a = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        a.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
        present(a, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let a = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        a.addAction(UIAlertAction(title: "Cancel", style: .cancel) { _ in completionHandler(false) })
        a.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(true) })
        present(a, animated: true)
    }

    /// Camera (QR scanning) and microphone (in-app calls) on our own pages only; iOS still asks the person once
    /// (NSCameraUsageDescription, NSMicrophoneUsageDescription).
    @available(iOS 15.0, *)
    func webView(_ webView: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin,
                 initiatedByFrame frame: WKFrameInfo, type: WKMediaCaptureType,
                 decisionHandler: @escaping (WKPermissionDecision) -> Void) {
        decisionHandler(Self.bare(origin.host) == siteHost ? .grant : .deny)
    }
}
