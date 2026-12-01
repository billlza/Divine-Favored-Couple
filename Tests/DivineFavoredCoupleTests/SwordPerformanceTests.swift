import CoreImage
import GameKernel
import MetalKit
import XCTest

@testable import DivineFavoredCoupleApp

@MainActor
final class SwordPerformanceTests: XCTestCase {
  private func practice(_ state: RenderState) {
    state.resetCombatDummy()
    state.character3DPosition = .zero
    state.character3DYawRadians = 0
    state.combatEnemy.isAlive = false
    state.combatDummy.position = SIMD3(0, 0, -3.45)
    state.enterArenaPhase(.live)
  }

  func testEquippedPerformancesCommitOnceOnTheirAuthoredBeatAndCancelDuringWindup() async throws {
    let game = await makePlayableGame(for: self)
    let state = RenderState()
    let wasMuted = AudioService.shared.isMuted
    AudioService.shared.isMuted = true
    defer { AudioService.shared.isMuted = wasMuted }
    XCTAssertTrue(
      Set(game.learnedSkills.map(\.id)).isSuperset(of: SwordForm.allCases.map(\.rawValue)))
    for form in SwordForm.allCases {
      practice(state)
      game.equip(skill: form.equipped, to: .slot1)
      XCTAssertTrue(game.tryActivateSkill(slotIndex: 0, renderState: state))
      state.update(dt: 0.04)
      state.interruptSkillCasting(reason: "dodge_interrupt")
      XCTAssertNil(state.swordMoment)
      XCTAssertNil(game.saveState.player.skillCooldowns[form.rawValue])
      XCTAssertTrue(game.tryActivateSkill(slotIndex: 0, renderState: state))
      let initial = state.combatDummy.hp
      var damageEvents = 0
      var previous = initial
      var committed = false
      for _ in 0..<400 {
        state.update(dt: 1 / 120)
        if let m = state.swordMoment {
          if m.seconds < m.release - 0.01 {
            XCTAssertNil(game.saveState.player.skillCooldowns[form.rawValue])
          }
          if m.afterImpact < -0.01 { XCTAssertEqual(state.combatDummy.hp, initial) }
          if m.afterRelease >= 0 { committed = true }
        }
        if state.combatDummy.hp < previous { damageEvents += 1 }
        previous = state.combatDummy.hp
        if state.swordMoment == nil { break }
      }
      XCTAssertTrue(committed, form.title)
      XCTAssertNotNil(game.saveState.player.skillCooldowns[form.rawValue])
      XCTAssertNil(state.swordMoment)
      XCTAssertEqual(damageEvents, form == .cloudWithoutForm ? 0 : 1, form.title)
      if form == .cloudWithoutForm {
        XCTAssertEqual(state.character3DPosition.x, form.reach, accuracy: 0.02)
      }
    }
  }

  func testSwordTimingFreezesInMenusAndAReleasedMissDoesNotDamageTheDummy() async throws {
    let game = await makePlayableGame(for: self)
    let state = RenderState()
    practice(state)
    XCTAssertEqual(
      game.equippedSkillsArray.compactMap { $0?.id }, SwordForm.arenaLoadout.map(\.rawValue))
    let wasMuted = AudioService.shared.isMuted
    AudioService.shared.isMuted = true
    defer { AudioService.shared.isMuted = wasMuted }
    XCTAssertTrue(game.tryActivateSkill(slotIndex: 0, renderState: state))
    let hp = state.combatDummy.hp
    for _ in 0..<11 { state.update(dt: 0.05) }
    let paused = try XCTUnwrap(state.swordMoment)
    XCTAssertGreaterThan(paused.afterRelease, 0)
    XCTAssertLessThan(paused.afterImpact, 0)
    state.enterArenaPhase(.held)
    for _ in 0..<35 { state.update(dt: 0.05) }
    XCTAssertEqual(state.swordMoment, paused)
    XCTAssertFalse(game.tryActivateSkill(slotIndex: 1, renderState: state))
    state.combatDummy.position = SIMD3(80, 0, -31)
    state.enterArenaPhase(.live)
    for _ in 0..<6 { state.update(dt: 0.05) }
    let missed = try XCTUnwrap(state.swordMoment)
    XCTAssertGreaterThan(missed.afterImpact, 0)
    XCTAssertFalse(missed.connected)
    XCTAssertEqual(state.combatDummy.hp, hp)
    state.interruptSkillCasting(reason: "dodge_interrupt")
    XCTAssertTrue(game.tryActivateSkill(slotIndex: 3, renderState: state))
    state.combatDummy.position = SIMD3(1, 0, -2)
    for _ in 0..<26 { state.update(dt: 0.05) }
    XCTAssertGreaterThan(try XCTUnwrap(state.swordMoment).afterRelease, 0)
    state.interruptSkillCasting(reason: "dodge_interrupt")
    for _ in 0..<40 { state.update(dt: 0.05) }
    XCTAssertEqual(state.combatDummy.hp, hp)
    XCTAssertNotNil(game.saveState.player.skillCooldowns[SwordForm.daoOne.rawValue])
  }

  func testBladeLightFollowsTheAnimatedTipAndOnlyAConfirmedHitLightsTheReceiver() {
    let form = SwordForm.breakingWaves
    let tip = SIMD3<Float>(0.4, 1.69, -0.72)
    var moment = SwordMoment(
      form: form, seconds: 0, origin: .zero,
      target: SIMD3(0, 0, -3), heading: 0)
    XCTAssertEqual(SwordLamps(moment, tip: tip, reduced: false).edgeColor.w, 0)
    moment.seconds = moment.release
    let edge = SwordLamps(moment, tip: tip, reduced: false)
    XCTAssertEqual(edge.edge, SIMD4(tip, 1.92))
    XCTAssertGreaterThan(edge.edgeColor.w, 0)
    moment.seconds = Float(form.impactFrame) / 30
    XCTAssertEqual(SwordLamps(moment, tip: tip, reduced: false).contactColor.w, 0)
    moment.connected = true
    let hit = SwordLamps(moment, tip: tip, reduced: false)
    XCTAssertGreaterThan(hit.contactColor.w, 0)
    XCTAssertEqual(hit.contact.z, moment.target.z)
    let reduced = SwordLamps(moment, tip: tip, reduced: true)
    XCTAssertLessThan(reduced.edgeColor.w, hit.edgeColor.w)
    XCTAssertLessThan(reduced.contactColor.w, hit.contactColor.w)
    moment.seconds += 0.55
    XCTAssertLessThan(
      SwordLamps(moment, tip: tip, reduced: false).contactColor.w, hit.contactColor.w * 0.02)
  }

  func testTheGameRendersEveryBakedPerformanceWithTheSolidBladeAndDepthTestedEffects() async throws
  {
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let renderer = MetalRenderer(
      device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
    let state = RenderState()
    try loadBundledCourt(state, renderer, device)
    XCTAssertTrue(state.usesBundledTrainingCourt)
    let player = try XCTUnwrap(state.character3DRenderer?.authoredRigPlayer)
    let bank = try XCTUnwrap(player.rig.swordplay)
    let game = await makePlayableGame(for: self)
    let wasMuted = AudioService.shared.isMuted
    AudioService.shared.isMuted = true
    defer { AudioService.shared.isMuted = wasMuted }
    let ci = CIContext(mtlDevice: device)
    let srgb = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
    let env = ProcessInfo.processInfo.environment
    let folder = env["DFC_SWORD_EVIDENCE"].map { URL(fileURLWithPath: $0, isDirectory: true) }
    let video = env["DFC_SWORD_FRAMES"] == "1" && folder != nil
    if let folder {
      try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    }
    let lens = try CameraProjection(near: 0.08, far: 900)
    let size = CGSize(width: video ? 1920 : 832, height: video ? 1080 : 468)
    var images = Set<Data>()
    for form in SwordForm.allCases {
      practice(state)
      game.equip(skill: form.equipped, to: .slot1)
      XCTAssertTrue(game.tryActivateSkill(slotIndex: 0, renderState: state))
      var hands = [SIMD3<Float>]()
      let action = try XCTUnwrap(player.swordActions[form.rawValue])
      for frame in 0...form.beats.end + 3 {
        if frame > 0 {
          state.update(dt: 1 / 60)
          state.update(dt: 1 / 60)
        }
        let clock = Double(frame) / 30
        state.updateArena3DCharacter(time: clock, seconds: 1 / 30)
        let selected = [
          max(1, form.beats.release - 3), form.impactFrame + 1,
          min(form.beats.end - 1, form.impactFrame + 7),
        ]
        guard selected.contains(frame) || video else { continue }
        let subject = state.character3DPosition
        let base = CameraPose(
          eye: SIMD3(4.45, 1.93, -3.08), target: SIMD3(0, 1.01, -1.02), fieldOfView: 38)
        let pose = state.swordMoment?.camera(base, reduceMotion: false) ?? base
        let moment = state.swordMoment
        if let moment {
          hands.append(
            (player.handSkin * SIMD4(bank.tip[0], bank.tip[1], bank.tip[2], 1)).xyzForTest)
          if frame == form.impactFrame + 1 {
            var effects = SwordArtGeometry(moment: moment, eye: pose.eye, reduced: false)
            effects.build(action: action, bank: bank, model: matrix_identity_float4x4)
            XCTAssertGreaterThan(effects.vertices.count, 60, form.title)
            XCTAssertTrue(
              effects.vertices.allSatisfy {
                $0.position.x.isFinite && $0.position.y.isFinite && $0.position.z.isFinite
              })
            XCTAssertEqual(moment.camera(base, reduceMotion: true), base)
          }
        }
        let shot = WorldFrame(
          ordinal: frame + 1, interval: 1 / 30, ambienceSeconds: 1 / 30, ambienceTime: clock,
          figure: .init(position: subject, facing: state.character3DYawRadians, ground: 0),
          camera: pose, projection: lens,
          scene: nil, godRays: state.godRayState, reduceMotion: false)
        let done = expectation(description: "Metal finished the sword frame")
        _ = try renderer.render(
          shot, renderState: state, outputSize: size, scale: 1, takeDrawable: { nil }
        ) { _ in done.fulfill() }
        await fulfillment(of: [done], timeout: 15)
        if frame == form.impactFrame + 1, [.breakingWaves, .overCangzhou, .daoOne].contains(form) {
          // Sample the real depth-tested light mask before composition. A broken binding gives black,
          // while blooming the whole bright landscape lights most of the frame.
          let texture = try XCTUnwrap(renderer.targets?.godRays)
          let emission = try XCTUnwrap(CIImage(mtlTexture: texture, options: [.colorSpace: srgb]))
          let small = emission.transformed(by: .init(scaleX: 96 / size.width, y: 54 / size.height))
          var pixels = [UInt8](repeating: 0, count: 96 * 54 * 4)
          ci.render(
            small, toBitmap: &pixels, rowBytes: 96 * 4,
            bounds: CGRect(x: 0, y: 0, width: 96, height: 54), format: .RGBA8, colorSpace: srgb)
          var bright = 0
          for i in stride(from: 0, to: pixels.count, by: 4) {
            if max(pixels[i], max(pixels[i + 1], pixels[i + 2])) > 9 { bright += 1 }
          }
          XCTAssertGreaterThan(bright, 2, form.title)
          XCTAssertLessThan(bright, 96 * 54 / 4, form.title)
        }
        let target = try XCTUnwrap(renderer.targets?.finalComposite)
        let raw = try XCTUnwrap(CIImage(mtlTexture: target, options: [.colorSpace: srgb]))
        let picture = raw.transformed(
          by: CGAffineTransform(translationX: 0, y: size.height).scaledBy(x: 1, y: -1))
        let jpeg = try XCTUnwrap(ci.jpegRepresentation(of: picture, colorSpace: srgb, options: [:]))
        XCTAssertGreaterThan(jpeg.count, 5_000)
        if frame == form.impactFrame + 1 { images.insert(jpeg) }
        if let folder {
          let file = String(format: "%@-%03d.jpg", form.rawValue, frame)
          try jpeg.write(to: folder.appendingPathComponent(file))
        }
      }
      let first = try XCTUnwrap(hands.first)
      XCTAssertGreaterThan(hands.map { simd_distance(first, $0) }.max() ?? 0, 0.08, form.title)
    }
    XCTAssertEqual(images.count, SwordForm.allCases.count)
  }

}

extension SIMD4 where Scalar == Float {
  fileprivate var xyzForTest: SIMD3<Float> { SIMD3(x, y, z) }
}
