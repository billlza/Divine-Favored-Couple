import GameKernel

/// What the heads-up display shows of play. The session publishes it at most once a frame, and only when it changes.
struct PlayHUD: Equatable {
    /// The name of where the player is.
    var location = "演武场"
    var chapter = ""
    var prompt: JourneyGuide.Prompt?
    var interactionKey = "F"
    /// The fastest gait her clips can show on the road she is on, and nil off the road. Holding more than it asks
    /// for changes nothing she does.
    var fastestGait: Gait?
    /// Whether the conversation at the town gate is on offer.
    var canTalkAtGate = false
    /// What stops play or the picture, for as long as it lasts.
    var fault: String?
    /// Whether the character's resources could not be loaded.
    var characterBlocked = false
    /// Problems with the controls the player has to know about, for as long as they last.
    var notices: [String] = []

    /// Whether she is on the road: she is there for as long as her clips have a fastest gait to show on it.
    var onTheRoad: Bool { fastestGait != nil }

    static func interactionKey(_ source: ButtonSource?) -> String {
        guard let source else { return "点按" }
        switch source {
        case .key(let key) where key.rawValue.hasPrefix("Key"): return String(key.rawValue.dropFirst(3))
        case .key(let key) where key.rawValue.hasPrefix("Digit"): return String(key.rawValue.dropFirst(5))
        case .pad(.south): return "下键"
        case .pad(.north): return "上键"
        case .pad(.east): return "右键"
        case .pad(.west): return "左键"
        default: return source.name
        }
    }

    /// Whether the road's controls name sprinting: only when her clips can show a sprint. Clips that stop at a jog
    /// still let Shift lift a walk to a jog, which is no sprint and is not named.
    private var offersSprint: Bool { fastestGait == .sprint }

    /// The road's controls as its introduction names them, once, when she sets out.
    var roadIntroduction: String {
        (["WASD  行走"] + (offersSprint ? ["⇧  疾行"] : []) + ["鼠标环视", "滚轮推拉", "按住 ⌘ 使用指针"])
            .joined(separator: "     ")
    }

    /// The road's controls as its menu lists them, a line each.
    var roadMenu: [String] {
        [offersSprint ? "WASD 移动 · Shift 疾行" : "WASD 移动", "鼠标环视 · 滚轮推拉 · Q 回到身后", "按住 ⌘ 使用指针"]
    }

    /// What the player is told when the simulation refuses a frame.
    static func fault(for fault: PlayFault) -> String {
        switch fault {
        case .motor(.outsideSurface): "当前落点缺少可行走地面"
        case .motor(.nonFiniteInput): "行走指令无效（nonFiniteInput）"
        case .interaction(let reason): "无法定位沿途线索（\(reason)）"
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
