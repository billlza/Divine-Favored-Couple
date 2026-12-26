import AppKit
import SceneKit

/// A few stands on the existing flute bank. Planting is art direction, in
/// metres along and across the channel, independent of either camera.
struct RiverHabitat {
    static let meshName = "Rushes and bank flowers"

    struct Stand {
        let along: Float
        let inland: Float
        let height: Float
        let heads: Int
        let rush: Bool

        init(_ along: Float, _ inland: Float, _ height: Float, _ heads: Int, rush: Bool = false) {
            self.along = along
            self.inland = inland
            self.height = height
            self.heads = heads
            self.rush = rush
        }
    }

    // The willow pools have emergent spikes. Shorter white flowers occupy
    // the dry gaps between the gravel tongues, leaving the actor mark clear.
    static let stands: [Stand] = [
        .init(-1.17, 0.65, 1.055, 3, rush: true),
        .init(-1.055, 0.585, 0.93, 3, rush: true),
        .init(-0.80, 0.86, 0.73, 2, rush: true),
        .init(0.87, 1.51, 0.78, 2, rush: true),
        .init(0.99, 1.42, 0.93, 3, rush: true),
        .init(-2.88, 4.57, 0.65, 3, rush: true),
        .init(-2.66, 4.48, 0.78, 3, rush: true),
        .init(-1.00, 0.26, 0.65, 5), .init(-0.83, 0.31, 0.57, 4),
        .init(0.72, 0.58, 0.45, 4), .init(0.81, 0.53, 0.54, 5),
        .init(0.97, 0.44, 0.52, 5), .init(1.07, 0.38, 0.47, 3),
        .init(-2.54, 5.02, 0.42, 6), .init(-2.34, 5.12, 0.47, 4),
        .init(-2.19, 5.21, 0.36, 5), .init(-1.61, 5.35, 0.31, 5),
        .init(1.25, 5.87, 0.42, 6), .init(1.49, 5.89, 0.51, 5),
        .init(1.62, 5.94, 0.43, 5), .init(2.77, 4.68, 0.32, 5),
    ]

    static func install(in bank: RainSet, datum: SCNNode) throws {
        let origin = try bank.required("ActorMark").simdWorldPosition
        let right = datum.simdWorldRight
        let across = simd_cross(SIMD3<Float>(0, 1, 0), right)
        let ground = try bank.required("Scoured_banks_and_river_bed")
        let options: [String: Any] = [
            SCNHitTestOption.backFaceCulling.rawValue: false,
            SCNHitTestOption.searchMode.rawValue: SCNHitTestSearchMode.closest.rawValue
        ]
        var bed = BankMesh()
        for (i, stand) in stands.enumerated() {
            let at = origin + right * stand.along + across * stand.inland
            let start = ground.simdConvertPosition(at + [0, 2, 0], from: nil)
            let end = ground.simdConvertPosition(at - [0, 1, 0], from: nil)
            guard let hit = ground.hitTestWithSegment(from: SCNVector3(start), to: SCNVector3(end),
                                                       options: options).first else {
                throw StageAssetError.missing("溪岸草根 \(i)")
            }
            bed.plant(stand, at: hit.simdWorldCoordinates, phase: Float(i) * 2.399963)
        }
        let bankPlants = SCNNode(geometry: bed.geometry())
        bankPlants.name = meshName
        bank.scene.rootNode.addChildNode(bankPlants)
    }

    /// UV.x is the flexibility above the rooted base. Shared joints,
    /// including the velvet heads and stems, follow a single wind field.
    static let bend = """
        float reach = _geometry.texcoords[0].x;
        float phase = .57 * dot(_geometry.position.xz, float2(-.916, -.401));
        float clock = scn_frame.time * riverMotion;
        float sway = .026 * sin(1.0472 * clock - phase) + .009 * sin(1.8326 * clock - 1.7 * phase + 1.13);
        _geometry.position.xz += float2(-.916, -.401) * (reach * sway * riverMotion);
        """
}

/// One indexed surface per finish, shared by every stand. There are no
/// per-stem nodes, billboards, texture loads or animation callbacks.
private struct BankMesh {
    typealias Point = SIMD3<Float>
    private enum Finish: Int, CaseIterable {
        case leaf, stalk, velvet, ivory, pollen

        var pigment: SIMD3<Double> {
            switch self {
            case .leaf: [0.36, 0.47, 0.24]
            case .stalk: [0.62, 0.62, 0.32]
            case .velvet: [0.55, 0.35, 0.18]
            case .ivory: [1.0, 0.97, 0.83]
            case .pollen: [0.96, 0.68, 0.21]
            }
        }

        func material() -> SCNMaterial {
            let m = SCNMaterial()
            m.name = "Waterline " + String(describing: self)
            m.isDoubleSided = true
            m.lightingModel = .physicallyBased
            let c = pigment
            m.diffuse.contents = NSColor(srgbRed: c.x, green: c.y, blue: c.z, alpha: 1)
            m.roughness.contents = 0.78
            m.shaderModifiers = [.surface: """
                #pragma body
                _surface.diffuse.rgb *= _surface.diffuseTexcoord.y;
                """]
            return m
        }
    }

    private let up = Point(0, 1, 0)
    private var positions: [SCNVector3] = []
    private var normals: [SCNVector3] = []
    private var chart: [CGPoint] = []
    private var faces = Array(repeating: [Int32](), count: Finish.allCases.count)
    private var rootY: Float = 0
    private var flexible = false

    mutating func plant(_ stand: RiverHabitat.Stand, at root: Point, phase: Float) {
        rootY = root.y
        flexible = stand.rush
        let origin = root - up * 0.009
        let h = stand.height
        for i in 0..<(stand.rush ? 15 : 8) {
            let a = phase + Float(i) * 2.399963
            let radial = Point(cos(a), 0, sin(a))
            let side = simd_cross(up, radial)
            let height = h * (0.62 + 0.24 * cos(2.7 * a))
            let spread = h * (0.22 + 0.13 * sin(3.2 * a))
            let width: Float = stand.rush ? 0.013 : 0.018
            let base = Int32(positions.count)
            for j in 0...7 {
                let t = Float(j) / 7
                let centre = origin + up * (height * (t - 0.31 * t * t * t)) + radial * (spread * t * t)
                let half = width * (0.04 + 0.96 * sin(0.42 + 2.70 * t))
                let normal = simd_normalize(up * (2 * spread * t) - radial * (height * (1 - 0.93 * t * t)))
                let shade = 0.41 + 0.60 * t + 0.12 * sin(a)
                add(centre - half * side, normal - 0.24 * side, shade)
                add(centre + 0.28 * half * normal, normal, shade * 1.14)
                add(centre + half * side, normal + 0.24 * side, shade)
                if j > 0 {
                    let k = base + Int32(j * 3)
                    quad(k - 3, k, k + 1, k - 2, .leaf)
                    quad(k - 2, k + 1, k + 2, k - 1, .leaf)
                }
            }
        }
        for i in 0..<stand.heads {
            let a = phase + Float(i) * 2.399963
            let length = h * (0.87 + 0.13 * cos(2.3 * a))
            let tip = origin + Point(cos(a), 0, sin(a)) * (length * (stand.rush ? 0.13 : 0.22)) + length * up
            let axis = simd_normalize(tip - origin)
            if stand.rush {
                let foot = tip - 0.14 * length * axis
                tube(origin, foot, radius: 0.0030, finish: .stalk)
                tube(foot, tip, radius: 0.0125, finish: .velvet)
                tube(tip, tip + axis * 0.034, radius: 0.0017, finish: .stalk)
            } else {
                tube(origin, tip, radius: 0.0026, finish: .leaf)
                bloom(tip, phase: a)
            }
        }
    }

    private mutating func tube(_ a: Point, _ b: Point, radius: Float, finish: Finish) {
        let axis = simd_normalize(b - a)
        let left = simd_normalize(simd_cross(axis, Point(1, 0, 0)))
        let right = simd_cross(axis, left)
        let rings: [(Float, Float)] = finish == .velvet || finish == .pollen
            ? [(0, 0.22), (0.04, 0.75), (0.11, 0.97), (0.69, 1), (0.91, 0.93), (0.97, 0.69), (1, 0.12)]
            : [(0, 1), (1, 0.76)]
        let base = Int32(positions.count)
        let count: Int32 = rings.count == 2 ? 5 : 8
        for (j, ring) in rings.enumerated() {
            for i in 0..<count {
                let angle = Float(i) * 2 * .pi / Float(count)
                let normal = cos(angle) * left + sin(angle) * right
                let centre = a + ring.0 * (b - a)
                add(centre + radius * ring.1 * normal, normal, 0.58 + 0.51 * ring.0)
                if j > 0 {
                    let k = base + Int32(j) * count
                    let next = (i + 1) % count
                    quad(k + i - count, k + next - count, k + next, k + i, finish)
                }
            }
        }
    }

    private mutating func bloom(_ centre: Point, phase: Float) {
        let normal = simd_normalize(Point(0.49 * cos(phase), 0.71, 0.54 + 0.31 * sin(phase)))
        let u = simd_normalize(simd_cross(normal, Point(1, 0, 0)))
        let v = simd_cross(normal, u)
        let radius = 0.022 + 0.005 * sin(2.4 * phase)
        for i in 0..<7 {
            let a = phase + Float(i) * (2 * .pi / 7)
            let axis = cos(a) * u + sin(a) * v
            let side = simd_cross(normal, axis)
            let k = Int32(positions.count)
            let mid = centre + (0.55 * radius) * axis
            let lip = centre + (0.92 * radius) * axis + (0.15 * radius) * normal
            add(centre, normal, 0.68)
            add(mid - 0.25 * radius * side, normal - 0.24 * side, 0.99)
            add(mid + 0.25 * radius * side, normal + 0.24 * side, 1.09)
            add(lip - 0.18 * radius * side, normal - 0.35 * axis, 1.08)
            add(lip + 0.18 * radius * side, normal - 0.35 * axis, 1.14)
            add(centre + radius * (axis + 0.22 * normal), normal - 0.42 * axis, 1.14)
            faces[Finish.ivory.rawValue].append(contentsOf: [k, k + 1, k + 2, k + 3, k + 5, k + 4])
            quad(k + 1, k + 3, k + 4, k + 2, .ivory)
        }
        tube(centre - 0.002 * normal, centre + 0.006 * normal, radius: 0.0065, finish: .pollen)
    }

    private mutating func add(_ p: Point, _ n: Point, _ shade: Float) {
        positions.append(SCNVector3(p))
        normals.append(SCNVector3(simd_normalize(n)))
        let height = max(p.y - rootY - 0.11, 0)
        chart.append(CGPoint(x: flexible ? CGFloat(height * height) : 0, y: CGFloat(shade)))
    }

    private mutating func quad(_ a: Int32, _ b: Int32, _ c: Int32, _ d: Int32, _ finish: Finish) {
        faces[finish.rawValue].append(contentsOf: [a, b, c, a, c, d])
    }

    func geometry() -> SCNGeometry {
        let elements = faces.map { SCNGeometryElement(indices: $0, primitiveType: .triangles) }
        let mesh = SCNGeometry(sources: [.init(vertices: positions), .init(normals: normals),
                                         .init(textureCoordinates: chart)], elements: elements)
        mesh.name = RiverHabitat.meshName
        mesh.materials = Finish.allCases.map { $0.material() }
        return mesh
    }
}
