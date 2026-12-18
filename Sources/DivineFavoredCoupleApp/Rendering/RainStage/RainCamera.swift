import SceneKit
import simd

struct RainShot: Equatable {
    let set: RainStageSet
    let name: String
    let lens: Double
    // Authored at 1600 × 960. A wider display must retain the same vertical extent.
    static let compositionAspect = 1600.0 / 960.0

    static func frame(_ moment: RentalMoment, paper: Bool, throughHandset: Bool, flute: Bool = false) -> Self {
        if paper { return Self(set: .rental, name: "Paper", lens: 43) }
        if moment.atDoor { return Self(set: .landing, name: moment == .landing ? "Door" : "Charm", lens: moment == .landing ? 41 : 44) }
        if moment == .television || moment == .desk { return Self(set: .rental, name: "Desk", lens: 32) }
        if moment == .balance || moment == .home { return Self(set: .rental, name: "Portrait", lens: 42) }
        if throughHandset { return Self(set: .rental, name: "Held", lens: 43) }
        if flute { return Self(set: .flute, name: "Flute", lens: 42) }
        switch moment {
        case .leak: return Self(set: .hut, name: "Leak", lens: 34)
        case .repaired: return Self(set: .hut, name: "Renewal", lens: 33)
        case .meal: return Self(set: .hut, name: "Meal", lens: 40)
        case .reply(.voice): return Self(set: .hut, name: "Reply", lens: 47)
        case .reply(.gesture): return Self(set: .hut, name: "Fingers", lens: 45)
        case .wolves: return Self(set: .hut, name: "Wolves", lens: 38)
        case .warning: return Self(set: .hut, name: "Rinse", lens: 36)
        default: return Self(set: .hut, name: "Shelter", lens: 24)
        }
    }
}

private func sightLine(azimuth: Float, pitch: Float) -> SIMD3<Float> {
    SIMD3(cos(pitch) * sin(azimuth), sin(pitch), cos(pitch) * cos(azimuth))
}

/// An optical close-up keeps the eye inside its existing travel volume.
/// The focus distance comes from the first visible surface under the pointer.
struct RainCloseup {
    let distance: Float
    private let heading: SIMD2<Float>
    private var pan = SIMD2<Float>.zero
    private(set) var magnification = 2.65

    @MainActor
    static func picking(at point: CGPoint, in view: SCNView, eye: SIMD3<Float>) throws -> RainCloseup? {
        guard view.bounds.contains(point) else { return nil }
        // SceneKit can order the resting hand ahead of the raised flute. Compare
        // depths after posing, and keep the optical axis on the clicked pixel.
        let hits = view.hitTest(point, options: [.searchMode: SCNHitTestSearchMode.all.rawValue])
        guard !hits.isEmpty else { return nil }
        let far = view.unprojectPoint(SCNVector3(point.x, point.y, 1))
        let direction = simd_normalize(SIMD3<Float>(far) - eye)
        var nearest = Float.infinity
        for hit in hits {
            let depth = simd_dot(try surfacePoint(hit) - eye, direction)
            guard depth.isFinite else { throw StageAssetError.invalidCamera("近看") }
            if depth > 0 { nearest = min(nearest, depth) }
        }
        guard nearest.isFinite else { return nil }
        return RainCloseup(eye: eye, hit: eye + nearest * direction)
    }

    /// Only bone hits need the bind transform. USD blend shapes can have a
    /// skinner with no hit bone (e.g. breathing), already in world space.
    private static func surfacePoint(_ hit: SCNHitTestResult) throws -> SIMD3<Float> {
        guard let bone = hit.boneNode else { return hit.simdWorldCoordinates }
        guard let skin = hit.node.skinner, let index = skin.bones.firstIndex(of: bone),
              let inverse = skin.boneInverseBindTransforms, inverse.indices.contains(index) else {
            throw StageAssetError.missing("近看时的骨骼绑定")
        }
        let bind = simd_float4x4(inverse[index].scnMatrix4Value) * simd_float4x4(skin.baseGeometryBindTransform)
        let posed = bone.presentation.simdWorldTransform * bind * SIMD4(hit.simdLocalCoordinates, 1)
        return SIMD3(posed.x, posed.y, posed.z)
    }

    init?(eye: SIMD3<Float>, hit: SIMD3<Float>) {
        let offset = eye - hit
        let range = simd_length(offset)
        let radius = simd_length(SIMD2(offset.x, offset.z))
        guard range.isFinite, range > 0, radius > range * 0.001 else { return nil }
        distance = range
        heading = SIMD2(atan2(offset.x, offset.z), atan2(offset.y, radius))
    }

    var back: SIMD3<Float> {
        let angles = heading + pan
        return sightLine(azimuth: angles.x, pitch: min(1.569, max(-1.569, angles.y)))
    }

    mutating func adjust(dx: CGFloat, dy: CGFloat, scroll: CGFloat, width: CGFloat, fieldOfView: CGFloat) {
        guard width > 0, width.isFinite, fieldOfView.isFinite, dx.isFinite, dy.isFinite, scroll.isFinite else { return }
        let slope = 2 * tan(fieldOfView * .pi / 360) / width
        let limit = SIMD2<Float>(0.52, 0.35)
        pan = simd_clamp(pan + SIMD2(Float(dx * slope), -Float(dy * slope)), -limit, limit)
        magnification = min(6, max(1.35, magnification * exp(-Double(scroll) * 0.014)))
    }
}

/// Four fixed, world-space markers authored together in Blender. Keep the eye
/// inside the room while sliding along a wall or the underside of the bed.
struct CameraTravel {
    private let target, offset, low, high: SIMD3<Float>

    init(in set: RainSet, name: String) throws {
        let eye = try set.required(name + "Eye").simdWorldPosition
        target = try set.required(name + "Aim").simdWorldPosition
        offset = eye - target
        let a = try set.required(name + "TravelMin").simdWorldPosition
        let b = try set.required(name + "TravelMax").simdWorldPosition
        // Blender +Y is SceneKit -Z. This is the only reversed axis.
        low = SIMD3(a.x, a.y, b.z)
        high = SIMD3(b.x, b.y, a.z)
        guard [eye, target, low, high].allSatisfy({ $0.x.isFinite && $0.y.isFinite && $0.z.isFinite }),
              (eye - low).min() > 0, (high - eye).min() > 0,
              simd_distance(target, simd_clamp(target, low, high)) > 0.01 else {
            throw StageAssetError.invalidCamera(name)
        }
    }

    func place(_ shot: RainShot, in set: RainSet, yaw: Float, elevation: Float, zoom: Float,
               aspect: Double, closeup: RainCloseup?) throws {
        guard let lens = set.camera.camera else { throw StageAssetError.invalidCamera(shot.name) }
        let original = offset
        let radius = simd_length(original)
        var azimuth = atan2(original.x, original.z) + yaw
        var pitch = min(1.26, max(-0.55, asin(original.y / radius) + elevation))
        if let delivery = set.delivery {
            // Stay above the terrazzo and on the visible side of the open door.
            let edge = delivery.doorEdge - target
            azimuth = max(azimuth, atan2(edge.x, edge.z) + 0.12)
            pitch = max(0.21, pitch)
        }
        let ray = sightLine(azimuth: azimuth, pitch: pitch)
        let distance = radius * zoom
        guard distance.isFinite else { throw StageAssetError.invalidCamera(shot.name) }
        let eye = simd_clamp(target + distance * ray, low, high)
        // Construct the basis afresh. Incremental rotations accumulated roll
        // when repeatedly orbiting from the floor to the rafters and back.
        let back = closeup?.back ?? simd_normalize(eye - target)
        let horizontal = simd_cross(SIMD3(0, 1, 0), back)
        guard simd_length_squared(horizontal) > 1e-8 else { throw StageAssetError.invalidCamera(shot.name) }
        let right = simd_normalize(horizontal)
        set.camera.simdWorldTransform = simd_float4x4(
            SIMD4(right, 0), SIMD4(simd_cross(back, right), 0), SIMD4(back, 0), SIMD4(eye, 1)
        )
        // The room may have shortened the requested orbit. Focus at the actual distance.
        let desk = shot.name == "Desk"
        let focus = CGFloat(simd_distance(eye, target)) * (desk ? 1.083 : 1)
        lens.focusDistance = closeup.map { CGFloat($0.distance) } ?? focus
        switch set.stage {
        case .rental:
            lens.wantsDepthOfField = desk
            lens.fStop = 1.28
        case .landing: lens.fStop = shot.name == "Door" ? 2.8 : 7.2
        case .hut:
            lens.wantsDepthOfField = true
            lens.fStop = ["Meal", "Reply", "Fingers"].contains(shot.name) ? 2.45 : 5.6
        case .flute: lens.fStop = 2.83
        }
        // Stop down as the focal length increases so the threads and hands
        // on either side of the selected point remain legible.
        let power = closeup?.magnification ?? 1
        if power > 1 {
            lens.fStop = min(32, lens.fStop * CGFloat(power * power))
        }
        let halfWidth = 18 * max(1, aspect / RainShot.compositionAspect)
        lens.fieldOfView = 2 * atan(halfWidth / (shot.lens * power)) * 180 / .pi
    }
}
