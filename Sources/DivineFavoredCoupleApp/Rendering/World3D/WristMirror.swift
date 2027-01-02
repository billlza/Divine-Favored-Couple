import simd

/// The Yang mirror is attached to the same wrist as the hook and handle.
/// Recover its aperture from the rim in bind space. The engraved face has
/// a shallow crown, so use its rim plane for the off-axis capture and its
/// actual normals for the highlights.
struct WristMirror {
    typealias Corner = (position: SIMD3<Float>, uv: SIMD2<Float>)

    let track: Int
    let centre: SIMD3<Float>
    let right: SIMD3<Float>
    let up: SIMD3<Float>
    let radius: Float
    private static let sag: Float = 0.00317

    var aperture: SIMD4<Float> { SIMD4(centre, radius + Self.sag + WalkVertexLayout.aperturePadding) }

    init(track: Int, corners: [Corner]) throws {
        typealias Failure = CangyunRuntimeScene.LoadError
        // Three non-collinear rim points determine the circular chart,
        // independently of the initial rotation of the hand.
        func chart(_ corner: Corner) -> SIMD2<Float> {
            (corner.uv - 0.5) * SIMD2<Float>(2, -2)
        }
        let border = corners.filter { abs(simd_length_squared(chart($0)) - 1) < 0.00001 }
        guard track >= 0, corners.count.isMultiple(of: 3),
              let a = border.max(by: { $0.uv.x < $1.uv.x }),
              let b = border.max(by: { $0.uv.y < $1.uv.y }),
              let c = border.min(by: { $0.uv.y < $1.uv.y }) else { throw Failure.invalidAsset }
        let u = chart(b) - chart(a), v = chart(c) - chart(a)
        let det = u.x * v.y - u.y * v.x
        guard abs(det) > 1.3 else { throw Failure.invalidAsset }
        let first = b.position - a.position, second = c.position - a.position
        let across = (first * v.y - second * u.y) / det
        let vertical = (second * u.x - first * v.x) / det
        let radius = simd_length(across)
        guard (0.1169...0.1171).contains(radius), abs(simd_length(vertical) - radius) < 0.00001,
              abs(simd_dot(across, vertical)) < 0.000003 else { throw Failure.invalidAsset }
        let right = across / radius
        let front = simd_normalize(simd_cross(right, vertical))
        let up = simd_cross(front, right)
        let centre = a.position - chart(a).x * across - chart(a).y * vertical
        var area = 0.0
        for i in corners.indices {
            let uv = chart(corners[i])
            let r2 = simd_length_squared(uv)
            let flat = centre + uv.x * across + uv.y * vertical
            let point = flat + Self.sag * (1 - r2) * front
            guard r2 <= 1.00001, simd_distance(point, corners[i].position) < 0.00002 else {
                throw Failure.invalidAsset
            }
            if i.isMultiple(of: 3) {
                let p = chart(corners[i+1]) - uv
                let q = chart(corners[i+2]) - uv
                let cross = p.x * q.y - q.x * p.y
                guard cross > 0 else { throw Failure.invalidAsset }
                area += 0.5 * Double(cross)
            }
        }
        guard abs(area - Double.pi) < 0.002 else { throw Failure.invalidAsset }
        self.track = track
        self.centre = centre
        self.right = right
        self.up = up
        self.radius = radius
    }

    func view(from eye: SIMD3<Float>, pose: simd_float4x4) -> SceneCapture? {
        func transform(_ v: SIMD3<Float>, _ w: Float) -> SIMD3<Float> {
            let p = pose * SIMD4(v, w)
            return [p.x, p.y, p.z]
        }
        return SceneCapture.reflection(from: eye, centre: transform(centre, 1),
                                       right: transform(right, 0), up: transform(up, 0),
                                       radius: radius, clearance: Self.sag + 0.001)
    }
}
