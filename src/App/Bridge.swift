import Foundation
import UIKit
import WebKit
import LocalAuthentication
import ContactsUI
import CommonCrypto

/// Cầu nối giữa trang web (giao diện) và iPhone: Drive, Face ID, danh bạ, chia sẻ file, lưu dự phòng.
final class Bridge: NSObject, WKScriptMessageHandlerWithReply, WKURLSchemeHandler, WKUIDelegate, CNContactPickerDelegate {
    private var pendingContact: ((Any?, String?) -> Void)?
    private var web: WKWebView?

    // MARK: - tên app theo ngôn ngữ máy
    private var appName: String {
        (Bundle.main.preferredLocalizations.first ?? "en").hasPrefix("vi") ? "Mèo tiết kiệm" : "NekoSave"
    }

    // MARK: - lưu dự phòng ngoài bộ nhớ của WebKit
    private var stateURL: URL {
        let dir = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir.appendingPathComponent("state.json")
    }
    private func restoreJSON() -> String {
        guard let d = try? Data(contentsOf: stateURL),
              let s = String(data: d, encoding: .utf8), (try? JSONSerialization.jsonObject(with: d)) != nil else { return "{}" }
        return s
    }

    func makeWebView() -> WKWebView {
        let cfg = WKWebViewConfiguration()
        cfg.setURLSchemeHandler(self, forURLScheme: "neko")
        let nameJSON = String(data: (try? JSONSerialization.data(withJSONObject: [appName], options: [])) ?? Data("[\"NekoSave\"]".utf8), encoding: .utf8) ?? "[\"NekoSave\"]"
        let js = "window.NEKO={name:\(nameJSON)[0],restore:\(restoreJSON())};"
        cfg.userContentController.addUserScript(WKUserScript(source: js, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        cfg.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "neko")
        let w = WKWebView(frame: .zero, configuration: cfg)
        w.uiDelegate = self
        w.scrollView.contentInsetAdjustmentBehavior = .never
        w.scrollView.bounces = false
        w.isOpaque = false
        w.backgroundColor = UIColor(red: 0.91, green: 0.88, blue: 0.82, alpha: 1)
        w.scrollView.backgroundColor = w.backgroundColor
        #if DEBUG
        w.isInspectable = true
        #endif
        w.load(URLRequest(url: URL(string: "neko://app/index.html")!))
        web = w
        return w
    }

    // MARK: - hộp thoại alert / confirm của trang web (WebKit không tự hiện)
    private func present(_ message: String, ok: @escaping () -> Void, cancel: (() -> Void)?) {
        let a = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        if let cancel {
            a.addAction(UIAlertAction(title: appName == "Mèo tiết kiệm" ? "Huỷ" : "Cancel", style: .cancel) { _ in cancel() })
        }
        a.addAction(UIAlertAction(title: "OK", style: .default) { _ in ok() })
        if let top = Self.top() { top.present(a, animated: true) } else { cancel?() ?? ok() }
    }
    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        present(message, ok: completionHandler, cancel: nil)
    }
    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        present(message, ok: { completionHandler(true) }, cancel: { completionHandler(false) })
    }

    // MARK: - phục vụ file giao diện trong app
    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        guard let url = task.request.url,
              let root = Bundle.main.url(forResource: "web", withExtension: nil) else { task.didFailWithError(AppError("no web")); return }
        var path = url.path; if path == "/" || path.isEmpty { path = "/index.html" }
        let file = root.appendingPathComponent(String(path.dropFirst()))
        guard file.standardizedFileURL.path.hasPrefix(root.standardizedFileURL.path), let data = try? Data(contentsOf: file) else {
            task.didReceive(HTTPURLResponse(url: url, statusCode: 404, httpVersion: nil, headerFields: nil)!)
            task.didFinish(); return
        }
        let types = ["html": "text/html", "js": "text/javascript", "css": "text/css", "png": "image/png", "json": "application/json"]
        let mime = types[file.pathExtension.lowercased()] ?? "application/octet-stream"
        task.didReceive(URLResponse(url: url, mimeType: mime, expectedContentLength: data.count, textEncodingName: "utf-8"))
        task.didReceive(data); task.didFinish()
    }
    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}

    // MARK: - lệnh từ trang web
    func userContentController(_ uc: WKUserContentController, didReceive message: WKScriptMessage,
                               replyHandler: @escaping (Any?, String?) -> Void) {
        guard let m = message.body as? [String: Any], let op = m["op"] as? String else { replyHandler(nil, "bad message"); return }
        let done: (Any?, String?) -> Void = { v, e in DispatchQueue.main.async { replyHandler(v, e) } }
        switch op {
        case "http": http(m, done)
        case "signIn":
            let id = (m["clientId"] as? String) ?? ""
            Task { @MainActor in
                do { try await GoogleAuth.shared.signIn(clientID: id); done(true, nil) }
                catch { done(nil, error.localizedDescription) }
            }
        case "signOut": GoogleAuth.shared.signOut(); done(true, nil)
        case "persist":
            if let d = m["data"], let data = try? JSONSerialization.data(withJSONObject: d) {
                try? data.write(to: stateURL, options: [.atomic, .completeFileProtection])
            }
            done(true, nil)
        case "pbkdf2":
            let pin = (m["pin"] as? String) ?? "", salt = Data(base64Encoded: (m["salt"] as? String) ?? "") ?? Data()
            DispatchQueue.global().async { done(Self.pbkdf2(pin, salt), nil) }
        case "bioAvailable":
            var err: NSError?
            done(LAContext().canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: &err), nil)
        case "bio":
            let ctx = LAContext(); ctx.localizedFallbackTitle = ""
            ctx.evaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, localizedReason: appName) { ok, err in
                ok ? done(true, nil) : done(nil, err?.localizedDescription ?? "cancel")
            }
        case "contact":
            DispatchQueue.main.async {
                self.pendingContact = replyHandler
                let p = CNContactPickerViewController()
                p.delegate = self
                p.displayedPropertyKeys = [CNContactPhoneNumbersKey]
                Self.top()?.present(p, animated: true)
            }
        case "share":
            let name = ((m["name"] as? String) ?? "neko.json").replacingOccurrences(of: "/", with: "-")
            let url = FileManager.default.temporaryDirectory.appendingPathComponent(name)
            try? Data(((m["text"] as? String) ?? "").utf8).write(to: url)
            DispatchQueue.main.async {
                let vc = UIActivityViewController(activityItems: [url], applicationActivities: nil)
                vc.popoverPresentationController?.sourceView = self.web
                vc.popoverPresentationController?.sourceRect = CGRect(x: self.web?.bounds.midX ?? 0, y: self.web?.bounds.midY ?? 0, width: 1, height: 1)
                Self.top()?.present(vc, animated: true)
            }
            done(true, nil)
        case "haptic":
            DispatchQueue.main.async { UIImpactFeedbackGenerator(style: .light).impactOccurred() }
            done(true, nil)
        case "theme":
            let t = (m["t"] as? String) ?? ""
            DispatchQueue.main.async {
                let style: UIUserInterfaceStyle = t == "dark" ? .dark : t == "light" ? .light : .unspecified
                UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }
                    .flatMap { $0.windows }.forEach { $0.overrideUserInterfaceStyle = style }
            }
            done(true, nil)
        default: done(nil, "unknown op")
        }
    }

    // MARK: - gọi mạng (Drive, giá coin, giá vàng) không dính CORS
    private func http(_ m: [String: Any], _ done: @escaping (Any?, String?) -> Void) {
        guard let s = m["url"] as? String, let url = URL(string: s), url.scheme == "https" else { return done(nil, "địa chỉ không hợp lệ") }
        let host = url.host ?? ""
        let google = host == "www.googleapis.com"
        let allowed = google || ["api.coingecko.com", "api.coinbase.com", "giavang.org", "script.google.com", "script.googleusercontent.com"].contains(host)
        guard allowed else { return done(nil, "địa chỉ không được phép") }
        Task {
            do {
                var req = URLRequest(url: url, timeoutInterval: 25)
                req.httpMethod = (m["method"] as? String) ?? "GET"
                for (k, v) in (m["headers"] as? [String: String]) ?? [:] { req.setValue(v, forHTTPHeaderField: k) }
                if let b = m["body"] as? String, !b.isEmpty { req.httpBody = Data(b.utf8) }
                if host == "giavang.org" { req.setValue("Mozilla/5.0 (iPhone)", forHTTPHeaderField: "User-Agent") }
                if google { req.setValue("Bearer " + (try await GoogleAuth.shared.accessToken()), forHTTPHeaderField: "Authorization") }
                let (data, resp) = try await URLSession.shared.data(for: req)
                done(["status": (resp as? HTTPURLResponse)?.statusCode ?? 0, "body": String(decoding: data, as: UTF8.self)], nil)
            } catch let e as AppError { done(nil, e.text) }
            catch { done(nil, "không có mạng hoặc máy chủ không trả lời") }
        }
    }

    private static func pbkdf2(_ pin: String, _ salt: Data) -> String {
        var out = [UInt8](repeating: 0, count: 32)
        let pw = Array(pin.utf8)
        _ = salt.withUnsafeBytes { sp in
            CCKeyDerivationPBKDF(CCPBKDFAlgorithm(kCCPBKDF2), pw.map { Int8(bitPattern: $0) }, pw.count,
                                 sp.bindMemory(to: UInt8.self).baseAddress, salt.count,
                                 CCPseudoRandomAlgorithm(kCCPRFHmacAlgSHA256), 150_000, &out, out.count)
        }
        return Data(out).base64EncodedString()
    }

    // MARK: - danh bạ
    func contactPicker(_ picker: CNContactPickerViewController, didSelect c: CNContact) {
        let name = CNContactFormatter.string(from: c, style: .fullName) ?? ""
        let phone = c.phoneNumbers.first?.value.stringValue ?? ""
        pendingContact?(["name": name, "phone": phone], nil); pendingContact = nil
    }
    func contactPickerDidCancel(_ picker: CNContactPickerViewController) {
        pendingContact?(["name": "", "phone": ""], nil); pendingContact = nil
    }

    static func top() -> UIViewController? {
        let w = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.flatMap { $0.windows }.first { $0.isKeyWindow }
        var v = w?.rootViewController
        while let p = v?.presentedViewController { v = p }
        return v
    }
}
