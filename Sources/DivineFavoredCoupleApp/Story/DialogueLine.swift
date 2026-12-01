/// A recorded take and its caption share one identity throughout the game.
enum DialogueLine: String, CaseIterable {
    enum Voice: String { case television = "电视里", chen = "陈怀安", li = "李清然" }
    case broadcast, balance, newGame, leaking, repaired, meal, thanks, gentle, water, wolf, warning
    case safe, door, parcel, report, streetQuestion, streetSleeves, streetAnswer

    var voice: Voice {
        switch self {
        case .broadcast: .television
        case .leaking, .repaired, .meal, .thanks, .safe, .streetSleeves: .li
        default: .chen
        }
    }

    var words: String {
        switch self {
        case .broadcast: "接下来，我们请医生谈一谈，生病以后，家人能做些什么。"
        case .balance: "三万多。房租交过了，能用一阵。"
        case .newGame: "我什么时候装过这个？"
        case .leaking: "这边也漏了……"
        case .repaired: "刚才这儿，明明还在漏。"
        case .meal: "前辈，这碗饭……清然可以吃吗？"
        case .thanks: "多谢前辈。清然这就收拾碗筷。"
        case .gentle: "慢点吃，碗又不会跑。"
        case .water: "刚才还能听见她。怎么只剩水声了？"
        case .wolf: "她背后……还有一头。"
        case .warning: "清然，丢下碗。往屋里跑，快！"
        case .safe: "我进来了。门也闩好了。"
        case .door: "谁呀？"
        case .parcel: "这三个字……写的是我？"
        case .report: "这张单子……先搁着吧。"
        case .streetQuestion: "剑已经收了，衣裳也换过了。怎么还有人回头看？"
        case .streetSleeves: "你看人家的袖口。洗了又补，补了又洗。我们这身布，在这里还是太新。"
        case .streetAnswer: "那就慢点走。总不能进了人家的镇子，还只顾看自己的脚。"
        }
    }
    var recording: String { "voice_" + rawValue }
}
