import Foundation
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class JourneyLightingTests: XCTestCase {
    private let warm: SIMD3<Float> = [1.2, 0.61, 0.29]

    private func rig(count: Int, colors: [SIMD3<Float>]?, mist: SIMD4<Float>? = nil,
                     landmarks: Int? = nil) -> JourneyLighting {
        JourneyLighting(sun: [0, 1, 0], light: [1, 1, 1], fill: [1, 1, 1],
                        air: [0, 0, 0], sky: [1, 1, 1], extinction: 0.01,
                        centre: .zero, span: [60, 40, 180], glow: warm,
                        lamps: (0..<count).map { SIMD4(Float($0), 0, 0, 2) },
                        lampColors: colors, mistBank: mist, swell: nil, landmarkCount: landmarks)
    }

    func testPointLightPaletteFollowsTheLampThroughBothGPUArrays() throws {
        let palette = (0..<12).map { SIMD3(Float($0) * 0.08, 0.41, 0.32) }
        let lights = rig(count: 12, colors: palette)
        try lights.validate()
        XCTAssertEqual(MemoryLayout<JourneyLighting.Uniforms>.stride, 27 * MemoryLayout<SIMD4<Float>>.stride)
        for eye in [SIMD3<Float>.zero, [11, 0, 0], [5.1, 0.7, 0.3]] {
            let frame = lights.uniforms(eye: eye)
            XCTAssertEqual(frame.glow.w, 8)
            XCTAssertEqual(frame.plumeRadii, .zero)
            XCTAssertEqual(frame.beamSource, .zero)
            XCTAssertEqual(frame.beamAxis, .zero)
            XCTAssertEqual(frame.impactLight, .zero)
            var sources = Set<Int>()
            for slot in 0..<8 {
                let lamp = slot < 4 ? frame.near[slot] : frame.far[slot - 4]
                let color = slot < 4 ? frame.nearColors[slot] : frame.farColors[slot - 4]
                XCTAssertGreaterThan(lamp.w, 0)
                XCTAssertTrue(sources.insert(Int(lamp.x)).inserted)
                XCTAssertEqual(color, SIMD4(palette[Int(lamp.x)], 0))
            }
            let front = eye.x < 1 ? 0 : (eye.x > 10 ? 11 : 5)
            XCTAssertEqual(frame.near[0].x, Float(front))
        }
    }

    func testSharedPaletteWorksInAOneLampRoomAndFadesToZeroBeyondRange() throws {
        let lights = rig(count: 1, colors: nil)
        try lights.validate()
        let frame = lights.uniforms(eye: [1, 2, 3])
        XCTAssertEqual(frame.glow.w, 1)
        XCTAssertEqual(frame.nearColors[0], SIMD4(warm, 0))
        XCTAssertEqual(lights.uniforms(eye: [48, 0, 0]).glow.w, 0)
    }

    func testFootContactFollowsItsShoeInWorldMetres() throws {
        let rest = ChapterFooting(centre: [1, 0.003, 3], forward: [0, -0.9], track: nil)
        let shoe = ChapterFooting(centre: [1, 0.003, 3], forward: [0, -0.9], track: 0)
        XCTAssertEqual(MemoryLayout<ChapterFooting.Contact>.stride, 32)
        try ChapterFooting.validate([rest], tracks: [])
        XCTAssertThrowsError(try ChapterFooting.validate([shoe], tracks: []))
        XCTAssertThrowsError(try ChapterFooting.validate([.init(centre: .zero, forward: .zero, track: nil)], tracks: []))
        XCTAssertThrowsError(try ChapterFooting.validate(Array(repeating: rest, count: 25), tracks: []))
        var step = simd_float4x4(simd_quatf(angle: .pi/2, axis: [0,1,0]))
        step.columns.3 = [0, 0.075, -1, 1]
        let mark = shoe.contact(pose: [step])
        XCTAssertEqual(mark.sole.x, 3, accuracy: 0.00001)
        XCTAssertEqual(mark.sole.y, 0.078, accuracy: 0.00001)
        XCTAssertEqual(mark.sole.z, -2, accuracy: 0.00001)
        XCTAssertEqual(mark.axis.x, -1, accuracy: 0.00001)
        XCTAssertEqual(mark.axis.z, 1/0.9, accuracy: 0.00001)
        XCTAssertEqual(rest.contact(pose: [step]).sole.y, 0.003)
    }

    func testBeamFollowsTheCapAndRejectsAFalsePivotOrAnOversizedLens() throws {
        let centre = SIMD3<Float>(0, 0, -2)
        var cap = WalkBounds()
        cap.include([-0.0328,-0.0328,-2.165])
        cap.include([0.0328,0.0328,-2.161])
        let source = try HandLamp(track: 3, centre: centre, lens: cap)
        var lights = JourneyLighting.Uniforms()
        var joint = simd_float4x4(simd_quatf(angle: .pi/2, axis: [0,1,0]))
        joint.columns.3 = [2, 3, 4, 1]
        source.apply(to: &lights, joint: joint)
        XCTAssertEqual(lights.beamSource.x, -0.163, accuracy: 0.0001)
        XCTAssertEqual(lights.beamSource.z, 4, accuracy: 0.0001)
        XCTAssertEqual(lights.beamAxis.x, -1, accuracy: 0.0001)
        XCTAssertEqual(lights.beamAxis.z, 0, accuracy: 0.0001)
        XCTAssertGreaterThan(lights.beamSource.w, 0)
        XCTAssertThrowsError(try HandLamp(track: 3, centre: .zero, lens: cap))
        cap.include([0.3, 0, -2.164])
        XCTAssertThrowsError(try HandLamp(track: 3, centre: centre, lens: cap))
    }

    func testFogEdgesMaintainAnInteriorAndHaveBoundedOpticalDepth() throws {
        let bank: SIMD4<Float> = [-31, 8, 4, 0.4]
        let valid = rig(count: 0, colors: nil, mist: bank)
        try valid.validate()
        XCTAssertEqual(valid.uniforms(eye: .zero).mistBank, bank)
        for invalid: SIMD4<Float> in [[1, 0, 3, 1], [0, 2, 2, 1], [0, 4, 0, 1], [0, 5, 1, .nan]] {
            XCTAssertThrowsError(try rig(count: 0, colors: nil, mist: invalid).validate())
        }
    }

    func testLandmarkRemainsLitBehindCloserLightsWithoutStealingTheirColour() throws {
        let palette = (0..<21).map { SIMD3<Float>(Float($0) / 20, 0.27, 0.43) }
        let lights = rig(count: palette.count, colors: palette, landmarks: 2)
        try lights.validate()
        let far = lights.uniforms(eye: [80, 0, 0])
        XCTAssertEqual(far.glow.w, 2)
        XCTAssertEqual(far.near[0], [0, 0, 0, 2])
        XCTAssertEqual(far.nearColors[1], SIMD4(palette[1], 0))
        let near = lights.uniforms(eye: [20, 0, 0])
        XCTAssertEqual(near.near[1], [1, 0, 0, 2])
        XCTAssertEqual(near.near[2], [20, 0, 0, 2])
        XCTAssertEqual(near.nearColors[2], SIMD4(palette[20], 0))
        XCTAssertEqual(near.glow.w, 8)
        for count in [-1, 0, 3, 5] {
            XCTAssertThrowsError(try rig(count: 2, colors: nil, landmarks: count).validate())
        }
        XCTAssertThrowsError(try rig(count: 7, colors: nil, landmarks: 5).validate())
    }

    func testIncompleteAndNonphysicalPalettesAreRejected() throws {
        for colors: [SIMD3<Float>] in [[], [warm, warm], [[1, -.infinity, 0]], [[0, .nan, 1]],
                                      [[0, -0.001, 0]], [[4.01, 1, 0]]] {
            XCTAssertThrowsError(try rig(count: 1, colors: colors).validate())
        }
    }
}
