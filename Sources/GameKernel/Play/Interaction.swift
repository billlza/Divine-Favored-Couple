import Foundation

/// Something in the world the player can act on.
///
/// Every field is checked when the value is made, on the number as the rules use it (a Float), so a value
/// too small or too large for a Float cannot slip in as 0 or infinity. A problem names its field as a content
/// file spells it; `InteractionContent` adds where in the file the value is.
public struct Interactable: Equatable, Sendable, Identifiable {
    /// How the player confirms the interaction once it has focus.
    public enum Confirmation: Equatable, Sendable {
        /// One press of interact.
        case press
        /// Interact held down for this many seconds.
        case hold(seconds: Double)
    }

    /// Positions are world metres; anything farther out is a typing mistake, not a place.
    static let farthestCoordinate: Float = 100_000
    /// Closer than 10 cm nobody could aim at it; beyond 100 m nobody would mean to.
    static let radiusRange: ClosedRange<Float> = 0.1...100
    /// Narrower than a degree it could hardly be kept in view.
    static let viewHalfAngleDegreesRange: ClosedRange<Float> = 1...180
    static let priorityRange: ClosedRange<Float> = 0...1
    static let longestHold = 10.0
    static let longestVerb = 32

    public let id: ContentID
    /// World metres: +x right, +y up, and -z along a route (`z == -distance`).
    public let position: SIMD3<Float>
    /// R: the farthest the player can be and still focus it, in metres.
    public let radius: Float
    /// Θ: the largest angle between the view and the interactable that still allows focus, in radians.
    public let viewHalfAngle: Float
    /// 0...1. Counts for a tenth of the third-person score.
    public let priority: Float
    /// What the prompt offers to do, such as "与陈怀安交谈".
    public let verb: String
    public let confirmation: Confirmation
    /// Whether it is gone for good once used. Uses are kept in `InteractionRecord`.
    public let onceOnly: Bool
    /// The context it can be used in; always one in which `interact` exists.
    public let context: InputContext
    /// The conversation it starts.
    public let dialogue: DialogueScript

    /// Takes the fields as a content file spells them. Without `holdSeconds`, one press confirms.
    init(
        id: ContentID, position: SIMD3<Float>, radius: Float, viewHalfAngleDegrees: Float, priority: Float, verb: String,
        holdSeconds: Double?, onceOnly: Bool, context: InputContext, dialogue: DialogueScript
    ) throws(InteractionContentError.Problem) {
        for (axis, value) in [("x", position.x), ("y", position.y), ("z", position.z)] {
            // NaN fails the comparison, so it is out of range as well.
            guard abs(value) <= Self.farthestCoordinate else { throw .outOfRange("position.\(axis)") }
        }
        guard Self.radiusRange.contains(radius) else { throw .outOfRange("radius") }
        guard Self.viewHalfAngleDegreesRange.contains(viewHalfAngleDegrees) else {
            throw .outOfRange("viewHalfAngleDegrees")
        }
        guard Self.priorityRange.contains(priority) else { throw .outOfRange("priority") }
        try ScreenText.check(verb, longest: Self.longestVerb, field: "verb")
        if let holdSeconds {
            guard holdSeconds > 0, holdSeconds <= Self.longestHold else { throw .outOfRange("holdSeconds") }
            confirmation = .hold(seconds: holdSeconds)
        } else {
            confirmation = .press
        }
        // Only a context that listens for interact can ever confirm the interactable.
        guard context.actions.contains(.interact) else { throw .invalidValue("context") }
        self.id = id
        self.position = position
        self.radius = radius
        // Converted at full width, so 180° becomes π rounded to nearest, the larger of the two Floats around π:
        // `atan2` gives π either way depending on where it is evaluated (Apple's at run time returns Float.pi,
        // which is rounded toward zero), and a half-angle of 180° has to take in whatever it returns.
        viewHalfAngle = Float(Double(viewHalfAngleDegrees) * .pi / 180)
        self.priority = priority
        self.verb = verb
        self.onceOnly = onceOnly
        self.context = context
        self.dialogue = dialogue
    }
}
