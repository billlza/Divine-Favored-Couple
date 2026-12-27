import SceneKit

/// Both leaves of the paper window share one weather field. Sample it in
/// the world frame so the wind crosses the centre post without restarting.
final class HutWindow {
    private typealias Path = RetreatPath
    private let leaves: [SCNMaterial]

    init(_ room: SCNNode) throws {
        let panes = room.childNodes { part, _ in
            part.geometry?.name?.hasPrefix("Oiled_window_paper") == true
        }
        guard panes.count == 2 else { throw StageAssetError.missing("油纸窗扇") }
        var surfaces: [SCNMaterial] = []
        for pane in panes {
            guard let paper = pane.geometry?.firstMaterial, paper.name == "Lattice_wash" else {
                throw StageAssetError.missing("窗纸透光材质")
            }
            if !surfaces.contains(where: { $0 === paper }) { surfaces.append(paper) }
        }
        leaves = surfaces
        for paper in leaves {
            var modifiers = paper.shaderModifiers ?? [:]
            guard modifiers[.fragment] == nil else { throw StageAssetError.missing("窗纸光照通道") }
            modifiers[.fragment] = Self.transmission
            paper.shaderModifiers = modifiers
        }
        reset()
    }

    func reset() {
        illuminate(at: 0, rain: 0, heat: 0)
    }

    func sample(_ t: Float, heat: Float) {
        let wet = Path.ease(t, 8.46, 10.65) - Path.ease(t, RefugePath.arrive, Path.rest)
        illuminate(at: t, rain: wet, heat: heat)
    }

    private func illuminate(at time: Float, rain: Float, heat: Float) {
        for paper in leaves {
            paper.setValue(NSValue(scnVector3: SCNVector3(time, rain, heat)), forKey: "paperWeather")
        }
    }

    // Short diagonal veils of rain catch the transmitted light. The
    // nearest branch breaks the glow at the top of the paper. The actual
    // bamboo lattice remains in front, occluding the effect on either side.
    private static let transmission = """
        #pragma arguments
        float3 paperWeather;
        #pragma body
        float2 p = (scn_frame.inverseViewTransform * float4(_surface.position, 1.)).xy;
        float t = paperWeather.x;
        float wet = paperWeather.y;
        float heat = paperWeather.z;
        float gust = sin(2.84*t + 1.2*p.x) + .32*sin(5.3*t + 2.1*p.y);
        float across = p.x - .22*p.y + .006*gust;
        float lane = floor(37.*across);
        float seed = fract(sin(lane * 14.176) * 1877.34);
        float fall = fract(1.96*p.y + seed*4.3 + t*(1.42 + .67*seed));
        float dropDistance = abs(fract(37.*across) - (.24 + .53*seed));
        float drops = (1. - smoothstep(.015, .17, dropDistance)) * (1. - smoothstep(.01, .35, fall));
        float vein = p.y - 2.02 + .32*(p.x + .88) + .046*sin(8.*p.x + .39*gust) + .018*gust;
        // Smaller moving twigs and a spray of narrow leaves share the
        // stem's bend. Fade the leaflets at a distance to avoid shimmer.
        float reach = smoothstep(-1.58,-.71,p.x);
        float fork = vein + .13*sin(5.2*p.x + .34*gust) + .12;
        float branch = 1. - smoothstep(.011,.056,abs(vein));
        float leaf = 1. - smoothstep(.005,.032,abs(fork));
        float needles = .5 + .5*sin(93.*p.x - 31.*fork + .41*gust);
        float resolved = 1. - smoothstep(.012,.042,fwidth(p.x));
        leaf += (.19 + .54*needles*resolved)*(1.-smoothstep(.024,.14,abs(fork)));
        float shadow = saturate(branch + .52*leaf)*reach;
        float haze = .5 + .5*sin(4.6*p.x + 3.9*p.y + gust);
        float transmitted = (1. - .38*shadow - .19*drops) * (.71 + .29*haze);
        float3 blue = float3(.014, .041, .078) * wet;
        // The fire moves below the sill. Its amber bounce breaks
        // across the wet fibres while the upper paper stays cool.
        float ember = .5 + .5*sin(7.3*p.x - 4.6*t + 1.92*sin(8.1*p.y + 2.17*t));
        float back = saturate(1.08 - .68*(p.y - 1.16) + .15*(ember-.5));
        float3 amber = float3(.44,.146,.027)*heat*back*(.78+.42*ember);
        float bead = smoothstep(.81,.98,fall)*(1.-smoothstep(.012,.105,dropDistance));
        amber *= 1. + .28*bead;
        _output.color.rgb *= 1. - wet*(.19*shadow + .14*drops + .09*haze);
        _output.color.rgb += (blue + amber) * transmitted;
        """
}
