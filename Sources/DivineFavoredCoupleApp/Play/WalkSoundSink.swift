import GameKernel

/// What the ground under the traveller's feet is made of, as her footsteps sound on it.
enum Ground: Equatable, Sendable {
    /// The forest floor before the town gate.
    case soil
    /// The town's paving past it.
    case stone
}

/// Ground contacts and timed scene actions are sent in presentation order.
@MainActor
protocol WalkSoundSink {
    func sound(_ effect: ChapterPerformance.Sound)
    func sound(_ footstep: Footstep, on ground: Ground)
}
