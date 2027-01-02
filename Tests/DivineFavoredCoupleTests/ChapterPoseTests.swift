import GameKernel
import Metal
import simd
import XCTest
@testable import DivineFavoredCoupleApp

/// Read the actual dynamic depth texture after presentation. A working
/// colour pass alone cannot prove that the same vertices cast the shadow.
struct ChapterDepthReadback {
    let texture: MTLTexture
    let queue: MTLCommandQueue
    let row: Int
    let pixels: MTLBuffer

    init(_ texture: MTLTexture) throws {
        self.texture = texture
        XCTAssertEqual(texture.pixelFormat, .depth32Float)
        queue = try XCTUnwrap(texture.device.makeCommandQueue())
        row = texture.width * MemoryLayout<Float>.stride
        pixels = try XCTUnwrap(texture.device.makeBuffer(length: row * texture.height, options: .storageModeShared))
    }

    func read() throws -> [Float] {
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let blit = try XCTUnwrap(command.makeBlitCommandEncoder())
        blit.copy(from: texture, sourceSlice: 0, sourceLevel: 0, sourceOrigin: .init(x: 0, y: 0, z: 0),
                  sourceSize: .init(width: texture.width, height: texture.height, depth: 1),
                  to: pixels, destinationOffset: 0, destinationBytesPerRow: row,
                  destinationBytesPerImage: row * texture.height)
        blit.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        if let error = command.error { throw error }
        XCTAssertEqual(command.status, .completed)
        let depth = UnsafeRawBufferPointer(start: pixels.contents(), count: pixels.length)
        return Array(depth.bindMemory(to: Float.self))
    }
}

extension ChapterWalkTests {
    /// Turn the shape keys off, leaving all joint transforms, lights,
    /// clocks, geometry and camera unchanged. Read the active and idle
    /// regions of the same Metal buffer during each performance.
    func verifyIndependentShapes(scene: CangyunRuntimeScene, state: RenderState, route: CangyunWalkRoute,
                            present: Present) throws {
        let morph = try XCTUnwrap(scene.morph)
        let dialogue = route.id == .intercept || route.id == .auction
        let audience = route.id == .twoLamps
        let rounds = route.id == .fourPatients
        let crossing = route.id == .crystalCrossing
        let primary = try XCTUnwrap(dialogue ? morph.companionExpression : morph.cloth)
        let lips = try XCTUnwrap(morph.expression)
        XCTAssertNotEqual(primary.joint, lips.joint)
        let restFrame: Float = rounds ? 0 : (audience ? 222 : (dialogue ? 180 : 174))
        let atRest = morph.uniform(at: restFrame)
        XCTAssertEqual([atRest.primary.z, atRest.primary.w, atRest.secondary.z, atRest.secondary.w], [0, 0, 0, 0])
        // Packing order is independent of the vertex order of the scene.
        if audience {
            let elder = try XCTUnwrap(morph.companionExpression)
            XCTAssertEqual(Set([primary.joint, elder.joint, lips.joint]).count, 3)
            XCTAssertEqual(atRest.secondary, elder.uniform(at: restFrame))
            XCTAssertEqual(atRest.tertiary, lips.uniform(at: restFrame))
            XCTAssertEqual([atRest.tertiary.z, atRest.tertiary.w], [0, 0])
        } else if dialogue {
            XCTAssertLessThan(atRest.primary.x, atRest.secondary.x)
        } else {
            XCTAssertLessThan(atRest.secondary.x, atRest.primary.x)
        }
        if crossing {
            let pull = try XCTUnwrap(morph.grip)
            XCTAssertEqual(Set([primary.joint, lips.joint, pull.joint]).count, 3)
            XCTAssertEqual(atRest.tertiary, pull.uniform(at: restFrame))
            XCTAssertEqual([atRest.tertiary.z, atRest.tertiary.w], [0, 0])
        } else if !audience {
            XCTAssertEqual(atRest.tertiary, .zero)
        }
        var points = Int(atRest.primary.y + atRest.secondary.y + atRest.tertiary.y)
        XCTAssertEqual(morph.responses.count, rounds ? 4 : 0)
        for channel in morph.responses {
            XCTAssertEqual(Int(channel.base), points)
            points += Int(channel.uniform(at: restFrame).y)
        }
        XCTAssertEqual(morph.buffer.length, points * 64)
        let rigid = CangyunRuntimeScene(
            walkway: route, vertices: scene.vertices, indices: scene.indices,
            materials: scene.materials, parts: scene.parts, batches: scene.batches,
            hasTrainingDummy: scene.hasTrainingDummy, daylight: scene.daylight,
            inspections: scene.inspections, mirror: scene.mirror, faceGuard: scene.faceGuard,
            morph: nil, river: scene.river, lamp: scene.lamp)
        var light = state.godRayState
        light.enabled = false
        let reader = try ChapterDepthReadback(XCTUnwrap((dialogue || audience || rounds) ? scene.daylight.actorMap : scene.daylight.actorDetailMap))
        let wide = try ChapterDepthReadback(XCTUnwrap(scene.daylight.actorMap))
        let motion = try XCTUnwrap(scene.daylight.motion)
        enum Slot: Int, CaseIterable { case primary, secondary, tertiary }
        func compare(_ name: String, _ view: View, time: Float, camera: CameraPose, slot: Slot,
                     gripping: Bool = false) throws {
            let stage = try placed(view, on: route)
            var event = stage.performance
            event.advance(distance: view.distance, seconds: Double(time))
            let figure = stage.prepareCharacter(in: state, scene: scene, time: 4, seconds: 0)
            func shot(_ world: CangyunRuntimeScene, _ suffix: String) throws -> ([UInt8], [Float]) {
                let frame = WorldFrame(ordinal: 107, interval: 1.0 / 24, ambienceSeconds: 0, ambienceTime: 4,
                                       figure: figure, camera: camera, projection: .outdoor, scene: world,
                                       godRays: light, reduceMotion: false, performance: event)
                let actor = JourneyActor(motion: motion, morph: world.morph, frame: frame, sun: scene.daylight.direction)
                if world.morph != nil {
                    let ranges = [actor.weights.primary, actor.weights.secondary, actor.weights.tertiary]
                    for range in Slot.allCases {
                        let channel = ranges[range.rawValue]
                        if range == slot {
                            XCTAssertGreaterThan(max(channel.z, channel.w), 0.96)
                        } else if gripping && range == .tertiary {
                            XCTAssertEqual([channel.z, channel.w], [0, 1])
                        } else {
                            XCTAssertEqual([channel.z, channel.w], [0, 0])
                        }
                    }
                }
                let surface = try present(frame, name + "_" + suffix, nil)
                return (surface, try reader.read())
            }
            let fixed = try shot(rigid, "rigid")
            let shaped = try shot(scene, "active")
            let large = try wide.read()
            let repeated = try shot(scene, "repeat")
            XCTAssertTrue(shaped.1 == repeated.1)
            XCTAssertTrue(large == (try wide.read()))
            XCTAssertTrue(large.contains { $0 < 1 })
            func difference(_ a: [UInt8], _ b: [UInt8]) -> Int {
                stride(from: 0, to: a.count, by: 4).reduce(into: 0) { count, i in
                    if (0..<3).contains(where: { abs(Int(a[i + $0]) - Int(b[i + $0])) > 6 }) { count += 1 }
                }
            }
            let colour = difference(shaped.0, fixed.0)
            let depth = zip(shaped.1, fixed.1).filter { abs($0 - $1) > 0.000001 }.count
            print(name, "· pixels", colour, "· shadow samples", depth)
            XCTAssertGreaterThan(colour, 80 + 5 * difference(shaped.0, repeated.0))
            XCTAssertGreaterThan(depth, 0)
        }
        if crossing {
            // A checkpoint at the door is the start of the second take.
            // Use local time for the restored visitor and assert the exact
            // scene time, including the intermission, before comparison.
            let view: View = (1.11, 105.71, 1.431, -0.271)
            let start = try XCTUnwrap(try placed(view, on: route).performance.age)
            XCTAssertEqual(start, 9.5)
            let seat = try XCTUnwrap(scene.daylight.seatedVertices)
            let fitted = try XCTUnwrap(motion.heroine?.costume)
            let url = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.native", withExtension: "json"))
            let bytes = try fitted.fittedVertices(manifestURL: url)
            XCTAssertEqual(seat.length, bytes.count)
            XCTAssertEqual(Data(bytes: seat.contents(), count: seat.length), bytes)
            let floor = CameraPose(eye: [2.231, 19.631, -105.391],
                                   target: [3.431, 19.397, -106.117], fieldOfView: 40.37)
            try compare("QuietStep", view, time: 359.0 / 24 - start, camera: floor, slot: .primary,
                        gripping: true)
            // Isolate the fingers while the soles are still planted, then
            // the travelling folds with the fingers back in their rest pose.
            let hand = CameraPose(eye: [3.431, 20.241, -106.19],
                                  target: [3.987, 20.127, -106.81], fieldOfView: 21.3)
            try compare("DoorGrip", view, time: 325.0 / 24 - start, camera: hand, slot: .tertiary)
            let free = CameraPose(eye: [2.173, 19.531, -104.133],
                                  target: [3.451, 19.397, -105.133], fieldOfView: 38.37)
            try compare("FreeStep", view, time: 418.0 / 24 - start, camera: free, slot: .primary)
            let reply = CameraPose(eye: [3.173, 20.437, -102.971],
                                   target: [3.491, 20.429, -103.53], fieldOfView: 19.713)
            try compare("OldFriend", view, time: 473.0 / 24 - start, camera: reply, slot: .secondary)
            return
        }
        if rounds {
            let view: View = (1.071, 30.137, 1.157, -0.171)
            let floor = CameraPose(eye: [2.91, 9.847, -29.173],
                                   target: [4.031, 9.861, -30.271], fieldOfView: 41)
            try compare("Bedside", view, time: 51.0 / 24, camera: floor, slot: .primary)
            let ticks = [33, 95, 157, 219, 265, 327, 389, 451]
            for (visit, tick) in ticks.enumerated() {
                let bed = min(visit, ticks.count - visit - 1)
                let response = try XCTUnwrap(morph.responses.first(where: { $0.purpose == .swallow(bed) }))
                for f in [Float(tick) - 0.5, Float(tick), Float(tick) + 0.5] {
                    let selected = morph.uniform(at: f)
                    XCTAssertEqual(selected.bases.z, response.base)
                    XCTAssertEqual(selected.tertiary, response.uniform(at: f))
                }
                let z = -Float(29.9535) - Float(bed) * Float(1.173)
                let camera = CameraPose(eye: [4.873, 10.837, z + 0.537],
                                        target: [4.717, 10.383, z], fieldOfView: 17.137)
                try compare("Intake\(visit + 1)", view, time: Float(tick) / 24, camera: camera, slot: .tertiary)
            }
            let physician = CameraPose(eye: [5.131, 10.947, -29.134],
                                       target: [4.197, 10.817, -30.024], fieldOfView: 20.17)
            try compare("Treatment", view, time: 472.0 / 24, camera: physician, slot: .secondary)
            return
        }
        if audience {
            // Each comparison isolates one channel at a fixed pose. The faces
            // are active on opposite sides of the same third-range offset.
            let floor = CameraPose(eye: [3.417, 17.117, -18.517],
                                   target: [4.917, 16.91, -19.317], fieldOfView: 37)
            let elder = CameraPose(eye: [4.071, 17.541, -16.013],
                                   target: [4.517, 17.451, -15.547], fieldOfView: 24.3)
            let mistress = CameraPose(eye: [4.417, 17.951, -17.713],
                                      target: [4.861, 17.971, -18.239], fieldOfView: 23.3)
            let view: View = (0.73, 17.431, 1.47, -0.073)
            try compare("SeatFold", view, time: 0.083, camera: floor, slot: .primary)
            try compare("BareReply", view, time: 13.5, camera: elder, slot: .secondary)
            try compare("Demand", view, time: 238.0 / 24, camera: mistress, slot: .tertiary)
            return
        }
        if route.id == .auction {
            let chen = CameraPose(eye: [3.743, 19.062, 0.698], target: [4.23, 18.92, 1.131], fieldOfView: 16.3)
            let bidder = CameraPose(eye: [5.612, 19.157, -0.497], target: [6.012, 18.91, -0.967], fieldOfView: 15.7)
            try compare("Offer", (0.13, -7.713, 1, 0), time: 2.75, camera: chen, slot: .secondary)
            try compare("Objection", (0.13, 5.71, 2.03, 0), time: 200.0 / 24, camera: bidder, slot: .primary)
            return
        }
        if route.id == .intercept {
            let courier = CameraPose(eye: [3.5, 11.751, -0.437], target: [3.751, 11.668, 0.109], fieldOfView: 15.7)
            let listener = CameraPose(eye: [3.588, 11.669, -2.061], target: [3.471, 11.613, -2.519], fieldOfView: 14.3)
            try compare("Courier", (0.1, -4.33, 0.54, 0), time: 1, camera: courier, slot: .primary)
            try compare("Question", (0.1, 1, 1.43, 0), time: 4.125, camera: listener, slot: .secondary)
            try compare("Answer", (0.1, 6.71, 2.39, 0), time: 58.0 / 24, camera: listener, slot: .secondary)
            return
        }
        let hem = CameraPose(eye: [1.97, 8.161, 22.02], target: [3.62, 7.998, 22.341], fieldOfView: 46)
        try compare("Departure", (0.96, -21.71, 1.44, -0.31), time: 75.0 / 24, camera: hem, slot: .primary)
        let face = try XCTUnwrap(scene.inspections["roving_healers.venom"]?.reference)
        try compare("Diagnosis", (0.84, 14.72, 0.38, -0.12), time: 4.75, camera: face, slot: .secondary)
    }

    /// Move only the skin around the same two bone poses. Each comparison
    /// looks across the flight axis at the lower robe of one fighter.
    func verifyDuelCloth(scene: CangyunRuntimeScene, state: RenderState, route: CangyunWalkRoute,
                         present: Present) throws {
        let motion = try XCTUnwrap(scene.daylight.motion)
        let morph = try XCTUnwrap(scene.morph)
        let chase = try XCTUnwrap(morph.cloth)
        let retreat = try XCTUnwrap(morph.companionCloth)
        XCTAssertNil(morph.expression)
        XCTAssertNotEqual(chase.joint, retreat.joint)
        let rest = morph.uniform(at: 442)
        XCTAssertEqual([rest.primary.z, rest.primary.w, rest.secondary.z, rest.secondary.w], [0, 0, 0, 0])
        XCTAssertEqual(morph.buffer.length, Int(rest.primary.y + rest.secondary.y) * 64)
        let rigid = CangyunRuntimeScene(
            walkway: route, vertices: scene.vertices, indices: scene.indices,
            materials: scene.materials, parts: scene.parts, batches: scene.batches,
            hasTrainingDummy: scene.hasTrainingDummy, daylight: scene.daylight,
            inspections: scene.inspections, mirror: scene.mirror, faceGuard: scene.faceGuard,
            morph: nil, river: scene.river, lamp: scene.lamp)
        var light = state.godRayState
        light.enabled = false
        let reader = try ChapterDepthReadback(XCTUnwrap(scene.daylight.actorDetailMap))
        let view: View = (3.131, 43.83, 2.27, 0.18)
        let stage = try placed(view, on: route)
        let figure = stage.prepareCharacter(in: state, scene: scene, time: 4, seconds: 0)
        let samples = [("Pursuit", chase, 378), ("Retreat", retreat, 413)]
        for (name, garment, tick) in samples {
            let age = Float(tick) / 24
            var event = stage.performance
            let start = try XCTUnwrap(event.age)
            event.advance(distance: view.distance, seconds: Double(tick) / 24 - Double(start))
            XCTAssertEqual(try XCTUnwrap(event.age), age, accuracy: 0.0001)
            let transform = motion.pose(seconds: age)[garment.joint]
            let centre = transform * SIMD4(garment.pivot + [0, 0.537, 0], 1)
            let aim = SIMD3(centre.x, centre.y, centre.z)
            let camera = CameraPose(eye: aim + [-1.973, 0.34, -2.173], target: aim, fieldOfView: 28)
            func shot(_ world: CangyunRuntimeScene, _ suffix: String) throws -> ([UInt8], [Float]) {
                let frame = WorldFrame(ordinal: tick, interval: 1.0 / 24, ambienceSeconds: 0, ambienceTime: 4,
                                       figure: figure, camera: camera, projection: .outdoor, scene: world,
                                       godRays: light, reduceMotion: false, performance: event)
                let actor = JourneyActor(motion: motion, morph: world.morph, frame: frame, sun: scene.daylight.direction)
                if world.morph != nil {
                    let active = garment.joint == chase.joint ? actor.weights.primary : actor.weights.secondary
                    XCTAssertGreaterThan(max(active.z, active.w), 0.99)
                    XCTAssertGreaterThan(abs(actor.weights.primary.z - actor.weights.secondary.z)
                                         + abs(actor.weights.primary.w - actor.weights.secondary.w), 0.09)
                }
                return (try present(frame, name + "_" + suffix, nil), try reader.read())
            }
            let fixed = try shot(rigid, "rigid")
            let shaped = try shot(scene, "active")
            let repeated = try shot(scene, "repeat")
            XCTAssertTrue(shaped.1 == repeated.1)
            let colour = zip(shaped.0, fixed.0).filter { abs(Int($0) - Int($1)) > 6 }.count
            let noise = zip(shaped.0, repeated.0).filter { abs(Int($0) - Int($1)) > 6 }.count
            let depth = zip(shaped.1, fixed.1).filter { abs($0 - $1) > 0.000001 }.count
            print(name, "· channels", colour, "· repeat", noise, "· shadow samples", depth)
            XCTAssertLessThan(noise, 9)
            XCTAssertGreaterThan(colour, 120 + 5 * noise)
            XCTAssertGreaterThan(depth, 0)
        }
    }

    func verifyKitchen(scene: CangyunRuntimeScene, state: RenderState, route: CangyunWalkRoute,
                       present: Present) throws {
        let stage = try placed((-0.74, -12.37, 1.31, -0.15), on: route)
        let camera = try XCTUnwrap(scene.inspections["soul_visit.kitchen"]?.reference)
        let reader = try ChapterDepthReadback(XCTUnwrap(scene.daylight.actorDetailMap))
        let motion = try XCTUnwrap(scene.daylight.motion)
        let indices = Set(try XCTUnwrap(motion.ambientTracks))
        XCTAssertNil(stage.performance.age)
        var light = state.godRayState
        light.enabled = false
        let figure = stage.prepareCharacter(in: state, scene: scene, time: 0, seconds: 0)
        func shot(_ time: Double, _ label: String, reduced: Bool = false) throws -> ([simd_float4x4], [Float]) {
            let frame = WorldFrame(ordinal: 112, interval: 1.0 / 60, ambienceSeconds: 0, ambienceTime: time,
                                   figure: figure, camera: camera, projection: .outdoor, scene: scene,
                                   godRays: light, reduceMotion: reduced, performance: stage.performance)
            _ = try present(frame, "Kitchen_" + label, nil)
            let actor = JourneyActor(motion: motion, morph: scene.morph, frame: frame, sun: scene.daylight.direction)
            return (actor.pose, try reader.read())
        }
        let initial = try shot(0, "initial")
        let busy = try shot(3.107, "stir")
        let held = try shot(3.107, "held")
        let quiet = try shot(1.35, "quiet", reduced: true)
        let quietAgain = try shot(8.61, "quietAgain", reduced: true)
        let moving = Set(initial.0.indices.filter { !simd_equal(initial.0[$0], busy.0[$0]) })
        XCTAssertFalse(moving.isEmpty)
        XCTAssertTrue(moving.isSubset(of: indices))
        XCTAssertTrue(busy.1 == held.1)
        XCTAssertTrue(quiet.1 == quietAgain.1)
        let depth = zip(initial.1, busy.1).filter { abs($0 - $1) > 0.000001 }.count
        print("Kitchen · changing tracks", moving.count, "· shadow samples", depth)
        XCTAssertGreaterThan(depth, 20)
    }
}
