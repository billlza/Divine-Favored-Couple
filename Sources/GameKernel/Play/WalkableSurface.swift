import Foundation
import simd

/// Where a body stands and which way it faces.
public struct SurfacePlacement: Equatable, Sendable {
    /// World position of the soles: x, y up, z.
    public var position: SIMD3<Float>
    /// Yaw in radians: 0 faces -z and a positive angle turns towards +x.
    public var facing: Float

    public init(position: SIMD3<Float>, facing: Float) {
        self.position = position
        self.facing = facing
    }
}

/// Ground a body can stand on and move across.
///
/// Points are world ground coordinates: the first component is the world's x and the second its z.
public protocol WalkableSurface: Sendable {
    /// The lens follows the person outdoors, or occupies a checked eye point in tight quarters.
    var cameraSubject: OrbitCameraRig.Subject.Shape { get }

    /// Whether a body centred on `point` stands on the surface.
    func isWalkable(_ point: SIMD2<Float>) -> Bool

    /// The height of the ground under `point`, or nil where there is none.
    func groundHeight(at point: SIMD2<Float>) -> Float?

    /// Where a body at `start` arrives when it tries to move by `displacement`. It slides along edges and
    /// stops at the ends of the surface; from a start outside the surface, or by a displacement that is
    /// not finite, it does not move.
    func resolveMove(from start: SIMD2<Float>, by displacement: SIMD2<Float>) -> SIMD2<Float>
}

extension WalkableSurface {
    public var cameraSubject: OrbitCameraRig.Subject.Shape { .traveller }
}

/// Ground whose standing places a save keeps as they are, so that play resumes where the body stood.
///
/// Ground that resumes elsewhere, such as a room whose scenes start from named spawn points, is a
/// `WalkableSurface` alone.
public protocol RestorableSurface: WalkableSurface {
    /// A position on this surface in the form a save keeps.
    associatedtype Checkpoint: Sendable

    /// The standing place a saved position describes. Throws if it does not lie on this surface.
    func placement(for checkpoint: Checkpoint) throws -> SurfacePlacement

    /// The saved form of a standing place.
    func checkpoint(for placement: SurfacePlacement) -> Checkpoint
}
