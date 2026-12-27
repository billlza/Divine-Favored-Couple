import simd

/// The descending pillar is independent of the sword ray. Two semicylinders
/// meet along a vertical seam until the cast breaks the eye. Their curvature
/// and separation are measured in the receiver's frame, even during hit-stop.
struct StormColumn {
  private typealias Point = SIMD3<Float>
  private let drop: Float
  private let split: Float
  private let energy: Float
  private let segments: Int
  private let rings: Int

  init(age: Float, reduced: Bool) {
    drop = SwordMoment.ease(-0.51, -0.035, age)
    split = SwordMoment.ease(0, 0.38, age)
    energy = drop * (1 - split) * (reduced ? 0.25 : 0.61)
    segments = reduced ? 6 : 12
    rings = reduced ? 8 : 14
  }

  func append(
    to vertices: inout [SwordVertex], eye: SIMD3<Float>, right: SIMD3<Float>, forward: SIMD3<Float>
  ) {
    guard energy > 0.005 else { return }
    for sign: Float in [-1, 1] {
      func vertex(_ row: Int, _ index: Int) -> SwordVertex {
        let u = Float(index) / Float(segments)
        let v = drop * Float(row) / Float(rings)
        let throat = 0.13 + 0.87 * SwordMoment.ease(0, 0.18, v)
        let radius = throat * (0.26 + 0.10 * pow(1 - v, 3) + 0.073 * sin(9 * v))
        let gap = split * (0.86 - 0.36 * v)
        let normal = right * (sign * sin(.pi * u)) + forward * cos(.pi * u)
        let center = eye - Point(0, v * 2.87, 0) + right * (sign * gap)
        return SwordVertex(
          position: SIMD4(center + normal * radius, 1), normal: SIMD4(normal, 11),
          color: SIMD4(0.49, 0.29, 0.84, energy), detail: SIMD4(u, v, sign, split))
      }
      // Reuse both rows along the strip without retaining per-frame meshes.
      var previous = (0...segments).map { vertex(0, $0) }
      for row in 1...rings {
        var a = previous[0], b = vertex(row, 0)
        previous[0] = b
        for k in 1...segments {
          let c = previous[k], d = vertex(row, k)
          if sign > 0 {
            vertices.append(contentsOf: [a, b, c, c, b, d])
          } else {
            vertices.append(contentsOf: [a, c, b, c, d, b])
          }
          previous[k] = d
          a = c
          b = d
        }
      }
    }
  }
}
