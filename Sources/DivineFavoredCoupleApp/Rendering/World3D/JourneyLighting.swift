import Foundation
import simd

/// Meter-space point lights. Older homogeneous rigs share one RGB triplet.
/// A mixed rig supplies one linear colour per lamp in Blender export order.
struct JourneyLighting: Decodable, Sendable {
    let sun: SIMD3<Float>
    let light, fill, air, sky: SIMD3<Float>
    let extinction: Float
    let centre: SIMD3<Float>
    let span: SIMD3<Float>
    let glow: SIMD3<Float>
    let lamps: [SIMD4<Float>]
    let lampColors: [SIMD3<Float>]?
    /// Distance along the route, far edge, taper length and extinction per metre.
    let mistBank: SIMD4<Float>?
    /// Sea state controls both the visible horizon and the wave geometry.
    let swell: Float?
    /// xyz is the unit normal between the two airborne ranks. w marks
    /// the sword wave reaching the centre of the cloud bank, in seconds.
    let breach: SIMD4<Float>?
    /// Fixed leading slots for light on distant landmarks. The remaining
    /// slots follow the camera and fade at their normal distance boundary.
    let landmarkCount: Int?

    func validate() throws {
        func valid(_ value: SIMD3<Float>, within limits: ClosedRange<Float>) -> Bool {
            limits.contains(value.x) && limits.contains(value.y) && limits.contains(value.z)
        }
        if let landmarkCount, !(1...4).contains(landmarkCount) || landmarkCount > lamps.count {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        if let swell, !(0.01...1.0).contains(swell) { throw CangyunRuntimeScene.LoadError.invalidAsset }
        if let breach {
            let axis = SIMD3(breach.x, breach.y, breach.z)
            guard abs(simd_length(axis) - 1) < 0.0001, (0.1...20).contains(breach.w) else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
        }
        if let mistBank {
            guard (-1000...1000).contains(mistBank.x), (-1000...1000).contains(mistBank.y),
                  (0.1...100).contains(mistBank.z), mistBank.y - mistBank.x >= 2 * mistBank.z,
                  (0.001...2).contains(mistBank.w) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        }
        if let lampColors {
            guard lampColors.count == lamps.count,
                  lampColors.allSatisfy({ valid($0, within: 0...4) }) else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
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
        var mistBank: SIMD4<Float> = .zero
        // Radii in metres around the performance origin. x is spray at
        // the execution dais, y is the fire surrounding the lotus,
        // z is the distant sea of mist above the hundred-year city,
        // w encloses the vapour immediately around the puppet's eyes.
        var plumeRadii: SIMD4<Float> = .zero
        var beamSource: SIMD4<Float> = .zero
        var beamAxis: SIMD4<Float> = .zero
        var impactLight: SIMD4<Float> = .zero
        var breach: SIMD4<Float> = .zero
        /// Unit propagation in the XZ plane, signed distance of the
        /// front past the mountain platform, and its pressure envelope.
        /// Sky, foliage and pool must agree even during a replay scrub.
        var windFront: SIMD4<Float> = .zero
        var near = matrix_identity_float4x4
        var far = matrix_identity_float4x4
        var nearColors = matrix_identity_float4x4
        var farColors = matrix_identity_float4x4

        /// Chapter 314 has two separate observers. The second disturbance
        /// is weaker and crosses the first direction. There is no return shot.
        mutating func traceWind() {
            let time = event.w
            let first = time < 6.875
            let delta = time - (first ? 2.875 : 9.875)
            let lift = simd_smoothstep(-2.75, -0.42, delta)
            let settle = 1 - simd_smoothstep(0.28, 3.64, delta)
            let pressure = (first ? 1 : 0.41) * lift * settle
            guard pressure > 0 else {
                windFront = .zero
                return
            }
            let direction = simd_normalize(first ? SIMD2<Float>(1, 0.09) : SIMD2<Float>(-0.23, -1))
            windFront = SIMD4(direction.x, direction.y, delta * (first ? 4.5 : 3.25), pressure)
        }

        /// Keep the red bounce and the brief cold reflection on the same
        /// clock as the moving cloud ranks, including during a replay.
        mutating func lightUnderClouds() {
            guard breach.w > 0, event.w >= 0 else { return }
            let since = event.w - breach.w
            let storm = simd_smoothstep(2.0, 5.0, event.w) * (1 - simd_smoothstep(0.3, 4.7, since))
            let flash = simd_smoothstep(-0.23, 0.04, since) * (1 - simd_smoothstep(0.04, 0.59, since))
            key *= SIMD4<Float>(1, 1, 1, 1) - storm * [0.21, 0.46, 0.49, 0]
            fill *= SIMD4<Float>(1, 1, 1, 1) + storm * [0.52, -0.117, -0.14, 0]
            fill += flash * [0.371, 0.649, 0.911, 0]
            air *= SIMD4<Float>(1, 1, 1, 1) + storm * [0.51, -0.27, -0.25, 0]
        }
    }

    func uniforms(eye: SIMD3<Float>) -> Uniforms {
        var frame = Uniforms(key: SIMD4(light, 0), fill: SIMD4(fill, 1),
                             air: SIMD4(air, extinction), sky: SIMD4(sky, swell ?? 0), mistBank: mistBank ?? .zero,
                             breach: breach ?? .zero)
        // Select by proximity to the lens so rotating in place never changes
        // illumination. Taper the outer pair across the ninth-light boundary.
        let fixed = landmarkCount ?? 0
        let sorted = lamps.indices.dropFirst(fixed).map { slot -> (Int, Float) in
            let lamp = lamps[slot]
            return (slot, simd_distance(SIMD3(lamp.x, lamp.y, lamp.z), eye))
        }.sorted { $0.1 < $1.1 }
        let available = 8 - fixed
        let range = sorted.count > available ? min(48, sorted[available].1) : 48
        for index in 0..<fixed {
            frame.near[index] = lamps[index]
            frame.nearColors[index] = SIMD4(lampColors?[index] ?? glow, 0)
        }
        var count = fixed
        for (slot, distance) in sorted.prefix(available) {
            let index = count
            let fade = min(1, max(0, (range - distance) / min(8, max(0.1, range * 0.25))))
            guard fade > 0 else { break }
            var value = lamps[slot]
            value.w *= fade * fade * (3 - 2 * fade)
            let tint = SIMD4(lampColors?[slot] ?? glow, 0)
            if index < 4 {
                frame.near[index] = value
                frame.nearColors[index] = tint
            } else {
                frame.far[index - 4] = value
                frame.farColors[index - 4] = tint
            }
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

    case polished

    case windSail, cloudDeck, stormSea, squall, bulwark, sprayFoam

    case pelt, swallowed

    case condense, discharge, divination

    case cascade, cloudTrace

    case drift

    case worldRing

    case glider

    case spindrift

    case livingGlass

    case cinnabar, oath

    case cheer, fingerLight

    case watchWard

    case carminePetal, karmaSea, karmaFlame

    case portraitGlass, handsetGlass

    var isMirror: Bool { self == .livingGlass || self == .portraitGlass || self == .handsetGlass || self == .bronzeGlass }

    case riverMist, movingGlass, cloudSteel, fineHair, ghostHem, swordTrace, bronzeGlass, irisGlaze, fittedSilk, oracleGlass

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
        case .polished: 36
        case .windSail: 37
        case .cloudDeck: 38
        case .stormSea: 39
        case .squall: 40
        case .bulwark: 41
        case .sprayFoam: 42
        case .pelt: 43
        case .swallowed: 44
        case .condense: 45
        case .discharge: 46
        case .divination: 47
        case .cascade: 48
        case .cloudTrace: 49
        case .drift: 50
        case .worldRing: 51
        case .glider: 52
        case .spindrift: 53
        case .livingGlass: 54
        case .cinnabar: 55
        case .oath: 56
        case .cheer: 57
        case .fingerLight: 58
        case .watchWard: 59
        case .carminePetal: 60
        case .karmaSea: 61
        case .karmaFlame: 62
        case .portraitGlass: 63
        case .riverMist: 64
        case .movingGlass: 65
        case .cloudSteel: 66
        case .handsetGlass: 67
        case .fineHair: 68
        case .ghostHem: 69
        case .swordTrace: 70
        case .bronzeGlass: 71
        case .irisGlaze: 72
        case .fittedSilk: 73
        case .oracleGlass: 74
        }
    }

    var movesBeyondBounds: Bool {
        switch self {
        case .burst, .shard, .eruption, .spray, .flame, .rebuild, .seal, .trace, .claw, .collapse, .sparks, .flakes, .petals: true
        case .windSail, .cloudDeck, .stormSea, .squall, .bulwark, .sprayFoam: true
        case .swallowed: true
        case .condense, .discharge, .divination: true
        case .cascade: true
        case .worldRing: true
        case .glider: true
        case .spindrift: true
        case .cheer, .fingerLight: true
        case .karmaSea, .karmaFlame: true
        case .riverMist, .ghostHem: true
        default: false
        }
    }

    /// Curtain charts encode the free end in U. A costume can instead
    /// repeat U many times around a closed, skinned garment.
    var hasWindWeights: Bool { self == .silk || self == .flags }

    var castsShadow: Bool {
        switch self {
        case .matter, .foliage, .snow, .lantern, .silk, .flags, .mountain, .alpine, .basalt, .alloy, .assay: true
        case .polished, .fittedSilk, .oracleGlass: true
        case .pelt: true
        case .drift: true
        case .cinnabar: true
        case .carminePetal: true
        case .movingGlass, .cloudSteel: true
        default: false
        }
    }
}

/// The emitting cap and the gripped shaft belong to the same rigid
/// Blender joint. Recover the cone from those two measured points.
struct HandLamp: Sendable {
    let track: Int
    let cap: SIMD3<Float>
    let axis: SIMD3<Float>

    init(track: Int, centre: SIMD3<Float>, lens: WalkBounds) throws {
        let front = (lens.low + lens.high) * 0.5
        let offset = front - centre
        let span = lens.high - lens.low
        guard track >= 0, (0.159...0.167).contains(simd_length(offset)),
              simd_reduce_min(span) > 0, (0.085...0.102).contains(simd_length(span)),
              simd_reduce_max(span) < 0.069
        else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        self.track = track
        cap = front
        axis = simd_normalize(offset)
    }

    func apply(to frame: inout JourneyLighting.Uniforms, joint: simd_float4x4) {
        let source = joint * SIMD4(cap, 1)
        let direction = joint * SIMD4(axis, 0)
        frame.beamSource = [source.x, source.y, source.z, 24.7]
        frame.beamAxis = [direction.x, direction.y, direction.z, 6.17]
    }
}
