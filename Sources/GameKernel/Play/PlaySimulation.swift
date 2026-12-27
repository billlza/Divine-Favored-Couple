import Foundation
import simd

public enum PlayFault: Error, Equatable, Sendable {
    case motor(MotorFault)
    case camera(CameraFault)
    case interaction(InteractionStepError)
    /// The input was read in a context other than the one the directive names.
    case mismatchedContext(input: InputContext, directive: InputContext)
}

/// The player's choices that shape travel and the camera.
public struct PlaySettings: Equatable, Sendable {
    public var sprintMode: AccessibilitySettings.HoldMode
    public var autoRecentre: Bool
    public var reduceMotion: Bool

    public init(
        sprintMode: AccessibilitySettings.HoldMode = .hold, autoRecentre: Bool = true, reduceMotion: Bool = false
    ) {
        self.sprintMode = sprintMode
        self.autoRecentre = autoRecentre
        self.reduceMotion = reduceMotion
    }

    /// - Parameter systemReducesMotion: What the operating system asks for, used where the preference defers to it.
    public init(accessibility: AccessibilitySettings, systemReducesMotion: Bool) {
        sprintMode = accessibility.sprintMode
        autoRecentre = accessibility.autoRecentre
        switch accessibility.reduceCameraMotion {
        case .system: reduceMotion = systemReducesMotion
        case .on: reduceMotion = true
        case .off: reduceMotion = false
        }
    }
}

/// The traveller as she is drawn in one frame, between the last two simulation steps.
///
/// Only the simulation and the animator make one (`LocomotionAnimator.pose(at:facing:)`), and they keep its gait
/// phase inside 0..<1 and its travel weight inside 0...1, which is what a rig needs to pose her by them.
public struct TravellerPose: Equatable, Sendable {
    /// World position of the soles.
    public let position: SIMD3<Float>
    /// Yaw in radians: 0 faces -z and a positive angle turns towards +x.
    public let facing: Float
    /// Position in the gait cycle, 0..<1.
    public let gaitPhase: Float
    /// The clips to blend, and the rate to play them at.
    public let cycle: LocomotionClipSet.Cycle
    public let playbackRate: Float
    /// The travelling pose's share over the standing pose, 0...1.
    public let travelWeight: Float
    /// Roll into the turn in radians; positive leans to the right.
    public let lean: Float

    init(
        position: SIMD3<Float>, facing: Float, gaitPhase: Float, cycle: LocomotionClipSet.Cycle, playbackRate: Float,
        travelWeight: Float, lean: Float
    ) {
        self.position = position
        self.facing = facing
        self.gaitPhase = gaitPhase
        self.cycle = cycle
        self.playbackRate = playbackRate
        self.travelWeight = travelWeight
        self.lean = lean
    }
}

/// What one rendered frame shows and has to sound.
public struct PlayFrame: Equatable, Sendable {
    /// Simulation steps that ran for this frame.
    public let steps: Int
    public let traveller: TravellerPose
    /// How far her chest, neck and head are turned to look where she is directed to.
    public let gaze: GazePose
    public let camera: CameraPose
    /// Feet that landed during this frame's steps, in order.
    public let footsteps: [Footstep]
}

/// Travel on foot across a walkable surface, seen from the camera that follows the traveller.
///
/// It takes one frame of input and the time since the previous frame, runs as many fixed steps
/// as that time holds and returns what to draw. Given the same sequence of calls it produces the
/// same sequence of results, bit for bit.
public struct PlaySimulation<Surface: WalkableSurface>: Sendable {
    /// The traveller's state as far as drawing between two steps needs it.
    private struct Snapshot: Sendable {
        var position: SIMD3<Float>
        var facing: Float
        var phase: Float
        var weight: Float
        var lean: Float
        /// The whole turn of her gaze, as (yaw, pitch) in radians.
        var look: SIMD2<Float>

        func blended(with later: Snapshot, share: Float) -> Snapshot {
            // The phase only ever runs forwards, through the end of the cycle if need be.
            let ahead = later.phase - phase
            let reached = phase + (ahead < 0 ? ahead + 1 : ahead) * share
            return Snapshot(
                position: position + (later.position - position) * share,
                facing: wrappedAngle(facing + wrappedAngle(later.facing - facing) * share),
                phase: reached < 1 ? reached : reached - 1,
                weight: weight + (later.weight - weight) * share,
                lean: lean + (later.lean - lean) * share,
                look: look + (later.look - look) * share)
        }
    }

    public let surface: Surface
    public var settings: PlaySettings
    /// Where the traveller is directed to look: (yaw, pitch) in radians away from where she faces, a positive yaw to
    /// her right and a positive pitch up. At every step her gaze turns a little further towards it, no further than
    /// `GazeSolver` lets a neck turn; a direction that is not made of numbers is not followed.
    public var glance = SIMD2<Float>.zero
    public private(set) var clock = FixedStepClock()
    public private(set) var motor: CharacterMotor
    public private(set) var animator: LocomotionAnimator
    public private(set) var camera: OrbitCameraRig
    private var buffer = InputBuffer(ticksPerSecond: FixedStepClock.stepsPerSecond)
    /// The traveller before the latest step.
    private var previous: Snapshot
    /// How far her gaze has turned towards the glance, as (yaw, pitch) in radians.
    private var look = SIMD2<Float>.zero
    /// Whether keys walk instead of jogging; switched by the walk toggle.
    private var walksOnKeys = false
    private var sprinting = false

    /// Places the traveller on the ground of `surface` under `placement`, with the camera behind her.
    /// The clips decide which gaits she may use.
    public init(
        surface: Surface, placement: SurfacePlacement, clips: LocomotionClipSet, settings: PlaySettings = PlaySettings()
    ) throws(PlayFault) {
        guard let floor = surface.groundHeight(at: SIMD2(placement.position.x, placement.position.z)), floor.isFinite else {
            throw .motor(.outsideSurface)
        }
        let grounded = SurfacePlacement(
            position: SIMD3(placement.position.x, floor, placement.position.z), facing: placement.facing)
        do {
            motor = try CharacterMotor(placement: grounded, gaitLimit: clips.gaitLimit)
        } catch {
            throw .motor(error)
        }
        do {
            camera = try OrbitCameraRig(subject: OrbitCameraRig.Subject(position: motor.position, facing: motor.facing, shape: surface.cameraSubject))
        } catch {
            throw .camera(error)
        }
        self.surface = surface
        self.settings = settings
        animator = LocomotionAnimator(clips: clips)
        previous = Snapshot(position: motor.position, facing: motor.facing, phase: 0, weight: 0, lean: 0, look: .zero)
    }

    /// Runs one rendered frame. `input` is the frame's input, read in the directive's context;
    /// `frameSeconds` is the time since the previous frame. When it throws, nothing has changed.
    ///
    /// While the directive holds the simulation, nothing moves and the input is discarded. A frame whose
    /// length is not a duration did not happen: nothing is read from it and the picture stands.
    ///
    /// - Parameter clearance: The free distance along a camera probe; see `CameraProbe`.
    public mutating func advance(
        _ input: InputFrame, frameSeconds: Double, directive: PlayDirective, clearance: (CameraProbe) -> Float
    ) throws(PlayFault) -> PlayFrame {
        guard directive.simulationRuns else {
            clock.resume()
            buffer.clear()
            previous = snapshot
            return PlayFrame(steps: 0, traveller: pose(of: snapshot), gaze: GazePose(turning: look), camera: camera.pose,
                             footsteps: [])
        }
        guard input.context == directive.inputContext else {
            throw .mismatchedContext(input: input.context, directive: directive.inputContext)
        }
        var next = self
        let frame = try next.run(input, frameSeconds: frameSeconds, clearance: clearance)
        self = next
        return frame
    }

    private mutating func run(
        _ input: InputFrame, frameSeconds: Double, clearance: (CameraProbe) -> Float
    ) throws(PlayFault) -> PlayFrame {
        let due = clock.advance(by: frameSeconds)
        // Not a duration: the frame did not happen.
        guard !due.ignored else {
            let shown = previous.blended(with: snapshot, share: due.fraction)
            return PlayFrame(steps: 0, traveller: pose(of: shown), gaze: GazePose(turning: shown.look),
                             camera: camera.pose, footsteps: [])
        }
        // Across a stall there is nothing to draw in between.
        if due.restarted { previous = snapshot }
        buffer.ingest(input)
        if input.context != .dialogue { camera.frame(nil) }
        // Looking around does not wait for a step: it reaches the camera in the frame it was made in.
        if input.context == .world {
            camera.look(input.lookRadians)
            camera.zoom(input.zoom)
        }
        var footsteps: [Footstep] = []
        for _ in 0..<due.steps {
            previous = snapshot
            footsteps += try step(buffer.nextTick(), in: input.context)
            followGlance()
        }

        let shown = previous.blended(with: snapshot, share: due.fraction)
        let subject = OrbitCameraRig.Subject(
            position: shown.position, facing: shown.facing, isMoving: motor.speed > 0,
            isSprinting: motor.speed > CharacterMotor.speed(of: .jog), shape: surface.cameraSubject)
        let conditions = OrbitCameraRig.Conditions(
            device: input.device, autoRecentre: settings.autoRecentre, reduceMotion: settings.reduceMotion)
        do {
            if input.context == .dialogue {
                try camera.beginDialogue(at: motor.position, facing: motor.facing,
                                         reduceMotion: settings.reduceMotion, clearance: clearance)
            }
            try camera.update(following: subject, seconds: due.restarted ? 0 : Float(frameSeconds),
                              conditions: conditions, clearance: clearance)
        } catch {
            throw .camera(error)
        }
        return PlayFrame(steps: due.steps, traveller: pose(of: shown), gaze: GazePose(turning: shown.look),
                         camera: camera.pose, footsteps: footsteps)
    }

    /// One simulation step. Every context is listed, so that a new one has to say what the traveller does in it.
    private mutating func step(_ input: TickInput, in context: InputContext) throws(PlayFault) -> [Footstep] {
        switch context {
        case .world:
            if input.pressed.contains(.cameraRecentre) { camera.recentre() }
            let travel: CharacterMotor.Step
            do {
                travel = try motor.step(command(for: input), on: surface)
            } catch {
                throw .motor(error)
            }
            return animator.advance(distance: travel.distance, speed: travel.speed, turnRate: travel.turnRate,
                                    reduceMotion: settings.reduceMotion)
        case .room, .dialogue, .cinematic, .menu, .arena:
            // Control lies elsewhere: the traveller stands where she is.
            motor.halt()
            sprinting = false
            return animator.advance(distance: 0, speed: 0, turnRate: 0, reduceMotion: settings.reduceMotion)
        }
    }

    /// One step's turn of the gaze towards the glance, in whatever context she is in.
    private mutating func followGlance() {
        guard glance.x.isFinite, glance.y.isFinite else { return }
        look += (GazeSolver.limited(glance) - look) * (1 - exp(-GazeSolver.response * CharacterMotor.stepSeconds))
    }

    private mutating func command(for input: TickInput) -> CharacterMotor.Command {
        if input.pressed.contains(.walkToggle) { walksOnKeys.toggle() }
        let moves = input.move != .zero
        switch settings.sprintMode {
        case .hold:
            sprinting = input.down.contains(.sprint)
        case .toggle:
            if input.pressed.contains(.sprint) { sprinting.toggle() }
            // Coming to a stop ends a sprint that was switched on.
            if !moves { sprinting = false }
        }
        // The stick is read against the camera: pushing it forwards is away from the lens.
        let azimuth = camera.azimuth
        let right = SIMD2(cos(azimuth), -sin(azimuth)), away = SIMD2(-sin(azimuth), -cos(azimuth))
        return CharacterMotor.Command(
            move: right * input.move.x + away * input.move.y, moveIsAnalog: input.moveIsAnalog,
            sprint: sprinting, walk: walksOnKeys)
    }

    private var snapshot: Snapshot {
        Snapshot(position: motor.position, facing: motor.facing, phase: animator.phase,
                 weight: animator.weight, lean: animator.lean, look: look)
    }

    private func pose(of shown: Snapshot) -> TravellerPose {
        TravellerPose(
            position: shown.position, facing: shown.facing, gaitPhase: shown.phase, cycle: animator.cycle,
            playbackRate: animator.playbackRate, travelWeight: shown.weight, lean: shown.lean)
    }
}

extension PlaySimulation where Surface: RestorableSurface {
    /// Where the traveller stands, in the form a save keeps.
    public var checkpoint: Surface.Checkpoint {
        surface.checkpoint(for: motor.placement)
    }
}
