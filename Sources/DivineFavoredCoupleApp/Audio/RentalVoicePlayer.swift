import AVFoundation

@MainActor final class RentalVoicePlayer {
    enum PlaybackError: Error { case invalidRecording }
    private let engine = AVAudioEngine()
    private let source = AVAudioPlayerNode()
    private let roomBus = AVAudioMixerNode()
    private let filter = AVAudioUnitEQ(numberOfBands: 2)
    private var generation = 0
    private var envelope: [Float] = []
    private var performing: DialogueLine.Voice?
    private(set) var lineInFlight = false

    init() {
        engine.attach(source)
        engine.attach(filter)
        engine.attach(roomBus)
    }

    func play(_ url: URL, voice: DialogueLine.Voice, inRoom: Bool, volume: Float) throws {
        let file = try AVAudioFile(forReading: url, commonFormat: .pcmFormatFloat32, interleaved: false)
        let format = file.processingFormat
        guard format.channelCount == 1, format.sampleRate > 0, file.length > 0,
              file.length <= Int64(format.sampleRate * 30),
              let pcm = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(file.length)) else {
            throw PlaybackError.invalidRecording
        }
        try file.read(into: pcm)
        guard pcm.frameLength == pcm.frameCapacity, let channel = pcm.floatChannelData?[0] else {
            throw PlaybackError.invalidRecording
        }
        engine.connect(source, to: filter, format: format)
        engine.connect(filter, to: roomBus, format: format)
        engine.connect(roomBus, to: engine.mainMixerNode, format: nil)
        let limits: (Float, Float, Float) = switch (inRoom, voice) {
        case (true, .television): (290, 2950, -0.63)
        case (true, .li): (185, 6500, 0.09)
        default: (63, 11500, 0)
        }
        for (index, frequency) in [limits.0, limits.1].enumerated() {
            let band = filter.bands[index]
            band.filterType = index == 0 ? .highPass : .lowPass
            band.frequency = frequency
            band.bypass = false
        }
        roomBus.pan = limits.2
        source.volume = volume * (voice == .television ? 0.74 : 0.95)
        let samples = UnsafeBufferPointer(start: channel, count: Int(pcm.frameLength))
        let hop = max(1, Int(format.sampleRate / 30))
        envelope = stride(from: 0, to: samples.count, by: hop).map { offset in
            let slice = samples[offset..<min(samples.count, offset + hop)]
            return min(1, sqrt(slice.reduce(0) { $0 + $1 * $1 } / Float(slice.count)) * 6)
        }
        performing = voice
        try engine.start()
        let token = generation
        source.scheduleBuffer(pcm, completionCallbackType: .dataPlayedBack) { [weak self] _ in
            Task { @MainActor in
                if self?.generation == token { self?.lineInFlight = false }
            }
        }
        lineInFlight = true
        source.play()
    }

    var articulation: Double {
        guard performing == .li, lineInFlight, source.isPlaying, let render = source.lastRenderTime,
              let time = source.playerTime(forNodeTime: render), time.sampleRate > 0 else { return 0 }
        let index = Int(Double(time.sampleTime) / time.sampleRate * 30)
        return envelope.indices.contains(index) ? Double(envelope[index]) : 0
    }

    func stop() {
        generation &+= 1
        source.stop()
        engine.stop()
        performing = nil
        lineInFlight = false
        envelope.removeAll(keepingCapacity: true)
    }
}
