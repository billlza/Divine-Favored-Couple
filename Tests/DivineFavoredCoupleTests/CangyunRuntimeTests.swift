import CoreImage
import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

final class CangyunRuntimeTests: XCTestCase {
    func testStreetVertexFormatChecksHalfColoursAndFloatingPointChannelsIndependently() throws {
        XCTAssertThrowsError(try WalkVertexLayout(version: 0))
        XCTAssertThrowsError(try WalkVertexLayout(version: 4))
        for version in 1...2 {
            let old = try WalkVertexLayout(version: version)
            XCTAssertEqual(old.byteCount, 48)
            XCTAssertEqual(old.descriptor.attributes[2].format, .float4)
            XCTAssertTrue(old.valid(Data(count: 48)))
            XCTAssertFalse(old.valid(Data(count: 40)))
        }
        let street = try WalkVertexLayout(version: 3)
        let layout = street.descriptor
        XCTAssertEqual(layout.layouts[0].stride, 40)
        XCTAssertEqual(layout.attributes[2].format, .half4)
        XCTAssertEqual((0...4).map { layout.attributes[$0].offset }, [0, 16, 32, 24, 12])
        func record(_ shape: [Float], _ tint: [UInt16]) -> Data {
            shape.withUnsafeBytes { Data($0) } + tint.withUnsafeBytes { Data($0) }
        }
        let shape: [Float] = [-1, 2, -5, 0.73, 3.5, -6, -0.85, 0.76]
        let tint: [UInt16] = [0x3c00, 0x3800, 0x1400, 0]
        let one = record(shape, tint)
        XCTAssertTrue(street.valid(one + one))
        XCTAssertFalse(street.valid(Data()))
        XCTAssertFalse(street.valid(one + one.dropLast()))
        for slot in shape.indices {
            var bad = shape
            bad[slot] = .nan
            XCTAssertFalse(street.valid(one + record(bad, tint)))
        }
        for amount: Float in [-0.01, 1.001] {
            var bad = shape
            bad[3] = amount
            XCTAssertFalse(street.valid(record(bad, tint)))
        }
        for slot in tint.indices {
            for invalid: UInt16 in [0x3c01, 0x7c00, 0x7e00, 0xb800] {
                var bad = tint
                bad[slot] = invalid
                XCTAssertFalse(street.valid(one + record(shape, bad)))
            }
        }
    }

    func testFineHairNeedsOneCommonCentreAndAnOrthogonalTangent() {
        let indices: [UInt32] = [0, 1, 3, 3, 2, 0]
        let faces = indices.withUnsafeBytes { Data($0) }
        let layout = WalkVertexLayout.painted
        let half: UInt16 = 0x3800, one: UInt16 = 0x3c00

        func strip(side: Float = 1, along: [UInt16]? = nil, density: UInt16 = 0x3900,
                   offset: Float = 0, radius: Float = 0.001) -> Data {
            var result = Data()
            for y: Float in [0, 1] {
                for r in [-radius, radius] {
                    let x = r + (r < 0 ? offset : 0)
                    let vertex: [Float] = [x, y * 0.04, 0, 1, r, y, side, 0]
                    let tint = (along ?? [half, one, half]) + [density]
                    vertex.withUnsafeBytes { result.append(contentsOf: $0) }
                    tint.withUnsafeBytes { result.append(contentsOf: $0) }
                }
            }
            return result
        }

        XCTAssertTrue(layout.validHair(vertices: strip(), indices: faces, range: 0..<6))
        for data in [strip(side: -1), strip(along: [one, half, half]), strip(density: 0x1400),
                     strip(offset: 0.0001), strip(radius: 0.005)] {
            XCTAssertFalse(layout.validHair(vertices: data, indices: faces, range: 0..<6))
        }
        XCTAssertFalse(layout.validHair(vertices: strip(), indices: faces, range: 0..<5))
    }

    func testGlanceFadesWithDistanceAndStopsBehindTheResident() throws {
        typealias Glance = CangyunRuntimeScene.Glance
        for invalid: [Float] in [[], [1, 2, 3], [0, 0, 0, .infinity], [.nan, 0, 0, 1], [1, 1, 1, 4]] {
            XCTAssertThrowsError(try Glance(invalid))
        }
        let glance = try Glance([1, 1, 1, 0])
        let close: SIMD3<Float> = [2, 0, 3]
        let near = glance.turn(towards: close, time: 1)
        XCTAssertGreaterThan(near, 0.15)
        XCTAssertLessThan(near, 0.23)
        XCTAssertEqual(glance.turn(towards: [0, 0, 3], time: 1), -near, accuracy: 1e-6)
        let approaching = glance.turn(towards: [4, 0, 7], time: 1)
        XCTAssertGreaterThan(approaching, 0)
        XCTAssertLessThan(approaching, near)
        XCTAssertEqual(glance.turn(towards: [6, 0, 11], time: 1), 0)
        XCTAssertEqual(glance.turn(towards: [2, 0, -1], time: 1), 0)
        XCTAssertEqual(glance.turn(towards: glance.neck, time: 1), 0)
        XCTAssertEqual(glance.turn(towards: nil, time: 1), 0)
        XCTAssertEqual(glance.turn(towards: close, time: 0), 0)
        let turned = try Glance([1, 1, 1, .pi / 2])
        XCTAssertEqual(turned.turn(towards: [3, 0, 0], time: 1), near, accuracy: 1e-6)
    }

    func testUntexturedEyeBatchRejectsMixedAxesMissingLidsAndUnrelatedGeometry() throws {
        let layout = try WalkVertexLayout(version: 3)
        let indices = [UInt32(1), 0, 2].withUnsafeBytes { Data($0) }
        func lids(_ sweep: Float, yaw: Float = 0.7, height: Float = 1.57, shade: UInt16 = 0x3800) -> Data {
            let values: [Float] = [0, height, -7, 0.21, sweep, yaw, 0.4, 0.33]
            return values.withUnsafeBytes { Data($0) } + [0, 0, 0, shade].withUnsafeBytes { Data($0) }
        }
        let open = lids(0.43, shade: 0x3400) + lids(-0.19)
        func valid(_ vertices: Data, range: Range<Int> = 0..<3) -> Bool {
            layout.validLids(vertices: vertices, indices: indices, range: range, hinge: [0, 1.56, -7], yaw: 0.7)
        }
        XCTAssertTrue(valid(open + lids(0)))
        XCTAssertFalse(valid(open))
        XCTAssertFalse(valid(open + lids(0), range: 1..<4))
        XCTAssertFalse(valid(open + lids(2)))
        XCTAssertFalse(valid(open + lids(0.12, yaw: 0.72)))
        XCTAssertFalse(valid(open + lids(0, height: 1.10)))
        XCTAssertFalse(valid(lids(0.43) + lids(0.12) + lids(0.11, shade: 0x3400)))
        XCTAssertFalse(valid(lids(-0.43) + lids(-0.12) + lids(0, shade: 0x3400)))
        XCTAssertFalse(valid(lids(-0.43) + lids(0.12) + lids(0)))
        XCTAssertFalse(valid(open + lids(0.11, shade: 0x3c01)))
    }

    func testImpactUsesThePoolChartAndRejectsSkewOrANonLevelBank() throws {
        let layout = try WalkVertexLayout(version: 3)
        let indices = [UInt32(0), 1, 2].withUnsafeBytes { Data($0) }
        func point(_ u: Float, _ v: Float, height: Float = 3, shift: Float = 0) -> Data {
            let values: [Float] = [5 + u, height, -8 - v, 0, u, v + shift, 0, 1]
            return values.withUnsafeBytes { Data($0) } + Data(count: 8)
        }
        let pair = point(-2, 1) + point(4, -2)
        func centre(_ last: Data) throws -> SIMD3<Float> {
            try layout.springImpact(vertices: pair + last, indices: indices, range: 0..<3)
        }
        XCTAssertEqual(try centre(point(8, 0)), [5, 3, -8])
        XCTAssertThrowsError(try centre(point(8, 0, height: 3.01)))
        XCTAssertThrowsError(try centre(point(8, 0, shift: 0.01)))
        XCTAssertThrowsError(try centre(Data()))
    }

    func testRainwaterTrianglesStayInsideOneOfEightProbes() throws {
        let layout = try WalkVertexLayout(version: 3)
        var vertices = Data()
        for tile in 0..<8 {
            let u = (Float(tile % 4) + 0.5) / 4
            let v: Float = tile < 4 ? 0.25 : 0.75
            let values: [Float] = [0, 0, 0, 0, u, v, 0, 1]
            vertices += values.withUnsafeBytes { Data($0) } + Data(count: 8)
        }
        let order = (0..<8).flatMap { Array(repeating: UInt32($0), count: 3) }
        func valid(_ ids: [UInt32]) -> Bool {
            layout.validWater(vertices: vertices, indices: ids.withUnsafeBytes { Data($0) }, range: 0..<ids.count)
        }
        XCTAssertTrue(valid(order))
        XCTAssertFalse(valid(Array(order.dropLast(3))))
        XCTAssertFalse(valid(Array(order.dropFirst())))
        for wrong: UInt32 in [3, 8, .max] {
            var mismatch = order
            mismatch[1] = wrong
            XCTAssertFalse(valid(mismatch))
        }
        vertices[16..<20] = Data(count: 4)
        XCTAssertFalse(valid(order))
    }

    @MainActor
    func testTheVergeAndTheOverhangingElmMoveAndReturnToTheirPinnedPose() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let view = try CangyunRuntimeScene.load(.pingxi, device: device)
        // Isolate the real foreground blades from the water and moving background trees.
        let sheets = view.batches.filter {
            let material = view.materials[view.parts[$0.part].material]
            return material.detail != nil && material.response.z > 0
        }
        let shots: [(name: String, eye: SIMD3<Float>, target: SIMD3<Float>, repeated: Bool)] = [
            ("elm", [-0.12, 1.64, 4.07], [-1.2, 3.1, -5], true),
            ("verge", [-2.55, 0.44, -0.66], [-2.65, 0.1, -2.32], false)
        ]
        for shot in shots {
            let plants = sheets.filter { ($0.draws.contains { $0.placements.count > 1 }) == shot.repeated }
            XCTAssertFalse(plants.isEmpty)
            let scene = CangyunRuntimeScene(walkway: view.walkway, vertices: view.vertices, indices: view.indices,
                                            materials: view.materials, parts: view.parts, batches: plants,
                                            hasTrainingDummy: view.hasTrainingDummy, daylight: view.daylight, inspections: view.inspections,
                                            mirror: view.mirror, faceGuard: view.faceGuard, morph: view.morph, river: view.river, lamp: view.lamp)
            func draw(_ label: String, _ time: Float) throws -> [UInt8] {
                try render(scene, device: device, position: shot.eye - SIMD3(0, 1.65, 0),
                           name: "Pingxi_\(shot.name)_\(label)", focus: shot.target, time: time)
            }
            let still = try draw("still", 0)
            let breeze = try draw("breeze", 1.47)
            let reduced = try draw("reduced", 0)
            XCTAssertTrue(still.elementsEqual(reduced))
            var changed = 0
            for i in stride(from: 1, to: still.count, by: 4) where abs(Int(still[i]) - Int(breeze[i])) > 8 {
                changed += 1
            }
            XCTAssertGreaterThan(changed, 300, shot.name)
        }
    }

    @MainActor
    func testRainwaterReflectsTheCanopyAndStopsWithReducedMotion() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        let reflections = scene.materials.compactMap(\.reflection)
        XCTAssertEqual(reflections.count, 1)
        let atlas = try XCTUnwrap(reflections.first)
        XCTAssertEqual(atlas.width, 1024)
        XCTAssertEqual(atlas.height, 512)
        let pool: SIMD3<Float> = [-1.87, -0.235, -3.66]
        func exposure(_ name: String, _ time: Float) throws -> [UInt8] {
            try render(scene, device: device, position: pool + [0.51, -1.39, 0.65],
                       name: "Pingxi_pool_\(name)", focus: pool, time: time)
        }
        let rest = try exposure("still", 0)
        let rippled = try exposure("breeze", 0.93)
        let paused = try exposure("paused", 0)
        var changed = 0
        for y in 282...338 {
            for x in 506...598 {
                let pixel = (y * 1104 + x) * 4
                if abs(Int(rippled[pixel]) - Int(rest[pixel])) > 3 { changed += 1 }
            }
        }
        XCTAssertGreaterThan(changed, 280)
        XCTAssertTrue(rest.elementsEqual(paused))
    }

    func testBlinkNeedsAPairedHeadAndAValidInterval() throws {
        typealias Blink = CangyunRuntimeScene.Blink
        let head = try CangyunRuntimeScene.Glance([0, 1.28, 0, 0])
        let valid: [Float] = [0, 1.41, 0.09, 2, 4]
        XCTAssertThrowsError(try Blink(valid, glance: nil))
        for invalid: [Float] in [[], [0, 1.41, 0.09, 2], [.nan, 1.41, 0, 2, 4],
                                [0, 1.32, 0.09, 2, 4], [0.4, 1.41, 0.09, 2, 4],
                                [0, 1.41, 0.09, 0, 4], [0, 1.41, 0.09, 2, 0],
                                [0, 1.41, 0.09, 4, 4], [0, 1.41, 0.09, 2, .infinity]] {
            XCTAssertThrowsError(try Blink(invalid, glance: head))
        }
        let blink = try Blink(valid, glance: head)
        XCTAssertEqual(blink.closure(time: 0), 0)
        XCTAssertEqual(blink.closure(time: 2), 0)
        XCTAssertEqual(blink.closure(time: 2.0425), 0.5, accuracy: 0.00001)
        XCTAssertEqual(blink.closure(time: 2.1), 1)
        XCTAssertEqual(blink.closure(time: 2.194), 0.5, accuracy: 0.00001)
        XCTAssertEqual(blink.closure(time: 2.27), 0)
        XCTAssertEqual(blink.closure(time: 6.1), 1)
    }

    @MainActor
    func testBothEyesCloseAndReturnToTheirRestPoseInMetal() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        let faces = scene.parts.filter { $0.blink != nil }
        XCTAssertEqual(Set(faces.compactMap(\.glance)).count, 3)
        XCTAssertEqual(Set(faces.compactMap { $0.blink?.first }).count, 3)
        for (index, face) in faces.enumerated() {
            let blink = try XCTUnwrap(face.blink)
            let yaw = try XCTUnwrap(face.glance).restYaw
            let eye = blink.pivot + SIMD3(sin(yaw), 0, cos(yaw)) * 0.39
            func exposure(_ name: String, _ time: Float) throws -> [UInt8] {
                try render(scene, device: device, position: eye - SIMD3(0, 1.65, 0),
                           name: "Pingxi_eyes_\(index)_\(name)", focus: blink.pivot, time: time)
            }
            let rest = try exposure("open", 0)
            let closed = try exposure("closed", blink.first + 0.1)
            let recovered = try exposure("reopened", blink.first + 0.4)
            // With this lens at 39 cm each iris sits about 50 pixels from the centre.
            // Compare the eyes separately and leave moving trees outside the sample.
            for side in [-1, 1] {
                var changed = 0
                for y in 289...331 {
                    for dx in 24...81 {
                        let pixel = (1104 * y + 552 + side * dx) * 4
                        if abs(Int(rest[pixel + 1]) - Int(closed[pixel + 1])) > 8 { changed += 1 }
                        XCTAssertEqual(rest[pixel + 1], recovered[pixel + 1])
                    }
                }
                XCTAssertGreaterThan(changed, 90)
            }
        }
    }

    @MainActor
    func testStreetEyeReflectionsMoveWithTheLensAndDisappearBehindClosedLids() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let view = try CangyunRuntimeScene.load(.pingxi, device: device)
        let matte = view.materials.map { part in
            CangyunRuntimeScene.Material(color: part.color, texture: part.texture, cutout: part.cutout, detail: part.detail,
                                         reflection: part.reflection, cornea: false, silt: part.silt,
                                         response: part.response, horizon: part.horizon, hillside: part.hillside,
                                         valleySurface: part.valleySurface)
        }
        let control = CangyunRuntimeScene(walkway: view.walkway, vertices: view.vertices, indices: view.indices,
                                          materials: matte, parts: view.parts, batches: view.batches,
                                          hasTrainingDummy: view.hasTrainingDummy, daylight: view.daylight, inspections: view.inspections,
                                            mirror: view.mirror, faceGuard: view.faceGuard, morph: view.morph, river: view.river, lamp: view.lamp)
        let lids = view.parts.filter { $0.blink != nil }
        XCTAssertEqual(lids.count, 3)
        for (index, part) in lids.enumerated() {
            let blink = try XCTUnwrap(part.blink)
            let yaw = try XCTUnwrap(part.glance).restYaw
            func reflected(_ offset: Float, _ time: Float, _ tag: String) throws -> [Double] {
                let eye = blink.pivot + SIMD3(sin(yaw + offset), 0, cos(yaw + offset)) * 0.39
                let position = eye - SIMD3(0, 1.65, 0)
                let label = "Pingxi_catchlight_\(index)_\(tag)"
                let lit = try render(view, device: device, position: position, name: label, focus: blink.pivot, time: time)
                let dry = try render(control, device: device, position: position, name: label + "_matte", focus: blink.pivot, time: time)
                // Green-channel difference from the same globes with the clear layer removed.
                // Locate the bright core independently in each eye and exclude the dim sky fill.
                return try [-1, 1].compactMap { side in
                    var energy = 0
                    var moment = 0
                    var peak = 0
                    for y in 289...331 {
                        for x in (552 + side * 52 - 25)...(552 + side * 52 + 25) {
                            let pixel = (y * 1104 + x) * 4 + 1
                            let difference = Int(lit[pixel]) - Int(dry[pixel])
                            peak = max(peak, abs(difference))
                            let light = max(0, difference - 28)
                            energy += light
                            moment += light * x
                        }
                    }
                    if time != 0 {
                        XCTAssertEqual(peak, 0, label)
                        return nil
                    }
                    return try XCTUnwrap(energy > 60 ? Double(moment) / Double(energy) : nil,
                                         "Missing reflection in \(label) side \(side), energy \(energy), peak \(peak)")
                }
            }
            let left = try reflected(-0.16, 0, "left")
            let right = try reflected(0.16, 0, "right")
            XCTAssertEqual(left.count, 2)
            XCTAssertEqual(right.count, 2)
            for (a, b) in zip(left, right) { XCTAssertGreaterThan(abs(a - b), 0.8) }
            XCTAssertTrue(try reflected(0, blink.first + 0.1, "closed").isEmpty)
        }
    }

    @MainActor
    func testResidentsWatchTheTravellerAndStayStillWithReducedMotion() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        let actor = try Character3DRenderer(device: device, asset: CharacterNativePackage.loadBundled(device: device))
        let residents = Dictionary(grouping: scene.parts.compactMap(\.glance), by: { $0 })
        XCTAssertEqual(residents.count, 3)
        for (index, resident) in residents.keys.sorted(by: { $0.neck.x < $1.neck.x }).enumerated() {
            XCTAssertGreaterThanOrEqual(try XCTUnwrap(residents[resident]).count, 3)
            let forward = SIMD3(sin(resident.restYaw), 0, cos(resident.restYaw))
            let eye = resident.neck + forward * 1.13 + SIMD3(0, 0.08, 0)
            let target = resident.neck - SIMD3(0, 0.15, 0)
            actor.modelMatrix.columns.3 = SIMD4(1, 0, resident.neck.z + 0.25, 1)
            func exposure(_ name: String, time: Float, withTraveller: Bool) throws -> [UInt8] {
                try render(scene, device: device, position: eye - SIMD3(0, 1.65, 0),
                           name: "Pingxi_resident_\(index)_\(name)", focus: target, time: time,
                           character: withTraveller ? actor : nil)
            }
            let rest = try exposure("rest", time: 1, withTraveller: false)
            let live = try exposure("approach", time: 1, withTraveller: true)
            // Same instant, lens and foliage. A head turn changes the portrait but leaves the load in place.
            let portrait = 4 * 1104 * 300
            let changed = (0..<portrait).reduce(0) { $0 + (rest[$1] == live[$1] ? 0 : 1) }
            XCTAssertGreaterThan(changed, 1000)
            XCTAssertTrue(rest[portrait...].elementsEqual(live[portrait...]))
            let still = try exposure("still", time: 0, withTraveller: false)
            let reduced = try exposure("reduced", time: 0, withTraveller: true)
            XCTAssertTrue(still.elementsEqual(reduced))
        }
    }

    @MainActor
    func testMountainSectionsCullOnlyInvisibleTriangles() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let view = try CangyunRuntimeScene.load(.silentPeak, device: device)
        let all = view.batches.map { batch -> CangyunRuntimeScene.Batch in
            let draws = batch.draws.map { draw in
                CangyunRuntimeScene.Batch.Draw(part: draw.part, placements: draw.placements, visibility: .whole)
            }
            return .init(part: batch.part, matrices: batch.matrices, draws: draws)
        }
        let complete = CangyunRuntimeScene(walkway: view.walkway, vertices: view.vertices, indices: view.indices,
                                          materials: view.materials, parts: view.parts, batches: all,
                                          hasTrainingDummy: view.hasTrainingDummy, daylight: view.daylight,
                                          inspections: view.inspections, mirror: view.mirror, faceGuard: view.faceGuard,
                                          morph: view.morph, river: view.river, lamp: view.lamp)
        let groups = view.batches.flatMap(\.draws).flatMap { draw -> [WalkGrove] in
            guard case .indices(let sections) = draw.visibility else { return [] }
            let part = view.parts[draw.part]
            XCTAssertNil(part.anchor)
            XCTAssertNil(part.glance)
            XCTAssertEqual(draw.placements.count, 1)
            var first = part.start
            for section in sections {
                XCTAssertEqual(section.range.lowerBound, first)
                XCTAssertTrue(section.range.count.isMultiple(of: 3))
                first = section.range.upperBound
            }
            XCTAssertEqual(first, part.start + part.count)
            return sections
        }
        XCTAssertFalse(groups.isEmpty)
        let views: [(SIMD3<Float>, SIMD3<Float>)] = [
            ([0,25.1,1.2], [4.3,25.4,-1.1]), ([2.31,22.2,29.1], [4.91,21.971,29.61]),
            ([1.13,25.3,-14], [-0.731,24.6,-7.7]), ([-1.37,20.8,-41], [0.17,20.2,-51])
        ]
        for (i, frame) in views.enumerated() {
            let (eye, target) = frame
            let lens = WalkFrustum(projection(eye: eye, target: target, aspect: 1104.0 / 621.0))
            XCTAssertTrue(groups.contains { !lens.intersects($0.sphere) })
            let position = eye - SIMD3(0, 1.65, 0)
            let time = Float(i) * 1.47
            let reference = try render(complete, device: device, position: position, name: "Ridge_full_\(i)",
                                       focus: target, time: time)
            let clipped = try render(view, device: device, position: position, name: "Ridge_sections_\(i)",
                                     focus: target, time: time)
            XCTAssertTrue(reference.elementsEqual(clipped), "Visible section changed at \(eye)")
        }
    }

    @MainActor
    func testCulledAndUnculledTreesGiveTheSameImageInBothDirections() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let view = try CangyunRuntimeScene.load(.pingxi, device: device)
        // Rebuild the unbatched reference with independent buffers, zero
        // base instance and no culling, including every placement.
        let direct = try view.batches.flatMap { batch in
            try batch.draws.map { draw -> CangyunRuntimeScene.Batch in
                let stride = MemoryLayout<simd_float4x4>.stride
                let source = batch.matrices.contents().advanced(by: draw.placements.lowerBound * stride)
                let matrices = try XCTUnwrap(device.makeBuffer(bytes: source, length: draw.placements.count * stride,
                                                               options: .storageModeShared))
                return .init(part: draw.part, matrices: matrices,
                             draws: [.init(part: draw.part, placements: 0..<draw.placements.count, visibility: .whole)])
            }
        }
        XCTAssertEqual(direct.count, view.parts.count)
        XCTAssertEqual(Set(direct.map(\.part)), Set(view.parts.indices))
        for batch in view.batches {
            var offset = 0
            for draw in batch.draws {
                XCTAssertEqual(draw.placements.lowerBound, offset)
                XCTAssertFalse(draw.placements.isEmpty)
                offset = draw.placements.upperBound
                XCTAssertEqual(view.parts[draw.part].material, view.parts[batch.part].material)
                if batch.draws.count > 1 {
                    XCTAssertNil(view.parts[draw.part].glance)
                    XCTAssertNil(view.parts[draw.part].anchor)
                }
            }
            XCTAssertEqual(offset * MemoryLayout<simd_float4x4>.stride, batch.matrices.length)
        }
        XCTAssertLessThan(view.batches.count, direct.count)
        let complete = CangyunRuntimeScene(walkway: view.walkway, vertices: view.vertices, indices: view.indices,
                                          materials: view.materials, parts: view.parts, batches: direct,
                                          hasTrainingDummy: view.hasTrainingDummy, daylight: view.daylight, inspections: view.inspections,
                                            mirror: view.mirror, faceGuard: view.faceGuard, morph: view.morph, river: view.river, lamp: view.lamp)
        let groups = view.batches.flatMap(\.draws).flatMap { draw -> [WalkGrove] in
            guard case .instances(let ranges) = draw.visibility else { return [] }
            return ranges
        }
        XCTAssertFalse(groups.isEmpty)
        let eye: SIMD3<Float> = [0, 1.42, -6.3]
        let targets: [SIMD3<Float>] = [[0, 1, -21], [-2, 1.56, 4], [1.7, 2.5, -7.4]]
        for (i, target) in targets.enumerated() {
            let lens = WalkFrustum(projection(eye: eye, target: target, aspect: 1104.0 / 621.0))
            XCTAssertTrue(groups.contains { !lens.intersects($0.sphere) })
            let position = eye - SIMD3(0, 1.65, 0)
            let all = try render(complete, device: device, position: position, name: "Pingxi_all_\(i)",
                                 focus: target, time: 2.46)
            let visible = try render(view, device: device, position: position, name: "Pingxi_groves_\(i)",
                                     focus: target, time: 2.46)
            XCTAssertTrue(all.elementsEqual(visible), "Grove changed the visible scene for camera \(i)")
        }
        for (index, spot) in [SIMD3<Float>(3, -1.11, -34), [1, 16, -163]].enumerated() {
            let all = try render(complete, device: device, position: spot, name: "Unbatched_\(index)", time: 1.4)
            let grouped = try render(view, device: device, position: spot, name: "Grouped_\(index)", time: 1.4)
            XCTAssertTrue(all.elementsEqual(grouped), "Placement mismatch at \(spot)")
            // Pingxi has an opaque sky and only opaque draw colours.
            // Even between falling strands the back wall must be visible.
            for image in [all, grouped] {
                let hole = stride(from: 3, to: image.count, by: 4).first { image[$0] != 255 }
                XCTAssertNil(hole, "Transparent hole behind water at \(spot)")
            }
        }
    }

    func testPackagedHubCanLoadWithoutADocumentsPack() throws {
        let root = try XCTUnwrap(AppResources.bundle.resourceURL)
        let folder = AssetPackPathFinder.buildPackPath(baseURL: root, packId: AssetConfig.ScenePack.packId,
                                                      version: AssetConfig.ScenePack.version)
        let data = try Data(contentsOf: folder.appendingPathComponent("scene.json"))
        let pack = try JSONDecoder().decode(SceneAssetPack.self, from: data)
        XCTAssertEqual(pack.sceneId, AssetConfig.ScenePack.packId)
        XCTAssertEqual(pack.version, AssetConfig.ScenePack.version)
        let files = pack.layers.map(\.textureFile) + pack.particleConfig.emitters.map(\.texture)
        for name in Set(files) {
            let actual = try XCTUnwrap(CIImage(contentsOf: folder.appendingPathComponent(name)), name)
            XCTAssertGreaterThan(actual.extent.width, 1)
        }
    }

    /// The road's scene and its GPU resources, drawn where the walk lands, where it first reaches the street and
    /// where it ends. How she walks there, is held and comes back is `WorldStageTests`' and `PlaySessionTests`'.
    @MainActor
    func testTheActualSceneIsDrawnWhereTheWalkLandsInTheStreetAndAtItsEnd() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        XCTAssertLessThan(scene.batches.count, 100)
        XCTAssertGreaterThan(scene.vertices.length, 1_000_000)
        let scanned = scene.materials.filter { $0.texture != nil && !$0.cutout }
        XCTAssertGreaterThan(scanned.count, 4)
        let road = scene.materials.filter { $0.surface == .silt }
        XCTAssertEqual(road.count, 3)
        XCTAssertEqual(Set(road.map { $0.response.x }).count, 1)
        XCTAssertTrue(road.allSatisfy { $0.texture?.width == 2048 && $0.detail?.width == 1024 && !$0.cutout })
        XCTAssertTrue(scanned.allSatisfy { $0.detail?.pixelFormat == .rgba8Unorm || $0.detail?.pixelFormat == .bgra8Unorm })
        XCTAssertTrue(scene.materials.contains { $0.cutout && $0.texture?.width == 1536 })
        XCTAssertEqual(scene.daylight.sky.width, 2048)
        XCTAssertEqual(scene.daylight.shadow.pixelFormat, .depth32Float)

        var stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        try render(scene, device: device, position: stage.simulation.motor.position, name: "Pingxi_runtime_landing")
        // The stick held a little to the right of straight ahead.
        var stick = InputFrame(context: .world, device: .keyboardMouse)
        stick.move = SIMD2(0.14, 1)
        stick.moveIsAnalog = true
        let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
        var drewTheStreet = false
        for _ in 0..<4800 {
            _ = try stage.advance(stick, frameSeconds: FixedStepClock.stepSeconds, directive: roaming)
            if stage.isInTown, !drewTheStreet {
                drewTheStreet = true
                try render(scene, device: device, position: stage.simulation.motor.position, name: "Pingxi_runtime_street")
            }
        }
        XCTAssertTrue(drewTheStreet)
        let end = stage.simulation.motor.position
        XCTAssertGreaterThan(-end.z, stage.route.townEntrance)
        try render(scene, device: device, position: end, name: "Pingxi_runtime_route_end")
    }

    @MainActor
    func testWalkCheckpointCommitsThroughTheExistingSaveService() async throws {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: folder) }
        let url = folder.appendingPathComponent("save.json")
        let game = GameStateManager(saveURL: url, automaticallyLoad: false)
        await game.loadGame()
        let route = try CangyunWalkRoute.load(.pingxi)
        let checkpoint = CangyunWalkCheckpoint(route: .pingxi,
            point: route.move(from: route.spawn, by: SIMD2(0.6, 12)), facing: 1.1)
        // A new route may already be presenting its spawn when the outgoing
        // route's explicit checkpoint reaches the save service.
        game.walkCheckpointProvider = { CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0) }
        let saved = await game.saveWalkCheckpoint(checkpoint)
        XCTAssertTrue(saved)
        let restored = GameStateManager(saveURL: url, automaticallyLoad: false)
        await restored.loadGame()
        XCTAssertEqual(restored.saveState.walkCheckpoint, checkpoint)
        XCTAssertEqual(restored.saveState.narrative, game.saveState.narrative)
    }

    @MainActor
    func testTrainingCourtHasAStationaryFloorAndModelledHorizonInMetal() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let court = try CangyunRuntimeScene.trainingCourt(device: device, colorFormat: .bgra8Unorm)
        XCTAssertNil(court.route)
        XCTAssertTrue(court.materials.contains { !$0.horizon && $0.texture != nil && $0.detail != nil })
        XCTAssertTrue(court.materials.contains { $0.horizon && $0.texture != nil })
        try render(court, device: device, position: .zero, name: "Court_spawn", horizonOrigin: .zero)
        let beyond = SIMD3<Float>(140, 0, 115)
        try render(court, device: device, position: beyond, name: "Court_horizon", horizonOrigin: beyond)
    }

    @MainActor
    func testDappledCourtSeparatesWarmPavingFromCoolShade() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.trainingCourt(device: device, colorFormat: .bgra8Unorm)
        let eye = SIMD3<Float>(4.45, 1.93, -3.08)
        let target = SIMD3<Float>(0, 1.01, -1.02)
        let pixels = try render(scene, device: device, position: eye - SIMD3(0, 1.65, 0),
                                name: "Court_pines", horizonOrigin: .zero, focus: target)
        // Sample the interior of the terrace with no actor, dummy or spell.
        // Use averaged patches to ignore seams, engraving and stone grain.
        let vp = projection(eye: eye, target: target, aspect: 1104.0 / 621)
        var patches: [SIMD3<Float>] = []
        for x in -8...4 {
            for z in -11...5 {
                let p = vp * SIMD4(Float(x) * 0.4, 0, Float(z) * 0.4, 1)
                guard p.w > 0, abs(p.x / p.w) < 0.94, abs(p.y / p.w) < 0.94 else { continue }
                let u = Int((p.x / p.w + 1) * 552), v = Int((1 - p.y / p.w) * 310.5)
                var rgb = SIMD3<Float>.zero
                for row in v-4...v+4 {
                    for col in u-4...u+4 {
                        let k = (row * 1104 + col) * 4
                        rgb += SIMD3(Float(pixels[k+2]), Float(pixels[k+1]), Float(pixels[k]))
                    }
                }
                patches.append(rgb / 81)
            }
        }
        XCTAssertGreaterThan(patches.count, 100)
        let brightness = patches.map { simd_dot($0, SIMD3(0.21, 0.72, 0.07)) }.sorted()
        let warmth = patches.map { $0.x - $0.z }.sorted()
        let low = patches.count / 10, high = patches.count * 9 / 10
        guard brightness.indices.contains(high) else { return }
        XCTAssertGreaterThan(brightness[high] - brightness[low], 25)
        XCTAssertLessThan(warmth[low], -5)
        XCTAssertGreaterThan(warmth[high], 9)
        XCTAssertLessThan(brightness[high], 211)
    }

    @MainActor
    func testAuthoredPostAndItsShadowFollowTheLiveCombatTarget() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.trainingCourt(device: device, colorFormat: .bgra8Unorm)
        XCTAssertTrue(scene.hasTrainingDummy)
        XCTAssertEqual(scene.daylight.valleyShadow.strength, 0)
        let post = RenderState.CombatDummyState().position
        let camera = post + SIMD3<Float>(0, 0, 4.3)
        let gone = try render(scene, device: device, position: camera, name: "Court_post_gone")
        let live = try render(scene, device: device, position: camera, name: "Court_post", dummyPosition: post)
        let moved = try render(scene, device: device, position: camera, name: "Court_post_moved",
                               dummyPosition: post + SIMD3<Float>(1.7, 0, 0))
        // Project a point on the actual floor in the middle of the cast shadow.
        // It is outside the post silhouette in all three images.
        let light = WalkDaylight.sun
        let floor = post - SIMD3(light.x, 0, light.z) * (1.07 / light.y)
        let eye = camera + SIMD3<Float>(0, 1.65, 0)
        let vp = projection(eye: eye, target: eye + SIMD3(0.09, -0.025, -1), aspect: 1104.0 / 621)
        func intensity(_ pixels: [UInt8], at world: SIMD3<Float>) -> Int {
            let clip = vp * SIMD4(world, 1)
            let x = Int((clip.x / clip.w + 1) * 552)
            let y = Int((1 - clip.y / clip.w) * 310.5)
            let start = 4 * (y * 1104 + x)
            return pixels[start..<start+3].reduce(0) { $0 + Int($1) }
        }
        XCTAssertGreaterThan(intensity(gone, at: floor) - intensity(live, at: floor), 18)
        XCTAssertEqual(intensity(moved, at: floor), intensity(gone, at: floor), accuracy: 3)
        let center = post + SIMD3<Float>(0, 1.04, 0)
        XCTAssertGreaterThan(abs(intensity(live, at: center) - intensity(gone, at: center)), 12)
        XCTAssertEqual(intensity(moved, at: center), intensity(gone, at: center), accuracy: 3)
    }

    @MainActor
    func testSpringReplaysAtZeroAndFallsBetweenFixedBanks() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        for finish: CangyunRuntimeScene.Material.Surface in [.pine, .cliff, .fall, .pool, .plaster] {
            XCTAssertTrue(scene.materials.contains { $0.surface == finish }, "Missing \(finish)")
        }
        // The original road map misses the foot of the cliff. The secondary
        // sun projection must cover the spring lip and adjacent pine stands.
        XCTAssertEqual(scene.daylight.springImpact.w, 1)
        XCTAssertEqual(scene.daylight.springImpact.y, 12.35, accuracy: 0.001)
        let sunlight = scene.daylight.valleyShadow
        XCTAssertGreaterThan(sunlight.strength, 0)
        for point: SIMD4<Float> in [[9.6, 27.1, -204.4, 1], [9.6, 12.35, -200, 1], [40, 43, -221, 1]] {
            let sample = sunlight.lightViewProjectionMatrix * point
            XCTAssertLessThan(max(abs(sample.x), abs(sample.y)), 1)
            XCTAssertTrue((0...1).contains(sample.z))
        }
        // Close enough to keep the ledge and the falling water in front of the
        // first mist slice. No actor, foliage, or animated reflection probes.
        let banks = scene.batches.filter { batch in
            let style = scene.materials[scene.parts[batch.part].material].surface
            return style == .cliff || style == .fall || style == .pool || style == .hillside
        }
        let isolated = CangyunRuntimeScene(walkway: scene.walkway, vertices: scene.vertices, indices: scene.indices,
            materials: scene.materials, parts: scene.parts, batches: banks, hasTrainingDummy: false, daylight: scene.daylight,
            inspections: scene.inspections, mirror: scene.mirror, faceGuard: scene.faceGuard, morph: scene.morph, river: scene.river, lamp: scene.lamp)
        func capture(_ seconds: Float, _ name: String) throws -> [UInt8] {
            try render(isolated, device: device, position: [9.6, 17.85, -183.8], name: name,
                       focus: [9.6, 19.5, -203], time: seconds)
        }
        let still = try capture(0, "SpringStill")
        let falling = try capture(0.31, "SpringFlow")
        let restored = try capture(0, "SpringRestored")
        XCTAssertTrue(still.elementsEqual(restored))
        // Observe movement across the upper, middle and lower stream, not
        // just the impact ripples. A broken shelf occludes the middle band.
        for y in [142, 284, 426] {
            var changed = 0
            for row in y..<(y + 54) {
                for col in 460..<644 {
                    let green = 4 * (row * 1104 + col) + 1
                    if abs(Int(falling[green]) - Int(still[green])) > 8 { changed += 1 }
                }
            }
            XCTAssertGreaterThan(changed, 400, "Stream interrupted at row \(y)")
        }
    }

    @discardableResult
    private func render(_ scene: CangyunRuntimeScene, device: MTLDevice,
                        position: SIMD3<Float>, name: String, horizonOrigin: SIMD3<Float>? = nil,
                        dummyPosition: SIMD3<Float>? = nil, focus: SIMD3<Float>? = nil, time: Float = 0,
                        character: Character3DRenderer? = nil) throws -> [UInt8] {
        let width = 1104, height = 621
        let colorDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm,
            width: width, height: height, mipmapped: false)
        colorDescriptor.usage = [.renderTarget, .shaderRead]
        colorDescriptor.storageMode = .shared
        let color = try XCTUnwrap(device.makeTexture(descriptor: colorDescriptor))
        let depthDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float,
            width: width, height: height, mipmapped: false)
        depthDescriptor.usage = .renderTarget
        depthDescriptor.storageMode = .private
        let depth = try XCTUnwrap(device.makeTexture(descriptor: depthDescriptor))
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = color
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor = MTLClearColor(red: 0.51, green: 0.57, blue: 0.6, alpha: 1)
        pass.depthAttachment.texture = depth
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.clearDepth = 1
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass))
        let depthState = MTLDepthStencilDescriptor()
        depthState.depthCompareFunction = .less
        depthState.isDepthWriteEnabled = true
        encoder.setDepthStencilState(device.makeDepthStencilState(descriptor: depthState))
        let eye = position + SIMD3<Float>(0, 1.65, 0)
        let target = focus ?? (eye + SIMD3<Float>(0.09, -0.025, -1))
        scene.encode(encoder,
            viewProjection: projection(eye: eye, target: target, aspect: Float(width) / Float(height)),
            eye: eye, time: time, character: character, horizonOrigin: horizonOrigin, dummyPosition: dummyPosition)
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        XCTAssertEqual(command.status, .completed, "\(String(describing: command.error))")
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        color.getBytes(&pixels, bytesPerRow: width * 4,
            from: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0)
        XCTAssertGreaterThan(sampledColorCount(in: pixels, byteStride: 732), 120)
        let colorSpace = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let rawImage = try XCTUnwrap(CIImage(mtlTexture: color, options: [.colorSpace: colorSpace]))
        let image = rawImage.transformed(by: CGAffineTransform(translationX: 0, y: CGFloat(height)).scaledBy(x: 1, y: -1))
        let context = CIContext(mtlDevice: device)
        let bitmap = try XCTUnwrap(context.createCGImage(image, from: image.extent))
        XCTAssertGreaterThan(bitmap.bytesPerRow, width * 3)
        if let directory = ProcessInfo.processInfo.environment["DFC_WORLD_EVIDENCE"] {
            let folder = URL(fileURLWithPath: directory)
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            try context.writePNGRepresentation(of: image, to: folder.appendingPathComponent(name + ".png"),
                format: .RGBA8, colorSpace: colorSpace)
        }
        return pixels
    }

    private func projection(eye: SIMD3<Float>, target: SIMD3<Float>, aspect: Float) -> simd_float4x4 {
        let f = simd_normalize(target - eye)
        let right = simd_normalize(simd_cross(f, SIMD3<Float>(0, 1, 0)))
        let up = simd_cross(right, f)
        let view = simd_float4x4(columns: (
            SIMD4(right.x, up.x, -f.x, 0), SIMD4(right.y, up.y, -f.y, 0), SIMD4(right.z, up.z, -f.z, 0),
            SIMD4(-simd_dot(right, eye), -simd_dot(up, eye), simd_dot(f, eye), 1)
        ))
        let y: Float = 2.111111
        let near: Float = 0.1, far: Float = 900, z = far / (near - far)
        let perspective = simd_float4x4(columns: (
            SIMD4(y / aspect, 0, 0, 0), SIMD4(0, y, 0, 0),
            SIMD4(0, 0, z, -1), SIMD4(0, 0, z * near, 0)
        ))
        return perspective * view
    }
}
