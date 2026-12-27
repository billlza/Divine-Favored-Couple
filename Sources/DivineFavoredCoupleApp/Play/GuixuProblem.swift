import GameKernel

/// A one-move study inspired by the return to Guixu. The practice position
/// belongs to the game. It is independent of the black stone in chapter 430.
struct GuixuProblem: Equatable {
    enum Stone { case black, white }
    enum Feedback { case searching, occupied, escaped, captured }

    static let size = 5
    static let points = 0..<(size * size)
    private(set) var stones: [Int: Stone] = [
        6: .white, 7: .white, 8: .white,
        10: .white, 11: .black, 12: .black, 13: .white,
        16: .white, 17: .black,
        22: .white
    ]
    private(set) var focus = 2
    private(set) var feedback: Feedback = .searching
    private(set) var removed: Set<Int> = []
    var solved: Bool { feedback == .captured }

    static func name(of point: Int) -> String {
        "第\(point / size + 1)行，第\(point % size + 1)列"
    }

    private static func neighbours(of point: Int) -> [Int] {
        let row = point / size, column = point % size
        return [(row-1, column), (row+1, column), (row, column-1), (row, column+1)].compactMap { y, x in
            guard (0..<size).contains(x), (0..<size).contains(y) else { return nil }
            return y*size + x
        }
    }

    private func liberties(of point: Int) -> (chain: Set<Int>, empty: Set<Int>) {
        var chain: Set<Int> = [point]
        var todo = [point]
        var empty: Set<Int> = []
        while let current = todo.popLast() {
            for next in Self.neighbours(of: current) {
                if stones[next] == nil {
                    empty.insert(next)
                } else if stones[next] == stones[point], chain.insert(next).inserted {
                    todo.append(next)
                }
            }
        }
        return (chain, empty)
    }

    /// A wrong trial leaves the starting position intact. Resolve the actual
    /// strings adjacent to the move, including the case of two shared edges.
    mutating func tryMove(at point: Int) {
        guard !solved, Self.points.contains(point) else { return }
        focus = point
        guard stones[point] == nil else {
            feedback = .occupied
            return
        }
        var captured: Set<Int> = []
        for adjacent in Self.neighbours(of: point) where stones[adjacent] == .black {
            let group = liberties(of: adjacent)
            if group.empty == [point] { captured.formUnion(group.chain) }
        }
        guard !captured.isEmpty else {
            feedback = .escaped
            return
        }
        removed = captured
        stones[point] = .white
        for stone in captured { stones[stone] = nil }
        feedback = .captured
    }

    mutating func handle(_ action: InputAction) {
        guard !solved else { return }
        let side = Self.size
        let previous = focus
        switch action {
        case .menuConfirm: tryMove(at: focus)
        case .menuLeft where focus % side > 0: focus -= 1
        case .menuRight where focus % side < side - 1: focus += 1
        case .menuUp where focus >= side: focus -= side
        case .menuDown where focus < Self.points.count - side: focus += side
        default: break
        }
        if previous != focus, feedback == .occupied { feedback = .searching }
    }
}
