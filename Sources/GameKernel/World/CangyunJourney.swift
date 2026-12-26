import Foundation

/// Authored scene appearances in source order. An appearance records a chapter,
/// and does not by itself assert a geographical border or a travel route.
public enum CangyunJourney {
    public struct Stop: Identifiable, Sendable {
        public let id: String
        public let name: String
        public let chapter: String
        public let source: URL
        public let summary: String
        public let walkingRoute: CangyunWalkRoute.ID?
    }

    public static let stops: [Stop] = [
        stop("wanqing", "万青山小屋与溪谷", "第 2—4 章", "7442238996136067646",
             "一间山中小屋，门外是李清然洗碗的溪水，林缘通往她的归路。"),
        stop("qingyun", "青云宗山门", "第 37 章", "7447866946386674238",
             "石阶没入山雾，尽头是李清然曾经修行的青云宗。"),
        stop("jiange", "剑阁洞府", "第 69—70 章", "7451809669565121086",
             "通过考核入阁后，岳千池御剑带李清然前往洞府峰。"),
        stop("yueying", "月影宗山门", "第 463 章", "7500983546849280574",
             "月照山门，李清然已与月影宗安危相系。"),
        stop("cangbo", "沧波山脉", "第 501 章", "7505765123571597886",
             "悬瀑落入深峡，浮石横空。李自平与张梦初在山中布阵。"),
        stop("pingxi", "平西镇外树林与山岭", "第 583 章《民女刘翠娥》", "7516192458456171070",
             "飞剑落入树林，陈怀安带李清然步行进镇。穿过粮巷，沿田埂上岭，可绕亭回望镇子。", walking: .pingxi),
        stop("youdu", "幽都国皇城河街", "第 595 章", "7517633813137080894",
             "北洲皇城元初节的灯街与楼船。"),
        stop("north_gate", "极北界门", "第 755—766 章", "7540676696605721150",
             "积雪覆上残垣，石板路穿过断崖，通往极北的界门。"),
    ]

    private static func stop(_ id: String, _ name: String, _ chapter: String, _ source: String,
                             _ summary: String, walking: CangyunWalkRoute.ID? = nil) -> Stop {
        // These fixed first-party source links are part of the curated catalogue.
        Stop(id: id, name: name, chapter: chapter,
             source: URL(string: "https://fanqienovel.com/reader/\(source)")!,
             summary: summary, walkingRoute: walking)
    }
}
