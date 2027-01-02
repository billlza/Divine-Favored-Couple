import simd

extension ChapterDrape {
    /// Matches ChapterCloth in the vertex shader. Shape retains the neck and
    /// skirt parameters. Keep the lining, piping, cover and seam together.
    struct Draw: Equatable {
        var shape = SIMD4<Float>.zero
        var wrist = SIMD4<Float>.zero
        var grain = SIMD4<Float>.zero
        var fall = SIMD4<Float>.zero
    }

    static let rightSleeve: Set<String> = [
        "Turned seam sleeve_R_0", "Tailored sleeve_R_0", "Tailored sleeve_R_1", "Rolled edge sleeve_R_0"
    ]

    static let leftSleeve: Set<String> = [
        "Turned seam sleeve_L_0", "Tailored sleeve_L_0", "Tailored sleeve_L_1", "Rolled edge sleeve_L_0"
    ]

    /// Coordinates in the animated armature. Use the same take clock for
    /// lift and recoil so a pause or a scrub does not integrate cloth twice.
    func hangingSleeve(forearm: simd_float4x4, wrist: SIMD4<Float>, left: Bool = false) -> Draw {
        guard let take, let performance = ChapterTake.Performance(rawValue: take.clip.name) else { return Draw() }
        guard !left || performance == .stitching else { return Draw() }
        let t = take.frame / take.clip.fps
        func ease(_ a: Float, _ b: Float) -> Float {
            let u = min(1, max(0, (t - a) / (b - a)))
            return u * u * (3 - 2 * u)
        }
        let raised, cant, weight: Float
        switch performance {
        case .reply:
            raised = ease(4.22, 5.152) * (1 - ease(8.135, 9.247)) * take.influence
            let reach = 0.14 * sin(10.1 * (t - 5.14)) * exp(-2.74 * max(0, t - 5.14)) * ease(4.81, 5.14)
            let easeBack = 0.133 * sin(8.7 * (t - 8.03)) * exp(-2.13 * max(0, t - 8.04)) * ease(7.71, 8.16)
            weight = 0.851 + reach - easeBack
            cant = 0.319
        case .peak:
            // The elbow is higher here. Let the loose panel swing sideways
            // after the hand stops and lag the withdrawal from her cheek.
            raised = ease(0.273, 1.317) * (1 - ease(4.617, 5.661)) * take.influence
            let up = 0.064 * sin(8.17 * (t - 1.271)) * exp(-1.67 * max(0, t - 1.271)) * ease(0.917, 1.271)
            let down = 0.067 * sin(9.37 * (t - 4.641)) * exp(-2.15 * max(0, t - 4.641)) * ease(4.317, 4.641)
            cant = 0.7743 + up - down
            weight = 0.85
        case .warning:
            raised = ease(0.793, 2.39) * (1 - ease(15.417, 18.813)) * take.influence
            let up = 0.067 * sin(7.71 * (t - 2.341)) * exp(-1.93 * max(0, t - 2.341)) * ease(1.89, 2.341)
            let down = 0.057 * sin(6.941 * (t - 15.541)) * exp(-1.73 * max(0, t - 15.541)) * ease(15.217, 15.541)
            cant = 0.631 + up - down
            weight = 0.781
        case .stitching:
            let pull = NeedleStroke(at: max(0, t - 0.137))
            raised = left ? 0.857 : 0.81 + 0.11 * pull.draw - 0.053 * pull.slack
            cant = left ? -0.317 : 0.271 + 0.137 * pull.slack - 0.057 * pull.draw
            weight = 1
        case .grass, .recovery, .meditation, .question, .apology, .embroidery, .praise, .refusal: return Draw()
        }
        guard raised > 0 else { return Draw() }
        // The grain runs from wrist to free corner in the bind mesh.
        // Remove gravity along that axis, then cant the folds toward the
        // elbow to clear the other speaker's shoulder.
        let axis = forearm * SIMD4<Float>(left ? -0.0458 : 0.0458, -0.5214, 0.8521, 0)
        let a = simd_normalize(SIMD3(axis.x, axis.y, axis.z))
        let transverse = a.y * a - SIMD3<Float>(0, 1, 0)
        guard simd_length_squared(transverse) > 1e-6 else { return Draw() }
        let b = simd_quatf(angle: -cant, axis: a).act(simd_normalize(transverse))
        let arc = min(1.46, acos(-a.y) * raised * weight)
        return Draw(wrist: SIMD4(wrist.x, wrist.y, wrist.z, arc), grain: SIMD4(a, 0), fall: SIMD4(b, 0))
    }
}
