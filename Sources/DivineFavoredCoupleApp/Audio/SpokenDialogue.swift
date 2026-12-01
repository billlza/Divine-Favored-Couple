import AVFoundation
import os

/// One cast for the chapter and the road. Room acoustics are applied at playback.
@MainActor final class SpokenDialogue {
    private let player = RentalVoicePlayer()
    private let log = Logger(subsystem: "com.divinefavoredcouple.app", category: "Dialogue")
    var roomArticulation: Double { player.articulation }
    var roomLineInFlight: Bool { player.lineInFlight }
    var available: Bool { DialogueLine.allCases.allSatisfy { recording($0) != nil } }

    private func recording(_ line: DialogueLine) -> URL? {
        AppResources.bundle.url(forResource: line.recording, withExtension: "wav")
    }

    func play(_ line: DialogueLine, inRoom: Bool, volume: Float) {
        player.stop()
        guard let file = recording(line) else {
            log.error("Missing recorded dialogue: \(line.rawValue, privacy: .public)")
            return
        }
        do { try player.play(file, voice: line.voice, inRoom: inRoom, volume: volume) }
        catch {
            player.stop()
            log.error("Dialogue playback failed: \(line.rawValue, privacy: .public), \(error.localizedDescription, privacy: .public)")
        }
    }
    func stop() { player.stop() }
}
