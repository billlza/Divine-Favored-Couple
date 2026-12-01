import GameKernel

/// What the heads-up display shows of play. The session publishes it at most once a frame, and only when it changes.
struct PlayHUD: Equatable {
    /// The name of where the player is.
    var location = "演武场"
    var onTheRoad = false
    /// Whether the conversation at the town gate is on offer.
    var canTalkAtGate = false
    /// What stops play or the picture, for as long as it lasts.
    var fault: String?
    /// Whether the character's resources could not be loaded.
    var characterBlocked = false
    /// Problems with the controls the player has to know about, for as long as they last.
    var notices: [String] = []

    /// What the player is told when the simulation refuses a frame.
    static func fault(for fault: PlayFault) -> String {
        switch fault {
        case .motor(.outsideSurface): "当前落点缺少可行走地面"
        case .motor(.nonFiniteInput): "行走指令无效（nonFiniteInput）"
        case .camera(let camera): Self.fault(for: camera)
        case .mismatchedContext(let input, let directive):
            "操作与当前场景不符（\(input.rawValue) / \(directive.rawValue)）"
        }
    }

    /// What the player is told when the lens cannot make a picture.
    static func fault(for fault: CameraFault) -> String {
        "镜头无法成像（\(fault)）"
    }

    /// What the player is told when a frame cannot be drawn.
    static func fault(for fault: DrawFault) -> String {
        switch fault {
        case .camera(let camera): Self.fault(for: camera)
        case .scenery(let reason): "练武场载入失败（\(reason)）"
        case .renderTargets(let width, let height): "画面缓冲无法分配（\(width)×\(height)）"
        }
    }
}
