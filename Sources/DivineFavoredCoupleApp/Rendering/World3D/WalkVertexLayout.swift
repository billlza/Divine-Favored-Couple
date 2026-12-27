import Foundation
import Metal
import simd

/// The Blender exporter and all three draw passes use the same record.
/// In v3 the tint alone changes width. The GPU widens it to float4 on fetch.
enum WalkVertexLayout {
    case legacy, painted

    init(version: Int) throws {
        switch version {
        case 1, 2: self = .legacy
        case 3: self = .painted
        default: throw CangyunRuntimeScene.LoadError.invalidAsset
        }
    }

    private struct Painted {
        let xy, zOcclusion, uv, normal: SIMD2<Float>
        let tint: SIMD4<UInt16>

        var valid: Bool {
            // The exporter emits nonnegative binary16, including canonical positive zero.
            // These bit patterns are ordered, with 0x3c00 representing 1. This works
            // on Intel as well, where Float16 is unavailable as a Swift SIMD scalar.
            xy.x.isFinite && xy.y.isFinite && zOcclusion.x.isFinite && (0...1).contains(zOcclusion.y)
                && uv.x.isFinite && uv.y.isFinite && normal.x.isFinite && normal.y.isFinite
                && tint.max() <= 0x3c00
        }
    }

    var byteCount: Int {
        switch self {
        case .legacy: MemoryLayout<WorldMeshVertex>.stride
        case .painted: MemoryLayout<Painted>.stride
        }
    }

    var descriptor: MTLVertexDescriptor {
        let layout = WorldMeshVertex.descriptor
        layout.layouts[0].stride = byteCount
        layout.attributes[2].format = self == .painted ? .half4 : .float4
        layout.attributes[3].format = .float2
        layout.attributes[3].offset = 24 // v2 uses the two spare floats before the tint.
        layout.attributes[4].format = .float
        layout.attributes[4].offset = 12 // v3 uses the padding after XYZ for ambient occlusion.
        return layout
    }

    func valid(_ bytes: Data) -> Bool {
        let size = byteCount
        guard !bytes.isEmpty, bytes.count.isMultiple(of: size) else { return false }
        return bytes.withUnsafeBytes { raw in
            switch self {
            case .legacy:
                return raw.bindMemory(to: Float.self).allSatisfy(\.isFinite)
            case .painted:
                for offset in stride(from: 0, to: raw.count, by: size) {
                    guard raw.loadUnaligned(fromByteOffset: offset, as: Painted.self).valid else { return false }
                }
                return true
            }
        }
    }

    private func allCorners(vertices: Data, indices: Data, range: Range<Int>,
                            satisfy: (Int, Painted) -> Bool) -> Bool {
        guard self == .painted, range.lowerBound >= 0, range.upperBound <= indices.count / 4,
              !range.isEmpty, range.count.isMultiple(of: 3) else { return false }
        let size = byteCount
        return vertices.withUnsafeBytes { raw in
            indices.withUnsafeBytes { source in
                for (corner, i) in range.enumerated() {
                    let index = Int(source.loadUnaligned(fromByteOffset: i * 4, as: UInt32.self))
                    guard index < raw.count / size else { return false }
                    let vertex = raw.loadUnaligned(fromByteOffset: index * size, as: Painted.self)
                    guard vertex.valid, satisfy(corner, vertex) else { return false }
                }
                return true
            }
        }
    }

    /// The pool UVs are distances in metres from the impact, in Blender's XY
    /// plane. After export +Y points down Metal's -Z. Every corner must agree.
    func springImpact(vertices: Data, indices: Data, range: Range<Int>) throws -> SIMD3<Float> {
        var centre: SIMD3<Float>?
        let valid = allCorners(vertices: vertices, indices: indices, range: range) { _, point in
            let projected = SIMD3(point.xy.x - point.uv.x, point.xy.y, point.zOcclusion.x + point.uv.y)
            guard projected.x.isFinite, projected.z.isFinite else { return false }
            if let centre { return simd_distance_squared(centre, projected) <= 1e-6 }
            centre = projected
            return true
        }
        guard valid, let centre else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        return centre
    }

    func bounds(vertices: Data, indices: Data, range: Range<Int>) throws -> WalkBounds {
        var result = WalkBounds()
        let valid = allCorners(vertices: vertices, indices: indices, range: range) { _, vertex in
            result.include(SIMD3(vertex.xy.x, vertex.xy.y, vertex.zOcclusion.x))
            return true
        }
        guard valid else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        return result
    }

    /// One vertical disk in world space. A reflected or collapsed UV chart
    /// would still pass ordinary vertex/normal checks.
    func aperture(vertices: Data, indices: Data, range: Range<Int>, diameter: ClosedRange<Float>) throws -> SIMD4<Float> {
        let box = try bounds(vertices: vertices, indices: indices, range: range)
        let centre = (box.low + box.high) * 0.5
        let span = box.high - box.low
        guard diameter.contains(span.x), abs(span.x - span.y) < 0.001, span.z < 0.001,
              allCorners(vertices: vertices, indices: indices, range: range, satisfy: { _, vertex in
                  let uv = (vertex.xy - SIMD2(centre.x, centre.y)) / SIMD2(span.x, -span.y)
                  return simd_length_squared(uv) <= 0.25001 && simd_distance(vertex.uv, uv + 0.5) < 0.0001
              }) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        return SIMD4(centre, span.x * 0.5 + 0.001)
    }

    /// Both arcs share a hinge and axis. On this untextured batch only, the
    /// fourth half carries the closed-pose occlusion instead of a stain weight.
    func validLids(vertices: Data, indices: Data, range: Range<Int>, hinge: SIMD3<Float>, yaw: Float) -> Bool {
        var upper = false, lower = false
        var lightest = UInt16.max, darkest = UInt16.min
        let valid = allCorners(vertices: vertices, indices: indices, range: range) { _, vertex in
            let p = SIMD3(vertex.xy.x, vertex.xy.y, vertex.zOcclusion.x)
            let sweep = vertex.uv.x
            guard simd_distance(p, hinge) <= 0.08, abs(sweep) < 1.25,
                  abs(vertex.uv.y - yaw) <= 1e-6 else { return false }
            upper = upper || sweep > 0.05
            lower = lower || sweep < -0.05
            lightest = min(lightest, vertex.tint.w)
            darkest = max(darkest, vertex.tint.w)
            return true
        }
        return valid && lower && upper && lightest < darkest
    }

    /// The three corners must refer to one atlas tile, even across the dry bank.
    func validWater(vertices: Data, indices: Data, range: Range<Int>) -> Bool {
        var tiles = Set<SIMD2<Float>>()
        var centre: SIMD2<Float> = .zero
        let valid = allCorners(vertices: vertices, indices: indices, range: range) { corner, vertex in
            let uv = vertex.uv
            if corner.isMultiple(of: 3) {
                guard [0.125, 0.375, 0.625, 0.875].contains(uv.x), uv.y == 0.25 || uv.y == 0.75 else { return false }
                tiles.insert(uv)
                centre = uv
            }
            return centre == uv
        }
        return valid && tiles.count == 8
    }
}
