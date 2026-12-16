import AVFoundation
import XCTest
@testable import DivineFavoredCoupleApp

final class DialogueEnvelopeTests: XCTestCase {
    private func envelope(_ values: [Float], rate: Double) throws -> DialogueEnvelope {
        try values.withUnsafeBufferPointer { try DialogueEnvelope(samples: $0, sampleRate: rate) }
    }

    func testSilenceInvalidSamplesAndPartialFinalWindow() throws {
        XCTAssertThrowsError(try envelope([], rate: 24_000))
        XCTAssertThrowsError(try envelope([0, .nan], rate: 24_000))
        XCTAssertThrowsError(try envelope([0, .infinity], rate: 24_000))
        for rate: Double in [0, -1, .nan, .infinity] {
            XCTAssertThrowsError(try envelope([0], rate: rate))
        }
        let silent = try envelope([Float](repeating: 0, count: 1_203), rate: 24_000)
        for i in 0...80 { XCTAssertEqual(silent.level(at: Double(i) / 1_000), 0) }
        let short = try envelope([0.3, -0.2, 0.1], rate: 24_000)
        XCTAssertTrue(short.level(at: 1.0 / 24_000).isFinite)
        XCTAssertEqual(short.level(at: 3.0 / 24_000), 0)
    }

    func testShortBreathIsQuieterThanAVoicedSoundAndReturnsToRest() throws {
        // Equal energy, alternating polarity every sample or every 24 samples.
        // Pulse trains stay in memory and are never sent to an audio device.
        func motion(_ halfPeriod: Int) throws -> DialogueEnvelope {
            let quiet = [Float](repeating: 0, count: 4_800)
            let signal: [Float] = (0..<4_800).map { ($0 / halfPeriod).isMultiple(of: 2) ? 0.18 : -0.18 }
            return try envelope(quiet + signal + quiet, rate: 24_000)
        }
        let hiss = try motion(1), voiced = try motion(24)
        XCTAssertGreaterThan(voiced.level(at: 0.3), 2 * hiss.level(at: 0.3))
        XCTAssertGreaterThan(voiced.level(at: 0.28), 0.4)
        for t in [-0.01, 0, 0.12, 0.49, 0.6, 0.7] { XCTAssertEqual(voiced.level(at: t), 0) }
        let a = voiced.level(at: 0.195), b = voiced.level(at: 0.205)
        XCTAssertGreaterThan(b, a)
        XCTAssertEqual(voiced.level(at: 0.200), (a + b) / 2, accuracy: 0.00001)
    }

    func testEveryRecordedLineLeavesHeadroomAndHasContinuousJawMotion() throws {
        let lines = DialogueLine.allCases.filter { $0.voice == .li }
        XCTAssertGreaterThanOrEqual(lines.count, 6)
        for line in lines {
            let url = try XCTUnwrap(AppResources.bundle.url(forResource: line.recording, withExtension: "wav"))
            let take = try AVAudioFile(forReading: url, commonFormat: .pcmFormatFloat32, interleaved: false)
            let frames = try XCTUnwrap(AVAudioFrameCount(exactly: take.length))
            let pcm = try XCTUnwrap(AVAudioPCMBuffer(pcmFormat: take.processingFormat, frameCapacity: frames))
            try take.read(into: pcm)
            XCTAssertEqual(pcm.frameLength, frames)
            let channel = try XCTUnwrap(pcm.floatChannelData?[0])
            let rate = take.processingFormat.sampleRate
            let samples = UnsafeBufferPointer(start: channel, count: Int(pcm.frameLength))
            let envelope = try DialogueEnvelope(samples: samples, sampleRate: rate)
            let end = Double(frames) / rate
            var previous = 0.0, peak = 0.0
            for step in 0...Int(ceil(end * 120)) {
                let opening = 1.5 * envelope.level(at: Double(step) / 120)
                XCTAssertGreaterThanOrEqual(opening, 0, line.rawValue)
                XCTAssertLessThan(abs(opening - previous), 0.15, line.rawValue)
                peak = max(peak, opening)
                previous = opening
            }
            XCTAssertEqual(previous, 0, line.rawValue)
            XCTAssertGreaterThan(peak, 0.65, line.rawValue)
            XCTAssertLessThan(peak, 0.96, line.rawValue)
        }
    }
}
