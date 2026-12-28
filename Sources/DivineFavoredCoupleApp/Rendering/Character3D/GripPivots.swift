import Foundation
import simd

/// Inverse-bind offsets to the measured creases of the relaxed hand.
/// A finger is allowed to rotate around this point but never to translate
/// relative to its parent. No other part or performance uses the correction.
struct GripPivots {
    private let offsets: [Int: SIMD3<Float>]

    init(rig: CharacterRigAnimation, data: Data) throws {
        let points = try JSONDecoder().decode([String: SIMD3<Float>].self, from: data)
        var result = [Int: SIMD3<Float>]()
        for finger in ["thumb", "index", "middle", "ring", "pinky"] {
            var parent = "hand_R"
            for joint in 0..<3 {
                let name = "\(finger)_\(joint)_R"
                guard let point = points[name],
                      let index = rig.bones.firstIndex(where: { $0.name == name }),
                      let predecessor = rig.bones[index].parent,
                      rig.bones.indices.contains(predecessor), rig.bones[predecessor].name == parent,
                      (0.34...0.48).contains(point.x), (0.84...0.99).contains(point.y),
                      (-0.26 ... -0.13).contains(point.z)
                else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                let local = rig.bones[index].inverseBindMatrix * SIMD4(point, 1)
                let arm = SIMD3<Float>(local.x, local.y, local.z)
                guard (0.02...0.16).contains(simd_length(arm)) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                result[index] = arm
                parent = name
            }
        }
        guard result.count == 15, result.count == points.count else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        offsets = result
    }

    init(rig: CharacterRigAnimation) throws {
        guard let url = AppResources.bundle.url(forResource: "liqingran.grip", withExtension: "json")
        else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        try self.init(rig: rig, data: Data(contentsOf: url))
    }

    func origin(index: Int, rest: CharacterRigAnimation.Transform, pose: CharacterRigAnimation.Transform,
                frame: Int, last: Int) throws -> SIMD3<Float> {
        guard let arm = offsets[index] else { return rest.position }
        let similarity = abs(simd_dot(rest.quaternion.vector, pose.quaternion.vector))
        if frame == 0 || frame == last {
            guard similarity > 0.999999 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        } else if (71...123).contains(frame) {
            guard similarity < 0.991 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        }
        return rest.position + rest.quaternion.act(arm) - pose.quaternion.act(arm)
    }
}
