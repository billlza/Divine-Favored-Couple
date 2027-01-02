import AVFoundation
import CoreImage
@testable import GameKernel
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
      XCTAssertTrue(state.swordEchoes.isEmpty, "\(form.title) played out and leaves nothing to let go of")
      XCTAssertEqual(damageEvents, form == .cloudWithoutForm ? 0 : 1, form.title)
      if form == .cloudWithoutForm {
        XCTAssertEqual(state.character3DPosition.x, form.reach, accuracy: 0.02)
      }
    }
  }

  /// A cast cut short, by a blow, a dodge or a cast started over it, lets go of the picture over a quarter of a second:
  /// the lens eases back to the player's framing, the gathering storm's darkness lifts and her cloud gathers back,
  /// rather than any of it snapping in one frame. The fight itself has let go of the cast at once.
  func testACastCutShortLetsGoOfThePictureInsteadOfSnapping() async throws {
    let game = await makePlayableGame(for: self)
    let state = RenderState()
    let wasMuted = AudioService.shared.isMuted
    AudioService.shared.isMuted = true
    defer { AudioService.shared.isMuted = wasMuted }
    let base = CameraPose(
      eye: SIMD3(4.45, 1.93, -3.08), target: SIMD3(0, 1.01, -1.02), fieldOfView: 38)
    func framed() -> CameraPose { state.castCamera(base, reduceMotion: false) }
    func moved(_ a: CameraPose, _ b: CameraPose) -> Float {
      max(simd_distance(a.eye, b.eye), simd_distance(a.target, b.target))
    }
    func cast(_ form: SwordForm, until cut: Float) throws {
      practice(state)
      game.equip(skill: form.equipped, to: .slot1)
      XCTAssertTrue(game.tryActivateSkill(slotIndex: 0, renderState: state))
      while let moment = state.swordMoment, moment.seconds < cut { state.update(dt: 1 / 120) }
      XCTAssertNotNil(state.swordMoment, form.title)
    }
    for (form, cut) in [(SwordForm.daoOne, Float(0.9)), (.cloudWithoutForm, 0.3), (.breakingWaves, 0.25)] {
      try cast(form, until: cut)
      let before = try XCTUnwrap(state.swordMoment)
      let held = framed()
      let framing = moved(held, base)
      XCTAssertGreaterThan(framing, 0.5, "\(form.title) is framed")
      state.interruptSkillCasting(reason: "hit_interrupt")
      XCTAssertNil(state.swordMoment, "\(form.title): the fight lets go of the cast at once")
      state.update(dt: 1 / 120)
      XCTAssertEqual(state.swordEchoes.count, 1, form.title)
      let echo = try XCTUnwrap(state.swordEchoes.last, form.title)
      XCTAssertEqual(echo.form, form)
      let darkness = before.worldDim(reduced: false), cloud = before.bodyDissolve
      XCTAssertEqual(echo.worldDim(reduced: false), darkness, accuracy: 0.01, form.title)
      XCTAssertEqual(echo.bodyDissolve, cloud, accuracy: 0.01, form.title)
      // The lens, the darkness and the cloud let go a little each frame, and all of it within a quarter of a second.
      var last = held
      var left = (darkness: darkness, cloud: cloud)
      for _ in 0...Int(RenderState.swordEchoLife * 120) {
        let now = framed()
        XCTAssertLessThan(moved(now, last), framing * 0.08, "\(form.title): the lens eases back")
        last = now
        if let echo = state.swordEchoes.last {
          let shown = (darkness: echo.worldDim(reduced: false), cloud: echo.bodyDissolve)
          XCTAssertLessThanOrEqual(shown.darkness, left.darkness + 1e-6, "\(form.title): the darkness lifts")
          XCTAssertLessThanOrEqual(shown.cloud, left.cloud + 1e-6, "\(form.title): she gathers back")
          XCTAssertLessThan(left.darkness - shown.darkness, max(0.01, darkness * 0.08), "\(form.title): gradually")
          XCTAssertLessThan(left.cloud - shown.cloud, max(0.01, cloud * 0.08), "\(form.title): gradually")
          left = shown
        }
        state.update(dt: 1 / 120)
      }
      XCTAssertLessThan(left.darkness, max(0.005, darkness * 0.05), "\(form.title): lifted before it let go")
      XCTAssertLessThan(left.cloud, max(0.005, cloud * 0.05), "\(form.title): gathered before it let go")
      XCTAssertTrue(state.swordEchoes.isEmpty, "\(form.title) let go")
      XCTAssertEqual(framed(), base, form.title)
    }
    // A cast started over one cut short by a dodge frames from wherever the lens then is.
    try cast(.breakingWaves, until: 0.1)
    let held = framed()
    XCTAssertTrue(state.performDodge())
    XCTAssertTrue(game.tryActivateSkill(slotIndex: 0, renderState: state))
    state.update(dt: 1 / 120)
    XCTAssertNotNil(state.swordMoment)
    XCTAssertLessThan(moved(framed(), held), moved(held, base) * 0.08, "started over")
  }

  /// The arena with her drawn from the bundled court, the sword's renderer for her bank, and a game to cast with, its
  /// sound off until the test ends.
  private func castingArena() async throws -> (
    state: RenderState, game: GameStateManager, player: CharacterRigPlayer, bank: SwordArtBank,
    art: SwordArtRenderer
  ) {
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let renderer = MetalRenderer(
      device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
    let state = RenderState()
    try loadBundledCourt(state, renderer, device)
    let player = try XCTUnwrap(state.character3DRenderer?.authoredRigPlayer)
    let bank = try XCTUnwrap(player.rig.swordplay)
    let art = try SwordArtRenderer(
      device: device, format: .bgra8Unorm, depth: .depth32Float, bank: bank)
    let game = await makePlayableGame(for: self)
    let wasMuted = AudioService.shared.isMuted
    AudioService.shared.isMuted = true
    addTeardownBlock { @MainActor in AudioService.shared.isMuted = wasMuted }
    return (state, game, player, bank, art)
  }

  /// One frame of the arena as the picture shows it: where her sword hand holds the tip, how far the cloud has taken her,
  /// and what the sword draws, if anything.
  private struct ShownCast {
    let tip: SIMD3<Float>
    let cloud: Float
    let packet: SwordArtRenderer.Packet?
    /// Whether the cast under way has landed its blow, which lights the court of its own accord.
    let landed: Bool
    var steel: Float { packet?.bladeAlpha ?? 0 }
    var dim: Float { packet?.dim ?? 0 }
    /// How bright the lamp at her edge and the lamp over the court shine.
    var edgeLight: Float { packet?.lights.edgeColor.w ?? 0 }
    var courtLight: Float { packet?.lights.contactColor.w ?? 0 }
  }

  private func show(
    _ arena: (
      state: RenderState, game: GameStateManager, player: CharacterRigPlayer, bank: SwordArtBank,
      art: SwordArtRenderer
    ), at clock: Double
  ) throws -> ShownCast {
    arena.state.updateArena3DCharacter(time: clock, seconds: 1 / 120)
    let tip = arena.player.handSkin * SIMD4(arena.bank.tip[0], arena.bank.tip[1], arena.bank.tip[2], 1)
    let moments = arena.state.swordMomentsShown
    let packet =
      moments.isEmpty
      ? nil
      : try arena.art.prepare(
        moments: moments, player: arena.player, model: matrix_identity_float4x4,
        eye: SIMD3(4.45, 1.93, -3.08), reduced: false, wind: .zero)
    return ShownCast(
      tip: tip.xyzForTest, cloud: try XCTUnwrap(arena.state.character3DRenderer).cloudDissolve, packet: packet,
      landed: arena.state.swordMoment?.connected ?? false)
  }

  /// A cast cut short lets go of her as its picture does: in the frame after the cut her sword hand, and the steel and
  /// its wake in it, stand where they were; over the quarter second after, her hand eases back to where she stands and
  /// the steel, its light and its effects only fade, never coming back, not even what the cloud had taken.
  func testACastCutShortLetsGoOfHerPoseAndHerSteelGradually() async throws {
    let arena = try await castingArena()
    let state = arena.state
    var clock = 0.0
    func step() throws -> ShownCast {
      state.update(dt: 1 / 120)
      clock += 1.0 / 120
      return try show(arena, at: clock)
    }
    for (form, cut) in [(SwordForm.whiteStag, Float(0.9)), (.cloudWithoutForm, 0.4), (.breakingWaves, 0.6)] {
      practice(state)
      arena.game.equip(skill: form.equipped, to: .slot1)
      XCTAssertTrue(arena.game.tryActivateSkill(slotIndex: 0, renderState: state))
      var held = try show(arena, at: clock)
      while let moment = state.swordMoment, moment.seconds < cut { held = try step() }
      XCTAssertNotNil(state.swordMoment, form.title)
      state.interruptSkillCasting(reason: "dodge_interrupt")
      var shown: [ShownCast] = []
      for _ in 0..<Int(RenderState.swordEchoLife * 120) + 2 { shown.append(try step()) }
      XCTAssertTrue(state.swordMomentsShown.isEmpty, "\(form.title) let go")
      let first = try XCTUnwrap(shown.first), rest = try XCTUnwrap(shown.last)
      let reach = simd_distance(held.tip, rest.tip)
      XCTAssertGreaterThan(reach, 0.1, "\(form.title): the cast holds her hand away from where she stands")
      XCTAssertLessThan(
        simd_distance(first.tip, held.tip), 0.02 + 0.08 * reach, "\(form.title): her hand stays where it was")
      XCTAssertEqual(first.steel, held.steel, accuracy: 0.01 + 0.08 * held.steel, "\(form.title): so does the steel")
      for (before, after) in zip([held] + shown, shown) {
        XCTAssertLessThan(
          simd_distance(before.tip, after.tip), 0.01 + 0.08 * reach, "\(form.title): her hand eases back")
        XCTAssertLessThanOrEqual(after.steel, before.steel + 1e-5, "\(form.title): the steel only fades")
        XCTAssertLessThan(before.steel - after.steel, 0.01 + 0.08 * held.steel, "\(form.title): gradually")
        XCTAssertLessThanOrEqual(after.edgeLight, before.edgeLight + 1e-5, "\(form.title): so does its light")
        XCTAssertLessThan(
          before.edgeLight - after.edgeLight, 0.01 + 0.08 * held.edgeLight, "\(form.title): gradually")
      }
    }
  }

  /// A cast started over one cut short, as a dodge and a cast pressed together start it, takes the picture from where
  /// the cut left it: the gathering storm's darkness and effects, her cloud, her steel, the light over the court and her
  /// pose let go under the new cast as they would have had nothing been started over them, and the new cast's steel
  /// comes out of the cloud with her.
  func testACastStartedOverOneCutShortTakesThePictureFromWhereItWas() async throws {
    let arena = try await castingArena()
    let state = arena.state
    var clock = 0.0
    func step() throws -> ShownCast {
      state.update(dt: 1 / 120)
      clock += 1.0 / 120
      return try show(arena, at: clock)
    }
    // Each form is cast once: a form that has struck waits out its cooldown.
    for (form, cut, over) in [
      (SwordForm.daoOne, Float(0.9), SwordForm.breakingWaves), (.cloudWithoutForm, 0.4, .startledBough),
    ] {
      practice(state)
      arena.game.equip(skill: form.equipped, to: .slot1)
      arena.game.equip(skill: over.equipped, to: .slot2)
      XCTAssertTrue(arena.game.tryActivateSkill(slotIndex: 0, renderState: state))
      var held = try show(arena, at: clock)
      while let moment = state.swordMoment, moment.seconds < cut { held = try step() }
      let cutShort = try XCTUnwrap(held.packet?.parts.first, form.title)
      XCTAssertGreaterThan(held.dim + held.cloud, 0.2, "\(form.title) darkens the world or takes her into cloud")
      state.interruptSkillCasting(reason: "dodge_interrupt")
      XCTAssertTrue(arena.game.tryActivateSkill(slotIndex: 1, renderState: state), form.title)
      var shown: [ShownCast] = []
      for _ in 0..<Int(RenderState.swordEchoLife * 120) + 2 { shown.append(try step()) }
      let first = try XCTUnwrap(shown.first)
      XCTAssertEqual(state.swordMoment?.form, over, form.title)
      let parts = try XCTUnwrap(first.packet?.parts, form.title)
      XCTAssertEqual(parts.count, 2, "\(form.title): the cast cut short is still drawn under the new one")
      XCTAssertEqual(parts[0].vertices.count, cutShort.vertices.count, "\(form.title): its effects as they were")
      XCTAssertEqual(first.dim, held.dim, accuracy: 0.01 + 0.08 * held.dim, "\(form.title): its darkness")
      XCTAssertEqual(first.cloud, held.cloud, accuracy: 0.01 + 0.08 * held.cloud, "\(form.title): its cloud")
      XCTAssertGreaterThan(first.steel, held.steel * 0.92 - 0.01, "\(form.title): her steel")
      XCTAssertGreaterThan(held.courtLight, 0.05, "\(form.title) lights the court")
      XCTAssertGreaterThan(first.courtLight, held.courtLight * 0.92 - 0.01, "\(form.title): its light over the court")
      let reach = max(0.1, simd_distance(held.tip, try XCTUnwrap(shown.last).tip))
      XCTAssertLessThan(simd_distance(first.tip, held.tip), 0.02 + 0.08 * reach, "\(form.title): her hand")
      for (before, after) in zip([held] + shown, shown) {
        XCTAssertLessThan(abs(after.dim - before.dim), 0.01 + 0.08 * held.dim, "\(form.title): the darkness lifts")
        XCTAssertLessThan(abs(after.cloud - before.cloud), 0.01 + 0.08 * held.cloud, "\(form.title): she gathers")
        // The new cast's steel comes out of the cloud with her, never ahead of her.
        XCTAssertLessThanOrEqual(after.steel, pow(1 - after.cloud, 3) + 0.01, "\(form.title): her steel with her")
        // The new cast's own light may come up at once, and a blow it lands flares and dies away quickly; until then,
        // what the cut left of the old one's only lets go.
        if !after.landed {
          XCTAssertLessThan(
            before.courtLight - after.courtLight, 0.01 + 0.08 * held.courtLight, "\(form.title): its light dims")
        }
      }
      let last = try XCTUnwrap(shown.last)
      XCTAssertEqual(last.packet?.parts.count, 1, "\(form.title): let go of under the new cast")
      // The new cast plays out before the next begins.
      while state.swordMoment != nil || !state.swordEchoes.isEmpty { _ = try step() }
    }
  }

  /// Casts cut short again and again, as when two forms are pressed in turn through their wind-ups, are each let go of
  /// gradually, oldest first, but the picture never holds more of them at once than `swordEchoCapacity`.
  func testCastsCutShortOverAndOverHoldNoMoreThanThePictureDraws() async throws {
    let game = await makePlayableGame(for: self)
    let state = RenderState()
    let wasMuted = AudioService.shared.isMuted
    AudioService.shared.isMuted = true
    defer { AudioService.shared.isMuted = wasMuted }
    practice(state)
    game.equip(skill: SwordForm.daoOne.equipped, to: .slot1)
    game.equip(skill: SwordForm.breakingWaves.equipped, to: .slot2)
    var most = 0
    for press in 0..<Int(RenderState.swordEchoLife * 120) + 10 {
      XCTAssertTrue(game.tryActivateSkill(slotIndex: press % 2, renderState: state), "press \(press)")
      state.update(dt: 1 / 120)
      most = max(most, state.swordEchoes.count)
      let fades = state.swordEchoes.map(\.fade)
      XCTAssertEqual(fades, fades.sorted(), "press \(press): oldest first, the oldest furthest gone")
    }
    XCTAssertEqual(most, RenderState.swordEchoCapacity)
  }

  /// With more casts cut short than the picture holds, the one it holds least of is let go of at once, wherever it lies
  /// among them: a gathering storm cut short late is kept over casts cut short in their first frame, whether it is the
  /// oldest of them or the newest.
  func testThePictureLetsGoFirstOfTheCastCutShortItHoldsLeastOf() {
    func moment(_ form: SwordForm, at seconds: Float) -> SwordMoment {
      SwordMoment(
        form: form, seconds: seconds, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0, sinceContact: nil)
    }
    let storm = moment(.daoOne, at: 0.9), flicker = moment(.breakingWaves, at: 1 / 120)
    XCTAssertGreaterThan(storm.hold, 0.9, "the storm holds the picture")
    XCTAssertLessThan(flicker.hold, 0.05, "a cast cut short in its first frame hardly does")
    let flickers = Array(
      repeating: RenderState.SwordEcho(moment: flicker, since: 0), count: RenderState.swordEchoCapacity - 1)
    let oldest = RenderState.holding([RenderState.SwordEcho(moment: storm, since: 0.1)] + flickers, adding: flicker)
    XCTAssertEqual(oldest.count, RenderState.swordEchoCapacity)
    XCTAssertEqual(oldest.first?.moment, storm, "the storm is kept though it is the oldest")
    let newest = RenderState.holding(flickers + [RenderState.SwordEcho(moment: flicker, since: 0)], adding: storm)
    XCTAssertEqual(newest.count, RenderState.swordEchoCapacity)
    XCTAssertEqual(newest.last?.moment, storm, "the storm is kept though it is the newest")
    // A cast cut short in its first frame over a picture full of storms is the one let go of.
    let storms = Array(repeating: RenderState.SwordEcho(moment: storm, since: 0), count: RenderState.swordEchoCapacity)
    XCTAssertEqual(RenderState.holding(storms, adding: flicker), storms, "the flicker is let go of at once")
    // What the picture holds of a cast is what is left of it as it fades: a storm nearly let go of goes first, though
    // it is neither the oldest nor the newest.
    let fresh = RenderState.SwordEcho(moment: storm, since: 0)
    let older = Array(repeating: fresh, count: 3), newer = Array(repeating: fresh, count: RenderState.swordEchoCapacity - 4)
    let fading = RenderState.SwordEcho(moment: storm, since: 0.24)
    XCTAssertEqual(
      RenderState.holding(older + [fading] + newer, adding: storm), older + newer + [fresh],
      "the storm that has nearly faded is let go of")
  }

  /// A cast cut short after its blow landed lets the blow play out on contact time while the picture lets go of it, as
  /// a hit-stop does: its flash, bloom and jolt die away as quickly as they would have, while the cast's own time stands
  /// where the cut found it.
  func testABlowCutShortPlaysOutOnContactTime() async throws {
    let game = await makePlayableGame(for: self)
    let state = RenderState()
    let wasMuted = AudioService.shared.isMuted
    AudioService.shared.isMuted = true
    defer { AudioService.shared.isMuted = wasMuted }
    practice(state)
    game.equip(skill: SwordForm.breakingWaves.equipped, to: .slot1)
    XCTAssertTrue(game.tryActivateSkill(slotIndex: 0, renderState: state))
    var landed: SwordMoment?
    var frames = 0
    while landed == nil, frames < 400 {
      state.update(dt: 1 / 120)
      frames += 1
      if let moment = state.swordMoment, let since = moment.sinceContact, since > 0.02 { landed = moment }
    }
    let cut = try XCTUnwrap(landed, "the wave lands its blow")
    let contact = try XCTUnwrap(cut.sinceContact)
    state.interruptSkillCasting(reason: "hit_interrupt")
    for frame in 0..<Int(RenderState.swordEchoLife * 120) {
      state.update(dt: 1 / 120)
      let echo = try XCTUnwrap(state.swordEchoes.last, "frame \(frame)")
      XCTAssertEqual(echo.seconds, cut.seconds, "frame \(frame): the cast's own time stands")
      XCTAssertEqual(
        try XCTUnwrap(echo.sinceContact), contact + Float(frame) / 120, accuracy: 1e-4,
        "frame \(frame): the blow plays out")
    }
  }

  /// The picture lets go of a cast cut short only while the arena is played: held behind a page, it holds what it held.
  /// The road shown instead shows no cast, and takes what the picture held of casts cut short with it, so that nothing
  /// cut short comes back with the arena; the cast under way waits and carries on.
  func testCastsCutShortWaitOutAHeldArenaAndGoWithAHiddenOne() async throws {
    let game = await makePlayableGame(for: self)
    let state = RenderState()
    let wasMuted = AudioService.shared.isMuted
    AudioService.shared.isMuted = true
    defer { AudioService.shared.isMuted = wasMuted }
    practice(state)
    game.equip(skill: SwordForm.daoOne.equipped, to: .slot1)
    game.equip(skill: SwordForm.breakingWaves.equipped, to: .slot2)
    XCTAssertTrue(game.tryActivateSkill(slotIndex: 0, renderState: state))
    while let moment = state.swordMoment, moment.seconds < 0.6 { state.update(dt: 1 / 120) }
    state.interruptSkillCasting(reason: "dodge_interrupt")
    state.update(dt: 1 / 120)
    let cut = state.swordEchoes
    XCTAssertEqual(cut.map(\.form), [.daoOne])
    state.enterArenaPhase(.held)
    for _ in 0..<60 { state.update(dt: 1 / 120) }
    XCTAssertEqual(state.swordEchoes, cut, "held, the picture holds the cast cut short as it was")
    state.enterArenaPhase(.live)
    for _ in 0...Int(RenderState.swordEchoLife * 120) { state.update(dt: 1 / 120) }
    XCTAssertTrue(state.swordEchoes.isEmpty, "played again, it lets go")
    XCTAssertTrue(game.tryActivateSkill(slotIndex: 0, renderState: state))
    state.update(dt: 1 / 120)
    XCTAssertTrue(game.tryActivateSkill(slotIndex: 1, renderState: state))
    state.update(dt: 1 / 120)
    XCTAssertEqual(state.swordMomentsShown.map(\.form), [.daoOne, .breakingWaves], "a cast started over another")
    // The road shown for frames that take no time, as under a paused page.
    state.enterArenaPhase(.hidden)
    XCTAssertTrue(state.swordMomentsShown.isEmpty, "the road shows no cast")
    state.update(dt: 0)
    state.enterArenaPhase(.live)
    state.update(dt: 1 / 120)
    XCTAssertTrue(state.swordEchoes.isEmpty, "nothing cut short comes back with the arena")
    XCTAssertEqual(state.swordMoment?.form, .breakingWaves, "the cast under way carries on")
    // A cast that ends while the road is shown leaves nothing to let go of when the arena comes back: the picture never
    // showed it ending.
    state.enterArenaPhase(.hidden)
    state.resetCombatDummy()
    state.enterArenaPhase(.live)
    state.update(dt: 1 / 120)
    XCTAssertNil(state.swordMoment)
    XCTAssertTrue(state.swordEchoes.isEmpty, "the cast that ended out of sight is not let go of in sight")
  }

  /// The sword's renderer keeps one stag's nearest surface and cover a frame, which is all the picture ever needs: a
  /// White Stag cut short as soon as its stag shows, and cast again at once, shows its new stag only once the picture
  /// has let go of the old one.
  func testThePictureNeverShowsTwoStagsAtOnce() async throws {
    let arena = try await castingArena()
    let state = arena.state
    var clock = 0.0
    func step() throws -> ShownCast {
      state.update(dt: 1 / 120)
      clock += 1.0 / 120
      return try show(arena, at: clock)
    }
    func stags(_ shown: ShownCast) -> Int { shown.packet?.parts.filter { !$0.spirit.isEmpty }.count ?? 0 }
    practice(state)
    arena.game.equip(skill: SwordForm.whiteStag.equipped, to: .slot1)
    XCTAssertTrue(arena.game.tryActivateSkill(slotIndex: 0, renderState: state))
    var shown = try show(arena, at: clock)
    while stags(shown) == 0, state.swordMoment != nil { shown = try step() }
    XCTAssertLessThan(try XCTUnwrap(state.swordMoment).afterRelease, 0, "the stag shows before the release")
    XCTAssertTrue(state.performDodge())
    XCTAssertTrue(
      arena.game.tryActivateSkill(slotIndex: 0, renderState: state), "cut short before its release, it casts again")
    var newStagShown = false
    for frame in 0..<120 {
      let now = try step()
      XCTAssertLessThanOrEqual(stags(now), 1, "frame \(frame): one stag at most")
      if state.swordEchoes.isEmpty, stags(now) == 1 { newStagShown = true }
    }
    XCTAssertTrue(newStagShown, "the new cast's stag shows")
  }

  /// Struck down in the middle of a cast, she falls from where the cast held her: the frame after the blow her sword
  /// hand stands where it was, and over the quarter second after, the cast lets go of her into her fall, which goes on
  /// beneath it.
  func testStruckDownMidCastSheFallsFromWhereTheCastHeldHerInTheArena() async throws {
    let arena = try await castingArena()
    let state = arena.state
    var clock = 0.0
    func step() throws -> ShownCast {
      state.update(dt: 1 / 120)
      clock += 1.0 / 120
      return try show(arena, at: clock)
    }
    let gait = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
    let standing = TravellerPose(
      position: .zero, facing: 0, gaitPhase: 0, cycle: gait.cycle, playbackRate: gait.playbackRate,
      travelWeight: 0, lean: 0)
    /// Where her sword hand would hold the tip now in her fall alone, with no cast holding her.
    func fallingTip() -> SIMD3<Float> {
      arena.player.show(time: clock, traveller: standing, gaze: .ahead, swords: [], defeatSeconds: state.defeatSeconds)
      return (arena.player.handSkin * SIMD4(arena.bank.tip[0], arena.bank.tip[1], arena.bank.tip[2], 1)).xyzForTest
    }
    practice(state)
    // The wolf stands at her back, holding its claws until the cast is well under way.
    state.combatEnemy.isAlive = true
    state.combatEnemy.position = SIMD3(0, 0, 0.6)
    state.combatEnemy.lastAttackTime = .greatestFiniteMagnitude
    arena.game.equip(skill: SwordForm.whiteStag.equipped, to: .slot1)
    XCTAssertTrue(arena.game.tryActivateSkill(slotIndex: 0, renderState: state))
    var held = try show(arena, at: clock)
    while let moment = state.swordMoment, moment.seconds < 0.9 { held = try step() }
    XCTAssertNotNil(state.swordMoment)
    state.playerCombatHP = 1
    state.combatEnemy.lastAttackTime = -999
    let struck = try step()
    XCTAssertTrue(state.isPlayerDefeated, "the wolf strikes her down")
    // Where her sword hand holds the tip as the picture shows her, frame by frame, and how far the cast then holds it
    // from where her fall alone would have it.
    let start = simd_distance(struck.tip, fallingTip())
    var tips = [held.tip, struck.tip]
    var left: Float = start
    for _ in 0...Int(RenderState.swordEchoLife * 120) {
      tips.append(try step().tip)
      left = simd_distance(tips[tips.count - 1], fallingTip())
    }
    XCTAssertTrue(state.swordMomentsShown.isEmpty, "the cast has let go of her")
    XCTAssertGreaterThan(start, 0.1, "the cast holds her hand away from her fall")
    XCTAssertLessThan(simd_distance(struck.tip, held.tip), 0.02 + 0.08 * start, "she falls from the cast's hold")
    // Her fall goes on beneath the cast, so her hand moves by the fall's own motion as well as by the cast letting go;
    // neither takes it a tenth of the way from the cast's hold to her fall in one frame.
    for (before, after) in zip(tips, tips.dropFirst()) {
      XCTAssertLessThan(simd_distance(before, after), 0.1 * start, "the cast lets go of her gradually")
    }
    XCTAssertLessThan(left, 1e-4, "and then entirely")
  }

  /// Struck down in the middle of a cast, she falls from where the cast held her: in the first frame of her fall the
  /// cast still holds her sword hand where it was, and it lets go of her into her fall as the picture lets go of it.
  func testStruckDownMidCastSheFallsFromWhereTheCastHeldHer() throws {
    let play = try swordplay()
    let gait = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
    let standing = TravellerPose(
      position: .zero, facing: 0, gaitPhase: 0, cycle: gait.cycle, playbackRate: gait.playbackRate,
      travelWeight: 0, lean: 0)
    let cast = SwordMoment(
      form: .whiteStag, seconds: 0.9, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0, sinceContact: nil)
    XCTAssertGreaterThan(cast.hold, 0.99, "the cast holds her wholly")
    func tip(_ swords: [SwordMoment], falling: Float?) -> SIMD3<Float> {
      play.player.show(time: 1, traveller: standing, gaze: .ahead, swords: swords, defeatSeconds: falling)
      return (play.player.handSkin * SIMD4(play.bank.tip[0], play.bank.tip[1], play.bank.tip[2], 1)).xyzForTest
    }
    let held = tip([cast], falling: nil)
    let fallen = tip([], falling: 0)
    let reach = simd_distance(held, fallen)
    XCTAssertGreaterThan(reach, 0.1, "the cast holds her hand away from where her fall begins")
    XCTAssertLessThan(
      simd_distance(tip([cast], falling: 0), held), 0.02 + 0.08 * reach, "struck down, she falls from the cast's hold")
    var letGo = cast
    letGo.fade = 0.5
    let between = tip([letGo], falling: 0)
    XCTAssertLessThan(simd_distance(between, held), 0.9 * reach, "she goes into her fall as the cast lets go of her")
    XCTAssertLessThan(simd_distance(between, fallen), 0.9 * reach, "but not all at once")
  }

  /// The game's renderer draws every cast the picture still holds under the cast under way, not that cast alone: Dao
  /// One's storm cut short by a cast started over it leaves the world as dark in the next frame as it was.
  func testTheGameDrawsACastCutShortUnderTheCastStartedOverIt() async throws {
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let renderer = MetalRenderer(
      device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
    let state = RenderState()
    try loadBundledCourt(state, renderer, device)
    let game = await makePlayableGame(for: self)
    let wasMuted = AudioService.shared.isMuted
    AudioService.shared.isMuted = true
    defer { AudioService.shared.isMuted = wasMuted }
    let ci = CIContext(mtlDevice: device)
    let srgb = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
    let lens = try CameraProjection(near: 0.08, far: 900)
    let base = CameraPose(
      eye: SIMD3(4.45, 1.93, -3.08), target: SIMD3(0, 1.01, -1.02), fieldOfView: 38)
    let size = CGSize(width: 416, height: 234)
    let width = 104, height = 58
    var clock = 0.0
    var ordinal = 0
    func step() {
      state.update(dt: 1 / 120)
      clock += 1.0 / 120
      state.updateArena3DCharacter(time: clock, seconds: 1 / 120)
    }
    /// How bright the picture the game draws now is, on average over its pixels and channels.
    func brightness() async throws -> Double {
      ordinal += 1
      let shot = WorldFrame(
        ordinal: ordinal, interval: 1 / 120, ambienceSeconds: 1 / 120, ambienceTime: clock,
        figure: .init(position: state.character3DPosition, facing: state.character3DYawRadians, ground: 0),
        camera: state.castCamera(base, reduceMotion: false), projection: lens,
        scene: nil, godRays: state.godRayState, reduceMotion: false)
      let done = expectation(description: "Metal finished frame \(ordinal)")
      let submission = try renderer.render(
        shot, renderState: state, outputSize: size, scale: 1, takeDrawable: { nil }
      ) { _ in done.fulfill() }
      XCTAssertEqual(submission, .committed, "frame \(ordinal) is drawn whole")
      await fulfillment(of: [done], timeout: 15)
      let target = try XCTUnwrap(renderer.targets?.finalComposite)
      let picture = try XCTUnwrap(CIImage(mtlTexture: target, options: [.colorSpace: srgb]))
      var pixels = [UInt8](repeating: 0, count: width * height * 4)
      ci.render(
        picture.transformed(
          by: .init(scaleX: CGFloat(width) / size.width, y: CGFloat(height) / size.height)),
        toBitmap: &pixels, rowBytes: width * 4, bounds: CGRect(x: 0, y: 0, width: width, height: height),
        format: .RGBA8, colorSpace: srgb)
      var sum = 0
      for i in stride(from: 0, to: pixels.count, by: 4) {
        sum += Int(pixels[i]) + Int(pixels[i + 1]) + Int(pixels[i + 2])
      }
      return Double(sum) / Double(width * height * 3)
    }
    practice(state)
    game.equip(skill: SwordForm.daoOne.equipped, to: .slot1)
    game.equip(skill: SwordForm.breakingWaves.equipped, to: .slot2)
    XCTAssertTrue(game.tryActivateSkill(slotIndex: 0, renderState: state))
    while let moment = state.swordMoment, moment.seconds < 0.9 { step() }
    let darkness = try XCTUnwrap(state.swordMoment).worldDim(reduced: false)
    XCTAssertGreaterThan(darkness, 0.2, "the gathering storm darkens the world")
    let held = try await brightness()
    state.interruptSkillCasting(reason: "dodge_interrupt")
    XCTAssertTrue(game.tryActivateSkill(slotIndex: 1, renderState: state))
    step()
    XCTAssertEqual(state.swordMoment?.form, .breakingWaves, "a cast is started over the storm")
    XCTAssertEqual(state.swordEchoes.map(\.form), [.daoOne], "which the picture still holds")
    let next = try await brightness()
    // The world the storm no longer darkened would come out a third brighter.
    XCTAssertEqual(next, held, accuracy: held * Double(darkness) / 4, "the storm's darkness is still drawn")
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

  /// A connected strike stops the fight for the form's hit-stop. Contact time, which the flash, the ring and the
  /// camera's jolt follow, keeps real time through it. A miss never holds the form, and a menu holds both clocks.
  func testAConnectedStrikeHoldsTheFormForItsHitStopWhileContactTimeRuns() async throws {
    let game = await makePlayableGame(for: self)
    let state = RenderState()
    let wasMuted = AudioService.shared.isMuted
    AudioService.shared.isMuted = true
    defer { AudioService.shared.isMuted = wasMuted }
    let step: Float = 1 / 120
    func cast(_ form: SwordForm, in game: GameStateManager) {
      practice(state)
      game.equip(skill: form.equipped, to: .slot1)
      XCTAssertTrue(
        game.tryActivateSkill(slotIndex: 0, renderState: state),
        "\(form.title): \(state.combatDummy.lastMessage), phase \(state.arenaPhase), playable \(game.canPlay)")
    }
    for form in SwordForm.allCases where form != .cloudWithoutForm {
      cast(form, in: game)
      XCTAssertGreaterThanOrEqual(form.hitStop, 0.04, form.title)
      XCTAssertLessThanOrEqual(form.hitStop, 0.15, form.title)
      for _ in 0..<600 {
        let before = try XCTUnwrap(state.swordMoment, form.title)
        state.update(dt: step)
        let after = try XCTUnwrap(state.swordMoment, form.title)
        if after.sinceContact != nil { break }
        XCTAssertEqual(after.seconds - before.seconds, step, accuracy: 1e-5, form.title)
      }
      let struck = try XCTUnwrap(state.swordMoment, form.title)
      XCTAssertTrue(struck.connected, form.title)
      XCTAssertEqual(struck.sinceContact, 0, form.title)
      XCTAssertGreaterThanOrEqual(struck.afterImpact, -0.0002, form.title)
      XCTAssertLessThan(struck.afterImpact, step + 0.0002, form.title)
      for k in 1...Int((form.hitStop + 0.05) * 120) {
        state.update(dt: step)
        let moment = try XCTUnwrap(state.swordMoment, form.title)
        let real = Float(k) * step
        XCTAssertEqual(try XCTUnwrap(moment.sinceContact), real, accuracy: 1e-4, form.title)
        XCTAssertEqual(
          moment.seconds - struck.seconds, max(0, real - form.hitStop), accuracy: 1e-4, form.title)
        if k == 2 {
          // A menu opened during the hold stops contact time too, and the hold resumes where it was.
          state.enterArenaPhase(.held)
          for _ in 0..<12 { state.update(dt: step) }
          XCTAssertEqual(state.swordMoment, moment, form.title)
          state.enterArenaPhase(.live)
        }
      }
    }
    // A released stroke that finds nobody in reach is never held and never gains contact time. A fresh game has the
    // form off cooldown.
    cast(.breakingWaves, in: await makePlayableGame(for: self))
    state.combatDummy.position = SIMD3(80, 0, -31)
    var previous = try XCTUnwrap(state.swordMoment)
    for _ in 0..<600 {
      state.update(dt: step)
      guard let moment = state.swordMoment else { break }
      XCTAssertNil(moment.sinceContact)
      XCTAssertFalse(moment.connected)
      XCTAssertEqual(moment.seconds - previous.seconds, step, accuracy: 1e-5)
      previous = moment
    }
    XCTAssertNil(state.swordMoment)
    XCTAssertGreaterThan(previous.afterImpact, 0.3)
  }

  /// The steel leaves a wake only inside its stroke, from just before the release to the settle, and only as bright as
  /// the tip is fast. Its newest row is the blade as drawn.
  func testTheBladeWakeShowsOnlyInsideTheStrokeAndOnlyAsBrightAsTheTipIsFast() throws {
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let renderer = MetalRenderer(
      device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
    let state = RenderState()
    try loadBundledCourt(state, renderer, device)
    let player = try XCTUnwrap(state.character3DRenderer?.authoredRigPlayer)
    let bank = try XCTUnwrap(player.rig.swordplay)
    let drawnTip = SIMD3<Float>(0.31, 1.62, -0.84)
    func wake(_ form: SwordForm, at seconds: Float) throws -> [SwordVertex] {
      let action = try XCTUnwrap(player.swordActions[form.rawValue])
      let moment = SwordMoment(
        form: form, seconds: seconds, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0)
      var geometry = SwordArtGeometry(moment: moment, eye: SIMD3(4.45, 1.93, -3.08), reduced: false)
      geometry.build(
        action: action, bank: bank, model: matrix_identity_float4x4, liveTip: drawnTip)
      return geometry.vertices.filter { $0.normal.w == 5 }
    }
    for form in SwordForm.allCases {
      let action = try XCTUnwrap(player.swordActions[form.rawValue])
      // Between baked frames the edge follows the cut round: even the fastest stroke keeps nine tenths of the blade,
      // where a straight chord between two frames would shorten it to less.
      for frame in 0..<(action.edges.count - 1) {
        let baked = action.edge(atFrame: Float(frame))
        let between = action.edge(atFrame: Float(frame) + 0.5)
        XCTAssertGreaterThan(
          simd_distance(between.heel, between.tip), 0.88 * simd_distance(baked.heel, baked.tip),
          "\(form.title) \(frame)")
      }
      // The stroke's window opens three frames before the release and closes at the settle, fading in over a twentieth
      // of a second and out over a tenth.
      let opens = Float(form.beats.release - 3) / 30
      let closes = Float(form.beats.settle) / 30
      XCTAssertEqual(SwordArtGeometry.wakeWindow(form), opens...closes, form.title)
      for frame in 0...(form.beats.release - 3) {
        XCTAssertTrue(try wake(form, at: Float(frame) / 30).isEmpty, "\(form.title) wind-up \(frame)")
      }
      let after = closes + SwordArtGeometry.wakeSpan + 0.01
      XCTAssertTrue(try wake(form, at: after).isEmpty, "\(form.title) settled")
      for (edgeOfWindow, label) in [(opens + 0.005, "opening"), (closes - 0.008, "closing")] {
        let speed = action.tipSpeed(atFrame: edgeOfWindow * 30)
        let newest = try wake(form, at: edgeOfWindow).filter { $0.detail.x == 0 }
        XCTAssertLessThanOrEqual(
          newest.map(\.color.w).max() ?? 0, 0.05 * SwordMoment.ease(4, 13, speed) + 1e-6,
          "\(form.title) \(label)")
      }
      let frames = Array((form.beats.release - 1)...(form.beats.settle - 3))
      let fastest = try XCTUnwrap(
        frames.max { action.tipSpeed(atFrame: Float($0)) < action.tipSpeed(atFrame: Float($1)) })
      let seconds = Float(fastest) / 30
      let glow = SwordArtGeometry.wakeGlow(action, form: form, seconds: seconds)
      XCTAssertEqual(
        glow, SwordMoment.ease(4, 13, action.tipSpeed(atFrame: Float(fastest))), accuracy: 1e-5,
        form.title)
      if form != .daoOne && form != .cloudWithoutForm {
        XCTAssertGreaterThan(glow, 0.95, "\(form.title) cuts fast enough to leave a full wake")
      }
      let strip = try wake(form, at: seconds)
      // A body dissolving into cloud takes its steel's wake with it.
      let presence =
        1
        - SwordMoment(
          form: form, seconds: seconds, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0
        ).bodyDissolve
      if presence <= 0.01 {
        XCTAssertTrue(strip.isEmpty, "\(form.title): steel gone into cloud leaves no wake")
      }
      guard glow * presence > 0.01 else { continue }
      XCTAssertEqual(strip.count, (SwordArtGeometry.wakeRows - 1) * 6, form.title)
      let newest = strip.filter { $0.detail.x == 0 }
      XCTAssertFalse(newest.isEmpty, form.title)
      XCTAssertTrue(newest.allSatisfy { abs($0.color.w - glow * presence) < 1e-5 }, form.title)
      let edge = try XCTUnwrap(newest.first { $0.detail.y == 1 })
      XCTAssertEqual(
        simd_distance(SIMD3(edge.position.x, edge.position.y, edge.position.z), drawnTip), 0,
        accuracy: 1e-5, form.title)
      // A crescent, not a fan: the newest row spans the outer seven tenths of the drawn blade and the oldest only the
      // tip's own path, so a fast cut never fills the whole arc it swept.
      func span(atAge age: Float) throws -> Float {
        let row = strip.filter { $0.detail.x == age }
        let inner = try XCTUnwrap(row.first { $0.detail.y == 0 }, form.title).position
        let outer = try XCTUnwrap(row.first { $0.detail.y == 1 }, form.title).position
        return simd_distance(SIMD3(inner.x, inner.y, inner.z), SIMD3(outer.x, outer.y, outer.z))
      }
      let current = action.edge(atFrame: seconds * 30)
      XCTAssertEqual(
        try span(atAge: 0), 0.70 * simd_distance(current.heel, drawnTip), accuracy: 1e-4, form.title)
      let oldest = action.edge(atFrame: (seconds - SwordArtGeometry.wakeSpan) * 30)
      XCTAssertLessThan(
        try span(atAge: 1), 0.12 * simd_distance(oldest.heel, oldest.tip), form.title)
    }
    // Through Cloud Without Form's whole stroke the wake is never brighter than what is left of her.
    let cloud = SwordForm.cloudWithoutForm
    let stroke = SwordArtGeometry.wakeWindow(cloud)
    var shownWhileGoing = 0
    for step in 0...Int((stroke.upperBound - stroke.lowerBound) * 60) {
      let seconds = stroke.lowerBound + Float(step) / 60
      let left =
        1
        - SwordMoment(
          form: cloud, seconds: seconds, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0
        ).bodyDissolve
      let strip = try wake(cloud, at: seconds)
      if left < 0.5 { shownWhileGoing += strip.count }
      XCTAssertTrue(strip.allSatisfy { $0.color.w <= left + 1e-5 }, "\(cloud.title) at \(seconds)")
    }
    XCTAssertGreaterThan(shownWhileGoing, 0, "the wake shows while she goes into cloud")
  }

  /// A landed blow flashes toward the lens and sends a ring out over the court, both on contact time so they play
  /// through the hit-stop. The flash is gone within three tenths of a second and the ring within seven; heavier forms
  /// land bigger. A miss, or Cloud Without Form, shows neither.
  func testALandedBlowFlashesAndRingsTheCourtOnContactTimeAndAMissShowsNeither() throws {
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let renderer = MetalRenderer(
      device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
    let state = RenderState()
    try loadBundledCourt(state, renderer, device)
    let player = try XCTUnwrap(state.character3DRenderer?.authoredRigPlayer)
    let bank = try XCTUnwrap(player.rig.swordplay)
    let eye = SIMD3<Float>(4.45, 1.93, -3.08)
    let target = SIMD3<Float>(0, 0, -3.45)
    // The fighters hold on the impact frame while contact time runs, as they do through a hit-stop.
    func effects(_ form: SwordForm, contact: Float?, reduced: Bool = false) throws -> [SwordVertex] {
      let action = try XCTUnwrap(player.swordActions[form.rawValue])
      let moment = SwordMoment(
        form: form, seconds: Float(form.impactFrame) / 30, origin: .zero, target: target,
        heading: 0, sinceContact: contact)
      var geometry = SwordArtGeometry(moment: moment, eye: eye, reduced: reduced)
      geometry.build(action: action, bank: bank, model: matrix_identity_float4x4)
      return geometry.vertices
    }
    func flash(_ vertices: [SwordVertex]) -> [SwordVertex] {
      vertices.filter {
        $0.normal.w == 6 && $0.detail.w == SwordArtGeometry.FlashRole.blow.rawValue
      }
    }
    func ring(_ vertices: [SwordVertex]) -> [SwordVertex] { vertices.filter { $0.normal.w == 8 } }
    func spread(_ vertices: [SwordVertex]) -> Float {
      vertices.map { hypot($0.position.x - target.x, $0.position.z - target.z) }.max() ?? 0
    }
    func centre(_ vertices: [SwordVertex]) -> SIMD3<Float> {
      vertices.reduce(SIMD3<Float>.zero) { $0 + $1.position.xyzForTest } / Float(vertices.count)
    }
    for contact: Float? in [nil, 0, 0.1] {
      let cloud = try effects(.cloudWithoutForm, contact: contact)
      XCTAssertTrue(flash(cloud).isEmpty && ring(cloud).isEmpty, "流云无相 strikes nobody")
    }
    var reach: [SwordForm: (flash: Float, ring: Float)] = [:]
    for form in SwordForm.allCases where form != .cloudWithoutForm {
      let missed = try effects(form, contact: nil)
      XCTAssertTrue(flash(missed).isEmpty && ring(missed).isEmpty, "\(form.title) missed")
      let struck = try effects(form, contact: 0)
      let burst = flash(struck)
      XCTAssertEqual(burst.count, 6, form.title)
      let middle = centre(burst)
      let lens = simd_normalize(eye - middle)
      XCTAssertTrue(
        burst.allSatisfy { abs(simd_dot($0.position.xyzForTest - middle, lens)) < 1e-4 },
        "\(form.title) faces the lens")
      if form == .daoOne {
        XCTAssertGreaterThan(middle.y, 2.5, "道生一剑 lands in the storm's eye")
      } else {
        // The body the blow lands on must not hide it: the flash stands outside the receiver, on the lens's side.
        let axis = SIMD3(target.x, middle.y, target.z)
        XCTAssertGreaterThan(
          simd_distance(middle, axis), SwordArtGeometry.receiverRadius, "\(form.title) outside")
        XCTAssertLessThan(
          simd_distance(middle, eye), simd_distance(axis, eye) - SwordArtGeometry.receiverRadius,
          "\(form.title) on the lens's side")
      }
      // Dust rises from the court just outside the receiver, never from inside it.
      let dust = try effects(form, contact: 0.05).filter { $0.normal.w == -1 && $0.detail.y < 1 }
      XCTAssertFalse(dust.isEmpty, form.title)
      XCTAssertTrue(
        dust.allSatisfy {
          hypot($0.detail.x - target.x, $0.detail.z - target.z) > SwordArtGeometry.receiverRadius
        }, "\(form.title) dust")
      XCTAssertFalse(ring(struck).isEmpty, form.title)
      XCTAssertTrue(
        ring(struck).allSatisfy { abs($0.position.y) < 0.05 && $0.normal.y == 1 },
        "\(form.title) lies on the court")
      let fading = try effects(form, contact: 0.1)
      XCTAssertLessThan(
        flash(fading).map(\.color.w).max() ?? 0, (burst.map(\.color.w).max() ?? 0) * 0.5, form.title)
      let calmer = try effects(form, contact: 0.1, reduced: true)
      XCTAssertLessThan(
        flash(calmer).map(\.color.w).max() ?? 0, flash(fading).map(\.color.w).max() ?? 0,
        "\(form.title) under reduced motion")
      XCTAssertTrue(flash(try effects(form, contact: 0.3)).isEmpty, "\(form.title) flash gone")
      // It fades out rather than being cut off: a frame before its life is over there is nothing of it left to see.
      XCTAssertLessThan(
        flash(try effects(form, contact: SwordArtGeometry.flashLife - 1 / 60)).map(\.color.w).max() ?? 0,
        0.01, "\(form.title) flash fades out")
      XCTAssertTrue(ring(try effects(form, contact: 0.7)).isEmpty, "\(form.title) ring gone")
      let radii = try [0, 0.1, 0.3].map { spread(ring(try effects(form, contact: $0))) }
      XCTAssertTrue(radii[0] < radii[1] && radii[1] < radii[2], "\(form.title) ring runs out \(radii)")
      // What the blow throws moves on contact time while the fighters hold.
      let thrown = { (vertices: [SwordVertex]) in vertices.filter { $0.normal.w <= 0 }.map(\.position) }
      XCTAssertNotEqual(thrown(struck), thrown(try effects(form, contact: 0.12)), form.title)
      XCTAssertGreaterThan(
        try effects(form, contact: 0.2).filter { $0.normal.w == -1 }.count,
        struck.filter { $0.normal.w == -1 }.count, "\(form.title) dust rolls on contact time")
      reach[form] = (spread(flash(try effects(form, contact: 0.12))), radii[2])
    }
    let order: [SwordForm] = [.startledBough, .breakingWaves, .overCangzhou, .whiteStag, .daoOne]
    for (lighter, heavier) in zip(order, order.dropFirst()) {
      let light = try XCTUnwrap(reach[lighter])
      let heavy = try XCTUnwrap(reach[heavier])
      XCTAssertLessThan(light.flash, heavy.flash, "\(lighter.title) < \(heavier.title)")
      XCTAssertLessThan(light.ring, heavy.ring, "\(lighter.title) < \(heavier.title)")
    }
  }

  /// A landed blow jolts the lens on contact time, so the jolt plays through the hit-stop while the fighters hold. It
  /// starts from rest, dies away within three quarters of a second and grows with the form's weight. A miss, Cloud
  /// Without Form and reduced motion leave the lens on its framing.
  func testALandedBlowJoltsTheLensOnContactTimeAndAMissDoesNot() {
    let base = CameraPose(
      eye: SIMD3(4.45, 1.93, -3.08), target: SIMD3(0, 1.01, -1.02), fieldOfView: 38)
    func pose(_ form: SwordForm, seconds: Float, contact: Float?, reduced: Bool = false)
      -> CameraPose
    {
      SwordMoment(
        form: form, seconds: seconds, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0,
        sinceContact: contact
      ).camera(base, reduceMotion: reduced)
    }
    func moved(_ a: CameraPose, _ b: CameraPose) -> Float {
      max(simd_distance(a.eye, b.eye), simd_distance(a.target, b.target))
    }
    var peaks: [SwordForm: Float] = [:]
    for form in SwordForm.allCases {
      let struck = Float(form.impactFrame) / 30
      let framing = pose(form, seconds: struck, contact: nil)
      // Between the impact and the settle the framing holds still, and a miss leaves the lens on it.
      for step in 1...5 {
        let later = struck + Float(step) * 0.015
        XCTAssertEqual(
          moved(pose(form, seconds: later, contact: nil), framing), 0, accuracy: 1e-5,
          "\(form.title) miss \(step)")
      }
      XCTAssertEqual(
        moved(pose(form, seconds: struck, contact: 0), framing), 0, accuracy: 1e-5,
        "\(form.title) starts from rest")
      XCTAssertEqual(
        pose(form, seconds: struck, contact: 0.05, reduced: true), base, "\(form.title) reduced")
      let peak = stride(from: Float(0.001), through: 0.25, by: 0.001).map {
        moved(pose(form, seconds: struck, contact: $0), framing)
      }.max() ?? 0
      XCTAssertLessThan(
        moved(pose(form, seconds: struck, contact: 0.75), framing), 0.001, "\(form.title) settles")
      peaks[form] = peak
    }
    XCTAssertEqual(peaks[.cloudWithoutForm], 0, "流云无相 strikes nobody")
    XCTAssertGreaterThan(peaks[.startledBough] ?? 0, 0.01, "even the lightest blow is felt")
    XCTAssertLessThan(peaks[.daoOne] ?? .infinity, 0.35, "the heaviest blow keeps the framing")
    let order: [SwordForm] = [.startledBough, .breakingWaves, .overCangzhou, .whiteStag, .daoOne]
    for (lighter, heavier) in zip(order, order.dropFirst()) {
      XCTAssertLessThan(
        peaks[lighter] ?? .infinity, peaks[heavier] ?? 0, "\(lighter.title) < \(heavier.title)")
    }
    XCTAssertEqual(peaks[.dappledCanopy] ?? 0, peaks[.startledBough] ?? 1, accuracy: 1e-4)
    XCTAssertEqual(peaks[.drivingRain] ?? 0, peaks[.breakingWaves] ?? 1, accuracy: 1e-4)
  }

  /// The baked performances and their sword-art bank, from the bundled training court.
  private func swordplay() throws -> (player: CharacterRigPlayer, bank: SwordArtBank) {
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let renderer = MetalRenderer(
      device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
    let state = RenderState()
    try loadBundledCourt(state, renderer, device)
    let player = try XCTUnwrap(state.character3DRenderer?.authoredRigPlayer)
    return (player, try XCTUnwrap(player.rig.swordplay))
  }

  /// A form's effects `seconds` into it, cast at a receiver 3.45 m ahead and seen from the side.
  private func effects(
    _ form: SwordForm, at seconds: Float, contact: Float? = nil, reduced: Bool = false,
    in play: (player: CharacterRigPlayer, bank: SwordArtBank), liveTip: SIMD3<Float>? = nil
  ) throws -> SwordArtGeometry {
    let action = try XCTUnwrap(play.player.swordActions[form.rawValue])
    let moment = SwordMoment(
      form: form, seconds: seconds, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0,
      sinceContact: contact)
    var geometry = SwordArtGeometry(moment: moment, eye: SIMD3(4.45, 1.93, -3.08), reduced: reduced)
    geometry.build(
      action: action, bank: play.bank, model: matrix_identity_float4x4, liveTip: liveTip)
    return geometry
  }

  /// The steel's ribbon and its wake go into cloud with her whichever cast took her there: as far as the casts shown
  /// with this one hold her, and as far as its own cast took her, which a cast cut short does not give back as it lets
  /// go.
  func testTheSteelsRibbonAndWakeGoIntoCloudWithHer() throws {
    let play = try swordplay()
    /// The opacity of each vertex of the steel's ribbon, which is drawn first, two segments along the blade, and of
    /// its wake.
    func steel(_ moment: SwordMoment) throws -> (ribbon: [Float], wake: [Float]) {
      let action = try XCTUnwrap(play.player.swordActions[moment.form.rawValue])
      var geometry = SwordArtGeometry(moment: moment, eye: SIMD3(4.45, 1.93, -3.08), reduced: false)
      geometry.build(action: action, bank: play.bank, model: matrix_identity_float4x4)
      return (
        geometry.vertices.prefix(12).filter { $0.normal.w == 3 }.map(\.color.w),
        geometry.vertices.filter { $0.normal.w == 5 }.map(\.color.w)
      )
    }
    // A blade in the thick of its stroke, where its wake shows brightest.
    let form = SwordForm.breakingWaves
    let action = try XCTUnwrap(play.player.swordActions[form.rawValue])
    let window = SwordArtGeometry.wakeWindow(form)
    func wake(_ seconds: Float) -> Float { SwordArtGeometry.wakeGlow(action, form: form, seconds: seconds) }
    let brightest = try XCTUnwrap(
      stride(from: window.lowerBound, through: window.upperBound, by: 1 / 120).max { wake($0) < wake($1) })
    let stroke = SwordMoment(
      form: form, seconds: brightest, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0)
    var held = stroke
    held.cloudAround = 0.6
    let clear = try steel(stroke), clouded = try steel(held)
    XCTAssertEqual(clear.ribbon.count, 12, "the steel's ribbon")
    XCTAssertGreaterThan(clear.wake.max() ?? 0, 0.3, "the stroke's wake")
    XCTAssertEqual(clouded.ribbon.count, clear.ribbon.count)
    XCTAssertEqual(clouded.wake.count, clear.wake.count)
    for (shown, whole) in zip(clouded.ribbon + clouded.wake, clear.ribbon + clear.wake) {
      XCTAssertEqual(shown, whole * 0.4, accuracy: 1e-4, "the cloud around her holds back her steel's light")
    }
    // Cloud Without Form cut short: as it lets go, its steel's ribbon only fades with it.
    let cloud = SwordMoment(
      form: .cloudWithoutForm, seconds: 0.4, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0)
    var lettingGo = cloud
    lettingGo.fade = 0.5
    let whole = try steel(cloud), half = try steel(lettingGo)
    XCTAssertGreaterThan(cloud.castDissolve, 0.5, "the cloud has taken most of her")
    XCTAssertEqual(whole.ribbon.count, 12, "what the cloud has left of her steel's ribbon")
    XCTAssertEqual(half.ribbon.count, whole.ribbon.count)
    for (shown, all) in zip(half.ribbon, whole.ribbon) {
      XCTAssertEqual(shown, all * 0.5, accuracy: 1e-4, "it only fades")
    }
  }

  /// The edge glints as the stroke is let go: a small star at the drawn tip for a moment at the release, then gone.
  /// Cloud Without Form, whose steel goes into cloud, has none.
  func testTheEdgeGlintsAtTheReleaseAndOnlyThen() throws {
    let play = try swordplay()
    let drawnTip = SIMD3<Float>(0.31, 1.62, -0.84)
    func glint(_ form: SwordForm, at seconds: Float) throws -> [SwordVertex] {
      try effects(form, at: seconds, in: play, liveTip: drawnTip).vertices.filter {
        $0.normal.w == 6 && $0.detail.w == SwordArtGeometry.FlashRole.glint.rawValue
      }
    }
    for form in SwordForm.allCases {
      let release = Float(form.beats.release) / 30
      // Before the release and once its moment is over, at every step of a 120 Hz frame, there is no glint.
      for step in -12...48 {
        let since = Float(step) / 120
        guard since < 0 || since >= SwordArtGeometry.glintLife + 1e-4 else { continue }
        XCTAssertTrue(try glint(form, at: release + since).isEmpty, "\(form.title) at \(since)")
      }
      let shown = try glint(form, at: release)
      guard form != .cloudWithoutForm else {
        XCTAssertTrue(shown.isEmpty, "流云无相 has no steel left to glint")
        continue
      }
      XCTAssertEqual(shown.count, 6, form.title)
      let middle = shown.reduce(SIMD3<Float>.zero) { $0 + $1.position.xyzForTest } / 6
      XCTAssertEqual(simd_distance(middle, drawnTip), 0, accuracy: 1e-4, form.title)
      let fading = try glint(form, at: release + SwordArtGeometry.glintLife * 0.5)
      XCTAssertLessThan(
        fading.map(\.color.w).max() ?? 0, (shown.map(\.color.w).max() ?? 0) * 0.5, form.title)
    }
  }

  /// Nothing outlives the cast: a frame before the moment ends every effect has faded out, landed or not, so the end
  /// of the moment cuts nothing visible off. Until its last moments nothing fades early.
  func testEveryEffectHasFadedOutAFrameBeforeTheCastEnds() throws {
    let play = try swordplay()
    for form in SwordForm.allCases {
      let end = Float(form.beats.end) / 30
      for contact: Float? in form == .cloudWithoutForm ? [nil] : [nil, 0, 0.25, 0.4] {
        let last = try effects(form, at: end - 1 / 60, contact: contact, in: play)
        XCTAssertLessThan(
          last.vertices.map(\.color.w).max() ?? 0, 0.01, "\(form.title) \(String(describing: contact))")
        XCTAssertLessThan(last.flare.w, 0.001, form.title)
        // The light the steel and the blow throw on her, the court and the receiver goes out with them.
        let lamps = SwordLamps(
          SwordMoment(
            form: form, seconds: end - 1 / 60, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0,
            sinceContact: contact),
          tip: .zero, reduced: false)
        XCTAssertLessThan(lamps.edgeColor.w, 0.01, "\(form.title) blade light")
        XCTAssertLessThan(lamps.contactColor.w, 0.01, "\(form.title) receiver light")
      }
      let early = SwordMoment(
        form: form, seconds: end - 0.16, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0)
      XCTAssertEqual(early.closing, 1, form.title)
    }
  }

  /// A landed blow's bloom centres on the contact and is gone within a few frames; it is weaker under reduced motion.
  /// A miss, a blow behind the lens, or no blow at all washes nothing.
  func testALandedBlowsBloomCentresOnTheContactForAFewFrames() throws {
    let play = try swordplay()
    for form in SwordForm.allCases where form != .cloudWithoutForm {
      let impact = try XCTUnwrap(form.impact)
      let seconds = Float(form.impactFrame) / 30
      XCTAssertEqual(try effects(form, at: seconds, in: play).flare.w, 0, "\(form.title) missed")
      let struck = try effects(form, at: seconds, contact: 0, in: play)
      XCTAssertEqual(struck.flare.w, impact.flare, accuracy: 1e-6, form.title)
      // The bloom centres on the blow itself, the flash standing just off it toward the lens.
      let burst = struck.vertices.filter {
        $0.normal.w == 6 && $0.detail.w == SwordArtGeometry.FlashRole.blow.rawValue
      }
      XCTAssertEqual(burst.count, 6, form.title)
      let middle = burst.reduce(SIMD3<Float>.zero) { $0 + $1.position.xyzForTest } / 6
      XCTAssertEqual(
        simd_distance(SIMD3(struck.flare.x, struck.flare.y, struck.flare.z), middle),
        SwordArtGeometry.flashStandOff, accuracy: 1e-4, form.title)
      XCTAssertEqual(struck.glowLift, 1, accuracy: 1e-6, form.title)
      XCTAssertLessThan(
        try effects(form, at: seconds, contact: 0.1, in: play).flare.w, impact.flare * 0.06,
        form.title)
      XCTAssertEqual(
        try effects(form, at: seconds, contact: 0, reduced: true, in: play).flare.w,
        impact.flare * 0.4, accuracy: 1e-6, form.title)
    }
    XCTAssertEqual(
      try effects(.cloudWithoutForm, at: 0.5, contact: 0, in: play).flare.w, 0, "流云无相")
    let lens = try CameraProjection(near: 0.1, far: 100)
    let pose = CameraPose(eye: SIMD3(0, 1, 5), target: SIMD3(0, 1, 0), fieldOfView: 40)
    let aspect: Float = 16.0 / 9
    let viewProjection = try lens.matrix(fieldOfView: 40, aspect: aspect) * pose.viewMatrix()
    func placed(_ flare: SIMD4<Float>) -> SwordArtRenderer.Flare {
      SwordArtRenderer.flare(
        SwordArtRenderer.Packet(
          effects: nil, parts: [], bladeModel: matrix_identity_float4x4, bladeAlpha: 0,
          lights: SwordLamps(), flare: flare, flareTint: SIMD3(1, 0.9, 0.8), glowLift: 0.5, dim: 0, glow: 1),
        viewProjection: viewProjection, aspect: aspect)
    }
    let centred = placed(SIMD4(0, 1, 0, 0.3))
    XCTAssertEqual(centred.centre.x, 0.5, accuracy: 1e-5)
    XCTAssertEqual(centred.centre.y, 0.5, accuracy: 1e-5)
    XCTAssertEqual(centred.centre.z, 0.3)
    XCTAssertEqual(centred.centre.w, aspect)
    XCTAssertEqual(centred.tint, SIMD4(1, 0.9, 0.8, 0.5))
    let upperRight = placed(SIMD4(1, 1.5, 0, 0.3))
    XCTAssertGreaterThan(upperRight.centre.x, 0.5)
    XCTAssertLessThan(upperRight.centre.y, 0.5, "the picture runs downward")
    XCTAssertEqual(placed(SIMD4(0, 1, 9, 0.3)).centre.z, 0, "behind the lens")
    XCTAssertEqual(placed(SIMD4(0, 1, 0, 0)).centre.z, 0, "no blow")
    XCTAssertEqual(placed(SIMD4(0, 1, 0, 0)).tint.w, 0.5, "the glow keeps its lift")
  }

  /// Only Dao One's gathering storm darkens the world: from nothing at three tenths of a second to three tenths at the
  /// release, held to the blow and lifted within 0.4 s of it; half as far under reduced motion.
  func testOnlyDaoOnesGatheringStormDarkensTheWorld() {
    func dim(_ form: SwordForm, _ seconds: Float, reduced: Bool = false) -> Float {
      SwordMoment(
        form: form, seconds: seconds, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0
      ).worldDim(reduced: reduced)
    }
    for form in SwordForm.allCases where form != .daoOne {
      for frame in 0...form.beats.end {
        XCTAssertEqual(dim(form, Float(frame) / 30), 0, form.title)
      }
    }
    let dao = SwordForm.daoOne
    let release = Float(dao.beats.release) / 30
    let impact = Float(dao.impactFrame) / 30
    XCTAssertEqual(dim(dao, 0.3), 0)
    XCTAssertEqual(dim(dao, release), 0.3, accuracy: 1e-6)
    XCTAssertEqual(dim(dao, impact), 0.3, accuracy: 1e-6)
    XCTAssertEqual(dim(dao, impact + 0.4), 0, accuracy: 1e-6)
    XCTAssertEqual(dim(dao, release, reduced: true), 0.15, accuracy: 1e-6)
    for frame in 0...dao.beats.end {
      XCTAssertLessThanOrEqual(dim(dao, Float(frame) / 30), 0.3 + 1e-6)
    }
  }

  /// The lens settles on the stroke well before the release, so the release plays to a still frame. Until then it
  /// moves steadily away from the player's framing.
  func testTheLensHasSettledOnTheStrokeBeforeTheRelease() {
    let base = CameraPose(
      eye: SIMD3(4.45, 1.93, -3.08), target: SIMD3(0, 1.01, -1.02), fieldOfView: 38)
    func pose(_ form: SwordForm, _ seconds: Float) -> CameraPose {
      SwordMoment(
        form: form, seconds: seconds, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0
      ).camera(base, reduceMotion: false)
    }
    func moved(_ a: CameraPose, _ b: CameraPose) -> Float {
      max(simd_distance(a.eye, b.eye), simd_distance(a.target, b.target))
    }
    for form in SwordForm.allCases {
      let release = Float(form.beats.release) / 30
      let settled = release * (form == .daoOne ? 0.4 : 0.6)
      XCTAssertEqual(pose(form, 0), base, form.title)
      XCTAssertEqual(pose(form, Float(form.beats.end) / 30), base, "\(form.title) hands the lens back")
      XCTAssertEqual(moved(pose(form, settled), pose(form, release)), 0, accuracy: 1e-5, form.title)
      var last: Float = 0
      for step in 1...10 {
        let gone = moved(pose(form, settled * Float(step) / 10), base)
        XCTAssertGreaterThan(gone, last, "\(form.title) \(step)")
        last = gone
      }
    }
  }

  func testWideCastUsesThePictureWidthAndLeavesTheStagAndStormInsideTheGate() throws {
    let base = CameraPose(eye: SIMD3(4.45, 1.93, -3.08), target: SIMD3(0, 1.01, -1.02), fieldOfView: 38)
    let lens = try CameraProjection(near: 0.1, far: 100)
    for form in SwordForm.allCases {
      let target = SIMD3<Float>(0, 0, -3.45)
      let shot = SwordMoment(form: form, seconds: Float(form.impactFrame) / 30,
                             origin: .zero, target: target, heading: 0)
      var squareHeight: Float = 0
      for aspect: Float in [1, 0.8, 1.6, 16.0 / 9, 2.35] {
        let pose = shot.camera(base, reduceMotion: false, aspect: aspect)
        let vp = try lens.matrix(fieldOfView: pose.fieldOfView, aspect: aspect) * pose.viewMatrix()
        func project(_ point: SIMD3<Float>) -> SIMD3<Float> {
          let p = vp * SIMD4(point, 1)
          XCTAssertGreaterThan(p.w, 0)
          return p.xyzForTest / p.w
        }
        let height = project(SIMD3(0, 1.74, 0)).y - project(.zero).y
        if aspect == 1 { squareHeight = height }
        if aspect >= 1.6 && form == .breakingWaves {
          XCTAssertGreaterThan(height, 1.12 * squareHeight)
        }
        var points: [SIMD3<Float>] = [.zero, SIMD3(0, 2.32, 0), target]
        if form == .daoOne {
          points += [target + SIMD3(-1.31, 3.74, 0), target + SIMD3(1.31, 3.74, 0)]
        } else if form == .whiteStag {
          points += [SIMD3(0, 3.71, -0.79), target + SIMD3(0, 1.95, 0)]
        }
        for p in points {
          let q = project(p)
          XCTAssertLessThan(abs(q.x), 0.96, form.title)
          XCTAssertLessThan(abs(q.y), 0.93, form.title)
        }
        XCTAssertEqual(shot.camera(base, reduceMotion: true, aspect: aspect), base)
      }
    }
  }

  func testCangzhouClosesEveryArcOnTheSameBeatInBothMotionModes() throws {
    let play = try swordplay()
    let t = Float(SwordForm.overCangzhou.impactFrame) / 30
    for reduced in [false, true] {
      let arcs = try effects(.overCangzhou, at: t, contact: 0, reduced: reduced, in: play)
        .vertices.filter {
          $0.normal.w == 3 && $0.detail.x == 1 && $0.detail.w == 0
            && ($0.color.xyzForTest == SIMD3(0.78, 0.96, 1) || $0.color.xyzForTest == SIMD3(0.40, 0.67, 0.83))
        }
      XCTAssertEqual(arcs.count, (reduced ? 3 : 5) * 3)
      let aim = SIMD3<Float>(0, 1.05, -3.45 + SwordArtGeometry.receiverRadius)
      for end in stride(from: 0, to: arcs.count, by: 3) {
        let centre = (arcs[end].position.xyzForTest + arcs[end + 2].position.xyzForTest) * 0.5
        XCTAssertLessThan(simd_distance(centre, aim), 0.003)
      }
    }
  }

  func testLastRainThrustLeavesTheLiveBladeAndLandsOnTheDummy() throws {
    let play = try swordplay()
    let t = Float(SwordForm.drivingRain.impactFrame) / 30 - 0.047
    let steel = SIMD3<Float>(0.16, 1.52, -0.89)
    let start = try effects(.drivingRain, at: t, in: play, liveTip: steel).vertices.filter {
      $0.normal.w == 3 && $0.detail.x == 0 && $0.color.xyzForTest == SIMD3(0.79, 0.95, 1)
    }
    let a = try XCTUnwrap(start.first { $0.detail.y < 0 })
    let b = try XCTUnwrap(start.first { $0.detail.y > 0 })
    XCTAssertLessThan(simd_distance((a.position.xyzForTest + b.position.xyzForTest) / 2, steel), 0.001)
  }

  func testThunderColumnDescendsFromTheEyeThenCleavesDuringHitStop() throws {
    let play = try swordplay()
    let t = Float(SwordForm.daoOne.impactFrame) / 30
    func column(_ seconds: Float, contact: Float? = nil, quiet: Bool = false) throws -> [SwordVertex] {
      try effects(.daoOne, at: seconds, contact: contact, reduced: quiet, in: play)
        .vertices.filter { $0.normal.w == 11 }
    }
    XCTAssertTrue(try column(t - 0.71).isEmpty)
    let forming = try column(t - 0.32)
    let whole = try column(t, contact: 0)
    let split = try column(t, contact: SwordForm.daoOne.hitStop)
    let reduced = try column(t, contact: 0, quiet: true)
    XCTAssertGreaterThan(try XCTUnwrap(forming.map(\.position.y).min()), 1.2)
    XCTAssertEqual(try XCTUnwrap(whole.map(\.position.y).max()), 3.02, accuracy: 0.01)
    XCTAssertGreaterThan(try XCTUnwrap(whole.map(\.position.y).min()), 0)
    XCTAssertLessThan(try XCTUnwrap(whole.map(\.position.y).min()), 0.26)
    XCTAssertGreaterThan(try XCTUnwrap(split.map { abs($0.position.x) }.max()),
                         try XCTUnwrap(whole.map { abs($0.position.x) }.max()) + 0.05)
    XCTAssertLessThan(try XCTUnwrap(reduced.map(\.color.w).max()), try XCTUnwrap(whole.map(\.color.w).max()))
    XCTAssertTrue(try column(t + 0.65).isEmpty)
  }

  func testAllFortyNineRainStrokesAccelerateToTheAuthoredBeat() throws {
    let form = SwordForm.drivingRain
    XCTAssertEqual(SwordArtGeometry.rainCount, 49)
    let births = (0..<SwordArtGeometry.rainCount).map(SwordArtGeometry.rainBirth)
    XCTAssertEqual(births.first, 0)
    let intervals = zip(births.dropFirst(), births).map(-)
    for (earlier, later) in zip(intervals, intervals.dropFirst()) {
      XCTAssertGreaterThan(earlier, later)
      XCTAssertGreaterThan(later, 0)
    }
    let contact = try XCTUnwrap(births.last) + SwordArtGeometry.rainFlight
    XCTAssertEqual(contact, Float(form.impactFrame - form.beats.release) / 30, accuracy: 1e-6)
  }

  func testTheKunlunCurtainStandsBeforeTheStagAndSplitsOnTheSamePlane() throws {
    let play = try swordplay()
    let action = try XCTUnwrap(play.player.swordActions[SwordForm.whiteStag.rawValue])
    func arcs(_ t: Float, eye: SIMD3<Float>) throws -> [SIMD3<Float>] {
      let moment = try XCTUnwrap(RainStag.stroke(at: t))
      var geometry = SwordArtGeometry(moment: moment, eye: eye, reduced: false)
      geometry.build(action: action, bank: play.bank, model: matrix_identity_float4x4, liveTip: nil)
      let ribbon = geometry.vertices.filter { $0.normal.w == 3 && $0.color.xyzForTest == SIMD3(0.53, 0.79, 0.88) }
      guard ribbon.count.isMultiple(of: 6) else {
        XCTFail("Partial sword ribbon")
        return []
      }
      // Vertices across the two edges of each strip may face the camera.
      // Their centre line has to stay nailed to the defending hand.
      return stride(from: 0, to: ribbon.count, by: 6).map { index in
        (ribbon[index].position.xyzForTest + ribbon[index+1].position.xyzForTest) / 2
      }
    }
    let near = SIMD3<Float>(0.31, 7.31, 46.13)
    let opposite = SIMD3<Float>(8.91, 6.71, 47.17)
    let waiting = try arcs(25.79, eye: near)
    XCTAssertEqual(waiting.count, 100)
    let other = try arcs(26.43, eye: opposite)
    let impact = try arcs(26.5, eye: near)
    XCTAssertEqual(impact.count, waiting.count)
    XCTAssertEqual(other.count, waiting.count)
    for (a, b) in zip(waiting, other) { XCTAssertLessThan(simd_distance(a,b), 0.0001) }
    for (a, b) in zip(impact, waiting) { XCTAssertLessThan(simd_distance(a,b), 0.0001) }
    let split = try arcs(26.63, eye: near)
    XCTAssertEqual(split.count, waiting.count)
    for (a, b) in zip(impact, split) {
      XCTAssertGreaterThan(abs(b.x - RainStag.target.x), abs(a.x - RainStag.target.x) + 0.14)
    }
    XCTAssertTrue(try arcs(26.91, eye: opposite).isEmpty)
  }

  func testTheStagsCurtainSplitsOnContactAndFadesIndependentlyOfTheHeldPose() throws {
    let play = try swordplay()
    let t = Float(SwordForm.whiteStag.impactFrame) / 30
    func curtain(_ age: Float?, reduced: Bool = false) throws -> [SwordVertex] {
      try effects(.whiteStag, at: t, contact: age, reduced: reduced, in: play).vertices
        .filter { $0.normal.w == 3 && $0.color.xyzForTest == SIMD3(0.53, 0.79, 0.88) }
    }
    XCTAssertTrue(try curtain(nil).isEmpty)
    let start = try curtain(0)
    let split = try curtain(0.14)
    XCTAssertEqual(start.count, split.count)
    let bounds = { (v: [SwordVertex]) in v.map { abs($0.position.x) }.max() }
    XCTAssertGreaterThan(try XCTUnwrap(bounds(split)), try XCTUnwrap(bounds(start)) + 0.2)
    let thinned = try curtain(0.14, reduced: true)
    XCTAssertFalse(thinned.isEmpty)
    XCTAssertLessThan(thinned.count, split.count)
    XCTAssertTrue(try curtain(0.36).isEmpty)
  }

  func testRainResolvesIntoOneThrustAtTheReceiverAndDoesNotBloomAgainDuringHitStop() throws {
    let play = try swordplay()
    let form = SwordForm.drivingRain
    let impact = Float(form.impactFrame) / 30
    for reduced in [false, true] {
      func rain(_ seconds: Float, _ contact: Float? = nil) throws -> [SwordVertex] {
        try effects(form, at: seconds, contact: contact, reduced: reduced, in: play)
          .vertices.filter { $0.normal.w == 3 && $0.color.xyzForTest == SIMD3(0.49, 0.76, 0.96) }
      }
      XCTAssertGreaterThan(try rain(impact - 0.16).count, 42)
      XCTAssertTrue(try rain(impact, 0).isEmpty)
      XCTAssertTrue(try rain(impact, form.hitStop).isEmpty)
      let stroke = try effects(form, at: impact, contact: 0, reduced: reduced, in: play)
        .vertices.filter { $0.normal.w == 3 && $0.color.xyzForTest == SIMD3(0.79, 0.95, 1) }
      let tips = stroke.filter { $0.detail.x == 1 }
      XCTAssertEqual(tips.count, 3)
      let left = try XCTUnwrap(tips.first { $0.detail.y == -1 })
      let right = try XCTUnwrap(tips.first { $0.detail.y == 1 })
      let end = (left.position.xyzForTest + right.position.xyzForTest) * 0.5
      XCTAssertLessThan(simd_distance(end, SIMD3(0, 1, -3.45 + SwordArtGeometry.receiverRadius)), 0.001)
    }
  }

  func testBoughMovesBeforeAnyLeavesComeLoose() throws {
    let play = try swordplay()
    let release = Float(SwordForm.startledBough.beats.release) / 30
    let edge = try effects(.startledBough, at: release + 0.025, in: play).vertices
    XCTAssertTrue(edge.contains { $0.normal.w == 3 && $0.color.xyzForTest == SIMD3(0.79, 0.95, 1) })
    XCTAssertFalse(edge.contains { $0.normal.w == 7 })
    let wake = try effects(.startledBough, at: release + 0.15, in: play).vertices
    XCTAssertTrue(wake.contains { $0.normal.w == 7 })
  }

  /// The stag leaps down onto the receiver: at the blow its hooves are on the court and its front meets the receiver's
  /// surface without passing through it. From the blow it breaks into shards that fly apart and fade.
  func testTheStagLandsOnTheReceiverAndBreaksIntoShards() throws {
    let play = try swordplay()
    let form = SwordForm.whiteStag
    let impact = Float(form.impactFrame) / 30
    let target = SIMD3<Float>(0, 0, -3.45)
    func stag(_ seconds: Float) throws -> [SwordVertex] {
      try effects(form, at: seconds, contact: 0, in: play).vertices.filter { $0.normal.w == 2 }
    }
    func spread(_ vertices: [SwordVertex]) -> Float {
      let middle = vertices.reduce(SIMD3<Float>.zero) { $0 + $1.position.xyzForTest }
        / Float(max(1, vertices.count))
      return vertices.map { simd_distance($0.position.xyzForTest, middle) }.max() ?? 0
    }
    let landed = try stag(impact)
    XCTAssertFalse(landed.isEmpty)
    XCTAssertEqual(landed.map(\.position.y).min() ?? 1, 0, accuracy: 0.06, "hooves on the court")
    // The receiver stands ahead along -z: the stag's front is its least z.
    let front = landed.map(\.position.z).min() ?? 0
    let surface = target.z + SwordArtGeometry.receiverRadius
    XCTAssertGreaterThanOrEqual(front, surface - 0.03, "the stag meets the receiver's surface")
    XCTAssertLessThan(front, surface + 0.3, "the stag reaches the receiver")
    let breaking = try stag(impact + 0.2)
    XCTAssertGreaterThan(spread(breaking), spread(landed) * 1.2, "the shards fly apart")
    XCTAssertLessThan(
      breaking.map(\.color.w).max() ?? 1, landed.map(\.color.w).max() ?? 0, "the shards fade")
    XCTAssertTrue(try stag(impact + 0.5).isEmpty, "the stag is gone")
  }

  /// Reduced motion thins a burst out rather than cutting it short: the White Stag's fewer sparks still ring the whole
  /// blow, and Cloud Without Form's fewer puffs still bridge the whole way from her to where she comes out.
  func testReducedMotionThinsBurstsOutEvenly() throws {
    let play = try swordplay()
    let stag = SwordForm.whiteStag
    let pale = SIMD3<Float>(0.87, 0.98, 0.96)
    // A spark's ends and sides carry its own colour, and their mean is the spark's position.
    func burst(reduced: Bool) throws -> [SIMD3<Float>] {
      try effects(stag, at: Float(stag.impactFrame) / 30, contact: 0.1, reduced: reduced, in: play)
        .vertices.filter { $0.normal == .zero && $0.color.xyzForTest == pale }.map(\.position.xyzForTest)
    }
    func centre(_ points: [SIMD3<Float>]) -> SIMD3<Float> {
      points.reduce(SIMD3<Float>.zero, +) / Float(max(1, points.count))
    }
    let full = try burst(reduced: false)
    let thinned = try burst(reduced: true)
    XCTAssertFalse(thinned.isEmpty)
    XCTAssertLessThan(thinned.count, full.count)
    let blow = centre(full)
    let radius = full.map { simd_distance($0, blow) }.reduce(0, +) / Float(full.count)
    XCTAssertGreaterThan(radius, 0.2)
    XCTAssertLessThan(
      simd_distance(centre(thinned), blow), radius * 0.25, "the thinned sparks still ring the blow")
    let cloud = SwordForm.cloudWithoutForm
    let haze = SIMD3<Float>(0.61, 0.74, 0.78)
    // How far toward the receiver, 3.45 m ahead, the bridging puffs reach.
    func reach(_ frame: Int, reduced: Bool) throws -> Float? {
      try effects(cloud, at: Float(frame) / 30, reduced: reduced, in: play).vertices
        .filter { $0.normal.w == -1 && $0.color.xyzForTest == haze }.map { -$0.detail.z / 3.45 }.max()
    }
    var bridged = 0
    for frame in 0...cloud.beats.end {
      guard let whole = try reach(frame, reduced: false) else { continue }
      bridged += 1
      let thinner = try XCTUnwrap(try reach(frame, reduced: true), "frame \(frame)")
      XCTAssertGreaterThan(thinner, whole * 0.9, "frame \(frame): the thinned puffs still reach her landing")
    }
    XCTAssertGreaterThan(bridged, 0)
    // The wave's fewer droplets still come off the whole length of its lip.
    let wave = SwordForm.breakingWaves
    let silver = SIMD3<Float>(0.79, 0.95, 1)
    func farthestDroplet(reduced: Bool) throws -> Float {
      var farthest: Float = 0
      for frame in wave.beats.release...wave.beats.end {
        let droplets = try effects(wave, at: Float(frame) / 30, reduced: reduced, in: play).vertices
          .filter { $0.normal == .zero && $0.color.xyzForTest == silver }
        farthest = max(farthest, droplets.map { -$0.position.z }.max() ?? 0)
      }
      return farthest
    }
    let lip = try farthestDroplet(reduced: false)
    XCTAssertGreaterThan(lip, 1)
    XCTAssertGreaterThan(try farthestDroplet(reduced: true), lip * 0.8, "the thinned droplets span the lip")
    // Dao One's fewer shards still fly off the whole rim of its breaking storm.
    let dao = SwordForm.daoOne
    let eye = SIMD3<Float>(0, 3.02, -3.45)
    let gold = SIMD3<Float>(1, 0.72, 0.31)
    func shards(reduced: Bool) throws -> [SIMD3<Float>] {
      try effects(dao, at: Float(dao.impactFrame) / 30 + 0.1, reduced: reduced, in: play).vertices
        .filter { $0.normal == .zero && $0.color.xyzForTest == gold }.map(\.position.xyzForTest)
        .filter { simd_distance($0, eye) > 1 }
    }
    let rim = try shards(reduced: false)
    let fewer = try shards(reduced: true)
    XCTAssertFalse(fewer.isEmpty)
    XCTAssertLessThan(fewer.count, rim.count)
    let storm = centre(rim)
    let rimRadius = rim.map { simd_distance($0, storm) }.reduce(0, +) / Float(rim.count)
    XCTAssertGreaterThan(rimRadius, 1)
    XCTAssertLessThan(
      simd_distance(centre(fewer), storm), rimRadius * 0.25, "the thinned shards still ring the storm")
  }

  /// Dao One's storm answers a landed blow on contact time, like every other answer to it: while the hit-stop holds
  /// the form still, the storm's light falls away and its ring starts to break. A storm the stroke missed breaks on the
  /// form's own time.
  func testDaoOnesStormBreaksOnContactTimeThroughTheHitStop() throws {
    let play = try swordplay()
    let form = SwordForm.daoOne
    let impact = Float(form.impactFrame) / 30
    var held = SwordMoment(
      form: form, seconds: impact, origin: .zero, target: SIMD3(0, 0, -3.45), heading: 0,
      sinceContact: 0)
    let lit = SwordLamps(held, tip: .zero, reduced: false).contactColor.w
    held.sinceContact = form.hitStop
    XCTAssertLessThan(
      SwordLamps(held, tip: .zero, reduced: false).contactColor.w, lit * 0.5,
      "the storm's light falls away through the hit-stop")
    func ring(at seconds: Float, contact: Float?) throws -> Int {
      try effects(form, at: seconds, contact: contact, in: play).vertices.filter { $0.normal.w == 9 }
        .count
    }
    XCTAssertGreaterThan(try ring(at: impact, contact: 0), 0)
    XCTAssertLessThan(
      try ring(at: impact, contact: form.hitStop), try ring(at: impact, contact: 0),
      "the ring breaks while the hit-stop holds the form")
    XCTAssertLessThan(
      try ring(at: impact + form.hitStop, contact: nil), try ring(at: impact, contact: nil),
      "a missed storm breaks on the form's time")
  }

  /// The White Stag's translucent body veils the burst of its blow and never hides it: from the lens framing the cast
  /// from behind her, through the stag, the burst shows in the picture and in the glow mask the bloom is taken from.
  func testTheStagsBlowShowsThroughTheStag() throws {
    let play = try swordplay()
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let queue = try XCTUnwrap(device.makeCommandQueue())
    let art = try SwordArtRenderer(
      device: device, format: .bgra8Unorm, depth: .depth32Float, bank: play.bank)
    let form = SwordForm.whiteStag
    let (width, height) = (480, 270)
    let eye = SIMD3<Float>(0, 3.16, 6.48)
    let pose = CameraPose(eye: eye, target: SIMD3(0, 1.83, -1.725), fieldOfView: 41)
    let viewProjection =
      try CameraProjection(near: 0.08, far: 900).matrix(
        fieldOfView: 41, aspect: Float(width) / Float(height)) * pose.viewMatrix()
    func target(_ format: MTLPixelFormat) throws -> MTLTexture {
      let description = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: format, width: width, height: height, mipmapped: false)
      description.usage = [.renderTarget, .shaderRead]
      description.storageMode = format == .depth32Float ? .private : .shared
      return try XCTUnwrap(device.makeTexture(descriptor: description))
    }
    func bytes(_ texture: MTLTexture) -> [UInt8] {
      var out = [UInt8](repeating: 0, count: width * height * 4)
      texture.getBytes(
        &out, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0)
      return out
    }
    let area = MetalRenderer.ContentArea(width: width, height: height)
    // The game's own overlay, as the renderer draws it, over a world that stands nowhere.
    func render(contact: Float?) throws -> (picture: [UInt8], glow: [UInt8], hit: SIMD3<Float>) {
      let moment = SwordMoment(
        form: form, seconds: Float(form.impactFrame) / 30, origin: .zero, target: SIMD3(0, 0, -3.45),
        heading: 0, sinceContact: contact)
      let packet = try art.prepare(
        moments: [moment], player: play.player, model: matrix_identity_float4x4, eye: eye, reduced: false,
        wind: .zero)
      XCTAssertTrue(packet.hasStag)
      let canvas = SwordArtRenderer.Canvas(
        picture: try target(.bgra8Unorm), depth: try target(.depth32Float), background: try target(.bgra8Unorm),
        glow: try target(.bgra8Unorm), stagDepth: try target(.depth32Float),
        stagCover: try target(SwordArtRenderer.coverFormat), area: area)
      let command = try XCTUnwrap(queue.makeCommandBuffer())
      try clearDepth(canvas.depth, on: command)
      try art.encodeOverlay(
        packet, on: command, canvas: canvas, viewProjection: viewProjection, eye: eye, keepDepth: false,
        world: { _ in }, heroine: { _ in }, sprites: { _ in })
      command.commit()
      command.waitUntilCompleted()
      XCTAssertEqual(command.status, .completed, "\(String(describing: command.error))")
      return (bytes(canvas.picture), bytes(canvas.glow), SIMD3(packet.flare.x, packet.flare.y, packet.flare.z))
    }
    let struck = try render(contact: 0.02)
    let missed = try render(contact: nil)
    // Where the burst stands: off the contact toward the lens.
    let burst = struck.hit + simd_normalize(eye - struck.hit) * SwordArtGeometry.flashStandOff
    let clip = viewProjection * SIMD4(burst, 1)
    let x = Int((clip.x / clip.w * 0.5 + 0.5) * Float(width))
    let y = Int((0.5 - clip.y / clip.w * 0.5) * Float(height))
    XCTAssertTrue((8..<width - 8).contains(x) && (8..<height - 8).contains(y), "the blow is in view")
    func brightest(_ image: [UInt8]) -> Int {
      var best = 0
      for row in y - 3...y + 3 {
        for column in x - 3...x + 3 {
          let i = (row * width + column) * 4
          best = max(best, Int(image[i]) + Int(image[i + 1]) + Int(image[i + 2]))
        }
      }
      return best
    }
    XCTAssertGreaterThan(brightest(missed.picture), 30, "the stag stands between the lens and the blow")
    XCTAssertGreaterThan(
      brightest(struck.picture) - brightest(missed.picture), 240, "the burst shows through the stag")
    XCTAssertGreaterThan(
      brightest(struck.glow) - brightest(missed.glow), 240, "the burst's light reaches the bloom")
  }

  /// The White Stag's own surface is drawn wherever its nearest surface left its depth, though the two are drawn through
  /// different pipelines: no pixel of the leaping stag is left a hole that would show what lies behind it unveiled.
  func testTheStagsSurfaceIsDrawnWhereverItsNearestSurfaceLies() throws {
    let play = try swordplay()
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let queue = try XCTUnwrap(device.makeCommandQueue())
    let art = try SwordArtRenderer(
      device: device, format: .bgra8Unorm, depth: .depth32Float, bank: play.bank)
    let form = SwordForm.whiteStag
    // Large enough that the stag covers a few thousand pixels from the lens framing the cast from behind her.
    let (width, height) = (960, 540)
    let eye = SIMD3<Float>(0, 3.16, 6.48)
    let viewProjection =
      try CameraProjection(near: 0.08, far: 900).matrix(
        fieldOfView: 41, aspect: Float(width) / Float(height))
      * CameraPose(eye: eye, target: SIMD3(0, 1.83, -1.725), fieldOfView: 41).viewMatrix()
    // Halfway through its leap, whole and as solid as it gets.
    let moment = SwordMoment(
      form: form, seconds: Float(form.beats.release + form.impactFrame) / 2 / 30, origin: .zero,
      target: SIMD3(0, 0, -3.45), heading: 0, sinceContact: nil)
    let prepared = try art.prepare(
      moments: [moment], player: play.player, model: matrix_identity_float4x4, eye: eye, reduced: false, wind: .zero)
    // Without her steel, which would stand before the stag in places.
    let packet = SwordArtRenderer.Packet(
      effects: prepared.effects, parts: prepared.parts, bladeModel: prepared.bladeModel, bladeAlpha: 0,
      lights: prepared.lights, flare: prepared.flare, flareTint: prepared.flareTint, glowLift: prepared.glowLift,
      dim: prepared.dim, glow: prepared.glow)
    XCTAssertTrue(packet.hasStag)
    func target(_ format: MTLPixelFormat, storage: MTLStorageMode = .shared) throws -> MTLTexture {
      let description = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: format, width: width, height: height, mipmapped: false)
      description.usage = [.renderTarget, .shaderRead]
      description.storageMode = storage
      return try XCTUnwrap(device.makeTexture(descriptor: description))
    }
    let canvas = SwordArtRenderer.Canvas(
      picture: try target(.bgra8Unorm), depth: try target(.depth32Float, storage: .private),
      background: try target(.bgra8Unorm), glow: try target(.bgra8Unorm),
      stagDepth: try target(.depth32Float, storage: .private), stagCover: try target(SwordArtRenderer.coverFormat),
      area: .init(width: width, height: height))
    let depthBytes = try XCTUnwrap(
      device.makeBuffer(length: width * height * MemoryLayout<Float>.stride, options: .storageModeShared))
    let command = try XCTUnwrap(queue.makeCommandBuffer())
    try clearDepth(canvas.depth, on: command)
    try art.encodeOverlay(
      packet, on: command, canvas: canvas, viewProjection: viewProjection, eye: eye, keepDepth: false,
      world: { _ in }, heroine: { _ in }, sprites: { _ in })
    let blit = try XCTUnwrap(command.makeBlitCommandEncoder())
    blit.copy(
      from: canvas.stagDepth, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(),
      sourceSize: MTLSize(width: width, height: height, depth: 1), to: depthBytes, destinationOffset: 0,
      destinationBytesPerRow: width * MemoryLayout<Float>.stride,
      destinationBytesPerImage: width * height * MemoryLayout<Float>.stride)
    blit.endEncoding()
    command.commit()
    command.waitUntilCompleted()
    XCTAssertEqual(command.status, .completed, "\(String(describing: command.error))")
    let depth = UnsafeBufferPointer(
      start: depthBytes.contents().bindMemory(to: Float.self, capacity: width * height), count: width * height)
    var cover = [UInt8](repeating: 0, count: width * height)
    canvas.stagCover.getBytes(
      &cover, bytesPerRow: width, from: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0)
    let stag = depth.indices.filter { depth[$0] < 1 }
    XCTAssertGreaterThan(stag.count, 2000, "the stag leaps in view")
    XCTAssertEqual(stag.filter { cover[$0] == 0 }.count, 0, "the stag's surface is drawn wherever it lies nearest")
  }

  /// Clears `depth` to `value` in `command`: by default to the far plane, the depth of a world that stands nowhere.
  private func clearDepth(_ depth: MTLTexture, to value: Double = 1, on command: MTLCommandBuffer) throws {
    let clear = MTLRenderPassDescriptor()
    clear.depthAttachment.texture = depth
    clear.depthAttachment.loadAction = .clear
    clear.depthAttachment.clearDepth = value
    clear.depthAttachment.storeAction = .store
    try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: clear)).endEncoding()
  }

  /// The White Stag is drawn before the rest of the cast, against the depth of the world, of her and of her steel: what
  /// lies behind it shows through as much as it leaves uncovered, in the picture and in the glow, and what lies before
  /// it shows whole. Its near side hides its far side. The world standing before it hides it. What the sprite effects
  /// draw goes over it.
  func testTheStagVeilsOnlyWhatLiesBehindIt() throws {
    let play = try swordplay()
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let queue = try XCTUnwrap(device.makeCommandQueue())
    let art = try SwordArtRenderer(
      device: device, format: .bgra8Unorm, depth: .depth32Float, bank: play.bank)
    let size = 240
    let eye = SIMD3<Float>(0, 0, 5)
    let viewProjection =
      try CameraProjection(near: 0.1, far: 100).matrix(fieldOfView: 40, aspect: 1)
      * CameraPose(eye: eye, target: .zero, fieldOfView: 40).viewMatrix()
    /// A square of effect `kind` square to the lens, `width` metres across about `centre`, shaded as if `facing` that way.
    func square(
      _ kind: Float, at centre: SIMD3<Float>, width: Float, colour: SIMD4<Float>,
      facing: SIMD3<Float> = SIMD3(0, 0, 1)
    ) -> [SwordVertex] {
      let corners: [(Float, Float)] = [(-1, -1), (1, -1), (1, 1), (-1, -1), (1, 1), (-1, 1)]
      return corners.map { u, v in
        SwordVertex(
          position: SIMD4(centre + SIMD3(u, v, 0) * (width / 2), 1), normal: SIMD4(facing, kind),
          color: colour, detail: SIMD4(u, v, 0, 0))
      }
    }
    // Sparks of light, one standing between the lens and the stag and one behind it, and the stag's own surface.
    let before = SIMD3<Float>(-0.6, 0, 1.5), behind = SIMD3<Float>(0.6, 0, -1.5)
    let spark = SIMD4<Float>(0.4, 0.4, 0.4, 0.5)
    let lights = square(0, at: before, width: 0.8, colour: spark) + square(0, at: behind, width: 0.8, colour: spark)
    let stag = square(2, at: .zero, width: 3, colour: SIMD4(0.8, 0.8, 0.8, 1))
    /// `vertices` as one cast's effects, the first `spirit` of them the stag's own surface.
    func packet(_ vertices: [SwordVertex], spirit: Int = 0, dim: Float = 0) throws -> SwordArtRenderer.Packet {
      let buffer =
        vertices.isEmpty
        ? nil
        : try XCTUnwrap(
          device.makeBuffer(
            bytes: vertices, length: vertices.count * MemoryLayout<SwordVertex>.stride,
            options: .storageModeShared))
      let parts: [SwordArtRenderer.Packet.Part] =
        vertices.isEmpty
        ? []
        : [.init(vertices: 0..<vertices.count, spirit: 0..<spirit, flow: SIMD4(0, 0, 0, 1))]
      return SwordArtRenderer.Packet(
        effects: buffer, parts: parts, bladeModel: matrix_identity_float4x4, bladeAlpha: 0, lights: SwordLamps(),
        flare: .zero, flareTint: .zero, glowLift: 0, dim: dim, glow: 1)
    }
    func target(_ format: MTLPixelFormat) throws -> MTLTexture {
      let description = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: format, width: size, height: size, mipmapped: false)
      description.usage = [.renderTarget, .shaderRead]
      description.storageMode = format == .depth32Float ? .private : .shared
      return try XCTUnwrap(device.makeTexture(descriptor: description))
    }
    func bytes(_ texture: MTLTexture) -> [UInt8] {
      var out = [UInt8](repeating: 0, count: size * size * 4)
      texture.getBytes(
        &out, bytesPerRow: size * 4, from: MTLRegionMake2D(0, 0, size, size), mipmapLevel: 0)
      return out
    }
    /// `packet` drawn through the game's overlay over a black world: the picture and the glow. The world stands nowhere,
    /// or as a wall square to the lens at depth `world`.
    func draw(
      _ packet: SwordArtRenderer.Packet, world: Double = 1, sprites: (MTLRenderCommandEncoder) -> Void = { _ in }
    ) throws -> (picture: [UInt8], glow: [UInt8]) {
      let canvas = SwordArtRenderer.Canvas(
        picture: try target(.bgra8Unorm), depth: try target(.depth32Float), background: try target(.bgra8Unorm),
        glow: try target(.bgra8Unorm), stagDepth: try target(.depth32Float),
        stagCover: try target(SwordArtRenderer.coverFormat), area: .init(width: size, height: size))
      let command = try XCTUnwrap(queue.makeCommandBuffer())
      try clearDepth(canvas.depth, to: world, on: command)
      try art.encodeOverlay(
        packet, on: command, canvas: canvas, viewProjection: viewProjection, eye: eye, keepDepth: false,
        world: { _ in }, heroine: { _ in }, sprites: sprites)
      command.commit()
      command.waitUntilCompleted()
      XCTAssertEqual(command.status, .completed, "\(String(describing: command.error))")
      return (bytes(canvas.picture), bytes(canvas.glow))
    }
    /// The red, green and blue `image` shows about where `point` falls, summed over a small square.
    func light(at point: SIMD3<Float>, in image: [UInt8]) -> Int {
      let clip = viewProjection * SIMD4(point, 1)
      let x = Int((clip.x / clip.w * 0.5 + 0.5) * Float(size))
      let y = Int((0.5 - clip.y / clip.w * 0.5) * Float(size))
      var sum = 0
      for row in y - 2...y + 2 {
        for column in x - 2...x + 2 {
          let i = (row * size + column) * 4
          sum += Int(image[i]) + Int(image[i + 1]) + Int(image[i + 2])
        }
      }
      return sum
    }
    let both = try draw(try packet(stag + lights, spirit: stag.count))
    let sparks = try draw(try packet(lights))
    let alone = try draw(try packet(stag, spirit: stag.count))
    XCTAssertGreaterThan(light(at: behind, in: alone.picture), 25 * 25, "the stag stands between the lens and a spark")
    for (stagged, bare, veil, name) in [
      (both.picture, sparks.picture, alone.picture, "picture"), (both.glow, sparks.glow, alone.glow, "glow"),
    ] {
      XCTAssertGreaterThan(light(at: before, in: bare), 25 * 25, "\(name): the spark before the stag shows")
      // Light adds to the picture: before the stag the spark adds all of itself to the stag; behind, part of itself.
      XCTAssertEqual(
        light(at: before, in: stagged), light(at: before, in: veil) + light(at: before, in: bare),
        accuracy: 25 * 3 * 2, "\(name): the stag veils nothing before it")
      let shown = light(at: behind, in: stagged) - light(at: behind, in: veil)
      XCTAssertLessThan(shown, light(at: behind, in: bare) * 9 / 10, "\(name): the stag veils what lies behind it")
      XCTAssertGreaterThan(shown, light(at: behind, in: bare) / 3, "\(name): which shows through it")
    }
    // A wall of the world standing between the lens and the stag hides the stag and all behind it, in the picture and
    // in the glow, and nothing before it.
    let wall = viewProjection * SIMD4<Float>(0, 0, 1, 1)
    let walled = try draw(try packet(stag + lights, spirit: stag.count), world: Double(wall.z / wall.w))
    for (image, bare, name) in [(walled.picture, sparks.picture, "picture"), (walled.glow, sparks.glow, "glow")] {
      XCTAssertEqual(light(at: .zero, in: image), 0, "\(name): the wall hides the stag")
      XCTAssertEqual(light(at: behind, in: image), 0, "\(name): and what lies behind it")
      XCTAssertEqual(light(at: before, in: image), light(at: before, in: bare), "\(name): but nothing before it")
    }
    // What the sprite effects draw goes over the stag: a sprite that darkens all before it leaves none of the stag.
    let blackout = try packet([], dim: 1)
    let covered = try draw(try packet(stag + lights, spirit: stag.count)) { art.encodeDim(blackout, in: $0) }
    XCTAssertEqual(light(at: .zero, in: covered.picture), 0, "the sprites go over the stag")
    XCTAssertGreaterThan(light(at: .zero, in: alone.picture), 25 * 25, "the stag is drawn where the sprites go")
    // The stag's near side hides its far side, in the picture and in the glow: seen edge-on, where both glow brightly,
    // the far side adds nothing to what the near side shows.
    let edgeOn = SIMD3<Float>(1, 0, 0.15)
    let near = square(2, at: .zero, width: 3, colour: SIMD4(0.8, 0.8, 0.8, 1), facing: edgeOn)
    let far = square(2, at: SIMD3(0, 0, -0.8), width: 3, colour: SIMD4(0.8, 0.8, 0.8, 1), facing: edgeOn)
    let nearSide = try draw(try packet(near, spirit: near.count))
    let bothSides = try draw(try packet(near + far, spirit: near.count + far.count))
    XCTAssertGreaterThan(light(at: .zero, in: nearSide.glow), 25 * 25 * 2, "seen edge-on, the stag glows")
    for (sides, side, name) in [
      (bothSides.picture, nearSide.picture, "picture"), (bothSides.glow, nearSide.glow, "glow"),
    ] {
      XCTAssertEqual(
        light(at: .zero, in: sides), light(at: .zero, in: side), accuracy: 25 * 3 * 2,
        "\(name): the stag's far side adds nothing")
    }
    // So does a far side only two millimetres behind the near side, facing the lens: the depth the near side leaves is
    // pushed back by far less than that.
    let closeBehind = square(2, at: SIMD3(0, 0, -0.002), width: 3, colour: SIMD4(0.8, 0.8, 0.8, 1))
    let layered = try draw(try packet(stag + closeBehind, spirit: stag.count + closeBehind.count))
    for (sides, side, name) in [(layered.picture, alone.picture, "picture"), (layered.glow, alone.glow, "glow")] {
      XCTAssertEqual(
        light(at: .zero, in: sides), light(at: .zero, in: side), accuracy: 25 * 3 * 2,
        "\(name): the stag's far side close behind adds nothing")
    }
  }

  /// Dao One's lightning flashes in discrete strikes, each for a tenth of a second at most and never more than three in
  /// any second, counting the discharge at the blow. Under reduced motion the bolts hold steady instead.
  func testDaoOnesLightningNeverFlashesMoreThanThreeTimesInASecond() throws {
    let play = try swordplay()
    let form = SwordForm.daoOne
    func bolts(_ seconds: Float, reduced: Bool) throws -> Bool {
      try effects(form, at: seconds, reduced: reduced, in: play).vertices.contains {
        $0.normal.w == 3 && $0.color.x == 0.88 && $0.color.y == 0.80 && $0.color.z == 1
      }
    }
    for reduced in [false, true] {
      var onsets: [Float] = []
      var lasting: [Float] = []
      var shownSince: Float?
      for i in 0...(form.beats.end * 4) {
        let seconds = Float(i) / 120
        let shown = try bolts(seconds, reduced: reduced)
        if shown, shownSince == nil {
          onsets.append(seconds)
          shownSince = seconds
        } else if !shown, let since = shownSince {
          lasting.append(seconds - since)
          shownSince = nil
        }
      }
      if reduced {
        XCTAssertEqual(onsets.count, 1, "the bolts hold steady")
        continue
      }
      XCTAssertEqual(onsets.count, SwordArtGeometry.lightning.count)
      XCTAssertTrue(lasting.allSatisfy { $0 <= 0.1 + 1e-4 }, "\(lasting)")
      let flashes = onsets + [Float(form.impactFrame) / 30]
      for start in flashes {
        XCTAssertLessThanOrEqual(flashes.filter { $0 >= start && $0 < start + 1 }.count, 3)
      }
    }
  }

  /// The wave throws its foam and spray only once it has left the heroine: none of it breaks over her.
  func testTheWaveThrowsNoFoamOverTheHeroine() throws {
    let play = try swordplay()
    let form = SwordForm.breakingWaves
    var thrownCount = 0
    for frame in form.beats.release...form.beats.end {
      let thrown = try effects(form, at: Float(frame) / 30, in: play).vertices.filter {
        $0.normal.w <= 0
      }
      thrownCount += thrown.count
      XCTAssertTrue(
        thrown.allSatisfy { hypot($0.position.x, $0.position.z) > 0.4 }, "frame \(frame)")
    }
    XCTAssertGreaterThan(thrownCount, 0, "the wave throws foam and spray")
  }

  /// Every form's cue ships where the game looks for it, decodes, is stereo and audible without clipping, and runs on
  /// past the blow it lands with: it starts at the release.
  func testEveryFormsCueShipsAndCarriesPastItsBlow() throws {
    for form in SwordForm.allCases {
      let url = try XCTUnwrap(
        AppResources.bundle.url(forResource: form.rawValue, withExtension: "wav"), form.title)
      let file = try AVAudioFile(forReading: url)
      XCTAssertEqual(file.processingFormat.channelCount, 2, form.title)
      let seconds = Double(file.length) / file.processingFormat.sampleRate
      let blow = Double(form.impactFrame - form.beats.release) / 30
      XCTAssertGreaterThan(seconds, blow + 0.1, "\(form.title) carries past its blow")
      let buffer = try XCTUnwrap(
        AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(file.length)))
      try file.read(into: buffer)
      let channels = try XCTUnwrap(buffer.floatChannelData)
      var peak: Float = 0
      for channel in 0..<Int(buffer.format.channelCount) {
        for frame in 0..<Int(buffer.frameLength) { peak = max(peak, abs(channels[channel][frame])) }
      }
      XCTAssertGreaterThan(peak, 0.05, "\(form.title) is audible")
      XCTAssertLessThanOrEqual(peak, 1, "\(form.title) does not clip")
    }
  }

  /// The gathering storm darkens what is drawn before the heroine by its dim, leaving its alpha; no dim leaves it as is.
  func testTheGatheringStormDarkensWhatIsDrawnBeforeHer() throws {
    let play = try swordplay()
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let queue = try XCTUnwrap(device.makeCommandQueue())
    let art = try SwordArtRenderer(
      device: device, format: .bgra8Unorm, depth: .depth32Float, bank: play.bank)
    func darkened(by dim: Float) throws -> [UInt8] {
      let size = 16
      let colour = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: .bgra8Unorm, width: size, height: size, mipmapped: false)
      colour.usage = [.renderTarget]
      colour.storageMode = .shared
      let depth = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: .depth32Float, width: size, height: size, mipmapped: false)
      depth.usage = [.renderTarget]
      depth.storageMode = .private
      let picture = try XCTUnwrap(device.makeTexture(descriptor: colour))
      let pass = MTLRenderPassDescriptor()
      pass.colorAttachments[0].texture = picture
      pass.colorAttachments[0].loadAction = .clear
      pass.colorAttachments[0].clearColor = MTLClearColor(red: 0.8, green: 0.8, blue: 0.8, alpha: 1)
      pass.colorAttachments[0].storeAction = .store
      pass.depthAttachment.texture = try XCTUnwrap(device.makeTexture(descriptor: depth))
      pass.depthAttachment.loadAction = .clear
      pass.depthAttachment.storeAction = .dontCare
      let command = try XCTUnwrap(queue.makeCommandBuffer())
      let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass))
      art.encodeDim(
        SwordArtRenderer.Packet(
          effects: nil, parts: [], bladeModel: matrix_identity_float4x4, bladeAlpha: 0,
          lights: SwordLamps(), flare: .zero, flareTint: .zero, glowLift: 0, dim: dim, glow: 1), in: encoder)
      encoder.endEncoding()
      command.commit()
      command.waitUntilCompleted()
      var out = [UInt8](repeating: 0, count: size * size * 4)
      picture.getBytes(
        &out, bytesPerRow: size * 4, from: MTLRegionMake2D(0, 0, size, size), mipmapLevel: 0)
      return out
    }
    let lit = try darkened(by: 0)
    XCTAssertTrue(lit.enumerated().allSatisfy { $0.offset % 4 == 3 ? $0.element == 255 : $0.element == 204 })
    let dimmed = try darkened(by: 0.3)
    for (i, value) in dimmed.enumerated() {
      if i % 4 == 3 {
        XCTAssertEqual(value, 255, "alpha")
      } else {
        XCTAssertEqual(Int(value), 143, accuracy: 1, "0.8 darkened by three tenths")
      }
    }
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
    moment.sinceContact = 0
    let hit = SwordLamps(moment, tip: tip, reduced: false)
    XCTAssertGreaterThan(hit.contactColor.w, 0)
    // A lamp on the receiver's axis would sit inside it and light none of it: the lamp stands off toward the attacker.
    let lamp = SIMD3(hit.contact.x, 0, hit.contact.z)
    XCTAssertEqual(
      simd_distance(lamp, SIMD3(moment.target.x, 0, moment.target.z)), SwordLamps.contactStandOff,
      accuracy: 1e-5)
    XCTAssertGreaterThan(SwordLamps.contactStandOff, SwordArtGeometry.receiverRadius)
    XCTAssertLessThan(simd_distance(lamp, moment.origin), simd_distance(moment.target, moment.origin))
    let reduced = SwordLamps(moment, tip: tip, reduced: true)
    XCTAssertLessThan(reduced.edgeColor.w, hit.edgeColor.w)
    XCTAssertLessThan(reduced.contactColor.w, hit.contactColor.w)
    // The receiver's light runs on contact time: it fades while the hit-stop holds the form's seconds still.
    moment.sinceContact = 0.55
    XCTAssertLessThan(
      SwordLamps(moment, tip: tip, reduced: false).contactColor.w, hit.contactColor.w * 0.02)
  }

  /// The sword's pipelines are ready from the arena's first frame, before any cast, so the first cast does not build
  /// them in the frame it starts on.
  func testTheSwordIsReadyBeforeTheFirstCast() async throws {
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let renderer = MetalRenderer(
      device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
    let state = RenderState()
    try loadBundledCourt(state, renderer, device)
    XCTAssertNil(renderer.swordArt)
    XCTAssertNil(state.swordMoment)
    let shot = WorldFrame(
      ordinal: 1, interval: 1 / 30, ambienceSeconds: 1 / 30, ambienceTime: 0,
      figure: .init(position: .zero, facing: 0, ground: 0),
      camera: CameraPose(
        eye: SIMD3(4.45, 1.93, -3.08), target: SIMD3(0, 1.01, -1.02), fieldOfView: 38),
      projection: try CameraProjection(near: 0.08, far: 900),
      scene: nil, godRays: state.godRayState, reduceMotion: false)
    let done = expectation(description: "Metal finished the arena's first frame")
    let submission = try renderer.render(
      shot, renderState: state, outputSize: CGSize(width: 320, height: 180), scale: 1,
      takeDrawable: { nil }
    ) { _ in done.fulfill() }
    XCTAssertEqual(submission, .committed, "the arena's first frame is drawn whole")
    await fulfillment(of: [done], timeout: 15)
    XCTAssertNotNil(renderer.swordArt, "built before any cast")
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
        let aspect = Float(size.width / size.height)
        let pose = state.castCamera(base, reduceMotion: false, aspect: aspect)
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
        let submission = try renderer.render(
          shot, renderState: state, outputSize: size, scale: 1, takeDrawable: { nil }
        ) { _ in done.fulfill() }
        XCTAssertEqual(submission, .committed, "\(form.title) frame \(frame) is drawn whole")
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
