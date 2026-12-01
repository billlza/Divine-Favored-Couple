import GameKernel

/// What the ground under the traveller's feet is made of, as her footsteps sound on it.
enum Ground: Equatable, Sendable {
    /// The forest floor before the town gate.
    case soil
    /// The town's paving past it.
    case stone
}

/// Where the footsteps of play are heard. The session hands it every foot that lands, in the frame it lands in and
/// in the order the feet land.
@MainActor
protocol FootstepSink {
    func sound(_ footstep: Footstep, on ground: Ground)
}
