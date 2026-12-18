import AppKit
import SceneKit
import simd

/// A discharge lives entirely in the chapter's metre frame. Generate a few
/// branching conductors once and sample them by cue time, including after pause.
final class ThunderSeal {
    private typealias Point = SIMD3<Float>
    private typealias Path = RetreatPath

    let node = SCNNode()
    private let instant: Float
    private let lead: Float
    private let burnsUntil: Float
    private let strokes: [SCNNode]
    private let embers: [SCNNode]
    private let light = SCNLight()
    private let flame = ThunderSeal.firebed()
    private let vapour = ThunderSeal.steam()

    init(name: String, from origin: SIMD3<Float>, impact: SIMD3<Float>, at instant: Float,
         lead: Float = 0.10, burnsUntil: Float? = nil) {
        self.instant = instant
        self.lead = lead
        self.burnsUntil = burnsUntil ?? instant + 1.96
        node.name = name
        node.simdPosition = impact
        node.isHidden = true
        let offset = origin - impact
        let wire = Self.fire(red: 1, green: 0.91, blue: 0.67)
        let corona = Self.fire(red: 0.96, green: 0.48, blue: 0.065)
        // The fine core and the light scattered by rain share an axis.
        // Give the scattered light a much broader, feathered profile.
        corona.shaderModifiers = [.fragment: """
            #pragma transparent
            #pragma body
            float2 uv = _surface.diffuseTexcoord;
            float d = 2.0 * uv.x - 1.0;
            float power = exp(-4.6 * d * d) * (1.0 - 0.34 * uv.y);
            _output.color.rgb *= power;
            """]
        strokes = (0..<4).map { index in
            let seed = Float(index) * 2.23
            let line = Branch.lightning(from: offset, seed: seed)
            let core = line.mesh(radius: 0.0068, material: wire)
            let halo = line.mesh(radius: 0.064, material: corona)
            halo.opacity = 0.36
            core.addChildNode(halo)
            return core
        }
        embers = (0..<4).map { group in
            var spray = Branch()
            for i in 0..<53 {
                let angle = Float(i) * 2.400 + Float(group) * 0.91
                let height = Float((i * 19 + group) % 53) / 53
                let velocity = Point(cos(angle), 1.95 * height - 0.48, sin(angle))
                    * (0.35 + 2.94 * abs(sin(Float(i * 27 + group))))
                spray.append(velocity * 0.935, velocity, width: 0.25 + height)
            }
            return spray.mesh(radius: 0.017, material: group == 0 ? wire : corona)
        }
        for piece in strokes + embers { node.addChildNode(piece) }
        light.type = .omni
        light.color = NSColor(srgbRed: 1, green: 0.66, blue: 0.22, alpha: 1)
        light.attenuationStartDistance = 0.32
        light.attenuationEndDistance = 3.35
        flame.simdPosition = Point(0, -impact.y - 0.012, 0)
        node.addChildNode(flame)
        vapour.simdPosition = flame.simdPosition
        node.addChildNode(vapour)
        node.light = light
    }

    private static func fire(red: CGFloat, green: CGFloat, blue: CGFloat) -> SCNMaterial {
        let material = SCNMaterial()
        material.lightingModel = .constant
        material.diffuse.contents = NSColor(srgbRed: red, green: green, blue: blue, alpha: 1)
        material.blendMode = .add
        material.isDoubleSided = true
        material.writesToDepthBuffer = false
        return material
    }

    func update(_ time: Float) {
        let t = time - instant
        node.isHidden = t < -lead || time >= burnsUntil
        guard !node.isHidden else { return }
        let charge = Path.ease(t, -lead, 0)
        let arc = charge * (1 - Path.ease(t, 0.08, 0.33))
        // The last seal burns in the rain long after the sparks have fallen.
        let linger = 1 - Path.ease(t, 0.18, burnsUntil - instant)
        light.intensity = CGFloat(17 * arc + 3.5 * charge * linger)
        flame.isHidden = t <= 0
        if t > 0 {
            let rise = Path.ease(t, 0, 0.16)
            flame.simdScale = Point(0.72 + rise * 0.36, (rise + arc) * linger, 0.72 + rise * 0.22)
            flame.geometry?.firstMaterial?.setValue(NSNumber(value: t), forKey: "fireAge")
            flame.opacity = CGFloat(linger * rise)
        }
        // Water flashes to steam after the dry strike. Residual heat
        // drives the plume while the floor fire dies down.
        let steam = Path.ease(t, 0.09, 0.58) * sqrt(linger)
        vapour.isHidden = steam <= 0
        if !vapour.isHidden {
            vapour.opacity = CGFloat(steam)
            vapour.geometry?.firstMaterial?.setValue(NSNumber(value: t), forKey: "steamAge")
        }
        let selected = Int(max(0, t) * 22) % strokes.count
        for (i, stroke) in strokes.enumerated() {
            stroke.isHidden = i != selected || arc <= 0
            stroke.opacity = CGFloat(arc)
        }
        for (i, spray) in embers.enumerated() {
            // Each cluster expands from the point of contact at its own
            // velocity. The centre of mass falls under gravity.
            let age = t - 0.073 * Float(i)
            spray.isHidden = age <= 0 || age >= 0.83
            guard !spray.isHidden else { continue }
            spray.simdPosition = Point(0, -4.905 * age * age, 0)
            spray.simdScale = Point(repeating: age / (1 + age * 0.4))
            spray.opacity = CGFloat(1 - Path.ease(age, 0.13, 0.83))
        }
    }

    private struct Branch {
        var segments: [(Point, Point, Float)] = []

        mutating func append(_ a: Point, _ b: Point, width: Float) {
            segments.append((a, b, width))
        }

        static func lightning(from origin: Point, seed: Float) -> Self {
            var result = Self()
            var previous = origin
            let span = simd_length(origin)
            for step in 1...24 {
                let u = Float(step) / 24
                let phase = seed + Float(step) * 7.31 + 1.43 * cos(Float(step) * 2.14)
                let jitter = Point(cos(phase * 2.3), sin(phase * 3.1), sin(phase * 2.7))
                let current = origin * (1 - u) + jitter * (span * 0.034 * sin(.pi * u))
                result.append(previous, current, width: 1.3 - 0.5 * u)
                if step.isMultiple(of: 3) {
                    var tip = current
                    let drift = (jitter - simd_normalize(origin) * 0.66) * 0.087
                    for fork in 1...6 {
                        let v = phase + Float(fork) * 3.67
                        let next = tip + drift + Point(sin(v), cos(2 * v), sin(3 * v)) * 0.045
                        result.append(tip, next, width: 0.62 - Float(fork) * 0.083)
                        tip = next
                    }
                }
                previous = current
            }
            return result
        }

        // Two crossing ribbons keep a branch visible from both sides of the
        // window. A whole burst takes one draw per material.
        func mesh(radius: Float, material: SCNMaterial) -> SCNNode {
            var points: [SCNVector3] = []
            var indices: [Int32] = []
            var chart: [CGPoint] = []
            for (a, b, width) in segments {
                let axis = simd_normalize(b - a)
                let pole = abs(axis.y) > 0.92 ? Point(1, 0, 0) : Point(0, 1, 0)
                let side = simd_normalize(simd_cross(axis, pole))
                for normal in [side, simd_cross(side, axis)] {
                    let offset = normal * (width * radius)
                    let k = Int32(points.count)
                    for point in [a - offset, a + offset, b + offset, b - offset] {
                        points.append(SCNVector3(point))
                    }
                    chart += [.zero, CGPoint(x: 1, y: 0), CGPoint(x: 1, y: 1), CGPoint(x: 0, y: 1)]
                    indices += [k, k + 1, k + 2, k, k + 2, k + 3]
                }
            }
            let triangle = SCNGeometryElement(indices: indices, primitiveType: .triangles)
            let geometry = SCNGeometry(sources: [SCNGeometrySource(vertices: points),
                                                  SCNGeometrySource(textureCoordinates: chart)], elements: [triangle])
            geometry.materials = [material]
            let node = SCNNode(geometry: geometry)
            node.castsShadow = false
            node.renderingOrder = 5
            return node
        }
    }

    /// Staggered curtains rise between the flames, widening and drifting
    /// downwind. One mesh per strike, with no frame-dependent particles.
    private static func steam() -> SCNNode {
        var points: [SCNVector3] = []
        var chart: [CGPoint] = []
        var indices: [Int32] = []
        for i in 0..<9 {
            let angle = 2.4 * Float(i)
            let foot = Point(cos(angle) * 0.39, 0, sin(angle) * 0.46)
            let side = Point(-sin(angle), 0, cos(angle))
            for j in 0...12 {
                let v = Float(j) / 12
                let middle = foot + Point(-0.27 * v, 0.095 + v * (0.88 + 0.19 * sin(angle)), 0)
                let edge = side * (0.08 + v * 0.31)
                let k = Int32(points.count)
                points += [SCNVector3(middle - edge), SCNVector3(middle + edge)]
                chart += [CGPoint(x: 0, y: CGFloat(v)), CGPoint(x: 1, y: CGFloat(v))]
                if j > 0 { indices += [k - 2, k - 1, k, k, k - 1, k + 1] }
            }
        }
        let mesh = SCNGeometry(sources: [SCNGeometrySource(vertices: points),
                                         SCNGeometrySource(textureCoordinates: chart)],
                               elements: [SCNGeometryElement(indices: indices, primitiveType: .triangles)])
        let material = SCNMaterial()
        material.lightingModel = .constant
        material.isDoubleSided = true
        material.writesToDepthBuffer = false
        material.setValue(NSNumber(value: Float.zero), forKey: "steamAge")
        material.shaderModifiers = [
            .geometry: """
                #pragma arguments
                float steamAge;
                #pragma body
                float3 p = _geometry.position.xyz;
                float phase = p.y * 7.0 - steamAge * 4.5 + 6.0 * p.z;
                p.xz += p.y * float2(0.105 * sin(phase), 0.072 * cos(phase + 3.8 * p.x));
                _geometry.position.xyz = p;
                """,
            .fragment: """
                #pragma arguments
                float steamAge;
                #pragma transparent
                #pragma body
                float2 uv = _surface.diffuseTexcoord;
                float curl = sin(uv.y * 11.0 - steamAge * 6.0 + sin(uv.x * 6.0 + steamAge));
                float x = 2.0 * uv.x - 1.0;
                float edge = 1.0 - smoothstep(0.04, 0.98, abs(x - 0.15 * curl));
                float mass = smoothstep(0.0, 0.28, uv.y) * (1.0 - smoothstep(0.32, 1.0, uv.y));
                float3 dye = mix(float3(0.92,0.60,0.33), float3(0.50,0.60,0.68), smoothstep(0.10,0.72,uv.y));
                float density = edge * mass * (0.135 + 0.066 * curl);
                _output.color = float4(dye * density, density);
                """
        ]
        mesh.firstMaterial = material
        let node = SCNNode(geometry: mesh)
        node.name = "RainSteam"
        node.renderingOrder = 6
        node.castsShadow = false
        return node
    }

    /// Tongues of fire rooted on the wet ground. Their phase comes from
    /// the same clock as the bolt. Scrubbing cannot advance a hidden emitter.
    private static func firebed() -> SCNNode {
        var points: [SCNVector3] = []
        var chart: [CGPoint] = []
        var indices: [Int32] = []
        for i in 0..<48 {
            let angle = Float(i) * 2.399963
            let reach = sqrt(Float(i) / 48)
            let origin = Point(0.44 * cos(angle), 0, 0.53 * sin(angle)) * reach
            let height = (0.21 + 0.54 * abs(sin(angle * 7))) * (1 - 0.58 * reach)
            let side = Point(sin(angle * 2), 0, cos(angle * 2))
            let width = 0.066 + 0.025 * cos(angle * 3)
            for step in 0...10 {
                let u = Float(step) / 10
                let centre = origin + Point(0.057 * sin(angle + 6 * u), height * u, -0.052 * u)
                let half = side * width * (1 - u * 0.97)
                let k = Int32(points.count)
                points.append(SCNVector3(centre - half))
                points.append(SCNVector3(centre + half))
                chart += [CGPoint(x: 0, y: CGFloat(u)), CGPoint(x: 1, y: CGFloat(u))]
                if step > 0 { indices += [k - 2, k - 1, k, k, k - 1, k + 1] }
            }
        }
        let element = SCNGeometryElement(indices: indices, primitiveType: .triangles)
        let mesh = SCNGeometry(sources: [SCNGeometrySource(vertices: points), SCNGeometrySource(textureCoordinates: chart)],
                               elements: [element])
        let flame = fire(red: 1, green: 1, blue: 1)
        flame.setValue(NSNumber(value: Float.zero), forKey: "fireAge")
        flame.shaderModifiers = [
            .geometry: """
                #pragma arguments
                float fireAge;
                #pragma body
                float3 p = _geometry.position.xyz;
                float gust = 6.0 * p.x + 8.0 * p.z - 13.0 * fireAge;
                p.x += p.y * (0.18 * sin(gust + p.y * 8.0) - 0.17);
                p.z += p.y * 0.12 * cos(gust + 9.0 * p.y);
                p.y *= 0.85 + 0.28 * sin(gust);
                _geometry.position.xyz = p;
                """,
            .fragment: """
                #pragma transparent
                #pragma body
                float2 uv = _surface.diffuseTexcoord;
                float weight = (1.0 - smoothstep(0.02, 0.50, abs(uv.x - 0.5))) * (1.0 - uv.y);
                float3 heat = mix(float3(1.0,0.085,0.007), float3(1.0,0.76,0.23), weight * weight);
                _output.color = float4(heat * weight, weight * 0.46);
                """
        ]
        mesh.firstMaterial = flame
        let node = SCNNode(geometry: mesh)
        node.name = "RainFire"
        node.castsShadow = false
        node.renderingOrder = 4
        return node
    }
}
