import Foundation

public enum AdventureIssue: LocalizedError, Equatable, Sendable {
    case invalidHistory, invalidTime, clockBackwards, checkedIn, offerChanged
    case locked, claimed, unknownSkill, unlearned, mastered, insufficientInsight

    public var errorDescription: String? {
        switch self {
        case .invalidHistory: "修行记录与剧情或功法不符，请检查存档。"
        case .invalidTime: "当前时间无效，无法签到。"
        case .clockBackwards: "上次签到日晚于今日，请核对系统时间。"
        case .checkedIn: "今日已签到。"
        case .offerChanged: "奖励或功法进度有变化，请重新确认。"
        case .locked: "请先完成这段主线。"
        case .claimed: "已领取该段主线奖励。"
        case .unknownSkill: "未找到这门功法。"
        case .unlearned: "尚未习得这门功法。"
        case .mastered: "这门功法已圆满。"
        case .insufficientInsight: "心得不足。可在今日事务签到或领取主线奖励。"
        }
    }
}
