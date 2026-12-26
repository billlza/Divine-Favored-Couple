import Foundation

/// The dates are UTC day numbers, as in ActionHandler's existing merit grant.
/// A login is an explicit check-in, never triggered by a save load or a preview.
public struct AdventureProgress: Codable, Equatable, Sendable {
    public typealias Mission = NarrativeProgress.Decision

    public enum Rank: Int, Codable, CaseIterable, Sendable {
        case beginner = 1, practiced, refined, mastered

        public var name: String {
            switch self {
            case .beginner: "入门"
            case .practiced: "小成"
            case .refined: "精研"
            case .mastered: "圆满"
            }
        }

        public var next: Self? { Self(rawValue: rawValue + 1) }

        /// Price paid to reach this rank from the previous one.
        public var cost: Int {
            switch self {
            case .beginner: 0
            case .practiced: 2
            case .refined: 5
            case .mastered: 9
            }
        }

        public var potencyPermille: Int {
            switch self {
            case .beginner: 1000
            case .practiced, .refined: 1080
            case .mastered: 1180
            }
        }

        fileprivate var cumulativeCost: Int {
            Self.allCases.filter { $0.rawValue <= rawValue }.reduce(0) { $0 + $1.cost }
        }

        fileprivate var reducesCooldown: Bool { rawValue >= Self.refined.rawValue }
    }

    public static let skillCatalog: [String: EquippedSkill] = {
        let core: [EquippedSkill] = [.swordControl, .goldenBell, .spiritBurst, .teleport]
        return Dictionary(uniqueKeysWithValues: (core + SwordForm.allCases.map(\.equipped)).map { ($0.id, $0) })
    }()

    public static let checkInRewards = [2, 2, 3, 3, 4, 4, 6]
    public struct CheckIn: Codable, Equatable, Sendable {
        public let day: Int64
        public let streak: Int

        public var index: Int { (streak - 1) % AdventureProgress.checkInRewards.count }
        public var insight: Int { AdventureProgress.checkInRewards[index] }

        fileprivate init(day: Int64, streak: Int) {
            self.day = day
            self.streak = streak
        }

        private enum CodingKeys: CodingKey { case day, streak }

        public init(from decoder: any Decoder) throws {
            let values = try decoder.container(keyedBy: CodingKeys.self)
            let day = try values.decode(Int64.self, forKey: .day)
            let streak = try values.decode(Int.self, forKey: .streak)
            guard (0...(Int64.max / 86_400)).contains(day), streak > 0, streak <= day + 1 else {
                throw AdventureIssue.invalidHistory
            }
            self.init(day: day, streak: streak)
        }
    }

    public enum CheckInStatus: Equatable, Sendable {
        case available(CheckIn)
        case collected(CheckIn)
        case unavailable(AdventureIssue)
    }

    /// Reconstruct the spendable balance from earned rewards and ranks. No
    /// independent balance field can get out of sync with a claim or upgrade.
    private var checkInEarnings = 0
    public private(set) var lastCheckIn: CheckIn?
    public var insight: Int {
        let earned = claimedMissions.reduce(checkInEarnings) { $0 + $1.insightReward }
        return training.values.reduce(earned) { remaining, rank in
            remaining - rank.cumulativeCost
        }
    }

    public private(set) var claimedMissions: [Mission] = []
    private var training: [String: Rank] = [:]

    public init() {}

    public func rank(of skillID: String) -> Rank { training[skillID] ?? .beginner }

    public func potencyPermille(for skillID: String) -> Int { rank(of: skillID).potencyPermille }

    /// Derive the new cooldown from the canonical template on every read. The
    /// currently running cooldown is tracked independently by its deadline.
    public func trained(_ skill: EquippedSkill) -> EquippedSkill {
        guard rank(of: skill.id).reducesCooldown, let base = Self.skillCatalog[skill.id] else { return skill }
        return EquippedSkill(
            id: base.id, name: base.name, icon: base.icon, vfxId: base.vfxId,
            cooldown: Self.refinedCooldown(base.cooldown),
            lastUsedTime: skill.lastUsedTime, cost: base.cost, hasCameraEffect: base.hasCameraEffect,
            cameraZoom: base.cameraZoom, cameraShakeX: base.cameraShakeX, cameraShakeY: base.cameraShakeY,
            vignetteIntensity: base.vignetteIntensity, glowIntensity: base.glowIntensity
        )
    }

    public static func refinedCooldown(_ cooldown: TimeInterval) -> TimeInterval {
        max(1, cooldown - max(1, (cooldown * 0.2).rounded(.down)))
    }

    public func checkInStatus(at timestamp: Int64) -> CheckInStatus {
        guard timestamp >= 0 else { return .unavailable(.invalidTime) }
        let day = timestamp / 86_400
        guard let last = lastCheckIn else { return .available(CheckIn(day: day, streak: 1)) }
        if last.day > day { return .unavailable(.clockBackwards) }
        if last.day == day { return .collected(last) }
        return .available(CheckIn(day: day, streak: last.day + 1 == day ? last.streak + 1 : 1))
    }

    mutating func apply(_ action: AdventureAction, at timestamp: Int64,
                        narrative: NarrativeProgress, learned: [String]) throws {
        switch action {
        case .checkIn(let quote):
            switch checkInStatus(at: timestamp) {
            case .unavailable(let reason): throw reason
            case .collected: throw AdventureIssue.checkedIn
            case .available(let today):
                guard today == quote else { throw AdventureIssue.offerChanged }
                checkInEarnings += today.insight
                lastCheckIn = today
            }
        case .collect(let mission):
            guard narrative.decisions.contains(mission) else { throw AdventureIssue.locked }
            guard !claimedMissions.contains(mission) else { throw AdventureIssue.claimed }
            claimedMissions.append(mission)
        case .train(let skillID, let target):
            guard Self.skillCatalog[skillID] != nil else { throw AdventureIssue.unknownSkill }
            guard learned.contains(skillID) else { throw AdventureIssue.unlearned }
            guard let next = rank(of: skillID).next else { throw AdventureIssue.mastered }
            guard next == target else { throw AdventureIssue.offerChanged }
            guard insight >= next.cost else { throw AdventureIssue.insufficientInsight }
            training[skillID] = next
        }
    }

    /// Decode aggregate history before any balance is calculated. A UTC day
    /// can earn at most one check-in, even at the largest supported timestamp.
    private enum CodingKeys: CodingKey { case checkInEarnings, lastCheckIn, claimedMissions, training }

    public init(from decoder: any Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        checkInEarnings = try values.decode(Int.self, forKey: .checkInEarnings)
        if values.contains(.lastCheckIn) {
            lastCheckIn = try values.decode(CheckIn.self, forKey: .lastCheckIn)
        }
        claimedMissions = try values.decode([Mission].self, forKey: .claimedMissions)
        training = try values.decode([String: Rank].self, forKey: .training)

        guard Set(claimedMissions).count == claimedMissions.count,
              training.allSatisfy({ id, rank in rank != .beginner && Self.skillCatalog[id] != nil }),
              validCheckInEarnings, insight >= 0
        else { throw AdventureIssue.invalidHistory }
    }

    private var validCheckInEarnings: Bool {
        guard let last = lastCheckIn else { return checkInEarnings == 0 }
        let rewards = Self.checkInRewards
        guard let maximumDaily = rewards.max() else { return false }
        let cycles = last.streak / rewards.count
        let remainder = last.streak % rewards.count
        let current = cycles * rewards.reduce(0, +) + rewards.prefix(remainder).reduce(0, +)
        // A preceding streak must be separated by at least one missed day.
        let earlierDays = max(0, Int(last.day) - last.streak)
        let maximum = current + earlierDays * maximumDaily
        return (current...maximum).contains(checkInEarnings)
    }

    /// SaveState has decoded the narrative and repertoire, so the ledger can
    /// now be checked against earned milestones and actual learned skills.
    public func validate(narrative: NarrativeProgress, learnedSkillIDs: [String]) throws {
        guard Set(claimedMissions).isSubset(of: narrative.decisions),
              Set(training.keys).isSubset(of: learnedSkillIDs)
        else { throw AdventureIssue.invalidHistory }
    }
}
