import AppKit
import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

/// Hole order in the riverbank pose. With the near hand turned around the tube,
/// the index finger precedes the ring finger on each hand.
let fluteFingersFromMouthpiece = ["index_1_R", "middle_1_R", "ring_1_R", "index_1_L", "middle_1_L", "ring_1_L"]

/// Count distinct colour triples in the sampled BGRA pixels. Alpha does not contribute.
func sampledColorCount(in bgra: [UInt8], byteStride: Int) -> Int {
    var colors = Set<SIMD3<UInt8>>()
    for offset in stride(from: 0, to: bgra.count - 4, by: byteStride) {
        colors.insert(SIMD3(bgra[offset], bgra[offset + 1], bgra[offset + 2]))
    }
    return colors.count
}

@MainActor
func loadBundledCourt(_ state:RenderState,_ renderer:MetalRenderer,_ device:MTLDevice) throws {
    // Exercise the shipped practice court even on a developer machine with a
    // Documents pack installed. Both the pack and its textures are real bundle files.
    let root = try XCTUnwrap(AppResources.bundle.resourceURL)
    let directory = AssetPackPathFinder.buildPackPath(
      baseURL: root, packId: AssetConfig.ScenePack.packId,
      version: AssetConfig.ScenePack.version)
    let pack = try JSONDecoder().decode(
      SceneAssetPack.self, from: Data(contentsOf: directory.appendingPathComponent("scene.json")))
    XCTAssertTrue(pack.validate().isEmpty)
    state.applyScenePack(
      result: SceneLoadResult(pack: pack, source: .bundle, loadTimeMillis: 0),
      packPath: directory, textureManager: renderer.textures)
    state.initialize3DCharacter(with: device)
}

/// Apply the same missing-texture, clipping and tonal checks to a live view or a scene render.
@MainActor
func inspectStageFrame(_ shot: NSImage, named name: String) throws -> [UInt8] {
    let image = try XCTUnwrap(shot.cgImage(forProposedRect: nil, context: nil, hints: nil))
    let width = 160, height = 96
    let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                                           bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                                           bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
    context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
    let data = try XCTUnwrap(context.data).assumingMemoryBound(to: UInt8.self)
    var rgb: [UInt8] = []
    var missing = 0, clipped = 0
    for i in stride(from: 0, to: width * height * 4, by: 4) {
        let r = data[i], g = data[i + 1], b = data[i + 2]
        rgb.append(contentsOf: [r, g, b])
        if r > 220 && g < 45 && b > 220 { missing += 1 }
        if min(r, g, b) > 250 { clipped += 1 }
    }
    XCTAssertLessThan(missing, 4, "Missing material in \(name)")
    XCTAssertLessThan(clipped, width * height / 40, "Clipped white silk or lighting in \(name)")
    XCTAssertGreaterThan(Set(rgb).count, 78, "No tonal range in \(name)")
    if let output = ProcessInfo.processInfo.environment["DFC_CHARACTER_EVIDENCE"] {
        let folder = URL(fileURLWithPath: output, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let png = try XCTUnwrap(NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:]))
        try png.write(to: folder.appendingPathComponent(name + ".png"), options: .atomic)
    }
    return rgb
}
