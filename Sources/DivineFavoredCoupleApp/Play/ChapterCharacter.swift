import GameKernel
import simd

extension CangyunWalkRoute.ID {
    var armature: ChapterTake.Performance? {
        switch self {
        case .baitPlan: .question
        case .greyOmen: .refusal
        case .swordPraise: .praise
        case .stitchedTurtle: .embroidery
        case .needleLight: .stitching
        case .heldAnswer: .apology
        case .crystalCrossing: .meditation
        case .tianquan: .recovery
        case .quietReply: .reply
        case .arrayEdge: .grass
        case .silentPeak: .peak
        case .spiritSight: .warning
        default: nil
        }
    }

    /// A first-person witness can still see Qingran in the scene.
    var hasIndependentHeroine: Bool { self == .gale || self == .arenaFinal || armature != nil || usesChapterPose }
    /// The same unbroken clock drives the native body and the moving lens.
    var usesChapterPose: Bool {
        switch self {
        case .greyOmen, .rainStag, .swordPraise, .council, .soulVisit, .dragonLake, .crystalCrossing, .baitPlan, .heldAnswer, .needleLight, .stitchedTurtle, .quietReply, .arrayEdge, .silentPeak, .spiritSight: true
        default: false
        }
    }
    var needsHeroine: Bool { !isObserver || hasIndependentHeroine || self == .gateMirror || self == .ascensionDesk }
}

/// One position for the native character, its pose, depth pass and shadow.
/// The visitor's body and save point stay on deck even during the ascent.
struct ChapterCharacter {
    let traveller: TravellerPose
    let ground: Float
    let gaze: GazePose
    let motion: SwordMoment?

    var figure: WorldFrame.Figure {
        var mark = WorldFrame.Figure(traveller: traveller)
        mark.ground = ground
        mark.chapterStroke = motion
        return mark
    }

    /// The ring rises on the desk, then settles into a smaller space.
    /// The observer's walking controls never move this body.
    static func examiningRing(at time: Float, standing: LocomotionAnimator) -> Self {
        func ease(_ a: Float, _ b: Float) -> Float {
            let u = max(0, min(1, (time-a)/(b-a)))
            return u*u*(3-2*u)
        }
        let turn = ease(0.18, 1.91)
        let lower = ease(2.46, 4.21)
        let start = SIMD3<Float>(0.631, 3.281, -13.341)
        let facing: Float = 0.137 + 0.527*turn - 0.099*lower
        let hand = SIMD3<Float>(2.317, 4.351 + 0.491*turn - 0.41*lower, -14.63)
        let target = simd_mix(start + SIMD3<Float>(0.37, 1.591, -2.71), hand,
                              SIMD3<Float>(repeating: ease(0.03, 1.26)))
        let gaze = GazeSolver.solve(eye: start + [0, 1.56, 0], facing: facing, target: target)
        return Self(traveller: standing.pose(at: start, facing: facing), ground: start.y,
                    gaze: gaze ?? .ahead, motion: nil)
    }

    /// Accelerate and brake on the first and last partial stride. Distance,
    /// blend and pace are sampled from the same continuous curve.
    private struct Crossing {
        let length, speed, distance, step: Float

        init(_ time: Float, start: Float, duration: Float, ramp: Float, cycles: Float) {
            length = cycles * LegacyLocomotion.walkStride
            speed = length / (duration - ramp)
            let elapsed = min(duration, max(0, time - start))
            let remaining = duration - elapsed
            if elapsed < ramp {
                distance = speed * elapsed * elapsed / (2*ramp)
            } else if remaining < ramp {
                distance = length - speed * remaining * remaining / (2*ramp)
            } else {
                distance = speed * (elapsed - 0.5*ramp)
            }
            step = min(1, min(remaining, elapsed) / ramp)
        }
    }

    /// The narrow shelf runs beside the visitor path. The last planted
    /// step turns towards the nearer rim of the formation before she
    /// follows the light up, then back down to the water.
    struct Lakeside {
        let position: SIMD3<Float>
        let facing: Float
        let focus: SIMD3<Float>
        private let time: Float
        private let crossing: Crossing

        init(at age: Float) {
            let t = max(0, age)
            time = t
            let walk = Crossing(t, start: 4.68, duration: 3.74, ramp: 0.36, cycles: 5)
            crossing = walk
            let tilt: Float = -0.101
            let radius: Float = 0.942
            let arc = max(0, walk.distance - walk.length + radius * 1.027)
            let straight = walk.distance - arc
            let facingDuringStep = tilt + arc / radius
            facing = facingDuringStep + 0.183 * simd_smoothstep(8.33, 9.72, t)
            let x = -7.671 + straight * sin(tilt) + radius * (cos(tilt) - cos(facingDuringStep))
            let y = -20.813 + straight * cos(tilt) + radius * (sin(facingDuringStep) - sin(tilt))
            position = [x, 12.31, -y]
            let rush = simd_smoothstep(4.21, 4.88, t)
            let entrance = position + SIMD3<Float>(-1.8, 1.39, -6.81)
            let watch = simd_mix(position + [6.34, 0.361, -4.63], entrance, SIMD3(repeating: rush))
            let lift = simd_smoothstep(7.31, 8.69, t)
            let high = simd_mix(watch, [18.76, 37.4, -1.3], SIMD3(repeating: lift))
            focus = simd_mix(high, [39, 1.1, -2], SIMD3(repeating: simd_smoothstep(15.97, 17.51, t)))
        }

        func character(standing: LocomotionAnimator) -> ChapterCharacter {
            let traveller = standing.stagedPose(at: position, facing: facing, distance: crossing.distance,
                                                pace: crossing.speed, travelWeight: crossing.step)
            let gaze = GazeSolver.solve(eye: position + [0, 1.55, 0], facing: facing, target: focus)
            return ChapterCharacter(traveller: traveller, ground: position.y, gaze: gaze ?? .ahead, motion: nil)
        }

        func drape(reduced: Bool) -> ChapterDrape {
            func close(_ t: Float) -> Float {
                simd_smoothstep(t, t + 0.076, time) * (1 - simd_smoothstep(t + 0.107, t + 0.231, time))
            }
            let blink = max(close(2.04), close(4.35), close(7.425), close(12.571), close(16.617))
            let guardHand = simd_smoothstep(1.93, 2.74, time) * (1 - simd_smoothstep(4.11, 4.86, time))
            return ChapterDrape(shelter: 0.91 - 0.45 * crossing.step, reach: 0.478 * guardHand, still: reduced,
                                eyelids: reduced ? 0 : blink)
        }
    }

    /// Walk beside Chen in the east aisle of the shelter. Both halves
    /// come to rest on a whole stride. The second step sequence bends
    /// towards him before she stops to look down at the food.
    struct Visit {
        private let time: Float
        private let distance: Float
        private let pace: Float
        private let blend: Float
        let position: SIMD3<Float>
        let facing: Float
        let focus: SIMD3<Float>

        init(at age: Float) {
            let t = max(0, age)
            let tour = Crossing(t, start: 0.46, duration: 6.54, ramp: 0.415, cycles: 7)
            let leave = Crossing(t, start: 8.59, duration: 3.04, ramp: 0.415, cycles: 3)
            distance = tour.distance + leave.distance
            time = t
            pace = tour.speed
            blend = max(tour.step, leave.step)
            let radius: Float = 0.93
            let arc = max(0, leave.distance - (leave.length - 0.89 * radius))
            let yaw = arc / radius
            let x: Float = 3.177 + radius * (1 - cos(yaw))
            let y: Float = 3.594 + distance - arc + radius * sin(yaw)
            position = [x, 0.54, -y]
            let curious = simd_smoothstep(1.64, 2.93, t) * (1 - simd_smoothstep(5.26, 6.84, t))
            let farewell = simd_smoothstep(9.91, 11.87, t)
            let parcel = simd_smoothstep(12.21, 13.82, t) * (1 - simd_smoothstep(14.62, 16.54, t))
            facing = yaw + 0.024 * curious
            let aisle = position + SIMD3<Float>(-0.43, 1.53, -3.032)
            let neighbour = position + SIMD3<Float>(1.628, 1.555, -1.023)
            let glance = simd_mix(aisle, neighbour, SIMD3(repeating: curious))
            let look = simd_mix(glance, [4.94, 2.107, -15.167], SIMD3(repeating: farewell))
            focus = simd_mix(look, [4.56, 1.674, -14.911], SIMD3(repeating: parcel))
        }

        func character(standing: LocomotionAnimator) -> ChapterCharacter {
            let traveller = standing.stagedPose(at: position, facing: facing, distance: distance,
                                                pace: pace, travelWeight: blend)
            let gaze = GazeSolver.solve(eye: position + [0, 1.55, 0], facing: facing, target: focus)
            return ChapterCharacter(traveller: traveller, ground: position.y, gaze: gaze ?? .ahead, motion: nil)
        }

        func drape(reduced: Bool) -> ChapterDrape {
            func blink(_ at: Float) -> Float {
                simd_smoothstep(at, at + 0.086, time) * (1 - simd_smoothstep(at + 0.115, at + 0.257, time))
            }
            let eyes = max(blink(1.71), blink(6.31), blink(10.23), blink(15.19))
            let reach = simd_smoothstep(13.34, 14.81, time) * (1 - simd_smoothstep(15.28, 17.21, time))
            return ChapterDrape(shelter: 1 - 0.32 * blend, reach: 0.71 * reach, still: reduced,
                                eyelids: reduced ? 0 : eyes)
        }
    }

    /// Walk out through the open side of the pair, then curve around
    /// the attendant. Turning on the spot would run into the gatepost.
    static func leavingGate(_ take: ChapterTake, at time: Float, standing: LocomotionAnimator) -> Self {
        func ease(_ a: Float, _ b: Float) -> Float {
            let x = min(1, max(0, (time-a)/(b-a)))
            return x*x*(3 - 2*x)
        }
        let walk = Crossing(time, start: 6.75, duration: 6.125, ramp: 0.49, cycles: 7)
        let radius: Float = 1.396
        let yaw = take.facing
        let arc = min(walk.distance, radius * yaw)
        let turn = yaw - arc / radius
        let forward = walk.distance - arc
        let position = take.origin + SIMD3(radius * (cos(turn) - cos(yaw)), 0,
                                            radius * (sin(turn) - sin(yaw)) - forward)
        let facing = turn + 0.821 * ease(12.47, 13.77)
        let traveller = standing.stagedPose(at: position, facing: facing, distance: walk.distance, pace: walk.speed,
                                           travelWeight: walk.step)
        let arrival = ease(13.24, 14.21) * (1 - ease(14.64, 15.41))
        let target = SIMD3<Float>(6.13, 4.411 + 2.31*arrival, -19.661)
        let look = GazeSolver.solve(eye: position + [0, 1.55, 0], facing: facing, target: target)
        return Self(traveller: traveller, ground: position.y, gaze: time > 12.5 ? look ?? .ahead : .ahead,
                    motion: nil)
    }

    /// The observer stays on the west walk. Qingran's weight stays over
    /// the same two feet while her attention passes from inward breath to Chen.
    static let councilMark = SIMD3<Float>(4.216, 8.462, -15.719)

    struct Awakening {
        let eyes: Float
        let pressure: Float
        let focus: SIMD3<Float>
        let time: Float

        init(at age: Float) {
            time = max(0, age)
            let settle = simd_smoothstep(6.721, 7.571, time)
            let release = simd_smoothstep(11.93, 12.41, time)
            let notice = simd_smoothstep(12.11, 13.74, time)
            let blink = simd_smoothstep(15.77, 15.87, time) * (1 - simd_smoothstep(15.93, 16.071, time))
            eyes = max(settle * (1 - release), blink)
            pressure = simd_smoothstep(10.82, 12.125, time) * (1 - simd_smoothstep(12.14, 14.261, time))
            let contemplative = SIMD3<Float>(4.011, 9.431, -13.753)
            let before = simd_mix(SIMD3<Float>(6.34, 9.72, -7.661), contemplative, SIMD3(repeating: settle))
            focus = simd_mix(before, [3.731, 10.036, -10.791], SIMD3(repeating: notice))
        }

        func character(standing: LocomotionAnimator) -> ChapterCharacter {
            let mark = ChapterCharacter.councilMark
            let facing: Float = -2.847
            let gaze = GazeSolver.solve(eye: mark + [0, 1.56, 0], facing: facing, target: focus)
            return ChapterCharacter(traveller: standing.pose(at: mark, facing: facing), ground: mark.y,
                                    gaze: gaze ?? .ahead, motion: nil)
        }

        func drape(reduced: Bool) -> ChapterDrape {
            let lower = simd_smoothstep(8.25, 10.93, time)
            let collect = lower * (1 - simd_smoothstep(12.13, 14.93, time))
            return ChapterDrape(shelter: 0.81 - 0.39 * pressure, reach: 0.61 * collect, still: reduced,
                                eyelids: eyes, awakening: reduced ? 0 : pressure)
        }
    }

    static let finalMark = SIMD3<Float>(-1.47, 1.17, -24.93)

    /// The left grille is 18.917 metres from the middle. Wait behind
    /// the bars, accelerate, then brake for the last half step.
    static func finalBout(at time: Float, standing: LocomotionAnimator) -> Self {
        // Seventeen complete cycles keep both feet behind the grille
        // at rest and stay within the measured playback rate throughout.
        let walk = Crossing(time, start: 1.125, duration: 13.25, ramp: 0.507, cycles: 17)
        let position = finalMark + SIMD3<Float>(walk.distance - walk.length, 0, 0)
        let glance = min(1, max(0, (time-16.51)/1.26))
        let facing: Float = .pi / 2
        let traveller = standing.stagedPose(at: position, facing: facing, distance: walk.distance,
                                           pace: walk.speed, travelWeight: walk.step)
        let eye = position + SIMD3<Float>(0, 1.58, 0)
        let target = SIMD3<Float>(1.77, 2.847 - 2.19*glance, -25.246)
        let gaze = GazeSolver.solve(eye: eye, facing: facing, target: target)
        return Self(traveller: traveller, ground: position.y, gaze: gaze ?? .ahead, motion: nil)
    }

    static func storm(at time: Float, standing: LocomotionAnimator) -> Self {
        func smooth(_ a: Float, _ b: Float) -> Float {
            let u = max(0, min(1, (time-a)/(b-a)))
            return u*u*(3-2*u)
        }
        let prepare = smooth(4.72, 5.71)
        let rise = smooth(5.87, 7.47)
        let cross = smooth(6.18, 7.84)
        let settle = smooth(7.71, 8.81)
        let level: Float = 4.948
        let facing = -0.71 - 0.87*prepare + 1.36*rise - 0.43*settle
        let position = SIMD3<Float>(4.99 - 4.71*cross,
                                    level + 5.34*rise - 0.37*settle,
                                    -12.43 - 10.84*cross)
        let traveller = standing.pose(at: position, facing: facing)
        let attack = time - 6.94
        // The book describes the emergence from the storm. The existing
        // sword rig supplies the visual movement, without a combat award.
        let moment: SwordMoment?
        if (0...(Float(SwordForm.breakingWaves.beats.end) / 30)).contains(attack) {
            moment = SwordMoment(form: .breakingWaves, seconds: attack, origin: position,
                                 target: [-5.14, 6.07, -31.63], heading: facing)
        } else {
            moment = nil
        }
        return Self(traveller: traveller, ground: level+1.032*cross, gaze: .ahead, motion: moment)
    }
}

extension WorldStage {
    private var performanceTime: Float {
        max(0, performance.phase(reduceMotion: settings.reduceMotion)?.originAndAge.w ?? 0)
    }

    var character: ChapterCharacter? { character(at: performanceTime) }

    private func character(at performanceTime: Float) -> ChapterCharacter? {
        switch route.id {
        case .dragonLake:
            return ChapterCharacter.Lakeside(at: performanceTime).character(standing: standing)
        case .soulVisit:
            return ChapterCharacter.Visit(at: performanceTime).character(standing: standing)
        case .council:
            return ChapterCharacter.Awakening(at: performanceTime).character(standing: standing)
        case .arenaFinal:
            return .finalBout(at: performanceTime, standing: standing)
        case .ascensionDesk:
            // Only the mirror's portrait pass sees this face. Its pose has
            // no checkpoint, world shadow or ownership of the walk camera.
            let age = performanceTime
            let turn = min(1, max(0, (age-4.13)/2.14))
            let face = standing.pose(at: [0, 6.11, 0], facing: -0.19 + 0.267*turn*turn*(3-2*turn))
            return ChapterCharacter(traveller: face, ground: face.position.y, gaze: .ahead, motion: nil)
        case .gateMirror:
            return .examiningRing(at: settings.reduceMotion ? 6.25 : (performance.age ?? 0), standing: standing)
        case .rainStag:
            let pose = standing.pose(at: RainStag.origin, facing: RainStag.heading)
            return ChapterCharacter(traveller: pose, ground: RainStag.origin.y,
                                    gaze: .ahead, motion: RainStag.stroke(at: performanceTime))
        case .gale:
            return .storm(at: settings.reduceMotion ? 8.8 : (performance.age ?? 0), standing: standing)
        default:
            guard !route.id.isObserver else { return nil }
            return ChapterCharacter(traveller: shown.traveller, ground: shown.traveller.position.y,
                                    gaze: shown.gaze, motion: nil)
        }
    }

    var drape: ChapterDrape { drape(at: performanceTime) }

    private func drape(at performanceTime: Float) -> ChapterDrape {
        func ease(_ a: Float, _ b: Float, _ value: Float) -> Float {
            let u = max(0, min(1, (value-a)/(b-a)))
            return u*u*(3-2*u)
        }
        switch route.id {
        case .baitPlan:
            let question = RescueQuestion(at: performanceTime)
            return ChapterDrape(shelter: 0.47, reach: 0, still: settings.reduceMotion,
                                eyelids: question.lids, stageWeights: question.weights)
        case .needleLight:
            let focus = NeedleExpression(at: performanceTime)
            return ChapterDrape(shelter: 0.81, reach: 0, still: settings.reduceMotion, eyelids: focus.lids,
                                stageWeights: focus.weights, lipPress: focus.press, stillAir: 0.83)
        case .greyOmen:
            let reply = DeckResponse(at: performanceTime)
            return ChapterDrape(shelter: 0.17, reach: 0, still: settings.reduceMotion, eyelids: reply.lids,
                                stageWeights: reply.weights, lipPress: reply.press, irisTravel: reply.look)
        case .swordPraise:
            let question = PraiseExpression(at: performanceTime)
            return ChapterDrape(shelter: 0.43, reach: 0, still: settings.reduceMotion, eyelids: question.lids,
                                stageWeights: question.weights, lipPress: question.press,
                                irisTravel: question.irisTravel, stillAir: 0.23)
        case .stitchedTurtle:
            let answer = EmbroideryExpression(at: performanceTime)
            return ChapterDrape(shelter: 0.79, reach: 0, still: settings.reduceMotion, eyelids: answer.lids,
                                stageWeights: answer.weights, lipPress: answer.press, blush: answer.blush,
                                irisTravel: answer.irisTravel, stillAir: 0.61)
        case .heldAnswer:
            let answer = ApologyExpression(at: performanceTime)
            return ChapterDrape(shelter: 0.71, reach: 0, still: settings.reduceMotion,
                                eyelids: answer.lids, stageWeights: answer.weights)
        case .crystalCrossing:
            return ChapterDrape(shelter: 0, reach: 0, still: settings.reduceMotion, eyelids: 1, stillAir: 0.94)
        case .spiritSight:
            let face = WarningExpression(at: performanceTime)
            return ChapterDrape(shelter: 0.63, reach: 0, still: settings.reduceMotion,
                                eyelids: face.lids, stageWeights: face.weights)
        case .silentPeak:
            let time = performanceTime
            func blink(_ start: Float, _ span: Float) -> Float {
                ease(start, start + 0.076, time) * (1 - ease(start + 0.086, start + span, time))
            }
            let squint = ease(0.73, 1.413, time) * (1 - ease(3.83, 4.917, time))
            let flutter = max(blink(0.391, 0.219), blink(1.371, 0.301), blink(1.837, 0.239))
            let look = max(blink(4.671, 0.241), blink(7.37, 0.21), blink(8.913, 0.183))
            return ChapterDrape(shelter: 0.72, reach: 0, still: settings.reduceMotion,
                                eyelids: max(0.19 * squint, flutter, look, blink(14.183, 0.247)),
                                stillAir: ChapterDrape.calm(at: time))
        case .arrayEdge:
            let towardsGrip = ease(0.317, 1.39, performanceTime) * (1 - ease(4.113, 5.217, performanceTime))
            let blink = ease(3.711, 3.794, performanceTime) * (1 - ease(3.794, 3.947, performanceTime))
            let downcast = performanceTime > 5.217 ? nil : max(0.176 * towardsGrip, blink)
            return ChapterDrape(shelter: 0, reach: 0, still: settings.reduceMotion, eyelids: downcast)
        case .quietReply:
            func blink(_ middle: Float, width: Float) -> Float {
                let offset = performanceTime - middle
                return ease(-width, 0, offset) * (1 - ease(0, 1.49*width, offset))
            }
            let eyesDown = ease(0.97, 1.79, performanceTime) * (1 - ease(3.161, 3.973, performanceTime))
            let shut = max(blink(0.811, width: 0.08), blink(1.781, width: 0.073),
                           blink(4.291, width: 0.061), blink(6.897, width: 0.091), blink(8.547, width: 0.078))
            let warmth = 0.38 * ease(0.937, 2.513, performanceTime) + 0.62 * ease(3.976, 5.793, performanceTime)
            return ChapterDrape(shelter: 0.79, reach: 0, still: settings.reduceMotion,
                                eyelids: max(0.38 * eyesDown, shut),
                                blush: warmth * (1 - 0.67 * ease(7.471, 10, performanceTime)))
        case .dragonLake:
            return ChapterCharacter.Lakeside(at: performanceTime).drape(reduced: settings.reduceMotion)
        case .soulVisit:
            return ChapterCharacter.Visit(at: performanceTime).drape(reduced: settings.reduceMotion)
        case .council:
            return ChapterCharacter.Awakening(at: performanceTime).drape(reduced: settings.reduceMotion)
        case .soulRoom, .ascensionDesk: return ChapterDrape(shelter: 1, reach: 0, still: settings.reduceMotion)
        case .gateMirror:
            let age = settings.reduceMotion ? 6.25 : (performance.age ?? 0)
            let reach = ease(0.19, 1.67, age) * (1 - 0.83*ease(3.38, 5.96, age))
            return ChapterDrape(shelter: 1, reach: reach, still: settings.reduceMotion)
        case .tianquan: return ChapterDrape(shelter: 0.87, reach: 0, still: settings.reduceMotion)
        case .arenaFinal:
            let time = performanceTime
            let strike = ease(14.813, 15.337, time) * (1 - ease(15.683, 16.871, time))
            return ChapterDrape(shelter: 0.79, reach: 0, still: settings.reduceMotion, strike: strike)
        case .hunterHouse:
            // Settle over the last steps up to the threshold, in either direction.
            let cover = ease(-7.1, -2.06, -shown.traveller.position.z)
            return ChapterDrape(shelter: cover, reach: 0, still: settings.reduceMotion)
        default: return .openAir
        }
    }

    @MainActor
    func prepareCharacter(in state: RenderState, scene: CangyunRuntimeScene, time: Double, seconds: Float,
                          playback: ChapterPerformance? = nil) -> WorldFrame.Figure {
        // A replay has its own performance clock. Sample the body, clothing
        // and gaze from it without advancing the visitor's checkpoint.
        let clock = playback ?? performance
        let phase = clock.phase(reduceMotion: settings.reduceMotion)
        let performanceTime = max(0, phase?.originAndAge.w ?? 0)
        var costume = drape(at: performanceTime)
        let character: ChapterCharacter
        if let take = scene.daylight.motion?.heroine {
            costume.take = take.sample(at: performanceTime)
            if route.id.armature == .recovery {
                character = .leavingGate(take, at: performanceTime, standing: standing)
            } else {
                let onPath = take.position(for: costume.take)
                character = ChapterCharacter(traveller: standing.pose(at: onPath, facing: take.facing),
                                             ground: onPath.y, gaze: .ahead, motion: nil)
            }
        } else if let active = self.character(at: performanceTime) {
            character = active
        } else {
            return WorldFrame.Figure(traveller: shown.traveller)
        }
        let poseTime = route.id.usesChapterPose ? Double(performanceTime) : time
        state.update3DCharacter(time: poseTime, seconds: seconds, traveller: character.traveller,
                                gaze: character.gaze, swords: character.motion.map { [$0] } ?? [], drape: costume)
        return character.figure
    }
}
