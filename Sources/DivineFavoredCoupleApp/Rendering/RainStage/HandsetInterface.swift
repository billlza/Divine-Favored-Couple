import AppKit
import SceneKit

/// The LCD has four static pictures and one live Metal feed. AppKit drawing
/// handlers run on first use. Populate the materials during room import so a
/// tap only changes the surface attached to the existing glass.
final class HandsetInterface {
    let glass: SCNGeometry
    private let off, locked, balance, masked, launcher, live: SCNMaterial
    private var balanceHidden = false

    var staticPages: [SCNMaterial] { [locked, balance, masked, launcher] }

    init(in room: RainSet) throws {
        let panel = try room.required("DisplayPixels")
        var screens: [SCNGeometry] = []
        panel.enumerateHierarchy { node, _ in
            if let mesh = node.geometry, mesh.firstMaterial?.name == "ScreenPixels" { screens.append(mesh) }
        }
        guard screens.count == 1, let surface = screens.first, surface.materials.count == 1,
              let original = surface.firstMaterial else { throw StageAssetError.missing("手机显示面") }
        guard let url = AppResources.bundle.url(forResource: "swordswoman_icon", withExtension: "jpg"),
              let icon = NSImage(contentsOf: url), icon.isValid else { throw StageAssetError.missing("电子女友图标") }

        glass = surface
        off = original
        original.lightingModel = .constant
        original.diffuse.mipFilter = .linear
        original.diffuse.contentsTransform = SCNMatrix4Identity
        original.diffuse.contents = NSColor.black

        func copy(_ page: Page? = nil) throws -> SCNMaterial {
            try Task.checkCancellation()
            guard let material = original.copy() as? SCNMaterial else { throw StageAssetError.missing("手机显示材质") }
            if let page { material.diffuse.contents = Self.draw(page) }
            return material
        }
        locked = try copy(.locked)
        balance = try copy(.account(masked: false))
        masked = try copy(.account(masked: true))
        launcher = try copy(.home(icon))
        live = try copy()
        live.isDoubleSided = true
    }

    func show(_ moment: RentalMoment) {
        switch moment {
        case .television: glass.firstMaterial = off
        case .balance: glass.firstMaterial = balanceHidden ? masked : balance
        case .home: glass.firstMaterial = launcher
        // The phone rests on the desk before the first lift and during a paper close-up.
        default: glass.firstMaterial = locked
        }
    }

    func show(_ texture: MTLTexture) {
        live.diffuse.contents = texture
        glass.firstMaterial = live
    }

    func toggleBalance(at hit: SCNHitTestResult) -> Bool {
        guard hit.node.geometry === glass else { return false }
        let uv = hit.textureCoordinates(withMappingChannel: 0)
        guard uv.y > 0.75, (0.215...0.30).contains(1-uv.x) else { return false }
        SCNTransaction.begin()
        defer { SCNTransaction.commit() }
        SCNTransaction.disableActions = true
        balanceHidden.toggle()
        show(.balance)
        return true
    }

    private enum Page { case locked, account(masked: Bool), home(NSImage) }

    // The panel's long axis is local X. Rotate the portrait drawing onto
    // the same UVs used by the landscape feed.
    private static let size = NSSize(width: 390, height: 845)
    private static let ink = NSColor(white: 0.105, alpha: 1)
    private static let muted = NSColor(white: 0.35, alpha: 1)
    private static let red = NSColor(srgbRed: 0.85, green: 0.0, blue: 0.13, alpha: 1)
    private static let paper = NSColor(white: 0.959, alpha: 1)

    private static func draw(_ page: Page) -> NSImage {
        let portrait = NSImage(size: size, flipped: true) { rect in
            let color: NSColor
            switch page {
            case .account(let masked):
                paper.setFill()
                rect.fill()
                account(masked: masked)
                color = ink
            case .locked:
                home(rect, icon: nil)
                color = .white
            case .home(let icon):
                home(rect, icon: icon)
                color = .white
            }
            text("20:16", 24, 12, 13, .semibold, color)
            symbol("cellularbars", 294, 15, 15, color)
            symbol("wifi", 315, 15, 14, color)
            fill(337, 17, 26, 12, color.withAlphaComponent(0.19), radius: 4)
            fill(339, 19, 6, 8, color, radius: 2)
            text("24", 347, 17, 9, .bold, color)
            fill(140, 831, 110, 4, color, radius: 2)
            return true
        }
        // SceneKit keeps the prepared screen textures. Caching both AppKit
        // drawing passes as well would duplicate the full-size bitmaps.
        portrait.cacheMode = .never
        let scale: CGFloat = 2
        let rotated = NSSize(width: size.height*scale, height: size.width*scale)
        let display = NSImage(size: rotated, flipped: false) { _ in
            NSGraphicsContext.saveGraphicsState()
            let t = NSAffineTransform()
            t.translateX(by: 0, yBy: rotated.height)
            t.scale(by: scale)
            t.rotate(byDegrees: -90)
            t.concat()
            portrait.draw(in: NSRect(origin: .zero, size: size))
            NSGraphicsContext.restoreGraphicsState()
            return true
        }
        display.cacheMode = .never
        return display
    }

    private static func fill(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ color: NSColor, radius: CGFloat = 0) {
        color.setFill()
        NSBezierPath(roundedRect: .init(x:x,y:y,width:w,height:h), xRadius:radius, yRadius:radius).fill()
    }
    private static func text(_ value: String,_ x: CGFloat,_ y: CGFloat,_ points: CGFloat,
                             _ weight: NSFont.Weight = .regular,_ color: NSColor? = nil) {
        (value as NSString).draw(at: .init(x:x,y:y), withAttributes: [.font:NSFont.systemFont(ofSize:points,weight:weight), .foregroundColor:color ?? ink])
    }
    private static func symbol(_ name: String,_ x: CGFloat,_ y: CGFloat,_ points: CGFloat,_ color: NSColor) {
        let config = NSImage.SymbolConfiguration(pointSize: points, weight: .regular)
            .applying(.init(paletteColors: [color]))
        guard let image = NSImage(systemSymbolName: name, accessibilityDescription: nil)?.withSymbolConfiguration(config) else { return }
        image.draw(in: NSRect(x:x,y:y,width:image.size.width,height:image.size.height), from:.zero, operation:.sourceOver, fraction:1, respectFlipped:true, hints:nil)
    }
    private static func logo(_ x: CGFloat, _ y: CGFloat) {
        let triangles = [[(0,12),(12,0),(12,24)],[(12,0),(36,0),(24,12)],
                         [(12,24),(24,12),(36,24)],[(36,0),(48,12),(36,24)]]
        for triangle in triangles {
            let path = NSBezierPath()
            for (i,p) in triangle.enumerated() {
                let point = NSPoint(x:x+CGFloat(p.0)*0.74,y:y+CGFloat(p.1)*0.74)
                if i == 0 { path.move(to: point) } else { path.line(to: point) }
            }
            path.close(); red.setFill(); path.fill()
        }
    }

    private static func account(masked: Bool) {
        fill(0,0,390,104,.white)
        logo(21,61); text("HSBC 汇丰",64,56,20,.semibold)
        symbol("bell",321,58,18,ink);symbol("magnifyingglass",353,58,18,ink)
        text("本地账户",21,126,29,.semibold)
        fill(17,181,356,157,.white,radius:12)
        fill(17,207,3,20,red)
        text("总资产（人民币）",32,205,15,.medium)
        symbol(masked ? "eye.slash" : "eye",320,205,17,muted)
        text(masked ? "••••••" : "32,618.40",32,237,40,.medium)
        text("CNY",33,298,12,.semibold,muted)
        text("存款账户",22,374,21,.semibold)
        fill(17,419,356,165,.white,radius:12)
        symbol("creditcard",34,445,22,ink);text("活期存款账户",75,445,17,.medium)
        text("人民币  ·  尾号 0721",75,475,13,.regular,muted)
        fill(32,509,320,1,paper)
        text("可用余额",33,537,14,.regular,muted)
        text(masked ? "¥  ••••••" : "¥ 32,618.40",225,534,20,.semibold)
        fill(17,604,356,66,.white,radius:12)
        symbol("list.bullet.rectangle",34,623,19,ink);text("账户明细",75,622,16,.medium)
        symbol("chevron.right",342,624,12,muted)
        fill(0,752,390,93,.white)
        for (i,item) in [("house.fill","首页"),("chart.bar","财富管理"),("creditcard","信用卡"),("person.crop.circle","我的")].enumerated() {
            let x=CGFloat(i)*97.5+38;let color: NSColor=i==0 ? red : muted
            symbol(item.0,x,765,18,color)
            text(item.1,x+(i==1 ? -13 : -2),794,11,.medium,color)
        }
    }

    private static func home(_ rect: NSRect, icon: NSImage?) {
        let colors = [NSColor(srgbRed:0.075,green:0.12,blue:0.18,alpha:1), NSColor(srgbRed:0.19,green:0.30,blue:0.38,alpha:1), NSColor(srgbRed:0.48,green:0.43,blue:0.41,alpha:1)]
        NSGradient(colors: colors)?.draw(in: rect, angle: 57)
        text("20:16",32,112,62,.light,.white)
        guard let icon else { return }
        let r = NSRect(x: 32, y: 355, width: 63, height: 63)
        NSGraphicsContext.saveGraphicsState()
        NSBezierPath(roundedRect: r, xRadius: 15, yRadius: 15).addClip()
        icon.draw(in: r, from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
        NSGraphicsContext.restoreGraphicsState()
        text("电子女友", 34, 425, 14, .medium, .white)
        for (i,name) in ["phone.fill","message.fill","camera.fill"].enumerated() {
            let x=CGFloat(i)*98+62;fill(x,733,54,54,.white.withAlphaComponent(0.18),radius:16)
            symbol(name,x+14,747,21,.white)
        }
    }
}
