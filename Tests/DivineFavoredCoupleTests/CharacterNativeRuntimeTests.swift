import CoreImage
import CryptoKit
@testable import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

final class CharacterNativeRuntimeTests: XCTestCase {
    private var package: URL {
        URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/DivineFavoredCoupleApp/Resources/LiQingran3D")
    }

    private func sampleSurface(_ name: String, count: Int, kernelSource: String) throws -> [SIMD4<Float>] {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let shader = package.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Rendering/Shaders.metal")
        let source = try MetalLibraryLoader.shaderSource([shader]) + kernelSource
        let library = try device.makeLibrary(source: source, options: nil)
        let kernel = try XCTUnwrap(library.makeFunction(name: name))
        let pipeline = try device.makeComputePipelineState(function: kernel)
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
        let buffer = try XCTUnwrap(device.makeBuffer(length: MemoryLayout<SIMD4<Float>>.stride * count, options: .storageModeShared))
        encoder.setComputePipelineState(pipeline)
        encoder.setBuffer(buffer, offset: 0, index: 0)
        encoder.dispatchThreads(MTLSize(width: count, height: 1, depth: 1),
                                threadsPerThreadgroup: MTLSize(width: pipeline.threadExecutionWidth, height: 1, depth: 1))
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        if let error = command.error { throw error }
        XCTAssertEqual(command.status, .completed, "\(name) did not finish")
        let data = buffer.contents().bindMemory(to: SIMD4<Float>.self, capacity: count)
        return Array(UnsafeBufferPointer(start: data, count: count))
    }

    func testRaisedSleeveFollowsTheExportedCornerThroughTheReachAndRelease() throws {
        struct Packet: Decodable { let motion: JourneyMotion }
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "quiet_reply.runtime", withExtension: "json"))
        let motion = try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion
        let take = try XCTUnwrap(motion.heroine)
        let rig = try JSONDecoder().decode(CharacterRigAnimation.self,
                                            from: Data(contentsOf: package.appendingPathComponent("liqingran.rig.json")))
        let arm = try XCTUnwrap(rig.bones.firstIndex { $0.name == "forearm_R" })
        let player = try CharacterRigPlayer(rig: rig, device: device)
        // The lowest sewn corner in the rest mesh is fully assigned to
        // forearm_R. These are independently evaluated 48 Hz DCC targets.
        let corner = SIMD4<Float>(0.54056817, 0.7055487, 0.10330294, 1)
        let references: [(Int, SIMD3<Float>)] = [
            (201, [0.537019, 0.701858, 0.098478]), (231, [0.631357, 0.821251, -0.310489]),
            (245, [0.538186, 1.183882, -0.592765]), (253, [0.513963, 1.242668, -0.626282]),
            (297, [0.556653, 1.266087, -0.647748]), (336, [0.557675, 1.262501, -0.642601]),
            (375, [0.571125, 1.227001, -0.565445]), (397, [0.576736, 0.878343, -0.462298]),
            (421, [0.480886, 0.713804, -0.339308]), (446, [0.542629, 0.672385, -0.061016])
        ]
        var cloth: [ChapterDrape.Draw] = []
        var skin: [SIMD4<Float>] = []
        let stance = try traveller(phase: 0, travelWeight: 0)
        for (frame, _) in references {
            var drape = ChapterDrape.openAir
            drape.take = try XCTUnwrap(take.sample(at: Float(frame) / 48))
            player.show(time: 1, traveller: stance, gaze: .ahead, drape: drape)
            cloth.append(player.sleeve)
            let bones = player.buffer.contents().assumingMemoryBound(to: simd_float4x4.self)
            skin.append(bones[arm] * corner)
        }
        XCTAssertEqual(cloth.first, ChapterDrape.Draw())
        XCTAssertEqual(cloth.last, ChapterDrape.Draw())
        player.show(time: 7, traveller: stance, gaze: .ahead)
        XCTAssertEqual(player.sleeve, ChapterDrape.Draw())
        try checkSleeve(on: device, cloth: cloth, skin: skin, references: references)
    }

    func testStitchingCarriesBothSilkCornersThroughTheTwoPullsAndPause() throws {
        struct Packet: Decodable { let motion: JourneyMotion }
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "needle_light.runtime", withExtension: "json"))
        let motion = try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion
        let take = try XCTUnwrap(motion.heroine)
        let rig = try JSONDecoder().decode(CharacterRigAnimation.self,
                                           from: Data(contentsOf: package.appendingPathComponent("liqingran.rig.json")))
        let vertices = try XCTUnwrap(take.costume).fittedVertices(
            manifestURL: package.appendingPathComponent("liqingran.native.json"))
        let player = try CharacterRigPlayer(rig: rig, device: device)
        let stance = try traveller(phase: 0, travelWeight: 0)
        // The lowest bound corners of the original travelling sleeves. Read
        // their seated coordinates from the actual fitted vertex buffer.
        let leftIndex = 73_905, rightIndex = 77_875
        let leftArm = try XCTUnwrap(rig.bones.firstIndex { $0.name == "forearm_L" })
        let rightArm = try XCTUnwrap(rig.bones.firstIndex { $0.name == "forearm_R" })
        func corner(_ index: Int) throws -> SIMD4<Float> {
            let offset = index * 96
            guard offset + 16 <= vertices.count else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            let p = vertices.withUnsafeBytes { $0.loadUnaligned(fromByteOffset: offset, as: SIMD3<Float>.self) }
            return SIMD4(p, 1)
        }
        let left = try corner(leftIndex), right = try corner(rightIndex)
        // Independent Blender samples, including half ticks, visited out of order.
        let samples: [(Int, SIMD3<Float>, SIMD3<Float>)] = [
            (0, [-0.3449484, 0.2827983, -0.6491475], [0.2432558, 0.2729762, -0.6559788]),
            (281, [-0.3516996, 0.2816139, -0.6442759], [0.4905639, 0.4357993, -0.6229398]),
            (213, [-0.3497889, 0.2820390, -0.6457650], [0.4588165, 0.4145660, -0.6358357]),
            (131, [-0.3440460, 0.2831516, -0.6499597], [0.4299084, 0.3608101, -0.6306358]),
            (339, [-0.3520729, 0.2813960, -0.6438540], [0.4605958, 0.4163941, -0.6329316]),
            (703, [-0.3514861, 0.2815169, -0.6443060], [0.4413772, 0.4056720, -0.6400877]),
            (629, [-0.3444240, 0.2831861, -0.6497881], [0.3883434, 0.3552413, -0.6475319]),
            (889, [-0.3432174, 0.2833442, -0.6505793], [0.4237263, 0.3537326, -0.6299016]),
            (960, [-0.3423521, 0.2835821, -0.6512551], [0.4078087, 0.3463861, -0.6346535]),
            (441, [-0.3409903, 0.2839983, -0.6523482], [0.4297012, 0.3559785, -0.6291555])
        ]
        var cloth: [ChapterDrape.Draw] = []
        var skin: [SIMD4<Float>] = []
        var references: [(Int, SIMD3<Float>)] = []
        for (tick, l, r) in samples {
            var drape = ChapterDrape.openAir
            drape.take = try XCTUnwrap(take.sample(at: Float(tick) / 48))
            player.show(time: 1, traveller: stance, gaze: .ahead, drape: drape)
            let bones = player.buffer.contents().assumingMemoryBound(to: simd_float4x4.self)
            skin += [bones[leftArm] * left, bones[rightArm] * right]
            cloth += [player.leftSleeve, player.sleeve]
            references += [(tick, l), (tick, r)]
        }
        try checkSleeve(on: device, cloth: cloth, skin: skin, references: references)
        player.show(time: 2, traveller: stance, gaze: .ahead)
        XCTAssertEqual(player.sleeve, ChapterDrape.Draw())
        XCTAssertEqual(player.leftSleeve, ChapterDrape.Draw())
    }

    private func checkSleeve(on device: MTLDevice, cloth: [ChapterDrape.Draw], skin: [SIMD4<Float>],
                             references: [(Int, SIMD3<Float>)]) throws {
        guard cloth.count == references.count, skin.count == references.count else {
            return XCTFail("Missing sleeve samples")
        }
        let shader = package.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Rendering/Shaders.metal")
        let source = try MetalLibraryLoader.shaderSource([shader]) + """
        kernel void checkSleeve(constant ChapterCloth *cloth [[buffer(0)]],
                                constant float4 *skin [[buffer(1)]], device float4 *out [[buffer(2)]],
                                uint i [[thread_position_in_grid]]) {
            float4 p = skin[i];
            float3 n = normalize(float3(.31,.93,.14)), t = normalize(cross(n, float3(0,0,1)));
            float4 inside = p + float4(t * .0002, 0);
            float3 n2 = n, t2 = t;
            hangSleeve(cloth[i], p, n, t);
            hangSleeve(cloth[i], inside, n2, t2);
            float3 chord = (inside.xyz-p.xyz)/.0002;
            out[2*i] = float4(p.xyz, abs(dot(normalize(n),normalize(t))));
            out[2*i+1] = float4(length(t-chord), length(n), length(t), sizeof(ChapterCloth));
        }
        """
        let library = try device.makeLibrary(source: source, options: nil)
        let kernel = try XCTUnwrap(library.makeFunction(name: "checkSleeve"))
        let pipeline = try device.makeComputePipelineState(function: kernel)
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
        let count = references.count
        let bytes = MemoryLayout<SIMD4<Float>>.stride * count
        let result = try XCTUnwrap(device.makeBuffer(length: 2 * bytes, options: .storageModeShared))
        encoder.setComputePipelineState(pipeline)
        encoder.setBytes(cloth, length: count * MemoryLayout<ChapterDrape.Draw>.stride, index: 0)
        encoder.setBytes(skin, length: bytes, index: 1)
        encoder.setBuffer(result, offset: 0, index: 2)
        encoder.dispatchThreads(MTLSize(width: count, height: 1, depth: 1),
                                threadsPerThreadgroup: MTLSize(width: count, height: 1, depth: 1))
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        if let error = command.error { throw error }
        XCTAssertEqual(command.status, .completed)
        let samples = result.contents().bindMemory(to: SIMD4<Float>.self, capacity: 2 * count)
        for (i, point) in references.enumerated() {
            let v = samples[2 * i], tangent = samples[2 * i + 1]
            let error = simd_distance(SIMD3(v.x, v.y, v.z), point.1)
            XCTAssertLessThan(error, 0.00015, "48 Hz sample \(point.0)")
            XCTAssertLessThan(v.w, 0.0001)
            XCTAssertLessThan(tangent.x, 0.006)
            XCTAssertGreaterThan(min(tangent.y, tangent.z), 0.1)
            XCTAssertEqual(tangent.w, Float(MemoryLayout<ChapterDrape.Draw>.stride))
        }
    }

    func testNaturalBlinkRetracesTheSameSculptWithoutRetimingAuthoredHolds() throws {
        let count = 257
        let poses = try sampleSurface("sampleLidTravel", count: count, kernelSource: """
        kernel void sampleLidTravel(device float4 *out [[buffer(0)]], uint i [[thread_position_in_grid]]) {
            float t = float(i) / 256.;
            float closing = mix(2.52, 2.61, t);
            float opening = mix(2.80, 2.64, t);
            out[i] = float4(lidClosure(closing, -1.), lidClosure(opening, -1.),
                            lidClosure(2.625, t), lidClosure(closing + 4.65, -1.));
        }
        """)
        for (i, sample) in poses.enumerated() {
            XCTAssertTrue((0...1).contains(sample.x))
            XCTAssertEqual(sample.x, sample.y, accuracy: 0.00002)
            XCTAssertEqual(sample.x, sample.w, accuracy: 0.00003)
            XCTAssertEqual(sample.z, Float(i) / 256, accuracy: 0.000001)
            if i > 0 { XCTAssertGreaterThan(sample.x, poses[i - 1].x) }
        }
        XCTAssertEqual(poses[0].x, 0, accuracy: 0.000001)
        XCTAssertEqual(poses[count - 1].x, 1, accuracy: 0.000001)
    }

    func testIrisRefractionStaysContinuousAcrossTheCorneaAndStopsAtTheSclera() throws {
        let count = 65
        let samples = try sampleSurface("inspectCornea", count: count, kernelSource: """
        kernel void inspectCornea(device float4 *out [[buffer(0)]], uint i [[thread_position_in_grid]],
                                  uint count [[threads_per_grid]]) {
            float2 uv = float2(float(i) / float(count - 1), .5);
            float3 t(1, 0, 0), b(0, 1, 0);
            out[i] = float4(irisProjection(uv, float3(0, 0, 1), t, b).x,
                            irisProjection(uv, float3(.8, 0, .6), t, b).x,
                            irisProjection(uv, float3(-.8, 0, .6), t, b).x,
                            irisProjection(uv.yx, float3(0, .8, .6), t, b).y);
        }
        """)
        // A 32 mm chart should displace the pigment by less than the depth of
        // the clear cap, with no mirror reversal or folds at the limbus.
        let centre = samples[count / 2]
        XCTAssertGreaterThan(centre.y - centre.x, 0.01)
        XCTAssertLessThan(centre.y - centre.x, 0.034)
        for i in 0..<count {
            let u = Float(i) / Float(count - 1)
            let p = samples[i]
            XCTAssertEqual(p.x, u, accuracy: 0.00001)
            XCTAssertEqual(p.y + p.z, 2 * u, accuracy: 0.00001)
            XCTAssertEqual(p.y, p.w, accuracy: 0.00001)
            if abs(u - 0.5) > 0.31 {
                XCTAssertEqual(p.y, u, accuracy: 0.00001)
            }
            if i > 0 {
                XCTAssertGreaterThan(p.y, samples[i - 1].y)
                XCTAssertGreaterThan(p.z, samples[i - 1].z)
            }
        }
    }

    func testIrisMovesBeforeTheHeadWithoutPullingTheCornersOrFoldingThePigment() throws {
        let count = 129
        let chart = try sampleSurface("inspectIrisTravel", count: count, kernelSource: """
        kernel void inspectIrisTravel(device float4 *out [[buffer(0)]], uint i [[thread_position_in_grid]],
                                      uint count [[threads_per_grid]]) {
            float2 uv = float2(.5, float(i) / float(count - 1));
            out[i] = float4(irisPigment(uv, float2(0, 0)).y,
                            irisPigment(uv, float2(0, -.0016)).y,
                            irisPigment(uv, float2(0, .2)).y,
                            irisPigment(uv, float2(0, -.2)).y);
        }
        """)
        for i in chart.indices {
            let v = Float(i) / Float(count - 1)
            XCTAssertEqual(chart[i].x, v, accuracy: 0.00001)
            if abs(v - 0.5) > 0.43 {
                XCTAssertEqual(chart[i], SIMD4(repeating: v))
            }
            if i > 0 {
                for j in 1...3 { XCTAssertGreaterThan(chart[i][j], chart[i - 1][j]) }
            }
        }
        XCTAssertEqual(chart[count / 2].y, 0.55, accuracy: 0.0001)
        XCTAssertEqual(chart[count / 2].z, 0.5 - 0.0023 / 0.032, accuracy: 0.0001)
    }

    func testBackscatterTracksThicknessAndStopsAtTheLitSide() throws {
        let count = 65
        let samples = try sampleSurface("inspectTransmission", count: count, kernelSource: """
        kernel void inspectTransmission(device float4 *out [[buffer(0)]], uint i [[thread_position_in_grid]],
                                        uint count [[threads_per_grid]]) {
            float cosine = 2. * float(i) / float(count - 1) - 1.;
            float3 rim = skinBackscatter(cosine, 1., .31, 1., 0.);
            float flat = skinBackscatter(cosine, 0., .01, 1., 0.).r;
            float hidden = skinBackscatter(cosine, 1., .31, 0., 0.).r;
            float thick = skinBackscatter(cosine, 0., .31, 1., 0.).r;
            out[i] = float4(rim.r, rim.g, thick, flat + hidden);
        }
        """)
        let back = samples[0]
        XCTAssertGreaterThan(back.x, 0.1)
        XCTAssertLessThan(back.x, 0.16)
        XCTAssertGreaterThan(back.y, 0)
        XCTAssertLessThan(back.y, back.x)
        XCTAssertGreaterThan(back.z, 0)
        XCTAssertLessThan(back.z, back.x / 4)
        XCTAssertEqual(samples[count - 1], .zero)
        for (index, sample) in samples.enumerated() {
            XCTAssertEqual(sample.w, 0, accuracy: 1e-6)
            if index > 0 {
                XCTAssertLessThanOrEqual(sample.x, samples[index - 1].x + 1e-6)
            }
        }
    }

    func testSkinReturnDiminishesTowardTheFrontOfTheCheek() throws {
        let rows = try sampleSurface("inspectCheek", count: 33, kernelSource: """
        kernel void inspectCheek(device float4 *out [[buffer(0)]], uint i [[thread_position_in_grid]],
                                 uint count [[threads_per_grid]]) {
            float facing = float(i) / float(count - 1);
            out[i] = float4(skinBackscatter(-.7, .9, .24, .9, facing), facing);
        }
        """)
        for (a, b) in zip(rows, rows.dropFirst()) {
            XCTAssertGreaterThanOrEqual(a.x + 1e-6, b.x)
            XCTAssertLessThan(a.x - b.x, 0.01)
        }
        let edge = try XCTUnwrap(rows.first)
        let front = try XCTUnwrap(rows.last)
        XCTAssertGreaterThan(front.x, 0)
        XCTAssertLessThan(front.x, edge.x * 0.25)
        XCTAssertEqual(front.y / front.x, edge.y / edge.x, accuracy: 1e-5)
    }

    func testRecessedSkinShadesGrazingLightAndReturnsOnlyDiffuseColour() throws {
        let samples = try sampleSurface("inspectSkinFold", count: 65, kernelSource: """
        kernel void inspectSkinFold(device float4 *out [[buffer(0)]], uint i [[thread_position_in_grid]],
                                    uint count [[threads_per_grid]]) {
            float t = float(i) / float(count - 1);
            float3 bounce = skinFoldBounce(t, .12);
            out[i] = float4(skinHorizon(t, 0.), skinHorizon(t, 1.), bounce.r,
                            skinFoldBounce(t, 1.).r + skinFoldBounce(0., t).r);
        }
        """)
        let exposed = try XCTUnwrap(samples.first)
        let enclosed = try XCTUnwrap(samples.last)
        XCTAssertEqual(exposed.x, 1, accuracy: 1e-6)
        XCTAssertGreaterThan(enclosed.x, 0)
        XCTAssertLessThan(enclosed.x, 0.2)
        XCTAssertEqual(exposed.z, 0, accuracy: 1e-6)
        XCTAssertGreaterThan(enclosed.z, 0.05)
        XCTAssertLessThan(enclosed.z, 0.1)
        for (index, point) in samples.enumerated() {
            XCTAssertEqual(point.y, 1, accuracy: 1e-6)
            XCTAssertEqual(point.w, 0, accuracy: 1e-6)
            if index > 0 {
                XCTAssertLessThanOrEqual(point.x, samples[index - 1].x + 1e-6)
                XCTAssertGreaterThanOrEqual(point.z + 1e-6, samples[index - 1].z)
            }
        }
    }

    func testFoldRimScattersWarmLightOnlyAlongTheGrazingArc() throws {
        let samples = try sampleSurface("inspectRim", count: 65, kernelSource: """
        kernel void inspectRim(device float4 *out [[buffer(0)]], uint i [[thread_position_in_grid]],
                               uint count [[threads_per_grid]]) {
            float t = float(i) / float(count - 1);
            float3 rim = skinRimScatter(.65, .18, .4, t);
            float masked = skinRimScatter(0., .18, .4, t).r + skinRimScatter(1., .18, .4, t).r
                         + skinRimScatter(.6, 1., .4, t).r;
            out[i] = float4(rim, masked);
        }
        """)
        let side = try XCTUnwrap(samples.first)
        XCTAssertGreaterThan(side.x, side.y)
        XCTAssertGreaterThan(side.y, side.z)
        XCTAssertGreaterThan(side.z, 0)
        XCTAssertEqual(samples.last, .zero)
        for (first, next) in zip(samples, samples.dropFirst()) {
            XCTAssertEqual(first.w, 0)
            XCTAssertLessThanOrEqual(next.x, first.x)
            XCTAssertLessThan(first.x - next.x, 0.012)
        }
    }

    func testSkinScatteringAcrossTheLightTerminator() throws {
        let count = 65
        let samples = try sampleSurface("illuminateSkin", count: count, kernelSource: """
        kernel void illuminateSkin(device float4 *out [[buffer(0)]], uint i [[thread_position_in_grid]],
                                   uint count [[threads_per_grid]]) {
            float cosine = 2. * float(i) / float(count - 1) - 1.;
            out[i] = float4(wrappedSkinDiffuse(cosine, .192), wrappedSkinDiffuse(cosine, .29),
                            wrappedSkinDiffuse(cosine, .388), cosine);
        }
        """)
        // Numerically integrate the clamped response across the scattering
        // interval. Include flat and highly curved skin, full light and deep shade.
        let taps = 128
        for (i, row) in samples.enumerated() {
            let cosine = 2 * Float(i) / Float(count - 1) - 1
            XCTAssertEqual(row.w, cosine, accuracy: 1e-6)
            for (lane, wrap) in [Float(0.192), 0.29, 0.388].enumerated() {
                var sum: Float = 0
                for tap in 0..<taps {
                    let offset = 0.72 * ((Float(tap) + 0.5) / Float(taps) - 0.5)
                    sum += max(cosine + wrap + offset, 0) / (1 + wrap)
                }
                XCTAssertEqual(row[lane], sum / Float(taps), accuracy: 0.00002, "cosine \(cosine), wrap \(wrap)")
            }
        }
    }

    func testLightingUniformsHaveTheSameLayoutOnTheGPU() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let shader = package.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Rendering/Shaders.metal")
        let source = try MetalLibraryLoader.shaderSource([shader]) + """
        kernel void inspectCharacterLighting(constant LightingUniforms& lighting [[buffer(0)]],
            device float* out [[buffer(1)]]) {
            out[0] = sizeof(Light); out[1] = sizeof(LightingUniforms);
            out[2] = lighting.activeLightCount; out[3] = lighting.lights[0].type;
            out[4] = lighting.lights[0].intensity; out[5] = lighting.lights[0].color.x;
            out[6] = lighting.irisTravel.x; out[7] = lighting.irisTravel.y;
        }
        """
        let library = try device.makeLibrary(source: source, options: nil)
        let pipeline = try device.makeComputePipelineState(function: XCTUnwrap(library.makeFunction(name: "inspectCharacterLighting")))
        let queue = try XCTUnwrap(device.makeCommandQueue()), command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
        var uniforms = LightingUniforms()
        uniforms.activeLightCount = 2
        uniforms.irisTravel = SIMD2(0.00041, -0.0017)
        uniforms.lights.0 = LightUniforms(Light(type: .directional, color: SIMD3(0.8,0.6,0.5), intensity: 2))
        let result = try XCTUnwrap(device.makeBuffer(length: 32, options: .storageModeShared))
        encoder.setComputePipelineState(pipeline)
        encoder.setBytes(&uniforms,length: MemoryLayout<LightingUniforms>.stride,index: 0)
        encoder.setBuffer(result,offset: 0,index: 1)
        encoder.dispatchThreads(MTLSize(width: 1,height: 1,depth: 1),threadsPerThreadgroup: MTLSize(width: 1,height: 1,depth: 1))
        encoder.endEncoding();command.commit();command.waitUntilCompleted()
        let values = result.contents().bindMemory(to: Float.self,capacity: 8)
        XCTAssertEqual(values[6], uniforms.irisTravel.x)
        XCTAssertEqual(values[7], uniforms.irisTravel.y)
        XCTAssertEqual(values[0],Float(MemoryLayout<LightUniforms>.stride))
        XCTAssertEqual(values[1],Float(MemoryLayout<LightingUniforms>.stride))
        XCTAssertEqual(values[2],2);XCTAssertEqual(values[3],0)
        XCTAssertEqual(values[4],2);XCTAssertEqual(values[5],0.8,accuracy: 0.001)
    }

    /// Her surface uniforms keep one layout on the CPU and the GPU, and the cloud reads one point of its field for every
    /// surface on a line of sight from the lens, and another point on another line.
    func testCloudErosionUniformsKeepTheirLayoutAndReadOnePointPerLineOfSight() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let shader = package.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Rendering/Shaders.metal")
        let source = try MetalLibraryLoader.shaderSource([shader]) + """
        kernel void inspectCloudErosion(constant CharacterSurfaceUniforms& surface [[buffer(0)]],
            device float* out [[buffer(1)]]) {
            out[0] = sizeof(CharacterSurfaceUniforms); out[1] = uint(surface.finish); out[2] = surface.hasDetail;
            out[3] = surface.cloudDissolve;
            out[4] = surface.cloudLens.x; out[5] = surface.cloudLens.y; out[6] = surface.cloudLens.z;
            out[7] = surface.cloudCentre.x; out[8] = surface.cloudCentre.y; out[9] = surface.cloudCentre.z;
            float3 sight = normalize(surface.cloudCentre - surface.cloudLens + float3(.21, -.34, .12));
            for (int k = 0; k < 3; k++) {
                out[10 + k] = cloudFolds(cloudSight(surface.cloudLens + sight * (3.6 + .3 * k), surface));
            }
            float3 other = normalize(sight + float3(0, .05, 0));
            out[13] = cloudFolds(cloudSight(surface.cloudLens + other * 3.9, surface));
            out[14] = surface.fibreVariance;
            out[15] = surface.ceremonialDye.x;
            out[16] = surface.ceremonialDye.w;
        }
        """
        let library = try device.makeLibrary(source: source, options: nil)
        let pipeline = try device.makeComputePipelineState(function: XCTUnwrap(library.makeFunction(name: "inspectCloudErosion")))
        let queue = try XCTUnwrap(device.makeCommandQueue()), command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
        var surface = CharacterSurfaceUniforms(CharacterSurfaceMaterial(
            color: SIMD3(0.5, 0.4, 0.3), roughness: 0.6, metallic: 0, surface: .cloth, albedo: nil, detail: nil))
        surface.cloudDissolve = 0.43
        surface.fibreVariance = 0.12
        surface.cloudLens = SIMD3(4.45, 1.93, -3.08)
        surface.cloudCentre = SIMD3(0.12, 0.90, -0.31)
        surface.ceremonialDye = SIMD4(0.37, 0.15, 0.03, 0.86)
        let samples = 17
        let result = try XCTUnwrap(device.makeBuffer(length: samples * MemoryLayout<Float>.stride, options: .storageModeShared))
        encoder.setComputePipelineState(pipeline)
        encoder.setBytes(&surface, length: MemoryLayout<CharacterSurfaceUniforms>.stride, index: 0)
        encoder.setBuffer(result, offset: 0, index: 1)
        encoder.dispatchThreads(MTLSize(width: 1, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: 1, height: 1, depth: 1))
        encoder.endEncoding(); command.commit(); command.waitUntilCompleted()
        let values = Array(UnsafeBufferPointer(start: result.contents().bindMemory(to: Float.self, capacity: samples), count: samples))
        XCTAssertEqual(values[14], surface.fibreVariance)
        XCTAssertEqual(values[15], surface.ceremonialDye.x)
        XCTAssertEqual(values[16], surface.ceremonialDye.w)
        XCTAssertEqual(values[0], Float(MemoryLayout<CharacterSurfaceUniforms>.stride))
        XCTAssertEqual(Array(values[1...9]), [3, 0, 0.43, 4.45, 1.93, -3.08, 0.12, 0.90, -0.31])
        XCTAssertEqual(values[10], values[11], accuracy: 1e-5)
        XCTAssertEqual(values[10], values[12], accuracy: 1e-5)
        XCTAssertGreaterThan(abs(values[13] - values[10]), 0.01, "another line of sight reads elsewhere in the field")
    }

    func testStandingHeightUsesTheScalpAndBothSolesInWorldMetres() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let mesh = try XCTUnwrap(asset.mesh(forLOD: 0))
        let origin = SIMD3<Float>(0.7, 0.36, -1.8)
        let placement = CharacterPlacement.model(at: origin, facing: 0.9, metreCoordinates: asset.usesMetreCoordinates)
        XCTAssertEqual(placement.columns.3, SIMD4(origin, 1))

        func extent(_ group: MeshGroup, _ prefix: String, top: Bool) throws -> Float {
            let surface = try XCTUnwrap(mesh.getMesh(group))
            let points = surface.vertices.contents().bindMemory(to: CharacterVertex.self, capacity: surface.vertexCount)
            let indices = surface.indices.contents().bindMemory(to: UInt32.self, capacity: surface.indexCount)
            let parts = surface.submeshes.filter { $0.id.hasPrefix(prefix) }
            XCTAssertFalse(parts.isEmpty, prefix)
            var edge: Float = top ? -.infinity : .infinity
            for part in parts {
                for i in part.indexStart..<(part.indexStart + part.indexCount) {
                    let y = (placement * SIMD4(points[Int(indices[i])].position, 1)).y
                    edge = top ? max(edge, y) : min(edge, y)
                }
            }
            return edge
        }

        let crown = try extent(.body, "Qingran complexion_", top: true)
        for side in ["L", "R"] {
            let sole = try extent(.innerRobe, "Tailored shoe_" + side + "_", top: false)
            XCTAssertEqual(crown - sole, 1.69, accuracy: 0.00001)
        }
    }

    func testRaisedBrowHairsOverlayTwoArchesSharingOneStrokeAtlas() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let face = try XCTUnwrap(asset.mesh(forLOD: 0)?.getMesh(.face))
        let order = face.submeshes.map(\.id)
        let raised = try XCTUnwrap(order.firstIndex(of: "Sable eyebrows_0"))
        let hairs = try XCTUnwrap(asset.authoredMaterials[face.submeshes[raised].materialId])
        XCTAssertNil(hairs.detail)
        let profile = try XCTUnwrap(hairs.albedo)
        XCTAssertEqual(profile.width, 64)
        XCTAssertEqual(profile.height, 64)
        let strokes = try ["Brush brow R_0", "Brush brow L_0"].map { name in
            let index = try XCTUnwrap(order.firstIndex(of: name))
            XCTAssertLessThan(index, raised)
            let arch = try XCTUnwrap(asset.authoredMaterials[face.submeshes[index].materialId])
            let colour = try XCTUnwrap(arch.albedo)
            let detail = try XCTUnwrap(arch.detail)
            for image in [colour, detail] {
                XCTAssertEqual(image.width, 256)
                XCTAssertEqual(image.height, 1024)
                XCTAssertGreaterThan(image.mipmapLevelCount, 1)
            }
            XCTAssertFalse(colour === profile)
            return colour
        }
        XCTAssertTrue(strokes[0] === strokes[1])
    }

    func testLooseLengthsBlendBetweenDepthWritingCardsAndFineHairs() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let mesh = try XCTUnwrap(asset.mesh(forLOD: 0)?.getMesh(.hair))
        let expected: Set<String> = ["Inner cascade_0", "Layered black silk_0", "HairCards_LOD0_back_0", "HairCards_LOD0_flyaways_0"]
        var lengths = Set<String>()
        var opaque = Set<String>()
        var strands = 0
        for part in mesh.submeshes {
            let material = try XCTUnwrap(asset.authoredMaterials[part.materialId])
            let layered = HairLayers.readsDepthOnly(part: part.id, material: material)
            let variance = HairLayers.fibreVariance(part: part.id)
            if part.id == "Combed crown_0" {
                XCTAssertGreaterThan(variance, 0)
            } else {
                XCTAssertEqual(variance, 0, part.id)
            }
            if material.coverage == .strand {
                XCTAssertTrue(layered, part.id)
                strands += 1
            } else if layered {
                lengths.insert(part.id)
            } else {
                opaque.insert(part.id)
            }
        }
        let ends = "Falling sidelocks_1"
        XCTAssertEqual(lengths, expected.union([ends]))
        func layer(_ part: String) throws -> CharacterSurfaceMaterial {
            let meshPart = try XCTUnwrap(mesh.submeshes.first { $0.id == part })
            XCTAssertGreaterThan(meshPart.indexCount, 0, part)
            return try XCTUnwrap(asset.authoredMaterials[meshPart.materialId])
        }
        let roots = try layer("Falling sidelocks_0")
        let tips = try layer(ends)
        XCTAssertTrue(try XCTUnwrap(roots.albedo) === XCTUnwrap(tips.albedo))
        XCTAssertTrue(try XCTUnwrap(roots.detail) === XCTUnwrap(tips.detail))
        XCTAssertGreaterThan(strands, 0)
        XCTAssertTrue(opaque.isSuperset(of: ["Combed crown_0", "HairCards_LOD0_crown_0", "Swept forelocks_0", "Falling sidelocks_0"]))
    }

    /// Sample the inner corner, lower rim and dry fold on the skin chart at
    /// the loader's bottom-left origin. Premultiplying would darken the three
    /// tissue channels as the fourth approaches zero at the tear duct.
    private func checkLidMap(_ texture: MTLTexture) throws {
        guard texture.width == 2048, texture.height == 2048,
              [.rgba8Unorm, .bgra8Unorm].contains(texture.pixelFormat) else {
            XCTFail("Expected the full linear skin response chart")
            return
        }
        let width = 640, height = 64
        let stride = width * 4
        let buffer = try XCTUnwrap(texture.device.makeBuffer(length: stride * height, options: .storageModeShared))
        let queue = try XCTUnwrap(texture.device.makeCommandQueue())
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let blit = try XCTUnwrap(command.makeBlitCommandEncoder())
        let origin = MTLOrigin(x: 704, y: 1408, z: 0)
        blit.copy(from: texture, sourceSlice: 0, sourceLevel: 0, sourceOrigin: origin,
                  sourceSize: MTLSize(width: width, height: height, depth: 1),
                  to: buffer, destinationOffset: 0, destinationBytesPerRow: stride, destinationBytesPerImage: buffer.length)
        blit.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        guard command.status == .completed else {
            XCTFail("Skin response read failed: \(String(describing: command.error))")
            return
        }

        let data = buffer.contents().assumingMemoryBound(to: UInt8.self)
        let red = texture.pixelFormat == .rgba8Unorm ? 0 : 2
        for (x, y) in [(797, 580), (735, 595)] {
            for u in [x, texture.width - x - 1] {
                let pixel = texture.height - 1 - y - origin.y
                let index = pixel * stride + (u - origin.x) * 4
                XCTAssertGreaterThan(data[index + red], 86)
                XCTAssertGreaterThan(data[index + 1], 198)
                XCTAssertGreaterThan(data[index + 2 - red], 172)
                XCTAssertLessThan(data[index + 3], 90)
            }
        }
        for x in [742, 1305] {
            XCTAssertEqual(data[(texture.height - 1 - 618 - origin.y) * stride + (x - origin.x) * 4 + 3], 255)
        }
    }

    @MainActor
    func testLocalLightFollowsTheCurrentDrawAndDoesNotLeakIntoTheNextPortrait() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: CharacterNativePackage.loadBundled(device: device))
        renderer.update(time: 0, seconds: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        renderer.modelMatrix = CharacterPlacement.model(at: .zero, facing: 0, metreCoordinates: true)
        let unit = CharacterPlacement.metresPerUnit
        let face = SIMD3<Float>(0, 1.542, -0.065) * unit
        func sample(_ label: String, color: SIMD3<Float>? = nil) throws -> [UInt8] {
            var room = JourneyLighting.Uniforms()
            if let color {
                room.glow.w = 1
                room.near[0] = SIMD4(face + SIMD3(-0.34, 0.22, -0.43), 1.91)
                room.nearColors[0] = SIMD4(color, 0)
            }
            return try capture(renderer, device: device, eye: face - SIMD3(0, 0, 1.6 * unit), target: face,
                               name: "Lamp" + label, room: room,
                               framing: .portrait(width: 448, height: 512, metres: 0.36, distance: 1.6))
        }
        let off = try sample("Before")
        let warm = try sample("Warm", color: [1.3, 0.47, 0.09])
        let cool = try sample("Cool", color: [0.09, 0.47, 1.3])
        let after = try sample("After")
        var affected = 0
        for i in stride(from: 0, to: warm.count, by: 4) {
            // BGRA. Only the direct lamp colour changes. A global exposure
            // change, a detached point light or a stale binding all fail.
            if Int(warm[i + 2]) - Int(cool[i + 2]) > 5 && Int(cool[i]) - Int(warm[i]) > 5 {
                affected += 1
            }
        }
        XCTAssertGreaterThan(affected, 4_000)
        XCTAssertTrue(off.elementsEqual(after), "Room light survived a change of pass")
    }

    @MainActor
    func testBundledHumanRendersFromBothSidesAndWalksInTheActualWorld() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let renderer = try Character3DRenderer(device: device, asset: asset)
        XCTAssertTrue(renderer.usesMetreCoordinates)
        XCTAssertTrue(renderer.usesAuthoredSurfaces)
        XCTAssertGreaterThan(renderer.totalVertexCount, 100_000)
        XCTAssertEqual(renderer.boneCount, 60)
        let mesh = try XCTUnwrap(asset.mesh(forLOD: 0))
        XCTAssertEqual(Set(mesh.meshes.keys), Set(MeshGroup.allCases))
        let eye = try XCTUnwrap(asset.authoredMaterials.values.first { $0.surface == .eye })
        // The head and the body occupy independent UV tiles. Dictionary order must not select the portrait.
        let manifestURL = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.native", withExtension: "json"))
        let manifest = try JSONDecoder().decode(CharacterNativePackage.self, from: Data(contentsOf: manifestURL))
        XCTAssertEqual(manifest.schemaVersion, 4)
        XCTAssertLessThanOrEqual(manifest.indexCount / 3, 320_000)
        let plain = try XCTUnwrap(manifest.travelCloth)
        let woven = manifest.materials.filter { $0.surface == .cloth && $0.albedo != nil }
        let silk = woven.filter { $0.coverage == nil }
        let drops = woven.filter { $0.coverage == .tassel }
        XCTAssertEqual(woven.count, 8)
        XCTAssertEqual(Set(drops.map(\.name)), ["Silver tassel", "Blue tassel"])
        XCTAssertTrue(Set(drops.map(\.id)).isDisjoint(with: plain.dyes.keys))
        XCTAssertEqual(silk.count, 6)
        XCTAssertEqual(Set(silk.map(\.id)), Set(plain.dyes.keys))
        for length in silk {
            let source = try XCTUnwrap(asset.authoredMaterials[length.id])
            let linen = source.dressedForTravel()
            let dye = try XCTUnwrap(plain.dyes[length.id])
            XCTAssertEqual(linen.color, SIMD3(dye[0], dye[1], dye[2]))
            XCTAssertEqual(linen.albedo?.width, 1024)
            XCTAssertEqual(linen.detail?.width, 1024)
            XCTAssertFalse(linen.albedo === source.albedo)
            XCTAssertFalse(linen.detail === source.detail)
        }
        XCTAssertTrue(eye.albedo === eye.dressedForTravel().albedo)
        func skinLayer(_ name: String) throws -> CharacterSurfaceMaterial {
            let layers = manifest.materials.filter { $0.name == name && $0.surface == .skin }
            XCTAssertEqual(layers.count, 1, name)
            let layer = try XCTUnwrap(layers.first)
            XCTAssertTrue(manifest.parts.contains { $0.material == layer.id })
            return try XCTUnwrap(asset.authoredMaterials[layer.id])
        }
        let skin = try skinLayer("Complexion")
        let body = try skinLayer("Complexion body")
        let irisAtlas = try XCTUnwrap(eye.albedo)
        let skinAtlas = try XCTUnwrap(skin.albedo)
        XCTAssertFalse(irisAtlas === skinAtlas)
        XCTAssertEqual(irisAtlas.width, 1024)
        XCTAssertEqual(skinAtlas.width, 4096)
        XCTAssertEqual(skinAtlas.height, 4096)
        let bodyAtlas = try XCTUnwrap(body.albedo)
        XCTAssertFalse(skinAtlas === bodyAtlas)
        XCTAssertEqual(bodyAtlas.width, 2048)
        XCTAssertEqual(bodyAtlas.height, 2048)
        XCTAssertEqual(body.detail?.width, 2048)
        let detail = try XCTUnwrap(skin.detail)
        XCTAssertEqual(detail.width, 2048)
        XCTAssertFalse([MTLPixelFormat.rgba8Unorm_srgb, .bgra8Unorm_srgb].contains(detail.pixelFormat))
        let response = try XCTUnwrap(skin.skinResponse)
        XCTAssertFalse(response === detail)
        XCTAssertEqual(response.width, detail.width)
        XCTAssertEqual(response.height, detail.height)
        XCTAssertTrue([MTLPixelFormat.rgba8Unorm, .bgra8Unorm].contains(response.pixelFormat))
        try checkLidMap(response)
        XCTAssertNil(body.skinResponse)
        XCTAssertEqual(CharacterSurfaceUniforms(skin).hasSkinResponse, 1)
        XCTAssertEqual(CharacterSurfaceUniforms(body).hasSkinResponse, 0)
        XCTAssertLessThan(eye.roughness, skin.roughness)
        let rig = try XCTUnwrap(asset.authoredRig)
        XCTAssertEqual(Set(rig.clips.map(\.name)), ["idle", "walking"])
        let player = try CharacterRigPlayer(rig: rig, device: device)
        let idle = palette(of: player)
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: .ahead)
        let walking = palette(of: player)
        XCTAssertNotEqual(walking, idle)
        // Whatever she was shown before, the same phase gives the same bones; travelling not at all, she stands.
        player.show(time: 2.9, traveller: try traveller(phase: 0.8, travelWeight: 0.4, lean: 0.05), gaze: .ahead)
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: .ahead)
        XCTAssertEqual(palette(of: player), walking)
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 0), gaze: .ahead)
        XCTAssertEqual(palette(of: player), idle)

        let lights = renderer.lights
        renderer.lights = []
        // This deliberately flat lighting control has fewer shades. The lit
        // frames retain the broader colour check and must differ substantially.
        let ambient = try capture(renderer, device: device, eye: SIMD3(0,1.08,-3.0), target: SIMD3(0,0.92,0),
                                  name: "LiQingran_ambient_control", minimumShades: 30)
        renderer.lights = lights
        let lit = try capture(renderer, device: device, eye: SIMD3(0,1.08,-3.0), target: SIMD3(0,0.92,0), name: "LiQingran_front")
        XCTAssertGreaterThan(zip(ambient,lit).filter { abs(Int($0)-Int($1)) > 8 }.count,20_000)
        try capture(renderer, device: device, eye: SIMD3(1.5,1.15,-2.8), target: SIMD3(0,0.92,0), name: "LiQingran_quarter")
        try capture(renderer, device: device, eye: SIMD3(0,1.08,3.0), target: SIMD3(0,0.92,0), name: "LiQingran_back")
        try capture(renderer, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0), name: "LiQingran_portrait")
        // Her blink is timed by the shader from the ambience's time, on a cycle of 4.65 s: 2.625 s into it her eyes are
        // shut and 1.975 s into it they are open. Four seconds apart, a whole standing cycle, the rig stands alike, so
        // the shader's clock alone tells the two portraits apart.
        let paused = try Character3DRenderer(device: device, asset: asset)
        paused.update(time: 6.625, seconds: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let open = try capture(paused, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0),
                               name: "LiQingran_open")
        paused.update(time: 2.625, seconds: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let shut = try capture(paused, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0),
                               name: "LiQingran_blink")
        XCTAssertGreaterThan(zip(open, shut).filter { abs(Int($0) - Int($1)) > 8 }.count, 500)

        // Use exactly the same ambient instant for the held lids, then
        // leave the council. The normal blink must resume immediately.
        let pose = try traveller(phase: 0, travelWeight: 0)
        var hold = ChapterDrape.openAir
        hold.eyelids = 1
        paused.update(time: 6.625, seconds: 0, traveller: pose, gaze: .ahead, drape: hold)
        let closedLids = try capture(paused, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0),
                               name: "LiQingran_held")
        let closedChange = zip(open, closedLids).filter { abs(Int($0) - Int($1)) > 8 }.count
        XCTAssertGreaterThan(closedChange, 500)
        hold.eyelids = 0
        paused.update(time: 6.625, seconds: 0, traveller: pose, gaze: .ahead, drape: hold)
        let again = try capture(paused, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0),
                                name: "LiQingran_reopened")
        XCTAssertLessThan(zip(open, again).filter { abs(Int($0) - Int($1)) > 8 }.count, closedChange / 10)
        paused.update(time: 2.625, seconds: 0, traveller: pose, gaze: .ahead)
        XCTAssertNil(paused.eyelids)
        // Replay the same instant with only the cheek absorption changed.
        // Pixel order here is BGRA8 before the PNG conversion.
        hold.blush = 1
        paused.update(time: 6.625, seconds: 0, traveller: pose, gaze: .ahead, drape: hold)
        let cheeks = try capture(paused, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0),
                                 name: "LiQingran_cheeks")
        var warmer = 0
        for i in stride(from: 0, to: cheeks.count, by: 4) {
            if Int(again[i+1]) - Int(cheeks[i+1]) > 6 && cheeks[i+2] >= again[i+2] { warmer += 1 }
        }
        XCTAssertGreaterThan(warmer, 500)
        XCTAssertLessThan(warmer, cheeks.count / 16)
        hold.blush = 0
        paused.update(time: 6.625, seconds: 0, traveller: pose, gaze: .ahead, drape: hold)
        XCTAssertEqual(paused.blush, 0)
        let recovered = try capture(paused, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0),
                                    name: "LiQingran_colour_restored")
        XCTAssertTrue(again == recovered, "The portrait retained a previous shot's colour")
        hold.awakening = 1
        paused.update(time: 6.625, seconds: 0, traveller: pose, gaze: .ahead, drape: hold)
        let radiant = try capture(paused, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0),
                                  name: "LiQingran_awakening")
        XCTAssertGreaterThan(zip(again, radiant).filter { abs(Int($0) - Int($1)) > 5 }.count, 500)
        paused.update(time: 6.625, seconds: 0, traveller: pose, gaze: .ahead)
        XCTAssertEqual(paused.awakening, 0)
        let settled = try capture(paused, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0),
                                  name: "LiQingran_settled")
        XCTAssertLessThan(zip(open, settled).filter { abs(Int($0) - Int($1)) > 8 }.count, closedChange / 10)

        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        let state = RenderState()
        state.initialize3DCharacter(with: device)
        XCTAssertTrue(state.use3DCharacter)
        XCTAssertTrue(state.character3DRuntimeAssetStatus.isReady)
        XCTAssertEqual(state.character3DRenderer?.totalVertexCount, renderer.totalVertexCount)
        var stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        let route = stage.route
        let p = stage.simulation.motor.position
        renderer.modelMatrix.columns.3 = SIMD4(p,1)
        try capture(renderer, device: device, eye: p+SIMD3(0.8,1.6,-3.4), target: p+SIMD3(0,1,0),
                    name: "LiQingran_in_Pingxi", scene: scene)
        XCTAssertTrue(renderer.inPlainClothes)
        renderer.setScenery(nil)
        XCTAssertFalse(renderer.inPlainClothes)
        // Twelve seconds with forward held take her from the spawn into the town.
        var forward = InputFrame(context: .world, device: .keyboardMouse)
        forward.move = SIMD2(0, 1)
        forward.down = [.moveForward]
        let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
        for _ in 0..<1440 {
            _ = try stage.advance(forward, frameSeconds: FixedStepClock.stepSeconds, directive: roaming)
        }
        let end = stage.simulation.motor.position
        XCTAssertGreaterThan(-end.z, route.townEntrance)
        XCTAssertEqual(end.y, try XCTUnwrap(route.groundHeight(at: SIMD2(end.x, end.z))), accuracy: 0.001)
        XCTAssertTrue(route.isWalkable(SIMD2(end.x, end.z)))
        XCTAssertEqual(stage.shown.traveller.travelWeight, 1, "she is shown walking at full pace")
        renderer.update(time: 0.3, seconds: 0.3, traveller: stage.shown.traveller, gaze: stage.shown.gaze)
        renderer.modelMatrix.columns.3 = SIMD4(end,1)
        try capture(renderer, device: device, eye: end+SIMD3(0.5,1.6,3.3), target: end+SIMD3(0,1,0),
                    name: "LiQingran_walking_Pingxi", scene: scene)
        renderer.update(time: 0.6, seconds: 0.3, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        renderer.modelMatrix = simd_float4x4(diagonal: SIMD4(-1,1,-1,1))
        renderer.modelMatrix.columns.3 = SIMD4(end,1)
        try capture(renderer, device: device, eye: end+SIMD3(0.45,1.65,3.4), target: end+SIMD3(0,1.0,0),
                    name: "LiQingran_Pingxi_front", scene: scene)
        // Held behind a page for a second with forward still pressed, she stays where she stopped; played, the same
        // frames walk her on.
        let held = PlayModeMachine(scene: .world, activity: .roaming, overlay: .opaque, host: .active).directive
        var played = stage
        for _ in 0..<60 {
            _ = try stage.advance(forward, frameSeconds: 1.0 / 60, directive: held)
            _ = try played.advance(forward, frameSeconds: 1.0 / 60, directive: roaming)
        }
        XCTAssertEqual(stage.simulation.motor.position, end)
        XCTAssertGreaterThan(simd_distance(played.simulation.motor.position, end), 0.5)
        XCTAssertTrue(state.character3DRuntimeAssetStatus.isReady)
    }

    func testTravelDyesAndDistinctColourAndNormalMapsAreRequired() throws {
        let url = package.appendingPathComponent("liqingran.native.json")
        let original = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
        let cloth = try XCTUnwrap(original["travelCloth"] as? [String: Any])
        let dyes = try XCTUnwrap(cloth["dyes"] as? [String: [Double]])
        let first = try XCTUnwrap(dyes.keys.sorted().first)

        func validated(_ changes: [String: Any]) throws -> Set<String> {
            let data = try JSONSerialization.data(withJSONObject: original.merging(changes) { _, new in new })
            return try JSONDecoder().decode(CharacterNativePackage.self, from: data).dataTextureNames()
        }

        let detail = try XCTUnwrap(cloth["detail"] as? String)
        let albedo = try XCTUnwrap(cloth["albedo"] as? String)
        let maps = try validated([:])
        XCTAssertTrue(maps.contains(detail))
        XCTAssertFalse(maps.contains(albedo))
        let layers = try XCTUnwrap(original["materials"] as? [[String: Any]])
        let faceIndex = try XCTUnwrap(layers.firstIndex { $0["name"] as? String == "Complexion" })
        let mask = try XCTUnwrap(layers[faceIndex]["skinResponse"] as? String)
        XCTAssertTrue(maps.contains(mask))
        for wrong in [NSNull(), detail, albedo, "unknown.png"] as [Any] {
            var invalid = layers
            invalid[faceIndex]["skinResponse"] = wrong
            XCTAssertThrowsError(try validated(["materials": invalid]))
        }
        var switched = layers
        let bodyIndex = try XCTUnwrap(layers.firstIndex { $0["name"] as? String == "Complexion body" })
        switched[bodyIndex]["skinResponse"] = switched[faceIndex].removeValue(forKey: "skinResponse")
        XCTAssertThrowsError(try validated(["materials": switched]))
        XCTAssertThrowsError(try validated(["travelCloth": NSNull()]))
        XCTAssertThrowsError(try validated(["schemaVersion": 2]))
        XCTAssertThrowsError(try validated(["schemaVersion": 3]))
        XCTAssertThrowsError(try validated(["schemaVersion": 5]))
        for invalid in [[], [0.2, 0.3], [1.1, 0, 0], [0, -0.1, 0.2]] {
            var changed = cloth
            var broken = dyes
            broken[first] = invalid
            changed["dyes"] = broken
            XCTAssertThrowsError(try validated(["travelCloth": changed]))
        }
        var missing = cloth
        missing["dyes"] = dyes.filter { $0.key != first }
        XCTAssertThrowsError(try validated(["travelCloth": missing]))
        for invalid in [albedo, "absent-detail.png"] {
            var changed = cloth
            changed["detail"] = invalid
            XCTAssertThrowsError(try validated(["travelCloth": changed]))
        }
    }

    func testMalformedContactShadeAndLidsAreRejectedEvenWithAnUpdatedDigest() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        addTeardownBlock { try FileManager.default.removeItem(at: directory) }
        let name = "liqingran.native.json"
        let url = directory.appendingPathComponent(name)
        let source = try Data(contentsOf: package.appendingPathComponent(name))
        var manifest = try XCTUnwrap(JSONSerialization.jsonObject(with: source) as? [String: Any])
        for role in ["indices", "rig", "swordplay"] {
            let file = try XCTUnwrap(manifest[role] as? [String: Any])
            let path = try XCTUnwrap(file["path"] as? String)
            try FileManager.default.copyItem(at: package.appendingPathComponent(path), to: directory.appendingPathComponent(path))
        }
        var record = try XCTUnwrap(manifest["vertices"] as? [String: Any])
        let path = try XCTUnwrap(record["path"] as? String)
        let original = try Data(contentsOf: package.appendingPathComponent(path))
        XCTAssertEqual(CharacterVertex.stride, 96)
        XCTAssertEqual(CharacterVertex.vertexDescriptor.attributes[7].offset, 12)
        func rejected(_ bytes: Data, reason: String) throws {
            record["sha256"] = CharacterNativePackage.File.hash(bytes)
            manifest["vertices"] = record
            try bytes.write(to: directory.appendingPathComponent(path))
            try JSONSerialization.data(withJSONObject: manifest).write(to: url)
            XCTAssertThrowsError(try CharacterNativePackage.load(manifestURL: url, device: device)) { error in
                XCTAssertTrue(error.localizedDescription.contains(reason + " at vertex 0"), "\(error)")
            }
        }
        for invalid: Float in [-0.001, 1.002, .nan] {
            var bytes = original
            bytes.withUnsafeMutableBytes { $0.storeBytes(of: invalid, toByteOffset: 12, as: Float.self) }
            try rejected(bytes, reason: "occlusion")
        }
        let invalidLids: [SIMD4<Int16>] = [[0, -12_480, 0, 0], [0, -12_480, 0, 2_496], [31_000, 0, 0, 0]]
        for invalid in invalidLids {
            var bytes = original
            bytes.withUnsafeMutableBytes { $0.storeBytes(of: invalid, toByteOffset: 56, as: SIMD4<Int16>.self) }
            try rejected(bytes, reason: "eyelid")
        }
    }

    func testCorruptMeshAndInvalidRigCannotBecomeReady() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        var manifest = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: package.appendingPathComponent("liqingran.native.json"))) as? [String:Any])
        let url = directory.appendingPathComponent("liqingran.native.json")
        var badVertices = try XCTUnwrap(manifest["vertices"] as? [String:Any])
        let vertexName = try XCTUnwrap(badVertices["path"] as? String)
        var data = try Data(contentsOf: package.appendingPathComponent(vertexName));data[40] ^= 255
        try data.write(to: directory.appendingPathComponent(vertexName))
        try JSONSerialization.data(withJSONObject: manifest).write(to: url)
        XCTAssertThrowsError(try CharacterNativePackage.load(manifestURL: url, device: device)) { error in
            XCTAssertTrue(error.localizedDescription.contains("digest mismatch"))
        }
        badVertices["path"] = "../"+vertexName;manifest["vertices"] = badVertices
        try JSONSerialization.data(withJSONObject: manifest).write(to: url)
        XCTAssertThrowsError(try CharacterNativePackage.load(manifestURL: url, device: device)) { error in
            XCTAssertTrue(error.localizedDescription.contains("unsafe file"))
        }
        let rigURL = package.appendingPathComponent("liqingran.rig.json")
        var rig = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: rigURL)) as? [String:Any])
        var bones = try XCTUnwrap(rig["bones"] as? [[String:Any]])
        bones[1]["parent"] = 3;rig["bones"] = bones
        let decoded = try JSONDecoder().decode(CharacterRigAnimation.self, from: JSONSerialization.data(withJSONObject: rig))
        XCTAssertThrowsError(try decoded.validate())

        // A rig without a neck, whose head does not hang below its neck, or whose neck does not hang below its chest, has
        // nothing to turn to look with.
        let chest = 2, neck = 3, head = 4, shoulder = 8
        for names in [[neck: "collar"], [neck: "head", head: "neck"], [chest: "shoulder_L", shoulder: "chest"]] {
            var renamed = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: rigURL)) as? [String:Any])
            var named = try XCTUnwrap(renamed["bones"] as? [[String:Any]])
            XCTAssertEqual(named[chest]["name"] as? String, "chest")
            XCTAssertEqual(named[neck]["name"] as? String, "neck")
            XCTAssertEqual(named[head]["name"] as? String, "head")
            XCTAssertEqual(named[shoulder]["name"] as? String, "shoulder_L")
            XCTAssertEqual(named[shoulder]["parent"] as? Int, chest, "the shoulder hangs from the chest, not below the neck")
            for (index, name) in names { named[index]["name"] = name }
            renamed["bones"] = named
            let looking = try JSONDecoder().decode(CharacterRigAnimation.self,
                                                   from: JSONSerialization.data(withJSONObject: renamed))
            try looking.validate()
            XCTAssertThrowsError(try CharacterRigPlayer(rig: looking, device: device), "\(names)") { error in
                XCTAssertEqual(error.localizedDescription, "李清然人物资源校验失败 (rig chest, neck and head)")
            }
        }
    }

    /// The rig is posed from what is to be shown alone. Standing plays by the ambience's time and walking at the
    /// gait's phase, entered so that each foot is furthest forward where it lands; the walk runs on through the end of
    /// its clip without a jump; she leans about her soles towards her right for a positive lean; and her chest, neck
    /// and head each take their share of where she looks, while nothing below her chest moves for it.
    func testTheRigIsPosedFromTheAmbiencesTimeTheGaitAndTheGazeAlone() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let rig = try XCTUnwrap(try CharacterNativePackage.loadBundled(device: device).authoredRig)
        let player = try CharacterRigPlayer(rig: rig, device: device)
        func bone(_ name: String) throws -> Int { try XCTUnwrap(rig.bones.firstIndex { $0.name == name }, name) }
        let footL = try bone("foot_L"), footR = try bone("foot_R")
        let chest = try bone("chest"), neck = try bone("neck"), head = try bone("head")
        let standing = try XCTUnwrap(rig.clips.first { $0.name == "idle" })
        let walking = try XCTUnwrap(rig.clips.first { $0.name == "walking" })

        // Standing plays by time: a whole standing cycle later, or earlier, she stands just as she did.
        let standingPeriod = Double(standing.frames.count) / Double(standing.fps)
        player.show(time: 1.25, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let stood = palette(of: player)
        for time in [1.25 + standingPeriod, 1.25 - standingPeriod] {
            player.show(time: time, traveller: try traveller(phase: 0.6, travelWeight: 0), gaze: .ahead)
            XCTAssertEqual(palette(of: player), stood, "\(time)")
        }
        player.show(time: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        XCTAssertNotEqual(palette(of: player), stood, "standing moves on with time")

        // Walking plays at the gait's phase, whatever the time.
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: .ahead)
        let upright = bones(of: player)
        player.show(time: 2.6, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: .ahead)
        for (index, posed) in bones(of: player).enumerated() {
            XCTAssertLessThan(simd_distance(posed.columns.3, upright[index].columns.3), 1e-5, rig.bones[index].name)
        }
        player.show(time: 0, traveller: try traveller(phase: 0.6, travelWeight: 1), gaze: .ahead)
        XCTAssertGreaterThan(simd_distance(bones(of: player)[footL].columns.3, upright[footL].columns.3), 0.05)

        // A foot is furthest forward where it lands: the left where the cycle begins, the right at its contact.
        let frames = walking.frames.count
        let contact = try XCTUnwrap(try LegacyLocomotion.walkOnly().clips.first).rightContact
        var atFrames: [[simd_float4x4]] = []
        for frame in 0..<frames {
            player.show(time: 0, traveller: try traveller(phase: Float(frame) / Float(frames), travelWeight: 1),
                        gaze: .ahead)
            atFrames.append(bones(of: player))
        }
        // She faces -z.
        let leftForward = atFrames.map { -$0[footL].columns.3.z }, rightForward = atFrames.map { -$0[footR].columns.3.z }
        XCTAssertEqual(leftForward[0], try XCTUnwrap(leftForward.max()), accuracy: 1e-5)
        XCTAssertEqual(rightForward[Int((contact * Float(frames)).rounded())], try XCTUnwrap(rightForward.max()),
                       accuracy: 1e-5)
        XCTAssertGreaterThan(leftForward[0] - leftForward[frames / 2], 0.3, "half a cycle on, the left foot is behind")

        // Between phases a tenth of a frame apart, through the end of the clip and on into its start, no bone moves
        // much further than a tenth of the most any bone moves from one of the clip's frames to the next.
        func farthest(_ a: [simd_float4x4], _ b: [simd_float4x4]) -> Float {
            zip(a, b).reduce(0) { max($0, simd_distance($1.0.columns.3, $1.1.columns.3)) }
        }
        let largest = (0..<frames).reduce(Float(0)) { max($0, farthest(atFrames[$1], atFrames[($1 + 1) % frames])) }
        XCTAssertGreaterThan(largest, 0.05)
        var previous = atFrames[0]
        for step in 1...(10 * frames) {
            player.show(time: 0, traveller: try traveller(phase: Float(step % (10 * frames)) / Float(10 * frames),
                                                          travelWeight: 1), gaze: .ahead)
            let posed = bones(of: player)
            XCTAssertLessThan(farthest(previous, posed), largest / 10 * 1.5, "at \(step) tenths of a frame")
            previous = posed
        }

        // A positive lean turns her about her soles, her head going to her right, the side she turns to.
        let lean: Float = 0.1
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1, lean: lean), gaze: .ahead)
        let leaning = bones(of: player)
        for (index, posed) in leaning.enumerated() {
            let p = upright[index].columns.3
            let rolled = SIMD4(p.x * cos(lean) + p.y * sin(lean), -p.x * sin(lean) + p.y * cos(lean), p.z, 1)
            XCTAssertLessThan(simd_distance(posed.columns.3, rolled), 1e-4, rig.bones[index].name)
        }
        XCTAssertGreaterThan(leaning[head].columns.3.x - upright[head].columns.3.x, 0.1)

        // Looking 0.6 rad to her right and 0.2 rad up, the chest takes 15 % of the turn, the neck brings it to 45 %
        // and the head to the whole, each pitched up first and then turned; below the chest nothing moves.
        let turn = SIMD2<Float>(0.6, 0.2)
        let target = SIMD3(sin(turn.x) * cos(turn.y), sin(turn.y), -cos(turn.x) * cos(turn.y))
        let gaze = try XCTUnwrap(GazeSolver.solve(eye: .zero, facing: 0, target: target))
        XCTAssertEqual(gaze.total.x, turn.x, accuracy: 1e-5)
        XCTAssertEqual(gaze.total.y, turn.y, accuracy: 1e-5)
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: gaze)
        let looking = bones(of: player)
        func rotation(_ m: simd_float4x4) -> simd_float3x3 {
            simd_float3x3(SIMD3(m.columns.0.x, m.columns.0.y, m.columns.0.z), SIMD3(m.columns.1.x, m.columns.1.y, m.columns.1.z),
                          SIMD3(m.columns.2.x, m.columns.2.y, m.columns.2.z))
        }
        for (joint, share) in [(chest, Float(0.15)), (neck, 0.45), (head, 1)] {
            let turned = rotation(looking[joint]) * rotation(upright[joint]).inverse
            let expected = simd_float3x3(simd_quatf(angle: -turn.x * share, axis: SIMD3(0, 1, 0))
                                             * simd_quatf(angle: turn.y * share, axis: SIMD3(1, 0, 0)))
            for column in 0..<3 {
                XCTAssertLessThan(simd_distance(turned[column], expected[column]), 1e-4, "\(rig.bones[joint].name)")
            }
        }
        XCTAssertLessThan(simd_distance(looking[chest].columns.3, upright[chest].columns.3), 1e-6,
                          "the chest turns where it is")
        let headTurn: simd_float3x3 = rotation(looking[head]) * rotation(upright[head]).inverse
        let eyes: SIMD3<Float> = simd_mul(headTurn, SIMD3<Float>(0, 0, -1))
        XCTAssertGreaterThan(eyes.x, 0.5, "to her right")
        XCTAssertGreaterThan(eyes.y, 0.15, "and up")
        func liesBelowTheChest(_ index: Int) -> Bool {
            var parent = rig.bones[index].parent
            while let above = parent {
                if above == chest { return true }
                parent = rig.bones[above].parent
            }
            return false
        }
        let unmoved = rig.bones.indices.filter { $0 != chest && !liesBelowTheChest($0) }
        XCTAssertTrue(unmoved.contains(footL) && unmoved.contains(footR))
        for index in unmoved {
            XCTAssertEqual(looking[index], upright[index], rig.bones[index].name)
        }

        // After all of that, the same time, traveller and gaze give the bones a new player gives them.
        let fresh = try CharacterRigPlayer(rig: rig, device: device)
        fresh.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: gaze)
        XCTAssertEqual(palette(of: fresh), palette(of: player))
    }

    func testShelterLetsTheBackLengthsFallWithoutPullingTheFringeOrChangingTheNextOutdoorStep() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let rig = try XCTUnwrap(asset.authoredRig)
        let player = try CharacterRigPlayer(rig: rig, device: device)
        let mesh = try XCTUnwrap(asset.mesh(forLOD: 0)?.getMesh(.hair))
        let trailing = mesh.submeshes.filter { HairLayers.followsCollar($0.id) }
        XCTAssertEqual(Set(trailing.map(\.id)), ["Inner cascade_0", "Layered black silk_0", "HairCards_LOD0_back_0",
                                                "HairCards_LOD0_flyaways_0", "Silhouette Tail_0"])
        let tips = try XCTUnwrap(trailing.first { $0.id == "HairCards_LOD0_back_0" })
        let vertices = mesh.vertices.contents().bindMemory(to: CharacterVertex.self, capacity: mesh.vertexCount)
        let indices = mesh.indices.contents().bindMemory(to: UInt32.self, capacity: mesh.indexCount)
        let hair = (tips.indexStart..<(tips.indexStart + tips.indexCount)).compactMap { i -> CharacterVertex? in
            let vertex = vertices[Int(indices[i])]
            return vertex.position.y < 1.065 ? vertex : nil
        }
        XCTAssertGreaterThan(hair.count, 500)
        let skin = player.buffer.contents().bindMemory(to: simd_float4x4.self, capacity: rig.bones.count)
        func meanTip() -> SIMD4<Float> {
            var sum = SIMD4<Float>.zero
            for vertex in hair {
                for i in 0..<4 where vertex.boneWeights[i] > 0 {
                    let bone = skin[Int(vertex.boneIndices[i])]
                    sum += (bone * SIMD4(vertex.position, 1)) * vertex.boneWeights[i]
                }
            }
            return sum / Float(hair.count)
        }
        let mark = try traveller(phase: 0.42, travelWeight: 0)
        let head = try XCTUnwrap(rig.bones.firstIndex { $0.name == "head" })
        let wrist = try XCTUnwrap(rig.bones.firstIndex { $0.name == "hand_R" })
        player.show(time: 2, traveller: mark, gaze: .ahead)
        let windy = palette(of: player)
        let original = meanTip()
        let crown = skin[head]
        let hand = bones(of: player)[wrist].columns.3
        let indoor = ChapterDrape(shelter: 1, reach: 1, still: false)
        player.show(time: 2, traveller: mark, gaze: .ahead, drape: indoor)
        XCTAssertEqual(player.nape.z, 1)
        XCTAssertEqual(skin[head], crown)
        XCTAssertGreaterThan(bones(of: player)[wrist].columns.3.y - hand.y, 0.145)
        let quiet = meanTip()
        XCTAssertGreaterThan(original.x - quiet.x, 0.19)
        XCTAssertLessThan(abs(quiet.x), 0.082)
        XCTAssertLessThan(quiet.y, original.y - 0.035)
        XCTAssertGreaterThan(quiet.z, 0.14)
        let sheltered = palette(of: player)
        player.show(time: 2, traveller: mark, gaze: .ahead)
        XCTAssertEqual(player.nape.z, 0)
        XCTAssertEqual(palette(of: player), windy)
        player.show(time: 2, traveller: mark, gaze: .ahead, drape: indoor)
        XCTAssertEqual(palette(of: player), sheltered)
    }

    /// The bone palette the player last wrote.
    private func palette(of player: CharacterRigPlayer) -> Data {
        Data(bytes: player.buffer.contents(), count: player.buffer.length)
    }

    /// Standing at a time k frames into the idle clip, on any lap of it, shows the clip's frame k.
    func testStandingShowsTheIdleClipsFrameAtTheTime() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let rig = try XCTUnwrap(try CharacterNativePackage.loadBundled(device: device).authoredRig)
        let player = try CharacterRigPlayer(rig: rig, device: device)
        let idle = try XCTUnwrap(rig.clips.first { $0.name == "idle" })
        let period = Double(idle.frames.count) / Double(idle.fps)
        for k in [0, 7, 37, 61, 119] {
            let expected = posed(rig, idle.frames[k])
            for lap in [-1.0, 0, 2] {
                player.show(time: Double(k) / Double(idle.fps) + lap * period, traveller: try traveller(phase: 0.3, travelWeight: 0),
                            gaze: .ahead)
                for (index, bone) in bones(of: player).enumerated() {
                    XCTAssertLessThan(simd_distance(bone.columns.3, expected[index].columns.3), 1e-4,
                                      "frame \(k), lap \(lap), \(rig.bones[index].name)")
                }
            }
        }
    }

    /// Walking at phase k/30 shows the walking clip's frame (k + 22) mod 30, entered where the left foot lands. The feet
    /// alone cannot tell frame 22 from 23, where they stand equally far forward; every bone together can.
    func testWalkingAtAPhaseShowsTheClipFrameEnteredAtTheLeftContact() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let rig = try XCTUnwrap(try CharacterNativePackage.loadBundled(device: device).authoredRig)
        let player = try CharacterRigPlayer(rig: rig, device: device)
        let walking = try XCTUnwrap(rig.clips.first { $0.name == "walking" })
        let frames = walking.frames.count
        XCTAssertEqual(frames, 30)
        XCTAssertEqual(LegacyLocomotion.leftContactPhase * Float(frames), 22, accuracy: 1e-5)
        for k in [0, 1, 8, 15, 29] {
            player.show(time: 0, traveller: try traveller(phase: Float(k) / Float(frames), travelWeight: 1), gaze: .ahead)
            let expected = posed(rig, walking.frames[(k + 22) % frames])
            for (index, bone) in bones(of: player).enumerated() {
                XCTAssertLessThan(simd_distance(bone.columns.3, expected[index].columns.3), 1e-4,
                                  "phase \(k)/\(frames), \(rig.bones[index].name)")
            }
        }
    }

    /// The travel weight is the share of the way from standing to walking: the root, which hangs from nothing, stands
    /// that share of the way between where standing and walking put it.
    func testTheTravelWeightIsTheShareOfTheWayFromStandingToWalking() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let rig = try XCTUnwrap(try CharacterNativePackage.loadBundled(device: device).authoredRig)
        XCTAssertNil(rig.bones[0].parent)
        let player = try CharacterRigPlayer(rig: rig, device: device)
        player.show(time: 1, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let stood = bones(of: player)[0].columns.3
        player.show(time: 1, traveller: try traveller(phase: 0, travelWeight: 1), gaze: .ahead)
        let walked = bones(of: player)[0].columns.3
        XCTAssertGreaterThan(simd_distance(stood, walked), 0.02, "walking carries the root away from where she stands")
        for weight: Float in [0.25, 0.5, 0.75] {
            player.show(time: 1, traveller: try traveller(phase: 0, travelWeight: weight), gaze: .ahead)
            XCTAssertLessThan(simd_distance(bones(of: player)[0].columns.3, stood + (walked - stood) * weight), 1e-5, "\(weight)")
        }
    }

    /// Cloud Without Form erodes her along the lens's lines of sight, so a hole opens onto the world behind her and never
    /// onto the inside of her clothes or a limb they hide: from any side, each pixel of the eroded figure shows the
    /// surface the whole figure shows there, or nothing. It takes her in drifts, not in grain, wherever she stands.
    func testCloudErosionOpensOntoTheWorldBehindHerAndNeverOntoHerInside() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: try CharacterNativePackage.loadBundled(device: device))
        renderer.update(time: 1, seconds: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let place = SIMD3<Float>(30, 0, -20)
        renderer.modelMatrix = simd_float4x4(columns: (
            SIMD4(1, 0, 0, 0), SIMD4(0, 1, 0, 0), SIMD4(0, 0, 1, 0), SIMD4(place, 1)))
        let moment = SwordMoment(
            form: .cloudWithoutForm, seconds: 0.30, origin: place, target: place + SIMD3(0, 0, -3.45), heading: 0)
        XCTAssertEqual(moment.bodyDissolve, 0.5, accuracy: 0.05)
        let pipeline = try figurePipeline(device: device)
        let target = place + SIMD3(0, 0.92, 0)
        for offset in [SIMD3<Float>(0, 1.08, -3.0), SIMD3(2.2, 1.4, -2.2), SIMD3(0.4, 1.2, 3.0)] {
            let eye = place + offset
            renderer.swordMoments = []
            let whole = try depth(of: renderer, pipeline: pipeline, device: device, eye: eye, target: target)
            renderer.swordMoments = [moment]
            let eroded = try depth(of: renderer, pipeline: pipeline, device: device, eye: eye, target: target)
            let figure = whole.indices.filter { whole[$0] < 1 }
            let left = figure.filter { eroded[$0] < 1 }
            XCTAssertGreaterThan(figure.count, 20_000, "\(offset)")
            // The cloud takes a real share of her and leaves a real share.
            XCTAssertLessThan(Double(left.count), 0.85 * Double(figure.count), "\(offset)")
            XCTAssertGreaterThan(Double(left.count), 0.15 * Double(figure.count), "\(offset)")
            let hidden = left.filter { eroded[$0] != whole[$0] }
            XCTAssertLessThanOrEqual(hidden.count, figure.count / 1000, "\(offset): eroded pixels show what her front hides")
            // Along a row of her figure, what the cloud takes and what it leaves seldom change places.
            let neighbours = figure.filter { ($0 + 1) % Self.depthSize.width != 0 && whole[$0 + 1] < 1 }
            let changes = neighbours.filter { (eroded[$0] < 1) != (eroded[$0 + 1] < 1) }
            XCTAssertLessThan(Double(changes.count), 0.04 * Double(neighbours.count), "\(offset): drifts, not grain")
        }
        // At the release the cloud has taken all of her.
        let gone = SwordMoment(
            form: .cloudWithoutForm, seconds: Float(SwordForm.cloudWithoutForm.beats.release) / 30, origin: place,
            target: place + SIMD3(0, 0, -3.45), heading: 0)
        XCTAssertEqual(gone.bodyDissolve, 1)
        renderer.swordMoments = [gone]
        let empty = try depth(of: renderer, pipeline: pipeline, device: device, eye: place + SIMD3(0, 1.08, -3.0), target: target)
        XCTAssertTrue(empty.allSatisfy { $0 == 1 }, "\(empty.filter { $0 < 1 }.count) pixels of her remain")
    }

    /// The cloud takes her a little at a time from its first moment to its last: as it starts almost none of her is gone,
    /// and as it ends almost none of her lingers, so neither end shows a share of her vanishing in one frame.
    func testCloudErosionStartsAndEndsWithoutAJump() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: try CharacterNativePackage.loadBundled(device: device))
        renderer.update(time: 1, seconds: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let pipeline = try figurePipeline(device: device)
        let form = SwordForm.cloudWithoutForm
        let release = Float(form.beats.release) / 30
        /// The first moment of the wind-up at which the cloud has taken `share` of her.
        func taking(_ share: Float) -> SwordMoment {
            var moment = SwordMoment(form: form, seconds: 0.13, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0)
            while moment.bodyDissolve < share, moment.seconds < release { moment.seconds += 0.0001 }
            return moment
        }
        let target = SIMD3<Float>(0, 0.92, 0)
        for eye in [SIMD3<Float>(0, 1.08, -3.0), SIMD3(2.2, 1.4, -2.2), SIMD3(0.4, 1.2, 3.0)] {
            func figure() throws -> Int {
                try depth(of: renderer, pipeline: pipeline, device: device, eye: eye, target: target).filter { $0 < 1 }.count
            }
            renderer.swordMoments = []
            let whole = try figure()
            renderer.swordMoments = [taking(0.01)]
            let starting = try figure()
            renderer.swordMoments = [taking(0.99)]
            let ending = try figure()
            XCTAssertGreaterThan(Double(starting), 0.99 * Double(whole), "\(eye): \(whole - starting) of \(whole) pixels gone at once")
            XCTAssertLessThan(Double(ending), 0.01 * Double(whole), "\(eye): \(ending) of \(whole) pixels linger")
            // In the cloud's first frames, a fifth of a hundredth taken leaves all but a sliver of her.
            renderer.swordMoments = [taking(0.002)]
            let first = try figure()
            XCTAssertGreaterThan(Double(first), 0.999 * Double(whole), "\(eye): \(whole - first) of \(whole) pixels gone in the first frames")
        }
    }

    /// The mist at the cloud's fringe gathers with the cloud: in its first frame the cloud has turned no part of her to
    /// bright mist, and what it has made of her by its tenth is mist.
    func testTheCloudsMistGathersWithIt() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: try CharacterNativePackage.loadBundled(device: device))
        renderer.update(time: 1, seconds: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let form = SwordForm.cloudWithoutForm
        let eye = SIMD3<Float>(0, 1.08, -3.0), target = SIMD3<Float>(0, 0.92, 0)
        func cloud(at seconds: Float) -> SwordMoment {
            SwordMoment(form: form, seconds: seconds, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0)
        }
        // The cloud's first frame at sixty frames a second, and a moment by which it has taken a tenth of her.
        let first = cloud(at: 0.13 + 1.0 / 60)
        XCTAssertGreaterThan(first.bodyDissolve, 0)
        XCTAssertLessThan(first.bodyDissolve, 0.02)
        var tenth = cloud(at: 0.13)
        while tenth.bodyDissolve < 0.1 { tenth.seconds += 0.001 }
        renderer.swordMoments = []
        let whole = try capture(renderer, device: device, eye: eye, target: target, name: "cloud-mist-before")
        renderer.swordMoments = [first]
        let starting = try capture(renderer, device: device, eye: eye, target: target, name: "cloud-mist-first-frame")
        renderer.swordMoments = [tenth]
        let gathered = try capture(renderer, device: device, eye: eye, target: target, name: "cloud-mist-tenth")
        // The corner of the picture shows what she stands against.
        let ground = (whole[0], whole[1], whole[2])
        /// Pixels of her figure, and those of them `image` shows brighter by more than a tenth of the scale.
        func misted(_ image: [UInt8]) -> (figure: Int, misted: Int) {
            var figure = 0, misted = 0
            for i in stride(from: 0, to: whole.count, by: 4) where (whole[i], whole[i + 1], whole[i + 2]) != ground {
                figure += 1
                let lift = (0..<3).map { Int(image[i + $0]) - Int(whole[i + $0]) }.min() ?? 0
                if lift > 25 { misted += 1 }
            }
            return (figure, misted)
        }
        let early = misted(starting), later = misted(gathered)
        XCTAssertGreaterThan(early.figure, 50_000)
        XCTAssertLessThan(Double(early.misted), 0.001 * Double(early.figure),
                          "\(early.misted) of \(early.figure) pixels of her turned to mist in the cloud's first frame")
        XCTAssertGreaterThan(Double(later.misted), 0.01 * Double(later.figure), "by its tenth the cloud shows its mist")
    }

    /// The soft shadow at her feet goes into cloud with her, and is back when she is.
    func testTheShadowAtHerFeetGoesIntoCloudWithHer() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: try CharacterNativePackage.loadBundled(device: device))
        let whole = renderer.contactShadow
        XCTAssertGreaterThan(whole, 0)
        let form = SwordForm.cloudWithoutForm
        for frame in 0...form.beats.end {
            let moment = SwordMoment(
                form: form, seconds: Float(frame) / 30, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0)
            renderer.swordMoments = [moment]
            XCTAssertEqual(renderer.contactShadow, whole * (1 - moment.bodyDissolve), accuracy: 1e-6, "frame \(frame)")
        }
        let gone = SwordMoment(
            form: form, seconds: Float(form.beats.release) / 30, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0)
        renderer.swordMoments = [gone]
        XCTAssertEqual(renderer.contactShadow, 0, "all of her is cloud, and nothing darkens the court at her feet")
        // A cast cut short while she is cloud lets her gather back, and her shadow with her.
        var gathering = gone
        gathering.fade = 0.25
        renderer.swordMoments = [gathering]
        XCTAssertEqual(renderer.cloudDissolve, 0.25, accuracy: 1e-6)
        XCTAssertEqual(renderer.contactShadow, whole * 0.75, accuracy: 1e-6)
        // A cast started over it takes her into cloud no further than the one of them that takes most of her.
        let starting = SwordMoment(form: form, seconds: 0.36, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0)
        XCTAssertGreaterThan(starting.bodyDissolve, 0.25)
        renderer.swordMoments = [gathering, starting]
        XCTAssertEqual(renderer.cloudDissolve, starting.bodyDissolve, accuracy: 1e-6)
        renderer.swordMoments = [starting, gathering]
        XCTAssertEqual(renderer.cloudDissolve, starting.bodyDissolve, accuracy: 1e-6)
        renderer.swordMoments = []
        XCTAssertEqual(renderer.contactShadow, whole)
    }

    /// At the morning sun angle the upper body projects well beyond the small
    /// depth volume that encloses the caster. Ground there still receives the silhouette.
    func testMorningShadowReachesTheRoadBeyondTheCharacterDepthRange() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: CharacterNativePackage.loadBundled(device: device))
        let road = try CangyunRuntimeScene.load(.pingxi, device: device)
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        let foot = stage.simulation.motor.position
        renderer.modelMatrix.columns.3 = SIMD4(foot, 1)
        renderer.update(time: 0, seconds: 0, traveller: stage.shown.traveller, gaze: stage.shown.gaze)
        let target = foot + SIMD3(1.38, 0, -0.94)
        let eye = target + SIMD3(0, 4.55, 0.54)
        let vp = projection(eye: eye, target: target, aspect: 1.2)
        let control = try capture(renderer, device: device, eye: eye, target: target,
                                  name: "Pingxi_shadow_control", scene: road, shadowStrength: 0)
        let lit = try capture(renderer, device: device, eye: eye, target: target, name: "Pingxi_shadow", scene: road)
        let sun = WalkDaylight.sun
        func shade(at height: Float, side: Float = 0) -> Int {
            let point = foot + SIMD3(0, height, 0) - sun * (height / sun.y) + SIMD3(sun.z, 0, -sun.x) * side
            let clip = vp * SIMD4(point, 1)
            let cx = Int(600 * (1 + clip.x / clip.w)), cy = Int(500 * (1 - clip.y / clip.w))
            var darker = 0
            for y in (cy - 22)...(cy + 22) {
                for x in (cx - 22)...(cx + 22) {
                    let pixel = (y * 1200 + x) * 4 + 1
                    if Int(control[pixel]) - Int(lit[pixel]) > 5 { darker += 1 }
                }
            }
            return darker
        }
        XCTAssertGreaterThan(shade(at: 0.43), 800, "Skirt")
        XCTAssertGreaterThan(shade(at: 1.06), 800, "Bodice")
        XCTAssertLessThan(shade(at: 1.06, side: 0.83), 20, "Clear ground beside the silhouette")
    }

    /// Her shadow is cast by what the lens leaves of her: while the cloud erodes her, the same pose casts another shadow
    /// for a lens elsewhere, and while she is whole, one shadow whatever the lens.
    func testHerErodedShadowIsCastByWhatTheLensLeavesOfHer() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: try CharacterNativePackage.loadBundled(device: device))
        renderer.update(time: 1, seconds: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let shader = package.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Rendering/Shaders.metal")
        let source = try MetalLibraryLoader.shaderSource([shader])
        let library = try device.makeLibrary(source: source, options: nil)
        let description = MTLRenderPipelineDescriptor()
        description.vertexFunction = library.makeFunction(name: "authoredCharacterVertexShader")
        description.fragmentFunction = library.makeFunction(name: "authoredCharacterDepthCoverage")
        description.vertexDescriptor = CharacterVertex.vertexDescriptor
        description.depthAttachmentPixelFormat = .depth32Float
        let pipeline = try device.makeRenderPipelineState(descriptor: description)
        let depthState = MTLDepthStencilDescriptor(); depthState.isDepthWriteEnabled = true; depthState.depthCompareFunction = .less
        let test = try XCTUnwrap(device.makeDepthStencilState(descriptor: depthState))
        let queue = try XCTUnwrap(device.makeCommandQueue())
        func shadow(lens: SIMD3<Float>) throws -> [Float] {
            let size = 512
            let image = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: size, height: size, mipmapped: false)
            image.usage = [.renderTarget, .shaderRead]; image.storageMode = .private
            let texture = try XCTUnwrap(device.makeTexture(descriptor: image))
            let command = try XCTUnwrap(queue.makeCommandBuffer())
            try CharacterKeyShadow.encode(renderer, on: command, texture: texture, depthState: test, strength: 0.65,
                                      biasMetres: 0.002, lens: lens) { _ in pipeline }
            XCTAssertTrue(renderer.shadowMapTexture === texture, "her key light casts a shadow")
            return try readDepth(texture, on: command, device: device)
        }
        let front = SIMD3<Float>(0, 1.08, -3.0), side = SIMD3<Float>(2.6, 1.3, 0.4)
        renderer.swordMoments = []
        let whole = try shadow(lens: front)
        XCTAssertEqual(whole, try shadow(lens: side))
        renderer.swordMoments = [SwordMoment(
            form: .cloudWithoutForm, seconds: 0.30, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0)]
        let seenAhead = try shadow(lens: front), seenAside = try shadow(lens: side)
        let cast = whole.filter { $0 < 1 }.count
        XCTAssertGreaterThan(cast, 5_000)
        XCTAssertLessThan(seenAhead.filter { $0 < 1 }.count, cast)
        XCTAssertGreaterThan(zip(seenAhead, seenAside).filter { ($0 < 1) != ($1 < 1) }.count, cast / 20)
    }

    /// The bones of one of `rig`'s clip frames in her model space, found from the frame alone.
    private func posed(_ rig: CharacterRigAnimation, _ frame: [CharacterRigAnimation.Transform]) -> [simd_float4x4] {
        var world: [simd_float4x4] = []
        for (index, bone) in rig.bones.enumerated() {
            world.append((bone.parent.map { world[$0] } ?? matrix_identity_float4x4) * frame[index].matrix)
        }
        return world
    }

    /// Each bone as the player last posed it, in her model space.
    private func bones(of player: CharacterRigPlayer) -> [simd_float4x4] {
        let skin = player.buffer.contents().bindMemory(to: simd_float4x4.self, capacity: player.rig.bones.count)
        return player.rig.bones.indices.map { skin[$0] * simd_inverse(player.rig.bones[$0].inverseBindMatrix) }
    }

    /// The traveller at the origin facing -z, `phase` into the shipping clips' gait, with `travelWeight` of travelling
    /// over standing and leaning by `lean`.
    private func traveller(phase: Float, travelWeight: Float, lean: Float = 0) throws -> TravellerPose {
        let gait = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        return TravellerPose(position: .zero, facing: 0, gaitPhase: phase, cycle: gait.cycle,
                             playbackRate: gait.playbackRate, travelWeight: travelWeight, lean: lean)
    }

    /// Her authored surfaces as the game draws them, into a colour and a depth target.
    private func figurePipeline(device: MTLDevice) throws -> MTLRenderPipelineState {
        let shader = package.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Rendering/Shaders.metal")
        let source = try MetalLibraryLoader.shaderSource([shader])
        let library = try device.makeLibrary(source: source, options: nil)
        let description = MTLRenderPipelineDescriptor()
        description.vertexFunction = library.makeFunction(name: "authoredCharacterVertexShader")
        description.fragmentFunction = library.makeFunction(name: "authoredCharacterFragmentShader")
        description.vertexDescriptor = CharacterVertex.vertexDescriptor
        description.colorAttachments[0].pixelFormat = .bgra8Unorm
        CharacterSurfaceMaterial.configureCoverage(description.colorAttachments[0])
        description.depthAttachmentPixelFormat = .depth32Float
        return try device.makeRenderPipelineState(descriptor: description)
    }

    private static let depthSize = (width: 600, height: 500)

    private func colorPass(_ device: MTLDevice, width: Int, height: Int,
                           depth: MTLDepthStencilState) throws -> Character3DRenderer.RenderPass {
        let readOnly = MTLDepthStencilDescriptor()
        readOnly.depthCompareFunction = .lessEqual
        readOnly.isDepthWriteEnabled = false
        let strandDepth = try XCTUnwrap(device.makeDepthStencilState(descriptor: readOnly))
        return .color(width: width, height: height, depth: depth, readOnlyDepth: strandDepth)
    }

    /// The depth of her figure alone, as last posed, seen from `eye`: 1 wherever nothing of her is drawn. Rows run along
    /// `depthSize.width`.
    private func depth(of renderer: Character3DRenderer, pipeline: MTLRenderPipelineState, device: MTLDevice,
                       eye: SIMD3<Float>, target: SIMD3<Float>) throws -> [Float] {
        let (width, height) = Self.depthSize
        let colorDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: width, height: height, mipmapped: false)
        colorDescriptor.usage = .renderTarget; colorDescriptor.storageMode = .private
        let depthDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: width, height: height, mipmapped: false)
        depthDescriptor.usage = .renderTarget; depthDescriptor.storageMode = .private
        let depthTexture = try XCTUnwrap(device.makeTexture(descriptor: depthDescriptor))
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = try XCTUnwrap(device.makeTexture(descriptor: colorDescriptor))
        pass.colorAttachments[0].loadAction = .clear; pass.colorAttachments[0].storeAction = .dontCare
        pass.depthAttachment.texture = depthTexture
        pass.depthAttachment.loadAction = .clear; pass.depthAttachment.clearDepth = 1; pass.depthAttachment.storeAction = .store
        let depthState = MTLDepthStencilDescriptor(); depthState.isDepthWriteEnabled = true; depthState.depthCompareFunction = .less
        let queue = try XCTUnwrap(device.makeCommandQueue()), command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass))
        let depthTest = try XCTUnwrap(device.makeDepthStencilState(descriptor: depthState))
        encoder.setRenderPipelineState(pipeline)
        renderer.render(encoder: encoder, viewProjection: projection(eye: eye, target: target, aspect: Float(width) / Float(height)),
                        cameraPosition: eye, pass: try colorPass(device, width: width, height: height, depth: depthTest),
                        pipelineForGroup: { _ in pipeline })
        encoder.endEncoding()
        return try readDepth(depthTexture, on: command, device: device)
    }

    /// Commits `command` and reads back the depth `texture` it draws, row by row.
    private func readDepth(_ texture: MTLTexture, on command: MTLCommandBuffer, device: MTLDevice) throws -> [Float] {
        let (width, height) = (texture.width, texture.height)
        let readback = try XCTUnwrap(device.makeBuffer(length: width * height * 4, options: .storageModeShared))
        let blit = try XCTUnwrap(command.makeBlitCommandEncoder())
        blit.copy(from: texture, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(x: 0, y: 0, z: 0),
                  sourceSize: MTLSize(width: width, height: height, depth: 1), to: readback, destinationOffset: 0,
                  destinationBytesPerRow: width * 4, destinationBytesPerImage: width * height * 4)
        blit.endEncoding()
        command.commit(); command.waitUntilCompleted()
        XCTAssertEqual(command.status, .completed, "\(String(describing: command.error))")
        return Array(UnsafeBufferPointer(start: readback.contents().bindMemory(to: Float.self, capacity: width * height),
                                         count: width * height))
    }

    struct Framing {
        let width, height: Int
        let verticalScale, roll: Float

        static let landscape = Framing(width: 1200, height: 1000, verticalScale: 2.4, roll: 0)

        /// The height in metres is measured on the plane through the look-at point.
        static func portrait(width: Int, height: Int, metres: Float, distance: Float, roll: Float = 0) -> Self {
            Framing(width: width, height: height, verticalScale: 2 * distance / metres, roll: roll)
        }
    }

    @discardableResult
    func capture(_ renderer: Character3DRenderer, device: MTLDevice, eye: SIMD3<Float>,
                 target: SIMD3<Float>, name: String, scene: CangyunRuntimeScene? = nil,
                 room: JourneyLighting.Uniforms = .init(),
                 minimumShades: Int = 100, shadowStrength: Float = 0.65, eyeMask: Bool = false,
                 framing: Framing = .landscape,
                 background: MTLClearColor = MTLClearColorMake(0.16, 0.20, 0.21, 1)) throws -> [UInt8] {
        let width = framing.width, height = framing.height
        let shader = package.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Rendering/Shaders.metal")
        var source = try MetalLibraryLoader.shaderSource([shader])
        if eyeMask {
            // Isolate the cornea from the actual posed lid. A fringe or dark lash
            // over the opening must not conceal an intersection in the skin.
            source += """

            fragment float4 tearFilmMask(constant CharacterSurfaceUniforms& surface [[buffer(4)]]) {
                if (surface.finish == CharacterFinish::hair) discard_fragment();
                return float4(float3(surface.finish == CharacterFinish::eye ? 1. : 0.), 1.);
            }
            """
        }
        let library = try device.makeLibrary(source: source, options: nil)
        let description = MTLRenderPipelineDescriptor()
        description.vertexFunction = library.makeFunction(name: "authoredCharacterVertexShader")
        description.fragmentFunction = library.makeFunction(name: eyeMask ? "tearFilmMask" : "authoredCharacterFragmentShader")
        description.vertexDescriptor = CharacterVertex.vertexDescriptor
        description.colorAttachments[0].pixelFormat = .bgra8Unorm
        CharacterSurfaceMaterial.configureCoverage(description.colorAttachments[0])
        description.depthAttachmentPixelFormat = .depth32Float
        let pipeline = try device.makeRenderPipelineState(descriptor: description)
        let colorDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm,width: width,height: height,mipmapped: false)
        colorDescriptor.usage = [.renderTarget,.shaderRead];colorDescriptor.storageMode = .shared
        let color = try XCTUnwrap(device.makeTexture(descriptor: colorDescriptor))
        let depthDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float,width: width,height: height,mipmapped: false)
        depthDescriptor.usage = .renderTarget;depthDescriptor.storageMode = .private
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = color;pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor = background
        pass.depthAttachment.texture = device.makeTexture(descriptor: depthDescriptor)
        pass.depthAttachment.loadAction = .clear;pass.depthAttachment.clearDepth = 1
        let queue = try XCTUnwrap(device.makeCommandQueue()), command = try XCTUnwrap(queue.makeCommandBuffer())
        let depthState = MTLDepthStencilDescriptor();depthState.isDepthWriteEnabled = true;depthState.depthCompareFunction = .less
        let depthTest = try XCTUnwrap(device.makeDepthStencilState(descriptor: depthState))
        let shadowImage = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: 1536, height: 1536, mipmapped: false)
        shadowImage.usage = [.renderTarget, .shaderRead]
        shadowImage.storageMode = .private
        description.fragmentFunction = try XCTUnwrap(library.makeFunction(name: "authoredCharacterDepthCoverage"))
        description.colorAttachments[0].isBlendingEnabled = false
        description.colorAttachments[0].pixelFormat = .invalid
        let shadowPipeline = try device.makeRenderPipelineState(descriptor: description)
        renderer.setScenery(scene)
        try CharacterKeyShadow.encode(renderer, on: command, texture: try XCTUnwrap(device.makeTexture(descriptor: shadowImage)),
                                  depthState: depthTest, strength: shadowStrength, biasMetres: 0.002, lens: eye) { _ in shadowPipeline }
        let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass))
        encoder.setDepthStencilState(depthTest)
        let vp = projection(eye: eye, target: target, aspect: Float(width) / Float(height),
                            verticalScale: framing.verticalScale, roll: framing.roll)
        let localLight = scene?.encode(encoder, viewProjection: vp, eye: eye, time: 0, character: renderer) ?? room
        encoder.setRenderPipelineState(pipeline)
        renderer.render(encoder: encoder, viewProjection: vp, cameraPosition: eye,
                        pass: try colorPass(device, width: width, height: height, depth: depthTest), localLight: localLight,
                        pipelineForGroup: { _ in pipeline })
        encoder.endEncoding();command.commit();command.waitUntilCompleted()
        XCTAssertEqual(command.status,.completed,"\(String(describing: command.error))")
        var bytes = [UInt8](repeating: 0,count: width*height*4)
        color.getBytes(&bytes,bytesPerRow: width*4,from: MTLRegionMake2D(0,0,width,height),mipmapLevel: 0)
        if eyeMask {
            XCTAssertTrue(bytes.contains(0), "The face never reached the corneal mask")
        } else {
            XCTAssertGreaterThan(sampledColorCount(in: bytes, byteStride: 412), minimumShades)
        }
        if let folder = ProcessInfo.processInfo.environment["DFC_CHARACTER_EVIDENCE"] {
            let directory = URL(fileURLWithPath: folder)
            try FileManager.default.createDirectory(at: directory,withIntermediateDirectories: true)
            let raw = try XCTUnwrap(CIImage(mtlTexture: color, options: [.colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!]))
            let image = raw.transformed(by: CGAffineTransform(translationX: 0,y: CGFloat(height)).scaledBy(x: 1,y: -1))
            try CIContext(mtlDevice: device).writePNGRepresentation(of: image,to: directory.appendingPathComponent(name+".png"),
                format: .RGBA8,colorSpace: CGColorSpaceCreateDeviceRGB())
        }
        return bytes
    }

    private func projection(eye: SIMD3<Float>, target: SIMD3<Float>, aspect: Float,
                            verticalScale: Float = Framing.landscape.verticalScale, roll: Float = 0) -> simd_float4x4 {
        let f = simd_normalize(target - eye)
        let horizontal = simd_normalize(simd_cross(f, SIMD3<Float>(0, 1, 0)))
        let right = horizontal * cos(roll) - simd_cross(horizontal, f) * sin(roll)
        let up = simd_cross(right, f)
        let view = simd_float4x4(columns: (
            SIMD4(right.x,up.x,-f.x,0),SIMD4(right.y,up.y,-f.y,0),SIMD4(right.z,up.z,-f.z,0),
            SIMD4(-simd_dot(right,eye),-simd_dot(up,eye),simd_dot(f,eye),1)))
        let y = verticalScale, near: Float = 0.04, far: Float = 900, z = far/(near-far)
        return simd_float4x4(columns:(SIMD4(y/aspect,0,0,0),SIMD4(0,y,0,0),SIMD4(0,0,z,-1),SIMD4(0,0,z*near,0)))*view
    }
}
