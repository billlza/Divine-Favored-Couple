import CoreGraphics
import CoreText
import Foundation
import MetalKit

/// An in-world screen. Its text is narrative evidence. Drawing it does
/// not read or mutate the player's account, inventory or connection.
enum JourneyPhone {
    case reward, pocket

    struct Card: Equatable {
        enum Mark { case coat, thread, stars, closed, opening, empty }
        let mark: Mark
        let heading: String
        let title: String
        let detail: String
        let footer: String
    }

    var cards: [Card] {
        switch self {
        case .pocket:
            [
                Card(mark: .closed, heading: "地星", title: "玩家背包", detail: "尚未收纳", footer: "背包"),
                Card(mark: .opening, heading: "玩家背包", title: "水晶球", detail: "已收纳", footer: "地星"),
                Card(mark: .empty, heading: "玩家背包", title: "水晶球", detail: "已取出", footer: "苍云界")
            ]
        case .reward:
            [
                Card(mark: .coat, heading: "好感奖励", title: "体感雨衣", detail: "一次性", footer: "退出在线状态"),
                Card(mark: .thread, heading: "已离线", title: "体感雨衣", detail: "已销毁", footer: "一次性物品"),
                Card(mark: .stars, heading: "同心值  105", title: "神游太虚", detail: "可消耗 100 同心值使用", footer: "使用条件")
            ]
        }
    }

    private enum Failure: Error {
        case context, glyphs, lineWidth, pageCount, image
        case pixelFormat(MTLPixelFormat)
    }

    // One upload per scene. Keep a border of at least half a glyph at
    // the sides so small mip levels never bleed between adjacent pages.
    static let width = 576
    static let height = 1152

    func texture(loader: MTKTextureLoader) throws -> MTLTexture {
        let image = try render()
        try Task.checkCancellation()
        let texture = try loader.newTexture(cgImage: image, options: [
            .SRGB: true, .generateMipmaps: true,
            .textureUsage: MTLTextureUsage([.shaderRead, .pixelFormatView]).rawValue,
            .origin: MTKTextureLoader.Origin.topLeft
        ])
        // The CGImage loader can expose sRGB bytes through a linear view.
        // Select the matching transfer without redrawing or copying the strip.
        let format: MTLPixelFormat
        switch texture.pixelFormat {
        case .rgba8Unorm_srgb, .bgra8Unorm_srgb: return texture
        case .rgba8Unorm: format = .rgba8Unorm_srgb
        case .bgra8Unorm: format = .bgra8Unorm_srgb
        default: throw Failure.pixelFormat(texture.pixelFormat)
        }
        guard let view = texture.makeTextureView(pixelFormat: format) else {
            throw Failure.pixelFormat(texture.pixelFormat)
        }
        return view
    }

    func render() throws -> CGImage {
        let pages = cards
        guard pages.count == 3 else { throw Failure.pageCount }
        guard let space = CGColorSpace(name: CGColorSpace.sRGB),
              let context = CGContext(data: nil, width: Self.width * pages.count, height: Self.height,
                                      bitsPerComponent: 8, bytesPerRow: 0, space: space,
                                      bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
        else { throw Failure.context }
        for page in pages {
            try Task.checkCancellation()
            try Self.draw(page, into: context)
            context.translateBy(x: CGFloat(Self.width), y: 0)
        }
        guard let image = context.makeImage() else { throw Failure.image }
        return image
    }

    private static func draw(_ card: Card, into c: CGContext) throws {
        let paper = CGColor(red: 0.975, green: 0.971, blue: 0.883, alpha: 1)
        let ink = CGColor(red: 0.018, green: 0.072, blue: 0.121, alpha: 1)
        let mint = CGColor(red: 0.429, green: 0.91, blue: 0.873, alpha: 1)
        let rose = CGColor(red: 0.969, green: 0.641, blue: 0.463, alpha: 1)
        let accent = card.mark == .thread ? rose : mint
        let mid = CGFloat(width) * 0.5
        c.saveGState()
        defer { c.restoreGState() }
        let bounds = CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height))
        c.clip(to: bounds)
        c.setFillColor(ink)
        c.fill(bounds)
        c.setStrokeColor(accent)
        c.setLineCap(.round)
        c.setLineJoin(.round)
        c.setLineWidth(4)
        c.setAlpha(0.37)
        for offset in [CGFloat(31), 42] {
            c.addPath(CGPath(roundedRect: bounds.insetBy(dx: offset, dy: offset),
                             cornerWidth: 48, cornerHeight: 48, transform: nil))
            c.strokePath()
        }
        c.setAlpha(1)
        func label(_ value: String, baseline: CGFloat, size: CGFloat, tone: CGColor, bold: Bool = false) throws {
            let font = CTFontCreateWithName((bold ? "PingFangSC-Semibold" : "PingFangSC-Regular") as CFString, size, nil)
            let text = NSAttributedString(string: value, attributes: [
                NSAttributedString.Key(kCTFontAttributeName as String): font,
                NSAttributedString.Key(kCTForegroundColorAttributeName as String): tone
            ])
            let line = CTLineCreateWithAttributedString(text)
            let w = CGFloat(CTLineGetTypographicBounds(line, nil, nil, nil))
            guard w > 0, w < CGFloat(width - 100) else { throw Failure.lineWidth }
            let units = Array(value.utf16)
            var glyphs = [CGGlyph](repeating: 0, count: units.count)
            guard CTFontGetGlyphsForCharacters(font, units, &glyphs, units.count),
                  CTLineGetGlyphCount(line) > 0 else { throw Failure.glyphs }
            c.textPosition = CGPoint(x: mid - 0.5 * w, y: baseline)
            CTLineDraw(line, c)
        }
        try label(card.heading, baseline: 978, size: 41, tone: accent)
        try label(card.title, baseline: 474, size: 83, tone: paper, bold: true)
        try label(card.detail, baseline: 361, size: 41, tone: paper)
        let ribbon = CGRect(x: 81, y: 118, width: 414, height: 119)
        c.addPath(CGPath(roundedRect: ribbon, cornerWidth: 58, cornerHeight: 58, transform: nil))
        c.setLineWidth(5)
        c.strokePath()
        try label(card.footer, baseline: 160, size: 43, tone: accent, bold: true)

        c.translateBy(x: mid, y: 743)
        c.setLineWidth(3)
        c.setAlpha(0.51)
        c.strokeEllipse(in: CGRect(x: -159, y: -159, width: 318, height: 318))
        for i in 0..<36 {
            c.rotate(by: .pi / 18)
            c.move(to: CGPoint(x: 0, y: 167))
            c.addLine(to: CGPoint(x: 0, y: i.isMultiple(of: 3) ? 181 : 173))
            c.strokePath()
        }
        c.setAlpha(1)
        c.setLineWidth(9)
        switch card.mark {
        case .closed, .opening, .empty:
            let outline = CGRect(x: -92, y: -109, width: 184, height: 171)
            c.addPath(CGPath(roundedRect: outline, cornerWidth: 45, cornerHeight: 45, transform: nil))
            c.move(to: CGPoint(x: -44, y: 60))
            c.addCurve(to: CGPoint(x: 44, y: 60), control1: CGPoint(x: -44, y: 130),
                       control2: CGPoint(x: 44, y: 130))
            c.strokePath()
            if card.mark == .opening {
                c.setFillColor(mint)
                c.fillEllipse(in: CGRect(x: -51, y: -73, width: 102, height: 102))
                c.setFillColor(ink)
                c.fillEllipse(in: CGRect(x: -34, y: -13, width: 24, height: 24))
            } else {
                c.move(to: CGPoint(x: -79, y: 14))
                c.addLine(to: CGPoint(x: 79, y: 14))
                if card.mark == .closed {
                    c.addRect(CGRect(x: -12, y: -21, width: 24, height: 35))
                }
                c.strokePath()
            }
        case .coat:
            c.move(to: CGPoint(x: -51, y: 49))
            c.addCurve(to: CGPoint(x: 51, y: 49), control1: CGPoint(x: -45, y: 151),
                       control2: CGPoint(x: 45, y: 151))
            c.addLines(between: [CGPoint(x: 51, y: 49), CGPoint(x: 111, y: -37),
                                 CGPoint(x: 78, y: -62), CGPoint(x: 55, y: -24),
                                 CGPoint(x: 61, y: -93), CGPoint(x: -61, y: -93),
                                 CGPoint(x: -55, y: -24), CGPoint(x: -78, y: -62),
                                 CGPoint(x: -111, y: -37), CGPoint(x: -51, y: 49), CGPoint(x: 51, y: 49)])
            c.strokePath()
            c.move(to: CGPoint(x: 0, y: 49))
            c.addLine(to: CGPoint(x: 0, y: -93))
            c.strokePath()
        case .thread:
            for direction in [CGFloat(-1), 1] {
                c.move(to: CGPoint(x: direction * 21, y: 45))
                c.addLine(to: CGPoint(x: direction * 66, y: 45))
                c.addArc(center: CGPoint(x: direction * 66, y: 0), radius: 45,
                         startAngle: .pi / 2, endAngle: -.pi / 2, clockwise: direction > 0)
                c.addLine(to: CGPoint(x: direction * 21, y: -45))
                c.strokePath()
            }
            c.move(to: CGPoint(x: -39, y: -97))
            c.addLine(to: CGPoint(x: 37, y: 97))
            c.strokePath()
        case .stars:
            let sky = [CGPoint(x: -113, y: 17), CGPoint(x: -67, y: -49), CGPoint(x: -21, y: -41),
                       CGPoint(x: 13, y: 19), CGPoint(x: 39, y: 89),
                       CGPoint(x: 97, y: 57), CGPoint(x: 82, y: -9)]
            c.addLines(between: sky + [sky[3]])
            c.setLineWidth(4)
            c.strokePath()
            c.setFillColor(paper)
            for p in sky { c.fillEllipse(in: CGRect(x: p.x - 10, y: p.y - 10, width: 20, height: 20)) }
        }
    }
}
