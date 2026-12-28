import GameKernel
import simd

/// What one draw shows: when it is, where the traveller stands, the lens and the scene around her.
///
/// The renderer keeps no clock and no camera of its own; everything that moves in the picture comes from here.
/// It holds the scene's GPU buffers, so it stays with the main actor that made it.
struct WorldFrame {
    /// Where the traveller is drawn.
    struct Figure: Equatable {
        /// World position of the soles.
        var position: SIMD3<Float>
        /// Yaw in radians: 0 faces -z and a positive angle turns towards +x.
        var facing: Float
        /// Height of the ground her shadow lies on.
        var ground: Float
        var stride: SIMD2<Float> = .zero
        var chapterStroke: SwordMoment?
    }

    /// Counts the frames from 1.
    let ordinal: Int
    /// Seconds since the previous frame, as the display measured them.
    let interval: Double
    /// Seconds the ambience advanced by in this frame; 0 while it holds.
    let ambienceSeconds: Float
    /// Seconds of ambience so far, which every shader's time follows.
    let ambienceTime: Double
    let figure: Figure
    let camera: CameraPose
    let projection: CameraProjection
    /// The road's authored scene; nil in the arena.
    let scene: CangyunRuntimeScene?
    let godRays: RenderState.GodRayRenderState
    /// Whether the picture keeps still where it would otherwise move by itself.
    let reduceMotion: Bool
    var performance: ChapterPerformance? = nil

    var showsTraveller: Bool { !camera.atEyeLevel && scene?.route?.isObserver != true }
    var showsHeroine: Bool {
        if scene?.route == .arrayEdge {
            let age = performance?.phase(reduceMotion: reduceMotion)?.originAndAge.w ?? 0
            return age < RidgeCast.change
        }
        return showsTraveller || scene?.route?.hasIndependentHeroine == true
    }

    /// World to clip space for a picture `aspect` times as wide as it is high.
    func viewProjection(aspect: Float) throws(CameraFault) -> simd_float4x4 {
        try projection.matrix(fieldOfView: camera.fieldOfView, aspect: aspect) * camera.viewMatrix()
    }
}

extension WorldFrame.Figure {
    init(traveller: TravellerPose) {
        self.init(position: traveller.position, facing: traveller.facing, ground: traveller.position.y)
        stride = SIMD2(traveller.gaitPhase, traveller.travelWeight)
    }
}

/// The time the world's ambience runs on: wind, fog, foliage, particles, the character's rig and every shader.
///
/// It runs with the frames while the ambience runs, by no more in one frame than the simulation catches up on,
/// and not at all across a stall or for an interval that is not a duration.
struct AmbienceClock: Equatable {
    /// The most one frame advances the ambience by.
    static let longestStep = Double(FixedStepClock.maximumStepsPerFrame) * FixedStepClock.stepSeconds

    /// Seconds of ambience so far.
    private(set) var time: Double = 0

    /// Accounts for one frame and returns the seconds the ambience advanced by.
    mutating func advance(by interval: Double, running: Bool) -> Double {
        guard running, interval.isFinite, interval > 0, interval <= FixedStepClock.longestInterval else { return 0 }
        let seconds = min(interval, Self.longestStep)
        time += seconds
        return seconds
    }
}
