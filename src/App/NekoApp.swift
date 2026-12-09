import SwiftUI

@main
struct NekoApp: App {
    @Environment(\.scenePhase) private var phase

    var body: some Scene {
        WindowGroup {
            ZStack {
                WebScreen().ignoresSafeArea()
                // che số dư trong màn hình đa nhiệm
                if phase != .active {
                    Color(red: 0.27, green: 0.19, blue: 0.16).ignoresSafeArea()
                }
            }
        }
    }
}

struct WebScreen: UIViewRepresentable {
    func makeCoordinator() -> Bridge { Bridge() }
    func makeUIView(context: Context) -> UIView { context.coordinator.makeWebView() }
    func updateUIView(_ view: UIView, context: Context) {}
}
