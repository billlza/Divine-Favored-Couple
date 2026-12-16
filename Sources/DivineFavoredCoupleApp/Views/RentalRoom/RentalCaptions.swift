import SwiftUI

struct RentalCaptions: View {
    let moment: RentalMoment
    let line: DialogueLine?
    let ready, inspecting, canInspect, replay: Bool
    let memory: String
    let inspect, pause: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            HStack(alignment: .top) {
                if moment == .television || moment == .landing {
                    VStack(alignment: .leading, spacing: 5) {
                        Text(moment == .television ? "雨夜来信" : "数日后").font(Folio.title(24)).tracking(3)
                        Text(moment == .television ? "湿地公园附近 · 出租屋" : "清晨 · 出租屋门外")
                            .font(.caption).tracking(1.4)
                    }.shadow(color: .black, radius: 4)
                }
                Spacer()
                Button(action: pause) {
                    Image(systemName: replay ? "arrow.uturn.backward" : "pause")
                        .font(.system(size: 16, weight: .medium))
                        .frame(width: 41, height: 37)
                        .background(.black.opacity(0.29), in: Circle())
                }.buttonStyle(.plain).accessibilityLabel(replay ? "退出出租屋回看" : "暂停")
                    .help(replay ? "退出回看（Esc）" : "暂停（Esc）")
            }
            .padding(.horizontal, 33).padding(.top, 27)
            Spacer()
            if ready, let line {
                VStack(spacing: 5) {
                    Text(line.voice.rawValue).font(Folio.title(14)).tracking(2.5).foregroundStyle(Folio.brass)
                    Text(line.words).font(.system(size: 20, weight: .medium)).multilineTextAlignment(.center)
                }.shadow(color: .black, radius: 3).padding(.horizontal, 62).padding(.bottom, 29)
                    .frame(maxWidth: .infinity)
                    .background(LinearGradient(colors: [.clear, .black.opacity(0.67)], startPoint: .top, endPoint: .bottom))
                    .accessibilityElement(children: .combine)
            } else if ready && moment == .memory {
                Text(memory).font(Folio.title(18)).lineSpacing(5).frame(maxWidth: 630)
                    .multilineTextAlignment(.center).padding(17).background(.black.opacity(0.67)).padding(.bottom, 18)
            }
        }
        .overlay(alignment: .bottomLeading) {
            if ready && canInspect {
                Button(action: inspect) {
                    Text(inspecting ? "R  收起病历" : "R  看病历")
                        .font(.caption).padding(.horizontal, 12).padding(.vertical, 10)
                        .shadow(color: .black, radius: 3)
                }.buttonStyle(.plain).padding(.leading, 15).padding(.bottom, 7)
            }
        }
        .overlay(alignment: .bottomTrailing) {
            if ready && moment.inHands && !moment.actions.isEmpty && !inspecting {
                let hint = moment == .meal ? "1 / 2  选择" : (moment == .wolves ? "空格长按 · ↵ 示警" : "↵  操作")
                Text(hint).font(.caption).shadow(color: .black, radius: 3)
                    .padding(.trailing, 25).padding(.bottom, 17).allowsHitTesting(false)
            }
        }
        .foregroundStyle(Folio.paper)
    }
}
