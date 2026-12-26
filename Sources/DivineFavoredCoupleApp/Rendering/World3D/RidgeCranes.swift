import Metal
import simd

/// A small flight of cranes over the grain road. Their position and wing joints
/// are evaluated by the walking shader from the same clock as the trees.
struct RidgeCranes {
    private let pipeline: MTLRenderPipelineState
    private let vertices: MTLBuffer
    private let count: Int

    init(device: MTLDevice, pipeline: MTLRenderPipelineState) throws {
        let mesh = Self.makeMesh()
        guard let storage = device.makeBuffer(bytes: mesh, length: mesh.count * MemoryLayout<Vertex>.stride) else {
            throw CangyunRuntimeScene.LoadError.allocationFailed
        }
        self.pipeline = pipeline
        vertices = storage
        count = mesh.count
    }

    func encode(_ encoder: MTLRenderCommandEncoder, frame: WalkDaylight.Frame) {
        var frame = frame
        encoder.setRenderPipelineState(pipeline)
        encoder.setVertexBuffer(vertices, offset: 0, index: 0)
        encoder.setVertexBytes(&frame, length: MemoryLayout<WalkDaylight.Frame>.stride, index: 1)
        encoder.setFragmentBytes(&frame, length: MemoryLayout<WalkDaylight.Frame>.stride, index: 0)
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: count, instanceCount: 3)
    }

    /// Local metres along the beak, up and across. The fourth component
    /// distinguishes the articulated wing from the body at the shoulder.
    private struct Vertex {
        let position: SIMD4<Float>
        let colour: SIMD4<Float>
    }

    private static func makeMesh() -> [Vertex] {
        typealias Point = SIMD3<Float>
        let ivory: Point = [0.76, 0.73, 0.68]
        let ink: Point = [0.036, 0.032, 0.038]
        var mesh = [Vertex]()
        func quad(_ a: Point, _ b: Point, _ c: Point, _ d: Point, colour: Point, wing: Bool = false) {
            for point in [a, b, c, c, d, a] {
                mesh.append(Vertex(position: SIMD4(point, wing ? 1 : 0), colour: SIMD4(colour, 1)))
            }
        }
        func taper(_ a: Point, _ start: Float, _ b: Point, _ end: Float, _ colour: Point) {
            let axis = simd_normalize(b - a)
            let right = simd_normalize(simd_cross(axis, Point(0, 1, 0)))
            let up = simd_cross(right, axis)
            func ray(_ ring: Int) -> Point {
                let theta = Float(ring % 10) * (.pi / 5)
                return cos(theta) * up + sin(theta) * right
            }
            for i in 0..<10 {
                let p = ray(i), q = ray(i + 1)
                quad(a + p * start, b + p * end, b + q * end, a + q * start, colour: colour)
            }
        }
        taper([-0.54, 0.02, 0], 0.025, [0, 0, 0], 0.145, ivory)
        taper([0, 0, 0], 0.145, [0.24, 0.02, 0], 0.05, ivory)
        taper([0.18, 0, 0], 0.054, [0.71, 0.064, 0], 0.036, ink)
        taper([0.68, 0.064, 0], 0.034, [0.77, 0.065, 0], 0.061, ivory)
        taper([0.77, 0.065, 0], 0.061, [0.84, 0.06, 0], 0.026, ink)
        taper([0.80, 0.06, 0], 0.025, [1.01, 0.047, 0], 0.002, [0.37, 0.26, 0.1])
        for side: Float in [-1, 1] {
            taper([-0.11, -0.05, 0.05 * side], 0.019, [-0.92, -0.022, 0.054 * side], 0.009, ink)
            // The inner panel ends at the wrist. The outer panel carries
            // separated primary feathers, with a swept-back trailing edge.
            func strip(_ span: Float, _ front: Float, _ back: Float, _ y: Float) -> (Point, Point) {
                (Point(front, y, span * side), Point(back, y - 0.038, span * side))
            }
            let shoulder = strip(0.065, 0.137, -0.27, 0.063)
            let elbow = strip(0.4, 0.098, -0.355, 0.076)
            let wrist = strip(0.74, 0.215, -0.27, 0.055)
            quad(shoulder.0, elbow.0, elbow.1, shoulder.1, colour: ivory, wing: true)
            quad(elbow.0, wrist.0, wrist.1, elbow.1, colour: ivory, wing: true)
            for i in 0..<10 {
                let f = Float(i) / 10
                let tip = Point(0.04 - 0.43 * f, 0.026, side * (1.21 - 0.36 * f * f))
                let width = Point(0.030, 0, 0.014 * side * f)
                let root = wrist.0 + (wrist.1 - wrist.0) * f
                quad(root, tip + width, tip - width, root + (wrist.1 - wrist.0) * 0.106, colour: ink, wing: true)
            }
        }
        return mesh
    }
}
