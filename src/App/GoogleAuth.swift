import Foundation
import AuthenticationServices
import CryptoKit
import UIKit

struct AppError: LocalizedError {
    let text: String
    init(_ t: String) { text = t }
    var errorDescription: String? { text }
}

/// Đăng nhập Google bằng OAuth + PKCE, chỉ xin quyền drive.file (app chỉ thấy file do chính nó tạo).
final class GoogleAuth: NSObject, ASWebAuthenticationPresentationContextProviding {
    static let shared = GoogleAuth()
    private var session: ASWebAuthenticationSession?
    private var access: (token: String, expires: Date)?

    private var clientID: String { Keychain.get("clientID") ?? "" }

    private func scheme(_ id: String) -> String {
        "com.googleusercontent.apps." + id.replacingOccurrences(of: ".apps.googleusercontent.com", with: "")
    }

    func presentationAnchor(for session: ASWebAuthenticationSession) -> ASPresentationAnchor {
        let scenes = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }
        return scenes.flatMap { $0.windows }.first { $0.isKeyWindow } ?? ASPresentationAnchor()
    }

    private func form(_ pairs: [String: String]) -> Data {
        var cs = CharacterSet.alphanumerics; cs.insert(charactersIn: "-._~")
        let s = pairs.map { "\($0.key)=\($0.value.addingPercentEncoding(withAllowedCharacters: cs) ?? "")" }.joined(separator: "&")
        return Data(s.utf8)
    }

    private func token(_ params: [String: String]) async throws -> [String: Any] {
        var req = URLRequest(url: URL(string: "https://oauth2.googleapis.com/token")!)
        req.httpMethod = "POST"
        req.setValue("application/x-www-form-urlencoded", forHTTPHeaderField: "Content-Type")
        req.httpBody = form(params)
        let (data, _) = try await URLSession.shared.data(for: req)
        let json = (try? JSONSerialization.jsonObject(with: data) as? [String: Any]) ?? [:]
        if let err = json["error"] as? String {
            if err == "invalid_grant" { throw AppError("LOGIN") }
            throw AppError((json["error_description"] as? String) ?? err)
        }
        return json
    }

    @MainActor
    func signIn(clientID id: String) async throws {
        var raw = [UInt8](repeating: 0, count: 48)
        _ = SecRandomCopyBytes(kSecRandomDefault, raw.count, &raw)
        let b64url: (Data) -> String = {
            $0.base64EncodedString().replacingOccurrences(of: "+", with: "-")
                .replacingOccurrences(of: "/", with: "_").replacingOccurrences(of: "=", with: "")
        }
        let verifier = b64url(Data(raw))
        let challenge = b64url(Data(SHA256.hash(data: Data(verifier.utf8))))
        let sch = scheme(id)
        let redirect = sch + ":/oauth2redirect"

        var c = URLComponents(string: "https://accounts.google.com/o/oauth2/v2/auth")!
        c.queryItems = [
            .init(name: "client_id", value: id), .init(name: "redirect_uri", value: redirect),
            .init(name: "response_type", value: "code"),
            .init(name: "scope", value: "https://www.googleapis.com/auth/drive.file"),
            .init(name: "code_challenge", value: challenge), .init(name: "code_challenge_method", value: "S256"),
            .init(name: "access_type", value: "offline"), .init(name: "prompt", value: "consent"),
        ]
        let callback: URL = try await withCheckedThrowingContinuation { cont in
            let s = ASWebAuthenticationSession(url: c.url!, callbackURLScheme: sch) { url, err in
                if let url { cont.resume(returning: url) }
                else { cont.resume(throwing: AppError(err?.localizedDescription ?? "đã huỷ")) }
            }
            s.presentationContextProvider = self
            s.prefersEphemeralWebBrowserSession = false
            self.session = s
            if !s.start() { cont.resume(throwing: AppError("không mở được trang đăng nhập")) }
        }
        let items = URLComponents(url: callback, resolvingAgainstBaseURL: false)?.queryItems ?? []
        if let e = items.first(where: { $0.name == "error" })?.value { throw AppError(e) }
        guard let code = items.first(where: { $0.name == "code" })?.value else { throw AppError("Google không trả mã đăng nhập") }

        let j = try await token(["client_id": id, "code": code, "code_verifier": verifier,
                                 "grant_type": "authorization_code", "redirect_uri": redirect])
        guard let a = j["access_token"] as? String, let r = j["refresh_token"] as? String else {
            throw AppError("Google không trả về quyền truy cập")
        }
        Keychain.set(id, for: "clientID"); Keychain.set(r, for: "refresh")
        access = (a, Date().addingTimeInterval((j["expires_in"] as? Double) ?? 3000))
    }

    func accessToken() async throws -> String {
        if let a = access, a.expires > Date().addingTimeInterval(60) { return a.token }
        guard let r = Keychain.get("refresh"), !clientID.isEmpty else { throw AppError("LOGIN") }
        let j = try await token(["client_id": clientID, "refresh_token": r, "grant_type": "refresh_token"])
        guard let a = j["access_token"] as? String else { throw AppError("LOGIN") }
        access = (a, Date().addingTimeInterval((j["expires_in"] as? Double) ?? 3000))
        return a
    }

    func signOut() {
        Keychain.set(nil, for: "refresh"); access = nil
    }
}
