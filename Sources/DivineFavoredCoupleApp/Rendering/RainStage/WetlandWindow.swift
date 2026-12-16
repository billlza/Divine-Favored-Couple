import AppKit
import SceneKit

/// The park and its practical lights share one reflective plane with the authoring scene.
final class WetlandWindow {
    let reflection: SCNNode
    let pane: RainPane
    private let water: SCNMaterial
    private let lampMist = SCNNode()

    init(in room: RainSet) throws {
        pane = try RainPane(in: room)
        let datum = try room.required("PondDatum").simdWorldPosition
        let surfaces = room.scene.rootNode.childNodes { node, _ in
            node.geometry?.firstMaterial?.name == "Pond_glass"
        }
        guard surfaces.count == 1, let lake = surfaces.first, let mesh = lake.geometry, mesh.materials.count == 1 else {
            throw StageAssetError.missing("湿地水面")
        }
        let surface = SCNMaterial()
        surface.name = "Pond_glass"
        surface.lightingModel = .constant
        surface.diffuse.contents = NSColor(srgbRed: 0.22, green: 0.29, blue: 0.35, alpha: 1)
        surface.writesToDepthBuffer = false
        surface.shaderModifiers = [.fragment: Self.ripples]
        surface.setValue(NSNumber(value: Float(1)), forKey: "flow")
        // Each lamp is anchored on the bank. Its highlight follows the eye across the lake.
        let halo = SCNPlane(width: 1.66, height: 1.66)
        halo.materials = [Self.scattering()]
        room.scene.rootNode.addChildNode(lampMist)
        for index in 0..<8 {
            let position = try room.required("WetlandLight\(index)").simdWorldPosition
            surface.setValue(NSValue(scnVector3: SCNVector3(position)), forKey: "bulb\(index)")
            let aureole = SCNNode(geometry: halo)
            aureole.simdPosition = position + SIMD3(0, 0, 0.092)
            aureole.castsShadow = false
            aureole.renderingOrder = 2
            lampMist.addChildNode(aureole)
        }
        mesh.materials = [surface]
        water = surface
        lake.castsShadow = false
        lake.renderingOrder = 1

        let floor = RiverWater.reflector(width: 76, length: 17.44, falloff: 24,
                                        tint: NSColor(srgbRed: 0.277, green: 0.338, blue: 0.401, alpha: 1))
        floor.reflectionResolutionScaleFactor = 0.42
        floor.reflectivity = 0.68
        let mirror = SCNNode(geometry: floor)
        mirror.name = "Reflected wetland"
        mirror.simdPosition = datum
        mirror.castsShadow = false
        reflection = mirror
        room.scene.rootNode.addChildNode(mirror)
        try room.required("WetlandPark").enumerateHierarchy { node, _ in
            node.castsShadow = false
            for material in node.geometry?.materials ?? [] {
                material.isDoubleSided = true
                material.diffuse.mipFilter = .linear
            }
        }
    }

    func reduceMotion(_ enabled: Bool) {
        pane.reduceMotion(enabled)
        water.setValue(NSNumber(value: Float(enabled ? 0 : 1)), forKey: "flow")
    }

    func setClay(_ enabled: Bool) {
        pane.setClay(enabled)
        lampMist.isHidden = enabled
    }

    private static func scattering() -> SCNMaterial {
        let mist = SCNMaterial()
        mist.lightingModel = .constant
        mist.writesToDepthBuffer = false
        mist.blendMode = .add
        mist.shaderModifiers = [.fragment: """
            #pragma transparent
            #pragma body
            float2 q = (scn_node.inverseModelViewTransform * float4(_surface.position, 1)).xy;
            float d = length(q);
            float w = exp(-d * 6.) * .217 + exp(-d * 23.) * 1.45;
            _output.color = float4(w * float3(1., .421, .128), 1.);
            """]
        return mist
    }

    private static let ripples = """
        #pragma arguments
        float3 bulb0;
        float3 bulb1;
        float3 bulb2;
        float3 bulb3;
        float3 bulb4;
        float3 bulb5;
        float3 bulb6;
        float3 bulb7;
        float flow;
        #pragma transparent
        #pragma body
        float3 p = (scn_frame.inverseViewTransform * float4(_surface.position, 1)).xyz;
        // The unlit path has no lighting pass to populate _surface.view.
        float3 v = normalize(scn_frame.inverseViewTransform[3].xyz - p);
        float t = flow * scn_frame.time;
        float crest = .52 * sin(7.1*p.x - 19.3*p.z + t) + .23 * sin(9.3*p.x + 26.7*p.z - t*1.46);
        float band = 48.2*p.z + 2.7*crest + 2.6*sin(p.x*3.2 + 7.3*p.z - t*1.61);
        float jet = sin(band) + .64 * sin(19.3*p.x + 13.6*p.z - t*.92);
        float glint = .5 + .5 * cos(p.z*36.8 + 1.92*crest + 1.12*jet + t*2.7);
        float3 tint = float3(.076, .126, .166) * (1.0 + .17*crest + .081*jet);
        float3 sources[8] = {bulb0, bulb1, bulb2, bulb3, bulb4, bulb5, bulb6, bulb7};
        float lamps = 0.;
        for (int i=0; i<8; ++i) {
            float3 ray = normalize(sources[i]-p);
            float2 axis = normalize(ray.xz);
            float2 sight = normalize(v.xz);
            float side = dot(float2(axis.y, -axis.x), sight) + .008 * jet;
            float angle = dot(axis, sight);
            float height = ray.y - v.y + .075*crest + .045*jet;
            float flash = smoothstep(.18, .79, glint);
            float path = exp(-1600.*side*side - 7.*height*height);
            float spark = exp(-8900.*side*side - 78.*height*height);
            lamps += saturate(-angle) * (.38 * path + 1.48 * spark) * (.12 + .88 * flash);
        }
        _output.color.rgb = .673 * tint + float3(1., .476, .165) * lamps;
        _output.color.a = .38 + .16*glint + saturate(lamps) * .36;
        """
}
