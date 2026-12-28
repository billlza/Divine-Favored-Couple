import AppKit
import SceneKit

/// Thin optical surfaces on the still landscape. Their geometry lives in
/// USD, while the travelling waves use the live event clock in Metal.
enum AtlasVeil: String {
    case silentGlass, shear, wrath, fireTrail, milkyWay, waterIntent

    init?(mesh: String?) {
        // Moving pieces carry a Sequence_<index>_ prefix. Match the
        // material suffix, so rearranging the skeleton keeps the finish.
        guard let mesh, let tag = mesh.range(of: "Detail_", options: .backwards),
              tag.lowerBound == mesh.startIndex || mesh.hasPrefix("Sequence_") else { return nil }
        self.init(rawValue: String(mesh[tag.upperBound...]))
    }

    func configure(_ node: SCNNode, geometry: SCNGeometry, focus: SIMD3<Float>) throws {
        guard let existing = geometry.firstMaterial, geometry.materials.count == 1,
              let skin = existing.copy() as? SCNMaterial else {
            throw StageAssetError.missing(rawValue)
        }
        skin.writesToDepthBuffer = false
        skin.isDoubleSided = true
        skin.blendMode = .alpha
        skin.shaderModifiers = [.fragment: fragment(centredOn: focus)]
        geometry.materials = [skin]
        node.castsShadow = false
        node.renderingOrder = self == .silentGlass ? 6 : 5
    }

    static func clayMaterial() -> SCNMaterial {
        let clay = SCNMaterial()
        clay.diffuse.contents = NSColor(white: 0.77, alpha: 1)
        clay.lightingModel = .constant
        clay.writesToDepthBuffer = false
        clay.isDoubleSided = true
        clay.transparency = 0.09
        return clay
    }

    // The snapshot renderer composites premultiplied linear colour.
    // Multiplying only the alpha channel makes a transparent veil glow
    // across the subject and obscures the expression behind it.
    private func fragment(centredOn focus: SIMD3<Float>) -> String {
        let highlight = "float2(\(focus.y),\(focus.z))"
        let shader: String = switch self {
        case .silentGlass:
            """
            #pragma transparent
            #pragma body
            float facing = saturate(abs(dot(normalize(_surface.normal),normalize(_surface.view))));
            float rim = pow(1.-facing, 2.7);
            float3 point = (scn_frame.inverseViewTransform * float4(_surface.position,1.)).xyz;
            float tide = .5 + .5 * cos(point.y*34. + sin(2.17*point.z) + sin(2.31*point.x));
            float line = smoothstep(.49,.87,rim) * tide;
            _output.color.rgb = mix(float3(.12,.39,.48),float3(.63,1.13,1.41),rim+line*.21);
            _output.color.a = .011 + .29*rim + .16*line;
            """
        case .shear:
            """
            #pragma transparent
            #pragma body
            float3 point = (scn_frame.inverseViewTransform * float4(_surface.position,1.)).xyz;
            float pulse = exp(-.37 * length(point.yz - \(highlight)));
            float gloss = .5 + .5*cos(point.y * 1.31 + point.z*13.41);
            _output.color.rgb = mix(float3(.071,.31,.87),float3(.93,1.51,2.13),pulse);
            _output.color.a = .023 + .31*pulse + .05*gloss;
            """
        case .wrath:
            """
            #pragma transparent
            #pragma body
            float3 point = (scn_frame.inverseViewTransform * float4(_surface.position,1.)).xyz;
            float3 normal = normalize((scn_frame.inverseViewTransform * float4(_surface.normal,0.)).xyz);
            float up = saturate(.47 + .53*dot(normal,float3(.371,.861,-.347)));
            float rim = 1. - saturate(abs(dot(normalize(_surface.normal),normalize(_surface.view))));
            float heat = .5 + .5*sin(dot(point,float3(5.1,-11.7,7.1)) + sin(7.37*point.z));
            _output.color.rgb = float3(.217,.019,.003) + float3(.97,.217,.043)*up*(.53+heat)
                              + float3(2.13,.73,.17)*rim*rim*rim;
            _output.color.a = .97;
            """
        case .fireTrail:
            """
            #pragma transparent
            #pragma body
            float3 point = (scn_frame.inverseViewTransform * float4(_surface.position,1.)).xyz;
            float curl = .5 + .5*sin(dot(point,float3(5.1,-11.7,7.1)));
            _output.color.rgb = mix(float3(.63,.083,.019),float3(1.93,.931,.21),curl);
            _output.color.a = .041 + .29*curl;
            """
        case .milkyWay, .waterIntent:
            """
            #pragma transparent
            #pragma body
            float rim = 1. - saturate(abs(dot(normalize(_surface.normal),normalize(_surface.view))));
            _output.color.rgb += float3(.137,.27,.37)*rim;
            _output.color.a = .173 + .37*rim*rim;
            """
        }
        return shader + "\n_output.color.rgb *= _output.color.a;"
    }
}
