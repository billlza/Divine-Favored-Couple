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

    /// Match walkNormal in Metal when checking a drape target against its rest pose.
    func normal(at index: Int, in vertices: UnsafeRawBufferPointer) throws -> SIMD3<Float> {
        guard self == .painted, (0..<(vertices.count / byteCount)).contains(index)
        else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        let oct = vertices.loadUnaligned(fromByteOffset: index * byteCount, as: Painted.self).normal
        guard abs(oct.x) <= 1, abs(oct.y) <= 1 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        return Self.decodedOctahedron(oct)
    }

    private static func decodedOctahedron(_ oct: SIMD2<Float>) -> SIMD3<Float> {
        let z = 1 - abs(oct.x) - abs(oct.y)
        let edge = max(0, -z)
        return simd_normalize(SIMD3(oct.x + (oct.x >= 0 ? -edge : edge),
                                    oct.y + (oct.y >= 0 ? -edge : edge), z))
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

    /// The rectangular glass is a single, horizontal 9 × 18 cm face on
    /// the desk. Verify both triangles, their common diagonal and handedness.
    func validPhone(vertices: Data, indices: Data, range: Range<Int>) -> Bool {
        guard range.count == 6 else { return false }
        var corners = [SIMD3<Float>?](repeating: nil, count: 4)
        var triangles = [Set<Int>(), Set<Int>()]
        var winding = [SIMD2<Float>]()
        guard allCorners(vertices: vertices, indices: indices, range: range, satisfy: { corner, v in
            guard (v.uv.x == 0 || v.uv.x == 1), (v.uv.y == 0 || v.uv.y == 1) else { return false }
            let i = Int(v.uv.x) + 2 * Int(v.uv.y)
            let p = SIMD3(v.xy.x, v.xy.y, v.zOcclusion.x)
            if let previous = corners[i], previous != p { return false }
            corners[i] = p
            winding.append(v.uv)
            if corner % 3 == 2 {
                let ab = winding[1] - winding[0]
                let ac = winding[2] - winding[0]
                guard ab.x * ac.y - ab.y * ac.x == -1 else { return false }
                winding.removeAll(keepingCapacity: true)
            }
            return triangles[corner / 3].insert(i).inserted
        }), let a = corners[0], let b = corners[1], let c = corners[2], let d = corners[3] else {
            return false
        }
        let seam = triangles[0].intersection(triangles[1])
        guard seam == [0, 3] || seam == [1, 2] else { return false }
        let across = SIMD3<Float>(-0.09, 0, 0)
        let down = SIMD3<Float>(0, 0, -0.18)
        return simd_distance(b - a, across) < 0.0001 && simd_distance(c - a, down) < 0.0001
            && simd_distance(d - b, down) < 0.0001
    }

    /// Each triangle has one cross edge with a shared normal (ribbon
    /// width axis) and tangent (packed in the three half colour channels).
    func validHair(vertices: Data, indices: Data, range: Range<Int>) -> Bool {
        func component(_ half: UInt16) -> Float {
            // Painted.valid has already bounded the binary16 value to [0, 1].
            let exponent = Int(half >> 10)
            let fraction = Int(half & 1023) + (exponent == 0 ? 0 : 1024)
            return Float(sign: .plus, exponent: max(exponent, 1) - 25, significand: Float(fraction)) * 2 - 1
        }
        // First binary16 number strictly above the 0.02 coverage floor.
        let minimumCoverage: UInt16 = 0x251f
        var triangle = [Painted]()
        return allCorners(vertices: vertices, indices: indices, range: range) { corner, p in
            guard (0.00001...0.004).contains(abs(p.uv.x)), (0...1).contains(p.uv.y),
                  p.tint.w >= minimumCoverage, abs(p.normal.x) <= 1, abs(p.normal.y) <= 1 else { return false }
            let tangent = SIMD3(component(p.tint.x), component(p.tint.y), component(p.tint.z))
            guard abs(simd_length_squared(tangent) - 1) < 0.004,
                  abs(simd_dot(tangent, Self.decodedOctahedron(p.normal))) < 0.002 else { return false }
            triangle.append(p)
            if corner % 3 != 2 { return true }
            defer { triangle.removeAll(keepingCapacity: true) }
            var edges = 0
            for i in 0..<3 {
                let a = triangle[i], b = triangle[(i + 1) % 3]
                if a.uv.y != b.uv.y { continue }
                guard a.uv.x == -b.uv.x, a.normal == b.normal, a.tint == b.tint else { return false }
                // The vertex shader subtracts the signed radius along
                // this axis. Equal widths alone also accept a flipped axis.
                let delta = SIMD3(a.xy - b.xy, a.zOcclusion.x - b.zOcclusion.x)
                let expected = (a.uv.x - b.uv.x) * Self.decodedOctahedron(a.normal)
                guard simd_length(delta - expected) <= 0.000005 + 0.014 * abs(a.uv.x) else { return false }
                edges += 1
            }
            return edges == 1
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

    func handset(vertices: Data, indices: Data, range: Range<Int>, track: Int) throws -> HandsetLens {
        var positions: [SIMD3<Float>] = []
        var uv: [SIMD2<Float>] = []
        guard range.count == 6,
              allCorners(vertices: vertices, indices: indices, range: range, satisfy: { _, v in
                  positions.append(SIMD3(v.xy.x, v.xy.y, v.zOcclusion.x))
                  uv.append(v.uv)
                  return true
              }) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        return try HandsetLens(track: track, positions: positions, uv: uv)
    }

    func wristMirror(vertices: Data, indices: Data, range: Range<Int>, track: Int) throws -> WristMirror {
        var corners: [WristMirror.Corner] = []
        guard range.count <= 49_152, allCorners(vertices: vertices, indices: indices, range: range, satisfy: { _, v in
            corners.append((SIMD3(v.xy.x, v.xy.y, v.zOcclusion.x), v.uv))
            return true
        }) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        return try WristMirror(track: track, corners: corners)
    }

    static let aperturePadding: Float = 0.001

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
        return SIMD4(centre, span.x * 0.5 + Self.aperturePadding)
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
