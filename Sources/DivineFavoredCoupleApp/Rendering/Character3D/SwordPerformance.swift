import Foundation
import GameKernel
import simd

/// Immutable geometry, non-looping actions and blade edge tracks baked from SwordForms.blend.
struct SwordArtBank: Decodable {
  struct Action: Decodable {
    let clip: CharacterRigAnimation.Clip
    let edges: [[Float]]
    private enum Keys: String, CodingKey { case edges }
    init(from decoder: Decoder) throws {
      clip = try .init(from: decoder)
      edges = try decoder.container(keyedBy: Keys.self).decode([[Float]].self, forKey: .edges)
    }
    func edge(at progress: Float) -> (SIMD3<Float>, SIMD3<Float>) {
      let frame = min(1, max(0, progress)) * Float(edges.count - 1)
      let first = Int(frame)
      let second = min(first + 1, edges.count - 1)
      func point(_ offset: Int) -> SIMD3<Float> {
        let a = edges[first]
        let b = edges[second]
        return simd_mix(
          SIMD3(a[offset], a[offset + 1], a[offset + 2]),
          SIMD3(b[offset], b[offset + 1], b[offset + 2]), SIMD3(repeating: frame - Float(first)))
      }
      return (point(0), point(3))
    }
  }
  let version: Int
  let rigSHA256: String
  let sourceSHA256: String
  let blade: [[Float]]
  let heel: [Float]
  let tip: [Float]
  struct Stag: Decodable {
    let vertices: [[Float]]
    let indices: [UInt16]
    var isValid: Bool {
      (12...24000).contains(vertices.count) && (12...120000).contains(indices.count)
        && indices.count.isMultiple(of: 3) && indices.allSatisfy { Int($0) < vertices.count }
        && vertices.allSatisfy { v in
          v.count == 12 && v.allSatisfy(\.isFinite) && v[9...11].allSatisfy { (0...1).contains($0) }
        }
    }
  }
  let defeat: CharacterRigAnimation.Clip
  struct SurfaceMesh: Decodable {
    let vertices: [[Float]]
    let indices: [UInt16]
    var isValid: Bool {
      (4...8000).contains(vertices.count) && (6...40000).contains(indices.count)
        && indices.count.isMultiple(of: 3) && indices.allSatisfy { Int($0) < vertices.count }
        && vertices.allSatisfy { v in
          v.count == 8 && v.allSatisfy(\.isFinite)
            && (0.94...1.06).contains(simd_length(SIMD3(v[3], v[4], v[5])))
            && (0...1).contains(v[6])
            && (0...1).contains(v[7])
        }
    }
  }
  struct Surfaces: Decodable {
    let leaf, wave, corona: SurfaceMesh
  }
  let effects: Surfaces
  let stag: Stag
  let actions: [Action]

  func validate(skeleton: CharacterRigAnimation, digest: String) throws {
    let failure = CharacterNativePackage.PackageError.invalid("剑技、素弦剑或骨骼绑定")
    guard version == 1, effects.leaf.isValid, effects.wave.isValid, effects.corona.isValid,
      stag.isValid, defeat.name == "arena_defeat", defeat.fps == 30,
      defeat.frames.count >= 2, defeat.frames.count <= 120,
      defeat.frames.allSatisfy({ $0.count == skeleton.bones.count && $0.allSatisfy(\.isValid) }),
      rigSHA256 == digest, sourceSHA256.count == 64,
      sourceSHA256.allSatisfy(\.isHexDigit), (3...60_000).contains(blade.count),
      blade.count.isMultiple(of: 3),
      blade.allSatisfy({ v in
        v.count == 9 && v.allSatisfy(\.isFinite)
          && (0.94...1.06).contains(simd_length(SIMD3(v[3], v[4], v[5])))
          && v[6...8].allSatisfy { (0...1).contains($0) }
      }), [heel, tip].allSatisfy({ $0.count == 3 && $0.allSatisfy(\.isFinite) }),
      skeleton.bones.contains(where: { $0.name == "hand_R" }),
      actions.count == SwordForm.allCases.count,
      Set(actions.map(\.clip.name)) == Set(SwordForm.allCases.map(\.rawValue))
    else { throw failure }
    for action in actions {
      let clip = action.clip
      guard let form = SwordForm(rawValue: clip.name), clip.fps == 30,
        clip.frames.count == form.beats.end + 1, clip.frames.count == action.edges.count,
        clip.frames.allSatisfy({ $0.count == skeleton.bones.count && $0.allSatisfy(\.isValid) }),
        action.edges.allSatisfy({ edge in
          guard edge.count == 6, edge.allSatisfy(\.isFinite) else { return false }
          return (0.85...0.90).contains(
            simd_distance(SIMD3(edge[0], edge[1], edge[2]), SIMD3(edge[3], edge[4], edge[5])))
        })
      else { throw failure }
    }
  }
}

/// A cast's rehearsal time and targets live in combat metres. Body, steel, trails
/// and sound all cross the same release beat, including on a held frame.
struct SwordMoment: Equatable {
  let form: SwordForm
  var seconds: Float
  let origin: SIMD3<Float>
  var target: SIMD3<Float>
  var heading: Float
  var connected = false

  var progress: Float { min(1, max(0, seconds * 30 / Float(form.beats.end))) }
  var release: Float { Float(form.beats.release) / 30 }
  var afterRelease: Float { seconds - release }
  var afterImpact: Float { seconds - Float(form.impactFrame) / 30 }
  var recovery: Float { Float(form.beats.settle) / 30 }
  var bodyDissolve: Float {
    guard form == .cloudWithoutForm else { return 0 }
    return Self.ease(0.13, release, seconds) * (1 - Self.ease(release + 0.13, recovery, seconds))
  }

  func camera(_ base: CameraPose, reduceMotion: Bool) -> CameraPose {
    guard !reduceMotion else { return base }
    let focus =
      Self.ease(0, release, seconds)
      * (1 - Self.ease(recovery, Float(form.beats.end) / 30, seconds))
    let boom = base.eye - base.target
    let arm = simd_length(boom)
    guard arm > 0.01 else { return base }
    let back = boom / arm
    let side = simd_cross(SIMD3<Float>(0, 1, 0), back)
    guard simd_length_squared(side) > 0.0001 else { return base }
    let horizontal = simd_normalize(side)
    let vertical = simd_cross(back, horizontal)
    let height: Float
    let spread: Float
    switch form {
    case .daoOne: (height, spread) = (3.82, 1.55)
    case .whiteStag: (height, spread) = (3.82, 0.75)
    case .overCangzhou: (height, spread) = (2.92, 1.15)
    default: (height, spread) = (2.0, 0.84)
    }
    let level = SIMD3<Float>(0, 1, 0)
    let centre = (origin + target) * 0.5 + level * (height * 0.48)
    let field = min(110, base.fieldOfView + 3)
    let tangent = tan(field * .pi / 360)
    var reach = arm
    // Include the whole stag or storm eye for the playable camera, including a
    // strike toward the lens. A square fitting window leaves space for the HUD.
    for point in [
      origin + level * 0.05, origin + level * 2.32, target,
      target + level * height + horizontal * spread, target + level * height - horizontal * spread,
      target + level * 0.80 + horizontal * spread, target + level * 0.80 - horizontal * spread,
    ] {
      let relative = point - centre
      let extent = max(
        abs(simd_dot(relative, horizontal)) / 0.92, abs(simd_dot(relative, vertical)) / 0.79)
      reach = max(reach, simd_dot(relative, back) + extent / tangent)
    }
    let pulse = afterImpact >= 0 ? exp(-13 * afterImpact) * sin(27 * afterImpact) : 0
    let kick: Float = form == .daoOne ? 0.30 : (form == .cloudWithoutForm ? 0 : 0.09)
    let eye = centre + back * (reach + kick * pulse)
    let amount = SIMD3<Float>(repeating: focus)
    return CameraPose(
      eye: simd_mix(base.eye, eye, amount), target: simd_mix(base.target, centre, amount),
      fieldOfView: base.fieldOfView + (field - base.fieldOfView) * focus)
  }

  static func ease(_ start: Float, _ end: Float, _ value: Float) -> Float {
    let t = min(1, max(0, (value - start) / (end - start)))
    return t * t * (3 - 2 * t)
  }
}

/// Finite-radius irradiance in game metres. The moving blade and the receiver have separate beats.
struct SwordLamps {
  var edge = SIMD4<Float>.zero
  var edgeColor = SIMD4<Float>.zero
  var contact = SIMD4<Float>.zero
  var contactColor = SIMD4<Float>.zero

  init() {}
  init(_ moment: SwordMoment, tip: SIMD3<Float>, reduced: Bool) {
    let hue: SIMD3<Float>
    switch moment.form {
    case .breakingWaves: hue = SIMD3(0.15, 0.85, 0.74)
    case .overCangzhou, .drivingRain: hue = SIMD3(0.33, 0.60, 1)
    case .daoOne: hue = SIMD3(1, 0.65, 0.24)
    case .whiteStag: hue = SIMD3(0.83, 0.92, 0.72)
    case .cloudWithoutForm: hue = SIMD3(0.46, 0.72, 0.91)
    case .dappledCanopy: hue = SIMD3(0.80, 0.84, 0.40)
    case .startledBough: hue = SIMD3(0.59, 0.89, 0.72)
    }
    let quiet: Float = reduced ? 0.56 : 1
    let windup = SwordMoment.ease(max(0, moment.release - 0.32), moment.release, moment.seconds)
    let tail = max(0, moment.afterRelease)
    edge = SIMD4(tip, 1.92)
    edgeColor = SIMD4(hue, 2.1 * windup * exp(-3.6 * tail) * quiet * (1 - moment.bodyDissolve))
    let age = moment.afterImpact
    if moment.form == .daoOne {
      let storm =
        0.62 * SwordMoment.ease(0.28, moment.release, moment.seconds) * exp(-4 * max(0, age))
      contact = SIMD4(moment.target + SIMD3(0, 1.65, 0), 4.7)
      contactColor = SIMD4(hue, (storm + (age >= 0 ? 4.2 * exp(-8 * age) : 0)) * quiet)
    } else if moment.form == .cloudWithoutForm {
      contact = SIMD4(moment.target + SIMD3(0, 0.78, 0), 2.0)
      contactColor = SIMD4(hue, 0.95 * moment.bodyDissolve * quiet)
    } else if moment.connected, age >= 0 {
      contact = SIMD4(moment.target + SIMD3(0, 0.86, 0), 2.6)
      contactColor = SIMD4(hue, 3.3 * exp(-8 * age) * quiet)
    }
  }
}
