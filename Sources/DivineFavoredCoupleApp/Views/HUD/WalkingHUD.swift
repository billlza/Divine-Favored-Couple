import GameKernel
import SwiftUI

/// The road introduces its controls once. The menu keeps the same actions available
/// to keyboard, pointer and VoiceOver after the introduction has faded.
struct WalkingHUD: View {
    let hud: PlayHUD
    let onJourney: () -> Void
    let onMenu: () -> Void
    @Environment(\.accessibilityReduceMotion) private var reduced
    @State private var introduction = true
    @State private var showLocation = true

    var body: some View {
        ZStack(alignment: .topTrailing) {
            VStack {
                if showLocation {
                    VStack(spacing: 6) {
                        Text("中州 · 南朝").font(.system(size: 11, weight: .medium)).tracking(5)
                        Text(hud.location).font(Folio.title(30)).tracking(6)
                    }
                    .shadow(color: .black.opacity(0.83), radius: 4, y: 1)
                    .padding(.top, 35)
                    .transition(.opacity)
                }
                Spacer()
                if introduction {
                    Text("WASD  行走     ⇧  疾行     鼠标环视     滚轮推拉     按住 ⌘ 使用指针")
                        .font(.callout).shadow(color: .black, radius: 3)
                        .padding(.horizontal, 17).padding(.vertical, 6)
                        .background(Folio.deep.opacity(0.62), in: Capsule())
                        .padding(.bottom, 24).transition(.opacity)
                }
                if let fault = hud.fault { Text(fault).foregroundStyle(Folio.warning) }
                if hud.characterBlocked {
                    Text("人物资源未能载入").foregroundStyle(Folio.warning)
                }
            }.frame(maxWidth: .infinity)
            Menu {
                Button("山河图志    M", action: onJourney)
                Button("行旅手记    Esc", action: onMenu)
                Divider()
                Text("WASD 移动 · Shift 疾行")
                Text("鼠标环视 · 滚轮推拉 · Q 回到身后")
                Text("按住 ⌘ 使用指针")
            } label: {
                Image(systemName: "line.3.horizontal").font(.system(size: 16, weight: .medium))
                    .frame(width: 42, height: 38).shadow(color: .black, radius: 3)
            }
            .menuStyle(.borderlessButton).menuIndicator(.hidden).fixedSize()
            .accessibilityLabel("行旅操作").help("行旅操作").padding(.top, 14).padding(.trailing, 24)
        }
        .foregroundStyle(Folio.paper)
        .task {
            do { try await Task.sleep(for: .seconds(6)) } catch { return }
            withAnimation(reduced ? nil : .easeOut(duration: 0.5)) { introduction = false }
        }
        .task(id: hud.location) {
            showLocation = true
            do { try await Task.sleep(for: .seconds(3)) } catch { return }
            withAnimation(reduced ? nil : .easeOut(duration: 0.65)) { showLocation = false }
        }
    }
}

struct StreetTalkPrompt: View {
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 10) {
                Text("F").font(.system(size: 13, weight: .semibold, design: .serif))
                    .frame(width: 25, height: 25)
                    .overlay { Circle().stroke(Folio.paper.opacity(0.75), lineWidth: 1) }
                Text("与陈怀安交谈").font(Folio.title(16)).tracking(1)
            }
            .padding(.horizontal, 12).padding(.vertical, 7)
            .background(Folio.deep.opacity(0.65), in: Capsule())
        }
        .buttonStyle(.plain).foregroundStyle(Folio.paper).accessibilityLabel("与陈怀安交谈")
    }
}
