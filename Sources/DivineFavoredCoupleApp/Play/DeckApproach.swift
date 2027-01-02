import simd

/// The deck timeline has one hold, after the last heel lands. The
/// passenger and her vapour share a translation, independent of the
/// rotation of her head and the blink and gaze tracks.
enum DeckApproach {
    private typealias Failure = CangyunRuntimeScene.LoadError
    static let origin = SIMD3<Float>(-4.797, 5.481, -0.113)
    static let carrier = "Ren Xiaozhao | over the rail"
    static let departure = 750
    static let count = 913
    static let footfalls: [ChapterPerformance.Contact] = (1...9).map { step in
        ChapterPerformance.Contact(312 + 11 * step, step.isMultiple(of: 2) ? .deckRight : .deckLeft)
    }

    static func offset(at tick: Int) -> SIMD3<Float> {
        let u = simd_clamp(Float(tick - departure) / 24, 0, 3.5)
        return [-2.47 * u, 6.61 * u - 4.905 * u * u, -0.411 * u]
    }

    static func validate(_ motion: JourneyMotion) throws {
        guard let index = motion.omen, let records = motion.soles,
              records.count == 8, motion.fps == 24, motion.still == 0
        else { throw Failure.invalidAsset }
        let cloud = motion.tracks[index]
        guard cloud.samples.count == count, cloud.appearance == nil,
              cloud.hemScale == nil, cloud.uniformScale == nil,
              simd_distance(cloud.pivot, [-4.797, 3.41, -0.113]) < 0.0002
        else { throw Failure.invalidAsset }
        for (i, sample) in cloud.samples.enumerated() {
            guard simd_distance(sample.offset, offset(at: i)) < 0.00005,
                  simd_length(sample.rotation.imag) < 0.000001
            else { throw Failure.invalidAsset }
        }
        var required = ["Chen | stance", "Chen | stance", "Wang Shouyi | feet", "Wang Shouyi | feet",
                        "Wang Debiao | sole +1", "Wang Debiao | sole -1",
                        "Ren Xiaozhao | sole +1", "Ren Xiaozhao | sole -1"]
        for record in records {
            guard let id = record.track, motion.tracks.indices.contains(id),
                  let key = required.firstIndex(of: motion.tracks[id].name) else { throw Failure.invalidAsset }
            let name = required.remove(at: key)
            let path = motion.tracks[id].samples
            guard path.count == count else { throw Failure.invalidAsset }
            if name.hasPrefix("Wang Debiao |") {
                let side: ChapterPerformance.Sound = name.hasSuffix("+1") ? .deckLeft : .deckRight
                let landings = path.indices.dropFirst().filter { i in
                    path[i].offset.y < 0.0001 && path[i-1].offset.y > 0.001
                }
                let schedule = footfalls.filter { $0.effect == side }.map { Int(($0.time * 24).rounded()) }
                guard landings == schedule,
                      path[0...312].allSatisfy({ simd_length($0.offset) < 0.0001 }),
                      path[411...].allSatisfy({ simd_distance($0.offset, [0, 0, 3.117]) < 0.0001 })
                else { throw Failure.invalidAsset }
            } else if name.hasPrefix("Ren Xiaozhao |") {
                guard path[0...departure].allSatisfy({ simd_length($0.offset) < 0.0001 }),
                      path[(departure + 1)...770].allSatisfy({ $0.offset.y > 0.1 }),
                      path.indices.dropFirst(800).allSatisfy({ simd_distance(path[$0].offset, offset(at: $0)) < 0.0001 })
                else { throw Failure.invalidAsset }
            }
        }
        guard required.isEmpty else { throw Failure.invalidAsset }
    }
}
