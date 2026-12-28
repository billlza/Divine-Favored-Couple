import Foundation
import GameKernel
import Metal
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class JourneyLightingTests: XCTestCase {
    private let warm: SIMD3<Float> = [1.2, 0.61, 0.29]

    private func rig(count: Int, colors: [SIMD3<Float>]?, mist: SIMD4<Float>? = nil,
                     ceiling: SIMD2<Float>? = nil, landmarks: Int? = nil, breach: SIMD4<Float>? = nil) -> JourneyLighting {
        JourneyLighting(sun: [0, 1, 0], light: [1, 1, 1], fill: [1, 1, 1],
                        air: [0, 0, 0], sky: [1, 1, 1], extinction: 0.01,
                        centre: .zero, span: [60, 40, 180], glow: warm,
                        lamps: (0..<count).map { SIMD4(Float($0), 0, 0, 2) },
                        lampColors: colors, mistBank: mist, mistCeiling: ceiling,
                        swell: nil, breach: breach, landmarkCount: landmarks)
    }

    func testRooftopFansAndCarsKeepTheirShapesAtTheWrap() throws {
        let probe = try lightingProbe("rooftopSurvey", kernel: """
        kernel void rooftopSurvey(constant JourneyLight& light [[buffer(0)]],
                                  device float4* out [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float t = light.event.w;
            float2 radial = float2(.29,-.35);
            float3 hub = float3(3.31,75.41,-8.71);
            float3 p = hub + float3(radial.x,0.,radial.y);
            if (i < 2) {
                float3 q = journeyMotion(JourneySurface::roofFan,p,radial,t,light.event,float(i));
                out[i] = float4(q-p, length(q-hub));
            } else {
                float2 slot = float2(91.,1.);
                float3 r = p + float3(4.71,0.,1.);
                float3 q = journeyMotion(JourneySurface::cityTraffic,p,slot,t,light.event,float(i-2));
                float3 s = journeyMotion(JourneySurface::cityTraffic,r,slot,t,light.event,float(i-2));
                out[i] = float4(q.x-p.x, length((q-s)-(p-r)), beaconPower(t), trafficShift(slot,t));
            }
        }
        """)
        var light = rig(count: 2, colors: [warm,warm], landmarks: 1).uniforms(eye: .zero)
        for time: Float in [0.713, 0.759, 1.813, 2.001, 83.71] {
            light.event.w = time
            let values = try probe(light)
            XCTAssertEqual(values[0].w, values[1].w, accuracy: 0.00002)
            XCTAssertEqual(values[1].x, 0)
            XCTAssertEqual(values[1].z, 0)
            XCTAssertGreaterThan(abs(values[0].x) + abs(values[0].z), 0.01)
            XCTAssertEqual(values[2].x, values[2].w, accuracy: 0.00002)
            XCTAssertLessThan(values[2].y, 0.00003)
            XCTAssertEqual(values[3].x, 0)
            XCTAssertLessThan(abs(values[2].w + 91), 97.501)
            if time == 0.713 { XCTAssertGreaterThan(values[2].x, 6) }
            if time == 0.759 { XCTAssertLessThan(values[2].x, -180) }
            if time == 2.001 { XCTAssertGreaterThan(values[2].z, 1) }
        }
    }

    func testFireFollowsTheHandAndTheBlowOccursOnlyOnce() throws {
        let probe = try lightingProbe("heatSurvey", kernel: """
        kernel void heatSurvey(constant JourneyLight& light [[buffer(0)]],
                               device float4* out [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float4 cue = light.event;
            float3 p = float3(5., 19.31, -.37);
            float2 seed = float2(.513, .071);
            if (i == 0) {
                float2 uv = float2(2.53,.39);
                float3 q = journeyMotion(JourneySurface::cinderFire, p, uv, 10., cue);
                out[i] = float4(q-p, cinderLight(uv, q, cue.w).w);
            } else if (i == 1) {
                float3 q = journeyMotion(JourneySurface::splinter, p, seed, 0., cue);
                float3 r = journeyMotion(JourneySurface::splinter, p, seed, 37., cue);
                out[i] = float4(length(q-p), length(r-q), q.y, flyingShards(seed, cue.w, p).w);
            } else {
                float2 uv = float2(i == 2 ? .127 : .831, .5);
                out[i] = float4(armContour(uv, .37), armContour(uv, .91), armContour(uv, 0.), armContour(uv, 1.));
            }
        }
        """)
        var light = rig(count: 1, colors: [warm], landmarks: 1).uniforms(eye: .zero)
        func read(_ time: Float) throws -> [SIMD4<Float>] {
            light.event = [5.653, 19.641, -0.713, time]
            return try probe(light)
        }
        let before = try read(2.31)
        XCTAssertEqual(before[0], .zero)
        XCTAssertGreaterThan(before[2].x, 0)
        XCTAssertLessThan(before[3].x, 0)
        for joint in before[2...] {
            XCTAssertGreaterThan(joint.y, 0)
            XCTAssertLessThan(joint.z, 0)
            XCTAssertGreaterThan(joint.w, 0)
        }
        let flame = try read(3.17)
        XCTAssertGreaterThan(flame[0].w, 0.01)
        XCTAssertGreaterThan(flame[0].y, 0.01)
        XCTAssertEqual(flame[1].x, 0)
        XCTAssertEqual(flame[1].w, 0)
        let strike = try read(16.91)
        XCTAssertEqual(strike[0], .zero)
        XCTAssertGreaterThan(strike[1].x, 0.1)
        XCTAssertEqual(strike[1].y, 0)
        XCTAssertEqual(strike[1].w, 1)
        let after = try read(19.31)
        XCTAssertEqual(after[1].z, 18.321, accuracy: 0.0001)
        XCTAssertEqual(after[1].w, 0)
        XCTAssertEqual(try read(3.17), flame)
    }

    func testPointLightPaletteFollowsTheLampThroughBothGPUArrays() throws {
        let palette = (0..<12).map { SIMD3(Float($0) * 0.08, 0.41, 0.32) }
        let lights = rig(count: 12, colors: palette)
        try lights.validate()
        XCTAssertEqual(MemoryLayout<JourneyLighting.Uniforms>.stride, 31 * MemoryLayout<SIMD4<Float>>.stride)
        XCTAssertEqual(MemoryLayout<JourneyLighting.Uniforms>.offset(of: \.near), 14 * 16)
        XCTAssertEqual(MemoryLayout<JourneyLighting.Uniforms>.offset(of: \.ritualColumn), 30 * 16)
        for eye in [SIMD3<Float>.zero, [11, 0, 0], [5.1, 0.7, 0.3]] {
            let frame = lights.uniforms(eye: eye)
            XCTAssertEqual(frame.glow.w, 8)
            XCTAssertEqual(frame.plumeRadii, .zero)
            XCTAssertEqual(frame.beamSource, .zero)
            XCTAssertEqual(frame.beamAxis, .zero)
            XCTAssertEqual(frame.impactLight, .zero)
            XCTAssertEqual(frame.breach, .zero)
            XCTAssertEqual(frame.windFront, .zero)
            XCTAssertEqual(frame.moonRadius, 0)
            XCTAssertEqual(frame.stillAir, 0)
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

    func testGoldOnlyReachesTheCliffWithTheShockAndTheRisingSeal() throws {
        let lighting = rig(count: 0, colors: nil)
        func read(_ t: Float) -> JourneyLighting.Uniforms {
            var frame = lighting.uniforms(eye: .zero)
            frame.event = [39, 1.1, -2, t]
            frame.lightFromSeal()
            return frame
        }
        let night = read(-1)
        for t: Float in [0, 1.5, 4.5, 5] {
            XCTAssertEqual(read(t).key, night.key)
            XCTAssertEqual(read(t).air, night.air)
        }
        let surge = read(2.16), dial = read(9.3), meeting = read(6.64)
        XCTAssertGreaterThan(surge.key.x, night.key.x)
        XCTAssertGreaterThan(meeting.key.x, dial.key.x)
        XCTAssertGreaterThan(dial.fill.x - night.fill.x, 4 * (dial.fill.z - night.fill.z))
        XCTAssertEqual(night.air.w, dial.air.w)
        XCTAssertEqual(dial.key, read(15.5).key)
    }

    func testLakeSurfaceRespondsToTheChainsBeforeTheEddyAndNeverMovesTheGrip() throws {
        let probe = try lightingProbe("probeBasin", kernel: """
        kernel void probeBasin(constant JourneyLight& light [[buffer(0)]],
                               device float4* result [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float4 e = light.event;
            float3 p = e.xyz + float3(13.1, 0., 0.);
            if (i == 0) result[i] = float4(basinHeight(float2(0.), e.w),
                journeyMotion(JourneySurface::lakeDepth, p, float2(0.), 0., e).y - p.y,
                basinHeight(float2(8.,0.), e.w), basinPull(e.w));
            if (i == 1) {
                float3 grip = e.xyz + float3(-44., 12., 0.);
                float3 link = e.xyz + float3(-8., 0., 0.);
                result[i] = float4(journeyMotion(JourneySurface::sealGold, grip, float2(0.), 0., e) - grip,
                    journeyMotion(JourneySurface::sealGold, link, float2(0.), 0., e).y - link.y);
            }
            if (i == 2) result[i] = float4(basinLight(float2(.01),e.w,.11), 1.);
            if (i == 3) result[i] = float4(basinNormal(float2(3.,1.),e.w,0.,.1), 1.);
        }
        """)
        func read(_ time: Float) throws -> [SIMD4<Float>] {
            var frame = rig(count: 0, colors: nil).uniforms(eye: .zero)
            frame.event = [39, 1.1, -2, time]
            let data = try probe(frame)
            XCTAssertEqual(SIMD3(data[1].x, data[1].y, data[1].z), .zero)
            XCTAssertEqual(simd_length_squared(data[3]), 2, accuracy: 0.0001)
            return data
        }
        XCTAssertEqual(try read(1)[0], .zero)
        XCTAssertGreaterThan(try read(2.03)[1].w, 0.07)
        XCTAssertGreaterThan(try read(2.525)[0].y, 0.26)
        for t: Float in [4.5, 10.25, 15.5] {
            let data = try read(t)
            XCTAssertEqual(data[0], .zero)
            XCTAssertEqual(data[2], [0, 0, 0, 1])
        }
        let vortex = try read(19.125)
        XCTAssertLessThan(vortex[0].x, -2.2)
        XCTAssertGreaterThan(vortex[0].z, 0)
        XCTAssertLessThan(vortex[1].w, -0.6)
        XCTAssertGreaterThan(vortex[2].x, 0.1)
        XCTAssertEqual(try read(19.125), vortex)
    }

    func testRotorExposureContractsWithTheBladesAndNeverPaintsTheHub() throws {
        let probe = try lightingProbe("shutterSweep", kernel: """
        kernel void shutterSweep(constant JourneyLight& lights [[buffer(0)]],
                                  device float4* result [[buffer(1)]],
                                  uint i [[thread_position_in_grid]]) {
            float2 uv = float2(i==2 ? .41 : (i==3 ? 1. : .017), i==0 ? .13 : .71);
            result[i] = float4(rotorExposure(uv, lights.event.w));
        }
        """)
        var light = rig(count: 0, colors: nil).uniforms(eye: .zero)
        XCTAssertTrue(try probe(light).allSatisfy { $0 == .zero })
        light.event.w = 6.5
        let running = try probe(light)
        XCTAssertEqual(running[0], .zero)
        XCTAssertGreaterThan(running[1].w, running[2].w)
        XCTAssertGreaterThan(running[2].w, 0.06)
        XCTAssertEqual(running[3], .zero)
        light.event.w = 20
        let idle = try probe(light)
        XCTAssertEqual(idle[2], .zero)
        XCTAssertGreaterThan(idle[1].w, 0.09)
    }

    func testValleyFogClearsTheMoonWithoutLosingTheLowBank() throws {
        let probe = try lightingProbe("moonBank", kernel: """
        kernel void moonBank(constant JourneyLight& lights [[buffer(0)]],
                             device float4* result [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float3 eye = float3(1.,26.,-3.8);
            float3 ray = i == 0 ? float3(708.,307.,-118.) :
                        (i == 1 ? float3(0.,-7.,-72.) : float3(317.,4., i == 2 ? -.001 : .001));
            if (i > 1) eye.z = -41.;
            result[i] = journeyMist(float3(1.),eye,ray,1.,lights);
        }
        """)
        let lighting = rig(count: 0, colors: nil, mist: [27.783, 53.613, 7.31, 0.0131])
        var frame = lighting.uniforms(eye: .zero)
        let banks = try probe(frame)
        XCTAssertLessThan(banks[0].w, 0.5)
        frame.temperMoonlight(at: 11.31)
        let valley = try probe(frame)
        XCTAssertEqual(valley[0], SIMD4(repeating: 1))
        XCTAssertEqual(valley[1], banks[1])
        XCTAssertLessThan(valley[1].w, 0.89)
        XCTAssertEqual(valley[2].w, valley[3].w, accuracy: 0.0001)
        XCTAssertGreaterThan(valley[2].w, banks[2].w)
        XCTAssertLessThan(valley[2].w, 0.61)
    }

    func testMoonAndWindRemainRegisteredWhenSeekingPastSilence() throws {
        let probe = try lightingProbe("nightFall", kernel: """
        kernel void nightFall(constant JourneyLight& layer [[buffer(0)]],
                              device float4* result [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float3 axis = normalize(float3(1.,.437,-.164));
            float3 ray = normalize(axis + .047*float(i)*normalize(cross(axis,float3(0.,1.,0.))));
            float3 light = journeySky(ray, axis, float3(.0), 2.7, layer);
            JourneySurface kind = i == 1 ? JourneySurface::silk :
                                   (i == 2 ? JourneySurface::flags : JourneySurface::foliage);
            float3 p = float3(.17,1.73,-.58);
            float3 drift = journeyMotion(kind, p, float2(.96,.27), .61, layer.event, layer.stillAir) - p;
            result[i] = float4(drift,light.y);
        }
        """)
        var lights = rig(count: 0, colors: nil).uniforms(eye: .zero)
        lights.key = [0.394, 0.813, 1.134, 0]
        lights.moonRadius = 0.0371
        func sample(_ time: Float) throws -> [SIMD4<Float>] {
            lights.stillAir = ChapterDrape.calm(at: time)
            return try probe(lights)
        }
        let moving = try sample(8.25)
        let halfway = try sample(9.424)
        let settled = try sample(10.531)
        XCTAssertEqual(try sample(13.1), settled)
        XCTAssertEqual(try sample(8.25), moving)
        for i in moving.indices {
            XCTAssertGreaterThan(moving[i].x, 0.019)
            XCTAssertEqual(halfway[i].x, moving[i].x * 0.5, accuracy: 0.00001)
            XCTAssertEqual(settled[i], [0, 0, 0, moving[i].w])
        }
        XCTAssertGreaterThan(settled[0].w, settled[1].w + 0.37)
        XCTAssertGreaterThan(settled[0].w, settled[3].w + 0.37)
    }

    func testRotorWashFollowsTheHoverAndLeavesTheBladeRootsStill() throws {
        let probe = try lightingProbe("summitWash", kernel: """
        kernel void summitWash(constant JourneyLight& lights [[buffer(0)]],
                                device float4* result [[buffer(1)]],
                                uint i [[thread_position_in_grid]]) {
            float3 p = float3(i == 2 ? 21. : 3., .11, 0.);
            float2 uv = float2(i == 0 ? 0. : .24, .37);
            float3 blade = journeyMotion(JourneySurface::ridgeGrass, p, uv, 1.317, lights.event);
            result[i] = float4(blade - p, 1.);
        }
        """)
        func sample(_ event: SIMD4<Float>) throws -> [SIMD4<Float>] {
            var light = rig(count: 0, colors: nil).uniforms(eye: .zero)
            light.event = event
            return try probe(light)
        }
        let still = try sample([0, 0, 0, 20])
        let landing = try sample([0, 0, 0, 6])
        XCTAssertEqual(landing[0], [0, 0, 0, 1])
        XCTAssertEqual(still[0], landing[0])
        XCTAssertGreaterThan(landing[1].x, still[1].x + 0.065)
        XCTAssertLessThan(landing[1].y, still[1].y - 0.009)
        XCTAssertLessThan(simd_distance(landing[2], still[2]), 0.0001)
        XCTAssertLessThan(simd_distance(try sample([0, 11, 0, 6])[1], still[1]), 0.0001)
        XCTAssertLessThan(try sample([6, 0, 0, 6])[1].x, still[1].x - 0.065)
    }

    func testScarletColumnStopsAtTheVisibleWallAndReachesTheZenith() throws {
        let probe = try lightingProbe("columnSurvey", kernel: """
        kernel void columnSurvey(constant JourneyLight& light [[buffer(0)]],
                                 device float4* out [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float3 side = float3(-6., 3., 0.);
            float3 eye = i == 2 ? float3(0., .71, 0.) : side;
            float3 ray = i == 2 ? float3(0., 800., 0.) : float3(i == 0 ? 1. : 17., 0., 0.);
            if (i == 3) ray = float3(0., 800., 0.);
            out[i] = journeyPlume(float4(.1, .1, .1, 1.), light.event.xyz + eye, ray, 19., light);
        }
        """)
        func read(_ age: Float) throws -> [SIMD4<Float>] {
            var sky = rig(count: 1, colors: [warm], landmarks: 1).uniforms(eye: .zero)
            sky.event = SIMD4(5.213, 15.13, -0.771, age)
            sky.lightFromRite()
            return try probe(sky)
        }
        let inactive = try read(4.51)
        let visible = try read(8.5)
        XCTAssertEqual(visible[0], inactive[0])
        XCTAssertEqual(visible[3], inactive[3])
        for i in 1...2 {
            XCTAssertGreaterThan(visible[i].x, visible[i].y * 2)
            XCTAssertLessThan(visible[i].w, 0.85)
            XCTAssertEqual(inactive[i].w, 1)
        }
        XCTAssertEqual(visible, try read(8.5))
    }

    func testRiteSplitsStoneBeforeLightingTheColumnAndHoldsTheLocalBounce() throws {
        let probe = try lightingProbe("riteSurvey", kernel: """
        kernel void riteSurvey(constant JourneyLight& light [[buffer(0)]],
                               device float4* out [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float4 cue = light.event;
            float3 rock = cue.xyz + float3(.93, .0041, .31);
            if (i < 2) {
                float2 centre = cue.xz + float2(1.137, .371);
                float3 p = journeyMotion(JourneySurface::riteCrack, rock, centre, 12., cue);
                float3 q = journeyMotion(JourneySurface::riteCrack, rock, centre, 0., cue);
                out[i] = float4(p - rock, length(p - q));
            } else {
                float3 g = cue.xyz + float3(1., 1.7, .31);
                float3 p = journeyMotion(JourneySurface::riteSmoke, g, float2(.5), float(i)*37., cue);
                out[i] = scarletPlume(float2(.5), p, cue);
            }
        }
        """)
        let setup = rig(count: 2, colors: [warm, warm], landmarks: 1)
        var light = setup.uniforms(eye: .zero)
        var clock = ChapterPerformance(route: .reversedRite)
        func read(_ still: Bool = false) throws -> [SIMD4<Float>] {
            light = setup.uniforms(eye: .zero)
            let untouched = light.near[1]
            light.event = try XCTUnwrap(clock.phase(reduceMotion: still)).originAndAge
            light.lightFromRite()
            XCTAssertEqual(light.near[1], untouched)
            let values = try probe(light)
            XCTAssertEqual(values[0].w, 0, accuracy: 0.00001)
            XCTAssertEqual(values[2], values[3])
            return values
        }
        clock.advance(distance: -10, seconds: 1)
        XCTAssertEqual(try read()[0], .zero)
        XCTAssertEqual(light.near[0].w, 0)
        clock.advance(distance: -10, seconds: 4.31)
        let broken = try read()
        XCTAssertGreaterThan(broken[0].x, 0.03)
        XCTAssertEqual(broken[2].w, 0)
        XCTAssertEqual(light.near[0].w, 0)
        clock.advance(distance: -10, seconds: 2.31)
        let haze = try read()
        XCTAssertGreaterThan(haze[2].w, 0.01)
        XCTAssertGreaterThan(haze[2].x, haze[2].y * 3)
        XCTAssertGreaterThan(light.near[0].w, 1.1)
        // Hold at the seal, then walk up to the lip of the next section.
        // The offering begins before the visitor reaches the altar.
        clock.advance(distance: -8.17, seconds: 6)
        let suspended = try read()
        XCTAssertEqual(light.event.w, 8.5)
        let boundary: Float = -5.87
        clock.advance(distance: boundary.nextDown, seconds: 11)
        XCTAssertEqual(try read(), suspended)
        _ = try read(true)
        XCTAssertEqual(light.event.w, 7.17)
        clock.advance(distance: boundary, seconds: 0.25)
        _ = try read()
        XCTAssertEqual(light.event.w, 8.75)
        clock.advance(distance: -1, seconds: 1)
        _ = try read()
        XCTAssertEqual(light.event.w, 9.75)
        _ = try read(true)
        XCTAssertEqual(light.event.w, 20)
        clock.advance(distance: 3, seconds: 21)
        XCTAssertEqual(try read(), try read(true))
        XCTAssertLessThan(light.near[0].w, 0.2)
    }

    func testOnlyTheHeavenlyEyeRevealsTalentAndTheTipsFadeFirst() throws {
        let probe = try lightingProbe("sightSurvey", kernel: """
        kernel void sightSurvey(constant JourneyLight& lights [[buffer(0)]],
                                device float4* result [[buffer(1)]],
                                uint i [[thread_position_in_grid]]) {
            float2 uv = float2(i == 0 ? 0. : .5, i == 3 ? .8 : .37);
            result[i] = witnessLight(uv, lights.event.w);
        }
        """)
        var clock = ChapterPerformance(route: .spiritSight)
        var light = rig(count: 0, colors: nil).uniforms(eye: .zero)
        func read(_ still: Bool = false) throws -> [SIMD4<Float>] {
            light.event = try XCTUnwrap(clock.phase(reduceMotion: still)).originAndAge
            let samples = try probe(light)
            XCTAssertEqual(samples[0].w, 0)
            return samples
        }
        clock.advance(distance: -9, seconds: 1)
        clock.advance(distance: -9, seconds: 8)
        XCTAssertEqual(try read()[1].w, 0)
        XCTAssertEqual(try read(true)[1].w, 0)
        clock.advance(distance: 0, seconds: 1.75)
        let fresh = try read()
        let still = try read(true)
        XCTAssertEqual(light.event.w, 11.31)
        XCTAssertGreaterThan(fresh[1].w, 0.8)
        XCTAssertGreaterThan(fresh[3].w, 0.8)
        clock.advance(distance: 2, seconds: 3.4)
        let faint = try read()
        XCTAssertLessThan(faint[1].w, still[1].w)
        XCTAssertLessThan(still[1].w, fresh[1].w)
        XCTAssertGreaterThan(faint[1].w, 0.2)
        XCTAssertLessThan(faint[1].y, fresh[1].y * 0.4)
        XCTAssertEqual(faint[3].w, 0)
        clock.advance(distance: 8, seconds: 1.75)
        XCTAssertEqual(try read()[1].w, 0)
        XCTAssertEqual(try read(true)[1].w, 0)
    }

    func testChartRisesAndFadesOnTheVisitClockWithoutReversingTheCoast() throws {
        let probe = try lightingProbe("chartSurvey", kernel: """
        kernel void chartSurvey(constant JourneyLight& lights [[buffer(0)]],
                                device float4* result [[buffer(1)]],
                                uint i [[thread_position_in_grid]]) {
            float4 cue = lights.event;
            if (i < 2) {
                float3 v = cue.xyz + float3(1.83, 1.17, 0.);
                JourneySurface k = i == 0 ? JourneySurface::celestialMap : JourneySurface::starCloud;
                float3 p = journeyMotion(k, v, float2(0.), 101.5, cue);
                result[i] = float4(p - cue.xyz, starSpread(cue.w));
                return;
            }
            float2 uv = i == 2 ? float2(.017, 1.) : float2(.97, 0.);
            float3 up = float3(0., 1., 0.);
            result[i] = reliefLight(uv, up, up, float3(.7, 0., 0.), cue.w, .001);
        }
        """)
        var clock = ChapterPerformance(route: .starChart)
        var light = rig(count: 0, colors: nil).uniforms(eye: .zero)
        func read(_ reduced: Bool) throws -> [SIMD4<Float>] {
            light.event = try XCTUnwrap(clock.phase(reduceMotion: reduced)).originAndAge
            let samples = try probe(light)
            XCTAssertLessThan(simd_distance(samples[0], samples[1]), 0.00001)
            return samples
        }
        clock.advance(distance: -10, seconds: 1)
        XCTAssertEqual(try read(false)[0].w, 0)
        XCTAssertEqual(clock.phase(reduceMotion: false)?.impactLight, .zero)
        clock.advance(distance: -10, seconds: 4)
        let growing = try read(false)
        XCTAssertTrue((0.1...0.8).contains(growing[0].w))
        let still = try read(true)
        XCTAssertEqual(light.event.w, 8.5)
        XCTAssertEqual(still[0].x, 1.83, accuracy: 0.0001)
        XCTAssertGreaterThan(still[2].z, still[2].x)
        XCTAssertGreaterThan(still[3].x, still[3].z)
        XCTAssertGreaterThan(try XCTUnwrap(clock.phase(reduceMotion: false)).impactLight.w, 0)
        clock.advance(distance: -1, seconds: 31)
        XCTAssertEqual(clock.age, 13)
        XCTAssertEqual(try read(false)[0].w, 0)
        XCTAssertEqual(clock.phase(reduceMotion: false)?.impactLight, .zero)
        XCTAssertEqual(try read(true), still)
        clock.advance(distance: 4, seconds: 1)
        XCTAssertEqual(try read(true)[0].w, 0)
        XCTAssertEqual(light.event.w, 20)
        clock.advance(distance: -33, seconds: 1)
        XCTAssertNil(clock.age)
    }

    func testColumnClipAdvancesWithEachShaftAndStopsAtTheWaterPlane() throws {
        let probe = try lightingProbe("risingRay", kernel: """
        kernel void risingRay(constant JourneyLight& lights [[buffer(0)]],
                              device float4* result [[buffer(1)]],
                              uint i [[thread_position_in_grid]]) {
            float2 uv = float2(5.08 + .157 * float(i % 3), i == 3 ? 1. : .087);
            float signedTip = columnDistance(uv, lights.event.w);
            result[i] = float4(signedTip, min(signedTip, -.167), min(signedTip, .483), 1.);
        }
        """)
        var light = rig(count: 0, colors: nil).uniforms(eye: .zero)
        light.event.w = 4.5
        XCTAssertTrue(try probe(light).allSatisfy { $0.x < 0 })
        light.event.w = 5.327
        let rise = try probe(light)
        XCTAssertGreaterThan(rise[0].x, 0)
        XCTAssertTrue(rise.dropFirst().allSatisfy { $0.x < 0 })
        light.event.w = 6.71
        let full = try probe(light)
        XCTAssertTrue(full.allSatisfy { $0.x > 0 && $0.y < 0 && $0.z > 0 })
    }

    func testCocoonThreadsStayVisibleThroughTheRisingShell() throws {
        let probe = try lightingProbe("cocoonSurface", kernel: """
        kernel void cocoonSurface(constant JourneyLight& lights [[buffer(0)]],
                                  device float4* result [[buffer(1)]],
                                  uint i [[thread_position_in_grid]]) {
            float3 p = float3(.3, i == 0 ? -.87 : .87, .3);
            float3 v = normalize(p);
            result[i] = cultivationShell(p, v, v, lights.event.w);
        }
        """)
        var light = rig(count: 0, colors: nil).uniforms(eye: .zero)
        light.event.w = 11.01
        XCTAssertTrue(try probe(light).allSatisfy { $0.w == 0 })
        light.event.w = 13.37
        let rise = try probe(light)
        XCTAssertGreaterThan(rise[0].w, rise[1].w + 0.05)
        light.event.w = 16.11
        let formed = try probe(light)
        XCTAssertTrue(formed.allSatisfy { $0.w > 0.1 && $0.w < 0.7 && $0.x > 2 * $0.y })
    }

    func testCultivationVapourStaysInTheCourtBehindTheFirstWall() throws {
        let probe = try lightingProbe("cultivationFog", kernel: """
        kernel void cultivationFog(constant JourneyLight& lights [[buffer(0)]],
                                    device float4* result [[buffer(1)]],
                                    uint i [[thread_position_in_grid]]) {
            float3 eye = float3(-14., 0., i == 3 ? 10.01 : 0.);
            float3 ray = float3(i == 0 ? 3. : (i == 1 ? 25. : 91.), 0., 0.);
            result[i] = journeyPlume(float4(1.), eye, ray, 0., lights);
        }
        """)
        var light = rig(count: 0, colors: nil).uniforms(eye: .zero)
        let clear = SIMD4<Float>(repeating: 1)
        XCTAssertEqual(light.cocoonRadius, 0)
        light.event.w = 16
        XCTAssertTrue(try probe(light).allSatisfy { $0 == clear })
        light.cocoonRadius = 10
        light.event.w = 9.25
        XCTAssertTrue(try probe(light).allSatisfy { $0 == clear })
        light.event.w = 16
        let active = try probe(light)
        XCTAssertEqual(active[0], clear)
        XCTAssertEqual(active[3], clear)
        XCTAssertLessThan(active[1].w, 0.84)
        XCTAssertLessThan(simd_distance(active[1], active[2]), 0.001)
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
            return .init(name: name, pivot: pivot, samples: [sample], appearance: nil, hemScale: nil, uniformScale: nil)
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

    func testPhoneAcknowledgesOneTouchBeforeAnnouncingTheNewOption() throws {
        let probe = try lightingProbe("screenTest", kernel: """
        kernel void screenTest(constant JourneyLight& lights [[buffer(0)]],
                               device float4* out [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float t = i == 0 ? 6.5 : (i == 1 ? 6.64 : (i == 2 ? 8. : 11.));
            out[i] = float4(screenWeights(t), float(JourneySurface::phoneDisplay));
        }
        """)
        let values = try probe(rig(count: 0, colors: nil).uniforms(eye: .zero))
        let id = JourneySurface.phoneDisplay.index
        XCTAssertEqual(values[0], [1, 0, 0, id])
        XCTAssertEqual(values[2], [0, 1, 0, id])
        XCTAssertEqual(values[3], [0, 0, 1, id])
        XCTAssertGreaterThan(values[1].x, 0.4)
        XCTAssertGreaterThan(values[1].y, 0.4)
        for v in values {
            XCTAssertEqual(v.x + v.y + v.z, 1, accuracy: 0.0001)
        }
    }

    func testDisplayShoulderKeepsWhiteSilkDetailThroughAMirror() throws {
        let probe = try lightingProbe("whiteSilk", kernel: """
        kernel void whiteSilk(constant JourneyLight& lights [[buffer(0)]],
                              device float4* result [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float level = i == 0 ? .41 : (i == 1 ? 1.5625 : (i == 2 ? 2.8 : 6.));
            float3 input = float3(level, .61 * level, .37 * level);
            float3 out = walkDisplay(input);
            float3 mirror = walkRadiance(out);
            float3 white = walkRadiance(float3(1.));
            result[i] = float4(out.x,distance(input,mirror),white.x,walkDisplay(white).x);
        }
        """)
        let values = try probe(rig(count: 0, colors: nil).uniforms(eye: .zero))
        let grey: Float = 0.41
        XCTAssertEqual(values[0].x, pow(grey / (1 + 0.36 * grey), 1 / Float(2.2)), accuracy: 0.0001)
        for (a, b) in zip(values, values.dropFirst()) {
            XCTAssertGreaterThan((b.x - a.x) * 255, 4)
        }
        for v in values {
            XCTAssertLessThan(v.x, 1)
            XCTAssertLessThan(v.y, 0.0005)
            XCTAssertTrue(v.z.isFinite)
            XCTAssertGreaterThan(v.z, 6)
            XCTAssertGreaterThanOrEqual(v.w, 254.4 / Float(255))
        }
    }

    func testGauzeTransmitsTheFaceAndKeepsTheRailFixed() throws {
        let probe = try lightingProbe("gauzeTest", kernel: """
        kernel void gauzeTest(constant JourneyLight& lights [[buffer(0)]],
                              device float4* result [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float2 uv = float2(i == 0 ? .04 : .5, i == 1 ? 0. : .71);
            float3 p = float3(4.91,18.,-17.27);
            float3 b = journeyMotion(JourneySurface::gauze,p,uv,1.31,float4(0.));
            float3 c = journeyMotion(JourneySurface::gauze,p,uv,1.31,float4(0.),1.);
            float k = curtainTransmittance(uv,float2(.003),i == 3 ? .1 : .97);
            result[i] = float4(k,distance(b,p),distance(c,p),float(JourneySurface::gauze));
        }
        """)
        let values = try probe(rig(count: 0, colors: nil).uniforms(eye: .zero))
        XCTAssertEqual(values[2].w, JourneySurface.gauze.index)
        XCTAssertEqual(JourneySurface.gauze.layer, .translucent)
        XCTAssertFalse(JourneySurface.gauze.castsShadow)
        XCTAssertTrue(JourneySurface.gauze.movesBeyondBounds)
        XCTAssertEqual(values[1].y, 0)
        XCTAssertGreaterThan(values[2].y, 0.001)
        XCTAssertGreaterThan(values[2].x, 0.8)
        for value in values {
            XCTAssertEqual(value.z, 0)
            XCTAssertLessThanOrEqual(value.y, 0.033)
            XCTAssertGreaterThan(value.x, 0)
            XCTAssertLessThan(value.x, 1)
        }
        for index in [0, 1, 3] { XCTAssertLessThan(values[index].x, values[2].x - 0.17) }
    }

    func testACloudGapAttenuatesTheDescentButLeavesTheLookoutInClearAir() throws {
        let bank: SIMD4<Float> = [-13.7, 18.1, 7.31, 0.057]
        let cap: SIMD2<Float> = [20.71, 23.837]
        let layer = rig(count: 0, colors: nil, mist: bank, ceiling: cap)
        try layer.validate()
        XCTAssertThrowsError(try rig(count: 0, colors: nil, ceiling: cap).validate())
        for bad: SIMD2<Float> in [[22, 22], [23, 21], [18, 18.01], [.nan, 21], [20, .infinity]] {
            XCTAssertThrowsError(try rig(count: 0, colors: nil, mist: bank, ceiling: bad).validate())
        }
        let probe = try lightingProbe("cloudGap", kernel: """
        kernel void cloudGap(constant JourneyLight& lights [[buffer(0)]],
                             device float4* result [[buffer(1)]], uint i [[thread_position_in_grid]]) {
            float3 high = float3(4.071, 25.51, 2.311);
            float3 low = float3(9.831, 20., -1.713);
            float3 eye = i == 2 ? low : high;
            float3 ray = i == 2 ? high-low : low-high;
            if (i == 0) ray.y = 0.;
            if (i == 3) eye.y -= 6.;
            result[i] = journeyMist(float3(1.), eye, ray, 2., lights);
        }
        """)
        let frame = layer.uniforms(eye: .zero)
        XCTAssertEqual(frame.mistCeiling, cap)
        let results = try probe(frame)
        XCTAssertEqual(results[0], SIMD4(repeating: 1))
        for index in [1, 2] {
            XCTAssertGreaterThan(results[index].w, results[3].w)
            XCTAssertLessThan(results[index].w, 0.95)
        }
        XCTAssertGreaterThan(results[3].w, 0.4)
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
