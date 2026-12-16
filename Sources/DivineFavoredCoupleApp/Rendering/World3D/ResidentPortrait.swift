import simd

private func ease(_ value: Float) -> Float {
    let x = min(1, max(0, value))
    return x * x * (3 - 2 * x)
}

extension CangyunRuntimeScene {
    /// All the face, hair and hat batches of one resident share a world-space neck and rest yaw.
    struct Glance: Hashable {
        let neck: SIMD3<Float>
        let restYaw: Float

        init(_ components: [Float]) throws {
            guard components.count == 4, components.allSatisfy(\.isFinite), abs(components[3]) <= .pi else {
                throw LoadError.invalidAsset
            }
            neck = SIMD3(components[0], components[1], components[2])
            restYaw = components[3]
        }

        /// Follow the traveller, independently of the orbit camera. Fade before the
        /// target passes behind the resident so the angle cannot flip at the seam.
        func turn(towards traveller: SIMD3<Float>?, time: Float) -> Float {
            guard time > 0, let traveller else { return 0 }
            let offset = SIMD2(traveller.x - neck.x, traveller.z - neck.z)
            let distance = simd_length(offset)
            guard distance > 0, distance < 9 else { return 0 }
            let forward = SIMD2(sin(restYaw), cos(restYaw))
            let along = simd_dot(forward, offset) / distance
            guard along > 0 else { return 0 }
            let across = simd_dot(SIMD2(forward.y, -forward.x), offset) / distance
            let interest = ease((9 - distance) / 5) * ease(along / 0.45) * ease(time / 0.35)
            let limit: Float = 0.23
            return limit * tanh(atan2(across, along) / limit) * interest
        }
    }

    /// The common hinge passes through both eye centres. Each vertex travels
    /// its own arc, authored against the open eye and the closed shape key.
    struct Blink {
        let pivot: SIMD3<Float>
        let first: Float
        let interval: Float

        init(_ components: [Float], glance: Glance?) throws {
            guard let glance, components.count == 5, components.allSatisfy(\.isFinite) else {
                throw LoadError.invalidAsset
            }
            pivot = SIMD3(components[0], components[1], components[2])
            first = components[3]
            interval = components[4]
            // Both eyes must be above the flexible section of the neck.
            guard pivot.y - glance.neck.y > 0.06, simd_distance(pivot, glance.neck) < 0.28,
                  (0.3...10).contains(first), (1...15).contains(interval), first < interval else {
                throw LoadError.invalidAsset
            }
        }

        func closure(time: Float) -> Float {
            guard time.isFinite, time >= first else { return 0 }
            let phase = (time - first).truncatingRemainder(dividingBy: interval)
            // Fast descent, short contact, slower recovery. Reduced motion uses time zero.
            return ease(phase / 0.085) * (1 - ease((phase - 0.120) / 0.148))
        }
    }
}
