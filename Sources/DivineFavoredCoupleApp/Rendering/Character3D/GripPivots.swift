import Foundation
import simd

/// Rotate around measured folds. A sewing pinch uses both hands, while
/// the warning closes and releases just the right one.
struct GripPivots {
    enum Action {
        case warning
        case sewing([CharacterRigAnimation.Transform])
    }

    private let offsets: [Int: SIMD3<Float>]
    private let action: Action

    init(rig: CharacterRigAnimation, data: Data, action: Action = .warning) throws {
        let points = try JSONDecoder().decode([String: SIMD3<Float>].self, from: data)
        let sides: [String]
        switch action {
        case .warning: sides = ["R"]
        case .sewing(let pose):
            guard pose.count == rig.bones.count else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            sides = ["R", "L"]
        }
        var result = [Int: SIMD3<Float>]()
        for side in sides {
            for finger in ["thumb", "index", "middle", "ring", "pinky"] {
                var parent = "hand_\(side)"
                for joint in 0..<3 {
                    let prefix = "\(finger)_\(joint)_"
                    let name = prefix + side
                    guard var point = points[prefix + "R"],
                          let index = rig.bones.firstIndex(where: { $0.name == name }),
                          let predecessor = rig.bones[index].parent,
                          rig.bones.indices.contains(predecessor), rig.bones[predecessor].name == parent,
                          (0.34...0.48).contains(point.x), (0.84...0.99).contains(point.y),
                          (-0.26 ... -0.13).contains(point.z)
                    else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                    // The asset verifier independently fits the left creases
                    // on the native skin and checks their mirror symmetry.
                    if side == "L" { point.x = -point.x }
                    let local = rig.bones[index].inverseBindMatrix * SIMD4(point, 1)
                    let arm = SIMD3<Float>(local.x, local.y, local.z)
                    guard (0.02...0.16).contains(simd_length(arm)) else {
                        throw CangyunRuntimeScene.LoadError.invalidAsset
                    }
                    result[index] = arm
                    parent = name
                }
            }
        }
        guard points.count == 15, result.count == points.count * sides.count else {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        offsets = result
        self.action = action
    }

    init(rig: CharacterRigAnimation, action: Action = .warning) throws {
        guard let url = AppResources.bundle.url(forResource: "liqingran.grip", withExtension: "json")
        else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        try self.init(rig: rig, data: Data(contentsOf: url), action: action)
    }

    func origin(index: Int, rest: CharacterRigAnimation.Transform, pose: CharacterRigAnimation.Transform,
                frame: Int, last: Int) throws -> SIMD3<Float> {
        guard let arm = offsets[index] else { return rest.position }
        let similarity = abs(simd_dot(rest.quaternion.vector, pose.quaternion.vector))
        switch action {
        case .warning:
            if frame == 0 || frame == last {
                guard similarity > 0.999999 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            } else if (71...123).contains(frame) {
                guard similarity < 0.991 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            }
        case .sewing(let initial):
            guard (0.89...0.99999).contains(similarity),
                  abs(simd_dot(initial[index].quaternion.vector, pose.quaternion.vector)) >= 0.999999
            else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        }
        return rest.position + rest.quaternion.act(arm) - pose.quaternion.act(arm)
    }
}
