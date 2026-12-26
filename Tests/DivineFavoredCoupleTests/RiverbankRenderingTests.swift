import AppKit
import Metal
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class RiverbankRenderingTests: XCTestCase {
    func testShallowsKeepSeparateShadingFieldsOnBothShoresAndTheMovingCurrent() throws {
        let bank = try RainSet(.flute)
        let groups = [
            ("Current_around_shoals", "Silt_green_water"),
            ("Graded_shingle_and_emergent_boulders", "Riverstone_0"),
            ("Rounded_ledge_stones", "Riverstone_0"),
            ("Silver_grass", "Reed_beds"),
            ("Meadow_on_the_banks", "Reed_beds"),
            ("Scoured_banks_and_river_bed", "Silt_and_moss"),
            ("Folded_sedge_and_rush_blades", "Reed_beds")
        ]
        let nodes = bank.scene.rootNode.childNodes { node, _ in node.geometry != nil }
        var charts = Set<URL>()
        for (name, finish) in groups {
            let geometries = nodes.compactMap(\.geometry).filter { $0.name == name }
            XCTAssertEqual(geometries.count, 1, name)
            let mesh = try XCTUnwrap(geometries.first, name)
            XCTAssertEqual(mesh.sources(for: .texcoord).count, 1, name)
            let material = try XCTUnwrap(mesh.firstMaterial, name)
            XCTAssertEqual(material.name, finish)
            let channels = [material.diffuse, material.normal, material.roughness]
            let maps = try channels.map { try XCTUnwrap($0.contents as? URL, name) }
            XCTAssertEqual(Set(maps).count, 3, name)
            XCTAssertEqual(material.roughness.textureComponents, .red, name)
            XCTAssertTrue(channels.allSatisfy { $0.mappingChannel == 0 }, name)
            charts.formUnion(maps)
            bank.setClay(true)
            XCTAssertFalse(mesh.firstMaterial === material)
            bank.setClay(false)
            XCTAssertTrue(mesh.firstMaterial === material)
        }
        XCTAssertEqual(charts.count, 12)
        try checkMotion(bank)
    }

    /// Hold the camera and remove the performer so only gusts or moving water can change the samples.
    private func checkMotion(_ bank: RainSet) throws {
        let river = try XCTUnwrap(bank.river)
        try XCTUnwrap(bank.actor).isHidden = true
        try bank.pose(.frame(.meal, paper: false, throughHandset: false, flute: true), yaw: 0, elevation: 0, zoom: 1)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = bank.scene
        renderer.pointOfView = bank.camera
        renderer.isPlaying = true
        for (index, reduced) in [false, true, false].enumerated() {
            river.stage(reducedMotion: reduced)
            let time = Double(index) * 6.5
            // Commit the material transaction and advance the renderer clock before comparing.
            _ = try raster(renderer, at: time)
            let a = try raster(renderer, at: time + 1.3)
            let b = try raster(renderer, at: time + 3.9)
            let leaves = changed(a, b, 275..<353, 5..<59)
            let stream = changed(a, b, 90..<248, 197..<229)
            if reduced {
                XCTAssertLessThan(leaves + stream, 12)
            } else {
                XCTAssertGreaterThan(leaves, 150)
                XCTAssertGreaterThan(stream, 55)
            }
        }
    }

    private func changed(_ a: [UInt8], _ b: [UInt8], _ columns: Range<Int>, _ rows: Range<Int>) -> Int {
        var count = 0
        for y in rows {
            for x in columns {
                let start = 4 * (y * 360 + x)
                if (start..<(start + 3)).contains(where: { abs(Int(a[$0]) - Int(b[$0])) > 8 }) {
                    count += 1
                }
            }
        }
        return count
    }

    /// Isolate the mirror from its overlying transparent film. The clasts above
    /// the waterline should remain still while their reflected contours change.
    func testOnlyTheReflectedBankMovesAcrossTheShoals() throws {
        let bank = try RainSet(.flute)
        let river = try XCTUnwrap(bank.river)
        try XCTUnwrap(bank.actor).isHidden = true
        let moving = bank.scene.rootNode.childNodes { node, _ in
            node.geometry?.materials.contains { $0.name == "Silt_green_water" || $0.name == "Willow_fronds" } == true
        }
        XCTAssertEqual(moving.count, 6)
        for node in moving { node.isHidden = true }
        let lens = try XCTUnwrap(bank.camera.camera)
        bank.camera.simdPosition = [1.636, 0.67, -0.725]
        bank.camera.simdLook(at: [3.014, 0.042, -2.64], up: [0, 1, 0], localFront: [0, 0, -1])
        lens.fieldOfView = 37.52
        lens.wantsDepthOfField = false
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = bank.scene
        renderer.pointOfView = bank.camera
        renderer.isPlaying = true
        for (index, reduced) in [false, true, false].enumerated() {
            river.stage(reducedMotion: reduced)
            let time = Double(index) * 5
            _ = try raster(renderer, at: time)
            let a = try raster(renderer, at: time + 0.6)
            let b = try raster(renderer, at: time + 3.96)
            let reflection = changed(a, b, 103..<282, 177..<229)
            if reduced {
                XCTAssertLessThan(changed(a, b, 0..<360, 0..<232), 8)
            } else {
                XCTAssertGreaterThan(reflection, 120)
            }
            // Water shows through the irregular gaps between stones. Disable only the
            // mirror to test all directly visible geometry, even at silhouette pixels.
            river.reflection.isHidden = true
            let direct = try raster(renderer, at: time + 4.0)
            let later = try raster(renderer, at: time + 4.8)
            XCTAssertLessThan(changed(direct, later, 0..<360, 0..<232), 8)
            river.reflection.isHidden = false
        }
    }

    func testWindFollowsTheWaterMotionSettingAcrossInspectionAndRevisits() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 960, height: 576))
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.flute])
        func play(_ reduced: Bool, clay: Bool = false) throws {
            try player.update(.init(moment: .meal, active: false, inspecting: false, handset: false,
                                    clay: clay, reducedMotion: reduced, flute: true))
        }
        try play(false)
        let root = try XCTUnwrap(view.scene?.rootNode)
        let willow = root.childNodes { node, _ in node.geometry?.materials.contains { $0.name == "Willow_fronds" } == true }
        XCTAssertEqual(willow.count, 5)
        let materials = try willow.flatMap { node in
            let mesh = try XCTUnwrap(node.geometry)
            XCTAssertEqual(mesh.materials.compactMap(\.name), ["Willow_bark", "Willow_fronds"])
            let leaf = try XCTUnwrap(mesh.materials.last)
            let fields = try [leaf.diffuse, leaf.normal, leaf.roughness].map { try XCTUnwrap($0.contents as? URL) }
            XCTAssertEqual(Set(fields).count, 3)
            return mesh.materials
        }
        let current = try XCTUnwrap(root.childNodes { node, _ in
            node.geometry?.firstMaterial?.name == "Silt_green_water"
        }.first?.geometry?.firstMaterial)
        for (reduced, clay) in [(false, false), (true, true), (true, false), (false, false)] {
            try play(reduced, clay: clay)
            for material in materials + [current] {
                let modifier = try XCTUnwrap(material.shaderModifiers?[.geometry])
                XCTAssertTrue(modifier.contains("riverMotion"))
                let rate = try XCTUnwrap(material.value(forKey: "riverMotion") as? NSNumber)
                XCTAssertEqual(rate.floatValue, reduced ? 0 : 1)
            }
        }
    }

    func testWaterRendersThroughMetalAndSurvivesWholeSetClayInspection() throws {
        let bank = try RainSet(.flute)
        try bank.pose(.frame(.meal, paper: false, throughHandset: false, flute: true), yaw: 0, elevation: 0, zoom: 1)
        let nodes = bank.scene.rootNode.childNodes { node, _ in node.geometry != nil }
        func geometry(with material: String) throws -> SCNGeometry {
            try XCTUnwrap(nodes.compactMap(\.geometry).first { $0.materials.contains { $0.name == material } })
        }
        let water = try geometry(with: "Silt_green_water")
        let stones = try geometry(with: "Riverstone_0")
        let waterMaterial = try XCTUnwrap(water.firstMaterial)
        let rockMaterial = try XCTUnwrap(stones.firstMaterial)
        let mirror = try bank.required("Reflected bank")
        XCTAssertGreaterThan(try XCTUnwrap(mirror.geometry as? SCNFloor).reflectivity, 0)
        XCTAssertGreaterThan(water.boundingBox.max.z - water.boundingBox.min.z, 0.015)
        XCTAssertNotNil(waterMaterial.shaderModifiers?[.geometry])

        bank.setClay(true)
        XCTAssertTrue(mirror.isHidden)
        XCTAssertFalse(water.firstMaterial === waterMaterial)
        XCTAssertFalse(stones.firstMaterial === rockMaterial)
        bank.setClay(false)
        XCTAssertFalse(mirror.isHidden)
        XCTAssertTrue(water.firstMaterial === waterMaterial)
        XCTAssertTrue(stones.firstMaterial === rockMaterial)

        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = bank.scene
        renderer.pointOfView = bank.camera
        bank.scene.isPaused = true
        let normal = try raster(renderer)
        let marker = SCNMaterial()
        marker.lightingModel = .constant
        marker.diffuse.contents = NSColor.green
        water.materials = [marker]
        let coverage = try raster(renderer)
        var visible = 0, shaderError = 0
        for i in stride(from: 0, to: coverage.count, by: 4)
        where coverage[i + 1] > 210 && coverage[i] < 45 && coverage[i + 2] < 45 {
            visible += 1
            if normal[i] > 230 && normal[i + 2] > 230 && normal[i + 1] < 32 { shaderError += 1 }
        }
        XCTAssertGreaterThan(visible, 250, "The camera must see the identified water mesh")
        XCTAssertEqual(shaderError, 0, "SceneKit displayed its magenta material compilation error")
    }

    func testFlowersMoveAtTheBankAndKeepTheFluteSilhouetteClear() throws {
        let bank = try RainSet(.flute)
        let river = try XCTUnwrap(bank.river)
        let plants = try bank.required(RiverHabitat.meshName)
        let mesh = try XCTUnwrap(plants.geometry)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = bank.scene
        renderer.pointOfView = bank.camera
        let pose = RainShot.frame(.meal, paper: false, throughHandset: false, flute: true)
        try bank.pose(pose, yaw: 0, elevation: 0, zoom: 1)
        bank.scene.isPaused = true
        river.stage(reducedMotion: true)
        let still = try raster(renderer)
        // Hold the water and willows still and compare just the foreground stems.
        for material in mesh.materials { material.setValue(Float(1), forKey: "riverMotion") }
        SCNTransaction.flush()
        let wind = try raster(renderer)
        XCTAssertGreaterThan(changed(still, wind, 0..<110, 142..<232), 100)
        XCTAssertGreaterThan(changed(still, wind, 222..<360, 142..<232), 70)
        river.stage(reducedMotion: true)
        SCNTransaction.flush()
        XCTAssertLessThan(changed(still, try raster(renderer), 0..<360, 0..<232), 8)
        plants.isHidden = true
        let bare = try raster(renderer)
        XCTAssertGreaterThan(changed(still, bare, 0..<360, 145..<232), 500)
        for image in [still, wind] {
            XCTAssertLessThan(changed(bare, image, 140..<257, 22..<90), 8)
        }
        plants.isHidden = false
        guard let path = ProcessInfo.processInfo.environment["DFC_WORLD_EVIDENCE"] else { return }
        let folder = URL(fileURLWithPath: path)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let angles: [SIMD3<Float>] = [[0, 0, 1], [0, 0.245, 1.48], [-0.24, 0.035, 1.18]]
        for (index, angle) in angles.enumerated() {
            try bank.pose(pose, yaw: angle.x, elevation: angle.y, zoom: angle.z)
            let frame = renderer.snapshot(atTime: 0.36, with: CGSize(width: 1500, height: 900), antialiasingMode: .multisampling4X)
            let image = try XCTUnwrap(frame.cgImage(forProposedRect: nil, context: nil, hints: nil))
            let data = try XCTUnwrap(NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:]))
            try data.write(to: folder.appendingPathComponent("Bank\(index).png"))
        }
    }

    private func raster(_ renderer: SCNRenderer, at time: TimeInterval = 0.36) throws -> [UInt8] {
        let width = 360, height = 232
        let bounds = CGRect(x: 0, y: 0, width: width, height: height)
        let frame = renderer.snapshot(atTime: time, with: bounds.size, antialiasingMode: .none)
        let image = try XCTUnwrap(frame.cgImage(forProposedRect: nil, context: nil, hints: nil))
        let format = CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let surface = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                                              bytesPerRow: width * 4, space: space, bitmapInfo: format))
        surface.draw(image, in: bounds)
        let bytes = try XCTUnwrap(surface.data).assumingMemoryBound(to: UInt8.self)
        return Array(UnsafeBufferPointer(start: bytes, count: width * height * 4))
    }
}
