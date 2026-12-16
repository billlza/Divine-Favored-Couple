import CoreGraphics
import Foundation

// Draws two landmark sets over a painting, the second carried onto the first by the similarity that puts its pupils
// on the painting's: green for the painting, pink for the render. For comparison sheets only.
// Usage: overlay_landmarks PAINTING PAINTING_JSON RENDER_JSON OUTPUT_PNG
@main
enum OverlayLandmarks {
    static func main() {
        let arguments = CommandLine.arguments
        guard arguments.count == 5 else { usage("overlay_landmarks PAINTING PAINTING_JSON RENDER_JSON OUTPUT_PNG") }
        let painting = loadImage(arguments[1])
        let target = loadLandmarks(arguments[2]), source = loadLandmarks(arguments[3])
        target.requireMeasured(on: painting, at: arguments[1])
        let a = target.pupils(), b = source.pupils()
        // Both sets are in pixels with y down; the similarity is found and applied there.
        let similarity = a.similarity(from: b)
        let carried = { (p: CGPoint) -> CGPoint in p.applying(similarity) }

        // The painting round the face (Pupils.faceWindow), shown 900 pixels tall.
        let (face, used) = crop(painting, to: a.faceWindow(in: painting), arguments[1])
        let height = 900, width = Int((used.width * 900 / used.height).rounded())
        let sx = CGFloat(width) / used.width, sy = CGFloat(height) / used.height
        let context = canvas(width: width, height: height)
        context.interpolationQuality = .high
        context.draw(face, in: CGRect(x: 0, y: 0, width: width, height: height))
        context.setFillColor(CGColor(gray: 0, alpha: 0.45))
        context.fill(CGRect(x: 0, y: 0, width: width, height: height))
        // From the painting's pixels (y down) to this canvas (y up), by the origin of the pixels actually cropped.
        let onCanvas = { (p: CGPoint) -> CGPoint in CGPoint(x: (p.x - used.minX) * sx, y: CGFloat(height) - (p.y - used.minY) * sy) }
        let closed: Set<String> = ["leftEye", "rightEye", "outerLips", "innerLips"]
        let identity = { (p: CGPoint) -> CGPoint in p }
        // Fixed sRGB colours, so that the picture does not change with the system's appearance settings.
        let green = CGColor(srgbRed: 52 / 255, green: 199 / 255, blue: 89 / 255, alpha: 1)
        let pink = CGColor(srgbRed: 1, green: 45 / 255, blue: 85 / 255, alpha: 1)
        context.setLineWidth(2.5)
        for (set, pupils, colour, map) in [(target, a, green, identity), (source, b, pink, carried)] {
            context.setStrokeColor(colour)
            context.setFillColor(colour)
            // In order of name, so that the same reports always give the same picture.
            for name in set.regions.keys.sorted() {
                guard let points = set.regions[name], points.count > 1 else { continue }
                let path = CGMutablePath()
                path.addLines(between: points.map { onCanvas(map($0)) })
                if closed.contains(name) { path.closeSubpath() }
                context.addPath(path)
                context.strokePath()
            }
            for pupil in [pupils.left, pupils.right] {
                let c = onCanvas(map(pupil))
                context.fillEllipse(in: CGRect(x: c.x - 4, y: c.y - 4, width: 8, height: 8))
            }
        }
        writePNG(picture(context), arguments[4])
        print("overlaid at scale \(a.distance / b.distance), turned \((a.roll - b.roll) * 180 / .pi) degrees clockwise")
    }
}
