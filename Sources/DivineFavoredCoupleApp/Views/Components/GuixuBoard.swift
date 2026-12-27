import SwiftUI

/// Mouse and gamepad both operate on intersections, not the intervening cells.
struct GuixuBoard: View {
    @Binding var study: GuixuProblem
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        ViewThatFits(in: .horizontal) {
            HStack(spacing: 26) {
                board
                instructions.frame(minWidth: 204)
            }
            VStack(alignment: .leading, spacing: 14) {
                board
                instructions
            }
        }
    }

    private var instructions: some View {
        VStack(alignment: .leading, spacing: 11) {
            Text("归墟残局").font(Folio.title(27))
            Text("第 656 章改编  ·  五路练习盘")
                .font(.callout).foregroundStyle(Folio.brass)
            Text("执白，一手提走相连的三颗黑子。")
            switch study.feedback {
            case .searching:
                Text("沿黑子的上、下、左、右数一数，还有几处空点？")
                    .foregroundStyle(Folio.mist)
            case .occupied:
                Text("这一处已有棋子，请落在空的交叉点上。").foregroundStyle(Folio.warning)
            case .escaped:
                Text("黑棋还有一口气。找出它与空处相通的最后一路。").foregroundStyle(Folio.warning)
            case .captured:
                Text("白子落定，三颗黑子的最后一口气被封住了。").foregroundStyle(Folio.jade)
            }
            if !study.solved {
                Text("点按落子，或用方向键移动、确认键落子。")
                    .font(.callout).foregroundStyle(Folio.mist)
            }
        }
        .lineSpacing(4)
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private var board: some View {
        let count = GuixuProblem.size
        return Grid(horizontalSpacing: 0, verticalSpacing: 0) {
            ForEach(0..<count, id: \.self) { row in
                GridRow {
                    ForEach(0..<count, id: \.self) { column in
                        let index = row * count + column
                        intersection(index)
                    }
                }
            }
        }
        .background {
            Canvas { context, size in
                let pitch = size.width / CGFloat(count)
                let inset = pitch / 2
                var lines = Path()
                for i in 0..<count {
                    let s = pitch * (CGFloat(i) + 0.5)
                    lines.move(to: CGPoint(x: inset, y: s))
                    lines.addLine(to: CGPoint(x: size.width-inset, y: s))
                    lines.move(to: CGPoint(x: s, y: inset))
                    lines.addLine(to: CGPoint(x: s, y: size.height-inset))
                }
                context.stroke(lines, with: .color(Folio.deep.opacity(0.85)), lineWidth: 1.1)
            }
        }
        .padding(6)
        .background(LinearGradient(colors: [Folio.brass, Folio.amber], startPoint: .topLeading, endPoint: .bottomTrailing))
        .overlay { Rectangle().strokeBorder(Folio.deep.opacity(0.6), lineWidth: 2) }
        .animation(Folio.motion(reduceMotion), value: study.solved)
        .accessibilityElement(children: .contain)
        .accessibilityLabel("归墟五路棋盘")
    }

    private struct StoneButton: ButtonStyle {
        func makeBody(configuration: Configuration) -> some View {
            configuration.label.scaleEffect(configuration.isPressed ? 0.92 : 1)
        }
    }

    private func intersection(_ point: Int) -> some View {
        let value = study.stones[point]
        let selected = study.focus == point
        return Button {
            study.tryMove(at: point)
        } label: {
            ZStack {
                if let value {
                    Circle().fill(value == .black ? Folio.deep : Folio.paper)
                        .overlay { Circle().strokeBorder(Folio.ink.opacity(0.58)) }
                        .shadow(color: .black.opacity(0.39), radius: 1.8, x: 1, y: 2)
                        .frame(width: 34, height: 34)
                } else if study.removed.contains(point) {
                    Circle().strokeBorder(Folio.ink.opacity(0.6), style: StrokeStyle(lineWidth: 1.6, dash: [3, 3]))
                        .frame(width: 31, height: 31)
                }
                if selected {
                    Circle().strokeBorder(Folio.seal, lineWidth: 3).frame(width: 40, height: 40)
                }
            }
            .frame(width: 44, height: 44)
            .contentShape(Rectangle())
        }
        .buttonStyle(StoneButton())
        .accessibilityLabel(GuixuProblem.name(of: point))
        .accessibilityValue(value == .black ? "黑子" : value == .white ? "白子" : study.removed.contains(point) ? "已提走" : "空位")
        .accessibilityAddTraits(selected ? .isSelected : [])
        .disabled(study.solved)
    }
}
