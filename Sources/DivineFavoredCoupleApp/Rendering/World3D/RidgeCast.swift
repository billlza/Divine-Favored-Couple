import Foundation

/// The approach and encirclement use the same shelf a quarter hour apart.
/// A note replay supplies its own clock. Walking back does not grow the
/// grass, bring back an old sword or leave a footprint from the other cast.
enum RidgeCast {
    static let change: Float = 12.5

    enum Role {
        case depart, remain, arrive
    }

    static func role(_ name: String) -> Role? {
        if name.hasPrefix("Chen | ") || name == "Qingran | carried sheath" { return .depart }
        if name.hasPrefix("Lin | ") || name.hasPrefix("Rush | cut ") { return .remain }
        if name.hasPrefix("Lin Hao | ") || name.hasPrefix("Approach ") { return .arrive }
        return nil
    }

    static func check(_ tracks: [JourneyMotion.Track]) throws {
        let roles = tracks.compactMap { role($0.name) }
        let names = Set(tracks.map(\.name))
        guard roles.count == tracks.count, tracks.allSatisfy({ $0.appearance == nil }),
              names.contains("Chen | waist"), names.contains("Qingran | carried sheath"),
              names.contains("Lin | looking"), names.contains("Lin Hao | feet"),
              (0..<4).allSatisfy({ names.contains("Approach \($0) | landing") }),
              (0..<12).allSatisfy({ names.contains(String(format: "Rush | cut %02d", $0)) })
        else { throw CangyunRuntimeScene.LoadError.invalidAsset }
    }

    static func present(_ name: String, at seconds: Float) -> Bool {
        switch role(name) {
        case .depart: seconds < change
        case .arrive: seconds >= change
        case .remain: true
        case nil: preconditionFailure("Unrecognised performer in a validated cliff sequence")
        }
    }
}
