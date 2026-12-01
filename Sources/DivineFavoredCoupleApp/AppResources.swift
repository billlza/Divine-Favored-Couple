import Foundation

/// SwiftPM's command-line bundle lookup does not search Contents/Resources.
/// A packaged macOS app must resolve its installed resources before build paths.
enum AppResources {
    static let bundle: Bundle = {
        if let url = Bundle.main.resourceURL?.appendingPathComponent("DivineFavoredCouple_DivineFavoredCoupleApp.bundle"),
           let installed = Bundle(url: url) { return installed }
        return .module
    }()
}
