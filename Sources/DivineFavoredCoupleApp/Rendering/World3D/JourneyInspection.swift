import Foundation
import GameKernel
import simd

/// An authored lens for one real object in the loaded environment. The
/// visitor and the motor's camera stay where the player opened the note.
struct JourneyInspection: Decodable, Sendable {
    let note: String
    let eye: SIMD3<Float>
    let target: SIMD3<Float>
    let fieldOfView: Float

    var mount: String?

    /// Both endpoints are authored in the same still as the mesh. Applying
    /// one rigid matrix keeps the aim on the subject after a late arrival
    /// or seek, without feeding the previous camera back into the next frame.
    struct Lens: Sendable {
        let reference: CameraPose
        let track: Int?

        func camera(at time: Float?, motion: JourneyMotion?) -> CameraPose? {
            guard let track else { return reference }
            guard let motion, let time, time.isFinite, motion.tracks.indices.contains(track) else { return nil }
            let pose = motion.tracks[track].matrix(at: motion.sampleFrame(seconds: time))
            return Self.carried(reference, by: pose)
        }

        static func carried(_ camera: CameraPose, by transform: simd_float4x4) -> CameraPose {
            func moved(_ point: SIMD3<Float>) -> SIMD3<Float> {
                let p = transform * SIMD4(point, 1)
                return SIMD3(p.x, p.y, p.z)
            }
            return CameraPose(eye: moved(camera.eye), target: moved(camera.target),
                              fieldOfView: camera.fieldOfView)
        }
    }

    static func checked(_ entries: [Self]?, route: CangyunWalkRoute?,
                        motion: JourneyMotion? = nil) throws -> [String: Lens] {
        guard let entries else { return [:] }
        guard let route, !entries.isEmpty else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        let notes = try JourneyGuide(route: route).notes
        guard entries.count <= notes.count else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        var result: [String: Lens] = [:]
        for entry in entries {
            guard let source = notes.first(where: { $0.id.rawValue == entry.note }),
                  result[entry.note] == nil,
                  simd_distance(source.item.position, entry.eye) <= source.item.radius + 6,
                  simd_distance(source.item.position, entry.target) <= source.item.radius + 6,
                  CameraProjection.fieldOfViewRange.contains(entry.fieldOfView) else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
            let camera = CameraPose(eye: entry.eye, target: entry.target, fieldOfView: entry.fieldOfView)
            _ = try camera.viewMatrix()
            var track: Int?
            if let mount = entry.mount {
                guard !mount.isEmpty, !source.isBroadcast, let motion,
                      let index = motion.tracks.firstIndex(where: { $0.name == mount }),
                      !motion.tracks.dropFirst(index + 1).contains(where: { $0.name == mount }),
                      motion.ambientTracks?.contains(index) != true else {
                    throw CangyunRuntimeScene.LoadError.invalidAsset
                }
                let carrier = motion.tracks[index]
                guard carrier.appearance == nil, carrier.hemScale == nil, carrier.uniformScale == nil,
                      !carrier.samples.isEmpty else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                track = index
            }
            result[entry.note] = Lens(reference: camera, track: track)
        }
        return result
    }
}

extension CangyunRuntimeScene {
    /// Only a currently highlighted, matching note may own the lens. The
    /// chapter page, notebook, another scene or a stale prompt cannot take it.
    func inspection(page: GamePage?, guide: JourneyGuide, figure: WorldFrame.Figure? = nil,
                    phase: ChapterPerformance.Phase? = nil) -> CameraPose? {
        guard case .encounter(.note(let note)) = page, guide.prompt == .note(note),
              note.route == route else { return nil }
        guard var camera = inspections[note.id.rawValue]?.camera(
            at: phase?.originAndAge.w, motion: daylight.motion
        ) else { return nil }
        if note.isBroadcast {
            // Carry both ends of the close-up with the same camera mount
            // as the display, including the still for reduced motion.
            guard case .handset(let lens) = mirror?.source, let motion = daylight.motion,
                  let phase else { return nil }
            let sample = motion.sampleFrame(seconds: phase.originAndAge.w)
            camera = JourneyInspection.Lens.carried(camera, by: motion.tracks[lens.track].matrix(at: sample))
        }
        if note.id.rawValue == "array_edge.hilt", let phase, phase.originAndAge.w >= RidgeCast.change {
            // The pair has already left. The replay button still opens
            // the hand study. The current inspection shows its aftermath.
            return inspections["array_edge.stubble"]?.reference
        }
        if note.id.rawValue == "tianquan.gate" || note.id.rawValue == "array_edge.hilt",
           let figure, let take = daylight.motion?.heroine {
            let offset = figure.position - take.origin
            camera.eye += offset
            camera.target += offset
        }
        if note.id.rawValue == "arena_final.last", let figure {
            // An early reader may arrive before the contestants meet.
            // Follow the same face, even while the feet are still moving.
            let offset = figure.position.x - ChapterCharacter.finalMark.x
            camera.eye.x += offset
            camera.target.x += offset
        }
        return camera
    }
}
