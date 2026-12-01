import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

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
