import simd

enum WolfBeastMeshFactory {
    static func makeParts(quality: Int = 2, enraged: Bool = true) -> [WorldMeshPart] {
        let high = quality >= 2
        let rings = high ? 18 : 12
        let segments = high ? 36 : 24

        var fur: [WorldMeshVertex] = []
        var dark: [WorldMeshVertex] = []
        var mane: [WorldMeshVertex] = []
        var bone: [WorldMeshVertex] = []
        var eyes: [WorldMeshVertex] = []
        var rage: [WorldMeshVertex] = []

        appendBody(to: &fur, rings: rings, segments: segments)
        appendHead(to: &fur, dark: &dark, bone: &bone, eyes: &eyes, rings: rings, segments: segments)
        appendLegs(to: &dark, bone: &bone, segments: segments)
        appendTail(to: &dark, segments: segments)
        appendMane(to: &mane, rage: &rage, enraged: enraged, segments: high ? 16 : 10)

        return [
            WorldMeshPart(
                name: "wolf.fur",
                vertices: fur,
                baseColor: SIMD4<Float>(0.29, 0.275, 0.255, 1),
                emissive: enraged ? 0.015 : 0
            ),
            WorldMeshPart(name: "wolf.darkFur", vertices: dark, baseColor: SIMD4<Float>(0.055, 0.052, 0.048, 1)),
            WorldMeshPart(
                name: "wolf.mane",
                vertices: mane,
                baseColor: enraged ? SIMD4<Float>(0.13, 0.045, 0.035, 1) : SIMD4<Float>(0.075, 0.070, 0.065, 1),
                emissive: enraged ? 0.08 : 0
            ),
            WorldMeshPart(name: "wolf.teethClaws", vertices: bone, baseColor: SIMD4<Float>(0.88, 0.82, 0.68, 1), emissive: enraged ? 0.04 : 0),
            WorldMeshPart(name: "wolf.eyes", vertices: eyes, baseColor: SIMD4<Float>(1.0, 0.06, 0.035, 1), emissive: enraged ? 0.85 : 0.45),
            WorldMeshPart(name: "wolf.rageMarks", vertices: rage, baseColor: SIMD4<Float>(0.80, 0.035, 0.025, 1), emissive: 0.22)
        ].filter { !$0.vertices.isEmpty }
    }

    static func makeFurMesh(quality: Int = 2) -> [WorldMeshVertex] {
        makeParts(quality: quality)
            .filter { $0.name == "wolf.fur" || $0.name == "wolf.darkFur" || $0.name == "wolf.mane" }
            .flatMap(\.vertices)
    }

    private static func appendBody(
        to fur: inout [WorldMeshVertex],
        rings: Int,
        segments: Int
    ) {
        WorldMeshBuilder.appendEllipsoid(
            to: &fur,
            center: SIMD3<Float>(0, 0.69, -0.08),
            radius: SIMD3<Float>(0.42, 0.35, 0.78),
            rings: rings,
            segments: segments,
            shadeFloor: 0.40,
            tint: SIMD3<Float>(1.00, 0.97, 0.92)
        )
        WorldMeshBuilder.appendEllipsoid(
            to: &fur,
            center: SIMD3<Float>(0, 0.78, -0.58),
            radius: SIMD3<Float>(0.46, 0.38, 0.42),
            rings: rings,
            segments: segments,
            shadeFloor: 0.42,
            tint: SIMD3<Float>(0.96, 0.92, 0.88)
        )
        WorldMeshBuilder.appendEllipsoid(
            to: &fur,
            center: SIMD3<Float>(0, 0.63, 0.55),
            radius: SIMD3<Float>(0.50, 0.32, 0.44),
            rings: rings,
            segments: segments,
            shadeFloor: 0.38,
            tint: SIMD3<Float>(0.92, 0.92, 0.90)
        )
        WorldMeshBuilder.appendEllipsoid(
            to: &fur,
            center: SIMD3<Float>(0, 0.88, -0.93),
            radius: SIMD3<Float>(0.31, 0.27, 0.30),
            rings: rings,
            segments: segments,
            shadeFloor: 0.43
        )
    }

    private static func appendHead(
        to fur: inout [WorldMeshVertex],
        dark: inout [WorldMeshVertex],
        bone: inout [WorldMeshVertex],
        eyes: inout [WorldMeshVertex],
        rings: Int,
        segments: Int
    ) {
        WorldMeshBuilder.appendTaperedCylinder(
            to: &fur,
            start: SIMD3<Float>(0, 0.86, -1.08),
            end: SIMD3<Float>(0, 0.80, -1.52),
            startRadius: 0.18,
            endRadius: 0.115,
            segments: segments,
            shadeFloor: 0.43,
            tint: SIMD3<Float>(1.02, 0.98, 0.92)
        )
        WorldMeshBuilder.appendEllipsoid(
            to: &fur,
            center: SIMD3<Float>(0, 0.78, -1.56),
            radius: SIMD3<Float>(0.155, 0.105, 0.115),
            rings: 10,
            segments: segments,
            shadeFloor: 0.46,
            tint: SIMD3<Float>(1.08, 1.02, 0.96)
        )

        for side in [-1 as Float, 1 as Float] {
            WorldMeshBuilder.appendCone(
                to: &dark,
                baseCenter: SIMD3<Float>(side * 0.185, 1.07, -0.96),
                direction: SIMD3<Float>(side * 0.18, 0.86, -0.26),
                height: 0.42,
                radius: 0.115,
                segments: 18,
                shadeFloor: 0.34
            )
            WorldMeshBuilder.appendEllipsoid(
                to: &eyes,
                center: SIMD3<Float>(side * 0.095, 0.92, -1.22),
                radius: SIMD3<Float>(0.045, 0.030, 0.026),
                rings: 6,
                segments: 12,
                shadeFloor: 0.74,
                tint: SIMD3<Float>(1.25, 0.88, 0.82)
            )

            for tooth in 0..<3 {
                let x = side * (0.040 + Float(tooth) * 0.028)
                WorldMeshBuilder.appendCone(
                    to: &bone,
                    baseCenter: SIMD3<Float>(x, 0.735, -1.61 - Float(tooth) * 0.035),
                    direction: SIMD3<Float>(0, -1, -0.10),
                    height: 0.115 - Float(tooth) * 0.014,
                    radius: 0.018,
                    segments: 10,
                    shadeFloor: 0.60
                )
            }

            WorldMeshBuilder.appendRibbon(
                to: &dark,
                points: [
                    SIMD3<Float>(side * 0.18, 0.91, -1.02),
                    SIMD3<Float>(side * 0.30, 0.77, -1.12),
                    SIMD3<Float>(side * 0.24, 0.66, -1.22)
                ],
                halfWidths: [0.050, 0.095, 0.025],
                normalHint: SIMD3<Float>(side * 0.5, 0, -1),
                shadeFloor: 0.32
            )
        }
    }

    private static func appendLegs(
        to dark: inout [WorldMeshVertex],
        bone: inout [WorldMeshVertex],
        segments: Int
    ) {
        let legs: [(x: Float, shoulderZ: Float, kneeZ: Float, pawZ: Float, thick: Float)] = [
            (-0.30, -0.55, -0.62, -0.75, 0.090),
            (0.30, -0.55, -0.62, -0.75, 0.090),
            (-0.34, 0.48, 0.66, 0.53, 0.105),
            (0.34, 0.48, 0.66, 0.53, 0.105)
        ]

        for leg in legs {
            let upper = SIMD3<Float>(leg.x, 0.58, leg.shoulderZ)
            let knee = SIMD3<Float>(leg.x * 1.08, 0.31, leg.kneeZ)
            let ankle = SIMD3<Float>(leg.x * 0.96, 0.12, leg.pawZ)
            WorldMeshBuilder.appendTaperedCylinder(
                to: &dark,
                start: upper,
                end: knee,
                startRadius: leg.thick,
                endRadius: leg.thick * 0.70,
                segments: max(14, segments / 2),
                shadeFloor: 0.32
            )
            WorldMeshBuilder.appendTaperedCylinder(
                to: &dark,
                start: knee,
                end: ankle,
                startRadius: leg.thick * 0.70,
                endRadius: leg.thick * 0.45,
                segments: max(14, segments / 2),
                shadeFloor: 0.30
            )
            WorldMeshBuilder.appendEllipsoid(
                to: &dark,
                center: SIMD3<Float>(leg.x * 0.96, 0.065, leg.pawZ - 0.08),
                radius: SIMD3<Float>(0.115, 0.052, 0.175),
                rings: 7,
                segments: 16,
                shadeFloor: 0.31
            )
            for claw in [-1, 0, 1] {
                WorldMeshBuilder.appendCone(
                    to: &bone,
                    baseCenter: SIMD3<Float>(leg.x * 0.96 + Float(claw) * 0.036, 0.050, leg.pawZ - 0.215),
                    direction: SIMD3<Float>(0, -0.08, -1),
                    height: 0.105,
                    radius: 0.014,
                    segments: 8,
                    shadeFloor: 0.56
                )
            }
        }
    }

    private static func appendTail(
        to dark: inout [WorldMeshVertex],
        segments: Int
    ) {
        let points = [
            SIMD3<Float>(0, 0.74, 0.88),
            SIMD3<Float>(0.06, 0.92, 1.22),
            SIMD3<Float>(0.02, 1.04, 1.55),
            SIMD3<Float>(-0.10, 0.98, 1.82)
        ]
        let radii: [Float] = [0.115, 0.100, 0.078, 0.040]
        for index in 0..<(points.count - 1) {
            WorldMeshBuilder.appendTaperedCylinder(
                to: &dark,
                start: points[index],
                end: points[index + 1],
                startRadius: radii[index],
                endRadius: radii[index + 1],
                segments: max(14, segments / 2),
                shadeFloor: 0.32
            )
        }
        WorldMeshBuilder.appendEllipsoid(
            to: &dark,
            center: points.last ?? .zero,
            radius: SIMD3<Float>(0.095, 0.080, 0.140),
            rings: 8,
            segments: 16,
            shadeFloor: 0.34
        )
    }

    private static func appendMane(
        to mane: inout [WorldMeshVertex],
        rage: inout [WorldMeshVertex],
        enraged: Bool,
        segments: Int
    ) {
        let spine: [(z: Float, y: Float, height: Float, radius: Float)] = [
            (-1.02, 1.04, 0.30, 0.095),
            (-0.76, 1.02, 0.36, 0.105),
            (-0.48, 1.00, 0.34, 0.105),
            (-0.18, 0.94, 0.30, 0.095),
            (0.12, 0.88, 0.25, 0.082),
            (0.42, 0.82, 0.21, 0.070)
        ]
        for item in spine {
            WorldMeshBuilder.appendCone(
                to: &mane,
                baseCenter: SIMD3<Float>(0, item.y, item.z),
                direction: SIMD3<Float>(0, 1, -0.06),
                height: item.height,
                radius: item.radius,
                segments: segments,
                shadeFloor: 0.30
            )
        }

        for side in [-1 as Float, 1 as Float] {
            for (offset, z) in [(-0.22 as Float, -0.72 as Float), (-0.12, -0.34), (-0.18, 0.12)] {
                WorldMeshBuilder.appendCone(
                    to: &mane,
                    baseCenter: SIMD3<Float>(side * (0.34 + abs(offset) * 0.3), 0.80, z),
                    direction: SIMD3<Float>(side * 0.45, 0.22, offset),
                    height: 0.24,
                    radius: 0.050,
                    segments: 10,
                    shadeFloor: 0.31
                )
            }
        }

        guard enraged else { return }
        for side in [-1 as Float, 1 as Float] {
            WorldMeshBuilder.appendRibbon(
                to: &rage,
                points: [
                    SIMD3<Float>(side * 0.11, 0.91, -1.05),
                    SIMD3<Float>(side * 0.20, 0.78, -0.90),
                    SIMD3<Float>(side * 0.29, 0.63, -0.64)
                ],
                halfWidths: [0.020, 0.026, 0.014],
                normalHint: SIMD3<Float>(side * 0.6, 0.2, -1),
                shadeFloor: 0.66,
                tint: SIMD3<Float>(1.10, 0.70, 0.66)
            )
        }
        WorldMeshBuilder.appendRibbon(
            to: &rage,
            points: [
                SIMD3<Float>(0, 1.03, -0.88),
                SIMD3<Float>(0, 0.98, -0.45),
                SIMD3<Float>(0, 0.88, 0.18)
            ],
            halfWidths: [0.026, 0.032, 0.018],
            normalHint: SIMD3<Float>(0, 1, -0.15),
            shadeFloor: 0.70,
            tint: SIMD3<Float>(1.0, 0.62, 0.58)
        )
    }
}
