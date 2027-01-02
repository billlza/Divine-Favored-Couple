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
    /// The blade's heel and tip `frame` frames into the action at 30 fps, on a Catmull-Rom curve through the baked
    /// frames so that a cut stays round between them. Before the first frame and after the last the blade holds.
    func edge(atFrame frame: Float) -> (heel: SIMD3<Float>, tip: SIMD3<Float>) {
      let last = edges.count - 1
      let clamped = min(Float(last), max(0, frame))
      let index = min(last - 1, Int(clamped))
      let t = clamped - Float(index)
      func point(_ k: Int, _ offset: Int) -> SIMD3<Float> {
        let e = edges[min(last, max(0, k))]
        return SIMD3(e[offset], e[offset + 1], e[offset + 2])
      }
      func curve(_ offset: Int) -> SIMD3<Float> {
        let p0 = point(index - 1, offset)
        let p1 = point(index, offset)
        let p2 = point(index + 1, offset)
        let p3 = point(index + 2, offset)
        let a = 2 * p1
        let b = (p2 - p0) * t
        let quadratic: SIMD3<Float> = 2 * p0 - 5 * p1
        let cubic: SIMD3<Float> = 3 * p1 - p0
        let c = (quadratic + 4 * p2 - p3) * (t * t)
        let d = (cubic - 3 * p2 + p3) * (t * t * t)
        return 0.5 * (a + b + c + d)
      }
      return (curve(0), curve(3))
    }

    /// How fast the tip travels `frame` frames into the action, in metres per second.
    func tipSpeed(atFrame frame: Float) -> Float {
      let half: Float = 0.25
      return simd_distance(edge(atFrame: frame + half).tip, edge(atFrame: frame - half).tip) * 30
        / (2 * half)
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
  /// Seconds since the stroke connected, counted on through the hit-stop that holds `seconds`; nil before contact
  /// and for a stroke that found nobody.
  var sinceContact: Float? = nil
  /// How much of the picture a cast cut short still holds as it lets go, from 1 down to 0: its framing, darkness,
  /// cloud, lights and effects all scale by it. A cast that plays out holds all of it.
  var fade: Float = 1
  /// How far the other casts the picture shows with this one hold her body in cloud, from 0 to 1: a cast started over
  /// one that took her into cloud begins while she is still gathering back.
  var cloudAround: Float = 0
  var mount: SwordMount = .suxian
  /// A defender can raise a curtain before a stag arrives. Its position
  /// is independent of the travelling camera and of actual hit detection.
  var curtain: SIMD3<Float>? = nil

  var connected: Bool { sinceContact != nil }
  var progress: Float { min(1, max(0, seconds * 30 / Float(form.beats.end))) }
  var release: Float { Float(form.beats.release) / 30 }
  var afterRelease: Float { seconds - release }
  var afterImpact: Float { seconds - Float(form.impactFrame) / 30 }
  /// Seconds since the blow: contact time for a stroke that connected, which runs on through the hit-stop that holds
  /// `seconds`, and the form's own time for one that found nobody.
  var sinceImpact: Float { sinceContact ?? afterImpact }
  var recovery: Float { Float(form.beats.settle) / 30 }
  var end: Float { Float(form.beats.end) / 30 }
  /// How much of every effect and light is left as the cast closes: all of it until 0.15 s before the end, none from
  /// 0.03 s before it, so the end of the cast never cuts a visible effect off.
  var closing: Float { (1 - Self.ease(end - 0.15, end - 0.03, seconds)) * fade }
  /// How far the cast has taken her into cloud at this point of it, from 0 to 1, however much of it the picture still
  /// holds. What goes into cloud with her, her steel and its light, stays gone while a cast cut short lets go.
  var castDissolve: Float {
    guard form == .cloudWithoutForm else { return 0 }
    return Self.ease(0.13, release, seconds) * (1 - Self.ease(release + 0.13, recovery, seconds))
  }
  /// How much of her body the cloud holds in the picture: a cast cut short gives her back as it lets go.
  var bodyDissolve: Float { castDissolve * fade }
  /// How far this cast's steel, its light and its wake are gone into cloud: as far as the cast has taken her, or as
  /// far as the casts shown with it hold her, whichever is further. The steel goes into cloud with her whichever cast
  /// took her there, and comes back only with her.
  var steelDissolve: Float { max(castDissolve, cloudAround) }
  /// How far the cast holds her pose, from 0 to 1: as far as it has come into or gone out of its action, and as much as
  /// the picture still holds of it.
  var hold: Float { Self.ease(0, 0.12, progress) * (1 - Self.ease(0.84, 1, progress)) * fade }

  /// Seconds into the wind-up by which the lens has settled on the stroke, so the release plays to a still frame:
  /// three fifths of the wind-up, two fifths of Dao One's long gathering.
  var framed: Float { release * (form == .daoOne ? 0.4 : 0.6) }

  /// How far the world beyond the heroine and her effects darkens. Only Dao One's gathering storm darkens it: from
  /// nothing at three tenths of a second to three tenths at the release, held to the blow and lifted over the
  /// following 0.4 s. Half as far under reduced motion.
  func worldDim(reduced: Bool) -> Float {
    guard form == .daoOne else { return 0 }
    let impact = Float(form.impactFrame) / 30
    let dim = 0.30 * Self.ease(0.3, release, seconds) * (1 - Self.ease(impact, impact + 0.4, seconds)) * fade
    return reduced ? dim * 0.5 : dim
  }

  func camera(_ base: CameraPose, reduceMotion: Bool, aspect: Float = 1) -> CameraPose {
    guard !reduceMotion else { return base }
    // A cubic ease-out: the lens moves most at the start of the wind-up and arrives without a late drift.
    let lead = min(1, max(0, seconds / framed))
    let focus = (1 - pow(1 - lead, 3)) * (1 - Self.ease(recovery, end, seconds)) * fade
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
    let wide = Self.ease(1, 1.68, aspect)
    let field = min(110, base.fieldOfView + 3 - 3 * wide)
    let tangent = tan(field * .pi / 360)
    var reach = arm * (1 - 0.12 * wide)
    // Use the width of the picture to bring the cast closer, reserving
    // room for the HUD and for the hoof, antlers and storm eye. Even
    // on an ultrawide display, keep the receiver near the centre.
    let horizontalLimit = 0.92 * min(1.55, aspect)
    let upperTarget: SIMD3<Float> = target + level * height
    let lowerTarget: SIMD3<Float> = target + level * 0.80
    let lateral: SIMD3<Float> = horizontal * spread
    let framingPoints: [SIMD3<Float>] = [
      origin + level * 0.05, origin + level * 2.32, target,
      upperTarget + lateral, upperTarget - lateral,
      lowerTarget + lateral, lowerTarget - lateral,
    ]
    for point in framingPoints {
      let relative = point - centre
      let extent = max(
        abs(simd_dot(relative, horizontal)) / horizontalLimit, abs(simd_dot(relative, vertical)) / 0.79)
      reach = max(reach, simd_dot(relative, back) + extent / tangent)
    }
    let eye = centre + back * reach
    let amount = SIMD3<Float>(repeating: focus)
    var pose = CameraPose(
      eye: simd_mix(base.eye, eye, amount), target: simd_mix(base.target, centre, amount),
      fieldOfView: base.fieldOfView + (field - base.fieldOfView) * focus)
    // A landed blow jolts the lens on contact time, so the jolt plays through the hit-stop that holds the fighters. It
    // starts from rest: every term is zero at contact.
    if let contact = sinceContact, let impact = form.impact {
      let decay = exp(-impact.settle * contact) * fade
      let punch = impact.punch * decay * sin(27 * contact)
      let shake =
        impact.shake * decay * (sin(69 * contact) * horizontal + 0.7 * sin(86 * contact) * vertical)
      pose.eye += back * punch + shake * 0.35
      pose.target += shake
    }
    return pose
  }

  static func ease(_ start: Float, _ end: Float, _ value: Float) -> Float {
    let t = min(1, max(0, (value - start) / (end - start)))
    return t * t * (3 - 2 * t)
  }
}

/// How hard a form lands when it connects, for everything that answers the blow: the flash at the contact, the ring
/// running out over the court, the sparks thrown off it and the jolt of the lens.
struct SwordImpact: Equatable {
  /// Radius in metres of the flash at the contact.
  let flash: Float
  /// Metres the ring runs out over the court.
  let ring: Float
  /// Sparks thrown off the blow.
  let sparks: Int
  /// Metres the lens's aim jumps at contact, and the rate per second at which the jolt dies away.
  let shake: Float
  let settle: Float
  /// Metres the lens is pushed along its boom at contact.
  let punch: Float
  /// Gain of the bloom that washes over the picture around the contact at the instant of the blow.
  let flare: Float
}

extension SwordForm {
  /// How hard this form lands; nil for Cloud Without Form, which strikes nobody.
  var impact: SwordImpact? {
    switch self {
    case .startledBough, .dappledCanopy:
      SwordImpact(
        flash: 0.55, ring: 1.5, sparks: 16, shake: 0.022, settle: 18, punch: 0.06, flare: 0.25)
    case .drivingRain, .breakingWaves:
      SwordImpact(
        flash: 0.75, ring: 2.0, sparks: 22, shake: 0.032, settle: 15, punch: 0.08, flare: 0.30)
    case .overCangzhou:
      SwordImpact(
        flash: 0.85, ring: 2.3, sparks: 24, shake: 0.040, settle: 13, punch: 0.09, flare: 0.33)
    case .whiteStag:
      SwordImpact(
        flash: 1.0, ring: 2.7, sparks: 28, shake: 0.050, settle: 12, punch: 0.12, flare: 0.38)
    case .daoOne:
      SwordImpact(
        flash: 1.6, ring: 4.2, sparks: 36, shake: 0.110, settle: 8, punch: 0.30, flare: 0.45)
    case .cloudWithoutForm:
      nil
    }
  }
}

/// Finite-radius irradiance in game metres. The moving blade and the receiver have separate beats.
struct SwordLamps {
  var edge = SIMD4<Float>.zero
  var edgeColor = SIMD4<Float>.zero
  var contact = SIMD4<Float>.zero
  var contactColor = SIMD4<Float>.zero
  /// Metres a landed blow's lamp stands off the receiver's axis toward the attacker, outside the post it lights.
  static let contactStandOff: Float = 0.45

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
    // The lights go out with the effects they belong to as the cast closes.
    let quiet: Float = (reduced ? 0.56 : 1) * moment.closing
    let windup = SwordMoment.ease(max(0, moment.release - 0.32), moment.release, moment.seconds)
    let tail = max(0, moment.afterRelease)
    edge = SIMD4(tip, 1.92)
    edgeColor = SIMD4(hue, 2.1 * windup * exp(-3.6 * tail) * quiet * (1 - moment.steelDissolve))
    let age = moment.sinceImpact
    if moment.form == .daoOne {
      let storm =
        0.62 * SwordMoment.ease(0.28, moment.release, moment.seconds) * exp(-4 * max(0, age))
      contact = SIMD4(moment.target + SIMD3(0, 1.65, 0), 4.7)
      contactColor = SIMD4(hue, (storm + (age >= 0 ? 4.2 * exp(-8 * age) : 0)) * quiet)
    } else if moment.form == .cloudWithoutForm {
      contact = SIMD4(moment.target + SIMD3(0, 0.78, 0), 2.0)
      contactColor = SIMD4(hue, 0.95 * moment.castDissolve * quiet)
    } else if let landed = moment.sinceContact {
      // The receiver is lit on contact time, like the flash it answers, so the light plays through the hit-stop. The
      // lamp stands off the receiver toward the attacker: a lamp on the receiver's axis sits inside it and lights none
      // of its surface.
      let toward = SIMD3(moment.origin.x - moment.target.x, 0, moment.origin.z - moment.target.z)
      let side =
        simd_length_squared(toward) > 0.0001 ? simd_normalize(toward) * Self.contactStandOff : .zero
      contact = SIMD4(moment.target + SIMD3(0, 0.86, 0) + side, 3.0)
      contactColor = SIMD4(hue, 6 * exp(-12 * landed) * quiet)
    }
  }

  /// The lamps of casts the picture shows at once, as one set: each lamp as bright as theirs together, of their
  /// mixed colour, standing and reaching where their light is centred. Two casts shown at once share the drawn blade,
  /// so their edge lamps stand together; a cast cut short and the one started over it seldom both light a receiver.
  /// One cast's lamps come out as they went in, wherever they give light.
  init(combining sets: [SwordLamps]) {
    func combined(_ lamps: [(place: SIMD4<Float>, colour: SIMD4<Float>)]) -> (SIMD4<Float>, SIMD4<Float>) {
      let total = lamps.reduce(Float(0)) { $0 + $1.colour.w }
      guard total > 0 else { return (.zero, .zero) }
      var place = SIMD4<Float>.zero
      var hue = SIMD3<Float>.zero
      for lamp in lamps where lamp.colour.w > 0 {
        let share = lamp.colour.w / total
        place += lamp.place * share
        hue += SIMD3(lamp.colour.x, lamp.colour.y, lamp.colour.z) * share
      }
      return (place, SIMD4(hue, total))
    }
    (edge, edgeColor) = combined(sets.map { ($0.edge, $0.edgeColor) })
    (contact, contactColor) = combined(sets.map { ($0.contact, $0.contactColor) })
  }
}
