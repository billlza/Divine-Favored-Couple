import Foundation
import GameKernel

/// Data-driven 3-option story prompt that consumes in-game resources instead of showing real-money pricing.
public struct StoryChoice: Identifiable, Sendable, Equatable {
    public struct Option: Identifiable, Sendable, Equatable {
        public let id: String
        public let title: String
        public let description: String
        public let cost: BranchCost
        /// Backlash "layers" to add (1 layer = 1000 milli backlash in our save model).
        public let backlashLayersDelta: Int
        /// Effects to apply when selected.
        public let effects: [Effect]
        public let firstImpression: NarrativeProgress.FirstImpression?

        public init(
            id: String,
            title: String,
            description: String,
            cost: BranchCost = BranchCost(),
            backlashLayersDelta: Int = 0,
            effects: [Effect] = [],
            firstImpression: NarrativeProgress.FirstImpression? = nil
        ) {
            self.id = id
            self.title = title
            self.description = description
            self.cost = cost
            self.backlashLayersDelta = backlashLayersDelta
            self.effects = effects
            self.firstImpression = firstImpression
        }
    }

    public enum Effect: Sendable, Equatable {
        case setConcealment(seconds: Int64)
        case clearConcealment
        case addThreatLevel(delta: Int64)
        case showToast(message: String)
    }

    public let id: String
    public let title: String
    public let body: String
    public let options: [Option]
    public let dismissLabel: String?
    public let checkpoint: NarrativeProgress.Decision?

    public init(
        id: String,
        title: String,
        body: String,
        options: [Option],
        dismissLabel: String? = nil,
        checkpoint: NarrativeProgress.Decision? = nil
    ) {
        self.id = id
        self.title = title
        self.body = body
        self.options = options
        self.dismissLabel = dismissLabel
        self.checkpoint = checkpoint
    }
}

