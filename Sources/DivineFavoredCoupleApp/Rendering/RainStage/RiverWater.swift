import AppKit
import SceneKit

enum RiverWater {
    static func install(in bank: RainSet) throws -> SCNNode {
        let channels = bank.scene.rootNode.childNodes { node, _ in
            node.geometry?.materials.contains { $0.name == "Silt_green_water" } == true
        }
        let datum = try bank.required("WaterReflectionDatum")
        guard channels.count == 1, let channel = channels.first, let surface = channel.geometry,
              surface.materials.count == 1 else {
            throw StageAssetError.missing("溪畔水面")
        }

        // The exporter retains the metric, Z-up vertex domain beneath the Y-up scene root.
        let water = SCNMaterial()
        water.name = "Silt_green_water"
        water.lightingModel = .physicallyBased
        water.diffuse.contents = NSColor(srgbRed: 0.32, green: 0.43, blue: 0.40, alpha: 1)
        water.roughness.contents = 0.21
        water.writesToDepthBuffer = false
        water.shaderModifiers = [
            .geometry: """
                #pragma body
                float2 dir = float2(0.905, -0.425);
                float2 crossflow = float2(-dir.y, dir.x);
                float2 p = _geometry.position.xy;
                float a = 12.0 * dot(p, dir) + 2.5 * dot(p, crossflow) - 1.21 * scn_frame.time;
                float b = 7.5 * dot(p, dir) - 6.0 * dot(p, crossflow) - 0.87 * scn_frame.time;
                _geometry.position.z += 0.0024 * sin(a) + 0.0015 * sin(b);
                float2 slope = 0.0024 * cos(a) * (12.0 * dir + 2.5 * crossflow)
                             + 0.0015 * cos(b) * (7.5 * dir - 6.0 * crossflow);
                _geometry.normal = normalize(_geometry.normal - float3(slope, 0.0));
                """,
            .fragment: """
                #pragma transparent
                #pragma body
                float facing = abs(dot(normalize(_surface.normal), normalize(_surface.view)));
                _output.color.a = 0.18 + 0.24 * facing;
                """
        ]
        surface.materials = [water]
        channel.renderingOrder = 3

        // A finite planar reflection observes the actual rocks and banks from the
        // current view. The displaced channel above it supplies the moving surface.
        let mirror = reflector(width: 54, length: 13, falloff: 16,
                               tint: NSColor(srgbRed: 0.30, green: 0.37, blue: 0.33, alpha: 1))
        let node = SCNNode(geometry: mirror)
        node.name = "Reflected bank"
        // The datum's local X axis follows the river. A SceneKit floor's normal is +Y.
        node.simdPosition = datum.simdWorldPosition
        let crossBank = datum.simdWorldRight
        node.simdEulerAngles.y = -atan2(crossBank.z, crossBank.x)
        bank.scene.rootNode.addChildNode(node)
        return node
    }

    static func reflector(width: CGFloat, length: CGFloat, falloff: CGFloat, tint: NSColor) -> SCNFloor {
        let floor = SCNFloor()
        floor.width = width
        floor.length = length
        floor.reflectivity = 0.59
        floor.reflectionFalloffStart = 1
        floor.reflectionFalloffEnd = falloff
        floor.reflectionResolutionScaleFactor = 0.42
        let bed = SCNMaterial()
        bed.lightingModel = .physicallyBased
        bed.diffuse.contents = tint
        bed.roughness.contents = 0.30
        floor.materials = [bed]
        return floor
    }

}
