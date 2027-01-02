import Foundation
import GameKernel
import simd

/// A Blender reference pose is already baked into the mesh in game metres.
/// Each sample rotates around that pose's joint before translating it. Using
/// a pivot avoids an arc through the origin for distant moving objects.
struct JourneyMotion: Decodable, Sendable {
    struct Sample: Decodable, Sendable {
        let offset: SIMD3<Float>
        let rotation: simd_quatf

        init(from decoder: Decoder) throws {
            var row = try decoder.unkeyedContainer()
            let offset = try SIMD3<Float>(row.decode(Float.self), row.decode(Float.self), row.decode(Float.self))
            let q = try SIMD4<Float>(row.decode(Float.self), row.decode(Float.self),
                                     row.decode(Float.self), row.decode(Float.self))
            guard row.isAtEnd, simd_length(offset) <= 300, abs(simd_length(q) - 1) < 0.0001 else {
                throw DecodingError.dataCorruptedError(in: row, debugDescription: "Invalid joint transform")
            }
            self.offset = offset
            rotation = simd_quatf(vector: simd_normalize(q))
        }
    }

    struct Track: Decodable, Sendable {
        let name: String
        let pivot: SIMD3<Float>
        let samples: [Sample]
        let appearance: SIMD4<Float>?
        /// Only the lower robe may gather vertically relative to its
        /// standing length. Soles and upper body have their own joints.
        let hemScale: [Float]?
        /// The two sides of the transfer use the same crystal. The pivot
        /// stays in contact with the screen or palm as its radius changes.
        let uniformScale: [Float]?

        /// Entrance and exit intervals in clip seconds. A zero-length ramp
        /// at a clip endpoint means the actor already occupies that frame.
        func coverage(at time: Float) -> Float {
            guard let limits = appearance else { return 1 }
            func ease(_ value: Float) -> Float {
                let t = min(1, max(0, value))
                return t*t*(3 - 2*t)
            }
            if limits.y > limits.x && time < limits.y {
                return ease((time - limits.x) / (limits.y - limits.x))
            }
            if limits.w > limits.z && time > limits.z {
                return ease((limits.w - time) / (limits.w - limits.z))
            }
            return 1
        }

        func matrix(at frame: Float) -> simd_float4x4 {
            let i = Int(frame)
            let a = samples[i], b = samples[min(i + 1, samples.count - 1)]
            let fraction = frame - Float(i)
            if let hemScale {
                let h = hemScale[i] + (hemScale[min(i+1, samples.count-1)] - hemScale[i]) * fraction
                var cloth = matrix_identity_float4x4
                cloth.columns.1.y = h
                cloth.columns.3.y = pivot.y * (1-h)
                return cloth
            }
            let rotation = simd_slerp(a.rotation, b.rotation, fraction)
            let delta = a.offset + (b.offset - a.offset) * fraction
            var matrix = simd_float4x4(rotation)
            let scale: Float
            if let sizes = uniformScale {
                scale = sizes[i] + (sizes[min(i+1, sizes.count-1)] - sizes[i]) * fraction
                matrix.columns.0 *= scale
                matrix.columns.1 *= scale
                matrix.columns.2 *= scale
            } else {
                scale = 1
            }
            matrix.columns.3 = SIMD4(delta + (pivot - rotation.act(pivot) * scale), 1)
            return matrix
        }
    }

    let fps: Int
    let focus: SIMD3<Float>
    let radius: Float
    let still: Int
    let tracks: [Track]
    let heroine: ChapterTake?
    let soles: [ChapterFooting]?
    /// Prop and wrist tracks on the same ambient cycle share a sample.
    /// They must be rigid, closed and independent of the chapter clock.
    let ambientTracks: [Int]?
    let regrowth: [Int]?

    private func validateTransfer(route: CangyunWalkRoute?, count: Int) throws {
        let departure = "Crystal | departure", arrival = "Crystal | return"
        let pair = tracks.filter { $0.uniformScale != nil }
        if let route, (route.id == .crystalCrossing) != !pair.isEmpty {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        guard !pair.isEmpty else { return }
        guard count == 481, still == 0, Set(pair.map(\.name)) == [departure, arrival] else {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        for track in pair {
            let leaves = track.name == departure
            let window: SIMD4<Float> = leaves ? [0, 0, 7.25, 7.375] : [9.875, 10, 20, 20]
            guard track.hemScale == nil, track.appearance == window,
                  let sizes = track.uniformScale, sizes.count == count,
                  sizes.allSatisfy({ (0.067...1.00001).contains($0) }) else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
            // The second copy contracts while completely hidden. A visible
            // reversal or a one-frame swap would make the transfer jump.
            for i in sizes.indices {
                let expected: Float?
                if leaves {
                    expected = i <= 156 ? 1 : (i >= 177 ? 0.071 : nil)
                } else {
                    expected = i <= 177 || i >= 261 ? 1 : ((204...237).contains(i) ? 0.071 : nil)
                }
                if let expected, abs(sizes[i] - expected) > 0.00001 {
                    throw CangyunRuntimeScene.LoadError.invalidAsset
                }
                if i == 0 { continue }
                let step = sizes[i] - sizes[i-1]
                guard abs(step) <= 0.08, (leaves || i <= 237 ? step <= 0.00001 : step >= -0.00001)
                else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            }
        }
    }

    private func validateCycles(route: CangyunWalkRoute?) throws {
        let kitchen = tracks.indices.filter { tracks[$0].name.hasPrefix("Kitchen | ") }
        let pond = tracks.indices.filter { tracks[$0].name.hasPrefix("Carp | ") }
        guard kitchen.isEmpty || pond.isEmpty else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        if let route {
            guard (route.id == .soulVisit) == !kitchen.isEmpty, (route.id == .quietReply) == !pond.isEmpty
            else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        }
        let channels = kitchen + pond
        guard !channels.isEmpty else {
            guard ambientTracks == nil else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            return
        }
        guard channels == ambientTracks, channels.count < tracks.count else {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        for index in channels {
            let track = tracks[index]
            guard track.hemScale == nil, track.appearance == nil,
                  let first = track.samples.first, let last = track.samples.last,
                  simd_distance(first.offset, last.offset) < 0.0001,
                  min(simd_distance(first.rotation.vector, last.rotation.vector),
                      simd_distance(first.rotation.vector, -last.rotation.vector)) < 0.0001 else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
        }
    }

    var omen: Int? { tracks.firstIndex { $0.name == DeckApproach.carrier } }

    var flame: Int? { tracks.firstIndex { $0.name == "Fenkong | flame" } }

    var cabin: Int? {
        tracks.firstIndex { $0.name == "Transport | flight" }
    }

    func validate(duration: Float, used: Set<Int>, route: CangyunWalkRoute? = nil) throws {
        guard fps == 24, simd_length(focus) < 1_000, (0.1...150).contains(radius),
              (1...64).contains(tracks.count), Set(tracks.map(\.name)).count == tracks.count,
              Set(tracks.indices) == used, let count = tracks.first?.samples.count,
              (2...961).contains(count), (0..<count).contains(still),
              abs(duration * Float(fps) - Float(count-1)) <= 0.5 else {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        if count > ChapterReplay.maximumTakeSamples {
            guard let route, let cue = ChapterPerformance.cue(for: route.id),
                  cue.action == .sequence, cue.duration == duration, !cue.cycles,
                  cue.intermissions.count == 1 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            let acts = try cue.intervals(fps: fps, sampleCount: count)
            guard acts.count == 2, acts.allSatisfy({ $0.frames.count <= ChapterReplay.maximumTakeSamples })
            else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        }
        if let route, [.yaochiGarden, .yaochiElixir, .soulLamp, .partingBank, .returningFlame, .mutedJade, .rainStag].contains(route.id), soles == nil {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        if route?.id == .greyOmen { try DeckApproach.validate(self) }
        if route?.id == .returningFlame {
            guard let flame, let window = tracks[flame].appearance, window.z == 9.25,
                  window.w < 9.45 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        }
        if route?.id == .arrayEdge { try RidgeCast.check(tracks) }
        try validateCycles(route: route)
        try validateTransfer(route: route, count: count)
        try validateRegrowth(for: route)
        if let soles { try ChapterFooting.validate(soles, tracks: tracks, route: route) }
        for track in tracks {
            guard (1...128).contains(track.name.utf8.count), simd_length(track.pivot) <= 1_000,
                  track.samples.count == count else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            if let lengths = track.hemScale {
                guard lengths.count == count, abs(lengths[still]-1) < 0.0001,
                      lengths.allSatisfy({ (0.22...1.18).contains($0) }),
                      track.samples.allSatisfy({
                          simd_length($0.offset) < 0.00001 && simd_length($0.rotation.imag) < 0.00001
                      }) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            }
            if let a = track.appearance {
                guard a.x >= 0, a.x <= a.y, a.y < a.z, a.z <= a.w, a.w <= duration,
                      a.x < a.y || a.x == 0, a.z < a.w || a.w == duration else {
                    throw CangyunRuntimeScene.LoadError.invalidAsset
                }
            }
            let reference = track.samples[still]
            guard simd_length(reference.offset) < 0.0001, abs(reference.rotation.real) > 0.99999 else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
        }
    }

    /// The mathematical sampler can interpolate a half turn. An authored
    /// 24 Hz walk must also pass the same continuity check as the exporter.
    /// Use |dot| because q and -q encode the same orientation.
    func validatePlayback() throws {
        for track in tracks {
            for (from, to) in zip(track.samples, track.samples.dropFirst()) {
                let cosine = abs(simd_dot(from.rotation.vector, to.rotation.vector))
                guard cosine > Float(0.5).squareRoot() else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            }
        }
    }

    /// Validated on load, sampled once per presentation and shared by both passes.
    func sampleFrame(seconds: Float) -> Float {
        let last = Float(tracks[0].samples.count - 1)
        return min(last, max(0, seconds * Float(fps)))
    }

    /// The visitor can watch a cook before triggering the chapter. Only
    /// the whitelisted rigid joints wrap. Use the original Double clock so
    /// a long session cannot lose the fractional part of a film tick.
    func pose(seconds: Float, ambience: Double? = nil) -> [simd_float4x4] {
        let chapter = sampleFrame(seconds: seconds)
        var result = tracks.map { $0.matrix(at: chapter) }
        if let ambientTracks, let ambience {
            let period = Double(tracks[0].samples.count - 1) / Double(fps)
            let cycle = Float(ambience.truncatingRemainder(dividingBy: period)) * Float(fps)
            for index in ambientTracks {
                result[index] = tracks[index].matrix(at: cycle)
            }
        }
        return result
    }
}
