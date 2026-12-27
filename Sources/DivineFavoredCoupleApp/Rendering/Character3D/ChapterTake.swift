import Foundation
import simd

/// World mark and joint-local animation from the Blender chapter armature.
/// A matching skeleton is mandatory. The playable mesh is never duplicated
/// in the scene buffers and no part of this pose is stored in the save file.
struct ChapterTake: Decodable, Sendable {
    let origin: SIMD3<Float>
    let facing: Float
    let rigSHA256: String
    let clip: CharacterRigAnimation.Clip

    struct Sample {
        let clip: CharacterRigAnimation.Clip
        let frame: Float
        let influence: Float
    }

    func sample(at seconds: Float) -> Sample? {
        // Release the held pose to the breathing clip before her first step.
        let end = Float(clip.frames.count - 1)
        let time = max(0, seconds * clip.fps)
        guard time < end else { return nil }
        let t = min(1, (end - time) / 16)
        return Sample(clip: clip, frame: time, influence: t*t*(3 - 2*t))
    }

    func validate() throws {
        guard let url = AppResources.bundle.url(forResource: "liqingran.rig", withExtension: "json")
        else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        try validate(rigData: Data(contentsOf: url))
    }

    func validate(rigData: Data) throws {
        typealias Failure = CangyunRuntimeScene.LoadError
        guard CharacterNativePackage.File.hash(rigData) == rigSHA256,
              clip.name == "gate_recovery", clip.fps == 24, clip.frames.count == 163,
              (-7 ... -4).contains(origin.x), abs(origin.y - 2.731) < 0.003,
              (-5 ... -3).contains(origin.z), (2.1...2.5).contains(facing) else { throw Failure.invalidAsset }
        let rig = try JSONDecoder().decode(CharacterRigAnimation.self, from: rigData)
        try rig.validate()
        var lowest = Float.infinity
        for (i, frame) in clip.frames.enumerated() {
            guard frame.count == rig.bones.count else { throw Failure.invalidAsset }
            for (index, local) in frame.enumerated() {
                guard local.isValid else { throw Failure.invalidAsset }
                if index != 0, simd_distance(local.position, rig.bones[index].rest.position) > 0.0002 {
                    throw Failure.invalidAsset
                }
                if i > 0 {
                    let previous = clip.frames[i - 1][index]
                    guard simd_distance(local.position, previous.position) < 0.12,
                          abs(simd_dot(previous.quaternion.vector, local.quaternion.vector)) > 0.92
                    else { throw Failure.invalidAsset }
                }
            }
            let root = frame[0].position
            guard abs(root.x) < 0.08, (0.52...1.04).contains(root.y), abs(root.z) < 0.51
            else { throw Failure.invalidAsset }
            lowest = min(lowest, root.y)
        }
        guard lowest < 0.55, let last = clip.frames.last?.first,
              simd_distance(last.position, rig.bones[0].rest.position) < 0.0002 else {
            throw Failure.invalidAsset
        }
    }
}
