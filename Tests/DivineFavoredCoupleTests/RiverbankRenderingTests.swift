import AppKit
import Metal
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class RiverbankRenderingTests: XCTestCase {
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

    private func raster(_ renderer: SCNRenderer) throws -> [UInt8] {
        let width = 360, height = 232
        let bounds = CGRect(x: 0, y: 0, width: width, height: height)
        let frame = renderer.snapshot(atTime: 0.36, with: bounds.size, antialiasingMode: .none)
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
