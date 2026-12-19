import UIKit
import LocalAuthentication

/// Optional app lock with Face ID, Touch ID or the iPhone passcode. Turned on from the welcome screen or from
/// iOS Settings → Swansetu → Lock the app. While locked, a cover hides reports, bookings and the app-switcher image.
final class AppLock {
    static let shared = AppLock()
    static let key = "lock_enabled"

    private var lockWindow: UIWindow?
    private var authenticating = false
    private var autoTried = false

    static func registerDefaults() {
        UserDefaults.standard.register(defaults: [key: false])
    }

    var enabled: Bool {
        get { UserDefaults.standard.bool(forKey: Self.key) }
        set { UserDefaults.standard.set(newValue, forKey: Self.key) }
    }

    /// "Face ID", "Touch ID" or "passcode", for labels.
    static var methodName: String {
        let c = LAContext()
        var e: NSError?
        if c.canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: &e) {
            switch c.biometryType {
            case .faceID: return "Face ID"
            case .touchID: return "Touch ID"
            default: return "passcode"
            }
        }
        return "passcode"
    }

    /// False when the iPhone has no passcode, so there is nothing to unlock with.
    static var available: Bool {
        var e: NSError?
        return LAContext().canEvaluatePolicy(.deviceOwnerAuthentication, error: &e)
    }

    // Work lock for riders (set by the web app when they start their day): the app asks for Face ID / Touch ID /
    // passcode when opened, after it was away for this many minutes, or after this many minutes without a touch.
    static let minutesKey = "lock_minutes"
    var policyMinutes: Int {
        get { UserDefaults.standard.integer(forKey: Self.minutesKey) }
        set { UserDefaults.standard.set(max(0, min(newValue, 240)), forKey: Self.minutesKey) }
    }
    private var awaySince: Date?
    private var lastActive = Date()
    private var idleTimer: Timer?

    func noteActive() { lastActive = Date() }

    func setPolicy(minutes: Int) {
        policyMinutes = minutes
        lastActive = Date()
        idleTimer?.invalidate()
        idleTimer = nil
        guard minutes > 0 else { return }
        idleTimer = Timer.scheduledTimer(withTimeInterval: 30, repeats: true) { [weak self] _ in self?.checkIdle() }
    }

    private func checkIdle() {
        guard policyMinutes > 0, lockWindow == nil, UIApplication.shared.applicationState == .active,
              Date().timeIntervalSince(lastActive) >= Double(policyMinutes * 60) else { return }
        lock(force: true)
        unlockIfNeeded()
    }

    /// The app went to the background.
    func wentAway() {
        awaySince = Date()
        lock()
    }

    /// The app is back in front: lock if it was away long enough under the work lock, then ask to unlock.
    func cameBack() {
        if policyMinutes > 0, let a = awaySince, Date().timeIntervalSince(a) >= Double(policyMinutes * 60) {
            lock(force: true)
        }
        awaySince = nil
        lastActive = Date()
        if policyMinutes > 0 && idleTimer == nil { setPolicy(minutes: policyMinutes) }
        unlockIfNeeded()
    }

    /// Covers the app until the person unlocks it.
    func lock(force: Bool = false) {
        guard enabled || force, Self.available, lockWindow == nil else { return }
        let w = UIWindow(frame: UIScreen.main.bounds)
        w.windowLevel = .alert + 1
        w.rootViewController = LockViewController()
        w.isHidden = false
        lockWindow = w
        autoTried = false
    }

    /// Asks once automatically when the app comes to the front; after a cancel the person taps Unlock.
    func unlockIfNeeded() {
        guard lockWindow != nil, !autoTried, !authenticating else { return }
        autoTried = true
        unlock()
    }

    func unlock() {
        guard lockWindow != nil, !authenticating else { return }
        authenticating = true
        let c = LAContext()
        c.localizedFallbackTitle = "Use passcode"
        c.evaluatePolicy(.deviceOwnerAuthentication,
                         localizedReason: "Unlock your Swansetu reports and bookings") { ok, _ in
            DispatchQueue.main.async {
                self.authenticating = false
                guard ok, let w = self.lockWindow else { return }
                UIView.animate(withDuration: 0.2, animations: { w.alpha = 0 }) { _ in
                    w.isHidden = true
                    self.lockWindow = nil
                }
            }
        }
    }

    /// Confirms with Face ID / Touch ID / passcode before switching the lock on.
    func turnOn(_ done: @escaping (Bool) -> Void) {
        guard Self.available else { return done(false) }
        LAContext().evaluatePolicy(.deviceOwnerAuthentication,
                                   localizedReason: "Use \(Self.methodName) to open Swansetu") { ok, _ in
            DispatchQueue.main.async {
                if ok { self.enabled = true }
                done(ok)
            }
        }
    }
}

private final class LockViewController: UIViewController {
    override var preferredStatusBarStyle: UIStatusBarStyle { .lightContent }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(named: "Brand") ?? UIColor(red: 0.055, green: 0.369, blue: 0.435, alpha: 1)

        let icon = UIImageView(image: UIImage(systemName: "lock.shield.fill"))
        icon.tintColor = .white
        icon.contentMode = .scaleAspectFit
        icon.heightAnchor.constraint(equalToConstant: 64).isActive = true

        let title = UILabel()
        title.text = "Swansetu is locked"
        title.font = .preferredFont(forTextStyle: .title2).withWeight(.semibold)
        title.textColor = .white

        let note = UILabel()
        note.text = "Your reports and bookings stay private until you unlock."
        note.font = .preferredFont(forTextStyle: .subheadline)
        note.textColor = UIColor.white.withAlphaComponent(0.85)
        note.numberOfLines = 0
        note.textAlignment = .center

        let button = UIButton(type: .system)
        button.setTitle("Unlock with \(AppLock.methodName)", for: .normal)
        button.titleLabel?.font = .preferredFont(forTextStyle: .headline)
        button.setTitleColor(UIColor(named: "Brand") ?? .systemTeal, for: .normal)
        button.backgroundColor = .white
        button.layer.cornerRadius = 12
        button.contentEdgeInsets = UIEdgeInsets(top: 14, left: 28, bottom: 14, right: 28)
        button.addTarget(self, action: #selector(unlock), for: .touchUpInside)

        let stack = UIStackView(arrangedSubviews: [icon, title, note, button])
        stack.axis = .vertical
        stack.alignment = .center
        stack.spacing = 14
        stack.setCustomSpacing(28, after: note)
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            stack.leadingAnchor.constraint(equalTo: view.layoutMarginsGuide.leadingAnchor, constant: 16),
            stack.trailingAnchor.constraint(equalTo: view.layoutMarginsGuide.trailingAnchor, constant: -16),
        ])
    }

    @objc private func unlock() { AppLock.shared.unlock() }
}

extension UIFont {
    func withWeight(_ weight: UIFont.Weight) -> UIFont {
        let d = fontDescriptor.addingAttributes([.traits: [UIFontDescriptor.TraitKey.weight: weight]])
        return UIFont(descriptor: d, size: 0)
    }
}
