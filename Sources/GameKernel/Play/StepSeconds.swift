import Foundation

/// Time as the interaction and dialogue rules count it: whole fixed simulation steps of `dt` seconds.
enum StepSeconds {
    /// The longest step accepted. The game steps at 1/120 s; a longer gap is a stalled clock that has to be
    /// split into steps, or the 0.06 s and 0.10 s rules could not be kept.
    static let longest = 0.1

    /// Steps do not add up exactly in binary: thirty steps of 1/120 s come to just under 0.25 s.
    /// A span therefore counts as reached within a microsecond of its end, far less than any step.
    static let tolerance = 1e-6

    /// Whether `dt` can be a step: finite, positive and no longer than `longest`.
    static func accepts(_ dt: Double) -> Bool {
        dt.isFinite && dt > 0 && dt <= longest
    }

    static func reached(_ elapsed: Double, _ span: Double) -> Bool {
        elapsed >= span - tolerance
    }
}
