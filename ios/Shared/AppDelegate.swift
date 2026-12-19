import UIKit
import UserNotifications

/// Swansetu for iPhone: the Swansetu web app in a full-screen WKWebView, plus the parts that are native to iOS:
/// a first-run welcome screen, visit reminders as local notifications, home-screen quick actions, an optional
/// Face ID / Touch ID / passcode lock, the iOS share sheet and haptics. Camera (sample-box QR, photos), location
/// (address pin, rider GPS), file upload and links to phone, email and UPI apps work as in the Android app.
@main
final class AppDelegate: UIResponder, UIApplicationDelegate, UNUserNotificationCenterDelegate {
    var window: UIWindow?
    private let web = WebViewController()

    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        AppLock.registerDefaults()
        UNUserNotificationCenter.current().delegate = self

        let w = UIWindow(frame: UIScreen.main.bounds)
        w.rootViewController = web
        w.makeKeyAndVisible()
        window = w
        AppLock.shared.lock(force: AppLock.shared.policyMinutes > 0)   // riders on the work lock unlock to start

        if let item = launchOptions?[.shortcutItem] as? UIApplicationShortcutItem, let route = Self.route(of: item) {
            web.open(route: route)
            return false            // handled here, so performActionFor is not called again
        }
        return true
    }

    func applicationDidEnterBackground(_ application: UIApplication) {
        AppLock.shared.wentAway()   // locks now if the person turned the lock on; also hides reports in the app switcher
    }

    func applicationDidBecomeActive(_ application: UIApplication) {
        AppLock.shared.cameBack()
    }

    // MARK: home-screen quick actions (press and hold the app icon)

    func application(_ application: UIApplication, performActionFor shortcutItem: UIApplicationShortcutItem,
                     completionHandler: @escaping (Bool) -> Void) {
        guard let route = Self.route(of: shortcutItem) else { return completionHandler(false) }
        web.open(route: route)
        completionHandler(true)
    }

    private static func route(of item: UIApplicationShortcutItem) -> String? {
        item.userInfo?["route"] as? String
    }

    // MARK: notifications

    /// Show visit reminders even while the app is open.
    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
                                withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void) {
        completionHandler([.banner, .list, .sound])
    }

    /// Tapping a reminder opens the booking it is about.
    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                withCompletionHandler completionHandler: @escaping () -> Void) {
        if let route = response.notification.request.content.userInfo["route"] as? String {
            web.open(route: route)
        }
        completionHandler()
    }
}
