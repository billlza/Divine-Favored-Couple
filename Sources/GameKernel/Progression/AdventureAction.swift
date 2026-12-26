/// A dated check-in and a specific next rank are quotes. Repeating either
/// after a day rollover or successful save must not purchase something else.
public enum AdventureAction: Equatable, Sendable {
    case checkIn(AdventureProgress.CheckIn)
    case collect(NarrativeProgress.Decision)
    case train(skillID: String, to: AdventureProgress.Rank)
}

extension NarrativeProgress.Decision {
    public var insightReward: Int {
        switch self {
        case .openPhone: 1
        case .repairShelter: 2
        case .offerMeal: 3
        case .warnOfWolves: 4
        case .receiveAmulet: 6
        }
    }
}

extension SaveState {
    /// The pause menu badge includes unclaimed check-in and story rewards.
    /// Daily merit remains a separate action that can advance an event.
    public func availableInsightClaims(at timestamp: Int64) -> Int {
        let pending = narrative.decisions.filter { !progression.claimedMissions.contains($0) }.count
        if case .available = progression.checkInStatus(at: timestamp) { return pending + 1 }
        return pending
    }

    public mutating func perform(_ action: AdventureAction, at timestamp: Int64) throws {
        try progression.apply(action, at: timestamp, narrative: narrative, learned: player.learnedSkillIds)
    }
}
