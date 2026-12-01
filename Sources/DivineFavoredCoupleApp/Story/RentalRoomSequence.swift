import GameKernel

/// Actions name the thing Chen can actually do. Only five of them write a story checkpoint.
enum RentalAction: CaseIterable, Equatable {
    case turnOffTV, liftPhone, showHome, openGame, mendRoof, lookAtTable
    case turnUpVolume, watchChopsticks, hearOutside, sendWarning, answerDoor, unwrap, keepCharm, closeMemory

    var checkpoint: NarrativeProgress.Decision? {
        switch self {
        case .openGame: .openPhone
        case .mendRoof: .repairShelter
        case .turnUpVolume, .watchChopsticks: .offerMeal
        case .sendWarning: .warnOfWolves
        case .keepCharm: .receiveAmulet
        default: nil
        }
    }

    var impression: NarrativeProgress.FirstImpression? {
        switch self { case .turnUpVolume: .voice; case .watchChopsticks: .gesture; default: nil }
    }

    var title: String {
        switch self {
        case .turnOffTV: "关掉电视"
        case .liftPhone: "拿起旧手机"
        case .showHome: "返回主屏"
        case .openGame: "打开新装的游戏"
        case .mendRoof: "修缮小屋"
        case .lookAtTable: "看向饭桌"
        case .turnUpVolume: "按音量键听她说"
        case .watchChopsticks: "看她拿筷子的手"
        case .hearOutside: "听听屋外"
        case .sendWarning: "传音示警"
        case .answerDoor: "放下手机"
        case .unwrap: "拆开纸包"
        case .keepCharm: "收下护身符"
        case .closeMemory: "结束回看"
        }
    }
}

enum RentalMoment: Equatable {
    case television, desk, balance, home, leak, repaired, meal
    case reply(NarrativeProgress.FirstImpression), wolves, warning, safe, landing, parcel, memory

    static func resuming(_ progress: NarrativeProgress) -> Self {
        switch progress.nextDecision {
        case .openPhone: .television
        case .repairShelter: .leak
        case .offerMeal: .repaired
        case .warnOfWolves: .wolves
        case .receiveAmulet: .landing
        case nil: .memory
        }
    }

    var actions: [RentalAction] {
        switch self {
        case .television: [.turnOffTV]
        case .desk: [.liftPhone]
        case .balance: [.showHome]
        case .home: [.openGame]
        case .leak: [.mendRoof]
        case .repaired: [.lookAtTable]
        case .meal: [.turnUpVolume, .watchChopsticks]
        case .reply: [.hearOutside]
        case .wolves: [.sendWarning]
        case .warning: []
        case .safe: [.answerDoor]
        case .landing: [.unwrap]
        case .parcel: [.keepCharm]
        case .memory: [.closeMemory]
        }
    }

    var inHands: Bool {
        switch self {
        case .television, .desk, .landing, .parcel, .memory: false
        default: true
        }
    }

    var atDoor: Bool { self == .landing || self == .parcel || self == .memory }

    /// A late release, second click or obsolete animation cannot advance a different shot.
    func applying(_ action: RentalAction) -> Self? {
        guard actions.contains(action) else { return nil }
        switch action {
        case .turnOffTV: return .desk
        case .liftPhone: return .balance
        case .showHome: return .home
        case .openGame: return .leak
        case .mendRoof: return .repaired
        case .lookAtTable: return .meal
        case .turnUpVolume: return .reply(.voice)
        case .watchChopsticks: return .reply(.gesture)
        case .hearOutside: return .wolves
        case .sendWarning: return .warning
        case .answerDoor: return .landing
        case .unwrap: return .parcel
        case .keepCharm, .closeMemory: return .memory
        }
    }
}

extension RentalMoment {
    func line(impression: NarrativeProgress.FirstImpression?) -> DialogueLine? {
        switch self {
        case .television: .broadcast
        case .desk, .memory: nil
        case .balance: .balance
        case .home: .newGame
        case .leak: .leaking
        case .repaired: .repaired
        case .meal: .meal
        case .reply(.voice): .thanks
        case .reply(.gesture): .gentle
        case .wolves: impression == .voice ? .water : .wolf
        case .warning: .warning
        case .safe: .safe
        case .landing: .door
        case .parcel: .parcel
        }
    }
}
