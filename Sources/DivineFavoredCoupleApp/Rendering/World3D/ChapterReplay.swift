import GameKernel
import simd

/// An optional second camera, sampled from the saved Blender timeline.
/// A take and its cast share a clock and a field note. A stationary close-up
/// and the phone's moving glass continue to use their inspection lenses.
struct ChapterReplay: Sendable {
    struct Take: Decodable, Sendable {
        let note: String
        private let samples: [CameraPose]

        private enum CodingKeys: CodingKey { case note, samples }

        init(from decoder: Decoder) throws {
            let record = try decoder.container(keyedBy: CodingKeys.self)
            note = try record.decode(String.self, forKey: .note)
            var rows = try record.nestedUnkeyedContainer(forKey: .samples)
            var cameras: [CameraPose] = []
            while !rows.isAtEnd {
                guard cameras.count < 481 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                var row = try rows.nestedUnkeyedContainer()
                let eye = try SIMD3<Float>(row.decode(Float.self), row.decode(Float.self), row.decode(Float.self))
                let aim = try SIMD3<Float>(row.decode(Float.self), row.decode(Float.self), row.decode(Float.self))
                let fov = try row.decode(Float.self)
                guard row.isAtEnd, CameraProjection.fieldOfViewRange.contains(fov),
                      simd_length(eye) < 1000, simd_length(aim) < 1000 else {
                    throw CangyunRuntimeScene.LoadError.invalidAsset
                }
                cameras.append(CameraPose(eye: eye, target: aim, fieldOfView: fov))
            }
            guard cameras.count >= 2 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            samples = cameras
        }

        func validate(noteID: String, length: Int, station: SIMD3<Float>, reach: Float) throws {
            guard note == noteID, samples.count == length else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            var last: CameraPose?
            for sample in samples {
                let view = sample.target - sample.eye
                guard simd_distance(sample.eye, station) <= reach,
                      simd_length(SIMD2(view.x, view.z)) > 0.42, simd_length(view) < 98
                else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                if let previous = last {
                    let before = previous.target - previous.eye
                    // The optical axis varies linearly. Test its closest
                    // approach to vertical over the entire frame interval.
                    let flat = SIMD2(before.x, before.z)
                    let step = SIMD2(view.x, view.z) - flat
                    let square = simd_length_squared(step)
                    let u = square == 0 ? 0 : min(1, max(0, -simd_dot(flat, step) / square))
                    guard simd_length(flat + u * step) > 0.42,
                          simd_distance(sample.eye, previous.eye) < 0.14,
                          abs(sample.fieldOfView - previous.fieldOfView) < 2,
                          simd_dot(simd_normalize(view), simd_normalize(before)) > 0.988
                    else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                }
                last = sample
            }
        }

        func camera(at frame: Float) -> CameraPose {
            let clamped = max(0, min(frame, Float(samples.count - 1)))
            let i = Int(clamped)
            let a = samples[i], b = samples[min(i + 1, samples.count - 1)]
            let u = clamped - Float(i)
            return CameraPose(eye: a.eye + (b.eye - a.eye) * u,
                              target: a.target + (b.target - a.target) * u,
                              fieldOfView: a.fieldOfView + (b.fieldOfView - a.fieldOfView) * u)
        }
    }

    let route: CangyunWalkRoute.ID
    let noteID: String
    let title: String
    let startDistance: Float
    private let take: Take?
    private let fps: Float
    private let firstTick: Int

    /// Fixed inspections and the moving lens share the validated chapter
    /// clock. A route with an intermission can be read independently on
    /// either side of the pass without moving the player between notes.
    static func plans(scene: CangyunRuntimeScene, takes: [Take]?) throws -> [Self] {
        guard let route = scene.route else {
            guard takes == nil else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            return []
        }
        let shot: (note: String, title: String, moving: Bool)
        let opening: (note: String, title: String)?
        switch route {
        case .soulVisit: opening = ("soul_visit.walk", "回看廊下同行")
        case .rovingHealers: opening = ("roving_healers.journey", "回看弟子出谷")
        case .swordTomb: opening = ("sword_tomb.request", "回看堂前请命")
        case .yaochiElixir: opening = ("yaochi_elixir.procession", "回看白衣托炉")
        case .council: opening = ("council.bottle", "回看堂前议事")
        default: opening = nil
        }
        switch route {
        case .bloodKiln:
            guard case .handset = scene.mirror?.source else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            shot = ("blood_kiln.camera", "观看直播", false)
        case .sectSendoff: shot = ("sect_sendoff.words", "回看殿前叮嘱", false)
        case .ruins: shot = ("ruins.cells", "回看牢门开启", true)
        case .sectStandoff: shot = ("sect_standoff.return", "回看宗主归来", true)
        case .yaochiCell: shot = ("yaochi_cell.look", "回看隔栏对质", true)
        case .yaochiFurnace: shot = ("yaochi_furnace.dust", "回看试丹", true)
        case .danRuins: shot = ("dan_ruins.thanks", "回看三叩首", true)
        case .soulVisit: shot = ("soul_visit.parting", "回看神游将尽", true)
        case .pepperMemory: shot = ("pepper_memory.taste", "回看一口故味", true)
        case .rovingHealers: shot = ("roving_healers.fee", "回看诊后拱手", true)
        case .hiddenErrand: shot = ("hidden_errand.question", "回看问过来意", true)
        case .strangeIngredient: shot = ("strange_ingredient.parcel", "回看丹室辨物", true)
        case .jiangeAssembly: shot = ("jiange_assembly.welcome", "回看大会开场", true)
        case .lostDisciple: shot = ("lost_disciple.choice", "回看谷中追问", true)
        case .skyTrace: shot = ("sky_trace.restraint", "回看两道天机", true)
        case .phoenixLitter: shot = ("phoenix_litter.curtain", "回看玉瑶掀帘", true)
        case .lingxiStorm: shot = ("lingxi_storm.flute", "回看一剑破境", true)
        case .yaochiGarden: shot = ("yaochi_garden.visit", "回看雾中相逢", true)
        case .rosyCliff: shot = ("rosy_cliff.wounded", "回看崖边探望", true)
        case .yaochiElixir: shot = ("yaochi_elixir.scent", "回看揭盖辨丹", true)
        case .council: shot = ("council.awakening", "回看清然破境", true)
        case .swordTomb: shot = ("sword_tomb.startle", "回看剑冢相遇", true)
        default:
            guard takes == nil else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            return []
        }
        let expected: Int? = opening != nil ? 2 : (shot.moving ? 1 : nil)
        guard let cue = ChapterPerformance.cue(for: route), cue.action == .sequence, !cue.cycles,
              let motion = scene.daylight.motion, let track = motion.tracks.first,
              route.hasIndependentHeroine == route.usesChapterPose, motion.heroine == nil,
              (cue.intermission != nil) == (opening != nil), takes?.count == expected,
              let walkway = scene.walkway
        else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        let guide = try JourneyGuide(route: walkway)
        let last = track.samples.count - 1
        func plan(_ id: String, _ title: String, distance: Float, lens: Take?, frames: ClosedRange<Int>) throws -> Self {
            guard scene.inspections[id] != nil, cue.range.contains(distance),
                  let note = guide.notes.first(where: { $0.id.rawValue == id })
            else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            try lens?.validate(noteID: id, length: frames.count,
                               station: note.item.position, reach: note.item.radius + 6)
            return Self(route: route, noteID: id, title: title, startDistance: distance,
                        take: lens, fps: Float(motion.fps), firstTick: frames.lowerBound)
        }
        if let opening {
            guard let pause = cue.intermission, pause.resumeAt > cue.range.lowerBound,
                  let first = takes?.first, let second = takes?.last
            else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            let held = pause.seconds * Float(motion.fps)
            guard let split = Int(exactly: held), split > 0, split < last
            else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            return [
                try plan(opening.note, opening.title, distance: cue.range.lowerBound,
                         lens: first, frames: 0...split),
                try plan(shot.note, shot.title, distance: pause.resumeAt, lens: second, frames: split...last)
            ]
        }
        return [try plan(shot.note, shot.title, distance: cue.range.lowerBound, lens: takes?.first, frames: 0...last)]
    }

    func camera(at seconds: Float, inspection: CameraPose) -> CameraPose {
        take?.camera(at: seconds * fps - Float(firstTick)) ?? inspection
    }
}
