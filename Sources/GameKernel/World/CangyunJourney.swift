import Foundation

/// Chapter order, independent of geography. The official directory reuses
/// some chapter numbers, so links and checkpoints have distinct stable IDs.
public enum CangyunJourney {
    public struct Stop: Identifiable, Equatable, Sendable {
        public var id: String { walkingRoute.rawValue }
        public let walkingRoute: CangyunWalkRoute.ID
        public let name: String
        public let chapter: String
        public let source: URL
        public let summary: String
        public let departure: String
        public var perspective: String { walkingRoute.isObserver ? "第一视角游历" : "随清然步行" }
    }

    public static let stops: [Stop] = [
        stop(.wanqing, "万青山小屋与溪谷", "第 2—4 章", "7442238996136067646",
             "循林间小路走近洗碗的木盆，穿过门槛，回到雷火符护住的小屋。", "从林缘出发"),
        stop(.qingyun, "青云宗殿前广场", "第 37—39 章", "7448194267857551896",
             "沿石阶穿过山门。殿前两股灵压相撞，震起的碎砖在围墙上留下密密的凹痕。", "登青云石阶"),
        stop(.jiange, "剑阁入阁与洞府峰", "第 69—70 章", "7451809669565121086",
             "拜入剑阁后，岳千池引清然前往洞府峰。山腰各户各有偏爱，菊圃和仙人掌就在两处洞门旁。", "从入阁院启程"),
        stop(.wetland, "地星 · 湿地公寓", "第 96 章", "7455312435788923454",
             "陈怀安搬进湿地公园附近的复式公寓。新家还放着行李，他想起了斩妖悬赏。", "沿湿地入夜"),
        stop(.zhongzhou, "中洲秘境 · 问道台", "第 204—207 章", "7468986800854270526",
             "浮山向两道青铜门靠拢。大门金光回旋，小门泛紫，清然由小门入境。", "赴问道台"),
        stop(.ruins, "小秘境 · 宗门遗址", "第 223、236 章", "7471246535213204030",
             "一道废墟横贯山谷，通向丹阁的岔路已显露。沿残墙走到深处，石下还有一座囚牢。", "入遗址"),
        stop(.wilds, "十万大山 · 魔阵残骸", "第 233 章", "7472371398166446654",
             "山深林密，五层藏息法阵已经破开，断裂的阵心还留着一道剑意。", "循剑痕入山"),
        stop(.yueying, "月影宗山门", "第 445、463 章", "7498734989031244312",
             "循着池畔灯影走过石桥，穿入月影宗。宗主和门人的安危，始终牵着陈怀安的心。", "从月桥入山"),
        stop(.cangbo, "沧波山脉", "第 501 章", "7505765123571597886",
             "李自平和张梦初借山势布阵。峡风卷起落叶碎石，远处飞瀑凝在半空，浮石不坠。", "踏上临渊石台"),
        stop(.pingxi, "平西镇外树林与山岭", "第 583 章《民女刘翠娥》", "7516192458456171070",
             "陈怀安收起飞剑，带清然从树林步行进镇。穿过粮巷和田埂，登上山岭便能回望镇子。", "从树林步行进镇"),
        stop(.youdu, "幽都国皇城河街", "第 595 章", "7517633813137080894",
             "北洲元初节，河上楼船点起花灯。顺着岸街走，留心灯下垂着的谜签。", "逛元初灯市"),
        stop(.northGate, "极北界门", "第 755—760 章", "7540995962282443326",
             "从冰雪间走向废墟。修复之际，金光穿云，符文旋转。此时通往沧澜界的门只容一名修士通过。", "前往界门"),
        stop(.wedding, "月影宗 · 大婚", "第 765—766 章", "7542908417141113369",
             "钟声响起，岳千池扶清然步出。月影宗弟子和各宗来客都在广场观礼。次日，清然将要远行。", "从喜堂步出"),
        stop(.canglan, "沧澜界 · 炎豚家族", "第 768 章《你也配》", "7543642306637726233",
             "主座与客席相对，堂上气氛凝重。一场关于斗之力的交涉正在这里发生。", "步入议事厅"),
        stop(.fireBridge, "浮峰 · 火毒之桥", "第 841 章《火毒之桥》", "7576653273092850201",
             "走出殿后，铁索桥悬在第二座浮峰前。桥下是紫红熔岩，和前一座桥下的死寂截然不同。", "过铁索桥"),
        stop(.towerCity, "魔塔城与七百二十三号别墅", "第 914—915 章", "7602273184498336281",
             "接待者把银白面具和十三号牌递给清然。进了七百二十三号黑石别墅，外面的喧闹便听不见了。", "从接待处进城"),
        stop(.seaPalace, "海神殿", "第 973 章", "7623779622177489470",
             "龙爪落下，银白剑幕托住这一击。余波向外扩散，海神殿崩碎。", "探访断殿"),
        stop(.abyss, "深渊位面", "第 993 章", "7631191586293957145",
             "天道之眼在穹顶张开。深渊中仰望金色雷眼的魔群没有退却。", "踏入深渊"),
        stop(.daluo, "大罗天 · 春日开山", "第 1101、1110 章", "7673231215591178776",
             "大罗天二百年春，月影宗开山收徒。队伍一直排到山门前，山顶立着那块半人高的测天石。", "登上测天台"),
    ]

    private static func stop(_ route: CangyunWalkRoute.ID, _ name: String, _ chapter: String,
                             _ source: String, _ summary: String, _ departure: String) -> Stop {
        Stop(walkingRoute: route, name: name, chapter: chapter,
             source: URL(string: "https://fanqienovel.com/reader/\(source)")!,
             summary: summary, departure: departure)
    }
}
