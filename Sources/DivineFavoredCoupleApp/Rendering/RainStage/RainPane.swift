import SceneKit

/// The drops are small meshes on the outside of the sash. The large ones reuse
/// a wet channel and drain at the sill, without a timer or per-frame allocations.
final class RainPane {
    struct Run {
        let bottom, top, start: Float
        let duration: TimeInterval
        private let offset: Float

        init(bottom: Float, top: Float, start: Float, duration: TimeInterval) {
            self.bottom = bottom
            self.top = top
            self.start = start
            self.duration = duration
            // The Blender pose describes a distance along the channel. Invert the nonuniform
            // speed curve once so the very first animated frame agrees with that pose.
            let target = (top - start) / (top - bottom)
            var low: Float = 0, high: Float = 1
            for _ in 0..<24 {
                let mid = (low + high) / 2
                if Self.fraction(mid) < target { low = mid } else { high = mid }
            }
            offset = low
        }

        private static func fraction(_ t: Float) -> Float {
            // The meniscus pins twice on the way down. Derivative stays non-negative.
            t - sin(4 * .pi * t) * (0.87 / (4 * .pi))
        }

        func sample(at time: TimeInterval) -> (height: Float, scale: Float) {
            let phase = offset + Float(time / duration)
            let t = phase - floor(phase)
            let edge = min(1, min(t, 1 - t) * 11)
            return (top - (top - bottom) * Self.fraction(t), edge * edge * (3 - 2 * edge))
        }
    }

    private static let key = "pane.condensation"
    private let runners: [(node: SCNNode, run: Run)]
    private let glazing: [SCNNode]
    private var still: Bool?

    init(in set: RainSet) throws {
        let root = try set.required("RainOnGlass")
        let foot = try set.required("RainFoot")
        let head = try set.required("RainHead")
        let low = foot.simdPosition.z + 0.018
        let high = head.simdPosition.z - 0.018
        guard foot.parent === root, head.parent === root, high > low,
              head.simdWorldPosition.y > foot.simdWorldPosition.y else { throw StageAssetError.missing("雨窗上下沿") }

        let beads = Self.coating(name: "Night_rain", order: 6, shader: Self.highlights)
        let traces = Self.coating(name: "Water_tracks", order: 5, shader: Self.streaks)
        let pane = Self.coating(name: "Glass_veil", order: 4, shader: Self.haze)
        var covered: [SCNNode] = []
        var panes = 0, trails = 0, drops = 0
        root.enumerateChildNodes { node, _ in
            guard let geometry = node.geometry, geometry.materials.count == 1 else { return }
            node.castsShadow = false
            switch geometry.firstMaterial?.name {
            case "Glass_veil":
                panes += 1
                node.renderingOrder = pane.order
                geometry.materials = [pane.material]
                covered.append(node)
            case "Water_tracks":
                trails += 1
                node.renderingOrder = traces.order
                geometry.materials = [traces.material]
                covered.append(node)
            case "Night_rain":
                drops += 1
                node.renderingOrder = beads.order
                geometry.materials = [beads.material]
            default: break
            }
        }
        glazing = covered
        runners = try (0..<18).map { index in
            let node = try set.required(String(format: "Runoff%02d", index))
            let point = node.simdPosition
            guard node.parent === root, point.z >= low, point.z <= high,
                  abs(point.y - head.simdPosition.y) < 0.0002 else { throw StageAssetError.missing("窗玻璃雨珠") }
            let run = Run(bottom: low, top: high, start: point.z,
                          duration: 4.6 + Double((index * 13) % 21) * 0.37)
            return (node, run)
        }
        guard panes == 2, trails == 1, drops == runners.count + 1 else { throw StageAssetError.missing("窗玻璃雨痕") }
    }

    func setClay(_ enabled: Bool) {
        for node in glazing { node.isHidden = enabled }
    }

    func reduceMotion(_ enabled: Bool) {
        guard still != enabled else { return }
        still = enabled
        for (node, run) in runners {
            node.removeAction(forKey: Self.key)
            if enabled {
                node.simdPosition.z = run.start
                node.simdScale = SIMD3(repeating: 1)
            } else {
                let travel = SCNAction.customAction(duration: run.duration) { body, elapsed in
                    let sample = run.sample(at: elapsed)
                    body.simdPosition.z = sample.height
                    // Keep the normal transform invertible while the last speck is subpixel.
                    body.simdScale = SIMD3(repeating: max(sample.scale, 0.001))
                }
                node.runAction(.repeatForever(travel), forKey: Self.key)
            }
        }
    }

    private static func coating(name: String, order: Int, shader: String) -> (material: SCNMaterial, order: Int) {
        let material = SCNMaterial()
        material.name = name
        material.lightingModel = .physicallyBased
        material.isDoubleSided = true
        material.transparencyMode = .aOne
        material.blendMode = .alpha
        material.writesToDepthBuffer = false
        material.shaderModifiers = [.fragment: shader]
        return (material, order)
    }

    private static let highlights = """
        #pragma transparent
        #pragma body
        float3 p = (scn_frame.inverseViewTransform * float4(_surface.position, 1)).xyz;
        float3 v = normalize(scn_frame.inverseViewTransform[3].xyz - p);
        float3 n = normalize((scn_frame.inverseViewTransform * float4(_surface.normal, 0)).xyz);
        float3 r = reflect(-v, n);
        float halo = pow(saturate(1.0 - abs(dot(n, v))), 1.3);
        float lower = smoothstep(-.41, .65, r.y);
        float sky = pow(saturate(dot(r, normalize(float3(.23, .94, .26)))), 4.0);
        float warm = pow(saturate(dot(r, normalize(float3(.718, 1.33, -.56) - p))), 13.0);
        _output.color.rgb = mix(float3(.003, .006, .009), float3(.226, .316, .427), lower);
        _output.color.rgb += (.69 * sky + .067 * halo) * float3(.84, .903, 1.) + warm * float3(1., .58, .192);
        _output.color.a = saturate(.5 + .39 * sky + .38 * warm + .32 * halo);
        _output.color.rgb *= _output.color.a;
        """

    private static let streaks = """
        #pragma transparent
        #pragma body
        float2 uv = _surface.diffuseTexcoord;
        float3 p = (scn_frame.inverseViewTransform * float4(_surface.position, 1)).xyz;
        float split = .64 + .31*sin(41.*p.y + 176.*p.x) + .081 * cos(227.*p.y);
        _output.color.rgb = mix(float3(.009, .017, .031), float3(.488, .607, .73), pow(uv.x, 4.));
        _output.color.a = (.294 + .31*abs(uv.x - .5)) * split;
        _output.color.rgb *= _output.color.a;
        """

    private static let haze = """
        #pragma transparent
        #pragma body
        float2 uv = _surface.diffuseTexcoord;
        float2 margin = min(uv, 1.0 - uv);
        float edge = exp(-min(margin.x, margin.y) * 16.);
        float3 p = (scn_frame.inverseViewTransform * float4(_surface.position, 1)).xyz;
        float v = sin(341.7*p.x + sin(p.y * 3.1)) + .54*sin(511.*p.x - p.y);
        _output.color.a = (.109 + .48 * edge) * (.86 + .141 * v);
        _output.color.rgb = float3(.039, .067, .086) * _output.color.a;
        """
}
