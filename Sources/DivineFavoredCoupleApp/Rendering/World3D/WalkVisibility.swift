import simd

/// World-space bounds for the repeated groves, computed once at load.
/// The static sun pass still receives every placement, including off-camera trees.
struct WalkBounds {
    private(set) var low = SIMD3<Float>(repeating: .infinity)
    private(set) var high = SIMD3<Float>(repeating: -.infinity)

    mutating func include(_ position: SIMD3<Float>) {
        low = simd_min(low, position)
        high = simd_max(high, position)
    }

    func sphere(placement: simd_float4x4, wind: Float) throws -> SIMD4<Float> {
        guard (0...1).contains(wind) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        let centre = placement * SIMD4((high + low) * 0.5, 1)
        let half = (high - low) * 0.5
        let x = simd_abs(placement.columns.0) * half.x
        let y = simd_abs(placement.columns.1) * half.y
        let z = simd_abs(placement.columns.2) * half.z
        let extent = x + y + z
        // The wind displacement in walkSurfaceVertex is at most
        // length((0.028, -0.044)) * 1.37 metres after placement.
        let radius = simd_length(SIMD3(extent.x, extent.y, extent.z)) + wind * 0.072 + 0.01
        guard centre.x.isFinite, centre.y.isFinite, centre.z.isFinite, radius.isFinite else {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        return SIMD4(centre.x, centre.y, centre.z, radius)
    }
}

/// Group neighbouring trees once. Whole groups share ranges in the same model
/// buffer, so a visible interval can be submitted directly, without a gather.
struct WalkGrove {
    let range: Range<Int>
    let sphere: SIMD4<Float>

    /// A singleton mesh can span a whole valley. Neighbouring triangles
    /// are already contiguous in the authored index buffer. Keep their
    /// order (including winding), and bound the very same corner ranges.
    static func sections(indices: Range<Int>, placement: simd_float4x4, wind: Float, travel: Float,
                         measure: (Range<Int>) throws -> WalkBounds) throws -> [WalkGrove] {
        let stride = 3 * 1536
        guard indices.lowerBound >= 0, indices.lowerBound.isMultiple(of: 3), indices.count.isMultiple(of: 3),
              travel.isFinite, travel >= 0 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        guard indices.count >= 2 * stride else { return [] }
        var result = [WalkGrove]()
        var start = indices.lowerBound
        while start < indices.upperBound {
            let end = start + min(stride, indices.upperBound - start)
            let range = start..<end
            var sphere = try measure(range).sphere(placement: placement, wind: wind)
            sphere.w += travel
            guard sphere.w.isFinite else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            result.append(WalkGrove(range: range, sphere: sphere))
            start = end
        }
        return result
    }

    static func partition(_ transforms: inout [simd_float4x4], bounds: WalkBounds, wind: Float) throws -> [WalkGrove] {
        guard !transforms.isEmpty else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        let spheres = try transforms.map { try bounds.sphere(placement: $0, wind: wind) }
        let origins = spheres.map { SIMD3($0.x, $0.y, $0.z) }
        var order = Array(transforms.indices)
        var groups: [WalkGrove] = []
        func split(_ range: Range<Int>) throws {
            var box = WalkBounds()
            for index in order[range] { box.include(origins[index]) }
            if range.count > 12 {
                let span = box.high - box.low
                let axis = span.x >= span.z ? 0 : 2
                order[range].sort { origins[$0][axis] < origins[$1][axis] }
                let middle = range.lowerBound + range.count / 2
                try split(range.lowerBound..<middle)
                try split(middle..<range.upperBound)
            } else {
                let centre = box.low * 0.5 + box.high * 0.5
                var radius: Float = 0
                for index in order[range] {
                    radius = max(radius, simd_distance(centre, origins[index]) + spheres[index].w)
                }
                guard radius.isFinite else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                groups.append(WalkGrove(range: range, sphere: SIMD4(centre, radius)))
            }
        }
        try split(transforms.indices)
        transforms = order.map { transforms[$0] }
        return groups
    }
}

struct WalkFrustum {
    // Metal clip space has -w...w in X and Y, and 0...w in Z.
    private let left, right, bottom, top, near, far: SIMD4<Float>

    init(_ projection: simd_float4x4) {
        let (x, y, z, w) = projection.transpose.columns
        func plane(_ coefficients: SIMD4<Float>) -> SIMD4<Float> {
            let length = simd_length(SIMD3(coefficients.x, coefficients.y, coefficients.z))
            // A projection with a far plane at infinity imposes no far limit.
            return length > 0 ? coefficients / length : .zero
        }
        left = plane(w + x)
        right = plane(w - x)
        bottom = plane(w + y)
        top = plane(w - y)
        near = plane(z)
        far = plane(w - z)
    }

    /// Reject a long, thin surface only when an entire box lies behind
    /// one clip plane. A sphere around a river often contains the whole road.
    func intersects(_ bounds: WalkBounds) -> Bool {
        let centre = SIMD4((bounds.high + bounds.low) * 0.5, 1)
        let extent = SIMD4((bounds.high - bounds.low) * 0.5, 0)
        func visible(_ plane: SIMD4<Float>) -> Bool {
            simd_dot(centre, plane) + simd_dot(extent, simd_abs(plane)) >= 0
        }
        return visible(left) && visible(right) && visible(top) && visible(bottom) && visible(near) && visible(far)
    }

    func intersects(_ sphere: SIMD4<Float>) -> Bool {
        let p = SIMD4(sphere.x, sphere.y, sphere.z, 1)
        let edge = -sphere.w
        return simd_dot(left, p) >= edge && simd_dot(right, p) >= edge
            && simd_dot(bottom, p) >= edge && simd_dot(top, p) >= edge
            && simd_dot(near, p) >= edge && simd_dot(far, p) >= edge
    }

    func visible(_ groups: [WalkGrove], draw: (Range<Int>) -> Void) {
        var start: Int?
        for group in groups {
            if intersects(group.sphere) {
                if start == nil { start = group.range.lowerBound }
            } else if let first = start {
                draw(first..<group.range.lowerBound)
                start = nil
            }
        }
        if let start, let last = groups.last { draw(start..<last.range.upperBound) }
    }
}
