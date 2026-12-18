import AppKit
import SceneKit

/// Scene-local resources for the TV, the phone's landing spot and the wetland outside.
/// No reference back to RainSet or the player survives construction.
final class RentalDesk {
    let window: WetlandWindow
    let screen: HandsetInterface
    private let receiver, remote: SCNNode
    private let programme: NSImage
    private let tube: SCNMaterial
    private let spill = SCNLight()
    private let contact: SCNNode
    private var powered: Bool?

    init(in room: RainSet) throws {
        window = try WetlandWindow(in: room)
        screen = try HandsetInterface(in: room)
        receiver = try room.required("Receiver")
        remote = try room.required("Remote")
        contact = try room.required("PhoneContact")
        let face = try room.required("SignalGlass")
        tube = try room.material("TVGlass", below: face)
        guard let url = AppResources.bundle.url(forResource: "rental_telecast", withExtension: "jpg"),
              let image = NSImage(contentsOf: url), image.isValid else { throw StageAssetError.missing("电视节目") }
        programme = image
        tube.roughness.contents = 0.197
        tube.clearCoat.contents = 0.83
        tube.clearCoatRoughness.contents = 0.137
        tube.diffuse.mipFilter = .linear
        tube.shaderModifiers = [.fragment: Self.phosphor]
        let lamp = try room.required("LampPool").simdWorldPosition
        tube.setValue(NSValue(scnVector3: SCNVector3(lamp)), forKey: "deskLight")

        let screen = try room.required("BroadcastLight")
        spill.type = .omni
        spill.color = NSColor(srgbRed: 0.71, green: 0.879, blue: 1, alpha: 1)
        spill.attenuationStartDistance = 0.151
        spill.attenuationEndDistance = 0.793
        screen.light = spill
        stage(broadcast: false, lifted: false, reducedMotion: true)
    }

    func controlsBroadcast(_ hit: SCNHitTestResult) -> Bool {
        var node: SCNNode? = hit.node
        while let part = node {
            if part === receiver || part === remote { return true }
            node = part.parent
        }
        return false
    }

    /// In the wide desk shot a scene-wide query can return the curtain or
    /// wetland behind a prop. Intersect each visible rigid mesh in its own
    /// space. Keep the original hit so selection, UVs and occlusion agree.
    @MainActor static func hit(at point: CGPoint, in view: SCNView) -> SCNHitTestResult? {
        guard let root = view.scene?.rootNode, view.bounds.contains(point) else { return nil }
        let near = view.unprojectPoint(SCNVector3(point.x, point.y, 0))
        let far = view.unprojectPoint(SCNVector3(point.x, point.y, 1))
        let origin = SIMD3<Float>(near)
        let options: [String: Any] = [
            SCNHitTestOption.ignoreChildNodes.rawValue: true,
            SCNHitTestOption.searchMode.rawValue: SCNHitTestSearchMode.closest.rawValue
        ]
        var nearest: SCNHitTestResult?
        var distance = Float.infinity
        func visit(_ node: SCNNode) {
            // A mesh query alone cannot see a hidden ancestor (e.g. the lowered grip).
            guard !node.isHidden, node.opacity > 0 else { return }
            if node.geometry != nil,
               let hit = node.hitTestWithSegment(from: node.convertPosition(near, from: nil),
                                                 to: node.convertPosition(far, from: nil), options: options).first {
                let squared = simd_distance_squared(hit.simdWorldCoordinates, origin)
                if squared < distance {
                    distance = squared
                    nearest = hit
                }
            }
            for child in node.childNodes { visit(child) }
        }
        visit(root)
        return nearest
    }

    func stage(broadcast: Bool, lifted: Bool, reducedMotion: Bool) {
        window.reduceMotion(reducedMotion)
        contact.isHidden = lifted
        guard broadcast != powered else { return }
        powered = broadcast
        // The self-lit image cannot receive its own spill. Powering off exposes the dark glass.
        tube.lightingModel = broadcast ? .constant : .physicallyBased
        tube.diffuse.contents = broadcast ? programme : NSColor(srgbRed: 0.084, green: 0.116, blue: 0.117, alpha: 1)
        spill.intensity = broadcast ? 0.64 : 0
    }

    /// The faint scan lines disappear before the raster drops below Nyquist.
    /// The curved glass keeps reflecting the warm room even after power-off.
    private static let phosphor = """
        #pragma arguments
        float3 deskLight;
        #pragma body
        float2 uv = _surface.diffuseTexcoord - .5;
        float line = uv.y * 1526.81;
        float raster = (1. - smoothstep(.97, 3.02, fwidth(line))) * .057 * cos(line);
        float centre = 1.01 - .49 * dot(uv, uv) + raster;
        float3 p = (scn_frame.inverseViewTransform * float4(_surface.position,1)).xyz;
        float3 v = normalize(scn_frame.inverseViewTransform[3].xyz - p);
        float3 n = normalize(cross(dfdx(p), dfdy(p)));
        float3 ray = reflect(-v,n);
        float lamp = pow(saturate(dot(ray, normalize(deskLight - p))), 16.);
        float ceiling = smoothstep(-.31, .32, ray.y);
        float halo = 1. - saturate(abs(dot(n,v)));
        _output.color.rgb = _output.color.rgb * centre
            + (.028 * ceiling + .076 * halo) * float3(.69,.819,.93)
            + .091 * lamp * float3(1., .542, .248);
        """
}
