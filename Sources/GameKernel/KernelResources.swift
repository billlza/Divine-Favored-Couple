import Foundation

enum KernelResources {
    static let bundle: Bundle = {
        if let url = Bundle.main.resourceURL?.appendingPathComponent("DivineFavoredCouple_GameKernel.bundle"),
           let installed = Bundle(url: url) { return installed }
        return .module
    }()
}
