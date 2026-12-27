/// How ground a lens can be held over answers a camera probe.
public enum SurfaceClearance {
    /// Metres a lens keeps above the ground.
    public static let groundMargin: Float = 0.4
    /// No camera boom is longer than this many metres: a longer probe is not one a camera makes.
    public static let longestProbe: Float = 100
    /// Metres between the points a probe is tested at before the first blocked one is narrowed down.
    static let sampleSpacing: Float = 0.05
    /// Halvings that narrow a blocked sample down to the free distance: 0.05 m / 2¹⁶ is under a micrometre.
    static let narrowings = 16
}

/// Ground a camera lens can be held over. A lens keeps its own radius from the ground's edges, not the
/// radius of the body it follows: a body standing against an edge still has a lens's room beside it.
///
/// Points are world ground coordinates: the first component is the world's x and the second its z.
public protocol LensGround {
    /// The height of the ground under a lens centred over `point`, or nil where there is no room for one:
    /// off the ground, or nearer its edges than `OrbitCameraRig.cameraRadius`.
    func lensGroundHeight(at point: SIMD2<Float>) -> Float?

    /// Maximum centre height under a roof or lintel. Outdoors the sky is open.
    func lensCeiling(at point: SIMD2<Float>) -> Float?
}

extension LensGround {
    public func lensCeiling(at point: SIMD2<Float>) -> Float? { nil }

    /// The free distance along `probe`: how far a lens can travel from its origin while it stays over this
    /// ground and at least `SurfaceClearance.groundMargin` above it. Its whole reach when nothing is in the way.
    ///
    /// A probe that is not made of finite numbers, whose reach is not positive or longer than
    /// `SurfaceClearance.longestProbe`, or whose origin has no room for a lens, finds no room at all.
    public func cameraClearance(_ probe: CameraProbe) -> Float {
        let origin = probe.origin, direction = probe.direction, reach = probe.reach
        guard [origin.x, origin.y, origin.z, direction.x, direction.y, direction.z, reach].allSatisfy(\.isFinite),
              reach > 0, reach <= SurfaceClearance.longestProbe, admitsLens(at: origin) else { return 0 }
        let samples = Int((reach / SurfaceClearance.sampleSpacing).rounded(.up))
        var free: Float = 0
        for sample in 1...samples {
            let distance = sample == samples ? reach : Float(sample) * SurfaceClearance.sampleSpacing
            guard admitsLens(at: origin + direction * distance) else {
                var blocked = distance
                for _ in 0..<SurfaceClearance.narrowings {
                    let middle = (free + blocked) / 2
                    if admitsLens(at: origin + direction * middle) { free = middle } else { blocked = middle }
                }
                return free
            }
            free = distance
        }
        return reach
    }

    private func admitsLens(at point: SIMD3<Float>) -> Bool {
        let position = SIMD2(point.x, point.z)
        guard let floor = lensGroundHeight(at: position),
              point.y >= floor + SurfaceClearance.groundMargin else { return false }
        guard let ceiling = lensCeiling(at: position) else { return true }
        return point.y <= ceiling
    }
}
