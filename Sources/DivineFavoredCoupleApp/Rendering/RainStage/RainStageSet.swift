import AppKit
import SceneKit
import simd

enum RainStageSet: String, CaseIterable, Sendable {
    case rental = "Rental", hut = "Hut", landing = "Landing", flute = "FluteBank"

    /// Scene geometry, contact marks and shader positions must agree in world space.
    var metresPerUnit: Float {
        switch self {
        case .rental, .landing: 1
        case .hut, .flute: CharacterPlacement.metresPerUnit
        }
    }

    var location: String {
        switch self {
        case .rental: "出租屋"
        case .hut: "万青山小屋"
        case .landing: "清晨的楼道"
        case .flute: "溪岸"
        }
    }
}

enum StageAssetError: LocalizedError {
    case missing(String)
    case invalidCamera(String)
    case preparation(RainStageSet)
    var errorDescription: String? {
        switch self {
        case .missing(let name): return "三维场景资源缺失或无法渲染（" + name + "）"
        case .preparation(let stage): return "三维场景未能准备完成（\(stage.location)）"
        case .invalidCamera(let name): return "三维场景的镜头范围无效（" + name + "）"
        }
    }
}

final class RainSet {
    let scene: SCNScene
    let camera = SCNNode()
    let stage: RainStageSet
    private(set) var actor: SCNNode?
    private(set) var performance: HutPerformance?
    private(set) var desk: RentalDesk?
    private(set) var delivery: GiftDelivery?
    private(set) var river: RiverWater?
    private(set) var recital: RiverPerformance?
    private var originalSurfaces: [(SCNGeometry, [SCNMaterial])] = []
    private var expressions: PortraitExpressions?
    private var clay = false
    private var waterReflections: [SCNNode] = []
    private var travels: [String: CameraTravel] = [:]
    private static let pineSpray = "Pine_spray"

    init(_ stage: RainStageSet) throws {
        self.stage = stage
        scene = try Self.load(stage.rawValue)
        try Task.checkCancellation()
        camera.camera = SCNCamera()
        camera.camera?.zNear = 0.004
        camera.camera?.zFar = 55
        camera.camera?.projectionDirection = .horizontal
        camera.camera?.wantsHDR = true
        camera.camera?.wantsExposureAdaptation = false
        camera.camera?.exposureOffset = -0.42
        camera.camera?.bloomIntensity = 0.12
        camera.camera?.bloomThreshold = 1.1
        camera.camera?.screenSpaceAmbientOcclusionIntensity = 0.85
        camera.camera?.screenSpaceAmbientOcclusionRadius = 0.12
        scene.rootNode.addChildNode(camera)
        try RainLights.install(in: self)
        if stage == .landing {
            delivery = try GiftDelivery(in: self)
            camera.camera?.wantsDepthOfField = true
            camera.camera?.screenSpaceAmbientOcclusionRadius = 0.014
            camera.camera?.screenSpaceAmbientOcclusionIntensity = 0.64
        }
        if stage == .rental {
            camera.camera?.bloomIntensity = 0.20
            camera.camera?.bloomThreshold = 0.86
            camera.camera?.screenSpaceAmbientOcclusionRadius = 0.055
            camera.camera?.screenSpaceAmbientOcclusionIntensity = 0.54
            let desk = try RentalDesk(in: self)
            self.desk = desk
            waterReflections.append(desk.window.reflection)
        }
        if stage == .hut {
            camera.camera?.screenSpaceAmbientOcclusionRadius = 0.037
            camera.camera?.screenSpaceAmbientOcclusionIntensity = 0.49
            camera.camera?.bloomIntensity = 0.065
            try preparePines(count: 26, bark: "Bark")
        }
        if stage == .flute {
            guard let url = AppResources.bundle.url(forResource: "FluteSky", withExtension: "png", subdirectory: "RainStage"),
                  let sky = NSImage(contentsOf: url) else { throw StageAssetError.missing("溪畔天光") }
            scene.lightingEnvironment.contents = sky
            scene.lightingEnvironment.intensity = 0.924
            camera.camera?.exposureOffset = -0.273
            camera.camera?.screenSpaceAmbientOcclusionRadius = 0.035
            camera.camera?.screenSpaceAmbientOcclusionIntensity = 0.16
            camera.camera?.bloomIntensity = 0
            camera.camera?.wantsDepthOfField = true
            camera.camera?.fStop = 2.83
            try preparePines(count: 68, bark: "Willow_bark")
            let river = try RiverWater(in: self)
            self.river = river
            waterReflections.append(river.reflection)
        }
        if stage == .hut {
            // Apply the forest normals before taking material snapshots or adding the portrait rig.
            try ExpressionNormals(bundle: AppResources.bundle, subject: .forest).install(on: scene.rootNode)
            let store = try Self.load("WoodStore")
            scene.rootNode.addChildNode(store.rootNode)
        }
        let clearing = stage == .hut ? try ClearingRain(in: self) : nil
        if let clearing {
            waterReflections = [clearing.reflection, try RoofLeak.installPool(in: self)]
        }
        var captured = Set<ObjectIdentifier>()
        scene.rootNode.enumerateChildNodes { node, _ in
            // A phone switches the whole material, including when the balance
            // is concealed. Restoring its original material would blank it.
            guard let mesh = node.geometry, mesh !== self.desk?.screen.glass,
                  !self.waterReflections.contains(where: { node === $0 }),
                  captured.insert(ObjectIdentifier(mesh)).inserted else { return }
            if mesh.firstMaterial?.name == "Soft_contact" {
                // Contact is projected on the original receiving plane. Do
                // not cast another shadow or write an opaque rectangle into the depth map.
                node.castsShadow = false
                node.renderingOrder = 1
                mesh.firstMaterial?.lightingModel = .constant
                mesh.firstMaterial?.blendMode = .alpha
                mesh.firstMaterial?.transparencyMode = .aOne
                // The diffuse PNG carries its own alpha. Reapplying that texture
                // as a mask squares the falloff and erases most of the penumbra.
                mesh.firstMaterial?.transparent.contents = NSColor.white
                mesh.firstMaterial?.writesToDepthBuffer = false
                mesh.firstMaterial?.isDoubleSided = true
            }
            self.originalSurfaces.append((mesh, mesh.materials))
        }
        if stage == .hut || stage == .flute {
            try Task.checkCancellation()
            let skeleton = try Self.load(stage == .flute ? "QingranFlute" : "Qingran").rootNode
            try Task.checkCancellation()
            skeleton.name = "LiQingran"
            try ExpressionNormals(bundle: AppResources.bundle).install(on: skeleton)
            skeleton.simdPosition = try required("ActorMark").simdWorldPosition
            scene.rootNode.addChildNode(skeleton)
            actor = skeleton
            try preparePortrait(skeleton)
            let face = try PortraitExpressions(actor: skeleton)
            expressions = face
            if let clearing {
                performance = try HutPerformance(self, expressions: face, clearing: clearing)
            }
            if stage == .flute { recital = try RiverPerformance(in: self) }
            placeChapterInMetres()
        }
        try prepareCloseups()
    }

    private func preparePortrait(_ skeleton: SCNNode) throws {
        let meshes = skeleton.childNodes { node, _ in node.geometry != nil }
        guard !meshes.isEmpty else { throw StageAssetError.missing("李清然蒙皮") }
        for node in meshes {
            try Task.checkCancellation()
            guard let geometry = node.geometry else { throw StageAssetError.missing("李清然网格") }
            for material in geometry.materials {
                let name = material.name ?? ""
                // Preserve the independent linear roughness maps imported from USD.
                // A single constant would erase the wet weave, silk stitching and skin relief.
                material.roughness.mipFilter = .linear
                if let hair = RainHair(material: material, geometry: geometry, in: stage) {
                    hair.prepare(material, on: node)
                } else if let cloth = RainCloth(material: material) {
                    try cloth.prepare(material, on: geometry)
                } else if name == "Complexion" || name == "Complexion_body" {
                    if stage == .flute { try RainLights.bankSkin(material) }
                    material.specular.intensity = stage == .flute ? 0.33 : 0.48
                    material.normal.intensity = stage == .flute ? 0.54 : 0.68
                    material.normal.mipFilter = .linear
                } else if name == "Fitted_eyes_and_tear_film" {
                    RainLights.cornea(material, in: stage)
                } else if name.hasPrefix("Strands_") || name.hasPrefix("Hair_mass_") {
                    material.roughness.contents = 0.50
                    material.metalness.contents = 0
                    material.specular.contents = NSColor(white: 0.12, alpha: 1)
                }
            }
            originalSurfaces.append((geometry, geometry.materials))
        }
    }

    /// The hut, riverbank and their rig marks share a bind space. Place them as a
    /// unit after assembly so bowls, bedding and the flute still meet their marks.
    /// CameraTravel reads the scaled marks and writes an unscaled world camera.
    private func placeChapterInMetres() {
        let chapter = SCNNode()
        chapter.name = "Wanqing"
        for node in scene.rootNode.childNodes where node !== camera {
            chapter.addChildNode(node)
        }
        chapter.simdScale = SIMD3(repeating: stage.metresPerUnit)
        scene.rootNode.addChildNode(chapter)
    }

    private func preparePines(count: Int, bark: String) throws {
        let trees = scene.rootNode.childNodes { node, _ in
            guard let name = node.geometry?.name else { return false }
            return name.hasPrefix("Near_pine_") || name.hasPrefix("Distant_pine_")
        }
        guard trees.count == count else { throw StageAssetError.missing(stage.location + "松林") }
        for tree in trees {
            guard let mesh = tree.geometry, mesh.sources(for: .texcoord).count == 1,
                  mesh.materials.count == 2, mesh.firstMaterial?.name == bark,
                  let spray = mesh.materials.last, spray.name == Self.pineSpray,
                  spray.diffuse.contents is URL, spray.diffuse.mappingChannel == 0 else {
                throw StageAssetError.missing("松枝与针叶贴图")
            }
            // Several sprays overlap each twig. One layer of coverage per spray
            // lets the stems behind it show through the gaps between needles.
            spray.isDoubleSided = true
            spray.transparencyMode = .aOne
            spray.transparent.contents = NSColor.white
            spray.diffuse.mipFilter = .linear
            spray.transparent.mipFilter = .linear
            spray.writesToDepthBuffer = false
            spray.specular.intensity = 0.32
        }
    }

    /// Filter pigment, surface relief and roughness together, both in close-up
    /// and when the same mesh occupies only a few pixels on the handset.
    private func prepareCloseups() throws {
        let required: Set<String> = switch stage {
        case .rental, .landing: ["ChenHand_skin", "ChenHand_nail", "Chen_cuff"]
        case .flute: ["QingranHand_skin", "QingranHand_nail"]
        case .hut: [
            "QingranHand_skin", "QingranHand_nail", "Shelter_wrist", "Shelter_knee",
            "Celadon", "Drawn_linen", "Leaf_blade",
            "Glazed_amber", "Roast_chestnut", "Braised_skin", "Fish_skin", "Duck_glaze", "Roast_glaze", "Fish_broth",
            "Fin", "Aromatics", "Pearl_rice", "Exposed_daub", "Roof_seep"
        ]
        }
        var missing = required
        for (_, materials) in originalSurfaces {
            for material in materials {
                guard let name = material.name, required.contains(name) else { continue }
                let fields = [material.diffuse, material.normal, material.roughness]
                let images = fields.compactMap { $0.contents as? URL }
                guard Set(images).count == fields.count, material.roughness.textureComponents == .red,
                      fields.allSatisfy({ $0.mappingChannel == 0 }) else {
                    throw StageAssetError.missing(name + " 贴图")
                }
                for field in fields { field.mipFilter = .linear }
                if name == "QingranHand_skin" && stage == .flute { material.normal.intensity = 0.532 }
                missing.remove(name)
            }
        }
        if !missing.isEmpty { throw StageAssetError.missing(missing.sorted().joined(separator: ", ")) }
    }

    static func load(_ name: String) throws -> SCNScene {
        let portrait = name == "Qingran" || name == "QingranFlute"
        let format = portrait ? "usdc" : "usdz"
        guard let url = AppResources.bundle.url(forResource: name, withExtension: format, subdirectory: "RainStage") else {
            throw StageAssetError.missing(name)
        }
        let options: [SCNSceneSource.LoadingOption: Any] = [
            .convertToYUp: true, .animationImportPolicy: SCNSceneSource.AnimationImportPolicy.playRepeatedly
        ]
        let scene = try SCNScene(url: url, options: options)
        if portrait { try bindPortraitMaps(scene.rootNode, at: url) }
        return scene
    }

    /// A crate contains geometry and bindings. Normalize SceneKit's absolute
    /// file strings to the same URL type the material pipeline uses for USDZ.
    /// Only PNGs from this particular actor's export may be bound to it.
    private static func bindPortraitMaps(_ root: SCNNode, at layer: URL) throws {
        let folder = layer.deletingLastPathComponent()
        let catalogue = try Data(contentsOf: folder.appendingPathComponent("PortraitLayers.json"))
        let receipts = try JSONDecoder().decode([String: [String: String]].self, from: catalogue)
        guard let records = receipts[layer.deletingPathExtension().lastPathComponent],
              records[layer.lastPathComponent] != nil else { throw StageAssetError.missing(layer.lastPathComponent) }
        let textures = folder.appendingPathComponent("textures", isDirectory: true).resolvingSymlinksInPath()
        var pending = [root]
        var materials = Set<ObjectIdentifier>()
        var files = [String: URL]()
        while let node = pending.popLast() {
            pending.append(contentsOf: node.childNodes)
            for material in node.geometry?.materials ?? [] where materials.insert(ObjectIdentifier(material)).inserted {
                let maps = [material.diffuse, material.normal, material.roughness, material.metalness,
                            material.transparent, material.emission, material.ambientOcclusion, material.specular]
                for field in maps {
                    let source: URL
                    if let path = field.contents as? String {
                        guard path.hasPrefix("/") else { throw StageAssetError.missing(path) }
                        source = URL(fileURLWithPath: path)
                    } else if let url = field.contents as? URL {
                        source = url
                    } else {
                        // Constant pigments and scalar roughness have no file.
                        continue
                    }
                    guard source.isFileURL, source.query == nil, source.fragment == nil else {
                        throw StageAssetError.missing(layer.lastPathComponent)
                    }
                    if let cached = files[source.path] {
                        field.contents = cached
                        continue
                    }
                    let file = source.resolvingSymlinksInPath()
                    guard file.deletingLastPathComponent() == textures, file.pathExtension == "png",
                          records["textures/" + file.lastPathComponent] != nil,
                          try file.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile == true else {
                        throw StageAssetError.missing(source.lastPathComponent)
                    }
                    files[source.path] = file
                    field.contents = file
                }
            }
        }
        guard !files.isEmpty else { throw StageAssetError.missing(layer.lastPathComponent) }
    }

    func required(_ name: String) throws -> SCNNode {
        guard let node = scene.rootNode.childNode(withName: name, recursively: true) else { throw StageAssetError.missing(name) }
        return node
    }

    func material(_ name: String, below root: SCNNode) throws -> SCNMaterial {
        var found: SCNMaterial?
        root.enumerateHierarchy { node, stop in
            if let result = node.geometry?.materials.first(where: { $0.name == name }) {
                found = result
                stop.pointee = true
            }
        }
        guard let found else { throw StageAssetError.missing(name) }
        return found
    }

    func setClay(_ enabled: Bool) {
        guard enabled != clay else { return }
        clay = enabled
        desk?.window.setClay(enabled)
        for mirror in waterReflections { mirror.isHidden = enabled }
        let material = SCNMaterial()
        material.diffuse.contents = NSColor(srgbRed: 0.63, green: 0.62, blue: 0.59, alpha: 1)
        material.roughness.contents = 0.78
        material.lightingModel = .physicallyBased
        material.isDoubleSided = true
        for (geometry, original) in originalSurfaces {
            geometry.materials = enabled ? original.map { source in
                if source.name == "TVGlass" || source.name == "Soft_contact" { return source }
                let maskedCloth = RainCloth(material: source) == .gauze
                guard maskedCloth || source.name == Self.pineSpray
                        || RainHair(material: source, geometry: geometry, in: stage) != nil else {
                    return material
                }
                let masked = SCNMaterial()
                masked.lightingModel = material.lightingModel
                masked.diffuse.contents = material.diffuse.contents
                masked.roughness.contents = material.roughness.contents
                masked.transparencyMode = .aOne
                masked.transparent.contents = source.diffuse.contents
                masked.transparent.mappingChannel = source.diffuse.mappingChannel
                masked.isDoubleSided = true
                masked.transparent.mipFilter = source.transparent.mipFilter
                masked.writesToDepthBuffer = source.writesToDepthBuffer
                return masked
            } : original
        }
    }

    func articulate(_ amount: Double) {
        expressions?.articulate(amount)
    }

    func pose(_ shot: RainShot, yaw: Float, elevation: Float, zoom: Float,
              aspect: Double = RainShot.compositionAspect, closeup: RainCloseup? = nil) throws {
        guard shot.set == stage, yaw.isFinite, elevation.isFinite, zoom.isFinite, zoom > 0,
              aspect.isFinite, aspect > 0 else { throw StageAssetError.invalidCamera(shot.name) }
        let travel: CameraTravel
        if let cached = travels[shot.name] {
            travel = cached
        } else {
            travel = try CameraTravel(in: self, name: shot.name)
            travels[shot.name] = travel
        }
        try travel.place(shot, in: self, yaw: yaw, elevation: elevation, zoom: zoom, aspect: aspect, closeup: closeup)
    }
}
