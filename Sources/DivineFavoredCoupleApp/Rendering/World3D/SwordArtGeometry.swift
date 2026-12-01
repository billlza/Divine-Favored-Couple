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

  private func strokePoint(
    _ p: V, _ color: V, _ alpha: Float, _ u: Float, _ v: Float, _ seed: Float
  ) -> SwordVertex {
    SwordVertex(
      position: SIMD4(p, 1), normal: SIMD4(0, 0, 0, 3), color: SIMD4(color, alpha),
      detail: SIMD4(u, v, seed, 0))
  }

  private mutating func ribbon(_ path: [V], width: Float, color: V, alpha: Float) {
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
        strokePoint(p - crossAxis * w, color, alpha, u, -1, seed),
        strokePoint(p + crossAxis * w, color, alpha, u, 1, seed)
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

  /// Dust rolls along the floor after a grounded hit. A missed stroke keeps only its moving trail.
  private mutating func impactWake() {
    let age = moment.afterImpact
    guard moment.connected, age >= 0, age < 0.66 else { return }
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
      let place =
        moment.target + outward * (0.11 + late * (1.25 + noise(i, 12))) + wind * late * late
        + up * (0.045 + 0.18 * sin(.pi * min(1, late / 0.64)))
      puff(
        place, radius: 0.08 + late * (0.30 + 0.18 * noise(i, 19)), color: hue,
        alpha: 0.51 * exp(-4.2 * late), seed: Float(i) + moment.seconds)
      if !reduced {
        let velocity = outward * (0.95 + noise(i, 52) * 1.5) + up * (1.34 + noise(i, 72) * 1.1)
        let shard = moment.target + velocity * late + up * (0.055 - 4.8 * late * late)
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

  private mutating func ring(
    center: V, radius: Float, height: Float, width: Float, color: V, alpha: Float
  ) {
    guard radius > 0.02 else { return }
    let path = (0...48).map { i -> V in
      let a = tau * Float(i) / 48
      return center + V(cos(a) * radius, height, sin(a) * radius)
    }
    ribbon(path, width: width, color: color, alpha: alpha)
  }

  mutating func build(
    action: SwordArtBank.Action, bank: SwordArtBank, model: simd_float4x4, liveHeel: V? = nil,
    liveTip: V? = nil
  ) {
    let p = moment.progress
    let current = action.edge(at: p)
    let heel = liveHeel ?? (model * SIMD4(current.0, 1)).xyz
    bladeTip = liveTip ?? (model * SIMD4(current.1, 1)).xyz
    let visibility = (1 - moment.bodyDissolve) * sin(.pi * p)
    ribbon(
      [heel, simd_mix(heel, bladeTip, V(repeating: 0.42)), bladeTip], width: 0.011,
      color: moment.form == .daoOne ? gold : silver, alpha: 0.83 * visibility)
    if p > 0.04 && p < 0.92 && moment.bodyDissolve < 0.90 {
      // A swept surface between consecutive baked blade edges, attached to the moving steel.
      var previous: (V, V)?
      for i in 0...11 {
        let t = max(0, p - Float(11 - i) * 0.0046)
        let (a, b) = action.edge(at: t)
        let h = (model * SIMD4(a, 1)).xyz
        let tip = (model * SIMD4(b, 1)).xyz
        if let (oh, ot) = previous {
          let fade = Float(i) / 11 * 0.43 * (reduced ? 0.65 : 1)
          let paint = moment.form == .daoOne ? gold : (moment.form == .overCangzhou ? indigo : jade)
          vertices.append(contentsOf: [
            vertex(oh, paint, 0), vertex(ot, paint, fade * 0.62), vertex(h, paint, 0),
            vertex(h, paint, 0), vertex(ot, paint, fade * 0.62), vertex(tip, silver, fade),
          ])
        }
        previous = (h, tip)
      }
    }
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
    impactWake()
    if moment.connected && moment.afterImpact >= 0 && moment.form != .daoOne
      && moment.form != .cloudWithoutForm
    {
      let t = moment.afterImpact
      let life = max(0, 1 - t / 0.48)
      let hit = moment.target + up * 1.05
      for i in 0..<(reduced ? 9 : 28) {
        let a = noise(i, 6) * tau
        let direction = right * cos(a) + up * (0.3 + noise(i, 9)) + forward * sin(a) * 0.55
        spark(
          hit + direction * t * (1.3 + noise(i, 13) * 2.2) - up * t * t * 2, along: direction,
          size: 0.09 * life, color: silver, alpha: life)
      }
    }
  }

  private mutating func waves(_ mesh: SwordArtBank.SurfaceMesh) {
    let t = moment.afterRelease
    guard t > -0.25 else { return }
    if t < 0 {
      let windup = 1 + t / 0.25
      for i in 0..<(reduced ? 4 : 10) {
        let a = noise(i, 14) * tau + windup * 0.7
        let p =
          bladeTip + (right * cos(a) + forward * sin(a)) * (0.42 * (1 - windup) + 0.07) + up
          * (noise(i, 21) - 0.5) * 0.24
        spark(p, along: bladeTip - p, size: 0.048, color: silver, alpha: windup * 0.75)
      }
      return
    }
    let front = min(1, max(0.002, (t + 0.012) / 0.32))
    let life = max(0, 1 - t / 1.02)
    for side: Float in [-1, 1] {
      let points = mesh.vertices.map { v -> SwordVertex in
        let u = front * v[6]
        let q = v[7]
        let energetic = 0.22 + 0.76 * max(0, sin(.pi * u)) + 0.30 * u
        let swelling = energetic * (0.72 + 0.28 * cos(6 * u - t * 4 + side * 0.43))
        let perturb = 0.065 * sin(18 * u - t * 8 + q * 2) + 0.028 * sin(39 * u + t * 6)
        let foot = point(
          side * (0.10 + 0.26 * u + v[0] * swelling), 0.044 + v[1] * swelling + perturb * q,
          u * length)
        let pos = simd_mix(bladeTip, foot, V(repeating: SwordMoment.ease(0, 0.20, u)))
        let tail = 1 - SwordMoment.ease(0.83, 1, v[6])
        return SwordVertex(
          position: SIMD4(pos, 1), normal: SIMD4(0, 1, 0, 4),
          color: SIMD4(0.11, 0.55, 0.58, life * (0.38 + 0.45 * q) * (0.42 + 0.58 * tail)),
          detail: SIMD4(u, q, side, t))
      }
      vertices.append(contentsOf: mesh.indices.map { points[Int($0)] })
      // Interrupted crest caps and beads travel with the leading lip.
      for j in 0..<(reduced ? 9 : 27) {
        let u = (Float(j) + 0.35) / 27
        guard u < front else { continue }
        let age = t - u * 0.32
        let crest = sin(.pi * u) * 0.69 + 0.22
        let p = point(
          side * (0.13 + 0.28 * u + 0.88 * crest), 0.05 + crest * (0.83 + 0.15 * sin(13 * u)),
          length * u)
        let motion =
          right * side * (0.4 + noise(j, 29)) + up * (1.4 + noise(j, 12) * 1.8) + forward * 0.48
        let droplet = p + motion * age + wind * age * age - up * 3.6 * age * age
        if droplet.y > moment.origin.y + 0.05 {
          spark(
            droplet, along: motion - up * 7.2 * age, size: 0.032 + 0.047 * noise(j, 6),
            color: silver, alpha: 0.85 * life)
        }
        if j.isMultiple(of: 3), age < 0.38 {
          puff(
            p + up * 0.05 + wind * age, radius: 0.085 + age * 0.25, color: V(0.74, 0.91, 0.88),
            alpha: 0.51 * life, seed: u * 11 + t)
        }
      }
    }
    let core = (0...22).map { j -> V in
      let u = Float(j) / 22 * front
      let p = point(0.05 * sin(13 * u - t * 6), 0.87 + 0.15 * sin(.pi * u), length * u)
      return simd_mix(bladeTip, p, V(repeating: SwordMoment.ease(0, 0.19, u)))
    }
    ribbon(core, width: 0.080 * life, color: V(0.74, 1, 0.89), alpha: 0.95 * life)
  }

  private mutating func cangzhou() {
    let t = moment.afterRelease
    guard t > -0.24 else { return }
    let life = 1 - SwordMoment.ease(0.45, 1.00, t)
    let amount = reduced ? 3 : 5
    for k in 0..<amount {
      let delay = Float(k) * 0.053
      let run = (t + 0.15 - delay) / 0.52
      guard run > 0, run < 1.67 else { continue }
      let head = min(1, run)
      let tail = max(0, run - 0.54)
      guard tail < head else { continue }
      let rank = Float(k) - Float(amount - 1) / 2
      var edge: [V] = []
      var back: [V] = []
      for j in 0...26 {
        let f = Float(j) / 26
        let u = tail + (head - tail) * f
        let bow = sin(.pi * u)
        let twist = rank * 0.37 * bow + sin(6.4 * u + rank * 0.58) * 0.12
        let apex = point(twist, 0.88 + bow * (1.23 + 0.15 * rank) + 0.065 * u * rank, u * length)
        let p = simd_mix(bladeTip, apex, V(repeating: SwordMoment.ease(0, 0.19, u)))
        edge.append(p)
        back.append(
          p - up * (0.10 + 0.065 * cos(u * 7 + rank)) * sin(.pi * f) + right * 0.045 * rank
            * sin(.pi * f))
      }
      let dominant = k == amount / 2
      ribbon(
        back, width: dominant ? 0.104 : 0.046, color: V(0.19, 0.36, 0.65),
        alpha: life * (dominant ? 0.74 : 0.43))
      ribbon(
        edge, width: dominant ? 0.083 : 0.041,
        color: dominant ? V(0.78, 0.96, 1) : V(0.40, 0.67, 0.83), alpha: life * 0.97)
      if let p = edge.last, run < 1 {
        let axis = edge[edge.count - 1] - edge[edge.count - 2]
        spark(p, along: axis, size: dominant ? 0.13 : 0.066, color: silver, alpha: life)
      }
    }
    // A shallow ripple marks the wake only after the descending edge touches the court.
    if moment.connected, moment.afterImpact >= 0 {
      let time = moment.afterImpact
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
    let travel = SwordMoment.ease(0.26, 0.73, u)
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
      let radius = 0.18 + 0.31 * rise + 0.19 * u
      let p =
        base + right * (cos(spin) * radius) + forward * (sin(spin) * radius) + up
        * (0.14 + 1.43 * rise + u * 0.18) + wind * (u * u * 0.47)
      let tint = simd_mix(V(0.29, 0.42, 0.48), V(0.80, 0.85, 0.84), V(repeating: rise))
      puff(
        p, radius: 0.31 + 0.30 * noise(i, 17), color: tint, alpha: life * 0.68,
        seed: Float(i) * 0.731 + moment.seconds * 0.70)
    }
    let connecting = sin(.pi * travel)
    if connecting > 0.05 {
      for j in 0..<(reduced ? 4 : 10) {
        let q = Float(j) / 9
        let p =
          simd_mix(moment.origin, moment.target, V(repeating: q)) + up
          * (0.22 + 0.64 * sin(.pi * q))
          + forward * (0.15 * sin(q * 6 + u * 3)) + wind * (0.20 * q)
        puff(
          p, radius: 0.12 + 0.18 * sin(.pi * q), color: V(0.61, 0.74, 0.78),
          alpha: 0.48 * connecting, seed: Float(j) + u * 2)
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

  private mutating func whiteStag(_ mesh: SwordArtBank.Stag) {
    let t = moment.afterRelease
    let impact = Float(moment.form.impactFrame - moment.form.beats.release) / 30
    let u = min(1, max(0, t / impact))
    let hoof = SwordMoment.ease(0.18, impact, t)
    let alpha =
      SwordMoment.ease(-0.30, 0.03, t) * (1 - SwordMoment.ease(impact + 0.08, impact + 0.55, t))
    guard alpha > 0.01 else { return }
    let distance = length * (0.22 + 0.78 * u) - 0.62
    let height = 1.02 + 0.91 * (1 - u) + 0.35 * sin(.pi * u)
    let center = point(0, height, distance)
    let scale: Float = 0.85 + 0.22 * hoof
    let pitch: Float = 0.24 - 0.46 * u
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
    // The apparition has a closed surface. Draw the visible skin once so its far side does not accumulate opacity.
    let start = vertices.count
    for i in stride(from: 0, to: mesh.indices.count, by: 3) {
      let a = ghost[Int(mesh.indices[i])]
      let b = ghost[Int(mesh.indices[i + 1])]
      let c = ghost[Int(mesh.indices[i + 2])]
      let normal = a.normal.xyz + b.normal.xyz + c.normal.xyz
      if simd_dot(normal, eye - a.position.xyz) > 0 { vertices.append(contentsOf: [a, b, c]) }
    }
    spiritSurface = start..<vertices.count
    let pale = V(0.87, 0.98, 0.96)
    for j in 0..<(reduced ? 2 : 5) {
      let side = (Float(j) - 2) * 0.11
      let path = (0...18).map { i -> V in
        let s = Float(i) / 18
        let tail = (1 - s) * 1.74 + 0.14
        let height = 0.8 + (1 - s) * (1 - s) * 0.52
        return center - forward * tail + right * (side + 0.05 * sin(s * tau)) + up * height
      }
      ribbon(path, width: 0.036, color: pale, alpha: alpha * 0.59)
    }
    if moment.connected, moment.afterImpact >= 0 {
      let a = moment.afterImpact
      for i in 0..<(reduced ? 6 : 19) {
        let theta = tau * Float(i) / 19
        let dir = right * cos(theta) + up * sin(theta)
        let spot = moment.target + up * 0.94 + dir * (0.20 + a * (1.35 + noise(i, 2)))
        spark(spot, along: dir, size: 0.19 * max(0, 1 - 2 * a), color: pale, alpha: alpha)
      }
    }
  }

  private mutating func dawn(_ mesh: SwordArtBank.SurfaceMesh) {
    let t = moment.seconds
    let age = moment.afterImpact
    let after = max(0, age)
    let apex = moment.target + up * 3.02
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
      let p =
        apex + tangent * cos(a) * r + lift * sin(a) * r * 0.77 - axis * 0.22 + wind * 0.12
        * sin(a + t)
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
    // Persistent curves are rooted in the storm; the build-up feeds one restrained blade ray.
    if age < 0.11 {
      let boltLife = (1 - SwordMoment.ease(-0.01, 0.11, age)) * charge
      for k in 0..<(reduced ? 2 : 4) {
        let phase = Float(k) * 1.83
        let amount = SwordMoment.ease(0.33 + Float(k) * 0.12, 1.28, t)
        guard amount > 0.015 else { continue }
        var bolt: [V] = []
        var branch: [V] = []
        for j in 0...23 {
          let f = Float(j) / 23 * amount
          let wiggle = sin(.pi * f)
          let rough = (noise(j, k + 21) - 0.5) * 0.29 + sin(10 * f + phase + t * 1.2) * 0.15
          let p =
            apex - up * (2.25 * f) + right * (rough * wiggle + cos(phase) * 0.51 * (1 - f))
            + forward * (sin(phase + f * 6) * 0.27 * wiggle)
          bolt.append(p)
          if j >= 11 && j <= 19 {
            let split = Float(j - 11) / 8
            branch.append(
              p + right * (split * split * (k.isMultiple(of: 2) ? 0.39 : -0.40)) + up
                * (split * 0.28))
          }
        }
        ribbon(
          bolt, width: k == 0 ? 0.067 : 0.035,
          color: k == 0 ? V(0.85, 0.75, 0.99) : V(0.49, 0.46, 0.80), alpha: boltLife)
        if !reduced {
          ribbon(branch, width: 0.020, color: V(0.85, 0.70, 0.91), alpha: boltLife * 0.72)
        }
      }
    }
    if t >= moment.release {
      let reach = SwordMoment.ease(moment.release, Float(moment.form.impactFrame) / 30, t)
      let direction = apex - bladeTip
      let distance = max(0.10, simd_length(direction))
      let extend = 1 + 0.55 / distance * SwordMoment.ease(0, 0.12, after)
      let path = (0...16).map { bladeTip + direction * (Float($0) / 16 * reach * extend) }
      ribbon(
        path, width: 0.042, color: V(1, 0.96, 0.80), alpha: 1 - SwordMoment.ease(0.17, 0.65, after))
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
    }
  }

  private mutating func bough(_ mesh: SwordArtBank.SurfaceMesh) {
    let t = moment.afterRelease
    guard t >= -0.11 else { return }
    let sweep = SwordMoment.ease(0, 0.105, t)
    let life = 1 - SwordMoment.ease(0.13, 0.43, t)
    let start = bladeTip
    if t >= 0 {
      for i in 0..<(reduced ? 1 : 3) {
        let tail = min(sweep, max(0, (t - 0.045 - Float(i) * 0.012) * 5.7))
        let path = (0...20).map { j -> V in
          let u = tail + (sweep - tail) * Float(j) / 20
          let curve = sin(.pi * u)
          return simd_mix(start, point(0, 1.03, length), V(repeating: u))
            + right * (curve * (0.38 - 0.21 * u + Float(i) * 0.035)) + up
            * (curve * (0.23 + Float(i) * 0.022))
        }
        ribbon(
          path, width: i == 0 ? 0.092 : 0.030, color: i == 0 ? silver : V(0.41, 0.72, 0.59),
          alpha: (i == 0 ? 1 : 0.66) * life)
      }
    }
    for i in 0..<(reduced ? 6 : 15) {
      let u = noise(i, 16)
      let age = t - 0.084 * u
      guard age >= 0 else { continue }
      let sign: Float = i.isMultiple(of: 2) ? 1 : -1
      let dir =
        forward * 0.49 + right * (sign * (0.7 + 0.45 * noise(i, 5))) + up * (0.28 + noise(i, 12))
      let p =
        point(0.10 * sin(u * 9), 1.02 + 0.22 * sin(.pi * u), u * length) + dir * (age * 0.87) + wind
        * age * age - up * (age * age * 0.58)
      leaf(
        mesh, at: p, direction: dir, span: 0.042 + 0.045 * noise(i, 19), turn: u * tau + age * 6,
        color: i.isMultiple(of: 3) ? V(0.60, 0.74, 0.47) : V(0.32, 0.64, 0.50), opacity: life,
        seed: u)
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
      let head = min(1, max(0, (t + 0.10 - s) * 2.42))
      let tail = max(0, (t - 0.09 - s) * 1.92)
      guard head > tail else { continue }
      let path = (0...22).map { j -> V in
        let u = tail + (head - tail) * Float(j) / 22
        let a = s * tau + u * 3.65
        return point(0.48 * sin(a) * sin(.pi * u), 1.04 + 0.51 * cos(a) * sin(.pi * u), u * length)
      }
      ribbon(
        path, width: k == 0 ? 0.062 : 0.021, color: k == 0 ? V(0.90, 0.87, 0.59) : jade,
        alpha: 0.70 * fade)
    }
  }
  private mutating func rain() {
    let t = moment.afterRelease
    guard t >= 0 else { return }
    for i in 0..<49 {
      // The repeated lights accelerate into one last clear streak.
      let n = Float(i) / 48
      let birth = 0.77 * (1 - pow(1 - n, 1.55))
      let age = t - birth
      guard (0...0.26).contains(age), !reduced || i.isMultiple(of: 3) || i == 48 else { continue }
      let a = noise(i, 1) * tau
      let last = i == 48
      let start = point(
        last ? 0 : cos(a) * 0.78, last ? 2.55 : 1.42 + noise(i, 3) * 1.26, 0.32 + noise(i, 5) * 0.25
      )
      let end = point(last ? 0 : cos(a) * 0.20, last ? 1.0 : 0.9 + noise(i, 6) * 0.28, length)
      let reach = min(1, age / (last ? 0.065 : 0.12))
      let tail = max(0, reach - (last ? 0.77 : 0.28 + 0.18 * noise(i, 23)))
      let path = (0...7).map { j in
        let u = tail + (reach - tail) * Float(j) / 7
        return simd_mix(start, end, V(repeating: u)) + right
          * (sin(.pi * u) * (last ? 0 : 0.22 * cos(a))) + wind * (age * age * 0.24)
      }
      if !last, let tip = path.last {
        spark(
          tip, along: end - start, size: 0.047 + 0.028 * noise(i, 23), color: silver,
          alpha: 1 - age / 0.27)
      }
      ribbon(
        path, width: last ? 0.100 : 0.037, color: last ? silver : V(0.49, 0.76, 0.96),
        alpha: 1 - age / 0.27)
    }
  }
}

extension SIMD4 where Scalar == Float {
  fileprivate var xyz: SIMD3<Float> { SIMD3(x, y, z) }
}
