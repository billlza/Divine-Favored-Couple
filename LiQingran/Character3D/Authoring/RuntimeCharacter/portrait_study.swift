// Compile beside ../Hero/tools/likeness/likeness_io.swift. Run at the repository root.
// Only select a rectangular window from each source, scale uniformly and lay it out.
// Every coordinate is in unscaled source pixels with the origin in the upper left.
import AppKit

private struct Panel: Decodable {
    let image, name, detail: String
    let x, y, span: CGFloat
}

private struct Sheet: Decodable {
    let title, issue, note: String
    let width, height: Int
    let panels: [Panel]
}

/// The viewer and the sheets use the same lens, including fractional
/// pupil positions. Keep only the visible portion of each illustration.
private struct Comparison: Encodable {
    let file: String
    let width, height: Int
    let crop, reference: [CGFloat]
}

private enum DrawingError: Error {
    case sheet(String), frame(String), font(String), label(String), composition
}

private func color(_ rgb: Int) -> NSColor {
    let channel: (Int) -> CGFloat = { CGFloat((rgb >> $0) & 255) / 255 }
    return NSColor(srgbRed: channel(16), green: channel(8), blue: channel(0), alpha: 1)
}

private let paper = color(0xF4F2EB)
private let ink = color(0x182E32)
private let wash = color(0x406465)
private let warm = color(0x9E562F)
private let rule = color(0xC7C8BE)
private let song = "STSongti-SC-Bold", sans = "PingFangSC-Regular", medium = "PingFangSC-Medium"

@MainActor
private func compose(_ sheet: Sheet, load: (Panel) throws -> CGImage) throws -> Data {
    let n = sheet.panels.count, margin = 40, gap = 20
    // Bound the bitmap before multiplying dimensions supplied by the plate manifest.
    // A/B reference pairs plus two game frames use four columns.
    // Keep their maximum canvas width within the three-column allocation.
    let maxWidth = n == 4 ? (3 * 4096 - gap) / 4 : 4096
    guard (2...4).contains(n), (1...maxWidth).contains(sheet.width),
          (1...4096).contains(sheet.height) else { throw DrawingError.sheet(sheet.title) }
    let w = 2 * margin + n * sheet.width + (n - 1) * gap
    let h = 161 + sheet.height + 84
    guard let image = NSBitmapImageRep(
        bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8,
        samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
    ), let context = NSGraphicsContext(bitmapImageRep: image) else { throw DrawingError.composition }
    NSGraphicsContext.saveGraphicsState()
    defer { NSGraphicsContext.restoreGraphicsState() }
    NSGraphicsContext.current = context
    context.imageInterpolation = .high
    func box(_ x: Int, _ y: Int, _ width: Int, _ height: Int, _ color: NSColor) {
        color.setFill()
        NSRect(x: x, y: h - y - height, width: width, height: height).fill()
    }
    func label(_ str: String, _ x: Int, _ y: Int, _ size: Int, _ face: String, _ tone: NSColor,
               right: Bool = false) throws -> CGFloat {
        guard let font = NSFont(name: face, size: CGFloat(size)) else { throw DrawingError.font(face) }
        let line = NSAttributedString(string: str, attributes: [.font: font, .kern: 0.45, .foregroundColor: tone])
        let dims = line.size()
        let start = CGFloat(x) - (right ? dims.width : 0)
        guard start >= 0 && start + dims.width <= CGFloat(w) && CGFloat(y) + dims.height < CGFloat(h) else {
            throw DrawingError.label(str)
        }
        line.draw(at: CGPoint(x: start.rounded(), y: CGFloat(h - y) - dims.height.rounded()))
        return dims.width
    }
    box(0, 0, w, h, paper)
    box(margin, 34, 8, 43, wash)
    let start = try label(sheet.title, margin + 24, 19, 48, song, ink)
    let end = try label(sheet.issue, w - margin, 38, 24, medium, wash, right: true)
    guard start + end + CGFloat(2 * margin + 48) < CGFloat(w) else { throw DrawingError.composition }
    box(margin, 98, w - 2 * margin, 1, rule)
    for (index, panel) in sheet.panels.enumerated() {
        let x = margin + index * (sheet.width + gap)
        let name = try label(panel.name, x, 111, 28, medium, index == 0 ? warm : wash)
        let info = try label(panel.detail, x + sheet.width, 116, 22, sans, ink, right: true)
        guard name + info + 10 < CGFloat(sheet.width) else { throw DrawingError.label(panel.detail) }
        let frame = try load(panel)
        guard (0...CGFloat(frame.width)).contains(panel.x), (0...CGFloat(frame.height)).contains(panel.y),
              (1...CGFloat(frame.width)).contains(panel.span) else {
            throw DrawingError.frame(panel.image)
        }
        let scale = CGFloat(sheet.width) / panel.span
        let rect = CGRect(x: x, y: 84, width: sheet.width, height: sheet.height)
        let draw = CGRect(x: rect.midX - panel.x * scale,
                          y: rect.midY - (CGFloat(frame.height) - panel.y) * scale,
                          width: CGFloat(frame.width) * scale, height: CGFloat(frame.height) * scale)
        guard draw.insetBy(dx: -0.02, dy: -0.02).contains(rect) else { throw DrawingError.frame(panel.image) }
        let cg = context.cgContext
        cg.saveGState()
        cg.clip(to: rect)
        cg.interpolationQuality = .high
        cg.draw(frame, in: draw)
        cg.restoreGState()
    }
    _ = try label(sheet.note, margin, h - 60, 23, sans, ink)
    context.flushGraphics()
    guard let data = image.representation(using: .png, properties: [:]) else { throw DrawingError.composition }
    return data
}

@main
@MainActor
private enum PortraitStudy {
    private typealias Output = (name: String, data: Data)

    static func main() {
        let args = CommandLine.arguments
        let replay = args.dropFirst().first == "--replay"
        guard args.count == (replay ? 4 : 5) else {
            usage("portrait_study FRAMES ART_JSON FACE_JSON NEW_FOLDER\n       portrait_study --replay REVIEW NEW_FOLDER")
        }
        let target = URL(fileURLWithPath: args[replay ? 3 : 4], isDirectory: true)
        guard !FileManager.default.fileExists(atPath: target.path) else { fail("Already exists: \(target.path)") }
        do {
            let images: [Output]
            if replay {
                images = try replaySheets(in: URL(fileURLWithPath: args[2], isDirectory: true))
            } else {
                images = try measurePairs(frames: URL(fileURLWithPath: args[1], isDirectory: true),
                                          artReport: args[2], faceReport: args[3])
            }
            try publish(images, to: target)
        } catch {
            fail("Cannot lay out the comparison: \(error)")
        }
    }

    /// Reuse exact fractional crops. Illustrations and texture maps live outside
    /// the review directory. All sources must still belong to the checkout.
    private static func replaySheets(in folder: URL) throws -> [Output] {
        let manifest = folder.appendingPathComponent("Checks/Sheets.json")
        let sheets = try JSONDecoder().decode([String: Sheet].self, from: Data(contentsOf: manifest))
        guard !sheets.isEmpty else { throw DrawingError.sheet(manifest.path) }
        let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).resolvingSymlinksInPath()
        return try sheets.sorted(by: { $0.key < $1.key }).map { name, sheet in
            try autoreleasepool {
                guard !name.isEmpty, name.allSatisfy({ $0.isLetter || $0.isNumber || $0 == "-" || $0 == "_" }) else {
                    throw DrawingError.sheet(name)
                }
                let data = try compose(sheet) { panel in
                    let file = folder.appendingPathComponent(panel.image).resolvingSymlinksInPath()
                    guard !panel.image.hasPrefix("/"), file.pathComponents.starts(with: root.pathComponents) else {
                        throw DrawingError.frame(panel.image)
                    }
                    return loadImage(file.path)
                }
                return (name + ".png", data)
            }
        }
    }

    private static func measurePairs(frames: URL, artReport: String, faceReport: String) throws -> [Output] {
        func frame(_ name: String) -> String { frames.appendingPathComponent(name + ".png").path }
        func pupils(_ path: String, _ report: String) -> Pupils {
            let marks = loadLandmarks(report)
            marks.requireMeasured(on: loadImage(path), at: path)
            return marks.pupils()
        }

        let red = "LiQingran/References/520_gufeng_bikini_4k_clarity_enhanced.png"
        let white = "Sources/DivineFavoredCoupleApp/Resources/li_qingran_realistic_reference.png"
        let pose = frame("ReferenceFace")
        let reference = pupils(red, artReport)
        let render = pupils(pose, faceReport)
        let ratio = render.distance / reference.distance
        let portrait = Sheet(
            title: "李清然  ·  眉眼与发丝", issue: "面部    /    原画对照",
            note: "按瞳距等比对齐，保留原图倾角。右图采用游戏角色、待机表情与实时光照。",
            width: 768, height: 810,
            panels: [
                Panel(image: red, name: "原画", detail: "面部局部",
                      x: reference.centre.x, y: reference.centre.y + 24, span: 344),
                Panel(image: pose, name: "游戏实渲", detail: "Metal  ·  对照机位",
                      x: render.centre.x, y: render.centre.y + 24 * ratio, span: 344 * ratio),
            ])
        let costume = Sheet(
            title: "李清然  ·  白衣青绦", issue: "衣装    /    原画对照",
            note: "左为白衣立绘，右为游戏待机时回望的姿态。可对照交领、袖口、腰间绦结和银坠。",
            width: 830, height: 964,
            panels: [
                Panel(image: white, name: "原画", detail: "白衣立绘", x: 516, y: 502, span: 778),
                Panel(image: frame("WhiteRobe"), name: "游戏实渲", detail: "Metal  ·  待机",
                      x: 1096, y: 1190, span: 2008),
            ])
        let figure = Sheet(
            title: "李清然  ·  衣裙全貌", issue: "全身    /    原画对照",
            note: "左图是白衣立绘，右图是游戏待机正面。两边保留各自的视角和手势，可对照长发、腰线与裙摆。",
            width: 900, height: 1400,
            panels: [
                Panel(image: white, name: "原画", detail: "白衣立绘", x: 512, y: 768, span: 987),
                Panel(image: frame("Silhouette"), name: "游戏实渲", detail: "Metal  ·  待机",
                      x: 900, y: 1400, span: 1800),
            ])
        let river = Sheet(
            title: "李清然  ·  河畔执笛", issue: "动作    /    原画对照",
            note: "插画用于校对执笛姿势。右图来自游戏河畔场景，可对照两手的朝向、袖口和风中的发尾。",
            width: 830, height: 960,
            panels: [
                Panel(image: "IMG_9863.JPG", name: "原画", detail: "执笛插画", x: 700, y: 820, span: 1400),
                Panel(image: frame("StageFlute"), name: "游戏实渲", detail: "SceneKit  ·  河畔",
                      x: 1062, y: 651, span: 1116),
            ])
        var catalog = [String: Comparison]()
        var images = [Output]()
        for (name, sheet) in [("Portrait", portrait), ("Costume", costume), ("Figure", figure), ("Flute", river)] {
            guard sheet.panels.count == 2 else { throw DrawingError.sheet(sheet.title) }
            let art = sheet.panels[0], game = sheet.panels[1]
            let original = loadImage(art.image)
            let sheetData = try compose(sheet) { $0.image == art.image ? original : loadImage($0.image) }
            let height = art.span * CGFloat(sheet.height) / CGFloat(sheet.width)
            let bounds = CGRect(x: art.x - art.span / 2, y: art.y - height / 2,
                                width: art.span, height: height).integral
            guard let cut = original.cropping(to: bounds),
                  cut.width == Int(bounds.width), cut.height == Int(bounds.height),
                  let data = NSBitmapImageRep(cgImage: cut).representation(using: .png, properties: [:])
            else { throw DrawingError.frame(art.image) }
            let comparison = Comparison(
                file: URL(fileURLWithPath: game.image).deletingPathExtension().lastPathComponent,
                width: sheet.width, height: sheet.height, crop: [game.x, game.y, game.span],
                reference: [art.x - bounds.minX, art.y - bounds.minY, art.span])
            catalog[name] = comparison
            images.append((name + ".png", sheetData))
            images.append(("Art/" + comparison.file + ".png", data))
            print("\(name) \(comparison.crop)")
        }
        // A plain script also loads over file:// without an HTTP server.
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .prettyPrinted]
        let settings = String(decoding: try encoder.encode(catalog), as: UTF8.self)
        images.append(("panels.js", Data("const panels = \(settings);\n".utf8)))
        return images
    }

    private static func publish(_ images: [Output], to target: URL) throws {
        let files = FileManager.default
        let scratch = target.deletingLastPathComponent().appendingPathComponent(".study-" + UUID().uuidString)
        try files.createDirectory(at: scratch, withIntermediateDirectories: false)
        do {
            if images.contains(where: { $0.name.hasPrefix("Art/") }) {
                try files.createDirectory(at: scratch.appendingPathComponent("Art"), withIntermediateDirectories: false)
            }
            for (name, image) in images {
                try image.write(to: scratch.appendingPathComponent(name), options: .withoutOverwriting)
            }
            try files.moveItem(at: scratch, to: target)
        } catch {
            do {
                try files.removeItem(at: scratch)
            } catch let cleanup {
                fail("\(error), could not remove \(scratch.path): \(cleanup)")
            }
            throw error
        }
    }
}
