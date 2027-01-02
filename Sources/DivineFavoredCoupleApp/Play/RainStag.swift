import GameKernel
import simd

/// The visitor, the travelling camera and the sword keep independent
/// clocks. Only the chapter clock is used here, including on a seek.
enum RainStag {
    static let impact = 636
    static let last = 840
    static let rate: Float = 24
    static let form = SwordForm.whiteStag
    static let origin = SIMD3<Float>(3.971, 5.243, 41.313)
    static let target = SIMD3<Float>(3.971, 5.243, 47.731)
    static let heading = Float.pi
    static let visitors = [
        ("Li Buyi", 90, 1), ("Kunlun West", 96, -1),
        ("Kunlun East", 103, 1), ("Kunlun Rear", 111, -1)
    ]

    private static let strike = Float(impact) / rate
    private static let lead = Float(form.impactFrame) / 30
    static let contacts: [ChapterPerformance.Contact] = {
        let touchdown = visitors.map { ChapterPerformance.Contact($0.1, .landing) }
        return touchdown + [.init(Int(ceil((strike - lead) * rate)), .whiteStag)]
    }()

    /// The 30 Hz source animation meets the 24 Hz camera on the leading
    /// hoof. This is a story performance and never dispatches an attack.
    static func stroke(at time: Float) -> SwordMoment? {
        let age = time - strike
        let seconds = age + lead
        guard (0...Float(form.beats.end) / 30).contains(seconds) else { return nil }
        return SwordMoment(form: form, seconds: seconds, origin: origin, target: target, heading: heading,
                           sinceContact: age >= 0 ? age : nil, curtain: target + [0, 1.05, -0.43])
    }

    static func fold(at frame: Int) -> SIMD2<Float> {
        let t = Float(frame)
        let landing = SwordMoment.ease(88, 97, t) * (1 - SwordMoment.ease(99, 117, t))
        let settle = SwordMoment.ease(645, 656, t)
        let launch = SwordMoment.ease(633, 644, t) * (1 - settle)
        return [landing + launch, settle]
    }

    static func pitch(at frame: Int) -> Float {
        let tick = Float(frame - impact)
        let bounce = simd_clamp((tick - 22) / 7, 0, 1)
        return 1.377 * SwordMoment.ease(0, 22, tick) + 0.071 * sin(.pi * bounce)
    }
}
