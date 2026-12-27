import Foundation
import GameKernel
import Metal
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class JourneyLightingTests: XCTestCase {
    private let warm: SIMD3<Float> = [1.2, 0.61, 0.29]

    private func rig(count: Int, colors: [SIMD3<Float>]?, mist: SIMD4<Float>? = nil,
                     landmarks: Int? = nil, breach: SIMD4<Float>? = nil) -> JourneyLighting {
        JourneyLighting(sun: [0, 1, 0], light: [1, 1, 1], fill: [1, 1, 1],
                        air: [0, 0, 0], sky: [1, 1, 1], extinction: 0.01,
                        centre: .zero, span: [60, 40, 180], glow: warm,
                        lamps: (0..<count).map { SIMD4(Float($0), 0, 0, 2) },
                        lampColors: colors, mistBank: mist, swell: nil, breach: breach, landmarkCount: landmarks)
    }

    func testPointLightPaletteFollowsTheLampThroughBothGPUArrays() throws {
        let palette = (0..<12).map { SIMD3(Float($0) * 0.08, 0.41, 0.32) }
        let lights = rig(count: 12, colors: palette)
        try lights.validate()
        XCTAssertEqual(MemoryLayout<JourneyLighting.Uniforms>.stride, 29 * MemoryLayout<SIMD4<Float>>.stride)
        for eye in [SIMD3<Float>.zero, [11, 0, 0], [5.1, 0.7, 0.3]] {
            let frame = lights.uniforms(eye: eye)
            XCTAssertEqual(frame.glow.w, 8)
            XCTAssertEqual(frame.plumeRadii, .zero)
            XCTAssertEqual(frame.beamSource, .zero)
            XCTAssertEqual(frame.beamAxis, .zero)
            XCTAssertEqual(frame.impactLight, .zero)
            XCTAssertEqual(frame.breach, .zero)
            XCTAssertEqual(frame.windFront, .zero)
            var sources = Set<Int>()
            for slot in 0..<8 {
                let lamp = slot < 4 ? frame.near[slot] : frame.far[slot - 4]
                let color = slot < 4 ? frame.nearColors[slot] : frame.farColors[slot - 4]
                XCTAssertGreaterThan(lamp.w, 0)
                XCTAssertTrue(sources.insert(Int(lamp.x)).inserted)
                XCTAssertEqual(color, SIMD4(palette[Int(lamp.x)], 0))
            }
            let front = eye.x < 1 ? 0 : (eye.x > 10 ? 11 : 5)
            XCTAssertEqual(frame.near[0].x, Float(front))
        }
    }

    func testCloudSeparationAndIncidentLightUseThePerformanceClock() throws {
        for vector: SIMD4<Float> in [[0, 0, 0, 8], [.infinity, 0, 0, 2], [0, 1, 0, 0], [0, 1, 0, .nan]] {
            XCTAssertThrowsError(try rig(count: 0, colors: nil, breach: vector).validate())
        }
        let lighting = rig(count: 0, colors: nil, breach: [0, 1, 0, 8.625])
        try lighting.validate()
        func exposed(_ seconds: Float) -> JourneyLighting.Uniforms {
            var frame = lighting.uniforms(eye: .zero)
            frame.event.w = seconds
            frame.lightUnderClouds()
            return frame
        }
        let clear = exposed(-1), cloud = exposed(6), flash = exposed(8.625), after = exposed(15.5)
        XCTAssertEqual(clear.fill, after.fill)
        XCTAssertEqual(clear.air, after.air)
        XCTAssertEqual(clear.key, after.key)
        XCTAssertLessThan(cloud.key.y, clear.key.y)
        XCTAssertGreaterThan(cloud.fill.x, clear.fill.x)
        XCTAssertGreaterThan(flash.fill.z, cloud.fill.z)
        XCTAssertEqual(flash.air.w, clear.air.w)
        XCTAssertEqual(flash.key.w, clear.key.w)
    }

    private func lightingProbe(_ entry: String, kernel: String) throws
        -> (JourneyLighting.Uniforms) throws -> [SIMD4<Float>] {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/DivineFavoredCoupleApp/Rendering/WalkLighting.metal")
        let source = try MetalLibraryLoader.shaderSource([url]) + "\n" + kernel
        let library = try device.makeLibrary(source: source, options: nil)
        let function = try XCTUnwrap(library.makeFunction(name: entry))
        let pipeline = try device.makeComputePipelineState(function: function)
        let queue = try XCTUnwrap(device.makeCommandQueue())
        return { uniforms in
            var values = [SIMD4<Float>](repeating: .zero, count: 4)
            let result = try XCTUnwrap(device.makeBuffer(length: values.count * MemoryLayout<SIMD4<Float>>.stride,
                                                        options: .storageModeShared))
            let work = try XCTUnwrap(queue.makeCommandBuffer())
            let encoder = try XCTUnwrap(work.makeComputeCommandEncoder())
            var frame = uniforms
            encoder.setComputePipelineState(pipeline)
            encoder.setBytes(&frame, length: MemoryLayout<JourneyLighting.Uniforms>.stride, index: 0)
            encoder.setBuffer(result, offset: 0, index: 1)
            let group = MTLSize(width: 4, height: 1, depth: 1)
            encoder.dispatchThreads(group, threadsPerThreadgroup: group)
            encoder.endEncoding()
            work.commit()
            work.waitUntilCompleted()
            if let error = work.error { throw error }
            XCTAssertEqual(work.status, .completed)
            values.withUnsafeMutableBytes { bytes in
                bytes.copyMemory(from: UnsafeRawBufferPointer(start: result.contents(), count: result.length))
            }
            return values
        }
    }

    func testThreeReadingsOfTheMirrorNeverRecoverTheMissingTrace() throws {
        let probe = try lightingProbe("readOracle", kernel: """
        kernel void readOracle(constant JourneyLight& lights [[buffer(0)]],
                               device float4* result [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float2 uv = float2(.5+.10*float(i),.5);
            result[i] = float4(oracleReflection(float3(.11), uv, lights.event.w), 1.);
        }
        """)
        var frame = rig(count: 0, colors: nil).uniforms(eye: .zero)
        func read(_ t: Float) throws -> [SIMD4<Float>] {
            frame.event.w = t
            return try probe(frame)
        }
        let dark = try read(17)
        XCTAssertGreaterThan(try read(0)[0].z, dark[0].z + 0.08)
        XCTAssertEqual(try read(2.3), dark)
        for start: Float in [2.39, 4.01, 5.63] {
            let ring = try read(start + 0.713)
            XCTAssertEqual(ring[0], dark[0])
            XCTAssertGreaterThan(ring[3].x, dark[3].x)
        }
        XCTAssertEqual(try read(7.25), dark)
        XCTAssertEqual(try read(13.5), dark)
    }

    func testTraceCrossesThePoolTwiceAndSettlesWithoutAReturnStrike() throws {
        let probe = try lightingProbe("probeTrace", kernel: """
        kernel void probeTrace(constant JourneyLight& lights [[buffer(0)]],
                               device float4* result [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float3 p = lights.event.xyz;
            if (i == 0) result[i] = lights.windFront;
            if (i == 1) result[i] = float4(traceShade(p, lights),
                traceShade(p + float3(24.,0.,0.), lights),
                traceShade(p + float3(0.,0.,24.), lights), traceDistance(p, lights));
            if (i == 2) result[i] = float4(traceSky(float3(.5), float3(0.,1.,0.), lights), 1.);
            if (i == 3) result[i] = float4(journeyWater(p, float3(0.,1.,0.), float3(0.,1.,0.),
                float3(.15), float3(.3), 0., lights), 1.);
        }
        """)
        func light(_ time: Float) -> JourneyLighting.Uniforms {
            var frame = rig(count: 0, colors: nil).uniforms(eye: .zero)
            frame.event = [3.621, 12.713, -15.923, time]
            frame.traceWind()
            return frame
        }
        let clear = try probe(light(-1))
        for t: Float in [0, 6.61, 7.121, 13.6, 14.5] {
            XCTAssertEqual(light(t).windFront, .zero)
            XCTAssertEqual(try probe(light(t)), clear)
        }
        let first = try probe(light(2.875))
        let echo = try probe(light(9.875))
        XCTAssertLessThan(abs(first[0].x * echo[0].x + first[0].y * echo[0].y), 0.4)
        XCTAssertEqual(first[0].w, 1)
        XCTAssertEqual(echo[0].w, 0.41, accuracy: 0.00001)
        XCTAssertGreaterThan(first[1].x, 0.95)
        XCTAssertLessThan(first[1].y, 0.001)
        XCTAssertLessThan(echo[1].z, 0.001)
        XCTAssertGreaterThan(echo[1].x, 0.38)
        XCTAssertGreaterThan(try probe(light(1.875))[1].w, 4)
        XCTAssertLessThan(try probe(light(3.875))[1].w, -4)
        for i in [2, 3] {
            XCTAssertGreaterThan(simd_distance(echo[i], clear[i]), 0.001)
            XCTAssertGreaterThan(simd_distance(first[i], clear[i]), 2 * simd_distance(echo[i], clear[i]))
        }
    }

    func testBrocadeKeepsBothSidesOfTheUVSeamTogetherInWind() throws {
        let probe = try lightingProbe("sampleSeam", kernel: """
        kernel void sampleSeam(constant JourneyLight& lights [[buffer(0)]],
                               device float4* result [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float3 p = float3(2.47, 14.0, 0.28);
            float2 uv = float2(i % 2 == 0 ? 0. : 6., .31);
            JourneySurface kind = i < 2 ? JourneySurface::fittedSilk : JourneySurface::silk;
            result[i] = float4(journeyMotion(kind, p, uv, lights.event.w, lights.event), 1.);
        }
        """)
        var frame = rig(count: 0, colors: nil).uniforms(eye: .zero)
        var swing: Float = 0
        for tick in 0...12 {
            frame.event.w = Float(tick) / 6
            let vertices = try probe(frame)
            XCTAssertEqual(vertices[0], vertices[1])
            XCTAssertEqual(vertices[0], vertices[2])
            swing = max(swing, simd_distance(vertices[2], vertices[3]))
        }
        XCTAssertGreaterThan(swing, 0.1)
        XCTAssertTrue(JourneySurface.fittedSilk.castsShadow)
        XCTAssertFalse(JourneySurface.fittedSilk.hasWindWeights)
        XCTAssertTrue(JourneySurface.silk.hasWindWeights)
        XCTAssertTrue(JourneySurface.flags.hasWindWeights)
    }

    func testIrisReflectionFollowsTheLampAndFiltersTheDistantGlint() throws {
        let probe = try lightingProbe("sampleGlaze", kernel: """
        kernel void sampleGlaze(constant JourneyLight& lights [[buffer(0)]],
                                device float4* result [[buffer(1)]],
                                uint i [[thread_position_in_grid]]) {
            float3 n = float3(0., 0., 1.);
            float3 view = i == 1 ? normalize(float3(1., 0., 1.)) : n;
            float3 p = float3(0., 0., i == 3 ? 2. : -1.);
            result[i] = float4(irisReflection(p, n, view, i == 2 ? .11 : .0, lights), 1.);
        }
        """)
        let dark = try probe(rig(count: 0, colors: nil).uniforms(eye: .zero))
        XCTAssertEqual(dark, Array(repeating: [0, 0, 0, 1], count: 4))
        let samples = try probe(rig(count: 1, colors: [[1, 0.5, 0.25]]).uniforms(eye: .zero))
        XCTAssertGreaterThan(samples[0].x, 0.14)
        XCTAssertEqual(samples[0].x, 2 * samples[0].y, accuracy: 0.001)
        XCTAssertLessThan(samples[1].x, 0.001)
        XCTAssertLessThan(samples[2].x, 0.25 * samples[0].x)
        XCTAssertGreaterThan(samples[2].x, samples[1].x)
        XCTAssertEqual(samples[3], [0, 0, 0, 1])
    }

    func testCloudIsCutInWorldSpaceAndStopsAtTheFirstSurface() throws {
        let probe = try lightingProbe("sampleValley", kernel: """
        kernel void sampleValley(constant JourneyLight& lights [[buffer(0)]],
                                 device float4* result [[buffer(1)]],
                                 uint i [[thread_position_in_grid]]) {
            float3 eye = float3(i == 3 ? 68. : 0., 0., 0.);
            float3 ray = float3(0., i == 0 ? 4. : (i == 1 ? 32. : 130.), 0.);
            result[i] = journeyPlume(float4(0.,0.,0.,1.), eye, ray, 0., lights);
        }
        """)
        func sample(_ age: Float) throws -> [SIMD4<Float>] {
            var frame = rig(count: 0, colors: nil, breach: [0.8, 0.6, 0, 8.625]).uniforms(eye: .zero)
            frame.event = [0, 10, 0, age]
            return try probe(frame)
        }
        let clear = SIMD4<Float>(0, 0, 0, 1)
        XCTAssertEqual(try sample(0), Array(repeating: clear, count: 4))
        let storm = try sample(6)
        XCTAssertEqual(storm[0], clear)
        XCTAssertEqual(storm[3], clear)
        XCTAssertGreaterThan(storm[1].x, 2 * storm[1].y)
        XCTAssertLessThan(storm[1].w, 0.2)
        XCTAssertLessThan(simd_distance(storm[1], storm[2]), 0.001)
        XCTAssertGreaterThan(try sample(11)[1].w, 0.99)
    }

    func testSharedPaletteWorksInAOneLampRoomAndFadesToZeroBeyondRange() throws {
        let lights = rig(count: 1, colors: nil)
        try lights.validate()
        let frame = lights.uniforms(eye: [1, 2, 3])
        XCTAssertEqual(frame.glow.w, 1)
        XCTAssertEqual(frame.nearColors[0], SIMD4(warm, 0))
        XCTAssertEqual(lights.uniforms(eye: [48, 0, 0]).glow.w, 0)
    }

    func testGardenContactRequiresMatchedSolesTangentToTheTrail() throws {
        let route = try CangyunWalkRoute.load(.yaochiGarden)
        let distance: Float = -25
        let height = try XCTUnwrap(route.profileHeight(at: distance))
        let grade: Float = (9.318 - 7.729) / 8
        let angle = atan(grade)
        let pivot = SIMD3<Float>(4.3, height - 0.0055, -distance)

        func ankle(_ name: String, pitch: Float, lift: Float = 0) throws -> JourneyMotion.Track {
            let q = simd_quatf(angle: pitch, axis: [1, 0, 0]).vector
            let values: [Float] = [0, lift, 0, q.x, q.y, q.z, q.w]
            let sample = try JSONDecoder().decode(JourneyMotion.Sample.self, from: JSONEncoder().encode(values))
            return .init(name: name, pivot: pivot, samples: [sample], appearance: nil, hemScale: nil)
        }
        var soles: [ChapterFooting] = []
        var tracks: [JourneyMotion.Track] = []
        for direction: Float in [-1, 1] {
            for side: Float in [-1, 1] {
                let name = (direction < 0 ? "Zhang" : "Yuyao") + " | sole " + (side < 0 ? "-1" : "+1")
                let offset = SIMD3<Float>(0.107 * side * direction, 0.006, 0.037 * direction)
                soles.append(.init(centre: pivot + offset, forward: [0, direction], track: tracks.count))
                tracks.append(try ankle(name, pitch: angle))
            }
        }
        try ChapterFooting.validate(soles, tracks: tracks, route: route)
        let pose = tracks.map { $0.matrix(at: 0) }
        XCTAssertEqual(soles[0].contact(pose: pose).axis.w, grade, accuracy: 0.00001)
        XCTAssertEqual(soles[3].contact(pose: pose).axis.w, -grade, accuracy: 0.00001)
        XCTAssertThrowsError(try ChapterFooting.validate(Array(soles.dropFirst()), tracks: tracks, route: route))
        XCTAssertThrowsError(try ChapterFooting.validate(soles, tracks: tracks))
        var wrong = soles
        wrong[0] = .init(centre: soles[0].centre, forward: [0, 1], track: 0)
        XCTAssertThrowsError(try ChapterFooting.validate(wrong, tracks: tracks, route: route))
        for (pitch, lift): (Float, Float) in [(0, 0), (-angle, 0), (angle, 0.1), (angle, -0.03)] {
            tracks[0] = try ankle(tracks[0].name, pitch: pitch, lift: lift)
            XCTAssertThrowsError(try ChapterFooting.validate(soles, tracks: tracks, route: route))
        }
    }

    func testFootContactFollowsItsShoeInWorldMetres() throws {
        let rest = ChapterFooting(centre: [1, 0.003, 3], forward: [0, -0.9], track: nil)
        let shoe = ChapterFooting(centre: [1, 0.003, 3], forward: [0, -0.9], track: 0)
        XCTAssertEqual(MemoryLayout<ChapterFooting.Contact>.stride, 32)
        try ChapterFooting.validate([rest], tracks: [])
        XCTAssertThrowsError(try ChapterFooting.validate([shoe], tracks: []))
        XCTAssertThrowsError(try ChapterFooting.validate([.init(centre: .zero, forward: .zero, track: nil)], tracks: []))
        XCTAssertThrowsError(try ChapterFooting.validate(Array(repeating: rest, count: 25), tracks: []))
        var step = simd_float4x4(simd_quatf(angle: .pi/2, axis: [0,1,0]))
        step.columns.3 = [0, 0.075, -1, 1]
        let mark = shoe.contact(pose: [step])
        XCTAssertEqual(mark.sole.x, 3, accuracy: 0.00001)
        XCTAssertEqual(mark.sole.y, 0.078, accuracy: 0.00001)
        XCTAssertEqual(mark.sole.z, -2, accuracy: 0.00001)
        XCTAssertEqual(mark.axis.x, -1, accuracy: 0.00001)
        XCTAssertEqual(mark.axis.z, 1/0.9, accuracy: 0.00001)
        XCTAssertEqual(rest.contact(pose: [step]).sole.y, 0.003)
    }

    func testBeamFollowsTheCapAndRejectsAFalsePivotOrAnOversizedLens() throws {
        let centre = SIMD3<Float>(0, 0, -2)
        var cap = WalkBounds()
        cap.include([-0.0328,-0.0328,-2.165])
        cap.include([0.0328,0.0328,-2.161])
        let source = try HandLamp(track: 3, centre: centre, lens: cap)
        var lights = JourneyLighting.Uniforms()
        var joint = simd_float4x4(simd_quatf(angle: .pi/2, axis: [0,1,0]))
        joint.columns.3 = [2, 3, 4, 1]
        source.apply(to: &lights, joint: joint)
        XCTAssertEqual(lights.beamSource.x, -0.163, accuracy: 0.0001)
        XCTAssertEqual(lights.beamSource.z, 4, accuracy: 0.0001)
        XCTAssertEqual(lights.beamAxis.x, -1, accuracy: 0.0001)
        XCTAssertEqual(lights.beamAxis.z, 0, accuracy: 0.0001)
        XCTAssertGreaterThan(lights.beamSource.w, 0)
        XCTAssertThrowsError(try HandLamp(track: 3, centre: .zero, lens: cap))
        cap.include([0.3, 0, -2.164])
        XCTAssertThrowsError(try HandLamp(track: 3, centre: centre, lens: cap))
    }

    func testFogEdgesMaintainAnInteriorAndHaveBoundedOpticalDepth() throws {
        let bank: SIMD4<Float> = [-31, 8, 4, 0.4]
        let valid = rig(count: 0, colors: nil, mist: bank)
        try valid.validate()
        XCTAssertEqual(valid.uniforms(eye: .zero).mistBank, bank)
        for invalid: SIMD4<Float> in [[1, 0, 3, 1], [0, 2, 2, 1], [0, 4, 0, 1], [0, 5, 1, .nan]] {
            XCTAssertThrowsError(try rig(count: 0, colors: nil, mist: invalid).validate())
        }
    }

    func testLandmarkRemainsLitBehindCloserLightsWithoutStealingTheirColour() throws {
        let palette = (0..<21).map { SIMD3<Float>(Float($0) / 20, 0.27, 0.43) }
        let lights = rig(count: palette.count, colors: palette, landmarks: 2)
        try lights.validate()
        let far = lights.uniforms(eye: [80, 0, 0])
        XCTAssertEqual(far.glow.w, 2)
        XCTAssertEqual(far.near[0], [0, 0, 0, 2])
        XCTAssertEqual(far.nearColors[1], SIMD4(palette[1], 0))
        let near = lights.uniforms(eye: [20, 0, 0])
        XCTAssertEqual(near.near[1], [1, 0, 0, 2])
        XCTAssertEqual(near.near[2], [20, 0, 0, 2])
        XCTAssertEqual(near.nearColors[2], SIMD4(palette[20], 0))
        XCTAssertEqual(near.glow.w, 8)
        for count in [-1, 0, 3, 5] {
            XCTAssertThrowsError(try rig(count: 2, colors: nil, landmarks: count).validate())
        }
        XCTAssertThrowsError(try rig(count: 7, colors: nil, landmarks: 5).validate())
    }

    func testIncompleteAndNonphysicalPalettesAreRejected() throws {
        for colors: [SIMD3<Float>] in [[], [warm, warm], [[1, -.infinity, 0]], [[0, .nan, 1]],
                                      [[0, -0.001, 0]], [[4.01, 1, 0]]] {
            XCTAssertThrowsError(try rig(count: 1, colors: colors).validate())
        }
    }
}
