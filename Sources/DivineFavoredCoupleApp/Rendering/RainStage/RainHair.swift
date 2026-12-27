import SceneKit

/// The atlas is shared, but a tapered strand, ordered bangs and a wraparound
/// sheet need different coverage and depth on both the river and the hut stage.
enum RainHair {
    case fibre, brow, tassel, fringe, temple, soaked, sidelock, tips, riverLengths, undercoat, card

    init?(material: SCNMaterial, geometry: SCNGeometry, in stage: RainStageSet) {
        switch material.name {
        case "Lashes_and_roots", "Guard_hairs", "Soft_sable_brow":
            self = .fibre
        case "Brushed_sable":
            self = .brow
        case "Blue_tassel", "Silver_tassel":
            self = .tassel
        case "Tapered_sidelocks":
            self = .tips
        case "Combed_black_hair", "Satin_forelocks":
            switch geometry.name {
            case HairLayers.sceneCap: self = .undercoat
            case "Swept_forelocks": self = .fringe
            case "Temple_sweep": self = .temple
            case "Storm_Rain_locks": self = .soaked
            case "Falling_sidelocks": self = .sidelock
            case let name? where stage == .flute && HairLayers.riverside.contains(name):
                self = .riverLengths
            default: self = .card
            }
        default: return nil
        }
    }

    func prepare(_ material: SCNMaterial, on node: SCNNode) {
        material.transparencyMode = .aOne
        // The albedo atlas already carries fractional strand coverage.
        // A second copy as an opacity map squares that coverage. The clay
        // pass still needs its own mask because it replaces the albedo.
        material.transparent.contents = NSColor.white
        material.transparent.mappingChannel = material.diffuse.mappingChannel
        material.isDoubleSided = true
        material.specular.intensity = 0.30
        // Fine hairs carry their true fractional area in the atlas.
        material.diffuse.mipFilter = self == .fibre || self == .tassel ? .none : .linear
        material.transparent.mipFilter = material.diffuse.mipFilter
        switch self {
        case .fibre:
            material.lightingModel = .constant
            material.writesToDepthBuffer = false
        case .brow:
            // The projected hairs carry pigment, relief and a soft boundary.
            // Let the skin show between them and keep the raised hairs visible.
            material.normal.mipFilter = .linear
            material.writesToDepthBuffer = false
        case .tassel:
            // One alpha profile per strand. Draw over the transparent lengths.
            material.writesToDepthBuffer = false
            node.renderingOrder = 1
        case .fringe, .temple:
            // Both arcs meet in the same backlight. Only the denser sweep
            // over the ear writes depth. The bangs blend over the eyebrows.
            material.writesToDepthBuffer = self == .temple
            let coverage = self == .temple ? Self.coverage : Self.bangs
            material.shaderModifiers = [.fragment: coverage, .surface: Self.sweptSheen]
        case .soaked:
            // Fine lashes and eyebrows also blend without writing depth.
            // Draw the wet layer in front of them while she sits on the mat.
            node.renderingOrder = 1
            material.writesToDepthBuffer = false
            material.shaderModifiers = [.fragment: Self.soakedLocks, .surface: Self.drenched]
        case .sidelock, .tips:
            // The inner sheet covers the temple. Blend the overlapping
            // ribbons over it without cutting holes in their neighbours.
            material.writesToDepthBuffer = self == .sidelock
            material.shaderModifiers = [.fragment: Self.fallingLock, .surface: Self.roots]
        case .riverLengths:
            // The breeze separates the four transparent sheets. A depth write
            // from the near one otherwise punches gaps through the next lock.
            material.writesToDepthBuffer = false
            material.shaderModifiers = [.fragment: Self.windswept]
            RainLights.bindReflections(to: material, in: .flute)
            for map in [material.diffuse, material.normal, material.roughness] {
                map.maxAnisotropy = 4
                map.mipFilter = .linear
            }
        case .undercoat, .card:
            // Draw the continuous cap first. A partially transparent temple
            // strand can otherwise write depth before the cap has filled in
            // its background, leaving flecks of the room visible through it.
            if self == .undercoat { node.renderingOrder = -1 }
            material.writesToDepthBuffer = true
            material.shaderModifiers = [.fragment: Self.coverage]
        }
    }

    // Sparse ends carry a wider range of projected fibre directions.
    // Broaden the lobe at grazing angles on both crossing layers.
    // Sample coverage before the two fragment masks diverge, preserving
    // the authored roughness on dense fibres and in a face-on view.
    private static let sweptSheen = """
        #pragma body
        float facing = saturate(abs(dot(normalize(_surface.normal), normalize(_surface.view))));
        float spread = 1.0 - facing;
        float r = _surface.roughness;
        float ends = smoothstep(.38, .74, _surface.diffuseTexcoord.y);
        float sparse = 1.0 - saturate(_surface.diffuse.a);
        float variance = .44 * spread * (spread + sparse) + .138 * ends;
        _surface.roughness = sqrt(saturate(r * r + variance));
        """

    // Along each ribbon U is constant down the length of a strand. Recover
    // that direction in view space after skinning. A reversal on the back of
    // the card cancels in the squared longitudinal half angles.
    private static let windswept = """
        #pragma arguments
        float3 fillPosition;
        float4 reflectedBank;
        #pragma transparent
        #pragma body
        float3 point = _surface.position;
        float u = _surface.diffuseTexcoord.x;
        float3 strand = dfdx(point) * dfdy(u) - dfdy(point) * dfdx(u);
        float energy = dot(strand, strand);
        strand *= rsqrt(max(energy, 1.e-20));
        float3 eye = normalize(_surface.view);
        float3 normal = normalize(_surface.normal);
        float roughness = clamp(_surface.roughness, .27, .75);
        float3 sky = normalize((scn_frame.viewTransform * float4(fillPosition, 1.)).xyz - point);
        float3 bank = normalize((scn_frame.viewTransform * float4(reflectedBank.xyz, 1.)).xyz - point);
        float3 sunHalf = normalize(sky + eye);
        float primary = dot(sunHalf, strand);
        float secondary = dot(normalize(bank + eye), strand);
        float facing = .16 + .84 * smoothstep(.30, 1., abs(dot(normal, sunHalf)));
        float edge = .78 - .53 * abs(dot(eye, normal));
        float variance = roughness * roughness;
        float direct = exp(-primary * primary / (.007 + .144 * variance));
        float bounce = exp(-secondary * secondary / (.021 + .217 * variance));
        float pigment = clamp(_surface.diffuse.g / .011, .17, 1.61);
        float3 sheen = .072 * facing * direct * float3(.944, .951, .991)
                     + .055 * edge * bounce * float3(.664, .797, 1.);
        float alpha = _output.color.a;
        if (alpha < .004) discard_fragment();
        _output.color.rgb += sheen * smoothstep(1.e-20, 6.e-19, energy) * pigment;
        _output.color.a = smoothstep(.028, .845, alpha);
        """

    private static let drenched = """
        #pragma body
        _surface.roughness = sqrt(.124 + .74 * _surface.roughness * _surface.roughness);
        """

    private static let soakedLocks = """
        #pragma transparent
        #pragma body
        float v = _surface.diffuseTexcoord.y;
        float u = fract(8. * _surface.diffuseTexcoord.x) - .5;
        float roots = smoothstep(.194 + .14 * abs(u), .521, v);
        float edge = u + .035 * sin(20. * v + 14. * u);
        float coverage = 1. - smoothstep(.19, .49, abs(edge));
        float taper = 1. - .32 * smoothstep(.698, .995, v);
        float stroke = saturate((_surface.diffuse.g - .004) * 123.);
        float fibre = .852 + .148 * stroke;
        float3 eye = normalize(_surface.view);
        float facing = saturate(dot(normalize(_surface.normal), eye));
        float glint = .002 + .008 * smoothstep(.58, .966, facing);
        _output.color.rgb += glint * float3(.79, .887, 1.) * (stroke * .64 + .36) * _output.color.a;
        // SceneKit combines this pass with a premultiplied colour. Leave
        // no residual highlight on the transparent upper portion of the lock.
        _output.color *= roots * taper * coverage * fibre;
        if (_output.color.a < .006) discard_fragment();
        """

    private static let bangs = """
        #pragma transparent
        #pragma body
        // At a grazing angle the ray crosses a thicker bundle. Preserve
        // fractional coverage on the separated ends and at the brows.
        float browAlpha = saturate(_output.color.a);
        float browFace = abs(dot(normalize(_surface.normal), normalize(_surface.view)));
        float grazing = 1. - smoothstep(.1, .56, browFace);
        float browRoot = 1. - smoothstep(.68, .91, _surface.diffuseTexcoord.y);
        float leaf = smoothstep(.01, .91, browAlpha);
        _output.color.a = mix(leaf, 1. - pow(1. - browAlpha, 3.), grazing * browRoot);
        """

    // The top of a sidelock overlaps the transverse sweep at the temple.
    // Break up the transition across each of the eight atlas lanes. Keep
    // enough coverage over the scalp while the underlying curl shows through.
    private static let fallingLock = """
        #pragma transparent
        #pragma body
        float2 uv = _surface.diffuseTexcoord;
        float across = fract(uv.x * 8.);
        float span = .46 + .0905 * sin(13. * across) + .0445 * cos(35. * across);
        float density = mix(.55, 1., smoothstep(0., span, uv.y));
        float coverage = density * smoothstep(.048, .71, _output.color.a);
        if (coverage < .073) discard_fragment();
        _output.color.a = coverage;
        """

    private static let coverage = """
        #pragma transparent
        #pragma body
        if (_output.color.a < 0.10) discard_fragment();
        _output.color.a = smoothstep(0.06, 0.53, _output.color.a);
        """

    // At the temple, several crossing tufts are represented by one ribbon.
    // Broaden its reflection under the fringe. SceneKit measures V from the
    // root down, opposite to the Blender chart in sidelocks.py.
    private static let roots = """
        #pragma body
        float overlap = 1.0 - smoothstep(0.12, 0.30, _surface.diffuseTexcoord.y);
        float r = _surface.roughness;
        _surface.roughness = sqrt(saturate(r * r + 0.46 * overlap));
        """
}
