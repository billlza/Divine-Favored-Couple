import CoreImage
import GameKernel
import MetalKit
import XCTest

@testable import DivineFavoredCoupleApp

@MainActor
final class ArenaEncounterPresentationTests: XCTestCase {
  func testDawnRayAndThunderEyeFitWhenCastAtATargetBetweenTheHeroineAndLens() throws {
    let lens = try CameraProjection(near: 0.1, far: 100)
    let base = CameraPose(eye: SIMD3(1, 1.7, -3.3), target: SIMD3(0, 1, 0), fieldOfView: 50)
    for end in [SIMD3<Float>(-3, 0, -3), SIMD3<Float>(0, 0, -8), SIMD3<Float>(8, 0, 0)] {
      let moment = SwordMoment(
        form: .daoOne, seconds: 1.50, origin: .zero, target: end, heading: 0, connected: true)
      let camera = moment.camera(base, reduceMotion: false)
      let vp = try lens.matrix(fieldOfView: camera.fieldOfView, aspect: 1.22) * camera.viewMatrix()
      for p in [
        SIMD3(0, Float(0.05), 0), SIMD3(0, 2.25, 0), end + SIMD3(-1.30, 3.52, 0),
        end + SIMD3(1.30, 3.52, 0),
      ] {
        let clip = vp * SIMD4(p, 1)
        XCTAssertGreaterThan(clip.w, 0)
        XCTAssertLessThan(abs(clip.x / clip.w), 0.94)
        XCTAssertLessThan(abs(clip.y / clip.w), 0.86)
      }
      XCTAssertEqual(moment.camera(base, reduceMotion: true), base)
    }
  }

  func testOncomingWolfClearsTheLensAndDefeatPersistsUntilReset() async throws {
    let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
    let renderer = MetalRenderer(
      device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
    let state = RenderState()
    try loadBundledCourt(state, renderer, device)
    state.enterArenaPhase(.live)
    state.resetCombatDummy()
    state.character3DPosition = .zero
    state.character3DYawRadians = 0
    state.combatEnemy.position = SIMD3(0, 0, -1.54)
    let actor = try XCTUnwrap(state.character3DRenderer?.authoredRigPlayer)
    let head = try XCTUnwrap(actor.rig.bones.firstIndex { $0.name == "head" })
    let bindHead = actor.rig.bones[head].inverseBindMatrix.inverse.columns.3
    func headPosition() -> SIMD4<Float> {
      actor.buffer.contents().bindMemory(to: simd_float4x4.self, capacity: actor.rig.bones.count)[
        head] * bindHead
    }
    let subject = OrbitCameraRig.Subject(position: .zero, facing: 0)
    var stage = try ArenaStage(facing: subject, floor: 0)
    var view = CameraPose(eye: SIMD3(0, 1.5, -3.4), target: SIMD3(0, 1, 0), fieldOfView: 50)
    var frameNumber = 0
    func advance(_ frames: Int) throws {
      for _ in 0..<frames {
        frameNumber += 1
        state.update(dt: 1 / 60)
        state.updateArena3DCharacter(time: Double(frameNumber) / 60, seconds: 1 / 60)
        let base = try stage.update(following: subject, seconds: 1 / 60, conditions: .init())
        view = stage.frameEncounter(
          base, player: .zero, enemy: state.combatEnemy.position, seconds: 1 / 60,
          defeated: state.isPlayerDefeated)
      }
    }
    let directory = ProcessInfo.processInfo.environment["DFC_COURT_EVIDENCE"].map {
      URL(fileURLWithPath: $0)
    }
    func capture(_ name: String) async throws {
      let scene = WorldFrame(
        ordinal: frameNumber, interval: 1 / 60, ambienceSeconds: 1 / 60,
        ambienceTime: Double(frameNumber) / 60,
        figure: .init(position: .zero, facing: 0, ground: 0), camera: view,
        projection: stage.projection, scene: nil, godRays: state.godRayState, reduceMotion: false)
      let finished = expectation(description: "Full practice scene and animated wolf rendered")
      _ = try renderer.render(
        scene, renderState: state, outputSize: CGSize(width: 1440, height: 900), scale: 1,
        takeDrawable: { nil }
      ) { _ in finished.fulfill() }
      await fulfillment(of: [finished], timeout: 12)
      let texture = try XCTUnwrap(renderer.targets?.finalComposite)
      if let directory {
        let srgb = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let source = try XCTUnwrap(CIImage(mtlTexture: texture, options: [.colorSpace: srgb]))
        let image = source.transformed(
          by: CGAffineTransform(translationX: 0, y: 900).scaledBy(x: 1, y: -1))
        let data = try XCTUnwrap(
          CIContext(mtlDevice: device).jpegRepresentation(of: image, colorSpace: srgb, options: [:])
        )
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        try data.write(to: directory.appendingPathComponent(name + ".jpg"))
      }
    }
    try advance(70)
    let standing = headPosition()
    XCTAssertGreaterThan(standing.y, 1.40)
    let nearWolf = state.combatEnemy.position
    let fraction = nearWolf.z / view.eye.z
    let chestAtWolf = 1.1 + (view.eye.y - 1.1) * fraction
    XCTAssertGreaterThan(
      chestAtWolf, 1.48,
      "the wolf must not cover the traveller's chest when standing directly between her and the lens"
    )
    try await capture("advance")
    state.playerCombatHP = 1
    state.combatEnemy.lastAttackTime = -999
    try advance(100)
    XCTAssertTrue(state.isPlayerDefeated)
    let down = headPosition()
    XCTAssertLessThan(down.y, standing.y - 0.58)
    try await capture("defeat")
    try advance(140)
    XCTAssertLessThan(simd_distance(down, headPosition()), 0.015)
    state.resetCombatDummy()
    try advance(20)
    XCTAssertNil(state.defeatSeconds)
    XCTAssertGreaterThan(headPosition().y, standing.y - 0.06)
    try await capture("reset")
  }
}
