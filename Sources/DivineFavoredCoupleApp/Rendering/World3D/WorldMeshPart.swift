import simd

struct WorldMeshPart: Sendable {
    var name: String
    var vertices: [WorldMeshVertex]
    var baseColor: SIMD4<Float>
    var emissive: Float

    init(
        name: String,
        vertices: [WorldMeshVertex],
        baseColor: SIMD4<Float>,
        emissive: Float = 0
    ) {
        self.name = name
        self.vertices = vertices
        self.baseColor = baseColor
        self.emissive = emissive
    }
}

enum WorldMeshBuilder {
    static let lightDirection = simd_normalize(SIMD3<Float>(-0.35, 0.86, 0.42))

    static func vertex(
        _ position: SIMD3<Float>,
        normal: SIMD3<Float>,
        shadeFloor: Float = 0.46,
        tint: SIMD3<Float> = SIMD3<Float>(1, 1, 1),
        texCoord: SIMD2<Float> = .zero
    ) -> WorldMeshVertex {
        let n = simd_normalize(normal)
        let direct = max(0, simd_dot(n, lightDirection))
        let rim = pow(max(0, 1 - abs(n.z)), 1.8) * 0.08
        let shade = min(1.18, shadeFloor + direct * 0.56 + rim)
        return WorldMeshVertex(
            position: position,
            texCoord: texCoord,
            color: SIMD4<Float>(tint.x * shade, tint.y * shade, tint.z * shade, 1)
        )
    }

    static func appendEllipsoid(
        to vertices: inout [WorldMeshVertex],
        center: SIMD3<Float>,
        radius: SIMD3<Float>,
        rings: Int,
        segments: Int,
        shadeFloor: Float = 0.46,
        tint: SIMD3<Float> = SIMD3<Float>(1, 1, 1)
    ) {
        let rings = max(4, rings)
        let segments = max(8, segments)

        func point(_ ring: Int, _ seg: Int) -> (SIMD3<Float>, SIMD3<Float>) {
            let v = Float(ring) / Float(rings)
            let phi = v * Float.pi
            let u = Float(seg) / Float(segments)
            let theta = u * Float.pi * 2
            let normal = SIMD3<Float>(
                sin(phi) * cos(theta),
                cos(phi),
                sin(phi) * sin(theta)
            )
            let position = center + SIMD3<Float>(
                normal.x * radius.x,
                normal.y * radius.y,
                normal.z * radius.z
            )
            return (position, normal)
        }

        for ring in 0..<rings {
            for seg in 0..<segments {
                let p00 = point(ring, seg)
                let p10 = point(ring + 1, seg)
                let p11 = point(ring + 1, seg + 1)
                let p01 = point(ring, seg + 1)
                let u0 = Float(seg) / Float(segments)
                let u1 = Float(seg + 1) / Float(segments)
                let v0 = Float(ring) / Float(rings)
                let v1 = Float(ring + 1) / Float(rings)
                vertices.append(vertex(p00.0, normal: p00.1, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u0, v0)))
                vertices.append(vertex(p10.0, normal: p10.1, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u0, v1)))
                vertices.append(vertex(p11.0, normal: p11.1, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u1, v1)))
                vertices.append(vertex(p00.0, normal: p00.1, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u0, v0)))
                vertices.append(vertex(p11.0, normal: p11.1, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u1, v1)))
                vertices.append(vertex(p01.0, normal: p01.1, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u1, v0)))
            }
        }
    }

    static func appendTaperedCylinder(
        to vertices: inout [WorldMeshVertex],
        start: SIMD3<Float>,
        end: SIMD3<Float>,
        startRadius: Float,
        endRadius: Float,
        segments: Int,
        shadeFloor: Float = 0.46,
        tint: SIMD3<Float> = SIMD3<Float>(1, 1, 1)
    ) {
        let axisVector = end - start
        let length = simd_length(axisVector)
        guard length > 0.0001 else { return }

        let axis = axisVector / length
        let helper = abs(axis.y) > 0.86 ? SIMD3<Float>(1, 0, 0) : SIMD3<Float>(0, 1, 0)
        let right = simd_normalize(simd_cross(helper, axis))
        let up = simd_normalize(simd_cross(axis, right))
        let segments = max(8, segments)

        for i in 0..<segments {
            let a0 = Float(i) / Float(segments) * Float.pi * 2
            let a1 = Float(i + 1) / Float(segments) * Float.pi * 2
            let n0 = simd_normalize(cos(a0) * right + sin(a0) * up)
            let n1 = simd_normalize(cos(a1) * right + sin(a1) * up)

            let p0 = start + n0 * startRadius
            let p1 = start + n1 * startRadius
            let p2 = end + n1 * endRadius
            let p3 = end + n0 * endRadius

            vertices.append(vertex(p0, normal: n0, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(p1, normal: n1, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(p2, normal: n1, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(p0, normal: n0, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(p2, normal: n1, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(p3, normal: n0, shadeFloor: shadeFloor, tint: tint))
        }
    }

    static func appendCone(
        to vertices: inout [WorldMeshVertex],
        baseCenter: SIMD3<Float>,
        direction: SIMD3<Float>,
        height: Float,
        radius: Float,
        segments: Int,
        shadeFloor: Float = 0.46,
        tint: SIMD3<Float> = SIMD3<Float>(1, 1, 1)
    ) {
        let axis = simd_normalize(direction)
        let helper = abs(axis.y) > 0.86 ? SIMD3<Float>(1, 0, 0) : SIMD3<Float>(0, 1, 0)
        let right = simd_normalize(simd_cross(helper, axis))
        let up = simd_normalize(simd_cross(axis, right))
        let apex = baseCenter + axis * height
        let segments = max(8, segments)

        for i in 0..<segments {
            let a0 = Float(i) / Float(segments) * Float.pi * 2
            let a1 = Float(i + 1) / Float(segments) * Float.pi * 2
            let n0 = simd_normalize(cos(a0) * right + sin(a0) * up)
            let n1 = simd_normalize(cos(a1) * right + sin(a1) * up)
            let p0 = baseCenter + n0 * radius
            let p1 = baseCenter + n1 * radius
            let sideNormal = simd_normalize(n0 + n1 + axis * 0.34)

            vertices.append(vertex(p0, normal: n0, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(p1, normal: n1, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(apex, normal: sideNormal, shadeFloor: shadeFloor, tint: tint))
        }
    }

    static func appendPanel(
        to vertices: inout [WorldMeshVertex],
        topLeft: SIMD3<Float>,
        topRight: SIMD3<Float>,
        bottomLeft: SIMD3<Float>,
        bottomRight: SIMD3<Float>,
        rows: Int,
        cols: Int,
        normalHint: SIMD3<Float>,
        foldAmplitude: Float = 0,
        foldFrequency: Float = 4,
        shadeFloor: Float = 0.46,
        tint: SIMD3<Float> = SIMD3<Float>(1, 1, 1)
    ) {
        let rows = max(1, rows)
        let cols = max(1, cols)
        let normal = simd_normalize(normalHint)

        func point(_ row: Int, _ col: Int) -> SIMD3<Float> {
            let v = Float(row) / Float(rows)
            let u = Float(col) / Float(cols)
            let top = mix(topLeft, topRight, u)
            let bottom = mix(bottomLeft, bottomRight, u)
            var p = mix(top, bottom, v)
            if foldAmplitude != 0 {
                let wave = sin((u - 0.5) * Float.pi * foldFrequency) * foldAmplitude
                p += normal * wave * (0.25 + v * 0.75)
            }
            return p
        }

        for row in 0..<rows {
            for col in 0..<cols {
                let p00 = point(row, col)
                let p10 = point(row + 1, col)
                let p11 = point(row + 1, col + 1)
                let p01 = point(row, col + 1)

                var n0 = simd_normalize(simd_cross(p10 - p00, p11 - p00))
                if simd_dot(n0, normal) < 0 { n0 = -n0 }
                var n1 = simd_normalize(simd_cross(p11 - p00, p01 - p00))
                if simd_dot(n1, normal) < 0 { n1 = -n1 }
                let u0 = Float(col) / Float(cols)
                let u1 = Float(col + 1) / Float(cols)
                let v0 = Float(row) / Float(rows)
                let v1 = Float(row + 1) / Float(rows)

                vertices.append(vertex(p00, normal: n0, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u0, v0)))
                vertices.append(vertex(p10, normal: n0, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u0, v1)))
                vertices.append(vertex(p11, normal: n0, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u1, v1)))
                vertices.append(vertex(p00, normal: n1, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u0, v0)))
                vertices.append(vertex(p11, normal: n1, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u1, v1)))
                vertices.append(vertex(p01, normal: n1, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(u1, v0)))
            }
        }
    }

    static func appendTexturedPanel(
        to vertices: inout [WorldMeshVertex],
        topLeft: SIMD3<Float>,
        topRight: SIMD3<Float>,
        bottomLeft: SIMD3<Float>,
        bottomRight: SIMD3<Float>,
        uvRect: SIMD4<Float>,
        rows: Int,
        cols: Int,
        normalHint: SIMD3<Float>,
        foldAmplitude: Float = 0,
        foldFrequency: Float = 4,
        shadeFloor: Float = 0.78,
        tint: SIMD3<Float> = SIMD3<Float>(1, 1, 1)
    ) {
        let rows = max(1, rows)
        let cols = max(1, cols)
        let normal = simd_normalize(normalHint)

        func point(_ row: Int, _ col: Int) -> SIMD3<Float> {
            let v = Float(row) / Float(rows)
            let u = Float(col) / Float(cols)
            let top = mix(topLeft, topRight, u)
            let bottom = mix(bottomLeft, bottomRight, u)
            var p = mix(top, bottom, v)
            if foldAmplitude != 0 {
                let wave = sin((u - 0.5) * Float.pi * foldFrequency) * foldAmplitude
                p += normal * wave * (0.25 + v * 0.75)
            }
            return p
        }

        func uv(_ row: Int, _ col: Int) -> SIMD2<Float> {
            let v = Float(row) / Float(rows)
            let u = Float(col) / Float(cols)
            return SIMD2<Float>(
                uvRect.x + (uvRect.z - uvRect.x) * u,
                uvRect.y + (uvRect.w - uvRect.y) * v
            )
        }

        for row in 0..<rows {
            for col in 0..<cols {
                let p00 = point(row, col)
                let p10 = point(row + 1, col)
                let p11 = point(row + 1, col + 1)
                let p01 = point(row, col + 1)
                var n0 = simd_normalize(simd_cross(p10 - p00, p11 - p00))
                if simd_dot(n0, normal) < 0 { n0 = -n0 }
                var n1 = simd_normalize(simd_cross(p11 - p00, p01 - p00))
                if simd_dot(n1, normal) < 0 { n1 = -n1 }

                vertices.append(vertex(p00, normal: n0, shadeFloor: shadeFloor, tint: tint, texCoord: uv(row, col)))
                vertices.append(vertex(p10, normal: n0, shadeFloor: shadeFloor, tint: tint, texCoord: uv(row + 1, col)))
                vertices.append(vertex(p11, normal: n0, shadeFloor: shadeFloor, tint: tint, texCoord: uv(row + 1, col + 1)))
                vertices.append(vertex(p00, normal: n1, shadeFloor: shadeFloor, tint: tint, texCoord: uv(row, col)))
                vertices.append(vertex(p11, normal: n1, shadeFloor: shadeFloor, tint: tint, texCoord: uv(row + 1, col + 1)))
                vertices.append(vertex(p01, normal: n1, shadeFloor: shadeFloor, tint: tint, texCoord: uv(row, col + 1)))
            }
        }
    }

    static func appendRibbon(
        to vertices: inout [WorldMeshVertex],
        points: [SIMD3<Float>],
        halfWidths: [Float],
        normalHint: SIMD3<Float>,
        shadeFloor: Float = 0.46,
        tint: SIMD3<Float> = SIMD3<Float>(1, 1, 1)
    ) {
        guard points.count >= 2 else { return }
        let normal = simd_normalize(normalHint)

        func sideVector(_ index: Int) -> SIMD3<Float> {
            let prev = points[max(0, index - 1)]
            let next = points[min(points.count - 1, index + 1)]
            let tangent = simd_normalize(next - prev)
            let side = simd_cross(tangent, normal)
            if simd_length_squared(side) < 0.0001 {
                return SIMD3<Float>(1, 0, 0)
            }
            return simd_normalize(side)
        }

        var left: [SIMD3<Float>] = []
        var right: [SIMD3<Float>] = []
        for index in points.indices {
            let width = halfWidths[min(index, halfWidths.count - 1)]
            let side = sideVector(index) * width
            left.append(points[index] - side)
            right.append(points[index] + side)
        }

        for index in 0..<(points.count - 1) {
            let p00 = left[index]
            let p01 = right[index]
            let p10 = left[index + 1]
            let p11 = right[index + 1]

            var n = simd_normalize(simd_cross(p10 - p00, p11 - p00))
            if simd_dot(n, normal) < 0 { n = -n }
            let v0 = Float(index) / Float(points.count - 1)
            let v1 = Float(index + 1) / Float(points.count - 1)

            vertices.append(vertex(p00, normal: n, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(0, v0)))
            vertices.append(vertex(p10, normal: n, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(0, v1)))
            vertices.append(vertex(p11, normal: n, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(1, v1)))
            vertices.append(vertex(p00, normal: n, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(0, v0)))
            vertices.append(vertex(p11, normal: n, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(1, v1)))
            vertices.append(vertex(p01, normal: n, shadeFloor: shadeFloor, tint: tint, texCoord: SIMD2<Float>(1, v0)))
        }
    }

    static func appendBox(
        to vertices: inout [WorldMeshVertex],
        center: SIMD3<Float>,
        axisX: SIMD3<Float>,
        axisY: SIMD3<Float>,
        axisZ: SIMD3<Float>,
        shadeFloor: Float = 0.46,
        tint: SIMD3<Float> = SIMD3<Float>(1, 1, 1)
    ) {
        let c = center
        let x = axisX
        let y = axisY
        let z = axisZ

        let p000 = c - x - y - z
        let p001 = c - x - y + z
        let p010 = c - x + y - z
        let p011 = c - x + y + z
        let p100 = c + x - y - z
        let p101 = c + x - y + z
        let p110 = c + x + y - z
        let p111 = c + x + y + z

        func face(_ a: SIMD3<Float>, _ b: SIMD3<Float>, _ d: SIMD3<Float>, _ e: SIMD3<Float>, _ n: SIMD3<Float>) {
            vertices.append(vertex(a, normal: n, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(b, normal: n, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(d, normal: n, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(a, normal: n, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(d, normal: n, shadeFloor: shadeFloor, tint: tint))
            vertices.append(vertex(e, normal: n, shadeFloor: shadeFloor, tint: tint))
        }

        face(p001, p101, p111, p011, simd_normalize(z))
        face(p100, p000, p010, p110, -simd_normalize(z))
        face(p000, p001, p011, p010, -simd_normalize(x))
        face(p101, p100, p110, p111, simd_normalize(x))
        face(p010, p011, p111, p110, simd_normalize(y))
        face(p000, p100, p101, p001, -simd_normalize(y))
    }

    static func mix(_ a: SIMD3<Float>, _ b: SIMD3<Float>, _ t: Float) -> SIMD3<Float> {
        a + (b - a) * t
    }
}
