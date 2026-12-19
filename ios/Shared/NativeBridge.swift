import UIKit
import WebKit
import UserNotifications

/// Calls from the Swansetu web app to iOS, exposed only inside this app as `window.SwansetuNative`:
///   remind({id, at, title, body, route})  local notification at `at` (ms since 1970), replaces one with the same id
///   cancel(id)                            removes a scheduled reminder
///   share({title, text, url})             iOS share sheet (also backs navigator.share when the page lacks it)
///   haptic('success' | 'warning' | 'error' | 'light')
/// Messages are accepted only from the main frame of the Swansetu site.
final class NativeBridge: NSObject, WKScriptMessageHandler {
    static let name = "swansetu"

    static let script = WKUserScript(source: """
    (function () {
      if (window.SwansetuNative) return;
      var post = function (m) { try { window.webkit.messageHandlers.swansetu.postMessage(m); } catch (e) {} };
      window.SwansetuNative = {
        platform: 'ios',
        remind: function (o) { o = o || {}; post({ t: 'remind', id: String(o.id || ''), at: Number(o.at || 0),
          title: String(o.title || ''), body: String(o.body || ''), route: String(o.route || '') }); },
        cancel: function (id) { post({ t: 'cancel', id: String(id || '') }); },
        share: function (o) { o = o || {}; post({ t: 'share', title: String(o.title || ''), text: String(o.text || ''),
          url: String(o.url || '') }); },
        haptic: function (k) { post({ t: 'haptic', k: String(k || 'success') }); },
        setLock: function (min) { post({ t: 'lock', minutes: Number(min || 0) }); },
        active: function () { post({ t: 'active' }); }
      };
      if (!navigator.share) {
        try { navigator.share = function (d) { window.SwansetuNative.share(d); return Promise.resolve(); }; } catch (e) {}
      }
    })();
    """, injectionTime: .atDocumentStart, forMainFrameOnly: true)

    private let siteHost: String
    weak var host: UIViewController?

    init(siteHost: String) {
        self.siteHost = siteHost
        super.init()
    }

    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame,
              WebViewController.bare(message.frameInfo.securityOrigin.host) == siteHost,
              let m = message.body as? [String: Any], let t = m["t"] as? String else { return }
        switch t {
        case "remind": remind(m)
        case "cancel":
            if let id = m["id"] as? String, !id.isEmpty {
                UNUserNotificationCenter.current().removePendingNotificationRequests(withIdentifiers: [id])
            }
        case "share": share(m)
        case "haptic": Self.haptic(m["k"] as? String)
        case "lock": AppLock.shared.setPolicy(minutes: (m["minutes"] as? NSNumber)?.intValue ?? 0)
        case "active": AppLock.shared.noteActive()
        default: break
        }
    }

    // MARK: reminders

    private func remind(_ m: [String: Any]) {
        guard let id = m["id"] as? String, !id.isEmpty,
              let at = (m["at"] as? NSNumber)?.doubleValue, let title = m["title"] as? String, !title.isEmpty
        else { return }
        let when = Date(timeIntervalSince1970: at / 1000)
        let wait = when.timeIntervalSinceNow
        guard wait > 30 else { return }

        let content = UNMutableNotificationContent()
        content.title = title
        content.body = (m["body"] as? String) ?? ""
        content.sound = .default
        if let route = m["route"] as? String, WebViewController.isRoute(route) { content.userInfo = ["route": route] }
        let request = UNNotificationRequest(identifier: id, content: content,
                                            trigger: UNTimeIntervalNotificationTrigger(timeInterval: wait, repeats: false))

        let center = UNUserNotificationCenter.current()
        center.getNotificationSettings { s in
            switch s.authorizationStatus {
            case .notDetermined:
                // first booking: iOS asks once, in context
                center.requestAuthorization(options: [.alert, .sound, .badge]) { ok, _ in if ok { center.add(request) } }
            case .authorized, .provisional, .ephemeral:
                center.add(request)
            default:
                break
            }
        }
    }

    // MARK: share and haptics

    private func share(_ m: [String: Any]) {
        var items: [Any] = []
        let text = (m["text"] as? String) ?? ""
        let title = (m["title"] as? String) ?? ""
        if !text.isEmpty { items.append(text) } else if !title.isEmpty { items.append(title) }
        if let s = m["url"] as? String, let url = URL(string: s), url.scheme == "https" { items.append(url) }
        guard !items.isEmpty, let host else { return }
        let sheet = UIActivityViewController(activityItems: items, applicationActivities: nil)
        sheet.popoverPresentationController?.sourceView = host.view
        sheet.popoverPresentationController?.sourceRect = CGRect(x: host.view.bounds.midX, y: host.view.bounds.maxY - 40,
                                                                 width: 1, height: 1)
        var top = host
        while let p = top.presentedViewController { top = p }
        top.present(sheet, animated: true)
    }

    static func haptic(_ kind: String?) {
        switch kind {
        case "warning": UINotificationFeedbackGenerator().notificationOccurred(.warning)
        case "error": UINotificationFeedbackGenerator().notificationOccurred(.error)
        case "light": UIImpactFeedbackGenerator(style: .light).impactOccurred()
        default: UINotificationFeedbackGenerator().notificationOccurred(.success)
        }
    }
}
