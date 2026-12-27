import AppKit
import Metal
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class WanqingRenderingTests: XCTestCase {
    func testChapterScalesTheActorAndContactMarksOnceAndKeepsTheCameraRigid() throws {
        for stage: RainStageSet in [.hut, .flute] {
            let set = try RainSet(stage)
            let actor = try XCTUnwrap(set.actor)
            let mark = try set.required("ActorMark")
            for node in [actor, mark] {
                let world = node.simdWorldTransform
                for axis in [world.columns.0, world.columns.1, world.columns.2] {
                    XCTAssertEqual(simd_length(axis) * 1.66513, 1.69, accuracy: 0.00001, stage.rawValue)
                }
            }
            XCTAssertLessThan(simd_distance(actor.simdWorldPosition, mark.simdWorldPosition), 0.00001)
            let eyes = try set.material("Fitted_eyes_and_tear_film", below: actor)
            let fill = try XCTUnwrap(eyes.value(forKey: "fillPosition") as? NSValue)
            let position = SIMD3<Float>(fill.scnVector3Value)
            let lights = set.scene.rootNode.childNodes { node, _ in node.light?.type == .spot }
            XCTAssertTrue(lights.contains { simd_distance($0.simdWorldPosition, position) < 0.00001 })
            if let river = set.river {
                let bed = try XCTUnwrap(set.scene.rootNode.childNodes { node, _ in
                    node.geometry?.name == "Scoured_banks_and_river_bed"
                }.first)
                let base = try XCTUnwrap(bed.geometry?.firstMaterial)
                let axis = try XCTUnwrap(base.value(forKey: "axisLevel") as? NSValue)
                let span = try XCTUnwrap(base.value(forKey: "extentXZ") as? NSValue)
                let centre = SIMD3<Float>(Float(span.scnVector4Value.x), Float(axis.scnVector3Value.z), Float(span.scnVector4Value.y))
                XCTAssertLessThan(simd_distance(river.reflection.simdWorldPosition, centre), 0.00001)
            }
            try set.pose(.frame(.meal, paper: false, throughHandset: false, flute: stage == .flute),
                         yaw: 0, elevation: 0, zoom: 1)
            XCTAssertEqual(simd_length(set.camera.simdWorldTransform.columns.1), 1, accuracy: 0.00001)
        }
    }

    func testPalmAndNailSurfaceChannelsSurviveCloseupsAndClayInspection() throws {
        for stage in RainStageSet.allCases {
            let set = try RainSet(stage)
            let materials: [String] = switch stage {
            case .rental, .landing: ["ChenHand_skin", "ChenHand_nail", "Chen_cuff"]
            case .hut: ["QingranHand_skin", "QingranHand_nail", "Shelter_wrist", "Shelter_knee"]
            case .flute: ["QingranHand_skin", "QingranHand_nail"]
            }
            for name in materials {
                let original = try set.material(name, below: set.scene.rootNode)
                let maps = [original.diffuse, original.normal, original.roughness]
                let images = try maps.map { try XCTUnwrap($0.contents as? URL, "\(stage) \(name)") }
                XCTAssertEqual(Set(images).count, 3, "\(stage) \(name)")
                XCTAssertEqual(original.roughness.textureComponents, .red, name)
                for map in maps {
                    XCTAssertEqual(map.mipFilter, .linear)
                    XCTAssertEqual(map.mappingChannel, 0)
                }
                set.setClay(true)
                set.setClay(false)
                let restored = try set.material(name, below: set.scene.rootNode)
                XCTAssertTrue(restored === original)
            }
        }
    }

    func testBoundHandsKeepTheirSubdividedSurfacesAndNailPlates() throws {
        for stage: RainStageSet in [.hut, .flute] {
            let set = try RainSet(stage)
            let actor = try XCTUnwrap(set.actor)
            let nodes = actor.childNodes { node, _ in node.geometry != nil }
            let poses = stage == .hut ? ["Storm", "Bed", "Await", "Taking", "Rinse"] : ["Playing"]
            // The wrist template has 1,693 quads. One subdivision for the hut,
            // two for the close view of the instrument. SceneKit retains the USD polygons.
            let quads = 1_693 * (stage == .hut ? 4 : 16)
            for pose in poses {
                for side in ["L", "R"] {
                    let name = "\(pose)_hand_\(side)"
                    let node = try XCTUnwrap(nodes.first { $0.geometry?.name == name }, name)
                    let surface = try XCTUnwrap(node.geometry)
                    let skin = try XCTUnwrap(node.skinner, name)
                    let count = try XCTUnwrap(surface.sources(for: .vertex).first?.vectorCount)
                    XCTAssertEqual(surface.elements.map(\.primitiveType), [.polygon], name)
                    XCTAssertEqual(surface.elements.map(\.primitiveCount), [quads], name)
                    let injured = stage == .hut && side == "R"
                    XCTAssertEqual(surface.firstMaterial?.name, injured ? "Shelter_wrist" : "QingranHand_skin", name)
                    XCTAssertEqual(skin.boneWeights.vectorCount, count, name)
                    XCTAssertEqual(skin.boneIndices.vectorCount, count, name)
                    let plates = nodes.filter { $0.geometry?.name?.hasPrefix(name + "_nail_") == true }
                    XCTAssertEqual(plates.count, 5, name)
                    XCTAssertTrue(plates.allSatisfy { $0.skinner != nil }, name)
                }
            }
        }
    }

    func testPorcelainWetHempAndSilkRetainTheirIndependentRoughnessAfterImport() throws {
        for stage: RainStageSet in [.hut, .flute] {
            let set = try RainSet(stage)
            let actor = try XCTUnwrap(set.actor)
            let finishes = stage == .hut
                ? ["Washed_hemp", "Pieced_hemp", "Faded_hemp", "Shelter_wrist", "Shelter_knee"]
                : ["Silk_Moon", "Silk_River", "Silk_Mist", "Silk_brocade",
                   "River_gauze", "Smoked_bamboo", "Dark_ferrule", "Thread_winding", "Chased_silver"]
            for name in ["Complexion", "Complexion_body", "Satin_forelocks", "Tapered_sidelocks", "Combed_black_hair", "Brushed_sable"] + finishes {
                let material = try set.material(name, below: actor)
                let roughness = material.roughness
                let context = "\(stage) \(name)"
                XCTAssertEqual(roughness.textureComponents, .red, context)
                XCTAssertEqual(roughness.mappingChannel, material.normal.mappingChannel, context)
                XCTAssertEqual(roughness.mipFilter, .linear, context)
                let field = try XCTUnwrap(roughness.contents as? URL, context)
                let normal = try XCTUnwrap(material.normal.contents as? URL, context)
                let albedo = try XCTUnwrap(material.diffuse.contents as? URL, context)
                XCTAssertNotEqual(field, normal, context)
                XCTAssertNotEqual(field, albedo, context)
                XCTAssertNotEqual(normal, albedo, context)
                let names = [
                    "Complexion": "Porcelain", "Complexion_body": "Nape", "Satin_forelocks": "Forelock",
                    "Tapered_sidelocks": "Forelock", "Combed_black_hair": "InkStrands", "Brushed_sable": "BrowArc",
                    "Washed_hemp": "RainHemp", "Pieced_hemp": "RainPatch", "Faded_hemp": "RainLining",
                    "Shelter_wrist": "QingranHandPalm", "Shelter_knee": "Shelterknee",
                    "Silk_Moon": "Moon", "Silk_River": "River", "Silk_Mist": "Mist", "Silk_brocade": "Silkbrocade",
                    "River_gauze": "Rivergauze", "Smoked_bamboo": "Smokedbamboo", "Dark_ferrule": "Darkferrule",
                    "Thread_winding": "Threadwinding", "Chased_silver": "ChasedSilver"
                ]
                try checkMap(roughness, in: stage == .hut ? "Qingran.usdc" : "QingranFlute.usdc",
                             named: XCTUnwrap(names[name], context) + "Roughness")
            }
        }
    }

    func testCavityMapFollowsOnlyTheSculptedFaceAcrossClayAndColour() throws {
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "SkinResponse", withExtension: "png"))
        let image = try XCTUnwrap(NSImage(contentsOf: url)?.representations.first)
        XCTAssertEqual([image.pixelsWide, image.pixelsHigh], [2048, 2048])
        for location: RainStageSet in [.hut, .flute] {
            let set = try RainSet(location)
            let actor = try XCTUnwrap(set.actor)
            let face = try set.material("Complexion", below: actor)
            let neck = try set.material("Complexion_body", below: actor)
            let map = try XCTUnwrap(face.value(forKey: "skinResponse") as? SCNMaterialProperty)
            let fill = try XCTUnwrap(face.value(forKey: "fillPosition") as? NSValue)
            let eye = try set.material("Fitted_eyes_and_tear_film", below: actor)
            let reflection = try XCTUnwrap(eye.value(forKey: "fillPosition") as? NSValue)
            XCTAssertEqual(SIMD3<Float>(fill.scnVector3Value), SIMD3<Float>(reflection.scnVector3Value))
            XCTAssertEqual(map.contents as? URL, url)
            XCTAssertEqual(map.mappingChannel, face.diffuse.mappingChannel)
            XCTAssertEqual(map.mipFilter, .linear)
            XCTAssertFalse(try XCTUnwrap(neck.shaderModifiers?[.fragment]).contains("skinResponse"))
            set.setClay(true)
            set.setClay(false)
            let restored = try set.material("Complexion", below: actor)
            XCTAssertTrue(restored === face)
            XCTAssertTrue(restored.value(forKey: "skinResponse") as? SCNMaterialProperty === map)
        }
    }

    func testGauzeUsesOneCoverageMapAndKeepsTheLiningOpaqueInClay() throws {
        let set = try RainSet(.flute)
        let actor = try XCTUnwrap(set.actor)
        let shell = try XCTUnwrap(actor.childNodes { node, _ in node.geometry?.name == "Tailored_sheer" }.first?.geometry)
        let lining = try XCTUnwrap(actor.childNodes { node, _ in node.geometry?.name == "Tailored_skirt" }.first?.geometry)
        let silk = try XCTUnwrap(shell.firstMaterial)
        let opaque = try XCTUnwrap(lining.firstMaterial)
        let atlas = try XCTUnwrap(silk.diffuse.contents as? URL)
        XCTAssertEqual(silk.name, "Silk_River")
        XCTAssertEqual(opaque.name, "Silk_Ink")
        XCTAssertEqual(silk.transparent.contents as? NSColor, .white)
        XCTAssertEqual(silk.transparencyMode, .aOne)
        XCTAssertTrue(silk.isDoubleSided)
        set.setClay(true)
        let masked = try XCTUnwrap(shell.firstMaterial)
        XCTAssertEqual(masked.transparent.contents as? URL, atlas)
        XCTAssertEqual(masked.transparent.mappingChannel, silk.diffuse.mappingChannel)
        XCTAssertEqual(masked.transparent.mipFilter, .linear)
        XCTAssertNil(lining.firstMaterial?.transparent.contents as? URL)
        set.setClay(false)
        XCTAssertTrue(shell.firstMaterial === silk)
        XCTAssertTrue(lining.firstMaterial === opaque)
    }

    func testFourSilkDropsKeepTheirMasksThroughTheClayView() throws {
        let set = try RainSet(.flute)
        let actor = try XCTUnwrap(set.actor)
        let profiles = Set(["Blue_tassel", "Silver_tassel"])
        let nodes = actor.childNodes { node, _ in
            guard let name = node.geometry?.firstMaterial?.name else { return false }
            return profiles.contains(name)
        }
        XCTAssertEqual(nodes.count, 4)
        let drops = try nodes.map { node -> (SCNGeometry, SCNMaterial, URL) in
            let mesh = try XCTUnwrap(node.geometry)
            let dye = try XCTUnwrap(mesh.firstMaterial)
            let url = try XCTUnwrap(dye.diffuse.contents as? URL)
            XCTAssertNotNil(node.skinner)
            XCTAssertEqual(mesh.sources(for: .texcoord).count, 1)
            XCTAssertFalse(dye.writesToDepthBuffer)
            XCTAssertEqual(dye.transparencyMode, .aOne)
            XCTAssertTrue(dye.isDoubleSided)
            XCTAssertEqual(node.renderingOrder, 1)
            XCTAssertEqual(dye.diffuse.mipFilter, .none)
            return (mesh, dye, url)
        }
        XCTAssertEqual(Set(drops.compactMap { $0.1.name }), profiles)
        set.setClay(true)
        for (mesh, _, url) in drops {
            let mask = try XCTUnwrap(mesh.firstMaterial)
            XCTAssertEqual(mask.transparent.contents as? URL, url)
            XCTAssertFalse(mask.writesToDepthBuffer)
        }
        set.setClay(false)
        for (mesh, dye, _) in drops { XCTAssertTrue(mesh.firstMaterial === dye) }
    }

    func testHempContactFollowsTheSkinnedVerticesAcrossWeaveSeamsAndClayChanges() throws {
        let hut = try RainSet(.hut)
        let actor = try XCTUnwrap(hut.actor)
        let garments = actor.childNodes { node, _ in
            node.geometry?.materials.contains { ["Washed_hemp", "Faded_hemp"].contains($0.name ?? "") } == true
        }.compactMap(\.geometry)
        XCTAssertEqual(garments.count, 28)
        XCTAssertEqual(garments.filter { $0.name == "Kneeling_folds" }.count, 1)
        XCTAssertEqual(garments.filter { $0.name == "Flight_overskirt" }.count, 1)
        let cloth = try garments.map { try XCTUnwrap($0.firstMaterial) }
        for clay in [false, true, false] {
            hut.setClay(clay)
            for (mesh, original) in zip(garments, cloth) {
                let label = try XCTUnwrap(mesh.name)
                let material = try XCTUnwrap(mesh.firstMaterial, label)
                let charts = mesh.sources(for: .texcoord)
                let vertices = try XCTUnwrap(mesh.sources(for: .vertex).first, label)
                XCTAssertEqual(charts.count, 2, label)
                XCTAssertGreaterThan(try XCTUnwrap(charts.first).vectorCount, vertices.vectorCount, label)
                XCTAssertEqual(charts.last?.vectorCount, vertices.vectorCount, label)
                XCTAssertEqual(material === original, !clay, label)
                XCTAssertEqual(material.shaderModifiers?[.geometry] != nil, !clay, label)
                XCTAssertEqual(material.shaderModifiers?[.surface] != nil, !clay, label)
                if !clay {
                    for map in [material.diffuse, material.normal, material.roughness] {
                        XCTAssertTrue(map.contents is URL, label)
                        XCTAssertEqual(map.mappingChannel, 0, label)
                    }
                }
            }
        }

        // A legacy single-chart mesh must fail before its shader can sample UV1.
        let source = try XCTUnwrap(garments.first)
        let vertices = try XCTUnwrap(source.sources(for: .vertex).first)
        let weave = try XCTUnwrap(source.sources(for: .texcoord).first)
        let legacy = SCNGeometry(sources: [vertices, weave], elements: [])
        let material = try XCTUnwrap(source.firstMaterial?.copy() as? SCNMaterial)
        material.shaderModifiers = nil
        XCTAssertThrowsError(try RainCloth.hemp.prepare(material, on: legacy)) { error in
            guard case StageAssetError.missing = error else { return XCTFail("Unexpected cloth error \(error)") }
        }
        XCTAssertNil(material.shaderModifiers)
    }

    func testWardrobeAndHandPropsAreRestoredOnReverseAndBranchChanges() throws {
        let hut = try RainSet(.hut)
        let player = try XCTUnwrap(hut.performance)
        let actor = try XCTUnwrap(hut.actor)
        let film = try hut.material("Complexion", below: actor).clearCoat
        let meshes = actor.childNodes { node, _ in node.geometry != nil }
        let groups = ["Storm_", "Flight_", "Kneeling_", "Rinse_", "Bed_", "Upright_", "Supper_", "Await_", "Taking_", "HeldChopstick"]
        let folded: Set<String> = ["Storm_gathered_skirt", "Storm_knee", "Storm_patched_hem", "Storm_Rain_locks"]
        XCTAssertTrue(folded.isSubset(of: Set(meshes.compactMap { $0.geometry?.name })))
        let runoff = try XCTUnwrap(hut.required("RainLip").particleSystems?.first)
        let water = try hut.material("Rainwater", below: hut.required("Waterline"))
        let knees = meshes.filter { $0.geometry?.firstMaterial?.name == "Shelter_knee" }
        XCTAssertEqual(knees.compactMap { $0.geometry?.name }.sorted(), ["Bed_knee", "Storm_knee"])
        XCTAssertTrue(knees.allSatisfy { $0.skinner != nil })
        let face = try XCTUnwrap(meshes.first { $0.geometry?.name == "Qingran_complexion" }?.morpher)
        let pain = try XCTUnwrap(face.targets.firstIndex { $0.name == "Pain" })
        let speech = try XCTUnwrap(face.targets.firstIndex { $0.name == "Speak" })
        let drip = try XCTUnwrap(hut.required("Drip").particleSystems?.first)
        let rain = try XCTUnwrap(hut.required("ForestRain").particleSystems?.first)
        let steam = try XCTUnwrap(hut.required("RiceSteam").particleSystems?.first)
        let answer = try hut.required("MealConsent")
        XCTAssertNotNil(steam.particleImage)
        XCTAssertNotNil(rain.particleImage)
        XCTAssertNotNil(runoff.particleImage)
        let wolves = try (0..<5).map { try hut.required("Wolf" + String($0)) }
        for wolf in wolves {
            let coat = try XCTUnwrap(wolf.childNodes { node, _ in node.morpher != nil }.first)
            let chest = try XCTUnwrap(coat.morpher)
            let basis = try XCTUnwrap(coat.geometry)
            for mesh in [basis] + chest.targets {
                let normals = try XCTUnwrap(mesh.sources(for: .normal).first)
                XCTAssertEqual(normals.vectorCount, mesh.sources(for: .vertex).first?.vectorCount)
            }
            XCTAssertEqual(chest.targets.compactMap(\.name), ["Inhale"])
            XCTAssertNotNil(coat.action(forKey: "breathing"))
        }
        for name in ["DoorSeal", "RafterSeal", "WindowSeal", "ElmStool", "WoodenBed", "HotMeal"] {
            XCTAssertFalse(try hut.required(name).childNodes.isEmpty, name)
        }
        func assertPose(_ moment: RentalMoment, mark: String, visible: Set<String>, reduced: Bool) throws {
            player.stage(moment, reducedMotion: reduced)
            let leaking = moment == .leak
            let outside = moment == .wolves || moment == .warning
            let lifting = moment == .reply(.gesture)
            let wetness: CGFloat = switch moment {
            case .leak: 1
            case .repaired: 0.72
            case .wolves, .warning: 0.91
            case .safe: 0.78
            default: 0.23
            }
            XCTAssertEqual(film.intensity, wetness, accuracy: 1e-5)
            XCTAssertEqual(try hut.required("DoorLatch").isHidden, moment != .safe)
            XCTAssertEqual(try hut.required("PorchLight").isHidden, !outside)
            XCTAssertEqual(runoff.birthRate > 0, outside && !reduced)
            let flow = try XCTUnwrap(water.value(forKey: "washTimeScale") as? NSNumber)
            XCTAssertEqual(flow.floatValue, outside && !reduced ? 1 : 0)
            XCTAssertEqual(try hut.required("Mended").isHidden, leaking)
            XCTAssertEqual(try hut.required("Leaking").isHidden, !leaking)
            XCTAssertEqual(try hut.required("UnderBedContact").isHidden, moment != .repaired)
            XCTAssertEqual(try hut.required("FoldedClothes").isHidden, leaking)
            XCTAssertEqual(try hut.required("MealChopsticks").isHidden, lifting)
            XCTAssertEqual(try hut.required("HotMeal").isHidden, outside || moment == .safe)
            XCTAssertEqual(try hut.required("WashBasin").isHidden, !outside && moment != .safe)
            XCTAssertEqual(steam.birthRate > 0, !reduced && (moment == .meal || lifting))
            XCTAssertEqual(answer.isHidden, moment != .reply(.voice) && !lifting)
            XCTAssertEqual(rain.birthRate > 0, !reduced)
            XCTAssertEqual(drip.birthRate > 0, leaking && !reduced)
            XCTAssertTrue(wolves.allSatisfy { $0.isHidden == !outside && $0.isPaused == (!outside || reduced) })
            XCTAssertEqual(simd_distance(actor.simdWorldPosition, try hut.required(mark).simdWorldPosition), 0, accuracy: 0.00001)
            for group in groups {
                let parts = meshes.filter { $0.geometry?.name?.hasPrefix(group) == true }
                XCTAssertFalse(parts.isEmpty, group)
                for part in parts {
                    let name = try XCTUnwrap(part.geometry?.name)
                    let atDoor = moment == .safe && !reduced
                    let shared = (outside && folded.contains(name))
                        || (atDoor && (name == "Storm_Rain_locks" || name.hasPrefix("Flight_shoe_")))
                    XCTAssertEqual(part.isHidden, !shared && !visible.contains(group), "\(moment), \(name)")
                }
            }
            XCTAssertEqual(face.weight(forTargetAt: pain) > 0, leaking || moment == .repaired || outside || moment == .safe)
            let before = face.weight(forTargetAt: pain)
            hut.articulate(1)
            XCTAssertEqual(face.weight(forTargetAt: speech), 1)
            hut.articulate(0)
            XCTAssertEqual(face.weight(forTargetAt: speech), 0)
            XCTAssertEqual(face.weight(forTargetAt: pain), before)
        }
        let waiting: Set<String> = ["Upright_", "Supper_", "Await_"]
        for reduced in [false, true] {
            // A saved game can enter directly at the forest or return to the other dinner branch.
            try assertPose(.wolves, mark: "WashMark", visible: ["Rinse_", "Upright_"], reduced: reduced)
            try assertPose(.warning, mark: "WashMark", visible: ["Rinse_", "Upright_"], reduced: reduced)
            try assertPose(.safe, mark: "RefugeMark", visible: reduced ? ["Storm_", "Upright_"]
                           : ["Rinse_", "Kneeling_", "Upright_"], reduced: reduced)
            try assertPose(.reply(.gesture), mark: "ActorMark",
                           visible: ["Upright_", "Supper_", "Taking_", "HeldChopstick"], reduced: reduced)
            try assertPose(.reply(.voice), mark: "ActorMark", visible: waiting, reduced: reduced)
            try assertPose(.repaired, mark: "BedMark", visible: ["Bed_"], reduced: reduced)
            try assertPose(.leak, mark: "MatMark", visible: ["Storm_", "Upright_"], reduced: reduced)
            try assertPose(.meal, mark: "ActorMark", visible: waiting, reduced: reduced)
        }
    }

    func testRainLocksDryByTheFireAndReturnOutside() throws {
        let hut = try RainSet(.hut)
        let actor = try XCTUnwrap(hut.actor)
        let player = try XCTUnwrap(hut.performance)
        let locks = actor.childNodes { node, _ in node.geometry?.name == "Storm_Rain_locks" }
        XCTAssertEqual(locks.count, 1)
        let wet = try XCTUnwrap(locks.first)
        let brow = try XCTUnwrap(actor.childNodes { node, _ in node.geometry?.name == "Brush_brow_L" }.first)
        XCTAssertGreaterThan(wet.renderingOrder, brow.renderingOrder)
        let mesh = try XCTUnwrap(wet.geometry)
        let original = try XCTUnwrap(mesh.firstMaterial)
        let atlas = try XCTUnwrap(original.diffuse.contents as? URL)
        XCTAssertEqual(original.name, "Satin_forelocks")
        XCTAssertEqual(mesh.elements.map(\.primitiveCount), [16 * 48 * 2])
        XCTAssertNotNil(wet.skinner)
        for clay in [false, true, false] {
            hut.setClay(clay)
            let finish = try XCTUnwrap(mesh.firstMaterial)
            XCTAssertTrue(finish.readsFromDepthBuffer)
            XCTAssertFalse(finish.writesToDepthBuffer)
            XCTAssertTrue(finish.isDoubleSided)
            if clay {
                XCTAssertEqual(finish.transparent.contents as? URL, atlas)
            } else {
                XCTAssertTrue(finish === original)
                XCTAssertNotNil(finish.shaderModifiers?[.surface])
                XCTAssertNotNil(finish.shaderModifiers?[.fragment])
            }
            for moment: RentalMoment in [.leak, .repaired, .meal, .reply(.voice), .reply(.gesture), .wolves, .warning, .safe, .meal, .leak] {
                player.stage(moment, reducedMotion: true)
                XCTAssertEqual(wet.isHidden, ![.leak, .wolves, .warning, .safe].contains(moment))
            }
        }
    }

    func testCrownOccludesDeeperCardsWhileTheFringePreservesTheBrows() throws {
        // These meshes use the same hair atlas. The name of the texture alone
        // cannot tell the closed crown apart from the ordered fringe.
        for stage: RainStageSet in [.hut, .flute] {
            let set = try RainSet(stage)
            let actor = try XCTUnwrap(set.actor)
            func mesh(_ name: String) throws -> SCNNode {
                let nodes = actor.childNodes { node, _ in node.geometry?.name == name }
                XCTAssertEqual(nodes.count, 1, name)
                return try XCTUnwrap(nodes.first, name)
            }
            let brows = try ["Brush_brow_R", "Brush_brow_L"].map { key in
                let node = try mesh(key)
                let source = try XCTUnwrap(node.geometry?.firstMaterial, key)
                XCTAssertEqual(source.name, "Brushed_sable")
                XCTAssertEqual(source.diffuse.mipFilter, .linear)
                XCTAssertEqual(source.normal.mipFilter, .linear)
                return (node, source)
            }
            let fringe = try mesh("Swept_forelocks")
            let crown = try mesh("Combed_crown")
            let temple = try mesh("Temple_sweep")
            let cards = try mesh("HairCards_LOD0_crown")
            let sidelocks = try mesh("Falling_sidelocks")
            let layers = ["HairCards_LOD0_back", "HairCards_LOD0_flyaways", "Layered_black_silk", "Inner_cascade"]
            let prefixes = stage == .hut ? ["Upright_", "Bed_"] : [""]
            let tails = try prefixes.flatMap { prefix in try layers.map { try mesh(prefix + $0) } }
            let eyes = try set.material("Fitted_eyes_and_tear_film", below: actor)
            let sky = try XCTUnwrap(eyes.value(forKey: "fillPosition") as? NSValue)
            let original = try tails.map { try XCTUnwrap($0.geometry?.firstMaterial) }
            for clay in [false, true, false] {
                set.setClay(clay)
                for (node, source) in zip(tails, original) {
                    let label = "\(stage) \(node.name ?? "unnamed") / clay \(clay)"
                    let material = try XCTUnwrap(node.geometry?.firstMaterial, label)
                    XCTAssertTrue(material.readsFromDepthBuffer, label)
                    XCTAssertEqual(material.writesToDepthBuffer, stage == .hut, label)
                    XCTAssertNotNil(material.transparent.contents, label)
                    if clay {
                        XCTAssertNil(material.shaderModifiers?[.fragment], label)
                    } else {
                        XCTAssertTrue(material === source, label)
                        XCTAssertNotNil(material.shaderModifiers?[.fragment], label)
                        if stage == .flute {
                            XCTAssertEqual(material.value(forKey: "fillPosition") as? NSValue, sky, label)
                            for map in [material.diffuse, material.roughness, material.normal] {
                                XCTAssertGreaterThan(map.maxAnisotropy, 1, label)
                                XCTAssertEqual(map.mipFilter, .linear, label)
                            }
                        }
                    }
                }
                for (node, source) in brows {
                    let material = try XCTUnwrap(node.geometry?.firstMaterial)
                    XCTAssertTrue(material.isDoubleSided)
                    XCTAssertTrue(material.readsFromDepthBuffer)
                    XCTAssertFalse(material.writesToDepthBuffer)
                    if clay {
                        let atlas = try XCTUnwrap(source.diffuse.contents as? URL)
                        XCTAssertEqual(material.transparent.contents as? URL, atlas)
                    } else {
                        XCTAssertTrue(material === source)
                    }
                }
                for lock in [temple, fringe, cards, sidelocks] {
                    XCTAssertLessThan(crown.renderingOrder, lock.renderingOrder,
                                      "The undercoat must be behind partially transparent strands")
                }
                let locks = try XCTUnwrap(sidelocks.geometry)
                XCTAssertEqual(locks.elementCount, 2)
                XCTAssertEqual(locks.materials.count, 2)
                let tips = try XCTUnwrap(locks.materials.last)
                XCTAssertTrue(tips.isDoubleSided)
                XCTAssertTrue(tips.readsFromDepthBuffer)
                XCTAssertFalse(tips.writesToDepthBuffer)
                XCTAssertNotNil(tips.transparent.contents)
                if !clay {
                    XCTAssertEqual(tips.name, "Tapered_sidelocks")
                    XCTAssertNotNil(tips.shaderModifiers?[.fragment])
                    XCTAssertNotNil(tips.shaderModifiers?[.surface])
                }
                for node in [fringe, crown, cards, sidelocks, temple] {
                    let material = try XCTUnwrap(node.geometry?.firstMaterial)
                    let label = "\(stage) / \(node.name ?? "unnamed") / clay \(clay)"
                    XCTAssertTrue(material.isDoubleSided, label)
                    XCTAssertTrue(material.readsFromDepthBuffer, label)
                    XCTAssertEqual(material.writesToDepthBuffer, node !== fringe, label)
                    XCTAssertNotNil(material.transparent.contents, label)
                    let response = material.shaderModifiers?[.surface]
                    let swept = node === fringe || node === temple
                    XCTAssertEqual(response != nil, !clay && (node === sidelocks || swept), label)
                    if !clay && swept {
                        XCTAssertNotEqual(try XCTUnwrap(response), try XCTUnwrap(sidelocks.geometry?.firstMaterial?.shaderModifiers?[.surface]),
                                          "The fringe and the underlying lock have different light responses")
                    }
                    if !clay && node === temple {
                        let bangs = try XCTUnwrap(fringe.geometry?.firstMaterial?.shaderModifiers)
                        XCTAssertEqual(try XCTUnwrap(response), try XCTUnwrap(bangs[.surface]), label)
                        let coverage = try XCTUnwrap(material.shaderModifiers?[.fragment])
                        XCTAssertEqual(coverage, try XCTUnwrap(cards.geometry?.firstMaterial?.shaderModifiers?[.fragment]), label)
                        XCTAssertNotEqual(coverage, try XCTUnwrap(bangs[.fragment]), label)
                    }
                    if !clay {
                        XCTAssertEqual(material.name, "Satin_forelocks", label)
                        XCTAssertNotNil(material.shaderModifiers?[.fragment], label)
                    }
                }
            }
        }
    }

    func testPortraitMaterialsAndCameraSurviveClayInspectionAndOrbit() throws {
        let hut = try RainSet(.hut)
        let actor = try XCTUnwrap(hut.actor)
        let skin = try hut.material("Complexion", below: actor)
        let hemp = try hut.material("Washed_hemp", below: actor)
        let nape = try hut.material("Complexion_body", below: actor)
        let dry = try XCTUnwrap(nape.shaderModifiers?[.fragment])
        let wet = try XCTUnwrap(skin.shaderModifiers?[.fragment])
        XCTAssertTrue(wet.contains(dry), "Use the same skin response across the two UV islands")
        XCTAssertFalse(nape.clearCoat.contents is NSImage, "The face masks do not use the body's UVs")
        let fringe = try hut.required("Swept_forelocks")
        let lock = try hut.material("Satin_forelocks", below: fringe)
        let corneas = actor.childNodes { node, _ in node.geometry?.firstMaterial?.name == "Fitted_eyes_and_tear_film" }
        XCTAssertEqual(corneas.count, 2)
        for eye in corneas {
            let film = try XCTUnwrap(eye.geometry?.firstMaterial)
            XCTAssertNotNil(film.shaderModifiers?[.fragment])
            XCTAssertNotNil(film.value(forKey: "fillPosition") as? NSValue)
        }
        let dust = try XCTUnwrap(skin.multiply.contents as? NSImage)
        for field in [skin.clearCoat, skin.clearCoatNormal] {
            let rep = try XCTUnwrap((field.contents as? NSImage)?.representations.first)
            XCTAssertEqual(rep.pixelsWide, 2048)
            XCTAssertEqual(rep.pixelsHigh, 2048)
            XCTAssertEqual(field.mappingChannel, skin.diffuse.mappingChannel)
        }
        XCTAssertEqual(dust.representations.first?.pixelsWide, 2048)
        XCTAssertEqual(dust.representations.first?.pixelsHigh, 2048)
        XCTAssertNotNil(hemp.normal.contents)
        XCTAssertNotNil(lock.transparent.contents)
        XCTAssertTrue(lock.isDoubleSided)
        XCTAssertTrue(lock.readsFromDepthBuffer)
        XCTAssertFalse(lock.writesToDepthBuffer, "Fine locks must not punch holes in the brow")
        let shot = RainShot.frame(.reply(.voice), paper: false, throughHandset: false)
        try hut.pose(shot, yaw: 0, elevation: 0, zoom: 1)
        let expected = hut.camera.simdWorldTransform
        hut.setClay(true)
        XCTAssertThrowsError(try hut.material("Complexion", below: actor))
        for (yaw, elevation) in [(1.4, 0.6), (-1.3, -0.5), (0.1, 0.25)] {
            try hut.pose(shot, yaw: Float(yaw), elevation: Float(elevation), zoom: 1.5)
            XCTAssertEqual(hut.camera.simdWorldRight.y, 0, accuracy: 0.00001)
        }
        try hut.pose(shot, yaw: 0, elevation: 0, zoom: 1)
        for column in 0..<4 {
            XCTAssertLessThan(simd_distance(hut.camera.simdWorldTransform[column], expected[column]), 0.00001)
        }
        hut.setClay(false)
        XCTAssertTrue(try hut.material("Complexion", below: actor) === skin)
        XCTAssertTrue(try hut.material("Complexion_body", below: actor) === nape)
        XCTAssertTrue(try hut.material("Washed_hemp", below: actor) === hemp)
        XCTAssertTrue(try hut.material("Satin_forelocks", below: fringe) === lock)
        XCTAssertFalse(lock.writesToDepthBuffer)
    }

    func testHandsetReceivesFreshDrawsAcrossChapterAndFluteSwitches() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 1280, height: 800),
                                  options: [SCNView.Option.preferredRenderingAPI.rawValue: SCNRenderingAPI.metal.rawValue])
        view.autoenablesDefaultLighting = false
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.rental, .hut, .flute])
        let device = try XCTUnwrap(view.device)
        let queue = try XCTUnwrap(view.commandQueue)
        var previous: [UInt8]?
        var previousMip: [UInt8]?
        let shots = [("PhoneArrival", RentalMoment.leak, false, false), ("PhoneTable", .meal, false, false),
                     ("PhoneReply", .reply(.voice), false, true), ("PhoneUnderBed", .repaired, false, true),
                     ("PhoneFlute", .meal, true, false), ("PhoneWoods", .wolves, false, false),
                     ("PhoneWarning", .warning, false, false), ("PhoneRefuge", .safe, false, false)]
        for (name, moment, flute, active) in shots {
            try player.update(.init(moment: moment, active: active, inspecting: false, handset: true,
                                    clay: false, reducedMotion: true, flute: flute))
            let root = try XCTUnwrap(view.scene?.rootNode)
            let display = try XCTUnwrap(root.childNode(withName: "DisplayPixels", recursively: true))
            let nodes = display.childNodes { node, _ in node.geometry != nil && !node.isHidden }
            let screens = nodes.flatMap { $0.geometry?.materials ?? [] }.filter { $0.name == "ScreenPixels" }
            XCTAssertEqual(screens.count, 1)
            let screen = try XCTUnwrap(screens.first)
            let texture = try XCTUnwrap(screen.diffuse.contents as? MTLTexture)
            XCTAssertEqual(texture.pixelFormat, .bgra8Unorm_srgb)
            XCTAssertEqual(screen.diffuse.mipFilter, .linear)
            XCTAssertEqual(texture.width, 2080)
            XCTAssertEqual(texture.height, 960)
            XCTAssertEqual(texture.sampleCount, 1, "The screen must sample the resolved frame")
            XCTAssertEqual(texture.mipmapLevelCount, 12)
            let green = try handsetSamples(texture, level: 0, on: queue)
            XCTAssertGreaterThan(Set(green).count, 48, "Empty handset texture \(name)")
            if let previous {
                XCTAssertGreaterThan(zip(green, previous).count { abs(Int($0) - Int($1)) > 8 }, green.count / 4, name)
            }
            previous = green
            let mip = try handsetSamples(texture, level: 2, on: queue)
            XCTAssertGreaterThan(Set(mip).count, 48, "Missing downsampled image \(name)")
            if let previousMip {
                XCTAssertGreaterThan(zip(mip, previousMip).count { abs(Int($0) - Int($1)) > 8 }, mip.count / 4, name)
            }
            previousMip = mip
            if ProcessInfo.processInfo.environment["DFC_CHARACTER_EVIDENCE"] != nil {
                let renderer = SCNRenderer(device: device, options: nil)
                renderer.scene = view.scene
                renderer.pointOfView = view.pointOfView
                _ = try frame(renderer, named: name)
            }
        }
        try player.update(.init(moment: .home, active: false, inspecting: false, handset: true, clay: false, reducedMotion: true))
        let display = try XCTUnwrap(view.scene?.rootNode.childNode(withName: "DisplayPixels", recursively: true))
        let screen = display.childNodes { node, _ in node.geometry?.firstMaterial?.name == "ScreenPixels" }
        let pixels = try XCTUnwrap(screen.first?.geometry?.firstMaterial)
        XCTAssertTrue(pixels.diffuse.contents is NSImage)
        XCTAssertEqual(pixels.diffuse.mipFilter, .linear)
    }

    /// Read the production texture after the display pass on the SCNView's queue.
    private func handsetSamples(_ texture: MTLTexture, level: Int, on queue: MTLCommandQueue) throws -> [UInt8] {
        guard level >= 0, level < texture.mipmapLevelCount else { throw StageAssetError.missing("手机缩略图层 \(level)") }
        let width = texture.width >> level, height = texture.height >> level
        let row = width * 4
        let buffer = try XCTUnwrap(queue.device.makeBuffer(length: row * height, options: .storageModeShared))
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let blit = try XCTUnwrap(command.makeBlitCommandEncoder())
        blit.copy(from: texture, sourceSlice: 0, sourceLevel: level, sourceOrigin: MTLOrigin(),
                  sourceSize: MTLSize(width: width, height: height, depth: 1),
                  to: buffer, destinationOffset: 0, destinationBytesPerRow: row, destinationBytesPerImage: buffer.length)
        blit.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        XCTAssertEqual(command.status, .completed, "\(String(describing: command.error))")
        let bytes = buffer.contents().assumingMemoryBound(to: UInt8.self)
        return stride(from: 1, to: buffer.length, by: 76).map { bytes[$0] }
    }

    func testStoppedAndLiftedFingersFollowTheFullFlutePhraseAndLoop() throws {
        let bank = try RainSet(.flute)
        let player = try XCTUnwrap(bank.actor)
        let hands = player.childNodes { node, _ in
            node.geometry?.name?.hasPrefix("Playing_hand_") == true && node.skinner != nil
        }
        let hand = try XCTUnwrap(hands.first?.skinner)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = bank.scene
        renderer.pointOfView = bank.camera
        renderer.isPlaying = true
        renderer.autoenablesDefaultLighting = false
        try bank.pose(.frame(.meal, paper: false, throughHandset: false, flute: true), yaw: 0, elevation: 0, zoom: 1)

        // Follow the imported bones on a real skinned mesh. The two anchoring digits should never lift.
        let names = fluteFingersFromMouthpiece
        let digits = try names.map { name in try XCTUnwrap(hand.bones.first { $0.name == name }) }
        func sample(_ time: TimeInterval) -> [simd_quatf] {
            renderer.sceneTime = time
            _ = renderer.snapshot(atTime: time, with: .init(width: 360, height: 216), antialiasingMode: .none)
            return digits.map { $0.presentation.simdOrientation }
        }

        let closed = sample(0)
        let notes: [(TimeInterval, Set<Int>)] = [
            (1.42, [5]), (2.11, [4, 5]), (2.98, [2, 4, 5]), (5.41, [5]), (7.42, []),
            (12.52, [1, 2, 4, 5]), (19.22, []), (23.7, []), (26.9, [2, 4, 5])
        ]
        for (time, lifted) in notes {
            let pose = sample(time)
            for i in digits.indices {
                let angle = (pose[i] * closed[i].inverse).angle
                XCTAssertEqual(angle, lifted.contains(i) ? 0.163 : 0, accuracy: 0.005, "\(names[i]) at \(time)")
            }
        }
    }

    /// Follow the resolved URL into the actor's declared texture folder,
    /// or the byte range in the scenery package. Check the complete PNG.
    private func checkMap(_ field: SCNMaterialProperty, in archive: String, named stem: String,
                          squareSize: Int? = nil) throws {
        let url = try XCTUnwrap(field.contents as? URL)
        let png = Data([137, 80, 78, 71, 13, 10, 26, 10])
        let package: Data
        let offset: Int
        let size: Int
        if archive == "Qingran.usdc" || archive == "QingranFlute.usdc" {
            let dir = try XCTUnwrap(AppResources.bundle.resourceURL).appendingPathComponent("RainStage")
            let path = "textures/\(stem).png"
            let layer = dir.appendingPathComponent(archive)
            let records = try JSONDecoder().decode([String: [String: String]].self,
                from: Data(contentsOf: dir.appendingPathComponent("PortraitLayers.json")))
            let scene = try XCTUnwrap(records[layer.deletingPathExtension().lastPathComponent])
            XCTAssertEqual(url, dir.appendingPathComponent(path).resolvingSymlinksInPath())
            package = try Data(contentsOf: url, options: .mappedIfSafe)
            XCTAssertEqual(CharacterNativePackage.File.hash(package), try XCTUnwrap(scene[path]))
            offset = 0
            size = package.count
        } else {
            XCTAssertEqual(url.lastPathComponent, archive)
            let items = try XCTUnwrap(URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems)
            func integer(_ key: String) throws -> Int {
                let text = try XCTUnwrap(items.first { $0.name == key }?.value)
                return try XCTUnwrap(Int(text))
            }
            offset = try integer("offset")
            size = try integer("size")
            package = try Data(contentsOf: URL(fileURLWithPath: url.path), options: .mappedIfSafe)
            let name = Data("textures/\(stem).png".utf8)
            guard offset >= name.count, size >= 26, offset <= package.count - size else {
                return XCTFail("Invalid image range in \(archive)")
            }
            // The local ZIP member name precedes a length-prefixed extra field.
            let lower = max(0, offset - name.count - Int(UInt16.max))
            let header = try XCTUnwrap(package.range(of: name, options: .backwards, in: lower..<offset))
            let start = try XCTUnwrap(package.range(of: png, in: header.upperBound..<(offset + size)))
            XCTAssertEqual(start.lowerBound, offset, stem)
        }
        guard size >= 26 else { return XCTFail("Truncated PNG in \(archive)") }
        XCTAssertEqual(package[offset..<(offset + 8)], png)
        if let squareSize {
            // Check the PNG that SceneKit actually resolved.
            // A correct filename is not enough when the exporter resamples it.
            let ihdr = package[(offset + 12)..<(offset + 16)]
            XCTAssertEqual(ihdr, Data("IHDR".utf8))
            for start in [offset + 16, offset + 20] {
                let extent = package[start..<(start + 4)].reduce(0) { ($0 << 8) | Int($1) }
                XCTAssertEqual(extent, squareSize, "\(archive) / \(stem)")
            }
        }
        if archive == "Hut.usdz", stem.hasSuffix("Roughness") {
            XCTAssertEqual(package[offset + 24], 8, "Expected eight-bit samples in \(stem)")
            XCTAssertEqual(package[offset + 25], 0, "The roughness field should have one channel in \(stem)")
        }
        let end = Data([73, 69, 78, 68, 174, 66, 96, 130])
        let trailer = try XCTUnwrap(package.range(of: end, in: (offset + png.count)..<(offset + size)))
        XCTAssertEqual(trailer.upperBound - offset, size, stem)
    }

    func testRidgePinesKeepTheSameNeedlesWhenInspectingClay() throws {
        try checkPines(in: .flute, count: 68, bark: "Willow_bark")
    }

    func testMistPinesKeepTheSameNeedlesWhenInspectingClay() throws {
        try checkPines(in: .hut, count: 26, bark: "Bark")
    }

    private func checkPines(in stage: RainStageSet, count: Int, bark: String) throws {
        let set = try RainSet(stage)
        let trees = set.scene.rootNode.childNodes { node, _ in
            guard let name = node.geometry?.name else { return false }
            return name.hasPrefix("Distant_pine_") || name.hasPrefix("Near_pine_")
        }
        XCTAssertEqual(trees.count, count)
        let meshes = trees.compactMap(\.geometry)
        let foliage = try meshes.map { try XCTUnwrap($0.materials.last) }
        let atlas = try XCTUnwrap(foliage.first?.diffuse)
        try checkMap(atlas, in: stage.rawValue + ".usdz", named: "PinesprayAlbedo")
        let image = try XCTUnwrap(atlas.contents as? URL)
        for (mesh, spray) in zip(meshes, foliage) {
            XCTAssertEqual(mesh.materials.compactMap(\.name), [bark, "Pine_spray"])
            XCTAssertEqual(mesh.sources(for: .texcoord).count, 1)
            XCTAssertEqual(spray.diffuse.contents as? URL, image)
            XCTAssertEqual(spray.diffuse.mipFilter, .linear)
            XCTAssertEqual(spray.diffuse.mappingChannel, 0)
            XCTAssertEqual(spray.transparent.contents as? NSColor, NSColor.white)
            XCTAssertFalse(spray.writesToDepthBuffer)
            XCTAssertTrue(spray.readsFromDepthBuffer)
            XCTAssertTrue(spray.isDoubleSided)
        }
        set.setClay(true)
        for mesh in meshes {
            let clay = try XCTUnwrap(mesh.materials.last)
            XCTAssertTrue(clay.diffuse.contents is NSColor)
            XCTAssertEqual(clay.transparent.contents as? URL, image)
            XCTAssertEqual(clay.transparent.mipFilter, .linear)
            XCTAssertEqual(clay.transparent.mappingChannel, 0)
            XCTAssertFalse(clay.writesToDepthBuffer)
        }
        set.setClay(false)
        for (mesh, spray) in zip(meshes, foliage) {
            XCTAssertTrue(mesh.materials.last === spray)
        }
    }

    func testLeakingHutRetainsClayAndWaterMapsAfterInspection() throws {
        let room = try RainSet(.hut)
        let broken = try room.required("Leaking")
        for (name, stem) in [("Exposed_daub", "Exposeddaub"), ("Roof_seep", "Roofseep")] {
            let material = try room.material(name, below: broken)
            XCTAssertEqual(material.roughness.textureComponents, .red)
            for (field, suffix) in [(material.diffuse, "Albedo"), (material.normal, "Normal"), (material.roughness, "Roughness")] {
                try checkMap(field, in: "Hut.usdz", named: stem + suffix)
                XCTAssertEqual(field.mipFilter, .linear)
                XCTAssertEqual(field.mappingChannel, 0)
            }
            room.setClay(true)
            room.setClay(false)
            let restored = try room.material(name, below: broken)
            XCTAssertTrue(restored === material)
        }
    }

    func testServingUsesRegisteredMapsAndSingleAlphaContactShadows() throws {
        let room = try RainSet(.hut)
        let tray = try room.required("HotMeal")
        let names = ["Celadon", "Drawn_linen", "Leaf_blade", "Glazed_amber", "Roast_chestnut",
                     "Braised_skin", "Fish_skin", "Duck_glaze", "Roast_glaze", "Fish_broth", "Fin", "Aromatics", "Pearl_rice"]
        for name in names {
            let material = try room.material(name, below: tray)
            XCTAssertEqual(material.roughness.textureComponents, .red)
            for (layer, suffix) in [(material.normal, "Normal"), (material.diffuse, "Albedo"), (material.roughness, "Roughness")] {
                XCTAssertEqual(layer.mipFilter, .linear, name)
                XCTAssertEqual(layer.mappingChannel, 0, name)
                let stem = name.replacingOccurrences(of: "_", with: "")
                try checkMap(layer, in: "Hut.usdz", named: stem + suffix)
            }
        }
        let sticks = try room.required("MealChopsticks")
        let shadows = tray.childNodes { node, _ in node.geometry?.firstMaterial?.name == "Soft_contact" }
        XCTAssertEqual(shadows.count, 9)
        // SceneKit puts a transform between the mesh and its owner. Check which
        // shadows actually disappear when she takes the chopsticks.
        let pair = sticks.childNodes { node, _ in node.geometry?.firstMaterial?.name == "Soft_contact" }
        XCTAssertEqual(pair.count, 2)
        func visible(_ node: SCNNode) -> Bool {
            var current: SCNNode? = node
            while let ancestor = current {
                if ancestor.isHidden { return false }
                current = ancestor.parent
            }
            return true
        }
        let performance = try XCTUnwrap(room.performance)
        for (moment, count) in [(RentalMoment.meal, 9), (.reply(.gesture), 7), (.wolves, 0), (.meal, 9)] {
            performance.stage(moment, reducedMotion: true)
            XCTAssertEqual(shadows.filter(visible).count, count)
            XCTAssertEqual(pair.filter(visible).count, moment == .meal ? 2 : 0)
        }
        for node in shadows {
            let surface = try XCTUnwrap(node.geometry?.firstMaterial)
            XCTAssertEqual((surface.transparent.contents as? NSColor)?.alphaComponent, 1)
            XCTAssertTrue(surface.diffuse.contents is URL)
            XCTAssertFalse(surface.writesToDepthBuffer)
            XCTAssertFalse(node.castsShadow)
        }
    }

    func testTableDropsDescendAndResetForStillAndClearedShots() throws {
        let set = try RainSet(.hut)
        let stage = try XCTUnwrap(set.performance)
        let drops = try (0..<2).map { try set.required("GlazeDrop" + String($0)) }
        let rest = drops.map(\.simdPosition)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = set.scene
        renderer.pointOfView = set.camera
        renderer.isPlaying = true
        try set.pose(.frame(.meal, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        func draw(_ time: TimeInterval) -> [Float] {
            renderer.sceneTime = time
            _ = renderer.snapshot(atTime: time, with: .init(width: 360, height: 216), antialiasingMode: .none)
            return drops.map { $0.presentation.simdWorldPosition.y }
        }
        stage.stage(.meal, reducedMotion: false)
        _ = draw(0)
        let high = draw(0.46)
        stage.stage(.reply(.gesture), reducedMotion: false)
        let low = draw(2.32)
        for i in drops.indices {
            XCTAssertLessThan(low[i], high[i] - 0.003)
            XCTAssertEqual(drops[i].actionKeys.count, 1)
        }
        for (moment, reduced) in [(RentalMoment.meal, true), (.safe, false), (.wolves, false), (.leak, false)] {
            stage.stage(.meal, reducedMotion: false)
            stage.stage(moment, reducedMotion: reduced)
            for (drop, position) in zip(drops, rest) {
                XCTAssertFalse(drop.hasActions)
                XCTAssertEqual(drop.simdPosition, position)
                XCTAssertEqual(drop.simdScale, SIMD3(repeating: 1))
            }
        }
        let misplaced = try set.required("Amber0_2")
        misplaced.simdPosition = try set.required("Amber0_1").simdPosition
        XCTAssertThrowsError(try GlazeDrops(set))
    }

    func testLightFollowsAllThreeSpeechMeshesAndSurvivesClayInspection() throws {
        let hut = try RainSet(.hut)
        let actor = try XCTUnwrap(hut.actor)
        let player = try XCTUnwrap(hut.performance)
        let enamel = try hut.material("Enamel", below: actor)
        let tissue = try hut.material("Gums_and_tongue", below: actor)
        let bounce = try hut.required("TableReturn")
        XCTAssertTrue(bounce.parent === (try hut.required("HotMeal")))
        let speaking = actor.childNodes { node, _ in node.morpher?.targets.contains { $0.name == "Speak" } == true }
        XCTAssertEqual(Set(speaking.compactMap { $0.geometry?.name }), ["Teeth", "Qingran_complexion", "GumsTongue"])
        for moment: RentalMoment in [.leak, .repaired, .reply(.voice), .safe] {
            player.stage(moment, reducedMotion: true)
            for level in [0.0, 0.22, 0.59, 1.0, 0.0] {
                hut.setClay(level == 0.22)
                hut.articulate(level)
                let opening = try XCTUnwrap(enamel.value(forKey: "opening") as? NSNumber)
                XCTAssertEqual(opening.doubleValue, min(1, level * 1.5), accuracy: 0.0001)
                for node in speaking {
                    let motion = try XCTUnwrap(node.morpher)
                    let index = try XCTUnwrap(motion.targets.firstIndex { $0.name == "Speak" })
                    XCTAssertEqual(motion.weight(forTargetAt: index), CGFloat(opening.doubleValue), accuracy: 0.0001)
                }
            }
        }
        XCTAssertTrue(try hut.material("Enamel", below: actor) === enamel)
        XCTAssertTrue(try hut.material("Gums_and_tongue", below: actor) === tissue)
    }

    func testPortraitMapsAndFibreCoverageSurviveTheCostumeChange() throws {
        for stage: RainStageSet in [.hut, .flute] {
            let set = try RainSet(stage)
            let actor = try XCTUnwrap(set.actor)
            let archive = stage == .flute ? "QingranFlute.usdc" : "Qingran.usdc"
            let face = try set.material("Complexion", below: actor)
            try checkMap(face.diffuse, in: archive, named: stage == .flute ? "Porcelain" : "RainPorcelain", squareSize: 4096)
            try checkMap(face.normal, in: archive, named: "PorcelainNormal", squareSize: 2048)
            try checkMap(face.roughness, in: archive, named: "PorcelainRoughness", squareSize: 2048)
            let neck = try set.material("Complexion_body", below: actor)
            try checkMap(neck.diffuse, in: archive, named: "Nape", squareSize: 2048)
            try checkMap(neck.normal, in: archive, named: "NapeNormal", squareSize: 2048)
            try checkMap(neck.roughness, in: archive, named: "NapeRoughness", squareSize: 2048)
            let eyes = try set.material("Fitted_eyes_and_tear_film", below: actor)
            try checkMap(eyes.diffuse, in: archive, named: "TeaIris", squareSize: 1024)
            let enamel = try set.material("Enamel", below: actor)
            let tissue = try set.material("Gums_and_tongue", below: actor)
            for (material, stem) in [(enamel, "Enamel"), (tissue, "Gumsandtongue")] {
                try checkMap(material.diffuse, in: archive, named: stem + "Albedo")
                try checkMap(material.roughness, in: archive, named: stem + "Roughness")
                XCTAssertEqual(material.roughness.textureComponents, .red)
                XCTAssertEqual(material.roughness.mipFilter, .linear)
                XCTAssertEqual(material.diffuse.mipFilter, .linear)
                XCTAssertEqual(material.diffuse.mappingChannel, material.roughness.mappingChannel)
            }
            XCTAssertNotNil(enamel.shaderModifiers?[.fragment])
            XCTAssertEqual((enamel.value(forKey: "opening") as? NSNumber)?.floatValue, 0)
            for name in ["Swept_forelocks", "Falling_sidelocks", "Temple_wisps", "Live_lashes_upper"] {
                let nodes = actor.childNodes { node, _ in node.geometry?.name == name }
                XCTAssertEqual(nodes.count, 1, "\(stage) / \(name)")
                let geometry = try XCTUnwrap(nodes.first?.geometry, name)
                let hair = try XCTUnwrap(geometry.firstMaterial)
                let atlas = try XCTUnwrap(hair.diffuse.contents as? URL)
                XCTAssertEqual(hair.transparent.contents as? NSColor, NSColor.white, name)
                set.setClay(true)
                let clay = try XCTUnwrap(geometry.firstMaterial)
                XCTAssertEqual(clay.transparent.contents as? URL, atlas, name)
                set.setClay(false)
                XCTAssertTrue(geometry.firstMaterial === hair)
            }
        }
    }

    func testRiverRejectsLostMouthOcclusionBeforeBindingSpeech() throws {
        let actor = try RainSet.load("QingranFlute").rootNode
        let teeth = actor.childNodes { node, _ in node.geometry?.name == "Teeth" }
        let enamel = try XCTUnwrap(teeth.first?.geometry?.firstMaterial)
        let roughness = try XCTUnwrap(enamel.roughness.contents as? URL)
        enamel.roughness.contents = enamel.diffuse.contents
        XCTAssertThrowsError(try PortraitExpressions(actor: actor))
        enamel.roughness.contents = roughness
        XCTAssertNoThrow(try PortraitExpressions(actor: actor))
    }

    func testPlayingPoseKeepsItsCollarLocksAndWindblownSilkInTheGame() throws {
        let river = try RainSet(.flute)
        let actor = try XCTUnwrap(river.actor)
        func piece(_ name: String) throws -> SCNNode {
            let matches = actor.childNodes { node, _ in node.geometry?.name == name }
            XCTAssertEqual(matches.count, 1, name)
            return try XCTUnwrap(matches.first, name)
        }

        let ties = try piece("Tailored_tails")
        let sleeve = try piece("Falling_outer_sleeve_R")
        for node in [ties, sleeve] {
            let skin = try XCTUnwrap(node.skinner)
            XCTAssertEqual(skin.bones.filter { $0.name == "Trailing_silk_R" }.count, 1)
        }
        // Follow each actual connection into the texture directory. Changing the dye
        // of the inner robe must preserve the UVs of the underlying silk.
        let shirt = try piece("Tailored_shirt")
        for (cloth, swatch) in [(shirt, "Mist"), (shirt, "Reed"), (ties, "Peacock")] {
            let silk = try river.material("Silk_" + swatch, below: cloth)
            try checkMap(silk.diffuse, in: "QingranFlute.usdc", named: "Bank" + swatch, squareSize: 1024)
            try checkMap(silk.normal, in: "QingranFlute.usdc", named: swatch + "Normal", squareSize: 1024)
            XCTAssertEqual(silk.diffuse.mappingChannel, silk.normal.mappingChannel)
        }
        let curl = try piece("Sidelocks_at_the_river")
        let hair = try XCTUnwrap(curl.geometry)
        XCTAssertNotNil(curl.skinner)
        XCTAssertEqual(hair.elements.count, 1)
        XCTAssertEqual(hair.elements.first?.primitiveCount, 7 * 24 * 4)
        let material = try XCTUnwrap(hair.firstMaterial)
        XCTAssertEqual(material.name, "Tapered_sidelocks")
        XCTAssertFalse(material.writesToDepthBuffer)
        XCTAssertTrue(material.readsFromDepthBuffer)
        XCTAssertNotNil(material.shaderModifiers?[.fragment])
        let atlas = try XCTUnwrap(material.diffuse.contents as? URL)
        river.setClay(true)
        XCTAssertEqual(hair.firstMaterial?.transparent.contents as? URL, atlas)
        river.setClay(false)
        XCTAssertTrue(hair.firstMaterial === material)
    }

    func testTheBrocadeTurnsWithTheBreezeAndClosesTheLoop() throws {
        let river = try RainSet(.flute)
        let player = try XCTUnwrap(river.actor)
        for side in ["R", "L"] {
            let parts = player.childNodes { node, _ in node.geometry?.name == "Falling_outer_sleeve_" + side }
            XCTAssertEqual(parts.count, 1)
            let geometry = try XCTUnwrap(parts.first?.geometry)
            let index = try XCTUnwrap(geometry.materials.firstIndex { $0.name == "Silk_brocade" })
            let cloth = geometry.materials[index]
            let panel = try XCTUnwrap(geometry.elements.dropFirst(index).first)
            // The selvedge takes four columns on each of the 55 courses.
            // Read back all three material slots, including the turned cuff.
            XCTAssertEqual(panel.primitiveCount, 55 * 60)
            let edge = try XCTUnwrap(geometry.materials.firstIndex { $0.name == "Silk_Reed" })
            let piping = try XCTUnwrap(geometry.materials.firstIndex { $0.name == "Silk_Peacock" })
            XCTAssertEqual(geometry.elements.count, 3)
            XCTAssertEqual(try XCTUnwrap(geometry.elements.dropFirst(edge).first).primitiveCount, 55 * 4 + 9 * 64)
            XCTAssertEqual(try XCTUnwrap(geometry.elements.dropFirst(piping).first).primitiveCount, 3 * 64)
            let fields = [cloth.diffuse, cloth.normal, cloth.roughness]
            for (field, suffix) in zip(fields, ["Albedo", "Normal", "Roughness"]) {
                try checkMap(field, in: "QingranFlute.usdc", named: "Silkbrocade" + suffix)
            }
            XCTAssertTrue(fields.allSatisfy { $0.mappingChannel == 0 && $0.mipFilter == .linear })
            XCTAssertNotNil(cloth.shaderModifiers?[.surface], "Brocade must follow the weave across the fold on \(side)")
            // Tangent reconstruction reads diffuse UVs. A different chart for
            // the normal field would calculate the direction of a different yarn.
            let invalid = try XCTUnwrap(cloth.copy() as? SCNMaterial)
            invalid.shaderModifiers = nil
            invalid.normal.mappingChannel = 1
            let fabric = try XCTUnwrap(RainCloth(material: invalid))
            XCTAssertThrowsError(try fabric.prepare(invalid, on: geometry)) { error in
                guard case StageAssetError.missing = error else { return XCTFail("Unexpected silk error \(error)") }
            }
            XCTAssertNil(invalid.shaderModifiers)
            XCTAssertEqual(cloth.normal.mappingChannel, 0)
        }
        let panels = player.childNodes { node, _ in node.geometry?.name == "Falling_outer_sleeve_R" }
        XCTAssertEqual(panels.count, 1)
        let skin = try XCTUnwrap(panels.first?.skinner)
        let hem = try XCTUnwrap(skin.bones.first { $0.name == "Trailing_silk_R" })
        let corner = try XCTUnwrap(skin.bones.first { $0.name == "Silk_corner_R" })
        XCTAssertTrue(corner.parent === hem)
        let materials = try XCTUnwrap(panels.first?.geometry?.materials)
        XCTAssertTrue(materials.contains { $0.name == "Silk_Reed" && $0.normal.contents != nil })

        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = river.scene
        renderer.pointOfView = river.camera
        renderer.isPlaying = true
        try river.pose(.frame(.meal, paper: false, throughHandset: false, flute: true), yaw: 0, elevation: 0, zoom: 1)
        func rotation(_ time: TimeInterval) -> (hem: simd_quatf, corner: simd_quatf) {
            renderer.sceneTime = time
            _ = renderer.snapshot(atTime: time, with: CGSize(width: 360, height: 216), antialiasingMode: .none)
            return (hem.presentation.simdOrientation, corner.presentation.simdOrientation)
        }
        let start = rotation(0)
        let gust = rotation(1.75)
        XCTAssertGreaterThan((gust.hem * start.hem.inverse).angle, 0.08)
        // Local motion of the child measures the bend relative to the
        // upper panel. A rigidly attached corner would give zero here.
        let turn = rotation(3)
        XCTAssertGreaterThan((turn.corner * start.corner.inverse).angle, 0.06)
        for (time, reference) in [(24.0, start), (25.75, gust), (27.0, turn)] {
            let repeated = rotation(time)
            XCTAssertLessThan((repeated.hem * reference.hem.inverse).angle, 0.002)
            XCTAssertLessThan((repeated.corner * reference.corner.inverse).angle, 0.002)
        }
    }

    func testDeskShowsTheBroadcastAndAReflectingPondThroughRain() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 1600, height: 960),
                                  options: [SCNView.Option.preferredRenderingAPI.rawValue: SCNRenderingAPI.metal.rawValue])
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.rental])
        let renderer = SCNRenderer(device: try XCTUnwrap(view.device), options: nil)
        func shot(_ moment: RentalMoment, _ name: String, inspecting: Bool = false) throws -> [UInt8] {
            try player.update(.init(moment: moment, active: false, inspecting: inspecting, handset: false,
                                    clay: false, reducedMotion: true))
            renderer.scene = view.scene
            renderer.pointOfView = view.pointOfView
            return try frame(renderer, named: name)
        }

        let signal = try shot(.television, "DeskBroadcast")
        let idle = try shot(.desk, "DeskAfter")
        _ = try shot(.desk, "DeskNotice", inspecting: true)
        let replay = try shot(.television, "DeskReplay")
        // Coordinates inside the glass and the lake in the 160 x 96 downsampled Desk camera.
        // A shader can compile and pass asset checks yet leave a flat white lake or a dark screen.
        let crt = (34..<53).flatMap { y in (17..<39).map { x in 3 * (y * 160 + x) } }
        let water = (41..<47).flatMap { y in (65..<95).map { x in 3 * (y * 160 + x) } }
        for lit in [signal, replay] {
            let green = crt.map { Int(lit[$0 + 1]) }
            let brightness = green.reduce(0, +) / crt.count
            XCTAssertGreaterThan(brightness, 86)
            XCTAssertGreaterThan(Set(green).count, 38, "Missing programme")
            XCTAssertGreaterThan(brightness - crt.reduce(0) { $0 + Int(idle[$1 + 1]) } / crt.count, 58)
            let blue = water.map { Int(lit[$0 + 2]) }
            let mean = blue.reduce(0, +) / blue.count
            XCTAssertTrue((46...177).contains(mean), "Unexpected lake brightness \(mean)")
            let warm = water.filter { Int(lit[$0]) - Int(lit[$0 + 2]) > 15 }
            XCTAssertGreaterThan(warm.count, 2, "Lost the path light reflection")
            let cold = water.filter { Int(lit[$0 + 2]) - Int(lit[$0]) > 13 }
            XCTAssertGreaterThan(cold.count, water.count / 3, "Missing blue sky in the water")
        }
    }

    func testFirstPersonGripTracksTheDeviceOrientationAndReturnsToTheDesk() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 1280, height: 800),
                                  options: [SCNView.Option.preferredRenderingAPI.rawValue: SCNRenderingAPI.metal.rawValue])
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.rental, .hut])
        let renderer = SCNRenderer(device: try XCTUnwrap(view.device), options: nil)
        let sequence: [(RentalMoment, String, String)] = [
            (.balance, "PhoneUpright", "PhoneBalance"), (.meal, "PhoneRaised", "PhoneHeld"),
            (.home, "PhoneUpright", "PhoneHome"), (.desk, "PhoneRest", "PhoneDesk")
        ]
        for (moment, mount, label) in sequence {
            try player.update(.init(moment: moment, active: false, inspecting: false, handset: true, clay: false, reducedMotion: true))
            let root = try XCTUnwrap(view.scene?.rootNode)
            func node(_ name: String) throws -> SCNNode {
                try XCTUnwrap(root.childNode(withName: name, recursively: true))
            }
            let actual = try node("Handset").simdWorldTransform
            let expected = try node(mount).simdWorldTransform
            for i in 0..<4 { XCTAssertLessThan(simd_distance(actual[i], expected[i]), 0.00001) }
            let wide = try node("Grip")
            let tall = try node("PortraitGrip")
            XCTAssertEqual(wide.isHidden, mount != "PhoneRaised")
            XCTAssertEqual(tall.isHidden, mount != "PhoneUpright")
            for side in ["Left", "Right"] {
                XCTAssertNotNil(wide.childNode(withName: side + "Grip", recursively: true))
                XCTAssertNotNil(tall.childNode(withName: side + "GripUpright", recursively: true))
            }
            renderer.scene = view.scene
            renderer.pointOfView = view.pointOfView
            _ = try frame(renderer, named: label)
        }
    }

    func testChapterShots() throws {
        let hut = try RainSet(.hut)
        let player = try XCTUnwrap(hut.performance)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = hut.scene
        renderer.pointOfView = hut.camera
        var frames: [[UInt8]] = []
        for (name, moment) in [("Arrival", RentalMoment.leak), ("Mended", .repaired), ("Supper", .meal),
                               ("Voice", .reply(.voice)), ("Chopsticks", .reply(.gesture)), ("Woods", .wolves),
                               ("Warning", .warning), ("Afterward", .safe)] {
            player.stage(moment, reducedMotion: true)
            let shot = RainShot.frame(moment, paper: false, throughHandset: false)
            try hut.pose(shot, yaw: 0, elevation: 0, zoom: 1)
            let pixels = try frame(renderer, named: name)
            if moment == .wolves {
                // The USD reader can import the eyes and omit every skinned coat. Test the pixels as well as the tree.
                let coats = hut.scene.rootNode.childNodes { node, _ in node.geometry?.firstMaterial?.name == "Winter_coat" }
                XCTAssertEqual(coats.count, 5)
                for coat in coats { coat.isHidden = true }
                let empty = try frame(renderer, named: "CoatControl")
                for coat in coats { coat.isHidden = false }
                let changed = zip(pixels, empty).count { abs(Int($0) - Int($1)) > 9 }
                XCTAssertGreaterThan(changed, pixels.count / 12, "Wolf bodies did not render")
            }
            for prior in frames {
                let changed = zip(prior, pixels).count { abs(Int($0) - Int($1)) > 12 }
                XCTAssertGreaterThan(changed, pixels.count / 5, "Repeated or frozen chapter shot \(name)")
            }
            frames.append(pixels)
        }
        let flute = try RainSet(.flute)
        renderer.scene = flute.scene
        renderer.pointOfView = flute.camera
        let face = try flute.material("Complexion", below: XCTUnwrap(flute.actor))
        let neutral = try XCTUnwrap((face.multiply.contents as? NSColor)?.usingColorSpace(.deviceRGB))
        XCTAssertEqual(neutral.redComponent, 1, accuracy: 0.0001)
        XCTAssertEqual(neutral.greenComponent, 1, accuracy: 0.0001)
        XCTAssertEqual(neutral.blueComponent, 1, accuracy: 0.0001)
        XCTAssertEqual(neutral.alphaComponent, 1, accuracy: 0.0001)
        try flute.pose(.frame(.meal, paper: false, throughHandset: false, flute: true), yaw: 0, elevation: 0, zoom: 1)
        _ = try frame(renderer, named: "Flute")
    }

    func testDeliveryReachesOnceAndLeavesTheKeepsakeUnobstructed() throws {
        let room = try RainSet(.landing)
        let scene = try XCTUnwrap(room.delivery)
        let hand = try room.required("Reaching")
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = room.scene
        renderer.pointOfView = room.camera
        renderer.isPlaying = true
        scene.stage(.landing, after: .safe, reducedMotion: false)
        try room.pose(.frame(.landing, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        _ = try frame(renderer, named: "Threshold", at: 0)
        try room.pose(.frame(.parcel, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        scene.stage(.parcel, after: .landing, reducedMotion: false)
        let key = try XCTUnwrap(hand.animationKeys.first)
        let clip = try XCTUnwrap(hand.animationPlayer(forKey: key)?.animation)
        XCTAssertEqual(clip.repeatCount, 1)
        XCTAssertEqual(clip.duration, 81.0 / 24.0, accuracy: 0.0001)
        let initial = try frame(renderer, named: "Gift", at: 0.1)
        let shown = try frame(renderer, named: "Reach", at: 0.1 + 50.0 / 24.0)
        let wrist = SIMD3<Float>(0.22184, 0.07329, -0.1982)
        XCTAssertLessThan(simd_distance(hand.presentation.simdWorldPosition, wrist), 0.00002)
        // The curled fingertip faces away from both the open door and the room.
        // Sample the index nail as it pauses over the cord at the verified wrist position.
        let nail = (38..<42).flatMap { y in (124..<128).map { x in 3 * (y * 160 + x) } }
        let warmth = nail.reduce(0) { $0 + Int(shown[$1]) } / nail.count
        XCTAssertTrue((107...193).contains(warmth), "Lost the nail bed at the loop, red channel \(warmth)")
        XCTAssertGreaterThan(zip(initial, shown).filter { abs(Int($0) - Int($1)) > 12 }.count, 180)
        let final = try frame(renderer, named: "GiftAfter", at: 4.93)
        XCTAssertTrue(hand.isHidden && hand.animationKeys.isEmpty)
        XCTAssertLessThan(zip(initial, final).filter { abs(Int($0) - Int($1)) > 20 }.count, 90)
    }

    private func frame(_ renderer: SCNRenderer, named name: String, at time: TimeInterval = 0.60) throws -> [UInt8] {
        let size = CGSize(width: 1600, height: 960)
        let shot = renderer.snapshot(atTime: time, with: size, antialiasingMode: .multisampling4X)
        return try inspectStageFrame(shot, named: name)
    }
}
