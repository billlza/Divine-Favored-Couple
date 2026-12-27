import GameKernel
import simd

/// A cast with no equipped item still uses the authored demonstration sword.
enum SwordMount: Int, CaseIterable {
  case suxian, iron, blackScale

  init(loadout: GearState?) {
    switch loadout?.wearing(.weapon)?.pattern {
    case .ironSword: self = .iron
    case .blackScale: self = .blackScale
    default: self = .suxian
    }
  }
}

/// Built once when the court loads. The palm, guard, blade root and tip come from the Blender bank.
/// The two alternate profiles share the original hand attachment and the existing swept edge tracks.
struct SwordSteel {
  private(set) var vertices: [SwordVertex] = []
  private(set) var ranges: [Range<Int>] = []

  init(_ bank: SwordArtBank) throws {
    let original = bank.blade.map { v in
      SwordVertex(position: SIMD4(v[0], v[1], v[2], 1), normal: SIMD4(v[3], v[4], v[5], 1),
                  color: SIMD4(v[6], v[7], v[8], 1))
    }
    let heel = Point(bank.heel[0], bank.heel[1], bank.heel[2])
    let tip = Point(bank.tip[0], bank.tip[1], bank.tip[2])
    let length = simd_distance(tip, heel)
    guard (0.85...0.90).contains(length) else { throw invalidBlade }
    let axis = (tip - heel) / length
    let side = simd_cross(Point(0, 1, 0), axis)
    guard simd_length_squared(side) > 0.01 else { throw invalidBlade }
    let across = simd_normalize(side)
    let face = simd_cross(axis, across)
    let hilt = try Self.grip(original, tip: tip, heel: heel, axis: axis)

    for mount in SwordMount.allCases {
      let start = vertices.count
      switch mount {
      case .suxian: vertices += original
      case .iron, .blackScale:
        let scaled = mount == .blackScale
        for vertex in hilt {
          var v = vertex
          // Only the silk in the authored palette is red. The plain iron sword wears no tassel.
          if v.color.x > 3 * v.color.y {
            if !scaled { continue }
            v.color = SIMD4(0.08, 0.33, 0.34, 1) * v.color.x
            v.color.w = 1
          } else {
            let tint: Point = scaled ? Point(0.29, 0.19, 0.092) : Point(0.22, 0.16, 0.126)
            v.color = SIMD4(tint * v.color.y, 1)
          }
          vertices.append(v)
        }
        let profile = Self.forged(scaled: scaled)
        for vertex in profile {
          let p = vertex.position
          let point = heel + across * p.x + face * p.y + axis * (length * p.z)
          vertices.append(SwordVertex(position: SIMD4(point, 1), normal: .zero, color: SIMD4(vertex.color, 1)))
        }
        let first = vertices.count - profile.count
        for i in stride(from: first, to: vertices.count, by: 3) {
          let a = vertices[i].point, b = vertices[i+1].point, c = vertices[i+2].point
          let normal = simd_normalize(simd_cross(b-a, c-a))
          guard normal.x.isFinite, normal.y.isFinite, normal.z.isFinite else { throw invalidBlade }
          for j in i...i+2 { vertices[j].normal = SIMD4(normal, 1) }
        }
      }
      guard (vertices.count - start).isMultiple(of: 3) else { throw invalidBlade }
      ranges.append(start..<vertices.count)
    }
  }

  private typealias Point = SIMD3<Float>
  private var invalidBlade: CharacterNativePackage.PackageError { .invalid("剑身与手柄接合") }

  /// A few hilt and heel vertices coincide, but no complete edge does. Walk shared
  /// edges from the tip so the artist can reorder triangles without losing the grip.
  private static func grip(_ source: [SwordVertex], tip: Point, heel: Point, axis: Point) throws -> [SwordVertex] {
    typealias Edge = Set<Point>
    func edges(_ i: Int) -> [Edge] {
      let a = source[i].point, b = source[i+1].point, c = source[i+2].point
      return [[a, b], [b, c], [c, a]]
    }
    var incident: [Edge: [Int]] = [:]
    for i in stride(from: 0, to: source.count, by: 3) {
      for edge in edges(i) { incident[edge, default: []].append(i) }
    }
    guard let nearest = source.indices.min(by: {
      simd_distance_squared(source[$0].point, tip) < simd_distance_squared(source[$1].point, tip)
    }), simd_distance(source[nearest].point, tip) < 0.004 else {
      throw CharacterNativePackage.PackageError.invalid("剑尖")
    }
    var stack = [nearest - nearest % 3], blade = Set<Int>()
    while let i = stack.popLast() {
      guard blade.insert(i).inserted else { continue }
      for edge in edges(i) {
        guard let adjacent = incident[edge], adjacent.count == 2 else {
          throw CharacterNativePackage.PackageError.invalid("剑身边界")
        }
        stack += adjacent
      }
    }
    let hilt = source.indices.compactMap { i -> SwordVertex? in
      blade.contains(i - i % 3) ? nil : source[i]
    }
    guard !hilt.isEmpty, hilt.allSatisfy({ simd_dot($0.point - heel, axis) < 0.05 }) else {
      throw CharacterNativePackage.PackageError.invalid("剑格")
    }
    return hilt
  }

  /// Distance down the blade in fractions of its length. Width and thickness are in metres.
  /// Black Scale has broad shoulders and overlapping chevrons rising along its spine.
  private static func forged(scaled: Bool) -> [(position: Point, color: Point)] {
    let edge = scaled ? Point(0.57, 0.72, 0.78) : Point(0.68, 0.68, 0.64)
    let body = scaled ? Point(0.023, 0.043, 0.055) : Point(0.37, 0.35, 0.31)
    let inlay = Point(0.19, 0.27, 0.28)
    var result: [(Point, Point)] = []
    func ring(_ z: Float, _ width: Float, rise: Float = 0) -> [Point] {
      let h = width * (scaled ? 0.19 : 0.24), shoulder = width * (scaled ? 0.78 : 0.58)
      return [
        Point(width, 0, z), Point(shoulder, 0.7*h, z), Point(0, h, z + rise),
        Point(-shoulder, 0.7*h, z), Point(-width, 0, z), Point(-shoulder, -0.7*h, z),
        Point(0, -h, z + rise), Point(shoulder, -0.7*h, z)
      ]
    }
    var last = ring(0, scaled ? 0.028 : 0.023)
    for i in last.indices {
      result += [(.zero, body), (last[(i+1)%8], body), (last[i], body)]
    }
    func extend(_ next: [Point], accent: Bool = false) {
      for i in last.indices {
        let j = (i+1)%8
        let color = (i%4 == 0 || i%4 == 3) ? edge : (accent ? inlay : body)
        result += [(last[i], color), (last[j], color), (next[j], color),
                   (last[i], color), (next[j], color), (next[i], color)]
      }
      last = next
    }
    if scaled {
      for i in 0..<15 {
        let z = 0.052 + Float(i) * 0.052
        let width = 0.046 - 0.018*z
        extend(ring(z, width, rise: 0.022))
        extend(ring(z+0.005, width, rise: 0.022), accent: true)
      }
      extend(ring(0.88, 0.022))
    } else {
      extend(ring(0.075, 0.021))
      extend(ring(0.92, 0.015))
    }
    for i in last.indices {
      let color = i%4 == 0 || i%4 == 3 ? edge : body
      result += [(last[i], color), (last[(i+1)%8], color), (Point(0, 0, 1), color)]
    }
    return result
  }
}

private extension SwordVertex {
  var point: SIMD3<Float> { SIMD3(position.x, position.y, position.z) }
}
