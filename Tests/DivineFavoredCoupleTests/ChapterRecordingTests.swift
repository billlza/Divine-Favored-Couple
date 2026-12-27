import AVFoundation
import CoreImage
import XCTest

final class ChapterRecordingTests: XCTestCase {
    private let size = CGSize(width: 192, height: 120)

    private func workspace() throws -> URL {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false)
        addTeardownBlock { try FileManager.default.removeItem(at: dir) }
        return dir.appendingPathComponent("scene")
    }

    func testSequenceRejectsMissingOrSurplusFramesAndUnknownFormat() throws {
        let root = try workspace()
        XCTAssertThrowsError(try ChapterRecording(output: root, count: 1, format: "mjpeg"))
        let capture = try ChapterRecording(output: root, count: 2, format: "jpeg")
        let image = CIImage(color: .red).cropped(to: CGRect(origin: .zero, size: size))
        let context = CIContext()
        let srgb = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        try capture.append(image, context: context, color: srgb)
        XCTAssertThrowsError(try capture.finish()) { error in
            XCTAssertEqual(error as? ChapterRecording.Failure, .frameCount(expected: 2, written: 1))
        }
        try capture.append(image, context: context, color: srgb)
        XCTAssertThrowsError(try capture.append(image, context: context, color: srgb))
        try capture.finish()
        XCTAssertThrowsError(try capture.finish())
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: root.path).sorted(), ["0000.jpg", "0001.jpg"])
    }

    func testMoviePublishesOnceAt24FPS() async throws {
        let root = try workspace()
        let output = root.appendingPathExtension("mp4")
        guard #available(macOS 26, *) else {
            XCTAssertThrowsError(try ChapterRecording(output: root, count: 1, size: size, format: "h264")) { error in
                XCTAssertEqual(error as? ChapterRecording.Failure, .movieNeedsMacOS26)
            }
            XCTAssertFalse(FileManager.default.fileExists(atPath: output.path))
            return
        }
        let context = CIContext()
        let color = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let clip = try ChapterRecording(output: root, count: 12, size: size, format: "h264")
        XCTAssertThrowsError(try clip.append(CIImage(color: .green), context: context, color: color))
        for i in 0..<12 {
            let image = CIImage(color: i < 6 ? .red : .blue).cropped(to: CGRect(origin: .zero, size: size))
            try clip.append(image, context: context, color: color)
        }
        XCTAssertFalse(FileManager.default.fileExists(atPath: output.path))
        try clip.finish()
        let asset = AVURLAsset(url: output)
        let tracks = try await asset.loadTracks(withMediaType: .video)
        let track = try XCTUnwrap(tracks.first)
        let rate = try await track.load(.nominalFrameRate)
        let duration = try await asset.load(.duration)
        XCTAssertEqual(rate, 24, accuracy: 0.01)
        XCTAssertEqual(duration.seconds, 0.5, accuracy: 0.001)
        let generator = AVAssetImageGenerator(asset: asset)
        generator.requestedTimeToleranceBefore = .zero
        generator.requestedTimeToleranceAfter = .zero
        for index in [0, 5, 6, 11] {
            let time = CMTime(value: Int64(index), timescale: 24)
            let (frame, actual) = try await generator.image(at: time)
            XCTAssertEqual(actual, time)
            XCTAssertEqual(CGSize(width: frame.width, height: frame.height), size)
            var sample = [UInt8](repeating: 0, count: 4)
            context.render(CIImage(cgImage: frame), toBitmap: &sample, rowBytes: 4,
                           bounds: CGRect(x: 70, y: 60, width: 1, height: 1), format: .RGBA8, colorSpace: color)
            XCTAssertGreaterThan(sample[index < 6 ? 0 : 2], 220)
            XCTAssertLessThan(sample[index < 6 ? 2 : 0], 30)
        }
        XCTAssertThrowsError(try ChapterRecording(output: root, count: 12, size: size, format: "h264")) { error in
            XCTAssertEqual(error as? ChapterRecording.Failure, .outputExists(output))
        }
    }
}
