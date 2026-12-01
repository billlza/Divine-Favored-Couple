import AppKit
import SwiftUI

/// Ink, silk and patinated brass, shared by the playable scene and its folios.
enum Folio {
    static let ink = Color(hex: "101918")
    static let deep = Color(hex: "0A1111")
    static let paper = Color(hex: "F0E8D6")
    static let mist = Color(hex: "B6BDB0")
    static let brass = Color(hex: "D7BB85")
    static let jade = Color(hex: "8DB9AC")
    static let river = Color(hex: "82A1AC")
    static let wisteria = Color(hex: "B09EBB")
    static let amber = Color(hex: "C69A67")
    static let rosewood = Color(hex: "BC9192")
    static let seal = Color(hex: "AE5541")
    static let warning = Color(hex: "E4A28C")
    static let rule = brass.opacity(0.34)

    static func title(_ size: CGFloat) -> Font {
        .custom("Songti SC", size: size).weight(.semibold)
    }
    static func motion(_ reduced: Bool) -> Animation? {
        reduced ? nil : .easeOut(duration: 0.18)
    }
}

/// The peaks, river and moon form the small location mark used on all three screens.
struct CangyunMark: View {
    var body: some View {
        Canvas { context, size in
            let unit = min(size.width, size.height) / 40
            context.scaleBy(x: unit, y: unit)
            var outline = Path()
            outline.addEllipse(in: CGRect(x: 1.6, y: 1.6, width: 36.8, height: 36.8))
            context.stroke(outline, with: .color(Folio.brass.opacity(0.8)), lineWidth: 0.85)
            var ridges = Path()
            ridges.move(to: CGPoint(x: 4, y: 25))
            for (x, y) in [(12, 18), (15, 20), (23, 9), (33, 25), (38, 25)] {
                ridges.addLine(to: CGPoint(x: x, y: y))
            }
            ridges.move(to: CGPoint(x: 12, y: 28))
            ridges.addQuadCurve(to: CGPoint(x: 29, y: 25), control: CGPoint(x: 17, y: 22))
            ridges.move(to: CGPoint(x: 12, y: 31))
            ridges.addQuadCurve(to: CGPoint(x: 26, y: 29), control: CGPoint(x: 17, y: 28))
            context.stroke(ridges, with: .color(Folio.brass), style: StrokeStyle(lineWidth: 1.2, lineJoin: .round))
            context.fill(Path(ellipseIn: CGRect(x: 11.6, y: 9.8, width: 3.7, height: 3.7)), with: .color(Folio.brass))
        }
        .accessibilityHidden(true)
    }
}

struct FolioMasthead: View {
    let section: String

    var body: some View {
        HStack(spacing: 13) {
            CangyunMark().frame(width: 37, height: 37)
            Text("天道眷侣").font(Folio.title(21)).tracking(3)
            Rectangle().fill(Folio.rule).frame(width: 1, height: 15)
            Text(section).font(.system(size: 12, weight: .medium)).tracking(2).foregroundStyle(Folio.mist)
        }
        .foregroundStyle(Folio.paper)
    }
}

struct Seal: View {
    let text: String

    var body: some View {
        Text(text)
            .font(Folio.title(13))
            .foregroundStyle(Folio.paper)
            .padding(4)
            .background(Folio.seal)
            .overlay { Rectangle().inset(by: 1.5).stroke(Folio.paper.opacity(0.48), lineWidth: 0.6) }
    }
}

struct KeyLegend: View {
    let key: String

    var body: some View {
        Text(key)
            .font(.system(size: 10, weight: .semibold, design: .monospaced))
            .lineLimit(1).fixedSize()
            .padding(.horizontal, 5)
            .frame(minWidth: 20, minHeight: 18)
            .overlay { RoundedRectangle(cornerRadius: 2).strokeBorder(.foreground.opacity(0.48), lineWidth: 0.7) }
            .accessibilityHidden(true)
    }
}

struct FolioButtonStyle: ButtonStyle {
    var primary = false
    var focused = false
    @Environment(\.accessibilityReduceMotion) private var reduced
    @Environment(\.isEnabled) private var enabled

    func makeBody(configuration: Configuration) -> some View {
        Face(label: configuration.label, primary: primary, pressed: configuration.isPressed, enabled: enabled, reduced: reduced, focused: focused)
    }

    private struct Face: View {
        let label: ButtonStyleConfiguration.Label
        let primary: Bool
        let pressed: Bool
        let enabled: Bool
        let reduced: Bool
        let focused: Bool
        @State private var hovered = false

        var body: some View {
            let active = enabled && (hovered || focused)
            label
                .font(.system(size: 13, weight: .medium))
                .foregroundStyle(primary ? Folio.deep : (active ? Folio.brass : Folio.paper))
                .padding(.horizontal, 13)
                .frame(minHeight: 35)
                .background(primary ? Folio.brass.opacity(active ? 1 : 0.92) : Folio.ink.opacity(active ? 0.94 : 0.72))
                .overlay {
                    Rectangle().strokeBorder(Folio.brass.opacity(active || primary ? 0.85 : 0.36), lineWidth: focused ? 2 : 0.8)
                }
                .opacity(enabled ? 1 : 0.48)
                .scaleEffect(pressed && !reduced ? 0.98 : 1)
                .contentShape(Rectangle())
                .onHover { hovered = $0 }
                .animation(Folio.motion(reduced), value: active)
        }
    }
}

struct FolioCommand: View {
    let title: String
    var key: String?
    var icon: String?
    var primary = false
    let action: () -> Void
    @FocusState private var focused: Bool

    var body: some View {
        Button(action: action) {
            HStack(spacing: 8) {
                if let icon { Image(systemName: icon).accessibilityHidden(true) }
                Text(title).lineLimit(1)
                if let key { KeyLegend(key: key) }
            }
        }
        .focused($focused)
        .buttonStyle(FolioButtonStyle(primary: primary, focused: focused))
        .accessibilityLabel(title)
    }
}

extension Color {
    init(hex: String) {
        let hex = hex.trimmingCharacters(in: CharacterSet.alphanumerics.inverted)
        var value: UInt64 = 0
        Scanner(string: hex).scanHexInt64(&value)
        let alpha = hex.count == 8 ? value >> 24 : 255
        self.init(.sRGB, red: Double(value >> 16 & 255) / 255,
                  green: Double(value >> 8 & 255) / 255, blue: Double(value & 255) / 255,
                  opacity: Double(alpha) / 255)
    }
}
