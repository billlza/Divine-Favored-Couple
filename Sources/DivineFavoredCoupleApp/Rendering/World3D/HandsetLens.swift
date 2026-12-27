import GameKernel
import simd

/// The bezel and its two triangles belong to one rigid gimbal. Its UVs
/// fix the camera's roll as well as its forward direction and centre.
struct HandsetLens {
    let track: Int
    let centre, right, up, forward: SIMD3<Float>
    var aperture: SIMD4<Float> { SIMD4(centre, 0.084) }

    struct View {
        let eye: SIMD3<Float>
        let projection: simd_float4x4
    }

    init(track: Int, positions: [SIMD3<Float>], uv: [SIMD2<Float>]) throws {
        typealias Failure = CangyunRuntimeScene.LoadError
        guard track >= 0, positions.count == 6, uv.count == 6 else { throw Failure.invalidAsset }
        var corners = [Int: SIMD3<Float>]()
        var counts = [Int](repeating: 0, count: 4)
        for i in uv.indices {
            let coord = uv[i]
            guard (coord.x == 0 || coord.x == 1), (coord.y == 0 || coord.y == 1) else { throw Failure.invalidAsset }
            let key = Int(coord.x) + Int(coord.y) * 2
            if let previous = corners[key], simd_distance(previous, positions[i]) > 0.00001 {
                throw Failure.invalidAsset
            }
            corners[key] = positions[i]
            counts[key] += 1
        }
        guard let tl = corners[0], let tr = corners[1], let bl = corners[2], let br = corners[3],
              counts[0] == counts[3], counts[1] == counts[2],
              abs(simd_distance(tl, tr) - 0.144) < 0.0001, abs(simd_distance(tl, bl) - 0.081) < 0.0001,
              simd_distance(tr - tl, br - bl) < 0.0001 else { throw Failure.invalidAsset }
        let x = simd_normalize(tr - tl), y = simd_normalize(tl - bl)
        guard abs(simd_dot(x, y)) < 0.0001, y.y > 0.94 else { throw Failure.invalidAsset }
        let front = simd_normalize(simd_cross(x, y))
        for i in [0, 3] {
            let winding = simd_cross(positions[i+1] - positions[i], positions[i+2] - positions[i])
            guard abs(simd_dot(winding, front) - 0.144 * 0.081) < 0.00001 else { throw Failure.invalidAsset }
        }
        self.track = track
        centre = 0.5 * (tl + br)
        right = x
        up = y
        forward = front
    }

    func facing(eye: SIMD3<Float>, pose: simd_float4x4) -> Bool {
        let p = pose * SIMD4(centre, 1)
        let d = pose * SIMD4(forward, 0)
        return simd_dot(SIMD4(eye, 1) - p, d) > 0
    }

    /// The camera module is 4.5 mm above the top edge. Its own axes
    /// maintain the physical roll, even when the presenter leans over.
    func view(pose: simd_float4x4) throws(CameraFault) -> View {
        let origin = centre + up * 0.045 + forward * 0.00097
        let moved = pose * SIMD4(origin, 1)
        let eye = SIMD3(moved.x, moved.y, moved.z)
        func movedAxis(_ axis: SIMD3<Float>) -> SIMD3<Float> {
            let v = pose * SIMD4(axis, 0)
            return SIMD3(v.x, v.y, v.z)
        }
        func row(_ axis: SIMD3<Float>) -> SIMD4<Float> { SIMD4(axis, -simd_dot(axis, eye)) }
        let view = simd_float4x4(rows: [row(-movedAxis(right)), row(movedAxis(up)), row(-movedAxis(forward)), [0,0,0,1]])
        let lens = try CameraProjection.outdoor.matrix(fieldOfView: 46.5, aspect: 16.0 / 9.0)
        return View(eye: eye, projection: lens * view)
    }
}
