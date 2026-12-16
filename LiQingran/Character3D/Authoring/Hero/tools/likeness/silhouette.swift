import CoreGraphics
import Foundation

// Width of the bald head's silhouette against the flat backdrop, in the frame of landmark_report.py (pupils level,
// inter-pupil distance 1, y down from between the pupils), at the heights given. For calibrating landmark widths;
// `landmark_report.py --levels` gives the heights it defines for the base of the nose, halfway to the mouth and the mouth.
// Usage: silhouette RENDER RENDER_JSON Y [Y...]
//
// At each height the walk goes out from the midline along the level line, in steps of 1/500 of the pupil distance, and
// the first step that lands on the backdrop's colour is that side's edge. The tool stops instead when the midline itself
// is on the backdrop, when a walk leaves the image, or when it finds no edge within two pupil distances: none of those
// is the outline of a head.
@main
enum Silhouette {
    static let step = 0.002
    static let steps = 1000                      // two pupil distances

    static func main() {
        let arguments = CommandLine.arguments
        guard arguments.count >= 4 else { usage("silhouette RENDER RENDER_JSON Y [Y...]") }
        let pixels = Pixels(loadImage(arguments[1]), arguments[1])
        let landmarks = loadLandmarks(arguments[2])
        landmarks.requireMeasured(on: pixels.image, at: arguments[1])
        let pupils = landmarks.pupils()
        let centre = (Double(pupils.centre.x), Double(pupils.centre.y))
        let ipd = Double(pupils.distance), angle = Double(pupils.roll)
        // The backdrop: the colour of the top-left corner.
        guard let backdrop = pixels.colour(2, 2) else { fail("\(arguments[1]) is too small to have a backdrop") }
        func isBackdrop(_ c: (Double, Double, Double)) -> Bool {
            abs(c.0 - backdrop.0) + abs(c.1 - backdrop.1) + abs(c.2 - backdrop.2) < 0.06
        }
        for text in arguments[3...] {
            guard let level = Double(text), level.isFinite else { fail("\(text) is not a height") }
            // Messages name the height as it was given, which a height far outside the face may need many digits for.
            let at = "y \(text)"
            // The pixel at u across the level line through (0, level) of the normalised frame.
            func pixel(_ u: Double) -> (Double, Double) {
                let x = centre.0 + ipd * (u * cos(angle) - level * sin(angle))
                let y = centre.1 + ipd * (u * sin(angle) + level * cos(angle))
                return (x.rounded(), y.rounded())
            }
            let (x0, y0) = pixel(0)
            guard let middle = pixels.colour(x0, y0) else { fail("at \(at) the midline lies outside \(arguments[1])") }
            guard !isBackdrop(middle) else { fail("at \(at) the midline is on the backdrop, not on the head") }
            var edges: [Double] = []
            for direction in [-1.0, 1.0] {
                var edge: Double?
                for i in 1...steps {
                    let u = direction * Double(i) * step
                    let (x, y) = pixel(u)
                    guard let c = pixels.colour(x, y) else { fail("at \(at) the head reaches the edge of \(arguments[1])") }
                    if isBackdrop(c) {
                        edge = u
                        break
                    }
                }
                guard let edge else { fail("at \(at) no edge lies within two pupil distances of the midline") }
                edges.append(edge)
            }
            print(String(format: "y %.3f: silhouette from %.3f to %.3f, width %.3f", level, edges[0], edges[1], edges[1] - edges[0]))
        }
    }
}

/// An image's pixels as 8-bit sRGB, row 0 at the top. Every pixel inside the image can be read.
struct Pixels {
    let image: CGImage
    private let bytes: [UInt8]

    init(_ image: CGImage, _ path: String) {
        let width = image.width, height = image.height
        var bytes = [UInt8](repeating: 0, count: width * height * 4)
        let drawn = bytes.withUnsafeMutableBytes { buffer -> Bool in
            guard let space = CGColorSpace(name: CGColorSpace.sRGB),
                  let context = CGContext(data: buffer.baseAddress, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4,
                                          space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return false }
            // Copied as they are, not laid over the empty buffer.
            context.setBlendMode(.copy)
            context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
            return true
        }
        guard drawn else { fail("cannot read the pixels of \(path)") }
        self.image = image
        self.bytes = bytes
    }

    /// The colour of the pixel in column `x` and row `y` from the top, each a whole number, with each channel from 0 to 1;
    /// nil outside the image. They are compared with the image's size before being made Ints, which a point far outside
    /// the image (a height of 1e300 pupil distances, say) is beyond.
    func colour(_ x: Double, _ y: Double) -> (Double, Double, Double)? {
        guard x >= 0, y >= 0, x < Double(image.width), y < Double(image.height) else { return nil }
        let i = (Int(y) * image.width + Int(x)) * 4
        return (Double(bytes[i]) / 255, Double(bytes[i + 1]) / 255, Double(bytes[i + 2]) / 255)
    }
}
