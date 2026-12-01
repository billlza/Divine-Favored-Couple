import GameKernel

/// The travelling clips the traveller has until her running clips arrive: the bundled walking clip alone.
/// With it she walks whatever is held, because no faster gait can be shown without the feet sliding.
enum LegacyLocomotion {
    /// Metres the bundled walking clip covers in one cycle, one step with each foot: twice the widest
    /// her feet stand apart along the way, measured from the clip.
    static let walkStride: Float = 1.064
    /// Seconds per cycle: the clip's 30 frames at 30 frames per second.
    static let walkPeriod: Float = 1
    /// Where in the clip the left foot lands, which is where every travelling cycle begins: frame 22 of the 30,
    /// where the left foot is furthest forward.
    static let leftContactPhase: Float = 22 / 30

    static func walkOnly() throws(ClipError) -> LocomotionClipSet {
        try LocomotionClipSet([LocomotionClip(gait: .walk, stride: walkStride, period: walkPeriod)])
    }
}
