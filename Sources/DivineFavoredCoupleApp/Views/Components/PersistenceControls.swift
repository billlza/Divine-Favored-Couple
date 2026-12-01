import SwiftUI

struct PersistenceRecoveryView: View {
    @EnvironmentObject private var gameState: GameStateManager

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            if gameState.isLoading {
                ProgressView("正在读取旅程…")
            } else {
                Label(
                    gameState.persistencePhase == .saveFailed ? "旅程尚未保存" : "暂时无法读取旅程",
                    systemImage: "externaldrive.badge.exclamationmark"
                )
                .font(.title2)
                Text(gameState.persistencePhase == .saveFailed
                     ? "当前进度仍保留在内存中。保存成功后可以继续。"
                     : "原存档已保留。请重试读取，或从可用备份恢复。")
                Text(gameState.persistenceError?.localizedDescription ?? "存档状态不可用")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .textSelection(.enabled)
                HStack {
                    if gameState.persistencePhase == .saveFailed {
                        Button("重试保存") { Task { await gameState.retrySave() } }
                    } else {
                        Button("重试读取") { Task { await gameState.loadGame() } }
                    }
                    if gameState.canRecoverBackup {
                        Button("从备份恢复") { Task { await gameState.recoverBackup() } }
                    }
                    Button("打开存档位置") {
                        NSWorkspace.shared.open(gameState.saveURL.deletingLastPathComponent())
                    }
                }
                .buttonStyle(.bordered)
            }
        }
        .padding(28)
        .frame(maxWidth: 640, alignment: .leading)
        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 18))
        .padding(24)
    }
}

struct PersistenceToolbar: View {
    @EnvironmentObject private var gameState: GameStateManager
    @State private var isSaving = false

    var body: some View {
        HStack(spacing: 12) {
            Image(systemName: "bookmark").foregroundStyle(Folio.brass)
            Text(gameState.saveState.narrative.isComplete ? "序章已读" : "雨夜来信")
                .foregroundStyle(Folio.paper)
            Spacer()
            if let saved = gameState.lastSavedAt {
                Text("已保存 \(saved.formatted(date: .omitted, time: .standard))")
                    .foregroundStyle(.secondary)
            }
            FolioCommand(title: isSaving ? "正在保存…" : "保存旅程", icon: "square.and.arrow.down") {
                isSaving = true
                Task {
                    await gameState.saveGame()
                    isSaving = false
                }
            }
            .disabled(isSaving)
        }
        .font(.caption)
        .foregroundStyle(Folio.mist)
    }
}
