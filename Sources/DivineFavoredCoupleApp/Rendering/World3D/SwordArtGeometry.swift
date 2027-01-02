import Foundation
import GameKernel
import simd

struct SwordVertex {
  var position: SIMD4<Float>
  var normal: SIMD4<Float>
  var color: SIMD4<Float>
  var detail = SIMD4<Float>.zero
}

/// Transient world geometry. Ribbon widths are in metres. The observer affects
/// the cross section of a light ribbon, never the route its centreline follows.
struct SwordArtGeometry {
  typealias V = SIMD3<Float>
  private(set) var vertices: [SwordVertex] = []
  private(set) var spiritSurface = 0..<0
  /// The bloom a landed blow washes over the picture: the world point it centres on and its gain, with its colour and
  /// how far the blow lifts the glow's ceiling, from 0 to 1. A zero gain draws none.
  private(set) var flare = SIMD4<Float>.zero
  private(set) var flareTint = V.zero
  private(set) var glowLift: Float = 0
  let eye: V
  let moment: SwordMoment
  let reduced: Bool
  let wind: V
  private let right: V
  private let forward: V
  private let length: Float
  private var bladeTip = V.zero
  private let up = V(0, 1, 0)
  private let tau = 2 * Float.pi
  private let jade = V(0.19, 0.84, 0.71)
  private let silver = V(0.79, 0.95, 1)
  private let indigo = V(0.25, 0.45, 0.87)
  private let gold = V(1, 0.72, 0.31)

  init(moment: SwordMoment, eye: V, reduced: Bool, wind: V = .zero) {
    self.moment = moment
    self.eye = eye
    self.reduced = reduced
    self.wind = wind
    let delta = moment.target - moment.origin
    let distance = hypot(delta.x, delta.z)
    if moment.form != .cloudWithoutForm, distance > 0.04 {
      forward = V(delta.x, 0, delta.z) / distance
    } else {
      forward = V(sin(moment.heading), 0, -cos(moment.heading))
    }
    right = V(-forward.z, 0, forward.x)
    length = max(0.35, distance)
    vertices.reserveCapacity(9_000)
  }

  private func point(_ side: Float, _ height: Float, _ distance: Float) -> V {
    moment.origin + right * side + up * height + forward * distance
  }

  private func noise(_ i: Int, _ salt: Int) -> Float {
    var n = UInt32(truncatingIfNeeded: i &* 1_597_334_677 &+ salt &* 381_201_581)
    n ^= n >> 16
    n &*= 2_246_822_519
    n ^= n >> 13
    return Float(n & 0xffff) / 65535
  }

  private func vertex(_ p: V, _ color: V, _ a: Float) -> SwordVertex {
    SwordVertex(position: SIMD4(p, 1), normal: .zero, color: SIMD4(color, min(1, max(0, a))))
  }

  /// A light stroke adds its light to the picture; an underlay is a darker band laid behind a light stroke so the
  /// light reads against a bright sky.
  private func strokePoint(
    _ p: V, _ color: V, _ alpha: Float, _ u: Float, _ v: Float, _ seed: Float, underlay: Bool
  ) -> SwordVertex {
    SwordVertex(
      position: SIMD4(p, 1), normal: SIMD4(0, 0, 0, 3), color: SIMD4(color, alpha),
      detail: SIMD4(u, v, seed, underlay ? 1 : 0))
  }

  private mutating func ribbon(
    _ path: [V], width: Float, color: V, alpha: Float, underlay: Bool = false
  ) {
    guard path.count >= 2, width > 0.0001, alpha > 0.006 else { return }
    let seed = simd_dot(path[0], V(0.31, 1.27, 0.79)) + width * 15
    var previous: (SwordVertex, SwordVertex)?
    var crossAxis = right
    for (i, p) in path.enumerated() {
      let tangent = path[min(path.count - 1, i + 1)] - path[max(0, i - 1)]
      let cross = simd_cross(tangent, eye - p)
      if simd_length_squared(cross) > 0.000001 {
        var axis = simd_normalize(cross)
        if i > 0 && simd_dot(axis, crossAxis) < 0 { axis = -axis }
        crossAxis = axis
      }
      let u = Float(i) / Float(path.count - 1)
      let w = width * (0.10 + 0.90 * sqrt(max(0, sin(.pi * u))))
      let next = (
        strokePoint(p - crossAxis * w, color, alpha, u, -1, seed, underlay: underlay),
        strokePoint(p + crossAxis * w, color, alpha, u, 1, seed, underlay: underlay)
      )
      if let last = previous {
        vertices.append(contentsOf: [last.0, last.1, next.0, next.0, last.1, next.1])
      }
      previous = next
    }
  }

  /// A folded leaf keeps its midrib and silhouette as the wind turns it edge-on.
  private mutating func leaf(
    _ mesh: SwordArtBank.SurfaceMesh, at center: V, direction: V,
    span: Float, turn: Float, color: V, opacity: Float, seed: Float
  ) {
    guard opacity > 0.01, span > 0.001 else { return }
    let travel = simd_normalize(direction)
    let perpendicular = simd_cross(travel, up)
    let base = simd_length_squared(perpendicular) > 0.00001 ? simd_normalize(perpendicular) : right
    let edge = base * cos(turn) + simd_cross(travel, base) * sin(turn)
    let surface = simd_cross(travel, edge)
    let points = mesh.vertices.map { v -> SwordVertex in
      let p = center + (edge * v[0] + surface * v[1] + travel * v[2]) * span
      let n = edge * v[3] + surface * v[4] + travel * v[5]
      return SwordVertex(
        position: SIMD4(p, 1), normal: SIMD4(n, 7), color: SIMD4(color, opacity),
        detail: SIMD4(v[6], v[7], seed, 0))
    }
    vertices.append(contentsOf: mesh.indices.map { points[Int($0)] })
  }

  /// Dust rolls along the floor after a grounded hit, on contact time. A missed stroke keeps only its moving trail.
  private mutating func impactWake() {
    guard let age = moment.sinceContact, age < 0.66 else { return }
    let hue: V
    switch moment.form {
    case .breakingWaves, .drivingRain: hue = V(0.51, 0.74, 0.76)
    case .overCangzhou, .cloudWithoutForm: hue = V(0.51, 0.59, 0.73)
    case .daoOne, .whiteStag: hue = V(0.70, 0.55, 0.36)
    default: hue = V(0.55, 0.52, 0.36)
    }
    for i in 0..<(reduced ? 5 : 13) {
      let a = noise(i, 41) * tau
      let late = age - noise(i, 5) * 0.10
      guard late > 0 else { continue }
      let outward = right * cos(a) + forward * sin(a)
      // The dust rises from the court just outside the receiver, never from inside it.
      let radius: Float = Self.receiverRadius + 0.04 + late * (1.25 + noise(i, 12))
      let downwind: V = wind * late * late
      let rise: Float = 0.045 + 0.18 * sin(Float.pi * min(1, late / 0.64))
      let start: V = moment.target + outward * radius
      let place: V = start + downwind + up * rise
      puff(
        place, radius: 0.08 + late * (0.30 + 0.18 * noise(i, 19)), color: hue,
        alpha: 0.51 * exp(-4.2 * late), seed: Float(i) + moment.seconds)
      if !reduced {
        let velocity = outward * (0.95 + noise(i, 52) * 1.5) + up * (1.34 + noise(i, 72) * 1.1)
        let shard =
          moment.target + outward * Self.receiverRadius + velocity * late
          + up * (0.055 - 4.8 * late * late)
        if shard.y >= moment.target.y + 0.012 {
          spark(
            shard, along: velocity - up * 9.6 * late, size: 0.028 + 0.033 * noise(i, 81),
            color: hue, alpha: exp(-4.4 * late))
        }
      }
    }
  }
  private mutating func spark(_ p: V, along: V, size: Float, color: V, alpha: Float) {
    guard alpha > 0.01, size > 0.0001 else { return }
    let axis = simd_length_squared(along) > 0.0001 ? simd_normalize(along) : up
    let side = simd_cross(eye - p, axis)
    let width = (simd_length_squared(side) > 0.0001 ? simd_normalize(side) : right) * size * 0.24
    let tail = vertex(p - axis * size, color, 0)
    let head = vertex(p + axis * size, color, 0)
    let a = vertex(p - width, color, 0.04 * alpha)
    let b = vertex(p + width, color, 0.04 * alpha)
    let center = vertex(p, simd_mix(color, silver, V(repeating: 0.40)), alpha)
    vertices.append(contentsOf: [
      tail, a, center, a, head, center, head, b, center, b, tail, center,
    ])
  }

  /// The colour the form's steel leaves in the air.
  private var wakeTint: V {
    switch moment.form {
    case .daoOne: gold
    case .overCangzhou, .drivingRain: V(0.45, 0.70, 1)
    case .whiteStag: V(0.80, 0.97, 0.95)
    case .cloudWithoutForm: V(0.62, 0.80, 0.88)
    case .dappledCanopy: V(0.93, 0.85, 0.52)
    case .breakingWaves, .startledBough: jade
    }
  }

  /// Seconds of the cut the wake keeps, and the rows it keeps them in.
  static let wakeSpan: Float = 0.1
  static let wakeRows = 14

  /// The window in which a form's steel leaves a wake: from a tenth of a second before the release to the settle.
  static func wakeWindow(_ form: SwordForm) -> ClosedRange<Float> {
    Float(form.beats.release - 3) / 30...Float(form.beats.settle) / 30
  }

  /// How brightly the steel's wake shows at `seconds` into the performance: by how fast the tip travels, inside the
  /// stroke's window only. A wind-up or a settling blade leaves nothing however fast it moves.
  static func wakeGlow(_ action: SwordArtBank.Action, form: SwordForm, seconds: Float) -> Float {
    let window = wakeWindow(form)
    let live =
      SwordMoment.ease(window.lowerBound, window.lowerBound + 0.05, seconds)
      * (1 - SwordMoment.ease(window.upperBound - 0.1, window.upperBound, seconds))
    return SwordMoment.ease(4, 13, action.tipSpeed(atFrame: seconds * 30)) * live
  }

  /// The steel's wake over the last tenth of a second: a crescent swept by the blade, as wide as its outer seven tenths
  /// at the newest row and narrowing to the tip's own path at the oldest, hottest along the edge and at its newest end,
  /// as bright as the tip was fast. Its newest row is the drawn blade; older rows follow the baked cut, the drawn
  /// blade's offset from it fading out along the wake.
  private mutating func bladeWake(_ action: SwordArtBank.Action, model: simd_float4x4, heel: V) {
    let window = Self.wakeWindow(moment.form)
    let now = moment.seconds
    let presence = (1 - moment.steelDissolve) * (reduced ? 0.7 : 1)
    guard now > window.lowerBound, now - Self.wakeSpan < window.upperBound, presence > 0.01 else {
      return
    }
    func world(_ p: V) -> V { (model * SIMD4(p, 1)).xyz }
    let baked = action.edge(atFrame: now * 30)
    let heelShift = heel - world(baked.heel)
    let tipShift = bladeTip - world(baked.tip)
    let tint = wakeTint
    let seed = Float(moment.form.beats.release) * 0.37
    var rows: [(inner: SwordVertex, outer: SwordVertex, glow: Float)] = []
    for i in 0..<Self.wakeRows {
      let age = Float(i) / Float(Self.wakeRows - 1)
      let time = max(0, now - Self.wakeSpan * age)
      let edge = action.edge(atFrame: time * 30)
      let held = 1 - age
      let h = world(edge.heel) + heelShift * held
      let t = world(edge.tip) + tipShift * held
      let glow = Self.wakeGlow(action, form: moment.form, seconds: time) * presence
      func point(_ p: V, _ across: Float) -> SwordVertex {
        SwordVertex(
          position: SIMD4(p, 1), normal: SIMD4(0, 0, 0, 5), color: SIMD4(tint, glow),
          detail: SIMD4(age, across, seed, 0))
      }
      rows.append((point(simd_mix(h, t, V(repeating: 0.30 + 0.62 * age)), 0), point(t, 1), glow))
    }
    guard rows.contains(where: { $0.glow > 0.01 }) else { return }
    for (last, next) in zip(rows, rows.dropFirst()) {
      vertices.append(contentsOf: [
        last.inner, last.outer, next.inner, next.inner, last.outer, next.outer,
      ])
    }
  }

  mutating func build(
    action: SwordArtBank.Action, bank: SwordArtBank, model: simd_float4x4, liveHeel: V? = nil,
    liveTip: V? = nil
  ) {
    let p = moment.progress
    let current = action.edge(atFrame: moment.seconds * 30)
    let heel = liveHeel ?? (model * SIMD4(current.heel, 1)).xyz
    bladeTip = liveTip ?? (model * SIMD4(current.tip, 1)).xyz
    // The steel's own light gathers in the last third of a second before the release and fades as the form settles.
    let charge =
      SwordMoment.ease(moment.release - 0.32, moment.release, moment.seconds)
      * (1 - SwordMoment.ease(moment.recovery - 0.08, moment.recovery + 0.16, moment.seconds))
    let visibility = (1 - moment.steelDissolve) * sin(.pi * p)
    ribbon(
      [heel, simd_mix(heel, bladeTip, V(repeating: 0.42)), bladeTip], width: 0.011 + 0.010 * charge,
      color: simd_mix(moment.form == .daoOne ? gold : silver, wakeTint, V(repeating: 0.45 * charge)),
      alpha: (0.42 + 0.58 * charge) * visibility)
    bladeWake(action, model: model, heel: heel)
    switch moment.form {
    case .breakingWaves: waves(bank.effects.wave)
    case .whiteStag: whiteStag(bank.stag)
    case .overCangzhou: cangzhou()
    case .cloudWithoutForm: clouds()
    case .daoOne: dawn(bank.effects.corona)
    case .startledBough: bough(bank.effects.leaf)
    case .drivingRain: rain()
    case .dappledCanopy: canopy(bank.effects.leaf)
    }
    releaseGlint()
    impactWake()
    impact()
    // Nothing outlives the cast. Everything fades over its last moments and is gone a frame before the moment ends,
    // so the end of the cast never cuts a visible effect off.
    let closing = moment.closing
    if closing < 1 {
      for i in vertices.indices { vertices[i].color.w *= closing }
      flare.w *= closing
      glowLift *= closing
    }
  }

  /// Seconds of contact time a landed blow's flash and ring last.
  static let flashLife: Float = 0.25
  static let ringLife: Float = 0.6
  /// Seconds the edge's glint lasts at the release.
  static let glintLife: Float = 0.12
  /// Metres from a receiver's axis to its surface: the training post, or the wolf's flank.
  static let receiverRadius: Float = 0.2
  /// Metres the flash stands off the contact toward the lens.
  static let flashStandOff: Float = 0.15
  /// What a flash marks, in its `detail.w`: a landed blow, or the edge's glint at the release.
  enum FlashRole: Float {
    case blow = 0
    case glint = 1
  }

  /// Where a landed blow shows: on the receiver's surface on the lens's side, at the height the edge meets it, so the
  /// body it lands on does not hide the blow. Dao One's blow lands in the storm's eye.
  private var contactPoint: V {
    if moment.form == .daoOne { return stormEye }
    if moment.form == .whiteStag, let centre = moment.curtain { return centre }
    let lens = V(eye.x - moment.target.x, 0, eye.z - moment.target.z)
    let face = simd_length_squared(lens) > 0.0001 ? simd_normalize(lens) : -forward
    return moment.target + up * 1.05 + face * (Self.receiverRadius + 0.05)
  }

  /// The eye of Dao One's storm, above the receiver.
  private var stormEye: V { moment.target + up * 3.02 }

  /// The release itself: the edge catches the light for a moment as the stroke is let go.
  private mutating func releaseGlint() {
    let since = moment.afterRelease
    guard moment.form != .cloudWithoutForm, since >= 0, since < Self.glintLife else { return }
    let fade = 1 - since / Self.glintLife
    flash(
      bladeTip, radius: 0.22 + 0.16 * fade, color: simd_mix(wakeTint, V(1, 1, 1), V(repeating: 0.5)),
      strength: fade * fade * (reduced ? 0.6 : 1), seed: 0.785, role: .glint)
  }

  /// The colour a landed blow flashes.
  private var impactTint: V {
    switch moment.form {
    case .daoOne: V(1, 0.86, 0.55)
    case .breakingWaves, .startledBough: V(0.70, 1, 0.92)
    case .dappledCanopy: V(1, 0.92, 0.66)
    default: V(0.78, 0.90, 1)
    }
  }

  /// The instant a stroke connects: a flash at the contact, a ring running out over the court and sparks thrown off
  /// the blow. All of it runs on contact time, which goes on through the hit-stop while the fighters hold. A stroke
  /// that found nobody shows none of it.
  private mutating func impact() {
    guard let contact = moment.sinceContact, let weight = moment.form.impact else { return }
    let tint = impactTint
    let quiet: Float = reduced ? 0.6 : 1
    let hit = contactPoint
    if contact < Self.flashLife {
      let lens = eye - hit
      let standOff =
        simd_length_squared(lens) > 1 ? simd_normalize(lens) * Self.flashStandOff : .zero
      // Its last tenth of a second tapers it to nothing, so the end of its life cuts nothing visible off.
      flash(
        hit + standOff, radius: weight.flash * (0.75 + 0.5 * SwordMoment.ease(0, 0.12, contact)),
        color: tint,
        strength: exp(-14 * contact) * (1 - SwordMoment.ease(Self.flashLife - 0.1, Self.flashLife, contact))
          * quiet,
        seed: Float(moment.form.impactFrame) * 0.61, role: .blow)
    }
    // The picture itself answers the blow for a couple of frames, and the glow's ceiling lifts with it.
    flare = SIMD4(hit, weight.flare * exp(-30 * contact) * (reduced ? 0.4 : 1))
    flareTint = tint
    glowLift = exp(-contact / 0.12) * quiet
    if contact < Self.ringLife {
      let floor = V(moment.target.x, moment.origin.y + 0.025, moment.target.z)
      let run = 1 - exp(-6.5 * contact)
      // The front thickens as it runs out, the dust it raises spreading behind it.
      shockRing(
        floor, radius: 0.12 + weight.ring * run, width: 0.05 + 0.20 * run, color: tint,
        alpha: (1 - SwordMoment.ease(0.06, Self.ringLife, contact)) * quiet,
        seed: Float(moment.form.beats.end) * 0.29)
    }
    let life = max(0, 1 - contact / 0.48)
    guard life > 0 else { return }
    for i in 0..<(reduced ? weight.sparks / 3 : weight.sparks) {
      let a = noise(i, 6) * tau
      let direction = right * cos(a) + up * (0.3 + noise(i, 9)) + forward * sin(a) * 0.55
      spark(
        hit + direction * contact * (1.3 + noise(i, 13) * 2.2) - up * contact * contact * 2,
        along: direction, size: 0.09 * life, color: simd_mix(silver, tint, V(repeating: 0.5)),
        alpha: life)
    }
  }

  /// A burst of light facing the lens: a hot core, a halo and four thin rays.
  private mutating func flash(
    _ center: V, radius: Float, color: V, strength: Float, seed: Float, role: FlashRole
  ) {
    let delta = eye - center
    guard strength > 0.01, radius > 0.001, simd_length_squared(delta) > 0.000001 else { return }
    let toward = simd_normalize(delta)
    let edge = simd_cross(up, toward)
    let across = simd_length_squared(edge) > 0.0001 ? simd_normalize(edge) : right
    let rise = simd_normalize(simd_cross(toward, across))
    func corner(_ x: Float, _ y: Float) -> SwordVertex {
      SwordVertex(
        position: SIMD4(center + (across * x + rise * y) * radius, 1), normal: SIMD4(toward, 6),
        color: SIMD4(color, strength), detail: SIMD4(x, y, seed, role.rawValue))
    }
    let (a, b, c, d) = (corner(-1, -1), corner(1, -1), corner(1, 1), corner(-1, 1))
    vertices.append(contentsOf: [a, b, c, a, c, d])
  }

  /// A ring of light running out over the court from a landed blow, lying on the ground.
  private mutating func shockRing(
    _ center: V, radius: Float, width: Float, color: V, alpha: Float, seed: Float
  ) {
    guard alpha > 0.01, radius > 0.02 else { return }
    let segments = 56
    func corner(_ i: Int, _ across: Float) -> SwordVertex {
      let a = tau * Float(i) / Float(segments)
      let r = max(0, radius + across * width)
      return SwordVertex(
        position: SIMD4(center + V(cos(a) * r, 0, sin(a) * r), 1), normal: SIMD4(0, 1, 0, 8),
        color: SIMD4(color, alpha), detail: SIMD4(Float(i) / Float(segments), across, seed, 0))
    }
    for i in 0..<segments {
      let (a, b, c, d) = (corner(i, -1), corner(i, 1), corner(i + 1, -1), corner(i + 1, 1))
      vertices.append(contentsOf: [a, b, c, c, b, d])
    }
  }

  /// The share of the way to the receiver before which the wave throws no foam or spray: nearer, it would break over
  /// the heroine herself.
  static let foamStart: Float = 0.15

  /// The blade reaches the front of the receiver on the exact gameplay
  /// cue. A short-range cast still has a positive length.
  private var strokeReach: Float { length - Self.receiverRadius }
  private var strikeTime: Float { Float(moment.form.impactFrame - moment.form.beats.release) / 30 }

  private mutating func waves(_ mesh: SwordArtBank.SurfaceMesh) {
    let t = moment.afterRelease
    guard t > -0.25 else { return }
    if t < 0 {
      let windup = 1 + t / 0.25
      for i in 0..<(reduced ? 4 : 10) {
        let a = noise(i, 14) * tau + windup * 0.7
        let radial: V = right * cos(a) + forward * sin(a)
        let radius: Float = 0.42 * (1 - windup) + 0.07
        let offset: V = up * (noise(i, 21) - 0.5) * 0.24
        let p: V = bladeTip + radial * radius + offset
        spark(p, along: bladeTip - p, size: 0.048, color: silver, alpha: windup * 0.75)
      }
      return
    }
    let front = min(1, (t + 0.012) / (strikeTime + 0.012))
    let life = max(0, 1 - t / 1.02)
    for side: Float in [-1, 1] {
      let points = mesh.vertices.map { v -> SwordVertex in
        let u = front * v[6]
        let q = v[7]
        let energetic = 0.22 + 0.76 * max(0, sin(.pi * u)) + 0.30 * u
        let swelling = energetic * (0.72 + 0.28 * cos(6 * u - t * 4 + side * 0.43))
        let perturb = 0.065 * sin(18 * u - t * 8 + q * 2) + 0.028 * sin(39 * u + t * 6)
        // The lip curls forward over the face of the wave as it runs.
        let curl = 0.38 * v[1] * v[1] * v[1] * swelling
        let breaker = q * q * swelling * SwordMoment.ease(0.24, 0.87, u)
        let lip = v[0] * swelling + 0.16 * breaker * sin(8 * u - 4 * t + side)
        let foot = point(
          side * (0.10 + 0.26 * u + lip), 0.044 + v[1] * swelling + perturb * q + 0.15 * breaker,
          u * length + curl)
        let pos = simd_mix(bladeTip, foot, V(repeating: SwordMoment.ease(0, 0.20, u)))
        let tail = 1 - SwordMoment.ease(0.83, 1, v[6])
        return SwordVertex(
          position: SIMD4(pos, 1), normal: SIMD4(0, 1, 0, 4),
          color: SIMD4(0.11, 0.55, 0.58, life * (0.38 + 0.45 * q) * (0.42 + 0.58 * tail)),
          detail: SIMD4(u, q, side, t))
      }
      vertices.append(contentsOf: mesh.indices.map { points[Int($0)] })
      // Interrupted crest caps and beads travel with the leading lip, once it has left the heroine.
      // Reduced motion thins the beads out along the whole lip rather than cutting the lip short.
      let beads = reduced ? 9 : 27
      for j in 0..<beads {
        let u = (Float(j) + 0.35) / Float(beads)
        guard u < front, u >= Self.foamStart else { continue }
        let age = max(0, t - u * strikeTime)
        let crest = sin(.pi * u) * 0.69 + 0.22
        let p = point(
          side * (0.13 + 0.28 * u + 0.88 * crest), 0.05 + crest * (0.83 + 0.15 * sin(13 * u)),
          length * u)
        let motion =
          right * side * (0.4 + noise(j, 29)) + up * (1.4 + noise(j, 12) * 1.8) + forward * 0.48
        // Wind tears a veil off the far side of the crest. Drift it
        // outward so it never crosses the hand or the central blade.
        if j.isMultiple(of: 3), age > 0, age < 0.47, u > 0.38 {
          let outward: V = right * side * 0.66
          let rising: V = outward + up * 0.74
          let drift: V = rising + forward * 0.53 + wind * 0.25
          puff(
            p + drift * age, radius: 0.14 + 0.32 * age, color: V(0.56, 0.80, 0.81),
            alpha: 0.37 * life * sin(.pi * age / 0.47), seed: u * 9 + side)
        }
        let droplet = p + motion * age + wind * age * age - up * 3.6 * age * age
        if droplet.y > moment.origin.y + 0.05 {
          spark(
            droplet, along: motion - up * 7.2 * age, size: 0.032 + 0.047 * noise(j, 6),
            color: silver, alpha: 0.85 * life)
        }
        if j.isMultiple(of: 3), age < 0.38 {
          // Spray tears off the crest in streaks rather than rolling off it in balls.
          for s in 0..<3 {
            let spray =
              forward * (0.9 + noise(j * 3 + s, 31)) + up * (0.8 + 1.2 * noise(j * 3 + s, 33))
              + right * side * (0.3 + 0.6 * noise(j * 3 + s, 35))
            let launched: V = p + up * 0.05 + spray * age
            let windDrift: V = wind * age * age
            let fall: V = up * 2.4 * age * age
            let position: V = launched + windDrift - fall
            let velocity: V = spray - up * 4.8 * age
            spark(
              position, along: velocity, size: 0.07 + 0.05 * noise(j * 3 + s, 37),
              color: V(0.80, 0.95, 0.92), alpha: 0.7 * life * (1 - age / 0.38))
          }
        }
      }
    }
    // Torn spray thrown off either lip travels ahead of the crest.
    // At speed it reads as a translucent sheet, then falls into beads.
    if front > Self.foamStart {
      for sign: Float in [-1, 1] {
        let count = reduced ? 4 : 10
        for i in 0..<count {
          let u = 0.37 + Float(i) / Float(count) * 0.61
          let age = t - u * strikeTime
          guard age > 0 && age < 0.43 else { continue }
          let swell = sin(.pi * u)
          let center = point(sign * (0.52 + 0.62 * swell + 0.47 * age),
                             0.32 + swell * 0.76 + 1.65 * age - 4.2 * age * age, u * length)
          let drift = forward * 0.38 + wind * 0.21
          puff(center + drift * age, radius: 0.19 + 0.28 * age, color: V(0.62, 0.83, 0.86),
               alpha: 0.42 * life * sin(.pi * age / 0.43), seed: 7 * u + sign)
        }
      }
    }
    let core = (0...22).map { j -> V in
      let u = Float(j) / 22 * front
      // The edge cuts horizontally between the breakers. It remains
      // well above their foam and only sweeps aside on the rising crest.
      let sweep = sin(.pi * u)
      let p = point(0.09 * sweep * sin(9 * u - t * 6), 1.22 + 0.19 * sweep, strokeReach * u)
      return simd_mix(bladeTip, p, V(repeating: SwordMoment.ease(0, 0.19, u)))
    }
    ribbon(core, width: 0.14 * life, color: V(0.06, 0.29, 0.34), alpha: 0.44 * life, underlay: true)
    ribbon(core, width: 0.071 * life, color: V(0.74, 1, 0.89), alpha: 0.98 * life)
  }

  private mutating func cangzhou() {
    let t = moment.afterRelease
    guard t > -0.24 else { return }
    let life = 1 - SwordMoment.ease(0.45, 1.00, t)
    let amount = reduced ? 3 : 5
    // On contact the arcs' tails close on their heads within 80 ms, so the edges end in the blow instead of
    // sliding on into the receiver.
    let closing = moment.sinceContact.map { SwordMoment.ease(0, 0.08, $0) } ?? 0
    for k in 0..<amount {
      // Later arcs cross the distance faster. The earlier version
      // clipped their tails before the last edges reached the target.
      let start = Float(k) / Float(amount - 1) * 0.212 - 0.15
      let run = (t - start) / (strikeTime - start)
      guard run > 0, run < 1.67 else { continue }
      let head = min(1, run)
      let trailing = max(0, run - 0.54)
      let tail = trailing + (head - trailing) * closing
      guard tail < head - 0.002 else { continue }
      let rank = Float(k) - Float(amount - 1) / 2
      var edge: [V] = []
      var back: [V] = []
      for j in 0...26 {
        let f = Float(j) / 26
        let u = tail + (head - tail) * f
        let bow = sin(.pi * u)
        // Open a fan above the water, then braid all five tips into
        // the same landing. Distinct arcs remain legible in profile.
        let sweep = 0.18 * sin(6.4 * u + rank * 0.58)
        let twist = (rank * 0.49 + sweep) * bow
        let height = 0.88 + 0.17 * u + bow * (1.22 + 0.23 * rank)
        let apex = point(twist, height, u * strokeReach)
        let p = simd_mix(bladeTip, apex, V(repeating: SwordMoment.ease(0, 0.19, u)))
        edge.append(p)
        back.append(
          p - up * (0.10 + 0.065 * cos(u * 7 + rank)) * sin(.pi * f) + right * 0.045 * rank
            * sin(.pi * f))
      }
      let dominant = k == amount / 2
      // The main arc is a broad crescent of light over a darker band; the others are thin edges beside it.
      ribbon(
        back, width: dominant ? 0.25 : 0.046, color: V(0.10, 0.20, 0.42),
        alpha: life * (dominant ? 0.55 : 0.35), underlay: true)
      ribbon(
        edge, width: dominant ? 0.21 : 0.041,
        color: dominant ? V(0.78, 0.96, 1) : V(0.40, 0.67, 0.83), alpha: life * 0.97)
      if let p = edge.last, run < 1 {
        let axis = edge[edge.count - 1] - edge[edge.count - 2]
        spark(p, along: axis, size: dominant ? 0.13 : 0.066, color: silver, alpha: life)
      }
    }
    // A shallow ripple marks the wake only after the descending edge touches the court, on contact time.
    if let time = moment.sinceContact {
      for k in 0..<(reduced ? 2 : 4) {
        let radius = time * (1.95 + 0.39 * Float(k))
        guard radius > 0.08 else { continue }
        let path = (0...22).map { j -> V in
          let a = (Float(j) / 22 * 0.79 + Float(k) * 0.28) * Float.pi
          return moment.target + right * (cos(a) * radius) + forward * (sin(a) * radius * 0.74) + up
            * 0.031
        }
        ribbon(path, width: 0.018, color: indigo, alpha: life * 0.6)
      }
    }
  }

  private mutating func puff(_ center: V, radius: Float, color: V, alpha: Float, seed: Float) {
    let delta = eye - center
    guard simd_length_squared(delta) > 0.000001 else { return }
    let direction = simd_normalize(delta)
    let edge = simd_cross(up, direction)
    let across = simd_length_squared(edge) > 0.0001 ? simd_normalize(edge) : right
    let vertical = simd_normalize(simd_cross(direction, across))
    func corner(_ x: Float, _ y: Float) -> SwordVertex {
      SwordVertex(
        position: SIMD4(center + across * (x * radius) + vertical * (y * radius * 0.78), 1),
        normal: SIMD4(x, y, seed, -1), color: SIMD4(color, alpha), detail: SIMD4(center, radius))
    }
    let a = corner(-1, -1)
    let b = corner(1, -1)
    let c = corner(1, 1)
    let d = corner(-1, 1)
    vertices.append(contentsOf: [a, b, c, a, c, d])
  }

  private mutating func clouds() {
    let u = moment.progress
    // The body dissolves before crossing. Its lightest trailing wisps
    // stretch along the actual escape vector, even for a sideways step.
    let travel = SwordMoment.ease(0.26, 0.73, u)
    let passage = moment.target - moment.origin
    let drift = simd_length_squared(passage) > 0.001 ? simd_normalize(passage) : forward
    let across = simd_cross(drift, up)
    let amount = reduced ? 8 : 16
    for i in 0..<amount {
      let into = i.isMultiple(of: 2)
      let life =
        into
        ? SwordMoment.ease(0.32, 0.64, u) * (1 - SwordMoment.ease(0.66, 0.98, u))
        : SwordMoment.ease(0.035, 0.29, u) * (1 - SwordMoment.ease(0.42, 0.86, u))
      guard life > 0.007 else { continue }
      let base = into ? moment.target : moment.origin
      let spin = noise(i, 68) * tau + u * (into ? -2.8 : 2.4)
      let rise = noise(i, 69)
      let dissolve = into ? 1 - travel : travel
      let radius = 0.16 + 0.23 * rise + 0.33 * dissolve
      let p =
        base + right * (cos(spin) * radius) + forward * (sin(spin) * radius) + up
        * (0.12 + 1.43 * rise + dissolve * 0.24) + wind * (dissolve * dissolve * 0.58)
        + drift * ((into ? -1 : 1) * 0.37 * dissolve * (1 - rise))
      let tint = simd_mix(V(0.29, 0.42, 0.48), V(0.80, 0.85, 0.84), V(repeating: rise))
      puff(
        p, radius: 0.28 + 0.22 * noise(i, 17) + 0.08 * dissolve, color: tint, alpha: life * 0.61,
        seed: Float(i) * 0.731 + moment.seconds * 0.70)
    }
    let connecting = sin(.pi * travel)
    if connecting > 0.05 {
      // The bridge runs the whole way from her to where she comes out, more thinly under reduced motion.
      let puffs = reduced ? 4 : 10
      for j in 0..<puffs {
        let q = Float(j) / Float(puffs - 1)
        let lift = sin(.pi * q)
        let curl = sin(tau * q - 4.6 * u) * lift
        let p = simd_mix(moment.origin, moment.target, V(repeating: q))
          + up * (0.22 + 0.64 * lift + 0.18 * curl)
          + across * (0.34 * curl) + wind * (0.20 * q)
        puff(
          p, radius: 0.12 + 0.18 * sin(.pi * q), color: V(0.61, 0.74, 0.78),
          alpha: 0.48 * connecting, seed: Float(j) + u * 2)
      }
    }
    let veil = moment.castDissolve * sin(.pi * u)
    if veil > 0.01 {
      // Two low eddies catch up from her footprint. Resolve the path
      // analytically to keep cancellation and replay independent of frame rate.
      for sign: Float in [-1, 1] {
        let strands = reduced ? 4 : 9
        for j in 0..<strands {
          let along = Float(j) / Float(strands - 1)
          let s = simd_clamp(travel - 0.34 * along, 0, 1)
          let angle = 4.7 * along + 4.8 * u + sign
          let radius = 0.14 + 0.36 * along
          let center = moment.origin + passage * s + across * (sign * radius * cos(angle))
            + up * (0.26 + 0.17 * sin(angle) + s * 0.29)
          puff(center, radius: 0.22 + 0.12 * along, color: V(0.47, 0.66, 0.72),
               alpha: 0.36 * veil * (1 - along * 0.8), seed: along * 2.6 + sign)
        }
      }
    }
    // Cool capillary wisps appear along the dissolving silhouette, then drift away with the mist.
    for i in 0..<(reduced ? 10 : 26) {
      let phase = noise(i, 8)
      let birth = phase * 0.42
      guard u > birth else { continue }
      let age = u - birth
      let side = cos(phase * tau)
      let pos =
        simd_mix(moment.origin, moment.target, V(repeating: travel)) + right * side
        * (0.18 + age * 0.43)
        + up * (0.16 + 1.35 * noise(i, 25) + age * 0.24) + wind * age * 0.39
      spark(
        pos, along: up + wind * 0.48, size: 0.022 + 0.026 * phase, color: V(0.75, 0.91, 0.94),
        alpha: 0.42 * max(0, 1 - age * 1.4) * sin(.pi * u))
    }
  }

  /// Metres the stag's path stops short of the receiver's axis at the blow, beyond the baked path's 0.62: its front, at
  /// full size, then meets the receiver's surface instead of passing through it.
  static let stagStopShort: Float = 0.51

  /// Rain parts along the travelling white arc. Droplets continue to
  /// fall after the hooves land but never reappear from the paving.
  private mutating func stagRain(flight: Float, strength: Float) {
    let elapsed = moment.afterRelease + 0.3
    let count = reduced ? 14 : 52
    for i in 0..<count {
      let start = noise(i, 146) * 0.76
      let age = elapsed - start
      guard age > 0 else { continue }
      let u = noise(i, 149)
      let motion = SwordMoment.ease(u - 0.21, u + 0.12, flight)
      let fall = 3.28 - (3.1 + 1.8 * noise(i, 171)) * age - 3.2 * age * age
      guard fall > 0.18 else { continue }
      let side: Float = i.isMultiple(of: 2) ? 1 : -1
      let distance = side * (0.16 + 0.59 * noise(i, 151) + 0.46 * motion)
      let center = point(distance, fall, u * strokeReach) + wind * (0.18 * age)
      let axis = up - right * (0.36 * motion * side) - wind * 0.052
      let fade = SwordMoment.ease(0, 0.085, age) * SwordMoment.ease(0.18, 0.50, fall)
      let streak = axis * (0.069 + 0.054 * noise(i, 177))
      ribbon([center - streak, center, center + streak], width: 0.011,
             color: V(0.62, 0.85, 0.94), alpha: strength * fade * (reduced ? 0.28 : 0.62))
    }
  }

  private mutating func whiteStag(_ mesh: SwordArtBank.Stag) {
    if let centre = moment.curtain, !moment.connected, moment.afterImpact < 0 {
      raisedCurtain(centre, beforeImpact: moment.afterImpact)
    }
    let t = moment.afterRelease
    let impact = strikeTime
    let u = min(1, max(0, t / impact))
    let hoof = SwordMoment.ease(0.18, impact, t)
    // The stag leaps down onto the receiver and, from the blow, breaks into shards of light.
    let burst = max(0, t - impact)
    let alpha = SwordMoment.ease(-0.30, 0.03, t) * (1 - SwordMoment.ease(0.05, 0.45, burst))
    guard alpha > 0.01 else { return }
    let scale: Float = 0.85 + 0.22 * hoof
    let distance = length * (0.22 + 0.78 * u) - 0.62 - Self.stagStopShort * u
    func altitude(_ phase: Float) -> Float { (1.83 + 1.86 * phase) * (1 - phase) }
    let height = altitude(u)
    let center = point(0, height, distance)
    let pitch: Float = 0.30 * (1 - 2 * u) * (1 - u * u * u)
    let north = forward * cos(pitch) + up * sin(pitch)
    let top = up * cos(pitch) - forward * sin(pitch)
    let ghost = mesh.vertices.map { v -> SwordVertex in
      let p = V(v[0], v[1], v[2]) + V(v[3], v[4], v[5]) * hoof
      let n = right * v[6] + top * v[7] + north * v[8]
      return SwordVertex(
        position: SIMD4(center + (right * p.x + top * p.y + north * p.z) * scale, 1),
        normal: SIMD4(n, 2), color: SIMD4(v[9], v[10], v[11], alpha * 0.92),
        detail: SIMD4(v[0], v[1], v[2], hoof))
    }
    stagRain(flight: u, strength: alpha)
    let breakPoint = center + north * (0.6 * scale) + up * 0.9
    // The apparition has a closed surface. Draw the visible skin once so its far side does not accumulate opacity.
    let start = vertices.count
    for i in stride(from: 0, to: mesh.indices.count, by: 3) {
      var a = ghost[Int(mesh.indices[i])]
      var b = ghost[Int(mesh.indices[i + 1])]
      var c = ghost[Int(mesh.indices[i + 2])]
      let normal = a.normal.xyz + b.normal.xyz + c.normal.xyz
      guard simd_dot(normal, eye - a.position.xyz) > 0 else { continue }
      if burst > 0 {
        let middle = (a.position.xyz + b.position.xyz + c.position.xyz) / 3
        let away = middle - breakPoint
        let direction =
          simd_length_squared(away) > 0.0001 ? simd_normalize(away) : simd_normalize(normal)
        let speed = 1.4 + 2.6 * noise(i, 97)
        let shift = SIMD4(
          direction * (speed * burst) + up * (1.1 * burst - 4.9 * burst * burst), 0)
        a.position += shift
        b.position += shift
        c.position += shift
      }
      vertices.append(contentsOf: [a, b, c])
    }
    spiritSurface = start..<vertices.count
    // A white arc gathers into the stag before its hooves descend.
    let gather = SwordMoment.ease(-0.34, -0.05, t) * (1 - SwordMoment.ease(0, 0.32, t))
    if gather > 0 {
      let shoulder = center + top * 0.89 + north * 0.18
      let arc = (0...24).map { i -> V in
        let u = Float(i) / 24
        return simd_mix(bladeTip, shoulder, V(repeating: u)) + up * (0.42 * sin(.pi * u))
      }
      ribbon(arc, width: 0.082, color: silver, alpha: gather * (reduced ? 0.38 : 0.77))
    }
    // The main arc and two finer streamers peel away from the flanks
    // on the leap. Their tips retain the height of earlier flight phases.
    let pale = V(0.87, 0.98, 0.96)
    // As the front hooves approach the target, let the streamers
    // disperse above the back. Looking straight along the flight path
    // must not stack three bright ribbons over the point of contact.
    let streak = alpha * (1 - SwordMoment.ease(0.62, 1, u))
    for layer in (reduced ? 0...0 : -1...1) {
      let sign = Float(layer)
      let path = (0...18).map { i -> V in
        let lag = Float(18 - i) / 18
        let past = max(0, u - lag * 0.51)
        let rise = altitude(past) - height
        let x = sign * (0.16 + 0.12 * lag) + 0.075 * sin(7 * lag + sign)
        let y = 0.81 + 0.59 * rise + 0.14 * sign * sin(5 * lag + 1.2)
        return center + right * x + up * y - forward * (0.14 + lag * (1.37 + 0.26 * sign))
      }
      ribbon(path, width: layer == 0 ? 0.082 : 0.024, color: pale,
             alpha: (layer == 0 ? 0.38 : 0.26) * streak)
    }
    if let a = moment.sinceContact {
      brokenCurtain(age: a)
      // A ring of pale sparks bursts from the blow, on the receiver's near side.
      let blow = contactPoint - up * 0.11
      // Reduced motion thins the ring out; it still rings the whole blow.
      let sparks = reduced ? 6 : 19
      for i in 0..<sparks {
        let theta = tau * Float(i) / Float(sparks)
        let dir = right * cos(theta) + up * sin(theta)
        let spot = blow + dir * (0.20 + a * (1.35 + noise(i, 2)))
        spark(spot, along: dir, size: 0.19 * max(0, 1 - 2 * a), color: pale, alpha: alpha)
      }
    }
  }

  /// The receiving swords gather while the rainbow is still in flight.
  /// The last complete curtain and both split halves use the same world
  /// centre, even as the observer orbits the two blades.
  private mutating func raisedCurtain(_ centre: V, beforeImpact: Float) {
    let level = SwordMoment.ease(0.02, 0.49, moment.seconds)
    let pressure = SwordMoment.ease(-0.47, -0.017, beforeImpact)
    let fade = level * (1 - SwordMoment.ease(-0.071, 0, beforeImpact))
    guard level > 0.01 else { return }
    let blades = reduced ? 5 : 11
    for i in 0..<blades {
      let rank = Float(i) / Float(blades - 1) * 2 - 1
      let height = 0.973 - 0.197 * rank * rank
      let span = level * (1.0 - 0.117 * abs(rank))
      let line = (0...10).map { j -> V in
        let u = 2 * Float(j) / 10 - 1
        let fan = rank * (0.681 + 0.137 * u)
        let depth = -0.19 * rank * rank + 0.157 * pressure * (1 - u * u)
        return centre + right * fan + up * (u * height * span) + forward * depth
      }
      let edge = 0.31 + 0.31 * pressure
      ribbon(line, width: 0.043, color: V(0.237, 0.49, 0.67), alpha: fade * 0.29, underlay: true)
      ribbon(line, width: 0.021, color: V(0.617, 0.831, 0.913), alpha: fade * edge)
    }
    // Light bends from the centre toward the outer blades. At the
    // instant of impact this becomes the cut through both halves.
    for sign: Float in [-1, 1] {
      for i in 0..<(reduced ? 2 : 5) {
        let rank = Float(i) / (reduced ? 1 : 4)
        curtainArc(from: centre, side: sign, rank: rank, age: 0, strength: level * (0.31 + 0.69 * pressure))
      }
    }
  }

  private mutating func curtainArc(from centre: V, side: Float, rank: Float, age: Float, strength: Float) {
    let run = 1 - exp(-7 * age)
    let path = (0...10).map { j -> V in
      let u = Float(j) / 10
      let distance = 0.05 + u * 0.58 + run * (0.28 + 0.43 * rank)
      let height = (rank - 0.5) * (0.48 + 0.99 * u) - 3.6 * age * age
      return centre + right * (side * distance) + up * height - forward * (0.16 * u)
    }
    ribbon(path, width: 0.026, color: V(0.53, 0.79, 0.88), alpha: 0.68 * strength)
  }

  /// The two halves of the sword curtain peel away from the hooves.
  /// This belongs to the receiver, so a missed leap leaves no split.
  private mutating func brokenCurtain(age: Float) {
    let fade = 1 - SwordMoment.ease(0.04, 0.34, age)
    guard fade > 0 else { return }
    for sign: Float in [-1, 1] {
      for i in 0..<(reduced ? 2 : 5) {
        let rank = Float(i) / (reduced ? 1 : 4)
        curtainArc(from: contactPoint, side: sign, rank: rank, age: age, strength: fade)
      }
    }
  }

  private mutating func dawn(_ mesh: SwordArtBank.SurfaceMesh) {
    let t = moment.seconds
    // The storm breaks on the blow's time: through the hit-stop that holds `t`, its ring, sparks and shards fly on.
    let age = moment.sinceImpact
    let after = max(0, age)
    let apex = stormEye
    let charge = SwordMoment.ease(0.06, 0.85, t)
    let life = 1 - SwordMoment.ease(0.25, 0.92, after)
    guard charge > 0.002, life > 0.001 else { return }
    let axis = simd_normalize(-forward * 0.44 + right * 0.62 + up * 0.65)
    let tangent = simd_normalize(right - axis * simd_dot(right, axis))
    let lift = simd_normalize(simd_cross(axis, tangent))
    let rupture = SwordMoment.ease(0, 0.45, after)
    let twist = charge * 0.46 + t * 0.22
    let cosine = cos(twist)
    let sine = sin(twist)
    let points = mesh.vertices.map { v -> SwordVertex in
      let u = v[6]
      let vcoord = v[7]
      let a = u * tau
      let l = v[0] * cosine - v[1] * sine
      let h = v[0] * sine + v[1] * cosine
      let impulse = rupture * (0.63 + 0.2 * sin(5 * a)) * (l >= 0 ? Float(1) : -1)
      let p =
        apex + tangent * (1.23 * l + impulse) + lift * (1.02 * h + 0.12 * rupture * sin(5 * a))
        + axis * (v[2] * 0.9 + 0.085 * sin(a * 5 - t * 2))
      let normal = tangent * v[3] + lift * v[4] + axis * v[5]
      return SwordVertex(
        position: SIMD4(p, 1), normal: SIMD4(normal, 9),
        color: SIMD4(0.97, 0.62, 0.24, charge * life), detail: SIMD4(u, vcoord, t, rupture))
    }
    for i in stride(from: 0, to: mesh.indices.count, by: 3) {
      let a = Int(mesh.indices[i])
      let b = Int(mesh.indices[i + 1])
      let c = Int(mesh.indices[i + 2])
      // Storm fragments separate along uneven fissures through the modeled torus.
      let p = mesh.vertices[a]
      if rupture > 0.01, abs(sin(tau * p[6] * 3.0 + 0.65 * sin(p[7] * tau))) < rupture * 0.32 {
        continue
      }
      vertices.append(contentsOf: [points[a], points[b], points[c]])
    }
    for i in 0..<(reduced ? 9 : 18) {
      let a = Float(i) * 2.39996 + twist
      let r = 0.68 + 0.52 * noise(i, 8)
      let across: V = tangent * cos(a) * r
      let rise: V = lift * sin(a) * r * 0.77
      let ring: V = apex + across + rise
      let sway: V = wind * 0.12 * sin(a + t)
      let p: V = ring - axis * 0.22 + sway
      puff(
        p, radius: 0.23 + 0.25 * noise(i, 30), color: V(0.24, 0.23, 0.31),
        alpha: charge * life * 0.39, seed: Float(i) * 0.7 + t * 0.53)
    }
    // Ionization crawls along two discontinuous storm fronts before the central discharge.
    for i in 0..<2 {
      let start = Float(i) * 2.87 + twist
      let path = (0...28).map { j -> V in
        let u = Float(j) / 28
        let a = start + u * (i == 0 ? 2.45 : 1.94)
        let radius = 1.08 + 0.12 * sin(3 * a + 0.6) + 0.048 * cos(7 * a)
        let split: Float = cos(a) >= 0 ? 1 : -1
        return apex + tangent * (1.23 * cos(a) * radius + rupture * 0.76 * split)
          + lift * (0.78 * sin(a) * radius) + axis * (0.11 * sin(a * 3) + 0.21)
      }
      ribbon(path, width: i == 0 ? 0.044 : 0.030, color: gold, alpha: charge * life * 0.89)
    }
    // Lightning strikes in discrete flashes, each strike its own shape: two while the storm gathers and the
    // discharge at the blow, never more than three to a second. Under reduced motion the bolts hold steady and dim
    // instead of flashing.
    if reduced {
      let steady = 0.4 * SwordMoment.ease(0.5, 1.0, t) * (1 - SwordMoment.ease(-0.01, 0.11, age))
      for prong in 0..<2 { bolt(from: apex, strike: 0, prong: prong, alpha: steady, fork: false) }
    } else {
      for (index, start) in Self.lightning.enumerated() {
        let shown = Self.boltShown(t - start)
        for prong in 0..<3 {
          bolt(from: apex, strike: index + 1, prong: prong, alpha: shown * charge, fork: true)
        }
      }
    }
    StormColumn(age: age, reduced: reduced).append(
      to: &vertices, eye: apex, right: right, forward: forward)
    if t >= moment.release {
      let reach = SwordMoment.ease(moment.release, Float(moment.form.impactFrame) / 30, t)
      let direction = apex - bladeTip
      let distance = max(0.10, simd_length(direction))
      let extend = 1 + 0.55 / distance * SwordMoment.ease(0, 0.12, after)
      let path = (0...16).map { bladeTip + direction * (Float($0) / 16 * reach * extend) }
      let fade = 1 - SwordMoment.ease(0.17, 0.65, after)
      ribbon(path, width: 0.12, color: V(0.48, 0.36, 0.30), alpha: 0.30 * fade, underlay: true)
      ribbon(path, width: 0.034, color: V(1, 0.96, 0.80), alpha: 0.92 * fade)
    }
    if age >= 0 {
      for i in 0..<(reduced ? 23 : 73) {
        let a = Float(i) * 2.39996
        let dir = tangent * cos(a) + lift * sin(a) + axis * (noise(i, 52) - 0.5) * 1.4
        let speed = 0.70 + noise(i, 81) * 2.65
        let p =
          apex + dir * (0.10 + age * speed) + wind * age * age * 0.21 - up * (age * age * 0.88)
        spark(
          p, along: dir - up * age, size: (0.028 + 0.105 * noise(i, 26)) * life,
          color: i.isMultiple(of: 4) ? silver : gold, alpha: life)
      }
      // The torus breaks: shards fly off its rim, fast.
      let shards = reduced ? 6 : 16
      for i in 0..<shards {
        let a = tau * Float(i) / Float(shards) + noise(i, 91) * 0.3 + twist
        let dir = tangent * cos(a) + lift * (sin(a) * 0.8)
        let speed = 3 + 3 * noise(i, 93)
        let p = apex + dir * (1.15 + age * speed) - up * (age * age * 2.4)
        spark(
          p, along: dir * speed - up * (4.8 * age), size: (0.10 + 0.08 * noise(i, 95)) * life,
          color: gold, alpha: life)
      }
    }
  }

  /// Seconds into Dao One at which the gathering storm strikes, before the discharge at the blow.
  static let lightning: [Float] = [0.70, 1.15]

  /// How much of a lightning strike shows `local` seconds after it: all of it for two frames, fading over a third,
  /// nothing before or after.
  static func boltShown(_ local: Float) -> Float {
    guard local >= 0, local < 0.1 else { return 0 }
    return local < 0.067 ? 1 : 1 - (local - 0.067) / 0.033
  }

  /// One bolt from the storm's eye toward the court: a jagged path fixed by its strike and prong, with a fork two
  /// thirds of the way down.
  private mutating func bolt(from source: V, strike: Int, prong: Int, alpha: Float, fork: Bool) {
    guard alpha > 0.01 else { return }
    let salt = 21 + 7 * strike + prong
    let phase = Float(prong) * 2.09 + Float(strike) * 1.3
    var path: [V] = []
    var branch: [V] = []
    for j in 0...23 {
      let f = Float(j) / 23
      let jag = (noise(j, salt) - 0.5) * 0.36 * sin(.pi * f)
      let lean = (noise(j / 3, salt + 3) - 0.5) * 0.18 * f
      let p =
        source - up * (2.25 * f) + right * (jag + cos(phase) * 0.55 * f + lean)
        + forward * (sin(phase) * 0.35 * f + (noise(j, salt + 5) - 0.5) * 0.16 * sin(.pi * f))
      path.append(p)
      if fork, j >= 13, j <= 20 {
        let split = Float(j - 13) / 7
        branch.append(
          p + right * (split * split * (prong.isMultiple(of: 2) ? 0.42 : -0.42)) + up * (split * 0.25))
      }
    }
    ribbon(
      path, width: prong == 0 ? 0.07 : 0.04,
      color: prong == 0 ? V(0.88, 0.80, 1) : V(0.60, 0.55, 0.92), alpha: alpha)
    if fork { ribbon(branch, width: 0.022, color: V(0.85, 0.72, 0.95), alpha: alpha * 0.75) }
  }

  private mutating func bough(_ mesh: SwordArtBank.SurfaceMesh) {
    let t = moment.afterRelease
    guard t >= -0.11 else { return }
    let sweep = SwordMoment.ease(0, strikeTime, t)
    let life = 1 - SwordMoment.ease(0.13, 0.43, t)
    let start = bladeTip
    if t >= 0 {
      for i in 0..<(reduced ? 1 : 3) {
        let tail = min(sweep, max(0, (t - 0.045 - Float(i) * 0.012) * 5.7))
        let path = (0...20).map { j -> V in
          let u = tail + (sweep - tail) * Float(j) / 20
          let curve = sin(.pi * u)
          // A quick, shallow stroke. A pair of finer afterimages
          // separate near the middle and rejoin at the receiver.
          let stroke = simd_mix(start, point(0, 1.03, strokeReach), V(repeating: u))
          let lag = Float(i) * (0.054 + 0.047 * (1 - u))
          return stroke + right * (curve * (0.21 - 0.13 * u + lag)) + up * (curve * (0.115 - lag))
        }
        ribbon(
          path, width: i == 0 ? 0.092 : 0.030, color: i == 0 ? silver : V(0.41, 0.72, 0.59),
          alpha: (i == 0 ? 1 : 0.66) * life)
      }
    }
    for i in 0..<(reduced ? 6 : 15) {
      let u = noise(i, 16)
      let age = t - (0.041 + 0.098 * u)
      guard age >= 0 else { continue }
      let sign: Float = i.isMultiple(of: 2) ? 1 : -1
      let dir =
        forward * 0.49 + right * (sign * (0.7 + 0.45 * noise(i, 5))) + up * (0.28 + noise(i, 12))
      let p =
        point(0.10 * sin(u * 9), 1.02 + 0.17 * sin(.pi * u), u * strokeReach)
        + dir * ((1 - exp(-4 * age)) * 0.43) + wind * age * age - up * (age * age * 1.31)
      // The leaves the cut shakes loose are big enough to read as leaves, and they outlast the cut's light.
      leaf(
        mesh, at: p, direction: dir, span: 0.051 + 0.072 * noise(i, 19),
        turn: u * tau + age * (4.8 + 8.4 * noise(i, 22)),
        color: i.isMultiple(of: 3) ? V(0.60, 0.74, 0.47) : V(0.32, 0.64, 0.50),
        opacity: 1 - SwordMoment.ease(0.22, 0.52, t), seed: u)
    }
  }

  private mutating func canopy(_ mesh: SwordArtBank.SurfaceMesh) {
    let t = moment.afterRelease
    guard t >= -0.15 else { return }
    let reach = SwordMoment.ease(-0.13, 0.36, t)
    let fade = 1 - SwordMoment.ease(0.36, 0.86, t)
    for i in 0..<(reduced ? 13 : 38) {
      let u = noise(i, 25)
      guard u <= reach else { continue }
      let age = max(0, t - u * 0.28)
      let a = Float(i) * 2.39996 - age * (1.7 + 0.4 * noise(i, 35))
      let spread = sin(.pi * u) * (0.25 + 0.63 * noise(i, 12))
      let p =
        point(cos(a) * spread, 1.03 + sin(a) * spread + 0.29 * sin(.pi * u), u * length) + wind
        * age * age * 0.56 - up * age * age * 0.45
      let axis = right * cos(a + 0.64) + up * sin(a + 0.64) + forward * 0.64
      let tint = simd_mix(V(0.27, 0.52, 0.37), V(0.94, 0.77, 0.40), V(repeating: noise(i, 8)))
      leaf(
        mesh, at: p, direction: axis, span: 0.06 + 0.092 * noise(i, 2), turn: a + 0.9 + age * 3.6,
        color: tint, opacity: fade, seed: u)
      if i.isMultiple(of: 3) {
        let ground = V(p.x, moment.origin.y + 0.033, p.z)
        let length = 0.095 + 0.10 * u
        ribbon(
          [ground - right * length, ground + forward * 0.035, ground + right * length],
          width: 0.033, color: V(0.63, 0.68, 0.38), alpha: 0.40 * fade)
      }
    }
    for k in 0..<(reduced ? 1 : 3) {
      let s = Float(k) * 0.061
      let head = min(1, max(0, (t + 0.10 - s) / (strikeTime + 0.10 - s)))
      let tail = max(0, (t - 0.09 - s) * 1.92)
      guard head > tail else { continue }
      let path = (0...22).map { j -> V in
        let u = tail + (head - tail) * Float(j) / 22
        let a = s * tau + u * 3.65
        let mid = sin(.pi * u)
        let edge = point(0.61 * sin(a) * mid, 1.04 + 0.59 * cos(a) * mid, u * strokeReach)
        return simd_mix(bladeTip, edge, V(repeating: SwordMoment.ease(0, 0.22, u)))
      }
      ribbon(
        path, width: k == 0 ? 0.062 : 0.021, color: k == 0 ? V(0.90, 0.87, 0.59) : jade,
        alpha: 0.70 * fade)
    }
    // Sun through the shaken canopy dapples the court along the cut.
    for i in 0..<(reduced ? 7 : 16) {
      let u = 0.30 + 0.80 * noise(i, 61)
      let shown = SwordMoment.ease(u * 0.30 - 0.05, u * 0.30 + 0.10, t) * fade
      guard shown > 0.01 else { continue }
      let sway = sin(7 * t + 3.6 * u + noise(i, 32) * tau) * (reduced ? 0.024 : 0.11)
      let side = (noise(i, 63) - 0.5) * 1.8 + sway
      dapple(
        point(side, 0.03, u * length + 0.32 * sway), radius: 0.19 + 0.25 * noise(i, 65),
        color: V(1, 0.88, 0.55), alpha: 0.85 * shown, seed: Float(i) * 1.37)
    }
  }

  /// A patch of sunlight lying on the court, broken by the shadows of leaves.
  private mutating func dapple(_ center: V, radius: Float, color: V, alpha: Float, seed: Float) {
    guard alpha > 0.01, radius > 0.01 else { return }
    let along = forward * radius * 1.3
    let across = right * radius
    func corner(_ x: Float, _ y: Float) -> SwordVertex {
      SwordVertex(
        position: SIMD4(center + across * x + along * y, 1), normal: SIMD4(0, 1, 0, 10),
        color: SIMD4(color, alpha), detail: SIMD4(x, y, seed, 0))
    }
    let (a, b, c, d) = (corner(-1, -1), corner(1, -1), corner(1, 1), corner(-1, 1))
    vertices.append(contentsOf: [a, b, c, a, c, d])
  }
  /// Keep the last stroke on the authored impact beat even if the
  /// duration of the wind-up changes. Only this stroke reaches the centre.
  static let rainCount = 49
  static let rainFlight: Float = 0.065
  static func rainBirth(_ index: Int) -> Float {
    let form = SwordForm.drivingRain
    let span = Float(form.impactFrame - form.beats.release) / 30
    let progress = Float(index) / Float(rainCount - 1)
    return (span - rainFlight) * (1 - pow(1 - progress, 1.55))
  }

  private mutating func rain() {
    let t = moment.afterRelease
    guard t >= 0 else { return }
    let gather = SwordMoment.ease(-0.16, -0.004, moment.sinceImpact)
    for i in 0..<Self.rainCount {
      let age = t - Self.rainBirth(i)
      let last = i == Self.rainCount - 1
      guard (0...0.26).contains(age), !reduced || i.isMultiple(of: 3) || last else { continue }
      let energy = (1 - age / 0.27) * (last ? 1 : 1 - gather)
      guard energy > 0.006 else { continue }
      let a = noise(i, 1) * tau
      // The scattered shafts converge on the actual steel before the
      // last thrust. Keep the final shaft attached as the hand turns.
      let fan = point(cos(a) * 0.78, 1.42 + noise(i, 3) * 1.26, 0.32 + noise(i, 5) * 0.25)
      let start = last ? bladeTip : simd_mix(fan, bladeTip, V(repeating: gather))
      // The flurry lands across the receiver's whole front, not on one point.
      let end = point(
        last ? 0 : cos(a) * 0.55, last ? 1.0 : 0.72 + noise(i, 6) * 0.62,
        strokeReach)
      let reach = min(1, age / (last ? Self.rainFlight : 0.12))
      let tail = last ? SwordMoment.ease(0, 0.20, moment.sinceImpact)
        : max(0, reach - (0.28 + 0.18 * noise(i, 23)))
      let path = (0...7).map { j in
        let u = tail + (reach - tail) * Float(j) / 7
        let spread = last ? 0 : sin(.pi * u) * (1 - gather)
        let drift = right * (0.22 * cos(a)) + wind * (age * age * 0.24)
        return simd_mix(start, end, V(repeating: u)) + drift * spread
      }
      if !last, let tip = path.last {
        spark(
          tip, along: end - start, size: 0.047 + 0.028 * noise(i, 23), color: silver,
          alpha: energy)
      }
      ribbon(
        path, width: last ? 0.083 : 0.030, color: last ? silver : V(0.49, 0.76, 0.96),
        alpha: energy)
    }
  }
}

extension SIMD4 where Scalar == Float {
  fileprivate var xyz: SIMD3<Float> { SIMD3(x, y, z) }
}
