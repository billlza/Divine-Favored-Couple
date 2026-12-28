import AppKit
import SceneKit
import simd

/// One viewing position in an authored Blender landscape. Coordinates are Y-up metres.
final class AtlasLandscape {
    struct Shot: Decodable {
        struct Lamp: Decodable {
            let position, color: SIMD3<Float>
            let power: Double
        }
        let eye, aim, sun, sunColor, horizon: SIMD3<Float>
        let lens, far, fog, sunPower: Double
        let lamps: [Lamp]
        let sky: String
        let geometryLayer: String?
        let tiles: [String]
    }

    let scene: SCNScene
    let camera = SCNNode()
    let shot: Shot
    private var meshes: [(node: SCNNode, surface: SCNGeometry, clay: SCNGeometry?)] = []
    private(set) var isClay = false
    private var waterReflection: SCNNode?
    private var yaw: Float = 0
    private var pitch: Float = 0
    private var zoom: Float = 1

    init(id: String, directory: URL) throws {
        let data = try Data(contentsOf: directory.appendingPathComponent(id + ".json"))
        shot = try JSONDecoder().decode(Shot.self, from: data)
        let arm = simd_distance(shot.eye, shot.aim)
        guard arm.isFinite, arm > 0.1, (10...145).contains(shot.lens), shot.far > Double(arm),
              shot.fog > 0, shot.sky == id + ".sky.png" else { throw StageAssetError.missing(id) }
        for tile in shot.tiles {
            guard tile == (tile as NSString).lastPathComponent,
                  FileManager.default.fileExists(atPath: directory.appendingPathComponent("Surfaces").appendingPathComponent(tile).path)
            else { throw StageAssetError.missing(tile) }
        }
        if let layer = shot.geometryLayer {
            guard layer == "Layers/" + id + ".usdc",
                  FileManager.default.fileExists(atPath: directory.appendingPathComponent(layer).path)
            else { throw StageAssetError.missing(id) }
        }
        let model = directory.appendingPathComponent(id + ".usdc")
        scene = try SCNScene(url: model, options: [.convertToYUp: true])
        scene.rootNode.enumerateChildNodes { node, _ in
            if let mesh = node.geometry { self.meshes.append((node, mesh, nil)) }
        }
        guard !meshes.isEmpty else { throw StageAssetError.missing(id) }
        for mesh in meshes {
            try AtlasVeil(mesh: mesh.node.name)?.configure(mesh.node, geometry: mesh.surface, focus: shot.aim)
        }
        guard let sky = NSImage(contentsOf: directory.appendingPathComponent(shot.sky)) else {
            throw StageAssetError.missing(shot.sky)
        }
        scene.background.contents = sky
        scene.lightingEnvironment.contents = sky

        let lens = SCNCamera()
        lens.projectionDirection = .horizontal
        lens.fieldOfView = shot.lens
        lens.zNear = 0.12
        lens.zFar = shot.far
        lens.wantsHDR = true
        lens.wantsExposureAdaptation = false
        lens.bloomIntensity = 0.12
        lens.bloomThreshold = 1.15
        camera.camera = lens
        scene.rootNode.addChildNode(camera)
        placeCamera()
        daylight(lens, arm: arm, street: id == "pingxi")
        addLamps(dusk: id == "youdu" || id == "yueying")
        switch id {
        case "youdu": try reflectWater(.lanternCanal, lens: lens)
        case "yueying": try reflectWater(.jadePond, lens: lens)
        case "dragon_lake": try reflectWater(.coldSpring, lens: lens)
        default: break
        }
    }

    private func reflectWater(_ kind: AtlasWater, lens: SCNCamera) throws {
        let name = kind.surface
        guard let entry = meshes.first(where: { $0.node.name == name }),
              let water = entry.surface.firstMaterial else { throw StageAssetError.missing(name) }
        let (lo, hi) = entry.surface.boundingBox
        let floor = RiverWater.reflector(width: CGFloat(hi.x-lo.x), length: CGFloat(hi.z-lo.z), falloff: 95,
                                         tint: NSColor(srgbRed: 0.15, green: 0.21, blue: 0.25, alpha: 1))
        let mirror = SCNNode(geometry: floor)
        mirror.name = "Waterside reflection"
        mirror.position = SCNVector3((hi.x+lo.x)*0.5, lo.y-0.025, (hi.z+lo.z)*0.5)
        entry.node.addChildNode(mirror)
        waterReflection = mirror
        kind.configure(floor, water: water, scene: scene, lens: lens)
        entry.node.renderingOrder = 3
    }

    private func daylight(_ lens: SCNCamera, arm: Float, street: Bool) {
        let light = SCNLight()
        light.type = .directional
        light.color = Self.color(shot.sunColor)
        light.castsShadow = true
        light.shadowSampleCount = 8
        light.automaticallyAdjustsShadowProjection = false
        light.zNear = 0.1
        let focus: SIMD3<Float>
        let sunOffset: SIMD3<Float>
        if street {
            // Work in scene metres. The close leaves and stone joints are only centimetres apart.
            lens.screenSpaceAmbientOcclusionRadius = 0.106
            lens.screenSpaceAmbientOcclusionIntensity = 0.082
            lens.screenSpaceAmbientOcclusionBias = 0.011
            lens.screenSpaceAmbientOcclusionDepthThreshold = 0.28
            lens.screenSpaceAmbientOcclusionNormalThreshold = 0.55
            scene.lightingEnvironment.intensity = 0.44
            scene.fogColor = Self.color([0.704, 0.776, 0.791])
            scene.fogStartDistance = 9.6
            scene.fogEndDistance = 253
            scene.fogDensityExponent = 1.04
            // The orbit pivots under the elms. Place the shadow map farther down the road
            // to cover the last courtyard and avoid a hard cut across the paving.
            focus = shot.aim + simd_normalize(shot.aim - shot.eye) * 11
            sunOffset = simd_normalize(shot.sun) * 48
            light.intensity = 447 * shot.sunPower
            light.shadowMapSize = CGSize(width: 3072, height: 3072)
            light.shadowRadius = 2.35
            light.shadowBias = 0.017
            light.orthographicScale = 32
            light.zFar = 107
        } else {
            lens.screenSpaceAmbientOcclusionIntensity = 0.58
            lens.screenSpaceAmbientOcclusionRadius = CGFloat(arm * 0.025)
            scene.lightingEnvironment.intensity = 0.68
            scene.fogColor = Self.color(shot.horizon)
            scene.fogStartDistance = shot.fog * 0.17
            scene.fogEndDistance = shot.fog * 3.8
            scene.fogDensityExponent = 0.70
            focus = shot.aim
            sunOffset = simd_normalize(shot.sun) * arm * 3
            light.intensity = 260 * shot.sunPower
            light.shadowMapSize = CGSize(width: 2048, height: 2048)
            light.shadowRadius = 2.5
            light.shadowBias = 0.025
            light.orthographicScale = CGFloat(arm * 1.7)
            light.zFar = CGFloat(arm * 8)
        }
        let key = SCNNode()
        key.light = light
        key.simdPosition = focus + sunOffset
        scene.rootNode.addChildNode(key)
        key.simdLook(at: focus)
    }

    private func addLamps(dusk: Bool) {
        for lamp in shot.lamps {
            let node = SCNNode()
            let light = SCNLight()
            light.type = .omni
            light.intensity = lamp.power * (dusk ? 0.34 : 0.065)
            light.attenuationStartDistance = 0.10
            light.attenuationFalloffExponent = 2
            light.color = Self.color(lamp.color)
            light.attenuationEndDistance = CGFloat(max(3, sqrt(lamp.power)))
            node.light = light
            node.simdPosition = lamp.position
            scene.rootNode.addChildNode(node)
        }
    }

    private static func color(_ rgb: SIMD3<Float>) -> NSColor {
        NSColor(srgbRed: CGFloat(rgb.x), green: CGFloat(rgb.y), blue: CGFloat(rgb.z), alpha: 1)
    }

    func orbit(horizontal: CGFloat, vertical: CGFloat, magnification: CGFloat = 0) {
        yaw = min(0.26, max(-0.26, yaw - Float(horizontal) * 0.003))
        pitch = min(0.085, max(-0.035, pitch + Float(vertical) * 0.002))
        zoom = min(1.13, max(0.82, zoom * exp(-Float(magnification))))
        placeCamera()
    }

    func resetView() {
        yaw = 0
        pitch = 0
        zoom = 1
        placeCamera()
    }

    private func placeCamera() {
        let offset = shot.eye - shot.aim
        let radius = simd_length(offset)
        let azimuth = atan2(offset.x, offset.z) + yaw
        let altitude = asin(offset.y / radius) + pitch
        camera.simdPosition = shot.aim + radius * zoom * SIMD3(sin(azimuth)*cos(altitude), sin(altitude), cos(azimuth)*cos(altitude))
        // Every orbit has the same horizon. Inferring up from the node's
        // previous orientation accumulates roll while dragging and makes
        // Reset depend on the path taken through the view.
        camera.simdLook(at: shot.aim, up: [0, 1, 0], localFront: [0, 0, -1])
    }

    func setClay(_ enabled: Bool) {
        guard isClay != enabled else { return }
        isClay = enabled
        waterReflection?.isHidden = enabled
        let clay = SCNMaterial()
        clay.diffuse.contents = NSColor(srgbRed: 0.67, green: 0.65, blue: 0.61, alpha: 1)
        clay.roughness.contents = 0.84
        clay.lightingModel = .physicallyBased
        clay.isDoubleSided = true
        let veil = AtlasVeil.clayMaterial()
        for i in meshes.indices {
            let original = meshes[i].surface
            if enabled && meshes[i].clay == nil {
                let geometry = SCNGeometry(sources: original.sources.filter { $0.semantic == .vertex || $0.semantic == .normal },
                                           elements: original.elements)
                geometry.materials = [AtlasVeil(mesh: meshes[i].node.name) == nil ? clay : veil]
                meshes[i].clay = geometry
            }
            meshes[i].node.geometry = enabled ? meshes[i].clay : original
        }
        // The neutral sky makes the sculpted skyline visible during inspection.
        scene.background.contents = enabled ? scene.fogColor : scene.lightingEnvironment.contents
    }
}
