import UIKit

/// Swansetu for iPhone: the same web app the Android apps open, in a full-screen WKWebView with camera (box QR
/// scanning, photos), location (address pin, rider GPS), file upload (prescriptions) and links to phone, email and
/// UPI apps. The Patient and Rider targets differ only in their Info.plist (name, AppURL).
@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?

    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let w = UIWindow(frame: UIScreen.main.bounds)
        w.rootViewController = WebViewController()
        w.makeKeyAndVisible()
        window = w
        return true
    }
}
