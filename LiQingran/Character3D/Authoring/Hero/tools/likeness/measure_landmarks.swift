// Face landmarks of one image by Apple Vision, written as the JSON report the other likeness tools read.
// Usage: measure_landmarks IMAGE OUTPUT_JSON
//
// Copied on 2026-11-20 from Docs/Art/Experiments/2026-09-30-likeness-rebuild/measure_reference.swift, the landmark tool of
// that experiment, whose sha256 was then d502ddaad94188b334fc0401ad2c96da09697f09fc347ab02606cde1b2310e4c. The experiment
// is frozen and stays as it is; the digest is kept here only to tell whether the original has since changed by accident.
// Changed from the original:
// - The image is read by likeness_io.swift, built in beside this file (build.sh), which stops with the reason when it is
//   missing, unreadable, not an image or stored turned, where the original said only that it could not be loaded.
// - A report is written only for exactly one face. No face, or several, stop the tool with the count and no report; the
//   original wrote the report in both cases, and on finding no face exited with status 4 just after printing that the
//   report was saved.
// - A Vision request that fails, or a report that cannot be written, stops the tool with the reason instead of trapping.
// - Failures exit with status 1 (2 for a wrong command line, as before); the usage line names this tool.
// - The code is in a main function, as a file compiled beside another needs.
// The report itself is unchanged: the same fields, points and wording.
import CoreGraphics
import Foundation
import Vision

struct LandmarkFace: Codable {
    var confidence: Float
    var boundingBoxPixels: [Double]
    var points: [String: [[Double]]]
}
struct Report: Codable {
    var input: String
    var width: Int
    var height: Int
    var detector: String
    var requestRevision: Int
    var faces: [LandmarkFace]
    var purpose: String
}

@main
enum MeasureLandmarks {
    static func main() {
        let arguments = CommandLine.arguments
        guard arguments.count == 3 else { usage("measure_landmarks IMAGE OUTPUT_JSON") }
        let cgImage = loadImage(arguments[1])
        let request = VNDetectFaceLandmarksRequest()
        do {
            try VNImageRequestHandler(cgImage: cgImage, options: [:]).perform([request])
        } catch {
            fail("Vision could not look for faces in \(arguments[1]): \(error.localizedDescription)")
        }
        let found = request.results ?? []
        guard found.count == 1 else { fail("\(arguments[1]) shows \(found.count) faces; a report is made only for exactly one") }
        let faces = found.map { face -> LandmarkFace in
            let box = face.boundingBox
            let landmarks = face.landmarks
            let regions: [(String, VNFaceLandmarkRegion2D?)] = [
                ("faceContour", landmarks?.faceContour),
                ("leftEye", landmarks?.leftEye), ("rightEye", landmarks?.rightEye),
                ("leftEyebrow", landmarks?.leftEyebrow), ("rightEyebrow", landmarks?.rightEyebrow),
                ("nose", landmarks?.nose), ("noseCrest", landmarks?.noseCrest),
                ("medianLine", landmarks?.medianLine),
                ("outerLips", landmarks?.outerLips), ("innerLips", landmarks?.innerLips),
                ("leftPupil", landmarks?.leftPupil), ("rightPupil", landmarks?.rightPupil)
            ]
            var points: [String: [[Double]]] = [:]
            for (name, region) in regions {
                guard let region else { continue }
                points[name] = region.normalizedPoints.map { point in
                    [Double(box.minX + point.x * box.width) * Double(cgImage.width),
                     (1 - Double(box.minY + point.y * box.height)) * Double(cgImage.height)]
                }
            }
            return LandmarkFace(confidence: face.confidence,
                boundingBoxPixels: [Double(box.minX) * Double(cgImage.width),
                                    (1 - Double(box.maxY)) * Double(cgImage.height),
                                    Double(box.width) * Double(cgImage.width),
                                    Double(box.height) * Double(cgImage.height)], points: points)
        }
        let result = Report(input: arguments[1], width: cgImage.width, height: cgImage.height,
            detector: "Apple Vision VNDetectFaceLandmarksRequest",
            requestRevision: request.revision, faces: faces,
            purpose: "Local candidate landmarks for visual checking; confidence is detection confidence, never identity similarity.")
        let encoder = JSONEncoder(); encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        do {
            try encoder.encode(result).write(to: URL(fileURLWithPath: arguments[2]), options: .atomic)
        } catch {
            fail("cannot write \(arguments[2]): \(error.localizedDescription)")
        }
        print("Detected \(faces.count) face(s); report saved")
    }
}
