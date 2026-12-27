import SwiftUI
import GameKernel

enum GamePage: Equatable {
    case menu
    case journey
    case encounter(JourneyGuide.Prompt)
    case keepsake, streetConversation
    case rentalReplay
    case panel(PanelType)
}

/// Keep a return path when a book or setting is opened from the pause menu.
struct GameNavigation: Equatable {
    private(set) var pages: [GamePage] = []
    private(set) var visit = 0
    var current: GamePage? { pages.last }

    mutating func open(_ page: GamePage) {
        guard current != page else { return }
        visit += 1
        if let index = pages.firstIndex(of: page) {
            pages.removeSubrange((index + 1)..<pages.count)
        } else {
            pages.append(page)
        }
    }

    mutating func back() {
        if pages.popLast() != nil { visit += 1 }
    }

    mutating func resume() {
        guard !pages.isEmpty else { return }
        pages.removeAll()
        visit += 1
    }
}
