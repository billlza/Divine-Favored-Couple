import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

// Reading and writing for the likeness tools, compiled into each of them (build.sh). A tool stops at the first input it
// cannot use, with the reason on the error stream and exit status 1 (2 for a wrong command line), rather than drawing or
// measuring from it: a comparison sheet made from a wrong input looks just like a real one.

/// Stops the tool with `reason` on the error stream and exit status 1.
func fail(_ reason: String) -> Never {
    let tool = URL(fileURLWithPath: CommandLine.arguments[0]).lastPathComponent
    fputs("\(tool): \(reason)\n", stderr)
    exit(1)
}

/// Stops the tool with its usage line on the error stream and exit status 2.
func usage(_ line: String) -> Never {
    fputs("Usage: \(line)\n", stderr)
    exit(2)
}

/// The first image stored at `path`, at its own pixel size, stored upright.
///
/// ImageIO decodes what it can of a damaged file without saying so (a PNG cut short reads with its missing rows blank),
/// so the gate scripts check that every input decodes completely before they run these tools.
func loadImage(_ path: String) -> CGImage {
    var isFolder: ObjCBool = false
    guard FileManager.default.fileExists(atPath: path, isDirectory: &isFolder) else { fail("\(path) does not exist") }
    guard !isFolder.boolValue else { fail("\(path) is a folder, not an image") }
    guard FileManager.default.isReadableFile(atPath: path) else { fail("\(path) cannot be read") }
    guard let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil), CGImageSourceGetCount(source) > 0,
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        fail("\(path) is not an image that can be decoded")
    }
    // Landmarks are pixels of the image as stored; one stored turned would be measured on its side.
    let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any]
    if let orientation = properties?[kCGImagePropertyOrientation] as? Int, orientation != 1 {
        fail("\(path) is stored turned (orientation \(orientation)); save it upright first")
    }
    return image
}

/// Writes `image` to `path` as a PNG.
func writePNG(_ image: CGImage, _ path: String) {
    guard let destination = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, UTType.png.identifier as CFString, 1, nil) else {
        fail("cannot write \(path)")
    }
    CGImageDestinationAddImage(destination, image, nil)
    guard CGImageDestinationFinalize(destination) else { fail("cannot finish writing \(path)") }
}

/// An empty 8-bit RGBA canvas of the given size in pixels. CoreGraphics draws on it with y up.
func canvas(width: Int, height: Int) -> CGContext {
    guard width > 0, height > 0,
          let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: 0,
                                  space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else {
        fail("cannot make a \(width) x \(height) canvas")
    }
    return context
}

/// What has been drawn on `context`, as an image.
func picture(_ context: CGContext) -> CGImage {
    guard let image = context.makeImage() else { fail("cannot take the picture off a \(context.width) x \(context.height) canvas") }
    return image
}

/// The part of `image` (read from `path`) inside `window`, given in its pixels with y down, and the rectangle it covers.
///
/// CGImage.cropping(to:) widens a window to whole pixels and clips it to the image. The rectangle returned is the one it
/// used, so that whatever is drawn over the crop is placed by the crop's actual origin.
func crop(_ image: CGImage, to window: CGRect, _ path: String) -> (CGImage, CGRect) {
    let used = window.integral.intersection(CGRect(x: 0, y: 0, width: image.width, height: image.height))
    guard !used.isNull, used.width >= 1, used.height >= 1, let part = image.cropping(to: used),
          part.width == Int(used.width), part.height == Int(used.height) else {
        fail("cannot crop \(path) to \(window): the face does not lie within the image")
    }
    return (part, used)
}

/// The one face of a landmark report written by measure_landmarks: the size of the image it was measured on and its
/// named point lists, in that image's pixels with y down.
struct Landmarks {
    let path: String
    let width: Int
    let height: Int
    let regions: [String: [CGPoint]]
}

/// The part of a landmark report that the tools read.
private struct StoredReport: Decodable {
    struct Face: Decodable { let points: [String: [[Double]]] }
    let width: Int
    let height: Int
    let faces: [Face]
}

/// The landmark report at `path`, which must hold exactly one face, every point of it two numbers.
func loadLandmarks(_ path: String) -> Landmarks {
    let data: Data
    do {
        data = try Data(contentsOf: URL(fileURLWithPath: path))
    } catch {
        fail("cannot read \(path): \(error.localizedDescription)")
    }
    let report: StoredReport
    do {
        report = try JSONDecoder().decode(StoredReport.self, from: data)
    } catch {
        fail("\(path) is not a landmark report of measure_landmarks: \(account(of: error))")
    }
    guard report.faces.count == 1 else { fail("\(path) has \(report.faces.count) faces, not one") }
    var regions: [String: [CGPoint]] = [:]
    for (name, points) in report.faces[0].points {
        regions[name] = points.map { point in
            guard point.count == 2 else { fail("\(path): a point of \(name) has \(point.count) coordinates, not two") }
            return CGPoint(x: point[0], y: point[1])
        }
    }
    return Landmarks(path: path, width: report.width, height: report.height, regions: regions)
}

/// A decoding error's own account of what is wrong and where.
private func account(of error: Error) -> String {
    guard let error = error as? DecodingError else { return error.localizedDescription }
    switch error {
    case .dataCorrupted(let context), .keyNotFound(_, let context), .typeMismatch(_, let context), .valueNotFound(_, let context):
        let place = context.codingPath.map { $0.intValue.map(String.init) ?? $0.stringValue }.joined(separator: ".")
        return place.isEmpty ? context.debugDescription : "at \(place): \(context.debugDescription)"
    @unknown default:
        return "\(error)"
    }
}

/// Fewest pixels between the pupils that a face is measured by. Every length is given in inter-pupil distances, and below
/// this a pixel of detector error is more than five per cent of that unit. landmark_report.py refuses the same.
let minimumPupilDistance: CGFloat = 20

/// The two pupils of a face, the one further left in the image first, in its pixels with y down.
struct Pupils {
    let left: CGPoint
    let right: CGPoint
    var distance: CGFloat { hypot(right.x - left.x, right.y - left.y) }
    /// Halfway along the line between the pupils, as landmark_report.py finds it.
    var centre: CGPoint { CGPoint(x: left.x + (right.x - left.x) / 2, y: left.y + (right.y - left.y) / 2) }
    /// Angle of the line from the left pupil to the right one, in radians, positive when the right one is lower.
    var roll: CGFloat { atan2(right.y - left.y, right.x - left.x) }

    /// What the comparison sheets show of `image` round this face: a square from 1.6 pupil distances above the pupils to
    /// 2.4 below them, cut short where it would leave the image. In the image's pixels with y down.
    func faceWindow(in image: CGImage) -> CGRect {
        let top = max(0, centre.y - 1.6 * distance), bottom = min(CGFloat(image.height), centre.y + 2.4 * distance)
        let side = bottom - top
        let x = max(0, centre.x - side / 2)
        return CGRect(x: x, y: top, width: min(side, CGFloat(image.width) - x), height: side)
    }

    /// What the eye sheets show round these pupils: from 0.6 pupil distances above them to 0.4 below, and 1.1 to either side
    /// of the point halfway between them, the brows and the outer corners of the eyes included. In pixels with y down; crop
    /// cuts it short where it would leave an image.
    var eyeWindow: CGRect {
        CGRect(x: centre.x - 1.1 * distance, y: centre.y - 0.6 * distance, width: 2.2 * distance, height: distance)
    }

    /// The similarity (a turn, one scale and a shift, never a mirror image) that carries the pupils `other` onto these, in
    /// pixels with y down. Its turn is positive clockwise as the picture is seen.
    func similarity(from other: Pupils) -> CGAffineTransform {
        let scale = distance / other.distance
        return CGAffineTransform(translationX: centre.x, y: centre.y).rotated(by: roll - other.roll)
            .scaledBy(x: scale, y: scale).translatedBy(x: -other.centre.x, y: -other.centre.y)
    }
}

extension Landmarks {
    /// Stops unless these landmarks were measured on an image of `image`'s size: their points are that image's pixels.
    func requireMeasured(on image: CGImage, at imagePath: String) {
        guard width == image.width, height == image.height else {
            fail("\(path) was measured on a \(width) x \(height) image, but \(imagePath) is \(image.width) x \(image.height)")
        }
    }

    /// The pupils, which must be at least `minimumPupilDistance` apart.
    func pupils() -> Pupils {
        guard let a = regions["leftPupil"]?.first, let b = regions["rightPupil"]?.first else { fail("\(path) has no pupils") }
        // On a tie the left pupil's point stays first, as in landmark_report.py.
        let pupils = a.x <= b.x ? Pupils(left: a, right: b) : Pupils(left: b, right: a)
        guard pupils.distance.isFinite, pupils.distance >= minimumPupilDistance else {
            let apart = String(format: "%.1f", pupils.distance), needed = String(format: "%.0f", minimumPupilDistance)
            fail("\(path): the pupils are \(apart) pixels apart; at least \(needed) are needed to measure by them")
        }
        return pupils
    }
}
