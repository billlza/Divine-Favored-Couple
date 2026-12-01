import AppKit
import SceneKit
import simd

enum RainStageSet: String, CaseIterable { case rental = "Rental", hut = "Hut", landing = "Landing", flute = "FluteBank" }

struct RainShot: Equatable {
    let set: RainStageSet
    let name: String
    let lens: Double

    static func frame(_ moment: RentalMoment, paper: Bool, throughHandset: Bool, flute: Bool = false) -> Self {
        if paper { return Self(set: .rental, name: "Paper", lens: 43) }
        if moment.atDoor { return Self(set: .landing, name: moment == .landing ? "Door" : "Charm", lens: moment == .landing ? 41 : 44) }
        if moment == .television || moment == .desk { return Self(set: .rental, name: "Desk", lens: 32) }
        if moment == .balance || moment == .home { return Self(set: .rental, name: "Portrait", lens: 42) }
        if throughHandset { return Self(set: .rental, name: "Held", lens: 43) }
        if flute { return Self(set: .flute, name: "Flute", lens: 42) }
        switch moment {
        case .leak, .repaired: return Self(set: .hut, name: "Leak", lens: 36)
        case .meal: return Self(set: .hut, name: "Meal", lens: 44)
        case .reply(.voice): return Self(set: .hut, name: "Reply", lens: 49)
        case .reply(.gesture): return Self(set: .hut, name: "Fingers", lens: 53)
        case .wolves, .warning: return Self(set: .hut, name: "Wolves", lens: 42)
        default: return Self(set: .hut, name: "Shelter", lens: 55)
        }
    }
}

enum StageAssetError: LocalizedError {
    case missing(String)
    var errorDescription: String? {
        switch self { case .missing(let name): return "三维场景资源缺失或无法渲染（" + name + "）" }
    }
}

final class RainSet {
    let scene: SCNScene
    let camera = SCNNode()
    let stage: RainStageSet
    private(set) var actor: SCNNode?
    private(set) var performance: HutPerformance?
    private var originalSurfaces: [(SCNGeometry, [SCNMaterial])] = []
    private var speaking: [(SCNMorpher, Int)] = []
    private var clay = false
    private var waterReflection: SCNNode?

    init(_ stage: RainStageSet) throws {
        self.stage = stage
        scene = try Self.load(stage.rawValue)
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
        RainLights.install(in: scene, set: stage)
        if stage == .flute {
            guard let url = AppResources.bundle.url(forResource: "FluteSky", withExtension: "png", subdirectory: "RainStage"),
                  let sky = NSImage(contentsOf: url) else { throw StageAssetError.missing("溪畔天光") }
            scene.lightingEnvironment.contents = sky
            scene.lightingEnvironment.intensity = 0.92
            camera.camera?.exposureOffset = 0.10
            camera.camera?.screenSpaceAmbientOcclusionRadius = 0.035
            camera.camera?.screenSpaceAmbientOcclusionIntensity = 0.38
            camera.camera?.bloomIntensity = 0
            camera.camera?.wantsDepthOfField = true
            camera.camera?.fStop = 4.8
            waterReflection = try RiverWater.install(in: self)
        }
        var captured = Set<ObjectIdentifier>()
        scene.rootNode.enumerateChildNodes { node, _ in
            guard node !== self.waterReflection, let mesh = node.geometry,
                  captured.insert(ObjectIdentifier(mesh)).inserted else { return }
            self.originalSurfaces.append((mesh, mesh.materials))
        }
        if stage == .hut || stage == .flute {
            let skeleton = try Self.load(stage == .flute ? "QingranFlute" : "Qingran").rootNode
            skeleton.name = "LiQingran"
            try ExpressionNormals(bundle: AppResources.bundle).install(on: skeleton)
            skeleton.simdPosition = try required("ActorMark").simdWorldPosition
            scene.rootNode.addChildNode(skeleton)
            actor = skeleton
            let environmentCount = originalSurfaces.count
            skeleton.enumerateChildNodes { node, _ in
                if let geometry = node.geometry {
                    for material in geometry.materials {
                        let name = material.name ?? ""
                        if name == "Combed_black_hair" {
                            material.transparencyMode = .aOne
                            material.transparent.contents = material.diffuse.contents
                            material.transparent.mappingChannel = material.diffuse.mappingChannel
                            material.isDoubleSided = true
                        } else if name == "Fitted_eyes_and_tear_film" {
                            material.clearCoat.contents = 0.90
                            material.clearCoatRoughness.contents = 0.13
                        } else if name.hasPrefix("Strands_") || name.hasPrefix("Hair_mass_") {
                            material.roughness.contents = 0.50
                            material.metalness.contents = 0
                            material.specular.contents = NSColor(white: 0.12, alpha: 1)
                        }
                    }
                    self.originalSurfaces.append((geometry, geometry.materials))
                }
                if let morph = node.morpher, let index = morph.targets.firstIndex(where: { $0.name == "Speak" }) {
                    for key in node.animationKeys where node.animationPlayer(forKey: key)?.animation.keyPath == "morpher.weights[\(index)]" {
                        node.removeAnimation(forKey: key)
                    }
                    self.speaking.append((morph, index))
                }
            }
            guard !speaking.isEmpty, originalSurfaces.count > environmentCount else { throw StageAssetError.missing("李清然口型与蒙皮") }
            if stage == .hut { performance = try HutPerformance(self) }
        }
    }

    static func load(_ name: String) throws -> SCNScene {
        guard let url = AppResources.bundle.url(forResource: name, withExtension: "usdz", subdirectory: "RainStage") else {
            throw StageAssetError.missing(name)
        }
        let options: [SCNSceneSource.LoadingOption: Any] = [
            .convertToYUp: true, .animationImportPolicy: SCNSceneSource.AnimationImportPolicy.playRepeatedly
        ]
        return try SCNScene(url: url, options: options)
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
        waterReflection?.isHidden = enabled
        let material = SCNMaterial()
        material.diffuse.contents = NSColor(srgbRed: 0.63, green: 0.62, blue: 0.59, alpha: 1)
        material.roughness.contents = 0.78
        material.lightingModel = .physicallyBased
        material.isDoubleSided = true
        for (geometry, original) in originalSurfaces {
            geometry.materials = enabled ? original.map { source in
                // These two live displays still receive the broadcast and the playable phone feed.
                if source.name == "TVGlass" || source.name == "ScreenPixels" { return source }
                guard source.name == "Combed_black_hair" else { return material }
                let lock = SCNMaterial()
                lock.lightingModel = material.lightingModel
                lock.diffuse.contents = material.diffuse.contents
                lock.roughness.contents = material.roughness.contents
                lock.transparencyMode = .aOne
                lock.transparent.contents = source.diffuse.contents
                lock.transparent.mappingChannel = source.diffuse.mappingChannel
                lock.isDoubleSided = true
                return lock
            } : original
        }
    }

    func articulate(_ amount: Double) {
        for (morph, index) in speaking { morph.setWeight(min(1, amount * 1.5), forTargetAt: index) }
    }

    func pose(_ shot: RainShot, yaw: Float, elevation: Float, zoom: Float) throws {
        let target = try required(shot.name + "Aim").simdWorldPosition
        let original = try required(shot.name + "Eye").simdWorldPosition - target
        let length = simd_length(original) * zoom
        if stage == .flute { camera.camera?.focusDistance = CGFloat(length) }
        let azimuth = atan2(original.x, original.z) + yaw
        let pitch = min(1.26, max(-0.55, asin(original.y / simd_length(original)) + elevation))
        camera.simdPosition = target + length * SIMD3(cos(pitch)*sin(azimuth), sin(pitch), cos(pitch)*cos(azimuth))
        camera.simdLook(at: target)
        camera.camera?.fieldOfView = 2 * atan(18 / shot.lens) * 180 / .pi
    }
}
