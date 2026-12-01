import SwiftUI
import GameKernel

struct InventoryTabView: View {
    @EnvironmentObject var gameState: GameStateManager

    var body: some View {
        ScrollView {
            VStack(spacing: 24) {
                // 背包标题
                VStack(spacing: 8) {
                    Text("乾坤袋")
                        .font(.largeTitle)
                        .fontWeight(.bold)
                        .foregroundColor(Folio.jade)

                    Text("「纳须弥于芥子，藏天地于方寸」")
                        .font(.subheadline)
                        .foregroundColor(.gray)
                        .italic()
                }
                .padding(.top, 20)

                // 资源统计
                ResourceStats()

                // 最近抽卡结果
                RecentGachaResults()
            }
            .padding()
        }
    }
}

struct ResourceStats: View {
    @EnvironmentObject var gameState: GameStateManager

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("资源总览")
                .font(.headline)
                .foregroundColor(.white)

            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 12) {
                ResourceItem(title: "功德", value: "\(gameState.merit.gongde)", color: Folio.brass)
                ResourceItem(title: "天机券", value: "\(gameState.coupons)", color: Folio.jade)
                ResourceItem(title: "余庆", value: "\(gameState.yBuffer)", color: Folio.jade)
                ResourceItem(title: "护道值", value: "\(gameState.reserve)", color: Folio.river)
            }
        }
        .padding()
        .background(Color.white.opacity(0.05))
        .cornerRadius(16)
    }
}

struct ResourceItem: View {
    let title: String
    let value: String
    let color: Color

    var body: some View {
        HStack {
            Circle()
                .fill(color)
                .frame(width: 8, height: 8)
            Text(title)
                .font(.subheadline)
                .foregroundColor(.gray)
            Spacer()
            Text(value)
                .font(.subheadline)
                .fontWeight(.semibold)
                .foregroundColor(.white)
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 10)
        .background(Color.white.opacity(0.05))
        .cornerRadius(8)
    }
}

struct RecentGachaResults: View {
    @EnvironmentObject var gameState: GameStateManager

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("最近抽卡")
                .font(.headline)
                .foregroundColor(.white)

            if gameState.lastGachaResults.isEmpty {
                VStack(spacing: 12) {
                    Image(systemName: "shippingbox")
                        .font(.system(size: 48))
                        .foregroundColor(.gray.opacity(0.5))
                    Text("暂无抽卡记录")
                        .font(.subheadline)
                        .foregroundColor(.gray)
                    Text("去锦鲤池试试手气吧")
                        .font(.caption)
                        .foregroundColor(.gray.opacity(0.7))
                }
                .frame(maxWidth: .infinity)
                .padding(40)
            } else {
                LazyVGrid(columns: Array(repeating: GridItem(.flexible()), count: 5), spacing: 12) {
                    ForEach(Array(gameState.lastGachaResults.enumerated()), id: \.offset) { _, outcome in
                        InventoryGachaResultCard(outcome: outcome)
                    }
                }
            }
        }
        .padding()
        .background(Color.white.opacity(0.05))
        .cornerRadius(16)
    }
}

struct InventoryGachaResultCard: View {
    let outcome: GachaOutcome

    var body: some View {
        VStack(spacing: 6) {
            ZStack {
                RoundedRectangle(cornerRadius: 8)
                    .fill(rarityGradient)
                    .frame(width: 50, height: 50)

                Image(systemName: rarityIcon)
                    .font(.title3)
                    .foregroundColor(.white)
            }

            Text(rarityName)
                .font(.caption2)
                .foregroundColor(rarityColor)
                .lineLimit(1)
        }
    }

    var rarityGradient: LinearGradient {
        switch outcome.rarity {
        case "legendary":
            return LinearGradient(colors: [Folio.amber, Folio.brass], startPoint: .top, endPoint: .bottom)
        case "epic":
            return LinearGradient(colors: [Folio.wisteria, Folio.rosewood], startPoint: .top, endPoint: .bottom)
        case "rare":
            return LinearGradient(colors: [Folio.river, Folio.jade], startPoint: .top, endPoint: .bottom)
        default:
            return LinearGradient(colors: [.gray, .gray.opacity(0.7)], startPoint: .top, endPoint: .bottom)
        }
    }

    var rarityIcon: String {
        switch outcome.rarity {
        case "legendary": return "star.fill"
        case "epic": return "diamond.fill"
        case "rare": return "seal.fill"
        default: return "circle.fill"
        }
    }

    var rarityName: String {
        switch outcome.rarity {
        case "legendary": return "传说"
        case "epic": return "史诗"
        case "rare": return "稀有"
        default: return "普通"
        }
    }

    var rarityColor: Color {
        switch outcome.rarity {
        case "legendary": return Folio.amber
        case "epic": return Folio.wisteria
        case "rare": return Folio.river
        default: return .gray
        }
    }
}
