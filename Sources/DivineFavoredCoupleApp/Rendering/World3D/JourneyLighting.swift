import Foundation
import simd

/// Illumination in scene metres. The point lights have RGB in common and
/// individual power in .w. Small neighbouring lamps fade into the light bake.
struct JourneyLighting: Decodable, Sendable {
    let sun: SIMD3<Float>
    let light, fill, air, sky: SIMD3<Float>
    let extinction: Float
    let centre: SIMD3<Float>
    let span: SIMD3<Float>
    let glow: SIMD3<Float>
    let lamps: [SIMD4<Float>]

    func validate() throws {
        func valid(_ value: SIMD3<Float>, within limits: ClosedRange<Float>) -> Bool {
            limits.contains(value.x) && limits.contains(value.y) && limits.contains(value.z)
        }
        guard abs(simd_length(sun) - 1) < 0.001, sun.y > 0.04,
              valid(light, within: 0...12), valid(fill, within: 0...4),
              valid(air, within: 0...2), valid(sky, within: 0...4),
              valid(glow, within: 0...4), (0.0001...0.15).contains(extinction),
              valid(centre, within: -1000...1000), valid(span, within: 5...1200),
              lamps.count <= 192, lamps.allSatisfy({
                  valid(SIMD3($0.x, $0.y, $0.z), within: -1000...1000) && (0.01...180).contains($0.w)
              }) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
    }

    // Matches JourneyLight in the walking shader. Keep this a plain value:
    // setFragmentBytes copies it for the frame, including the eight lamps.
    struct Uniforms {
        var key: SIMD4<Float> = .zero
        var fill: SIMD4<Float> = .zero
        var air: SIMD4<Float> = .zero
        var sky: SIMD4<Float> = .zero
        var glow: SIMD4<Float> = .zero
        var event: SIMD4<Float> = [0, 0, 0, -1]
        var near = matrix_identity_float4x4
        var far = matrix_identity_float4x4
    }

    func uniforms(eye: SIMD3<Float>) -> Uniforms {
        var frame = Uniforms(key: SIMD4(light, 0), fill: SIMD4(fill, 1),
                             air: SIMD4(air, extinction), sky: SIMD4(sky, 1))
        // Select by proximity to the lens so rotating in place never changes
        // illumination. Taper the outer pair across the ninth-light boundary.
        let sorted = lamps.map { lamp in
            (lamp, simd_distance(SIMD3(lamp.x, lamp.y, lamp.z), eye))
        }.sorted { $0.1 < $1.1 }
        let range = sorted.count > 8 ? min(48, sorted[8].1) : 48
        var count = 0
        for (index, pair) in sorted.prefix(8).enumerated() {
            let (lamp, distance) = pair
            let fade = min(1, max(0, (range - distance) / min(8, max(0.1, range * 0.25))))
            guard fade > 0 else { break }
            var value = lamp
            value.w *= fade * fade * (3 - 2 * fade)
            if index < 4 { frame.near[index] = value } else { frame.far[index - 4] = value }
            count += 1
        }
        frame.glow = SIMD4(glow, Float(count))
        return frame
    }
}

/// Stable IDs shared by the authoring exporter and JourneySurface in Metal.
/// Scene data uses names so an unknown kind fails to decode.
enum JourneySurface: String, Decodable, Sendable, CaseIterable {
    case matter, water, stillFall, snow, foliage, lantern, silk, vortex, lava
    case flakes, petals, sparks, mist, lightning, ribbons, stars, rune, ring, shard, flags, burst
    case mountain, alpine, basalt, rebuild, seal, trace, alloy, eruption, claw, canopy, collapse, iris, assay, flame, spray

    var index: Float {
        switch self {
        case .matter: 0
        case .water: 1
        case .stillFall: 2
        case .snow: 3
        case .foliage: 4
        case .lantern: 5
        case .silk: 6
        case .vortex: 7
        case .lava: 8
        case .flakes: 9
        case .petals: 10
        case .sparks: 11
        case .mist: 12
        case .lightning: 13
        case .ribbons: 14
        case .stars: 15
        case .rune: 16
        case .ring: 17
        case .shard: 18
        case .flags: 19
        case .burst: 20
        case .mountain: 21
        case .alpine: 22
        case .basalt: 23
        case .rebuild: 24
        case .seal: 25
        case .trace: 26
        case .alloy: 27
        case .eruption: 28
        case .claw: 29
        case .canopy: 30
        case .collapse: 31
        case .iris: 32
        case .assay: 33
        case .flame: 34
        case .spray: 35
        }
    }

    var movesBeyondBounds: Bool {
        switch self {
        case .burst, .shard, .eruption, .spray, .flame, .rebuild, .seal, .trace, .claw, .collapse, .sparks, .flakes, .petals: true
        default: false
        }
    }

    var castsShadow: Bool {
        switch self {
        case .matter, .foliage, .snow, .lantern, .silk, .flags, .mountain, .alpine, .basalt, .alloy, .assay: true
        default: false
        }
    }
}
