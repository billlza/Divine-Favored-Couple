import Foundation
import Metal
import simd

/// The same four meshes carry the loose back lengths in both exports. The native
/// exporter appends the material slot. USD represents spaces as underscores.
/// The crown and bangs can share an atlas with the lengths, so a texture
/// alone is insufficient to decide whether to write depth.
enum HairLayers {
    private static let lengths = ["Inner cascade", "Layered black silk", "HairCards_LOD0_back", "HairCards_LOD0_flyaways"]
    // The inner sheet covers the sideburn. The outer locks blend
    // in a second slot of the same skinned mesh and use the same atlas.
    private static let native = Set(lengths.map { $0 + "_0" } + ["Falling sidelocks_1"])
    private static let back = Set(lengths.map { $0 + "_0" } + ["Silhouette Tail_0"])
    static func followsCollar(_ part: String) -> Bool { back.contains(part) }

    static let riverside = Set(lengths.map { $0.replacingOccurrences(of: " ", with: "_") })

    // Only these locks use the brow cut. The long lengths share
    // their pigment atlas but have different longitudinal UVs.
    static let forelocks = "Swept forelocks_0"

    private static let cap = "Combed crown"
    private static let nativeCap = cap + "_0"
    static let sceneCap = cap.replacingOccurrences(of: " ", with: "_")

    /// The continuous undercoat represents fibres with more directions than a
    /// single lock. Spread the reflection on that layer only. The outer locks
    /// use the same detail map and retain the narrower, moving highlights.
    static func fibreVariance(part: String) -> Float {
        part == nativeCap ? 0.543 : 0
    }

    static func readsDepthOnly(part: String, material: CharacterSurfaceMaterial) -> Bool {
        material.surface == .hair && (material.coverage == .strand || native.contains(part))
    }
}

/// One critically damped bend mode per detached lock, integrated in world space.
/// The renderer samples a single immutable set of tips for both shadow and colour.
final class ForelockWind {
    /// A sinusoidal gust shared by neighbouring locks. They have different
    /// natural frequencies, inertia and exposure, so their tips do not march
    /// together. A new pressure starts from the previous position and velocity.
    struct Mode {
        static let gustRate: Float = 7.8
        let frequency: Float
        let compliance: Float
        let response: SIMD2<Float>
        private(set) var position = SIMD3<Float>.zero
        private(set) var velocity = SIMD3<Float>.zero

        init(tip: SIMD3<Float>, fine: Bool) {
            // Phase in radians, with lateral and depth variation in bind metres.
            let phase = 54 * tip.x + 111 * tip.z
            let flex = 0.5 + 0.5 * sin(2.6 * phase)
            let temple = simd_smoothstep(Float(0.035), 0.070, abs(tip.x))
            let exposure = (fine ? Float(0.0065) : 0.0046) * (1 - 0.61 * temple)
            compliance = exposure * (0.68 + 0.32 * flex)
            frequency = (fine ? 26 : 18) - 5 * flex

            // Steady response of x'' + 2w x' + w² x = w² (1 + a sin(gt + phase)).
            let ratio = Self.gustRate / frequency
            let lagged = phase - 2 * atan(ratio)
            response = SIMD2<Float>(sin(lagged), cos(lagged)) / (1 + ratio * ratio)
        }

        mutating func advance(force: SIMD3<Float>, start: SIMD2<Float>, end: SIMD2<Float>, seconds: Float) {
            let load = force * compliance
            let x = position - load * (1 + simd_dot(response, start))
            let v = velocity - load * (Self.gustRate * derivative(start))
            let c = v + frequency * x
            let decay = exp(-frequency * seconds)
            position = load * (1 + simd_dot(response, end)) + decay * (x + seconds * c)
            velocity = load * (Self.gustRate * derivative(end)) + decay * (v - frequency * seconds * c)
        }

        private func derivative(_ wave: SIMD2<Float>) -> Float {
            response.y * wave.x - response.x * wave.y
        }
    }

    // The centre, back and sleeves can occupy vertex IDs between the two
    // parts. An empty slot pins them and the inner veil to the authored rig.
    let range: SIMD2<UInt32>
    let slots: MTLBuffer
    private(set) var tips: [SIMD4<Float>]
    private var modes: [Mode]
    private var phase: Double = 0

    init?(hair: MeshData, device: MTLDevice) throws {
        let fine = "Loose bangs_0"
        let parts = hair.submeshes.filter { $0.id == HairLayers.forelocks || $0.id == fine }
        // Older outfits have no separate front layers.
        guard !parts.isEmpty else { return nil }
        let vertices = UnsafeRawBufferPointer(start: hair.vertices.contents(), count: hair.vertices.length)
        let indices = UnsafeRawBufferPointer(start: hair.indices.contents(), count: hair.indices.length)
        func point(_ index: Int) -> CharacterVertex {
            vertices.loadUnaligned(fromByteOffset: index * CharacterVertex.stride, as: CharacterVertex.self)
        }
        var assignments = [Int: UInt8]()
        var springs = [Mode]()
        var packet = [SIMD4<Float>.zero]
        for part in parts {
            let isFine = part.id == fine
            let corners = (part.indexStart..<(part.indexStart + part.indexCount)).map {
                Int(indices.loadUnaligned(fromByteOffset: $0 * MemoryLayout<UInt32>.stride, as: UInt32.self))
            }
            for lock in Self.components(corners) {
                // The inner strips use cropped atlas lanes, V <= .74. The
                // two temple fans begin below the part, over the ears. Hold
                // both layers still to maintain continuous scalp coverage.
                guard let tip = lock.map({ point($0).position }).min(by: { $0.y < $1.y }) else { continue }
                if !isFine && !lock.contains(where: { point($0).uv.y > 0.90 && point($0).position.z > -0.045 }) {
                    continue
                }
                // A byte per vertex and at most 4 KiB of inline tip data.
                guard let slot = UInt8(exactly: packet.count) else {
                    throw CharacterNativePackage.PackageError.invalid("forelock wind guide budget")
                }
                for id in lock {
                    guard assignments.updateValue(slot, forKey: id) == nil else {
                        throw CharacterNativePackage.PackageError.invalid("overlapping forelock wind guides")
                    }
                }
                springs.append(Mode(tip: tip, fine: isFine))
                packet.append(SIMD4<Float>(0, 0, 0, tip.y))
            }
        }
        guard let first = assignments.keys.min(), let last = assignments.keys.max(),
              let buffer = device.makeBuffer(length: last - first + 1, options: .storageModeShared) else {
            throw CharacterNativePackage.PackageError.invalid("forelock wind allocation")
        }
        let bytes = buffer.contents().bindMemory(to: UInt8.self, capacity: buffer.length)
        bytes.initialize(repeating: 0, count: buffer.length)
        for (index, slot) in assignments { bytes[index - first] = slot }
        slots = buffer
        range = SIMD2(UInt32(first), UInt32(last + 1))
        tips = packet
        modes = springs
    }

    /// Split by triangle connectivity once at load. Do not assume a vertex
    /// order, a particular starting index, or an unchanged card resolution.
    private static func components(_ indices: [Int]) -> [[Int]] {
        var parent = [Int: Int]()
        func root(_ id: Int) -> Int {
            var p = id
            while let next = parent[p] { p = next }
            if p != id { parent[id] = p }
            return p
        }
        for start in stride(from: 0, to: indices.count, by: 3) {
            let a = root(indices[start])
            for index in (start + 1)...(start + 2) {
                let b = root(indices[index])
                if b != a { parent[b] = a }
            }
        }
        var result = [Int: [Int]]()
        for id in Set(indices).sorted() { result[root(id), default: []].append(id) }
        return result.keys.sorted().compactMap { result[$0] }
    }

    func advance(force: SIMD3<Float>, turbulence: Float, seconds: Float) {
        guard seconds.isFinite, seconds > 0 else { return }
        // The slowest mode decays by exp(-13) in a second. A long pause
        // needs no unbounded catch-up loop or large position extrapolation.
        let dt = min(1, seconds)
        func wave(_ angle: Double) -> SIMD2<Float> {
            SIMD2<Float>(Float(cos(angle)), Float(sin(angle))) * turbulence
        }
        let start = wave(phase)
        phase = (phase + Double(Mode.gustRate) * Double(seconds)).truncatingRemainder(dividingBy: 2 * .pi)
        let end = wave(phase)
        let pressure = force / max(1, simd_length(force))
        for index in modes.indices {
            modes[index].advance(force: pressure, start: start, end: end, seconds: dt)
            let motion = modes[index].position
            // Displacement is limited to the clearance over the brow.
            let tip = motion * (0.008 / max(0.008, simd_length(motion)))
            tips[index + 1] = SIMD4(tip, tips[index + 1].w)
        }
    }
}
