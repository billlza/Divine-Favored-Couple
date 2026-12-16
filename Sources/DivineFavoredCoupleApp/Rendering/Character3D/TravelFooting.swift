import GameKernel
import simd

/// Project the actual soles into each interpolated pose before the body
/// rolls into a turn. The swinging foot can approach the ground toe first.
struct TravelFooting {
    struct Shoe: Sendable {
        let bone: Int
        let points: [SIMD4<Float>]
        let centre: SIMD4<Float>

        init(bone: Int, vertices: [SIMD3<Float>], inverseBind: simd_float4x4) throws {
            guard (3...512).contains(vertices.count) else { throw CharacterNativePackage.PackageError.invalid("sole samples") }
            let low = vertices.reduce(SIMD3<Float>(repeating: .infinity), simd_min)
            let high = vertices.reduce(SIMD3<Float>(repeating: -.infinity), simd_max)
            guard (0.05...0.15).contains(high.x - low.x), (0.15...0.32).contains(high.z - low.z) else {
                throw CharacterNativePackage.PackageError.invalid("sole scale")
            }
            self.bone = bone
            points = vertices.map { inverseBind * SIMD4($0, 1) }
            centre = inverseBind * SIMD4((low + high) * 0.5, 1)
        }

        func contact(in world: [simd_float4x4]) -> SIMD3<Float> {
            let transform = world[bone]
            let vertical = transform.transpose.columns.1
            let bottom = points.reduce(Float.infinity) { min($0, simd_dot(vertical, $1)) }
            let p = transform * centre
            return SIMD3(p.x, bottom, p.z)
        }
    }

    struct Pair: Sendable {
        let left: Shoe
        let right: Shoe
    }

    let left: SIMD3<Float>
    let right: SIMD3<Float>
    let lean: Float

    /// Same two-millimetre clearance as the Blender binding.
    static let clearance: Float = 0.002
    private var lowest: Float { min(left.y, right.y) }

    /// The matching Metal layout lives at the end of CharacterUniforms.
    struct Fit: Sendable {
        var correction: SIMD4<Float> = .zero
        var slope: SIMD4<Float> = .zero
    }

    /// Both shadows lie on the actual street surface. An airborne foot loses
    /// its shadow gradually as it moves away from the ground.
    struct Shadows {
        var left: SIMD4<Float> = .zero
        var right: SIMD4<Float> = .zero
        var forward: SIMD4<Float> = .zero
        var drape: SIMD4<Float> = .zero
    }

    func fit(_ grade: CangyunWalkRoute.Grade, model: simd_float4x4) -> Fit {
        // Metal adds the grade and clearance after the model transform.
        let lift = Self.clearance - lowest * simd_length(model.columns.1)
        return Fit(correction: SIMD4(cos(lean), sin(lean), lift, 1),
                   slope: SIMD4(grade.offset, grade.before, grade.after, 0))
    }

    func shadows(model: simd_float4x4, grade: CangyunWalkRoute.Grade, strength: Float) -> Shadows {
        let forward = -simd_normalize(model.columns.2)
        let scale = simd_length(model.columns.1)
        func footprint(_ sole: SIMD3<Float>) -> SIMD4<Float> {
            let point = model * SIMD4(sole.x, 0, sole.z, 1)
            let surface = point.y + grade.rise(by: model.columns.3.z - point.z)
            let height = (sole.y - lowest) * scale
            return SIMD4(point.x, surface, point.z, strength * exp(-height * 51))
        }
        let base = model.columns.3
        return Shadows(left: footprint(left), right: footprint(right), forward: forward,
                       drape: SIMD4(base.x, base.y, base.z, strength))
    }
}
