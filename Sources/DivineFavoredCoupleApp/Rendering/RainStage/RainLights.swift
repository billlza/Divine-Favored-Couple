import AppKit
import SceneKit

enum RainLights {
    private struct Practical {
        let eye, target: SIMD3<Float>
        let color: NSColor
        let intensity: CGFloat
        let shadow: Bool
    }

    static func install(in scene: SCNScene, set: RainStageSet) {
        let warm = NSColor(srgbRed: 1, green: 0.76, blue: 0.55, alpha: 1)
        let blue = NSColor(srgbRed: 0.65, green: 0.78, blue: 1, alpha: 1)
        let ivory = NSColor(srgbRed: 1, green: 0.92, blue: 0.79, alpha: 1)
        let fills: [Practical]
        switch set {
        case .rental:
            fills = [.init(eye: [0.82,1.405,-0.53], target: [0,0.78,-0.22], color: warm, intensity: 235, shadow: true),
                     .init(eye: [-0.60,2.0,-1.30], target: [0,0.85,0], color: blue, intensity: 355, shadow: false),
                     .init(eye: [-0.16,1.95,1.15], target: [0,0.96,-0.39], color: ivory, intensity: 235, shadow: false)]
        case .flute:
            fills = [.init(eye: [-1.35,2.65,1.6], target: [0,1.36,0], color: .white, intensity: 445, shadow: false),
                     .init(eye: [1.45,2.05,0.72], target: [0,1.20,0], color: ivory, intensity: 190, shadow: false),
                     .init(eye: [1.1,2.4,-1.40], target: [0,1.40,0], color: .white, intensity: 360, shadow: false)]
        case .hut:
            fills = [.init(eye: [-0.85,1.84,-1.30], target: [0,1.1,0.1], color: blue, intensity: 515, shadow: false),
                     .init(eye: [-0.98,1.32,0.48], target: [0.03,1.32,-0.2], color: warm, intensity: 116, shadow: false),
                     .init(eye: [0.92,2.18,1.24], target: [0,1.16,-0.2], color: NSColor(srgbRed: 0.94, green: 0.95, blue: 1, alpha: 1), intensity: 395, shadow: true)]
        case .landing:
            fills = [.init(eye: [-0.5,2.05,0.32], target: [0,0,-0.2], color: blue, intensity: 560, shadow: true),
                     .init(eye: [0.91,1.03,0.75], target: [0,0,-0.2], color: ivory, intensity: 180, shadow: false)]
        }
        for source in fills {
            let node = SCNNode()
            let lamp = SCNLight()
            lamp.type = .spot
            lamp.spotInnerAngle = 62
            lamp.spotOuterAngle = 118
            lamp.color = source.color
            lamp.intensity = source.intensity * (set == .landing ? 0.040 : 0.025)
            lamp.attenuationStartDistance = 0.20
            lamp.attenuationEndDistance = 9
            lamp.castsShadow = source.shadow
            lamp.shadowMapSize = .init(width: 1024, height: 1024)
            lamp.shadowRadius = 3
            lamp.shadowBias = 0.001
            lamp.shadowSampleCount = 8
            node.light = lamp
            node.simdPosition = source.eye
            scene.rootNode.addChildNode(node)
            node.simdLook(at: source.target)
        }
        let dome = SCNNode()
        dome.light = SCNLight()
        dome.light?.type = .ambient
        dome.light?.color = NSColor(srgbRed: 0.76, green: 0.82, blue: 0.88, alpha: 1)
        dome.light?.intensity = set == .flute ? 165 : (set == .hut ? 8 : 6)
        scene.rootNode.addChildNode(dome)
        scene.background.contents = NSColor(srgbRed: 0.14, green: 0.20, blue: 0.24, alpha: 1)
        scene.lightingEnvironment.contents = NSColor(srgbRed: 0.51, green: 0.55, blue: 0.60, alpha: 1)
        scene.lightingEnvironment.intensity = 0.34
        if set == .flute {
            // Soft daylight from the open bank shapes the cheeks and the curved corneas.
            let sky = SCNNode()
            let sun = SCNLight()
            sun.type = .directional
            sun.color = NSColor(srgbRed: 1, green: 0.95, blue: 0.90, alpha: 1)
            sun.intensity = 300
            sun.castsShadow = true
            sun.orthographicScale = 7.5
            sun.shadowMapSize = CGSize(width: 2048, height: 2048)
            sun.shadowRadius = 4
            sun.shadowSampleCount = 12
            sun.shadowBias = 0.0008
            sky.light = sun
            sky.simdPosition = [4.2,4.16,7.8]
            sky.simdLook(at: [0,1.37,-2.4])
            scene.rootNode.addChildNode(sky)
            let mist = NSColor(srgbRed: 0.86, green: 0.89, blue: 0.88, alpha: 1)
            scene.background.contents = mist
            scene.fogColor = mist
            scene.fogStartDistance = 4.3
            scene.fogEndDistance = 33
            scene.fogDensityExponent = 1.0
        }
    }
}
