import AppKit
import SceneKit
import simd

/// Two wolves at the door, two on the far side of the house, one fleeing
/// across the clearing. Each impact is attached to the end of its own run.
final class WolfAssault {
    private typealias Path = RetreatPath
    private typealias Point = Path.Point

    private struct Run {
        let index: Int
        let start, end: Point
        let turn, heading: Float
        let begin, hit: Float
        let castFrom: Point

        var impact: Point { end + Point(0, 1.06, 0) }
    }

    private struct Wolf {
        let run: Run
        let body: SCNNode
        let coat: SCNGeometry
        let rest: simd_float4x4
        let strike: ThunderSeal

        init(_ run: Run, set: RainSet) throws {
            self.run = run
            let name = "Wolf\(run.index)"
            body = try set.required(name)
            rest = body.simdTransform
            guard let surface = body.childNodes(passingTest: { child, _ in child.morpher != nil }).first?.geometry,
                  surface.firstMaterial?.name == "Winter_coat", surface.shaderModifiers?[.geometry] == nil else {
                throw StageAssetError.missing(name + " · 奔袭")
            }
            coat = surface
            coat.shaderModifiers = [.geometry: WolfAssault.stride]
            strike = ThunderSeal(name: "Thunder\(run.index)", from: run.castFrom, impact: run.impact,
                                 at: run.hit, lead: run.index == 1 ? 0.23 : 0.11,
                                 burnsUntil: run.index == 1 ? RefugePath.arrive : nil)
            set.scene.rootNode.addChildNode(strike.node)
        }

        func reset() {
            body.simdTransform = rest
            body.opacity = 1
            strike.node.isHidden = true
            coat.setValue(NSNumber(value: Float.zero), forKey: "stridePhase")
            coat.setValue(NSNumber(value: Float.zero), forKey: "strideAmount")
        }

        func sample(_ t: Float) {
            strike.update(t)
            guard t >= run.begin else {
                // The last wolf rocks back towards the eaves, then turns
                // away. Pivot about the rear paws in the Z-up import.
                if run.index == 1 {
                    let test = Path.ease(t, 13.71, 14.08) - Path.ease(t, 14.12, run.begin)
                    let pivot = Point(0, 0.46, 0)
                    let lift = Path.pitch(-0.12 * test)
                    var transform = simd_float4x4(lift)
                    transform.columns.3 = SIMD4(pivot - lift.act(pivot), 1)
                    body.simdTransform = rest * transform
                }
                return
            }
            let u = min(1, (t - run.begin) / (run.hit - run.begin))
            let turn = Path.ease(u, 0, 0.31)
            let move = Path.ease(u, 0.12, 1)
            let phase = move * 3.6 * .pi
            let amount = turn * (1 - Path.ease(u, 0.92, 1))
            let collapse = Path.ease(t, run.hit, run.hit + 0.22)
            var position = run.start + (run.end - run.start) * move
            position.y += amount * 0.092 * pow(sin(phase), 2) - 0.53 * collapse
            body.simdPosition = [position.x, -position.z, position.y]
            body.simdOrientation = Path.roll(run.turn + (run.heading - run.turn) * turn)
                * Path.pitch(0.093 * amount * sin(phase * 2)) * Path.yaw(0.87 * collapse)
            body.opacity = CGFloat(1 - collapse)
            body.isHidden = collapse == 1
            coat.setValue(NSNumber(value: phase), forKey: "stridePhase")
            coat.setValue(NSNumber(value: amount), forKey: "strideAmount")
        }
    }

    private let wolves: [Wolf]
    private let screen: HutWindow
    private let windowLight = SCNNode()
    private let charm: SCNNode
    private let castFrom, impact: Point

    init(_ set: RainSet) throws {
        let door = try set.required("DoorSeal")
        let window = try set.required("WindowSeal")
        screen = try HutWindow(set.required("Mended"))
        try Self.backOfHouse(set, window: window, door: door)
        let outside = door.simdWorldPosition + Point(0.19, 0, 0)
        let lattice = window.simdWorldPosition - Point(0, 0, 0.35)
        let flight = Point(5.36, 1.85, -3.35)
        let clearing = Run(index: 1, start: [5.859, -0.013, -2.66], end: [5.84, -0.01, -5.08],
                           turn: -1.03, heading: -3.12, begin: Path.pursuit, hit: Path.lastStrike, castFrom: flight)
        castFrom = flight
        impact = clearing.impact
        // Starts at the front include the earlier lunge and recoil from the dish.
        let runs = [
            Run(index: 2, start: [2.546, -0.013, -2.0], end: [3.22, -0.012, -0.87],
                turn: 0.625, heading: -0.54, begin: 10.63, hit: Path.doorStrike, castFrom: outside),
            Run(index: 0, start: [4.56, -0.013, -2.70], end: [3.72, -0.013, 0.85],
                turn: 0.335, heading: -1.12, begin: 10.50, hit: Path.doorStrike + 0.12, castFrom: outside),
            Run(index: 4, start: [-2.61, -0.01, -3.23], end: [-1.16, -0.012, -2.82],
                turn: 1.33, heading: 0.46, begin: 12.37, hit: Path.windowStrike, castFrom: lattice),
            Run(index: 3, start: [1.69, -0.01, -2.88], end: [0.184, -0.011, -2.85],
                turn: -1.32, heading: -0.57, begin: 12.41, hit: Path.windowStrike + 0.11, castFrom: lattice),
            clearing
        ]
        wolves = try runs.map { try Wolf($0, set: set) }
        let glow = SCNLight()
        glow.type = .omni
        glow.color = NSColor(srgbRed: 1, green: 0.74, blue: 0.35, alpha: 1)
        glow.attenuationStartDistance = 0.12
        glow.attenuationEndDistance = 2.41
        windowLight.name = "WindowReturn"
        windowLight.light = glow
        windowLight.simdPosition = window.simdWorldPosition + Point(0, 0.21, 0.31)
        set.scene.rootNode.addChildNode(windowLight)
        charm = door.clone()
        charm.name = "FlyingSeal"
        set.scene.rootNode.addChildNode(charm)
        let trail = SCNLight()
        trail.type = .omni
        trail.color = NSColor(srgbRed: 1, green: 0.71, blue: 0.26, alpha: 1)
        trail.intensity = 3.2
        trail.attenuationStartDistance = 0.11
        trail.attenuationEndDistance = 2.16
        charm.light = trail
        let paper = charm.childNodes { node, _ in node.geometry?.firstMaterial?.name == "Paper_seal" }
        guard paper.count == 1, let slip = paper.first, let geometry = slip.geometry?.copy() as? SCNGeometry,
              let stock = geometry.firstMaterial?.copy() as? SCNMaterial else {
            throw StageAssetError.missing("雷火符纸")
        }
        stock.emission.contents = NSColor(srgbRed: 1, green: 0.53, blue: 0.073, alpha: 1)
        geometry.firstMaterial = stock
        slip.geometry = geometry
    }

    // The indoor set has a single screen of oiled paper. The second
    // camera sees the back of it. Reuse the exact joinery and paper seals
    // instead of baking another copy of the forest and the character.
    private static func backOfHouse(_ set: RainSet, window: SCNNode, door: SCNNode) throws {
        let room = try set.required("Mended")
        let frame = SCNNode()
        frame.name = "ExteriorLattice"
        let prefixes = ["Window_beam", "Window_pillar", "Sash_rail", "Bamboo_batten", "Bamboo_key"]
        let pieces = room.childNodes { part, _ in
            guard let name = part.geometry?.name else { return false }
            return prefixes.contains(where: { name.hasPrefix($0) })
        }
        guard pieces.count == 85 else { throw StageAssetError.missing("窗外竹格") }
        room.addChildNode(frame)
        for part in pieces {
            let timber = SCNNode(geometry: part.geometry)
            frame.addChildNode(timber)
            timber.simdWorldTransform = part.simdWorldTransform
            timber.simdWorldPosition.z -= 0.184
        }
        for (seal, offset) in [(window, Point(0, 0, -0.424)), (door, Point(0.143, 0, 0))] {
            let backing = seal.clone()
            backing.name = seal === door ? "OuterDoorSeal" : "OuterWindowSeal"
            seal.parent?.addChildNode(backing)
            backing.simdWorldPosition = seal.simdWorldPosition + offset
            backing.simdOrientation = seal.simdOrientation * Path.roll(.pi)
        }
        let glow = SCNLight()
        glow.type = .omni
        glow.color = NSColor(srgbRed: 1, green: 0.662, blue: 0.333, alpha: 1)
        glow.attenuationStartDistance = 0.28
        glow.attenuationEndDistance = 2.41
        glow.intensity = 2.34
        // Keep lattice transforms fixed when positioning the light.
        let wick = SCNNode()
        wick.light = glow
        frame.addChildNode(wick)
        wick.simdWorldPosition = [-0.62, 1.79, -2.40]
    }

    func reset() {
        screen.reset()
        for wolf in wolves { wolf.reset() }
        charm.isHidden = true
        windowLight.isHidden = true
    }

    func stage(_ t: Float) {
        if t >= 10.4 {
            for wolf in wolves { wolf.sample(t) }
        }
        let light = Path.ease(t, 12.35, 13.22) * (1 - Path.ease(t, 13.38, 14.16))
        // Light transmitted by the paper screen after the last strike.
        // The direct flame is outside the reach of the interior light.
        let age = t - Path.lastStrike
        let fire = Path.ease(age, 0, 0.13) * (1 - Path.ease(t, WindowSalute.watch, RefugePath.arrive))
        let ripple = 1 + 0.13 * sin(13 * age) + 0.084 * sin(19.6 * age + 0.9)
        let heat = fire * ripple
        screen.sample(t, heat: light + heat)
        windowLight.isHidden = light + fire == 0
        windowLight.light?.intensity = CGFloat(7.2 * light + 2.74 * heat)
        charm.isHidden = t <= Path.pursuit || t >= Path.lastStrike
        if !charm.isHidden {
            let u = Path.ease(t, Path.pursuit, Path.lastStrike)
            charm.simdPosition = castFrom + u * (impact - castFrom) + Point(0, 0.13 * sin(.pi * u), 0)
            charm.simdOrientation = Path.yaw(0.26) * Path.roll(-1.55) * Path.pitch(0.35 * sin(9 * u))
            charm.simdScale = Point(repeating: 1.18)
        }
    }

    // The USD silhouette already has its own head pose and respiration.
    // Use the leg and tail envelopes of MountainWolf's two Blender stride
    // keys in mesh space, including the guard hairs on the lower limbs.
    private static let stride = """
        #pragma arguments
        float stridePhase;
        float strideAmount;
        #pragma body
        float3 p = _geometry.position.xyz;
        float tail = smoothstep(0.31, 0.62, p.y);
        float leg = (1.0 - smoothstep(0.15, 0.61, p.z)) * (1.0 - tail * smoothstep(0.11, 0.27, p.z));
        float side = p.x < 0.0 ? -1.0 : 1.0;
        float pair = p.y < -0.03 ? 1.0 : -1.0;
        float reach = side * pair * sin(stridePhase);
        float lift = max(0.0, side * pair * cos(stridePhase));
        _geometry.position.xyz += float3(0.076 * tail * sin(stridePhase - 0.43),
                                          -0.205 * reach * leg, 0.079 * lift * leg) * strideAmount;
        """
}
