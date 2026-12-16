import CoreGraphics
import Foundation

// Lays a render over a painting with their pupils on the same two points, for comparison sheets only.
// Usage: align_pair PAINTING PAINTING_JSON RENDER RENDER_JSON OUTPUT_PREFIX
// The JSON files are the landmark reports of measure_landmarks, each of the image before it. Writes PREFIX_pair.png (the
// painting and the aligned render side by side, cropped round the face), PREFIX_eyes.png (the painting's eyes above the
// aligned render's, cut by the same window) and PREFIX_blend.png (the two at half strength each).
@main
enum AlignPair {
    static func main() {
        let arguments = CommandLine.arguments
        guard arguments.count == 6 else { usage("align_pair PAINTING PAINTING_JSON RENDER RENDER_JSON OUTPUT_PREFIX") }
        let painting = loadImage(arguments[1]), render = loadImage(arguments[3])
        let paintingFace = loadLandmarks(arguments[2]), renderFace = loadLandmarks(arguments[4])
        paintingFace.requireMeasured(on: painting, at: arguments[1])
        renderFace.requireMeasured(on: render, at: arguments[3])
        let p = paintingFace.pupils(), r = renderFace.pupils()
        // The landmarks are in pixels with y down, but CoreGraphics draws with y up: the render's points are turned to y
        // down, carried onto the painting's pixels, and turned back to y up.
        let downward = { (height: Int) in CGAffineTransform(a: 1, b: 0, c: 0, d: -1, tx: 0, ty: CGFloat(height)) }
        let transform = downward(render.height).concatenating(p.similarity(from: r)).concatenating(downward(painting.height))
        let whole = CGRect(x: 0, y: 0, width: painting.width, height: painting.height)

        let aligned = canvas(width: painting.width, height: painting.height)
        aligned.interpolationQuality = .high
        aligned.setFillColor(CGColor(gray: 0.3, alpha: 1))
        aligned.fill(whole)
        aligned.saveGState()
        aligned.concatenate(transform)
        aligned.draw(render, in: CGRect(x: 0, y: 0, width: render.width, height: render.height))
        aligned.restoreGState()
        let alignedImage = picture(aligned)

        let blend = canvas(width: painting.width, height: painting.height)
        blend.interpolationQuality = .high
        blend.draw(painting, in: whole)
        blend.setAlpha(0.5)
        blend.draw(alignedImage, in: whole)
        writePNG(picture(blend), arguments[5] + "_blend.png")

        // The pair: the painting round the face (Pupils.faceWindow) and the aligned render beside it. Both are cut by the
        // same window from images of the same size, so they cover the same pixels.
        let window = p.faceWindow(in: painting)
        let (paintingCrop, used) = crop(painting, to: window, arguments[1])
        let (renderCrop, _) = crop(alignedImage, to: window, arguments[3])
        let pair = canvas(width: paintingCrop.width * 2, height: paintingCrop.height)
        pair.draw(paintingCrop, in: CGRect(x: 0, y: 0, width: used.width, height: used.height))
        pair.draw(renderCrop, in: CGRect(x: used.width, y: 0, width: used.width, height: used.height))
        writePNG(picture(pair), arguments[5] + "_pair.png")

        // The eyes, larger: the painting round its eyes (Pupils.eyeWindow) on the upper half, the aligned render cut by the
        // same window on the lower half, so that each corner and lid of the one lies straight above the other's.
        let (paintingEyes, band) = crop(painting, to: p.eyeWindow, arguments[1])
        let (renderEyes, _) = crop(alignedImage, to: p.eyeWindow, arguments[3])
        let eyes = canvas(width: paintingEyes.width, height: paintingEyes.height * 2)
        eyes.draw(paintingEyes, in: CGRect(x: 0, y: band.height, width: band.width, height: band.height))
        eyes.draw(renderEyes, in: CGRect(x: 0, y: 0, width: band.width, height: band.height))
        writePNG(picture(eyes), arguments[5] + "_eyes.png")
        print("aligned at scale \(p.distance / r.distance), turned \((p.roll - r.roll) * 180 / .pi) degrees clockwise")
    }
}
