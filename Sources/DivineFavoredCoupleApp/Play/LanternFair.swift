import GameKernel

/// Three original lantern riddles at the counter in Youdu. A wrong answer
/// leaves the same slip on the screen with a clue, without granting a record.
struct LanternFair: Equatable {
    struct Riddle {
        let verse: String
        let options: [String]
        let answer: Int
        let hint: String
        let explanation: String
    }

    static let slips: [Riddle] = [
        Riddle(verse: "一街灯火两行开，风过只摇水里那一排。",
               options: ["河灯", "倒影", "星河"], answer: 1,
               hint: "岸上的那一排，有根有脚。", explanation: "灯在岸上，影在水里。风起，水面就把影子揉碎了。"),
        Riddle(verse: "一弯银钩挂夜空，不系画舫不垂纶，半月之后满如盘。",
               options: ["新月", "鱼钩", "玉佩"], answer: 0,
               hint: "想一想从月初到十五。", explanation: "月初如钩，到了十五，便近一轮圆月。"),
        Riddle(verse: "薄纸围成一座楼，楼里一星火，楼下穗儿游。",
               options: ["楼船", "萤火虫", "花灯"], answer: 2,
               hint: "谜签就垂在它的下方。", explanation: "纸作灯衣，火作灯芯，流苏在风里轻轻摇。")
    ]

    enum Status { case asking, hint, correct, completed }
    private(set) var index = 0
    private(set) var selection = 0
    private(set) var status: Status = .asking
    var current: Riddle { Self.slips[index] }

    mutating func move(by offset: Int) {
        guard status == .asking || status == .hint else { return }
        let count = current.options.count
        selection = (selection + offset % count + count) % count
    }

    mutating func answer(_ choice: Int) {
        guard status == .asking || status == .hint, current.options.indices.contains(choice) else { return }
        selection = choice
        status = choice == current.answer ? .correct : .hint
    }

    mutating func advance() {
        switch status {
        case .asking, .hint: answer(selection)
        case .correct:
            if index + 1 == Self.slips.count {
                status = .completed
            } else {
                index += 1
                selection = 0
                status = .asking
            }
        case .completed: break
        }
    }
}
