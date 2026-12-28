import Foundation
import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class CrystalTransferTests: XCTestCase {
    private func motion() throws -> JourneyMotion {
        struct Packet: Decodable { let motion: JourneyMotion }
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "crystal_crossing.runtime", withExtension: "json"))
        return try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion
    }

    func testTheOnlyTwoScaledJointsKeepTheSameContactEvenAtHalfTicks() throws {
        let clip = try motion()
        let route = try CangyunWalkRoute.load(.crystalCrossing)
        let used = Set(clip.tracks.indices)
        try clip.validate(duration: 20, used: used, route: route)
        let other = try CangyunWalkRoute.load(.oneUse)
        XCTAssertThrowsError(try clip.validate(duration: 20, used: used, route: other))
        let outbound = try XCTUnwrap(clip.tracks.first { $0.name == "Crystal | departure" })
        let back = try XCTUnwrap(clip.tracks.first { $0.name == "Crystal | return" })
        XCTAssertEqual(clip.tracks.filter { $0.uniformScale != nil }.count, 2)
        let still = SIMD4(outbound.pivot, Float(1))
        let contact = SIMD4<Float>(4.81, 14.06639, -6.154, 1)
        let palm = try XCTUnwrap(clip.tracks.first { $0.name == "Chen | arm -1 | wrist" })
        let local = palm.matrix(at: 261).inverse * (back.matrix(at: 261) * SIMD4(back.pivot, 1))
        for tick in 0...960 {
            let frame = Float(tick) / 2
            let time = frame / 24
            let before = outbound.coverage(at: time)
            let after = back.coverage(at: time)
            XCTAssertEqual(before * after, 0)
            if 7.375...9.875 ~= time { XCTAssertEqual(before + after, 0) }
            if tick < 312 { continue }
            let pose = outbound.matrix(at: frame)
            XCTAssertLessThan(simd_distance(pose * still, contact), 0.00005)
            if tick <= 354 {
                let fraction = (frame - 156) / 21
                let scale = 1 - 0.929 * fraction * fraction * (3 - 2 * fraction)
                for column in [pose.columns.0, pose.columns.1, pose.columns.2] {
                    XCTAssertEqual(simd_length(column), scale, accuracy: 0.0017)
                }
            }
            if tick >= 522 {
                let current = back.matrix(at: frame) * SIMD4(back.pivot, 1)
                XCTAssertLessThan(simd_distance(current, palm.matrix(at: frame) * local), 0.0003)
            }
        }
    }

    func testTheDoorGripHasTwoDistinctPosesAndStaysLockedThroughTheWholeStroke() throws {
        struct Packet: Decodable {
            let grip: JourneyMorph.Binding
            let motion: JourneyMotion
        }
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "crystal_crossing.runtime", withExtension: "json"))
        let clip = try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url))
        let grip = clip.grip
        let fps = clip.motion.fps
        XCTAssertEqual(JourneyMorph.Purpose.grip(for: .crystalCrossing), .doorPull)
        XCTAssertEqual(clip.motion.tracks[grip.track].name, JourneyMorph.Purpose.doorPull.joint)
        try grip.validatePull(fps: fps)
        XCTAssertThrowsError(try grip.validatePull(fps: 25))
        func altered(_ curve: [SIMD2<Float>]) -> JourneyMorph.Binding {
            .init(track: grip.track, firstVertex: grip.firstVertex, vertexCount: grip.vertexCount,
                  targets: grip.targets, weights: curve)
        }
        // A complete, smooth, but late grip is still wrong at the handle.
        let late = altered([.zero] + Array(grip.weights.dropLast()))
        try late.validateGrip(fps: fps)
        XCTAssertThrowsError(try late.validatePull(fps: fps))
        let short = altered(Array(grip.weights.dropLast()))
        XCTAssertThrowsError(try short.validatePull(fps: fps))
        var slipping = grip.weights
        slipping[351] = [0.11, 0.89]
        try altered(slipping).validateGrip(fps: fps)
        XCTAssertThrowsError(try altered(slipping).validatePull(fps: fps))

        let wrist = clip.motion.tracks[grip.track]
        let door = try XCTUnwrap(clip.motion.tracks.first { $0.name == "Stillness | door" })
        func relative(_ t: Float) -> simd_float4x4 {
            door.matrix(at: t).inverse * wrist.matrix(at: t)
        }
        let fixed = relative(324)
        for half in 648...762 {
            let current = relative(Float(half) / 2)
            for i in 0..<4 {
                XCTAssertLessThan(simd_distance(current[i], fixed[i]), 0.0001)
            }
        }
    }

    func testTheVisitorCanStopInThePassageOrRestoreAtTheDoor() throws {
        var journey = ChapterPerformance(route: .crystalCrossing)
        journey.advance(distance: 5, seconds: 0.1)
        journey.advance(distance: 6, seconds: 30)
        XCTAssertEqual(journey.age, 9.5)
        journey.advance(distance: 94, seconds: 35)
        XCTAssertEqual(journey.age, 9.5)
        XCTAssertEqual(journey.phase(reduceMotion: true)?.originAndAge.w, 6.5)
        var resumed = ChapterPerformance(route: .crystalCrossing)
        resumed.advance(distance: 100, seconds: 0.1)
        XCTAssertEqual(journey.age, resumed.age)
        journey.advance(distance: 100, seconds: 1.5)
        resumed.advance(distance: 100, seconds: 1.5)
        XCTAssertEqual(journey.age, 11)
        XCTAssertEqual(journey.age, resumed.age)
        XCTAssertEqual(resumed.phase(reduceMotion: true)?.originAndAge.w, 20)
        journey.advance(distance: 89, seconds: 30)
        XCTAssertEqual(journey.age, 20)
    }

    func testMeditationRequiresBreathingAndASeatedWardrobeOnlyInThisRoom() throws {
        let shot = try XCTUnwrap(motion().heroine)
        try shot.validate(expecting: .meditation)
        XCTAssertEqual(shot.sample(at: 35)?.frame, 480)
        XCTAssertEqual(shot.sample(at: 35)?.influence, 1)
        var missing = shot
        missing.costume = nil
        XCTAssertThrowsError(try missing.validate(expecting: .meditation))
        func reject(_ edit: (inout [[CharacterRigAnimation.Transform]]) -> Void) {
            var frames = shot.clip.frames
            edit(&frames)
            let changed = ChapterTake(origin: shot.origin, facing: shot.facing, rigSHA256: shot.rigSHA256,
                                      clip: .init(name: shot.clip.name, fps: 24, frames: frames), costume: shot.costume)
            XCTAssertThrowsError(try changed.validate(expecting: .meditation))
        }
        reject { $0[120] = $0[30] }
        reject { $0 = Array(repeating: $0[0], count: $0.count) }
        reject { $0[243][0] = .init(translation: [0, 0.311, 0], rotation: [0, 0, 0, 1]) }
    }

    func testMaskMembershipSourceDigestsAndUntouchedVertexFields() throws {
        let patches = try XCTUnwrap(motion().heroine?.costume)
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.native", withExtension: "json"))
        let source = try JSONDecoder().decode(CharacterNativePackage.self, from: Data(contentsOf: url))
        let raw = try source.vertices.read(in: url.deletingLastPathComponent())
        let fitted = try patches.fittedVertices(manifestURL: url)
        XCTAssertEqual(fitted.count, raw.count)
        XCTAssertNotEqual(fitted, raw)
        var restored = fitted
        // Undo exactly the three Float3 fields in each named correction.
        // The other channels, alignment words and all skin must be identical.
        patches.correctives.withUnsafeBytes { (changes: UnsafeRawBufferPointer) in
            raw.withUnsafeBytes { (sourceBytes: UnsafeRawBufferPointer) in
                restored.withUnsafeMutableBytes { (target: UnsafeMutableRawBufferPointer) in
                    for base in stride(from: 0, to: changes.count, by: 40) {
                        let index = Int(changes.loadUnaligned(fromByteOffset: base, as: UInt32.self))
                        for offset in [0, 16, 32] {
                            let start = index * source.vertexStride + offset
                            let range = start..<(start + 12)
                            target[range].copyBytes(from: sourceBytes[range])
                        }
                    }
                }
            }
        }
        XCTAssertEqual(restored, raw)
        var outside = patches.correctives
        outside.replaceSubrange(0..<4, with: [UInt8](repeating: 0, count: 4))
        for checksum in [patches.sha256, CharacterNativePackage.File.hash(outside)] {
            let changed = SeatedCostume(vertexSHA256: patches.vertexSHA256, indexSHA256: patches.indexSHA256,
                                        sha256: checksum, correctives: outside)
            XCTAssertThrowsError(try changed.fittedVertices(manifestURL: url))
        }
        let unrelated = SeatedCostume(vertexSHA256: patches.indexSHA256, indexSHA256: patches.indexSHA256,
                                      sha256: patches.sha256, correctives: patches.correctives)
        XCTAssertThrowsError(try unrelated.fittedVertices(manifestURL: url))
        XCTAssertEqual(try source.vertices.read(in: url.deletingLastPathComponent()), raw)
    }
}
