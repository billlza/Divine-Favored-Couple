import GameKernel

/// The save service accepts only these canonical actions, independently of the shot or input device.
enum OpeningChapter {
    static func choice(for decision: NarrativeProgress.Decision, impression: NarrativeProgress.FirstImpression? = nil) -> StoryChoice {
        let title: String
        let body: String
        let option: RentalAction
        switch decision {
        case .openPhone: (title, body, option) = ("窗里还有一场雨", "旧手机上多了个青衣负剑的小人。", .openGame)
        case .repairShelter: (title, body, option) = ("先让雨停在门外", "万青山的小屋漏了雨，修缮要六块钱。", .mendRoof)
        case .offerMeal: (title, body, option) = ("她在等一句话", "李清然望着饭菜，手停在筷子旁。", .turnUpVolume)
        case .warnOfWolves:
            title = "水声里的第五个红点"
            body = RentalMoment.wolves.line(impression: impression)?.words ?? "林边有东西在动。"
            option = .sendWarning
        case .receiveAmulet: (title, body, option) = ("写歪的三个字", "门外的纸包里有一枚她亲手做的护身符。", .keepCharm)
        }
        let options: [StoryChoice.Option] = decision == .offerMeal ? [
            .init(id: "supper.listen", title: RentalAction.turnUpVolume.title, description: "听她回答", firstImpression: .voice),
            .init(id: "supper.watch", title: RentalAction.watchChopsticks.title, description: "留意她的动作", firstImpression: .gesture)
        ] : [.init(id: decision.rawValue, title: option.title, description: body)]
        return StoryChoice(id: decision.rawValue, title: title, body: body, options: options,
                           dismissLabel: "稍后继续", checkpoint: decision)
    }

    static func keepsakeMemory(_ impression: NarrativeProgress.FirstImpression?) -> String {
        switch impression {
        case .voice: "他记得第一次开大音量时，炉火噼啪响了一声，然后才是她轻轻的一句道谢。这次隔着门，屋里安安静静，那声道谢却又回来了。"
        case .gesture: "他记得她要拿筷子，却先把手收了回去。现在同一双手，一笔一画写下了他的名字。他把纸托平，生怕蹭掉最后那一笔。"
        case nil: "在万青山的小屋里，它从清然手边消失。在另一扇门前，它落到了陈怀安手里。那三个字写得很慢，他也看了很久。"
        }
    }
}
