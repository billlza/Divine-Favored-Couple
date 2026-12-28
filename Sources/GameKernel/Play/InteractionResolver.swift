import Foundation
import simd

/// Where the player is and which way they look, for choosing what to interact with.
///
/// Directions are world-space vectors (+x right, +y up, -z along a route), such as a character's forward vector
/// or a camera's `target - eye`. Their length does not matter, but every part must be finite and they must point
/// somewhere, so no angle convention has to be agreed between the caller and the resolver.
public enum InteractionViewpoint: Equatable, Sendable {
    /// Behind the character. Only the ground parts of `facing` and `look` count, and angles are measured on the
    /// ground from the character, so a camera pitched down at the character still looks the way it points.
    /// Neither direction may be vertical.
    case thirdPerson(character: SIMD3<Float>, facing: SIMD3<Float>, look: SIMD3<Float>)
    /// Through the eyes, in three dimensions.
    case firstPerson(eye: SIMD3<Float>, look: SIMD3<Float>)
}

public enum InteractionStepError: Error, Equatable, Sendable {
    /// The step's duration is not finite, not positive or longer than a tenth of a second.
    case invalidStep(Double)
    /// The named part of the viewpoint is not finite, or is a direction that points nowhere.
    case invalidViewpoint(String)
}

/// Chooses, each fixed step, the one interactable the player would act on, and confirms it.
///
/// Each candidate in the current context, within its radius R and view half-angle Θ, is scored:
/// third person `0.45·(1−d/R) + 0.40·(1−θ/Θ) + 0.15·facing + 0.10·priority`, where facing is how squarely
/// the character's body faces it (1 straight ahead, 0 beside or behind); first person
/// `0.7·(1−θ/Θ) + 0.3·(1−d/R)`. The current focus scores 0.15 more and stays a candidate out to 1.2·R
/// and 1.25·Θ; its terms still divide by R and Θ, so past them they go below zero. With no focus the best
/// candidate takes it at once; otherwise a challenger has to score higher for 0.12 s in a row.
///
/// A press confirms the prompt that was on screen when it was made, which is the focus the previous step left,
/// even if this step's movement takes the focus elsewhere; if that interactable can no longer be offered at all,
/// the press is used up with it. A press made while no prompt was up counts for the first focus to appear within
/// 0.15 s; the press is taken from the game's `InputBuffer`. A hold starts with such
/// a press and fills while interact stays down; let go early, it drains 2.5 times as fast. Changing focus empties it.
public struct InteractionResolver: Sendable {
    private static let focusBonus: Float = 0.15
    private static let focusReachScale: Float = 1.2
    private static let focusAngleScale: Float = 1.25
    private static let challengeSeconds = 0.12
    private static let holdDrainRate = 2.5
    /// Closer than this, an interactable has no direction from the viewpoint and counts as straight ahead.
    private static let coincident: Float = 1e-4

    public let interactables: [Interactable]

    private var focusIndex: Int?
    private var challenger: Int?
    private var challengeTime = 0.0
    private var holdTime = 0.0
    /// Whether interact was pressed for the focus and has stayed down since.
    private var holding = false

    public init(content: InteractionContent) {
        interactables = content.interactables
    }

    /// What the prompt is about, if anything.
    public var focus: Interactable? { focusIndex.map { interactables[$0] } }

    /// How far the focused interactable's hold has come, 0...1; always 0 for one confirmed by a press.
    public var holdProgress: Double {
        guard let focus, case .hold(let seconds) = focus.confirmation else { return 0 }
        return min(1, holdTime / seconds)
    }

    /// Moves the focus and the hold on by one step of `dt` seconds.
    ///
    /// `input` is the tick `presses.nextTick()` returned for this step, made in `context`. `dt` has to be the
    /// buffer's own step, 1 / its ticks per second: the buffer counts the 0.15 s pre-input window in its ticks,
    /// while every other time here is counted in `dt`. Step it on every simulation step, whatever the context, so
    /// that a focus and its hold end when their context does. Once-only interactions already in `record` are not
    /// offered, and confirming one adds it. A rejected step changes nothing and uses up no press.
    ///
    /// - Returns: The interactable confirmed during this step, if any.
    public mutating func step(
        dt: Double, context: InputContext, viewpoint: InteractionViewpoint, input: TickInput,
        presses: inout InputBuffer, record: inout InteractionRecord
    ) throws(InteractionStepError) -> Interactable? {
        guard StepSeconds.accepts(dt) else { throw .invalidStep(dt) }
        let view = try View(viewpoint)
        var confirmed: Interactable?
        // The prompt on screen while this step's input was made is the focus the last step left.
        if let shown = focusIndex {
            if Self.isOffered(interactables[shown], context: context, record: record) {
                confirmed = advance(shown, dt: dt, input: input, presses: &presses, record: &record)
            } else {
                // Its context has ended or the record now has it used: a press made at its prompt goes with it.
                _ = presses.consume(.interact)
                moveFocus(to: nil)
            }
        }
        let before = focusIndex
        chooseFocus(dt: dt, context: context, view: view, record: record)
        if confirmed == nil, let gained = focusIndex, gained != before {
            confirmed = advance(gained, dt: dt, input: input, presses: &presses, record: &record)
        }
        return confirmed
    }

    /// The item's score from `viewpoint`, or nil when it cannot be focused from there.
    static func score(of item: Interactable, from viewpoint: InteractionViewpoint, focused: Bool)
        throws(InteractionStepError) -> Float? {
        score(of: item, from: try View(viewpoint), focused: focused)
    }

    /// Whether the item can be offered at all in `context`, wherever the player stands.
    private static func isOffered(_ item: Interactable, context: InputContext, record: InteractionRecord) -> Bool {
        item.context == context && !(item.onceOnly && record.usedInteractions.contains(item.id))
    }

    /// Gives this step's interact input to the focused interactable at `index`.
    private mutating func advance(
        _ index: Int, dt: Double, input: TickInput, presses: inout InputBuffer, record: inout InteractionRecord
    ) -> Interactable? {
        let pressed = presses.consume(.interact)
        switch interactables[index].confirmation {
        case .press:
            return pressed ? confirm(index, record: &record) : nil
        case .hold(let seconds):
            if pressed { holding = true }
            if holding, input.down.contains(.interact) {
                holdTime += dt
                return StepSeconds.reached(holdTime, seconds) ? confirm(index, record: &record) : nil
            }
            holding = false
            holdTime = max(0, holdTime - Self.holdDrainRate * dt)
            return nil
        }
    }

    /// A revisitable note is confirmed by the UI prompt that was visible at
    /// the press. Use the same focus and hysteresis as an in-simulation action,
    /// without queuing a second key event or changing the save at hover time.
    mutating func highlight(_ frame: PlayFrame,
                            allows: (Interactable) -> Bool) throws(InteractionStepError) -> Interactable? {
        let look = frame.camera.target - frame.camera.eye
        let viewpoint: InteractionViewpoint
        if frame.camera.atEyeLevel {
            viewpoint = .firstPerson(eye: frame.camera.eye, look: look)
        } else {
            let yaw = frame.traveller.facing
            let facing = SIMD3(sin(yaw), 0, -cos(yaw))
            viewpoint = .thirdPerson(character: frame.traveller.position, facing: facing, look: look)
        }
        let elapsed = Double(frame.steps) * FixedStepClock.stepSeconds
        let view = try View(viewpoint)
        let record = InteractionRecord()
        chooseFocus(dt: elapsed, context: .world, view: view, record: record)
        guard let focus else { return nil }
        if allows(focus) { return focus }

        // Hold the spatial focus as a landmark is revealed. While it is
        // locked, an earlier note in reach may still be read. It never
        // earns the hysteresis bonus or delays the reveal itself.
        var previous: Interactable?
        var best = -Float.infinity
        for item in interactables where item.position.z > focus.position.z {
            guard Self.isOffered(item, context: .world, record: record),
                  let score = Self.score(of: item, from: view, focused: false),
                  score > best, allows(item) else { continue }
            best = score
            previous = item
        }
        return previous
    }

    private mutating func chooseFocus(dt: Double, context: InputContext, view: View, record: InteractionRecord) {
        var focusScore: Float?
        var best: (index: Int, score: Float)?
        for (index, item) in interactables.enumerated() {
            guard Self.isOffered(item, context: context, record: record) else { continue }
            let focused = index == focusIndex
            guard let score = Self.score(of: item, from: view, focused: focused) else { continue }
            if focused {
                focusScore = score
                continue
            }
            // Ties go to the earlier entry.
            if let leader = best, score <= leader.score { continue }
            best = (index, score)
        }
        guard let focusScore else {
            moveFocus(to: best?.index)
            return
        }
        guard let best, best.score > focusScore else {
            challenger = nil
            challengeTime = 0
            return
        }
        challengeTime = challenger == best.index ? challengeTime + dt : dt
        challenger = best.index
        if StepSeconds.reached(challengeTime, Self.challengeSeconds) { moveFocus(to: best.index) }
    }

    private mutating func moveFocus(to index: Int?) {
        if index != focusIndex {
            holdTime = 0
            holding = false
        }
        focusIndex = index
        challenger = nil
        challengeTime = 0
    }

    private mutating func confirm(_ index: Int, record: inout InteractionRecord) -> Interactable {
        let item = interactables[index]
        holdTime = 0
        holding = false
        if item.onceOnly {
            record.recordUse(of: item.id)
            moveFocus(to: nil)
        }
        return item
    }

    private static func score(of item: Interactable, from view: View, focused: Bool) -> Float? {
        let reach = item.radius * (focused ? focusReachScale : 1)
        let spread = item.viewHalfAngle * (focused ? focusAngleScale : 1)
        let bonus = focused ? focusBonus : 0
        switch view {
        case .thirdPerson(let character, let facing, let look):
            let offset = item.position - character
            let distance = simd_length(offset)
            let flat = SIMD3(offset.x, 0, offset.z)
            let span = simd_length(flat)
            // Straight above or below the character it is ahead, whichever way anyone looks.
            let toward: SIMD3<Float>? = span > coincident ? flat / span : nil
            let angle = toward.map { angleBetween(look, $0) } ?? 0
            let ahead = toward.map { max(0, simd_dot(facing, $0)) } ?? 1
            guard distance <= reach, angle <= spread else { return nil }
            return 0.45 * (1 - distance / item.radius) + 0.40 * (1 - angle / item.viewHalfAngle)
                + 0.15 * ahead + 0.10 * item.priority + bonus
        case .firstPerson(let eye, let look):
            let offset = item.position - eye
            let distance = simd_length(offset)
            let angle = distance > coincident ? angleBetween(look, offset / distance) : 0
            guard distance <= reach, angle <= spread else { return nil }
            return 0.7 * (1 - angle / item.viewHalfAngle) + 0.3 * (1 - distance / item.radius) + bonus
        }
    }

    /// The angle between two unit vectors, 0...π. Measured from both the sine and the cosine: `acos` alone loses
    /// small angles near a cosine of 1, where one rounding step of the cosine is already 0.02°.
    private static func angleBetween(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> Float {
        atan2(simd_length(simd_cross(a, b)), simd_dot(a, b))
    }

    /// A viewpoint whose numbers are all finite, with its directions as unit vectors.
    private enum View {
        /// `facing` and `look` lie on the ground plane.
        case thirdPerson(character: SIMD3<Float>, facing: SIMD3<Float>, look: SIMD3<Float>)
        case firstPerson(eye: SIMD3<Float>, look: SIMD3<Float>)

        init(_ viewpoint: InteractionViewpoint) throws(InteractionStepError) {
            switch viewpoint {
            case .thirdPerson(let character, let facing, let look):
                guard Self.isFinite(character) else { throw .invalidViewpoint("character") }
                guard Self.isFinite(facing), let ground = Self.unit(SIMD3(facing.x, 0, facing.z)) else {
                    throw .invalidViewpoint("facing")
                }
                guard Self.isFinite(look), let sight = Self.unit(SIMD3(look.x, 0, look.z)) else {
                    throw .invalidViewpoint("look")
                }
                self = .thirdPerson(character: character, facing: ground, look: sight)
            case .firstPerson(let eye, let look):
                guard Self.isFinite(eye) else { throw .invalidViewpoint("eye") }
                guard Self.isFinite(look), let sight = Self.unit(look) else { throw .invalidViewpoint("look") }
                self = .firstPerson(eye: eye, look: sight)
            }
        }

        /// The finite `direction` scaled to length 1, or nil when all its parts are 0.
        private static func unit(_ direction: SIMD3<Float>) -> SIMD3<Float>? {
            let largest = max(abs(direction.x), abs(direction.y), abs(direction.z))
            guard largest > 0 else { return nil }
            // Dividing by the largest part first keeps the squares from overflowing or vanishing.
            let scaled = direction / largest
            return scaled / simd_length(scaled)
        }

        private static func isFinite(_ vector: SIMD3<Float>) -> Bool {
            vector.x.isFinite && vector.y.isFinite && vector.z.isFinite
        }
    }
}
