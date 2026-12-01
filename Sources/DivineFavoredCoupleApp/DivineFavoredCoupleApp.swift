import SwiftUI
import GameKernel

@main
struct DivineFavoredCoupleApp: App {
    @StateObject private var gameState = GameStateManager()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(gameState)
                .frame(
                    minWidth: WindowConfig.minimumSize.width,
                    minHeight: WindowConfig.minimumSize.height
                )
        }
        .defaultSize(width: WindowConfig.defaultSize.width, height: WindowConfig.defaultSize.height)
        .windowStyle(.hiddenTitleBar)
        .commands {
            CommandGroup(replacing: .newItem) {}
        }
    }
}
