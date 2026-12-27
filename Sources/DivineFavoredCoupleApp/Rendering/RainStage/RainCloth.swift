import SceneKit

/// UV0 carries the weave. The old robe also carries the light reaching each
/// fold and its signed curvature in a second, non-repeating set of coordinates.
enum RainCloth {
    case hemp, trim, silk, brocade, gauze

    init?(material: SCNMaterial) {
        switch material.name {
        case "Washed_hemp", "Faded_hemp": self = .hemp
        case "Pieced_hemp", "Worn_edge": self = .trim
        case "Silk_brocade": self = .brocade
        case "Silk_River": self = .gauze
        case let name? where name.hasPrefix("Silk_"): self = .silk
        default: return nil
        }
    }

    func prepare(_ material: SCNMaterial, on geometry: SCNGeometry) throws {
        material.isDoubleSided = true
        material.diffuse.mipFilter = .linear
        material.normal.mipFilter = .linear
        material.normal.intensity = self == .hemp ? 0.86 : 0.63
        material.specular.intensity = 0.58
        let weave = [material.diffuse, material.normal, material.roughness]
        if self == .gauze {
            // The outer skirt has one RGBA texture. USD also connects
            // its alpha to opacity. Sample it once, as in the Metal pass.
            material.transparent.contents = NSColor.white
            material.transparencyMode = .aOne
            material.transparent.mappingChannel = material.diffuse.mappingChannel
            material.transparent.mipFilter = .linear
        }
        if self == .brocade {
            guard weave.allSatisfy({ $0.contents is URL && $0.mappingChannel == 0 }),
                  geometry.sources(for: .texcoord).first?.componentsPerVector == 2 else {
                throw StageAssetError.missing("宽袖织纹 · " + (geometry.name ?? "绫罗"))
            }
            material.shaderModifiers = [.surface: Self.wovenRelief]
            return
        }
        guard self == .hemp else { return }
        let charts = geometry.sources(for: .texcoord)
        guard charts.count == 2,
              charts[1].vectorCount == geometry.sources(for: .vertex).first?.vectorCount,
              charts.allSatisfy({ $0.componentsPerVector == 2 && $0.vectorCount > 0 && $0.usesFloatComponents }),
              weave.allSatisfy({ $0.contents is URL && $0.mappingChannel == 0 }) else {
            throw StageAssetError.missing("旧衫衣褶 · " + (geometry.name ?? "麻布"))
        }
        material.shaderModifiers = [
            .geometry: """
                #pragma varyings
                float2 hempFold;
                #pragma body
                out.hempFold = _geometry.texcoords[1];
                """,
            .surface: """
                #pragma body
                // SceneKit inverts V on import. It now increases towards a
                // recess, where the damp cloth is darker and smoother.
                float covered = saturate(in.hempFold.x);
                float valley = 2. * saturate(in.hempFold.y) - 1.;
                float diffuseReturn = .18 + 1.105 * exp(-2.36 * covered);
                _surface.diffuse.rgb *= diffuseReturn * exp(-.478 * valley);
                _surface.roughness = clamp(_surface.roughness - .065 - .045 * valley, .28, .95);
                """
        ]
    }

    // The USD sleeves have smooth normals and face-varying UVs, but no tangents.
    // On a skewed panel SceneKit may reverse its bitangent mid-fold. Read the
    // sampled normal in that (non-orthogonal) basis using its cofactors. Then
    // reapply it with an orthogonal frame and the handedness of the UV chart.
    // Both determinants change sign with screen orientation. V flips on import.
    private static let wovenRelief = """
        #pragma body
        float3 n = _surface.geometryNormal;
        float3 t = _surface.tangent;
        float3 b = _surface.bitangent;
        float3 mapped = _surface.normal;
        float3 px = dfdx(_surface.position), py = dfdy(_surface.position);
        float2 ux = dfdx(_surface.diffuseTexcoord), uy = dfdy(_surface.diffuseTexcoord);
        float winding = sign(dot(cross(px, py), n)) * sign(ux.y * uy.x - ux.x * uy.y);
        float3 across = cross(n, t);
        float determinant = dot(across, b);
        if (abs(determinant) > .001 && winding != 0.) {
            float3 local = float3(dot(mapped, cross(b, n)), dot(mapped, across), dot(mapped, cross(t, b)));
            float3 weft = normalize(across);
            float3 warp = cross(weft, n);
            float3 relief = warp * local.x + weft * (winding * local.y) + n * local.z;
            _surface.normal = sign(determinant) * normalize(relief);
            // The raised weft catches a broader ivory sheen at a grazing
            // angle. Follow the UV chart as the elbow turns in the wind.
            float3 eye = normalize(_surface.view);
            float rim = 1. - saturate(abs(dot(eye, _surface.normal)));
            float warpView = dot(warp, eye);
            float sheen = rim * rim * (1. - .78 * warpView * warpView);
            _surface.diffuse.rgb *= 1. + float3(.145,.129,.109) * sheen;
            _surface.roughness = max(.26, _surface.roughness - .076 * sheen);
        }
        """
}
