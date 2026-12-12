import UIKit
import UserNotifications

/// Native first-run screen: what Swansetu does, plus two choices the person can change later in iOS Settings —
/// visit reminders (notifications) and the Face ID / Touch ID / passcode lock.
final class WelcomeViewController: UIViewController {
    private static let seenKey = "welcome_seen_v1"
    private let brand = UIColor(named: "Brand") ?? UIColor(red: 0.055, green: 0.369, blue: 0.435, alpha: 1)
    private let reminders = UISwitch()
    private let lock = UISwitch()

    static func presentIfNeeded(from host: UIViewController) {
        guard !UserDefaults.standard.bool(forKey: seenKey), host.presentedViewController == nil else { return }
        let vc = WelcomeViewController()
        vc.modalPresentationStyle = .pageSheet
        vc.isModalInPresentation = true
        host.present(vc, animated: true)
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemBackground

        let title = UILabel()
        title.text = "Welcome to Swansetu"
        title.font = .preferredFont(forTextStyle: .largeTitle).withWeight(.bold)
        title.adjustsFontForContentSizeCategory = true
        title.numberOfLines = 0

        let lead = UILabel()
        lead.text = "Lab tests and medicines at home, across Gurugram."
        lead.font = .preferredFont(forTextStyle: .body)
        lead.textColor = .secondaryLabel
        lead.numberOfLines = 0

        let rows = UIStackView(arrangedSubviews: [
            row("cross.vial", "Tests at home", "A trained collector comes in the slot you choose."),
            row("location.circle", "Track every step", "See the collector on the map, then your sample until it reaches the lab."),
            row("doc.text.magnifyingglass", "Reports you can read", "Normal ranges, trends over time and a private link for your doctor."),
            row("pills", "Medicines delivered", "Upload a prescription, pick cheaper generics and get refill reminders."),
        ])
        rows.axis = .vertical
        rows.spacing = 20

        reminders.onTintColor = brand
        reminders.addTarget(self, action: #selector(remindersChanged), for: .valueChanged)
        lock.onTintColor = brand
        lock.isOn = AppLock.shared.enabled
        lock.addTarget(self, action: #selector(lockChanged), for: .valueChanged)

        var choices: [UIView] = [choice("Visit reminders", "A notification an hour before the collector arrives.", reminders)]
        if AppLock.available {
            choices.append(choice("Lock with \(AppLock.methodName)", "Keep your reports private when someone else has your phone.", lock))
        }
        let box = UIStackView(arrangedSubviews: choices)
        box.axis = .vertical
        box.spacing = 16
        box.isLayoutMarginsRelativeArrangement = true
        box.layoutMargins = UIEdgeInsets(top: 16, left: 16, bottom: 16, right: 16)
        box.backgroundColor = .secondarySystemBackground
        box.layer.cornerRadius = 14

        let go = UIButton(type: .system)
        go.setTitle("Continue", for: .normal)
        go.titleLabel?.font = .preferredFont(forTextStyle: .headline)
        go.setTitleColor(.white, for: .normal)
        go.backgroundColor = brand
        go.layer.cornerRadius = 14
        go.heightAnchor.constraint(equalToConstant: 52).isActive = true
        go.addTarget(self, action: #selector(done), for: .touchUpInside)

        let later = UILabel()
        later.text = "You can change these any time in iOS Settings → Swansetu."
        later.font = .preferredFont(forTextStyle: .footnote)
        later.textColor = .secondaryLabel
        later.numberOfLines = 0
        later.textAlignment = .center

        let stack = UIStackView(arrangedSubviews: [title, lead, rows, box, go, later])
        stack.axis = .vertical
        stack.spacing = 12
        stack.setCustomSpacing(32, after: lead)
        stack.setCustomSpacing(32, after: rows)
        stack.setCustomSpacing(28, after: box)
        stack.translatesAutoresizingMaskIntoConstraints = false

        let scroll = UIScrollView()
        scroll.translatesAutoresizingMaskIntoConstraints = false
        scroll.alwaysBounceVertical = true
        view.addSubview(scroll)
        scroll.addSubview(stack)
        NSLayoutConstraint.activate([
            scroll.topAnchor.constraint(equalTo: view.topAnchor),
            scroll.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            scroll.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            scroll.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            stack.topAnchor.constraint(equalTo: scroll.contentLayoutGuide.topAnchor, constant: 40),
            stack.bottomAnchor.constraint(equalTo: scroll.contentLayoutGuide.bottomAnchor, constant: -24),
            stack.leadingAnchor.constraint(equalTo: scroll.frameLayoutGuide.leadingAnchor, constant: 24),
            stack.trailingAnchor.constraint(equalTo: scroll.frameLayoutGuide.trailingAnchor, constant: -24),
        ])

        UNUserNotificationCenter.current().getNotificationSettings { s in
            DispatchQueue.main.async { self.reminders.isOn = s.authorizationStatus == .authorized }
        }
    }

    private func row(_ symbol: String, _ head: String, _ text: String) -> UIView {
        let icon = UIImageView(image: UIImage(systemName: symbol) ?? UIImage(systemName: "checkmark.circle"))
        icon.tintColor = brand
        icon.contentMode = .scaleAspectFit
        icon.preferredSymbolConfiguration = UIImage.SymbolConfiguration(pointSize: 26, weight: .regular)
        icon.widthAnchor.constraint(equalToConstant: 40).isActive = true

        let h = UILabel()
        h.text = head
        h.font = .preferredFont(forTextStyle: .headline)
        h.adjustsFontForContentSizeCategory = true
        let t = UILabel()
        t.text = text
        t.font = .preferredFont(forTextStyle: .subheadline)
        t.textColor = .secondaryLabel
        t.numberOfLines = 0
        t.adjustsFontForContentSizeCategory = true

        let words = UIStackView(arrangedSubviews: [h, t])
        words.axis = .vertical
        words.spacing = 2
        let r = UIStackView(arrangedSubviews: [icon, words])
        r.spacing = 14
        r.alignment = .top
        return r
    }

    private func choice(_ head: String, _ text: String, _ toggle: UISwitch) -> UIView {
        let h = UILabel()
        h.text = head
        h.font = .preferredFont(forTextStyle: .body)
        let t = UILabel()
        t.text = text
        t.font = .preferredFont(forTextStyle: .footnote)
        t.textColor = .secondaryLabel
        t.numberOfLines = 0
        let words = UIStackView(arrangedSubviews: [h, t])
        words.axis = .vertical
        words.spacing = 2
        toggle.setContentHuggingPriority(.required, for: .horizontal)
        let r = UIStackView(arrangedSubviews: [words, toggle])
        r.spacing = 12
        r.alignment = .center
        toggle.accessibilityLabel = head
        return r
    }

    @objc private func remindersChanged() {
        guard reminders.isOn else { return }
        let center = UNUserNotificationCenter.current()
        center.getNotificationSettings { s in
            if s.authorizationStatus == .notDetermined {
                center.requestAuthorization(options: [.alert, .sound, .badge]) { ok, _ in
                    DispatchQueue.main.async { self.reminders.isOn = ok }
                }
            } else if s.authorizationStatus != .authorized {
                DispatchQueue.main.async {
                    self.reminders.isOn = false
                    let a = UIAlertController(title: "Notifications are off",
                                              message: "Turn on notifications for Swansetu in iOS Settings to get visit reminders.",
                                              preferredStyle: .alert)
                    a.addAction(UIAlertAction(title: "Not now", style: .cancel))
                    a.addAction(UIAlertAction(title: "Open Settings", style: .default) { _ in
                        if let url = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(url) }
                    })
                    self.present(a, animated: true)
                }
            }
        }
    }

    @objc private func lockChanged() {
        if lock.isOn {
            AppLock.shared.turnOn { ok in self.lock.setOn(ok, animated: true) }
        } else {
            AppLock.shared.enabled = false
        }
    }

    @objc private func done() {
        UserDefaults.standard.set(true, forKey: Self.seenKey)
        NativeBridge.haptic("light")
        dismiss(animated: true)
    }
}
