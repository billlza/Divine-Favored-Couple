import GameKernel
import simd

extension CangyunWalkRoute.ID {
    /// A first-person witness can still see Qingran in the scene.
    var hasIndependentHeroine: Bool { self == .gale }
    var needsHeroine: Bool { !isObserver || hasIndependentHeroine }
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
    var character: ChapterCharacter? {
        switch route.id {
        case .gale:
            return .storm(at: settings.reduceMotion ? 8.8 : (performance.age ?? 0), standing: standing)
        default:
            guard !route.id.isObserver else { return nil }
            return ChapterCharacter(traveller: shown.traveller, ground: shown.traveller.position.y,
                                    gaze: shown.gaze, motion: nil)
        }
    }

    @MainActor
    func prepareCharacter(in state: RenderState, time: Double, seconds: Float) -> WorldFrame.Figure {
        guard let character else { return WorldFrame.Figure(traveller: shown.traveller) }
        state.update3DCharacter(time: time, seconds: seconds, traveller: character.traveller,
                                gaze: character.gaze, swords: character.motion.map { [$0] } ?? [])
        return character.figure
    }
}
