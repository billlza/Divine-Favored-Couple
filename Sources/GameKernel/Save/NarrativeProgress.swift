import Foundation

/// Stable checkpoints for the opening chapter. Presentation text stays outside the save.
public struct NarrativeProgress: Codable, Sendable, Equatable {
    public enum Decision: String, Codable, Sendable, CaseIterable {
        case openPhone = "rainy_night.open_phone"
        case repairShelter = "rainy_night.repair_shelter"
        case offerMeal = "rainy_night.offer_meal"
        case warnOfWolves = "rainy_night.warn_of_wolves"
        case receiveAmulet = "rainy_night.receive_amulet"
    }

    public enum ProgressError: Error, Equatable {
        case unexpectedDecision(expected: Decision?, received: Decision)
        case misplacedImpression
    }

    public enum FirstImpression: String, Codable, Sendable {
        case voice, gesture
    }

    public private(set) var decisions: [Decision]
    public private(set) var firstImpression: FirstImpression?

    public init() {
        decisions = []
    }

    public var chapterID: String { "rainy_night" }
    public var nextDecision: Decision? {
        guard decisions.count < Decision.allCases.count else { return nil }
        return Decision.allCases[decisions.count]
    }
    public var isComplete: Bool { nextDecision == nil }

    public mutating func advance(with decision: Decision, impression: FirstImpression? = nil) throws {
        guard nextDecision == decision else {
            throw ProgressError.unexpectedDecision(expected: nextDecision, received: decision)
        }
        if let impression {
            guard decision == .offerMeal else { throw ProgressError.misplacedImpression }
            firstImpression = impression
        }
        decisions.append(decision)
    }

    private enum CodingKeys: String, CodingKey { case decisions, firstImpression }

    public init(from decoder: any Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        let decoded = try container.decode([Decision].self, forKey: .decisions)
        guard decoded == Array(Decision.allCases.prefix(decoded.count)),
              decoded.count <= Decision.allCases.count else {
            throw DecodingError.dataCorruptedError(
                forKey: .decisions,
                in: container,
                debugDescription: "Opening chapter checkpoints must be a contiguous sequence without duplicates."
            )
        }
        decisions = decoded
        firstImpression = try container.decodeIfPresent(FirstImpression.self, forKey: .firstImpression)
        if firstImpression != nil && !decisions.contains(.offerMeal) {
            throw DecodingError.dataCorruptedError(forKey: .firstImpression, in: container,
                debugDescription: "An impression requires the supper checkpoint.")
        }
    }
}
