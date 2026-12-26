import AppKit
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class RiverHabitatTests: XCTestCase {
    func testPlantingFollowsTheLoadedBedAndStaysOutOfStone() throws {
        let bank = try RainSet(.flute)
        let plants = try bank.required(RiverHabitat.meshName)
        let mesh = try XCTUnwrap(plants.geometry)
        let source = try XCTUnwrap(mesh.sources(for: .vertex).first)
        XCTAssertLessThan(source.vectorCount, 16_000)
        XCTAssertLessThan(mesh.elements.reduce(0) { $0 + $1.primitiveCount }, 20_000)
        XCTAssertEqual(mesh.elements.count, 5)
        XCTAssertEqual(mesh.materials.count, mesh.elements.count)
        XCTAssertEqual(mesh.sources(for: .normal).first?.vectorCount, source.vectorCount)
        XCTAssertEqual(mesh.sources(for: .texcoord).first?.vectorCount, source.vectorCount)
        let origin = try bank.required("ActorMark").simdWorldPosition
        let scale = bank.stage.metresPerUnit
        let datum = try bank.required("WaterReflectionDatum")
        let right = datum.simdWorldRight
        let away = simd_cross(SIMD3<Float>(0, 1, 0), right)
        let soil = try bank.required("Scoured_banks_and_river_bed")
        let stones = try ["Graded_shingle_and_emergent_boulders", "Rounded_ledge_stones"].map(bank.required)
        let water = try bank.required("Current_around_shoals")
        let options: [String: Any] = [
            SCNHitTestOption.backFaceCulling.rawValue: false,
            SCNHitTestOption.searchMode.rawValue: SCNHitTestSearchMode.closest.rawValue
        ]
        // Compare against the original USD authoring coordinates as well
        // as the assembled chapter. SceneKit's world-space hit depth varies
        // after the chapter is scaled, including on the unmodified bank.
        let usd = try RainSet.load("FluteBank").rootNode
        let terrain = try XCTUnwrap(usd.childNode(withName: "Scoured_banks_and_river_bed", recursively: true))
        let mark = try XCTUnwrap(usd.childNode(withName: "ActorMark", recursively: true))
        let waterline = try XCTUnwrap(usd.childNode(withName: "WaterReflectionDatum", recursively: true))
        let vertices = try coordinates(of: source)
        for stand in RiverHabitat.stands {
            let target = origin + scale * (stand.along * right + stand.inland * away)
            func surface(_ node: SCNNode) -> SIMD3<Float>? {
                let high = node.simdConvertPosition(target + [0, 2, 0], from: nil)
                let low = node.simdConvertPosition(target - [0, 1, 0], from: nil)
                return node.hitTestWithSegment(from: SCNVector3(high), to: SCNVector3(low),
                                               options: options).first?.simdWorldCoordinates
            }
            let base = try XCTUnwrap(surface(soil))
            for stone in stones {
                if let rock = surface(stone) { XCTAssertLessThan(rock.y, base.y) }
            }
            if let stream = surface(water) {
                XCTAssertLessThan(stream.y - base.y, stand.rush ? 0.10 : 0.0)
            }
            let u = waterline.simdWorldRight
            let at = mark.simdWorldPosition + stand.along * u + stand.inland * simd_cross(SIMD3<Float>(0, 1, 0), u)
            let high = terrain.simdConvertPosition(at + [0, 2, 0], from: nil)
            let low = terrain.simdConvertPosition(at - [0, 1, 0], from: nil)
            let authored = try XCTUnwrap(terrain.hitTestWithSegment(from: SCNVector3(high), to: SCNVector3(low),
                                                                    options: options).first)
            let root = authored.simdWorldCoordinates - SIMD3<Float>(0, 0.009, 0)
            let foot = plants.simdConvertPosition(root, to: nil)
            XCTAssertLessThan(foot.y, base.y)
            XCTAssertGreaterThan(foot.y + 0.025, base.y)
            XCTAssertLessThan(abs(foot.x - base.x) + abs(foot.z - base.z), 0.0001)
            // The first leaf straddles the buried root, even at the water's edge.
            let distance = vertices.indices.dropLast(2).reduce(Float.infinity) { best, index in
                let centre = (vertices[index] + vertices[index + 2]) * 0.5
                return min(best, simd_distance(centre, root))
            }
            XCTAssertLessThan(distance, 0.0001, "Plant drifted at \(stand.along), \(stand.inland)")
            XCTAssertGreaterThan(simd_distance(origin, base), 0.8)
        }
    }

    private func coordinates(of source: SCNGeometrySource) throws -> [SIMD3<Float>] {
        guard source.componentsPerVector == 3, source.usesFloatComponents, source.bytesPerComponent == 4,
              source.dataStride >= 12, source.vectorCount > 0, source.dataOffset >= 0,
              source.dataOffset + (source.vectorCount - 1) * source.dataStride + 12 <= source.data.count
        else { throw StageAssetError.missing("溪畔植物顶点") }
        return source.data.withUnsafeBytes { data in
            (0..<source.vectorCount).map { i in
                let start = source.dataOffset + i * source.dataStride
                return SIMD3(data.loadUnaligned(fromByteOffset: start, as: Float.self),
                             data.loadUnaligned(fromByteOffset: start + 4, as: Float.self),
                             data.loadUnaligned(fromByteOffset: start + 8, as: Float.self))
            }
        }
    }

    func testSpikesUseTheWaterClockAndRestoreAfterClayInspection() throws {
        let bank = try RainSet(.flute)
        let river = try XCTUnwrap(bank.river)
        let mesh = try XCTUnwrap(bank.required(RiverHabitat.meshName).geometry)
        let originals = mesh.materials
        bank.setClay(true)
        XCTAssertTrue(river.reflection.isHidden)
        XCTAssertFalse(mesh.firstMaterial === originals.first)
        river.stage(reducedMotion: true)
        bank.setClay(false)
        XCTAssertFalse(river.reflection.isHidden)
        for (material, original) in zip(mesh.materials, originals) {
            XCTAssertTrue(material === original)
            let geometry = try XCTUnwrap(material.shaderModifiers?[.geometry])
            XCTAssertTrue(geometry.contains("riverMotion"))
            XCTAssertTrue(geometry.contains("axisLevel"))
            XCTAssertTrue(try XCTUnwrap(material.shaderModifiers?[.fragment]).contains("exposeMirror"))
            XCTAssertEqual((material.value(forKey: "riverMotion") as? NSNumber)?.floatValue, 0)
        }
        river.stage(reducedMotion: false)
        for material in originals {
            XCTAssertEqual((material.value(forKey: "riverMotion") as? NSNumber)?.floatValue, 1)
        }
    }
}
