import Foundation
import GameKernel
import simd

/// The exporter records one continuous centreline from the severed
/// shoulder to the end of the middle finger. All lifted plates and finger
/// joints carry a distance from their base. Their other fade is a common breakup.
extension JourneyMotion {
    func validateRegrowth(for route: CangyunWalkRoute?) throws {
        if let route {
            guard (route.id == .emberArm) == (regrowth != nil) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        }
        guard let regrowth else { return }
        let bones = ["upper -1", "lower -1", "palm -1", "digit -1 1.0", "digit -1 1.1", "digit -1 1.2"]
        guard regrowth.count == bones.count, let root = tracks.first(where: { $0.name == "Oni | station" }),
              root.appearance == Self.breakup else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        var end: Float = 0
        for (index, bone) in zip(regrowth, bones) {
            guard tracks.indices.contains(index), tracks[index].name == "Oni | " + bone,
                  let entry = tracks[index].appearance, entry.x > 0, entry.x <= end + 0.81,
                  entry.y > end, entry.y < 6 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            end = entry.y
        }
        var growing = Set(bones.prefix(3))
        for k in 0...4 {
            for i in 0..<(k == 4 ? 2 : 3) { growing.insert("digit -1 \(k).\(i)") }
        }
        for track in tracks {
            if let window = track.appearance, window.x > 0, window.x < 6 {
                guard track.name.hasPrefix("Oni | "), growing.remove(String(track.name.dropFirst(6))) != nil,
                      window.y <= 6, window.z == Self.breakup.z, window.w == Self.breakup.w else {
                    throw CangyunRuntimeScene.LoadError.invalidAsset
                }
            } else if track.name.hasPrefix("Oni | ") {
                guard track.appearance == Self.breakup else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            } else if let window = track.appearance, window.z < 6 {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
        }
        guard growing.isEmpty else { throw CangyunRuntimeScene.LoadError.invalidAsset }
    }

    static let breakup = SIMD4<Float>(0, 0, 16.431, 17.11)

    /// Before six seconds only the forming limb can have fractional
    /// coverage. The body and its shadow use a separate exit contour.
    func revealsAlongArm(at seconds: Float) -> Bool {
        regrowth != nil && seconds < 6
    }

    /// Follow the animated shoulder, elbow, wrist and fingers rather
    /// than interpolating in the static bind pose. Preserve the hue and
    /// range of the designated landmark even when the camera backs away.
    func followFlame(_ lamps: inout JourneyLighting.Uniforms, pose: [simd_float4x4]) {
        guard let regrowth, let first = regrowth.first else { return }
        let age = lamps.event.w
        func position(_ index: Int) -> SIMD3<Float> {
            let p = pose[index] * SIMD4(tracks[index].pivot, 1)
            return SIMD3(p.x, p.y, p.z)
        }
        var front = position(first)
        for (a, b) in zip(regrowth, regrowth.dropFirst()) {
            front = simd_mix(front, position(b), SIMD3(repeating: tracks[a].coverage(at: age)))
        }
        let heat = simd_smoothstep(0.19, 0.91, age) * (1 - simd_smoothstep(5.67, 7.19, age))
        let shock = simd_smoothstep(16.38, 16.54, age) * (1 - simd_smoothstep(16.54, 17.53, age))
        let centre = SIMD3(lamps.event.x, lamps.event.y, lamps.event.z)
        let source = age < 9 ? front : centre + SIMD3(-0.29, 0.07, 0.31)
        lamps.near[0] = SIMD4(source + SIMD3(0, 0.139, 0), lamps.near[0].w * (heat + 2.31 * shock))
        lamps.fill += shock * SIMD4(0.31, 0.117, 0.041, 0)
    }
}
