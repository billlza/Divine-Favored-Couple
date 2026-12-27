import AVFoundation
import CoreImage
import Foundation

/// Receives the CIImage made from the *presented* Metal drawable. A labelled
/// still can be saved from that same submission. This never advances the scene.
final class ChapterRecording {
    enum Failure: Error, Equatable {
        case unknownFormat(String), movieNeedsMacOS26, invalidSize, encoderUnavailable
        case frameCount(expected: Int, written: Int), outputExists(URL), timedOut, unfinished, alreadyFinished
    }

    private let expected: Int
    private var written = 0
    private let encode: (CIImage, CIContext, CGColorSpace, Int) throws -> Void
    private let complete: () throws -> Void
    private let cancel: () -> Void
    private var published = false

    init(output: URL, count: Int, size: CGSize = CGSize(width: 1600, height: 1000),
         format: String = ProcessInfo.processInfo.environment["DFC_RECORD_FORMAT"] ?? "jpeg") throws {
        guard count > 0 else { throw Failure.frameCount(expected: count, written: 0) }
        expected = count
        switch format {
        case "jpeg":
            try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
            encode = { image, context, color, index in
                let file = output.appendingPathComponent(String(format: "%04d.jpg", index))
                let quality = CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String)
                try context.writeJPEGRepresentation(of: image, to: file, colorSpace: color, options: [quality: 0.96])
            }
            complete = {}
            cancel = {}
        case "h264":
            guard #available(macOS 26, *) else { throw Failure.movieNeedsMacOS26 }
            let film = try Movie(url: output.appendingPathExtension("mp4"), size: size)
            encode = film.write
            complete = { try film.finish(count: count) }
            cancel = film.cancel
        default:
            throw Failure.unknownFormat(format)
        }
    }

    func append(_ image: CIImage, context: CIContext, color: CGColorSpace) throws {
        guard written < expected else { throw Failure.frameCount(expected: expected, written: written + 1) }
        try encode(image, context, color, written)
        written += 1
    }

    func finish() throws {
        guard !published else { throw Failure.alreadyFinished }
        guard written == expected else { throw Failure.frameCount(expected: expected, written: written) }
        try complete()
        published = true
    }

    deinit {
        if !published { cancel() }
    }
}

@available(macOS 26, *)
private final class Movie {
    private typealias Failure = ChapterRecording.Failure
    private let destination, staging: URL
    private let writer: AVAssetWriter
    private let input: AVAssetWriterInput.PixelBufferReceiver
    private let size: CGSize

    init(url: URL, size: CGSize) throws {
        guard let width = Int(exactly: size.width), let height = Int(exactly: size.height),
              width > 0, height > 0, width.isMultiple(of: 2), height.isMultiple(of: 2) else {
            throw Failure.invalidSize
        }
        self.size = size
        destination = url
        let directory = url.deletingLastPathComponent()
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        guard !FileManager.default.fileExists(atPath: url.path) else { throw Failure.outputExists(url) }
        staging = directory.appendingPathComponent(".\(url.lastPathComponent).\(UUID().uuidString).partial.mp4")
        writer = try AVAssetWriter(outputURL: staging, fileType: .mp4)
        writer.shouldOptimizeForNetworkUse = true
        let settings: [String: Any] = [
            AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: width, AVVideoHeightKey: height,
            AVVideoColorPropertiesKey: [
                AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2,
                AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2,
                AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2
            ],
            AVVideoCompressionPropertiesKey: [
                AVVideoAverageBitRateKey: 22_000_000, AVVideoExpectedSourceFrameRateKey: 24,
                AVVideoMaxKeyFrameIntervalKey: 24, AVVideoAllowFrameReorderingKey: false
            ] as [String: Any]
        ]
        guard writer.canApply(outputSettings: settings, forMediaType: .video) else { throw Failure.encoderUnavailable }
        let video = AVAssetWriterInput(mediaType: .video, outputSettings: settings)
        guard writer.canAdd(video) else { throw Failure.encoderUnavailable }
        let attributes = CVPixelBufferCreationAttributes(pixelFormatType: .init(rawValue: kCVPixelFormatType_32BGRA),
            size: .init(width: width, height: height), compatibility: [.metalTexture])
        input = writer.inputPixelBufferReceiver(for: video, pixelBufferAttributes: attributes)
        try writer.start()
        writer.startSession(atSourceTime: .zero)
    }

    func write(_ image: CIImage, _ context: CIContext, _ color: CGColorSpace, _ index: Int) throws {
        guard image.extent == CGRect(origin: .zero, size: size) else { throw Failure.invalidSize }
        guard let pool = input.pixelBufferPool else { throw writer.error ?? Failure.encoderUnavailable }
        let frame = try pool.makeMutablePixelBuffer()
        frame.withUnsafeBuffer { context.render(image, to: $0, bounds: image.extent, colorSpace: color) }
        let immutable = CVReadOnlyPixelBuffer(frame)
        let timestamp = CMTime(value: Int64(index), timescale: 24)
        // An encoder may briefly be full. Retry this exact frame before
        // sampling the next pose. A stopped encoder must fail the capture.
        let deadline = ContinuousClock.now + .seconds(10)
        while try !input.appendImmediately(immutable, with: timestamp) {
            guard writer.status == .writing else { throw writer.error ?? Failure.unfinished }
            guard ContinuousClock.now < deadline else { throw Failure.timedOut }
            Thread.sleep(forTimeInterval: 0.002)
        }
    }

    func finish(count: Int) throws {
        writer.endSession(atSourceTime: CMTime(value: Int64(count), timescale: 24))
        input.finish()
        let done = DispatchSemaphore(value: 0)
        writer.finishWriting { done.signal() }
        guard done.wait(timeout: .now() + 30) == .success else { throw Failure.timedOut }
        guard writer.status == .completed else { throw writer.error ?? Failure.unfinished }
        try FileManager.default.moveItem(at: staging, to: destination)
    }

    func cancel() {
        if writer.status == .writing { writer.cancelWriting() }
        // On failure leave any partial movie clearly labelled for inspection.
        if FileManager.default.fileExists(atPath: staging.path) {
            print("Incomplete recording retained at \(staging.path)")
        }
    }
}
