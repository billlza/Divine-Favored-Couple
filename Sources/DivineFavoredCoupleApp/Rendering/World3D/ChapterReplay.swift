import GameKernel
import simd

/// An optional second camera, sampled from the saved Blender timeline.
/// A take and its cast share a clock and a field note. A stationary close-up
/// and the phone's moving glass continue to use their inspection lenses.
struct ChapterReplay: Sendable {
    /// The camera remains bounded even when two takes share a longer cast.
    static let maximumTakeSamples = 20 * 24 + 1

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
                guard cameras.count < ChapterReplay.maximumTakeSamples else { throw CangyunRuntimeScene.LoadError.invalidAsset }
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

    private struct Shot {
        let id: String
        let title: String
        let fixed: Bool

        init(_ id: String, _ title: String, fixed: Bool = false) {
            self.id = id
            self.title = title
            self.fixed = fixed
        }
    }

    private static func shots(for route: CangyunWalkRoute.ID) -> [Shot] {
        switch route {
        case .bloodKiln: [.init("blood_kiln.camera", "观看直播", fixed: true)]
        case .sectSendoff: [.init("sect_sendoff.words", "回看殿前叮嘱", fixed: true)]
        case .ruins: [.init("ruins.cells", "回看牢门开启")]
        case .sectStandoff: [.init("sect_standoff.return", "回看宗主归来")]
        case .soulEdge: [
            .init("soul_edge.recoil", "回看魔刀反噬"),
            .init("soul_edge.missing", "回看四明一暗")
        ]
        case .dragonBreath: [
            .init("dragon_breath.tablet", "回看召集令"),
            .init("dragon_breath.spirit", "回看龙魂引气")
        ]
        case .jadeReport: [
            .init("jade_report.question", "回看出关问讯")
        ]
        case .ghostDisc: [
            .init("ghost_disc.request", "回看索要骨瓷女"),
            .init("ghost_disc.disc", "回看镇鬼盘碎裂")
        ]
        case .vacantCourt: [
            .init("vacant_court.owner", "回看空院回望")
        ]
        case .wallStrike: [
            .init("wall_strike.strike", "回看一拳穿墙")
        ]
        case .yangMirror: [
            .init("yang_mirror.mirror", "回看阳魂镜")
        ]
        case .hiddenSign: [
            .init("hidden_sign.offer", "回看阶前作揖"),
            .init("hidden_sign.conceal", "回看推演受阻")
        ]
        case .immortalArray: [
            .init("immortal_array.below", "回看云下绝仙阵")
        ]
        case .silentNews: [
            .init("silent_news.awake", "回看闻讯睁眼")
        ]
        case .closedCity: [
            .init("closed_city.tale", "回看酒馆传闻"),
            .init("closed_city.cry", "回看长街封城")
        ]
        case .brokenIllusion: [
            .init("broken_illusion.cut", "回看一剑破幻"),
            .init("broken_illusion.search", "回看战后查验")
        ]
        case .twoLamps: [
            .init("two_lamps.rise", "回看隔纱问话")
        ]
        case .jadeBoxes: [
            .init("jade_boxes.open", "回看接连开盒")
        ]
        case .oneUse: [
            .init("one_use.exit", "回看退出前后")
        ]
        case .twinManuals: [
            .init("twin_manuals.pass", "回看托简授艺")
        ]
        case .fourPatients: [
            .init("four_patients.first", "回看两次用药")
        ]
        case .crystalCrossing: [
            .init("crystal_crossing.glass", "回看水晶入屏"),
            .init("crystal_crossing.again", "回看静室掩门")
        ]
        case .springWitness: [
            .init("spring_witness.lean", "回看长春功与一柄剑")
        ]
        case .twoSkies: [
            .init("two_skies.awe", "回看银河倒卷")
        ]
        case .moonRescue: [
            .init("moon_rescue.lids", "回看岳千池初醒")
        ]
        case .heldAnswer: [
            .init("held_answer.ask", "回看两次迟疑")
        ]
        case .baitPlan: [
            .init("bait_plan.boast", "回看元尊道体与旧誓")
        ]
        case .bareScroll: [
            .init("bare_scroll.tablet", "回看两人的所见")
        ]
        case .soulLamp: [
            .init("soul_lamp.trial", "回看清水潭问剑")
        ]
        case .invertedPool: [
            .init("inverted_pool.floor", "回看潭下试问")
        ]
        case .partingBank: [
            .init("parting_bank.vanish", "回看岸上的两种选择")
        ]
        case .riverPass: [
            .init("river_pass.sword", "回看横剑与雄关")
        ]
        case .returningFlame: [
            .init("returning_flame.fist", "回看离渊回焰")
        ]
        case .mutedJade: [
            .init("muted_jade.aside", "回看传音急讯")
        ]
        case .zhenwuArray: [
            .init("zhenwu_array.order", "回看真武误击"),
            .init("zhenwu_array.elders", "回看七人服种")
        ]
        case .needleLight: [
            .init("needle_light.fold", "回看停针与引线")
        ]
        case .blackTide: [
            .init("black_tide.tide", "回看桥下黑潮与赵英的回答")
        ]
        case .roofWatch: [
            .init("roof_watch.earlier", "回看天台与枪影")
        ]
        case .blackSaber: [
            .init("black_saber.scar", "回看剑痕与拔刀")
        ]
        case .scarredGate: [
            .init("scarred_gate.return", "回看门前的雷痕与剑痕")
        ]
        case .qingfengVisit: [
            .init("qingfeng_visit.welcome", "回看清丰门的回礼")
        ]
        case .unfamiliarJade: [
            .init("unfamiliar_jade.look", "回看王守一察觉玉简")
        ]
        case .nightDispatch: [
            .init("night_dispatch.pass", "回看夜行传音")
        ]
        case .streetSupper: [
            .init("street_supper.talk", "回看街边的商议")
        ]
        case .quietMirror: [
            .init("quiet_mirror.hear", "回看云白钰想起阳魂镜")
        ]
        case .goldenFlame: [
            .init("golden_flame.learn", "回看丹云听老祖求教"),
            .init("golden_flame.flame", "回看金色药王火升起")
        ]
        case .blackSmoke: [
            .init("black_smoke.steam", "回看王守一回头救炉")
        ]
        case .chorus: [
            .init("chorus.sound", "回看霸肌在黑暗中回头")
        ]
        case .elderWarning: [
            .init("elder_warning.elder", "回看柳长老打量霸肌")
        ]
        case .closedWeek: [
            .init("closed_week.week", "回看陈怀安收指握拳")
        ]
        case .stitchedTurtle: [
            .init("stitched_turtle.ask", "回看绣纹引出的两问")
        ]
        case .unraisedHand: [
            .init("unraised_hand.wait", "回看门外的脚步")
        ]
        case .rainStag: [
            .init("rain_stag.high", "回看四人落在斩妖司门前"),
            .init("rain_stag.junior", "回看王守一迟疑与白鹿破幕")
        ]
        case .swordPraise: [
            .init("sword_praise.pair", "回看李清然向师尊讨一句评语")
        ]
        case .greyOmen: [
            .init("grey_omen.pause", "回看从旧人到头顶盘旋的灰气"),
            .init("grey_omen.wang", "回看王德彪来见与舷边处置")
        ]
        case .yaochiCell: [.init("yaochi_cell.look", "回看隔栏对质")]
        case .yaochiFurnace: [.init("yaochi_furnace.dust", "回看试丹")]
        case .danRuins: [.init("dan_ruins.thanks", "回看三叩首")]
        case .soulBloom: [
            .init("soul_bloom.roots", "回看灵兰护根"),
            .init("soul_bloom.cocoon", "回看龙气入茧")
        ]
        case .huntBriefing: [
            .init("hunt_briefing.chart", "回看白板挂图")
        ]
        case .summitPost: [
            .init("summit_post.flight", "回看直升机降落"),
            .init("summit_post.entrance", "回看走进茅屋")
        ]
        case .quietReply: [
            .init("quiet_reply.reply", "回看清然的回答")
        ]
        case .arrayEdge: [
            .init("array_edge.hilt", "回看清然摩挲剑柄"),
            .init("array_edge.siege", "回看崖顶合围")
        ]
        case .silentPeak: [
            .init("silent_peak.eyelash", "回看近两步"),
            .init("silent_peak.stillness", "回看月下风停")
        ]
        case .intercept: [
            .init("intercept.news", "回看隔窗密报"),
            .init("intercept.smile", "回看须下微笑")
        ]
        case .dragonLake: [
            .init("dragon_lake.chain", "回看锁链骤震"),
            .init("dragon_lake.seal", "回看金盘映夜"),
            .init("dragon_lake.order", "回看洞口传令"),
            .init("dragon_lake.eddy", "回看暗涡止战")
        ]
        case .returnedGift: [
            .init("returned_gift.breath", "回看异界初至"),
            .init("returned_gift.consider", "回看托腮沉吟"),
            .init("returned_gift.porcelain", "回看却礼还丹")
        ]
        case .starChart: [
            .init("star_chart.vault", "回看星河入盘"),
            .init("star_chart.palm", "回看以拳击掌")
        ]
        case .auction: [
            .init("auction.cost", "回看只收钱"),
            .init("auction.decision", "回看点名王德彪")
        ]
        case .spiritSight: [
            .init("spirit_sight.fist", "回看蹙眉示警"),
            .init("spirit_sight.threads", "回看天眼灵光"),
            .init("spirit_sight.nose", "回看一摸鼻尖")
        ]
        case .reversedRite: [
            .init("reversed_rite.seal", "回看掐诀地裂"),
            .init("reversed_rite.offer", "回看双手托刀")
        ]
        case .emberArm: [
            .init("ember_arm.ashes", "回看残火生臂"),
            .init("ember_arm.scars", "回看双痕噬甲"),
            .init("ember_arm.blow", "回看一拳破身")
        ]
        case .osakaHeight: [
            .init("osaka_height.cracks", "回看楼顶裂痕"),
            .init("osaka_height.outlook", "回看夜望华区")
        ]
        case .soulVisit: [
            .init("soul_visit.walk", "回看廊下同行"),
            .init("soul_visit.parting", "回看神游将尽")
        ]
        case .pepperMemory: [.init("pepper_memory.taste", "回看一口故味")]
        case .rovingHealers: [
            .init("roving_healers.journey", "回看弟子出谷"),
            .init("roving_healers.fee", "回看诊后拱手")
        ]
        case .hiddenErrand: [.init("hidden_errand.question", "回看问过来意")]
        case .strangeIngredient: [.init("strange_ingredient.parcel", "回看丹室辨物")]
        case .jiangeAssembly: [.init("jiange_assembly.welcome", "回看大会开场")]
        case .lostDisciple: [.init("lost_disciple.choice", "回看谷中追问")]
        case .skyTrace: [.init("sky_trace.restraint", "回看两道天机")]
        case .phoenixLitter: [.init("phoenix_litter.curtain", "回看玉瑶掀帘")]
        case .lingxiStorm: [.init("lingxi_storm.flute", "回看一剑破境")]
        case .yaochiGarden: [.init("yaochi_garden.visit", "回看雾中相逢")]
        case .rosyCliff: [.init("rosy_cliff.wounded", "回看崖边探望")]
        case .yaochiElixir: [
            .init("yaochi_elixir.procession", "回看白衣托炉"),
            .init("yaochi_elixir.scent", "回看揭盖辨丹")
        ]
        case .council: [
            .init("council.bottle", "回看堂前议事"),
            .init("council.awakening", "回看清然破境")
        ]
        case .swordTomb: [
            .init("sword_tomb.request", "回看堂前请命"),
            .init("sword_tomb.startle", "回看剑冢相遇")
        ]
        default: []
        }
    }

    /// Every stop uses the same interval for live playback, restoring at
    /// a checkpoint and replaying the note. The camera stays at the note
    /// only for fixed inspections. Moving lenses are in timeline order.
    static func plans(scene: CangyunRuntimeScene, takes: [Take]?) throws -> [Self] {
        guard let route = scene.route else {
            guard takes == nil else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            return []
        }
        if route == .bloodKiln {
            guard case .handset = scene.mirror?.source else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        }
        let shots = shots(for: route)
        guard !shots.isEmpty else {
            guard takes == nil else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            return []
        }
        let moving = shots.filter { !$0.fixed }.count
        guard let cue = ChapterPerformance.cue(for: route), cue.action == .sequence, !cue.cycles,
              let motion = scene.daylight.motion, let track = motion.tracks.first,
              route.hasIndependentHeroine == route.usesChapterPose,
              (route.armature != nil) == (motion.heroine != nil),
              Set(shots.map(\.id)).count == shots.count,
              moving == 0 ? takes == nil : takes?.count == moving,
              let walkway = scene.walkway else { throw CangyunRuntimeScene.LoadError.invalidAsset }

        let intervals = try cue.intervals(fps: motion.fps, sampleCount: track.samples.count)
        guard intervals.count == shots.count else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        if track.samples.count > maximumTakeSamples {
            guard let takes, takes.count == 2,
                  takes[0].camera(at: Float(intervals[0].frames.count - 1)) == takes[1].camera(at: 0)
            else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        }
        let guide = try JourneyGuide(route: walkway)
        var lenses = (takes ?? []).makeIterator()
        return try zip(shots, intervals).map { shot, interval in
            guard scene.inspections[shot.id] != nil,
                  let note = guide.notes.first(where: { $0.id.rawValue == shot.id })
            else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            let lens: Take?
            if shot.fixed {
                lens = nil
            } else {
                guard let take = lenses.next() else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                lens = take
            }
            try lens?.validate(noteID: shot.id, length: interval.frames.count,
                               station: note.item.position, reach: note.item.radius + 6)
            return Self(route: route, noteID: shot.id, title: shot.title, startDistance: interval.distance,
                        take: lens, fps: Float(motion.fps), firstTick: interval.frames.lowerBound)
        }
    }

    func camera(at seconds: Float, inspection: CameraPose) -> CameraPose {
        take?.camera(at: seconds * fps - Float(firstTick)) ?? inspection
    }
}
