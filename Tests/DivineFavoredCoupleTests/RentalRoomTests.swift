import AVFoundation
import GameKernel
import SceneKit
import SwiftUI
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class RentalRoomTests: XCTestCase {
    func testBothWaysOfWatchingSupperFollowTheOriginalSaveDecisions() throws {
        let firstActions: [RentalAction] = [.turnOffTV, .liftPhone, .showHome, .openGame, .mendRoof, .lookAtTable]
        for choice in [RentalAction.turnUpVolume, .watchChopsticks] {
            var progress = NarrativeProgress()
            var moment = RentalMoment.resuming(progress)
            func take(_ action: RentalAction) throws {
                let next = try XCTUnwrap(moment.applying(action))
                if let checkpoint = action.checkpoint {
                    try progress.advance(with: checkpoint, impression: action.impression)
                }
                moment = next
                XCTAssertNil(moment.applying(action), "A repeated input advanced the following shot")
            }
            XCTAssertNil(moment.applying(.openGame))
            for action in firstActions { try take(action) }
            XCTAssertEqual(moment.actions, [.turnUpVolume, .watchChopsticks])
            try take(choice)
            XCTAssertEqual(moment, .reply(try XCTUnwrap(choice.impression)))
            try take(.hearOutside)
            try take(.sendWarning)
            XCTAssertEqual(moment, .warning)
            XCTAssertTrue(moment.actions.isEmpty)
            XCTAssertEqual(moment.line(impression: choice.impression)?.voice, .chen)
            // Once the warning finishes, Li replies before Chen can put the handset down.
            moment = .safe
            for action in [RentalAction.answerDoor, .unwrap, .keepCharm] { try take(action) }
            XCTAssertEqual(progress.decisions, NarrativeProgress.Decision.allCases)
            XCTAssertEqual(progress.firstImpression, choice.impression)
            XCTAssertEqual(moment, .memory)
        }
    }

    func testEveryPriorSavePrefixResumesAtItsNextPhysicalInteraction() throws {
        let starts: [RentalMoment] = [.television, .leak, .repaired, .wolves, .landing, .memory]
        var progress = NarrativeProgress()
        for (index, start) in starts.enumerated() {
            let disk = try JSONEncoder().encode(progress)
            XCTAssertEqual(RentalMoment.resuming(try JSONDecoder().decode(NarrativeProgress.self, from: disk)), start)
            if let next = progress.nextDecision { try progress.advance(with: next) }
            XCTAssertEqual(progress.decisions.count, min(index + 1, 5))
        }
    }

    func testPlayableShotsUseTheirAuthoredLensAndGeometry() throws {
        let stages = try Dictionary(uniqueKeysWithValues: RainStageSet.allCases.map { ($0, try RainSet($0)) })
        for moment: RentalMoment in [.television,.balance,.home,.leak,.repaired,.meal,.reply(.voice),.reply(.gesture),
                                     .wolves,.warning,.safe,.landing,.parcel] {
            let shot = RainShot.frame(moment, paper: false, throughHandset: false)
            let stage = try XCTUnwrap(stages[shot.set])
            try stage.pose(shot, yaw: 0, elevation: 0, zoom: 1)
            let front = stage.camera.simdWorldPosition
            try stage.pose(shot, yaw: 0.65, elevation: 0.10, zoom: 1)
            XCTAssertGreaterThan(simd_distance(front,stage.camera.simdWorldPosition), 0.05)
        }
        let hut = try XCTUnwrap(stages[.hut])
        var meshCount = 0, weightedVertices = 0
        var bones = Set<String>()
        var expressions = Set<String>()
        try XCTUnwrap(hut.actor).enumerateChildNodes { node,_ in
            if let skin = node.skinner {
                meshCount += 1
                weightedVertices += skin.boneWeights.vectorCount
                bones.formUnion(skin.bones.compactMap(\.name))
            }
            expressions.formUnion(node.morpher?.targets.compactMap(\.name) ?? [])
        }
        XCTAssertGreaterThan(meshCount, 4)
        XCTAssertGreaterThan(weightedVertices, 20_000)
        XCTAssertTrue(bones.isSuperset(of: ["head","hand_L","hand_R","index_1_R","spine"]))
        XCTAssertTrue(expressions.isSuperset(of: ["Blink","Speak"]))
        let roof = try hut.required("Mended")
        XCTAssertFalse(roof.childNodes.isEmpty)
        XCTAssertNotNil(try hut.required("Leaking"))
    }

    /// The plan of the room lies where the room's own scene loads: its seat under the seated camera, which is as high
    /// as the first-person rig puts a seated eye, the phone's anchor under the phone's resting place and the
    /// television's under the set.
    func testThePlanLinesUpWithTheRoomScene() throws {
        let plan = try PlanDocument.plan(PlanDocument.rental)
        let room = try RainSet(.rental)
        let eye = try room.required("HeldEye").simdWorldPosition
        let seat = try XCTUnwrap(plan.seats.first)
        XCTAssertEqual(eye.x, seat.position.x, accuracy: 0.005)
        XCTAssertEqual(eye.z, seat.position.y, accuracy: 0.005)
        XCTAssertEqual(eye.y, FirstPersonRig.eyeHeight(of: .seated), accuracy: 0.0005)

        let rest = try room.required("PhoneRest").simdWorldPosition
        let phone = try XCTUnwrap(plan.anchors.first { $0.name.rawValue == "phone" })
        XCTAssertEqual(rest.x, phone.position.x, accuracy: 0.0005)
        XCTAssertEqual(rest.z, phone.position.y, accuracy: 0.0005)

        let receiver = try room.required("Receiver").simdWorldPosition
        let television = try XCTUnwrap(plan.anchors.first { $0.name.rawValue == "television" })
        XCTAssertLessThanOrEqual(simd_distance(SIMD2(receiver.x, receiver.z), television.position), 0.02,
                                 "the set at \(receiver)")
        // Facing 0 from the seat looks along -z, at the television on the desk under the window.
        XCTAssertLessThan(receiver.z, seat.position.y - 1)
        XCTAssertEqual(seat.facing, 0)
    }

    func testModelledOpeningPropsKeepTheirDepthAndRestoreTheirSurfaces() throws {
        for (stage, name) in [(RainStageSet.rental, "Opened_tablet_well"), (.hut, "Vault_wedge"),
                              (.landing, "Tucked_end_gusset"), (.flute, "Stranded_willow_bole")] {
            try autoreleasepool {
                let set = try RainSet(stage)
                let matches = set.scene.rootNode.childNodes { node, _ in node.name == name && node.geometry != nil }
                let geometry = try XCTUnwrap(matches.first?.geometry, name)
                let (lo, hi) = geometry.boundingBox
                XCTAssertGreaterThan(min(hi.x-lo.x, hi.y-lo.y, hi.z-lo.z), 0.0001, name)
                let surface = try XCTUnwrap(geometry.firstMaterial)
                set.setClay(true)
                XCTAssertFalse(geometry.firstMaterial === surface, name)
                if stage == .rental {
                    XCTAssertNotNil(try set.material("TVGlass", below: set.required("SignalGlass")))
                    XCTAssertNotNil(try set.material("ScreenPixels", below: set.required("DisplayPixels")))
                }
                set.setClay(false)
                XCTAssertTrue(geometry.firstMaterial === surface, name)
            }
        }
    }

    func testHandsetDisplayAndPropsRemainPhysicalAndSoundDecodes() throws {
        let room = try RainSet(.rental)
        let display = try room.required("DisplayPixels")
        XCTAssertNotNil(try room.material("ScreenPixels", below: display))
        let phone = try room.required("Handset")
        XCTAssertTrue(phone.childNode(withName: "DisplayPixels", recursively: true) === display)
        XCTAssertTrue(try phone.childNode(withName: "Grip", recursively: true) === room.required("Grip"))
        XCTAssertGreaterThan(simd_distance(try room.required("PhoneRest").simdWorldPosition,
                                           try room.required("PhoneRaised").simdWorldPosition),0.3)
        let sounds = RentalEffect.allCases.map(\.rawValue) + ["rental_window_bed", "hut_hearth_bed", "landing_air_bed", "wanqing_rain_bed"]
        for name in sounds {
            let url = try XCTUnwrap(AppResources.bundle.url(forResource: name, withExtension: "wav"), name)
            XCTAssertGreaterThan(try AVAudioFile(forReading: url).length, 1600)
        }
    }

    func testFluteAndPortraitShotsReachTheirOwnPhysicalAssets() throws {
        let room = try RainSet(.rental)
        let portrait = RainShot.frame(.balance, paper: false, throughHandset: false)
        XCTAssertEqual(portrait.name, "Portrait")
        try room.pose(portrait, yaw: 0, elevation: 0, zoom: 1)
        let upright = try room.required("PhoneUpright")
        let landscape = try room.required("PhoneRaised")
        XCTAssertLessThan(abs(simd_dot(upright.simdWorldRight, landscape.simdWorldRight)), 0.001)
        XCTAssertNotNil(try room.required("PortraitGrip"))

        let shot = RainShot.frame(.meal, paper: false, throughHandset: false, flute: true)
        XCTAssertEqual(shot.set, .flute)
        XCTAssertEqual(RainShot.frame(.meal, paper: false, throughHandset: true, flute: true).set, .rental)
        let bank = try RainSet(shot.set)
        try bank.pose(shot, yaw: 0, elevation: 0, zoom: 1)
        XCTAssertNotNil(try bank.required("FlutePerformance"))
        var hasEmbouchure = false
        bank.actor?.enumerateChildNodes { node, _ in
            if node.morpher?.targets.contains(where: { $0.name == "Embouchure" }) == true { hasEmbouchure = true }
        }
        XCTAssertTrue(hasEmbouchure)
        bank.setClay(true)
        bank.setClay(false)
        XCTAssertTrue(RentalMoment.meal.actions.contains(.turnUpVolume))
    }

    func testEveryCaptionHasItsMandarinRecordingAndSceneBedsAreStereo() throws {
        for line in DialogueLine.allCases {
            let url = try XCTUnwrap(AppResources.bundle.url(forResource: line.recording, withExtension: "wav"), line.rawValue)
            let file = try AVAudioFile(forReading: url)
            XCTAssertEqual(file.processingFormat.channelCount, 1, line.rawValue)
            XCTAssertGreaterThan(Double(file.length)/file.processingFormat.sampleRate, 0.45, line.rawValue)
            XCTAssertLessThan(Double(file.length)/file.processingFormat.sampleRate, 30, line.rawValue)
        }
        for name in ["hut_flute_phrase", "hut_storm_bed", "hut_hearth_bed", "rental_window_bed", "landing_air_bed"] {
            let url = try XCTUnwrap(AppResources.bundle.url(forResource:name, withExtension:"wav"))
            let file = try AVAudioFile(forReading: url)
            XCTAssertEqual(file.processingFormat.channelCount, 2, name)
            XCTAssertGreaterThan(Double(file.length)/file.processingFormat.sampleRate, 20, name)
        }
    }

    func testPortraitEyeAndHomeBarHitTheRenderedDisplay() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 1050, height: 680))
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.rental])
        try player.update(.init(moment: .balance, active: false, inspecting: false, handset: false, clay: false, reducedMotion: true))
        let panel = try XCTUnwrap(view.scene?.rootNode.childNode(withName: "DisplayPixels", recursively: true))
        let bounds = panel.boundingBox
        func hit(right: Float, fromBottom: Float) throws -> SCNHitTestResult {
            // In the upright mount the panel's long axis points up and its local +Y points left.
            let point = SIMD3(Float(bounds.min.x) + fromBottom * Float(bounds.max.x - bounds.min.x),
                              Float(bounds.max.y) - right * Float(bounds.max.y - bounds.min.y), Float(bounds.max.z))
            let screen = view.projectPoint(SCNVector3(panel.simdConvertPosition(point, to: nil)))
            return try XCTUnwrap(view.hitTest(CGPoint(x: screen.x, y: screen.y), options: [.searchMode: SCNHitTestSearchMode.closest.rawValue]).first)
        }
        let room = try player.assets.require(.rental)
        func page() throws -> SCNMaterial {
            let material = try room.material("ScreenPixels", below: panel)
            XCTAssertEqual(material.diffuse.mipFilter, .linear)
            XCTAssertTrue(material.diffuse.contents is NSImage)
            return material
        }
        let visible = try page()
        XCTAssertTrue(player.toggleBalanceVisibility(at: try hit(right: 0.85, fromBottom: 0.75)))
        let hidden = try page()
        XCTAssertFalse(hidden === visible)
        // Changing the rest of the room must leave the concealed account on screen.
        for clay in [true, false] {
            room.setClay(clay)
            XCTAssertTrue(try page() === hidden)
        }
        XCTAssertTrue(player.toggleBalanceVisibility(at: try hit(right: 0.85, fromBottom: 0.75)))
        XCTAssertTrue(try page() === visible)
        XCTAssertFalse(player.toggleBalanceVisibility(at: try hit(right: 0.15, fromBottom: 0.75)))
        XCTAssertEqual(player.action(for: try hit(right: 0.50, fromBottom: 0.025)), .showHome)
        try player.update(.init(moment: .home, active: false, inspecting: false, handset: false, clay: false, reducedMotion: true))
        let launcher = try page()
        XCTAssertFalse(launcher === visible)
        try player.update(.init(moment: .home, active: false, inspecting: true, handset: false, clay: true, reducedMotion: true))
        XCTAssertTrue(try page() === launcher)
        try player.update(.init(moment: .balance, active: false, inspecting: false, handset: false, clay: false, reducedMotion: true))
        XCTAssertTrue(try page() === visible)
        XCTAssertTrue(player.toggleBalanceVisibility(at: try hit(right: 0.85, fromBottom: 0.75)))
        XCTAssertTrue(try page() === hidden)
    }
}
