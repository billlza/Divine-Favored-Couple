import AppKit
import SceneKit

/// A fixed instant in the landscape atlas. The walking renderer animates
/// the same lake independently, driven by the events on the western ledge.
enum AtlasWater {
    case lanternCanal, jadePond, coldSpring

    var surface: String {
        switch self {
        case .lanternCanal: "Blue_hour_water_with_broken_lantern_reflections"
        case .jadePond: "Deep_jade_pond_with_soft_ripples"
        case .coldSpring: "Detail_drownedSilver"
        }
    }

    func configure(_ floor: SCNFloor, water: SCNMaterial, scene: SCNScene, lens: SCNCamera) {
        water.writesToDepthBuffer = false
        switch self {
        case .coldSpring:
            // Keep the thin links legible in the reflection and separate
            // the near crossing from the more distant rock faces.
            floor.reflectionResolutionScaleFactor = 0.92
            scene.fogStartDistance = 10.0
            scene.fogEndDistance = 182
            scene.fogColor = NSColor(srgbRed: 0.159, green: 0.264, blue: 0.349, alpha: 1)
            scene.fogDensityExponent = 1.02
            scene.lightingEnvironment.intensity = 1.02
            lens.bloomIntensity = 0.293
            lens.bloomThreshold = 0.927
            lens.screenSpaceAmbientOcclusionRadius = 0.613
            lens.screenSpaceAmbientOcclusionIntensity = 0.261
            water.shaderModifiers = [.fragment: Self.coldSpringSurface]
        case .lanternCanal, .jadePond:
            water.shaderModifiers = [.fragment: """
                #pragma transparent
                #pragma body
                float facing = abs(dot(normalize(_surface.normal), normalize(_surface.view)));
                _output.color.a = 0.16 + 0.36 * facing;
                """]
        }
    }

    // Evaluate the slope across the wind in world metres. Fade out the
    // short waves as a pixel grows wider than their period in a long shot.
    private static let coldSpringSurface = """
        #pragma transparent
        #pragma body
        float3 world = (scn_frame.inverseViewTransform * float4(_surface.position, 1.)).xyz;
        float2 p = world.xz;
        float reach = length(_surface.position);
        float2 across = float2(dot(p, float2(0.765, 0.644)), dot(p, float2(-0.644, 0.765)));
        float2 uv = across * float2(1.37, 4.95);
        uv.y += 1.27 * sin(0.45 * across.x + sin(0.91 * across.y));
        float angle = abs(dot(normalize(_surface.normal), normalize(_surface.view)));
        float fresnel = pow(1. - saturate(angle), 3.);
        float slope = 0.;
        float rough = 0.;
        float amplitude = 0.85;
        for (int octave = 0; octave < 3; ++octave) {
            float2 cell = floor(uv);
            float2 f = fract(uv);
            float4 x = cell.x + float4(0., 1., 0., 1.);
            float4 y = cell.y + float4(0., 0., 1., 1.);
            x = fract(x * 0.1237);
            y = fract(y * 0.1733);
            float4 n = fract((x + y + 5.37) * (x * y * 43.19 + x * 21.1 + y * 7.31));
            float2 s = f * f * (3. - 2. * f);
            float2 h = mix(n.xz, n.yw, s.x);
            float visible = 1. - smoothstep(0.41, 1.67, length(fwidth(uv)));
            slope += amplitude * visible * (h.y - h.x) * (6. * f.y * (1. - f.y));
            rough += amplitude * visible * (mix(h.x, h.y, s.y) - 0.5);
            uv = float2(1.87 * uv.x - 0.19 * uv.y, 2.07 * uv.y + 0.53 * uv.x) + 7.39;
            amplitude *= 0.57;
        }
        float fleck = smoothstep(0.27, 0.89, slope + 0.28 * rough);
        float3 depth = mix(float3(0.006, 0.027, 0.047), float3(0.033, 0.093, 0.131), fresnel);
        float3 body = mix(depth, float3(0.091, 0.144, 0.23), 0.22 * smoothstep(33., 90., reach));
        _output.color.rgb = mix(_output.color.rgb, body, 0.91)
                          + (0.217 * fleck * fleck + 0.017 * rough) * float3(0.52, 0.86, 1.);
        _output.color.a = saturate(0.46 - 0.19 * fresnel - 0.32 * slope + 0.18 * rough);
        """
}
