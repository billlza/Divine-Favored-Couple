import Foundation

/// Jaw motion for a recorded line. Keep the original samples and the player's clock intact.
/// A short symmetric window lets the lips anticipate the vowel without delaying the recording.
struct DialogueEnvelope {
    enum InvalidInput: Error { case empty, sampleRate, sample(Int) }

    private let interval: TimeInterval
    private let duration: TimeInterval
    private let levels: [Double]

    init(samples: UnsafeBufferPointer<Float>, sampleRate: Double) throws {
        guard !samples.isEmpty else { throw InvalidInput.empty }
        guard sampleRate.isFinite, sampleRate > 0 else { throw InvalidInput.sampleRate }

        let hop = max(1, Int(min(Double(samples.count), sampleRate * 0.010).rounded()))
        interval = Double(hop) / sampleRate
        duration = Double(samples.count) / sampleRate
        guard duration.isFinite, interval.isFinite else { throw InvalidInput.sampleRate }
        // High-frequency breath and consonants should move the jaw less than
        // voiced sounds at the same level. This filter is only used for motion.
        let gain = -expm1(-2 * Double.pi * 1_850 / sampleRate)
        var filtered = 0.0
        var raw = [Double]()
        raw.reserveCapacity((samples.count - 1) / hop + 1)
        for start in stride(from: 0, to: samples.count, by: hop) {
            let end = min(start + hop, samples.count)
            var sum = 0.0, squares = 0.0
            for i in start..<end {
                guard samples[i].isFinite else { throw InvalidInput.sample(i) }
                filtered += gain * (Double(samples[i]) - filtered)
                sum += filtered
                squares += filtered * filtered
            }
            let count = Double(end - start)
            let mean = sum / count
            let energy = sqrt(max(0, squares / count - mean * mean))
            // Soft response fitted to the existing dialogue. Leave headroom for
            // the portrait's 1.5 gain even at the loudest syllable.
            let level = max(0, energy - 0.004)
            raw.append(0.64 * level / hypot(level, 0.146))
        }
        levels = Self.smooth(raw, interval: interval)
    }

    private static func smooth(_ raw: [Double], interval: Double) -> [Double] {
        let halfWidth = 0.060
        let radius = Int(min(Double(raw.count), halfWidth / interval))
        let kernel = (-radius...radius).map { 0.5 + 0.5 * cos(Double.pi * Double($0) * interval / halfWidth) }
        let weight = kernel.reduce(0, +)
        return raw.indices.map { centre in
            var value = 0.0
            for k in -radius...radius where raw.indices.contains(centre + k) {
                value += raw[centre + k] * kernel[k + radius]
            }
            return value / weight
        }
    }

    func level(at time: TimeInterval) -> Double {
        guard time >= 0, time < duration else { return 0 }
        // Each sample represents the middle of its analysis interval. Twice
        // the display rate must not produce twice as many steps in the motion.
        let frame = min(max(0, time / interval - 0.5), Double(levels.count - 1))
        let i = Int(frame)
        let value = levels[i] + (frame - Double(i)) * (levels[min(i + 1, levels.count - 1)] - levels[i])
        let edge = min(1, min(time, duration - time) / 0.048)
        return value * edge * edge * (3 - 2 * edge)
    }
}
