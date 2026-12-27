import CoreImage
import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

/// Render the public resource path all the way to the application's presentation pass.
/// Positions are metres on the playable ground, with yaw and pitch in radians.
@MainActor
final class ChapterWalkTests: XCTestCase {
    private typealias View = (x: Float, distance: Float, yaw: Float, pitch: Float)
    private let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive

    func testQingyun() throws {
        try visit(.qingyun, through: [(0, -32, 0, -0.11), (0, -7, 0, 0), (-0.7, 6, 0, 0.06),
                                      (0, 12.3, 0, 0.12),
                                      (1.7, 18, .pi, 0.15), (0, 24, 0, -0.07)])
    }

    func testWanqing() throws {
        try visit(.wanqing, through: [(-5.5, -18, 0.33, 0),
                                         (-2.1, -9, 0.19, 0),
                                         (0, -3.5, 0.267, 0.094),
                                         (0, -0.23, 0, 0),
                                         (0, 1.362, 0.106, 0.035),
                                         (0, 2.87, 0, 0.17),
                                         (0, 2.85, .pi, 0)])
    }

    func testJiange() throws {
        try visit(.jiange, through: [(-4.6, -50, 0, 0.11),
                                        (-4.63, -39, 0.081, -0.079),
                                        (-4.81, -32, 0.075, -0.163),
                                        (-4.19, -12, 0.09, 0.124),
                                        (-2.3, 3, -0.39, -0.096),
                                        (0.37, 24, 0.49, -0.11),
                                        (0.07, 41, -0.28, 0.032),
                                        (-0.22, 55.3, .pi, 0.11)])
    }

    func testYueying() throws {
        try visit(.yueying, through: [(0, -20, 0, 0.139),
                                         (0.02, -8, 0.04, 0.11),
                                         (0, 6, 0.249, 0.037),
                                         (0.93, 10.81, 0.86, -0.21),
                                         (0, 19, 0.02, 0.07),
                                         (-0.64, 30, 0.29, 0.075), (0, 40.12, .pi, 0.07)])
    }

    func testCangbo() throws {
        try visit(.cangbo, through: [(0.79, -27, 0, -0.13),
                                        (0.77, -16, 0, 0.086),
                                        (-0.76, -6, 0.05, -0.19),
                                        (-0.83, 3.36, -0.78, -0.065),
                                        (1.29, 15, 0.31, -0.037),
                                        (1.35, 18.45, 0.129, 0.037), (1, 14, -.pi / 2, 0.145), (0, 6, .pi, 0.113)])
    }

    func testYoudu() throws {
        try visit(.youdu, through: [(2.82, 1.07, 0, 0.113),
                                       (2.52, 14.31, -0.99, 0.041),
                                       (1.591, 26.68, 0.18, 0.054),
                                       (1.4, 31.22, 1.219, 0.038),
                                       (1.55, 46, 0.48, 0.03),
                                       (4.68, 62, -0.24, 0.084),
                                       (5.247, 77.5, 0.69, 0.071),
                                       (5.12, 97.8, 0, 0.079)])
    }

    func testNorthGate() throws {
        try visit(.northGate, through: [(1.43, -24, 0, 0.21),
                                           (0.74, -5, 0, 0.2),
                                           (0.17, 5.1, 0, 0.296),
                                           (0, 9, 0, 0.32),
                                           (-1.21, 15, 0.21, 0.511),
                                           (0, 20.1, 0, 0.436),
                                           (1.19, 26, .pi, 0.235)])
    }

    func testWetland() throws {
        try visit(.wetland, through: [(1.36, -32, -0.29, 0.09),
                                         (-1.01, -22, 0.22, 0.08),
                                         (0, -10, 0, 0.061),
                                         (0, -3, 0, 0.112),
                                         (0.16, 4.3, -0.16, 0.11),
                                         (0.979, 8.12, -0.35, -0.096),
                                         (1.223, 12.4, -1.39, -0.367),
                                         (1.443, 15.97, 0, 0.106),
                                         (1.1, 16.11, .pi, 0.19)])
    }

    func testZhongzhou() throws {
        try visit(.zhongzhou, through: [(0.61, -26, 0, 0.34),
                                           (0, -16, 0.04, 0.24),
                                           (0, -7, 0.032, 0.25),
                                           (-0.46, 0.217, 0.089, 0.34),
                                           (-5.85, 9, -0.037, 0.258),
                                           (-6.15, 13.7, 0, 0.287)])
    }

    func testRuins() throws {
        try visit(.ruins, through: [(-2.5, -24, 0.11, 0.16),
                                       (0.46, -10, 0.36, 0.05),
                                       (2, -4, 0.78, 0.034),
                                       (2.3, 7, 0.74, 0.14),
                                       (1.246, 14, -0.077, -0.21),
                                       (0.254, 22, -0.045, -0.17),
                                       (0, 32, 0, 0.014),
                                       (0, 39, 0.23, 0.09),
                                       (0, 47.7, -1.06, -0.02)])
    }

    func testWilds() throws {
        try visit(.wilds, through: [(-1.386, -27, 0.229, 0.087),
                                       (1.543, -20, -0.093, 0.056),
                                       (0.38, -10, 0, 0),
                                       (0, -0.155, 0.026, 0.013),
                                       (-0.97, 11, -0.031, -0.085),
                                       (-1.47, 19.071, .pi, -0.126)])
    }

    func testWedding() throws {
        try visit(.wedding, through: [(0.03, -20, 0.08, -0.073),
                                         (0, -14.41, 0.024, -0.103),
                                         (0, -9, 0, 0.098),
                                         (0.16, -0.7, 0.026, 0.12),
                                         (0.17, 7.78, 0.2, 0.103),
                                         (0, 15, 0, 0.18),
                                         (0, 22, 0, 0.179),
                                         (0, 28.27, 0, 0.059),
                                         (0, 22, .pi, -0.11),
                                         (0, -9, .pi, 0.11)])
    }

    func testCanglan() throws {
        try visit(.canglan, through: [(0.12, -14, 0, 0.059),
                                         (0, -7, 0.068, 0.063),
                                         (0.6, 2, 0.81, 0.042),
                                         (1.09, 5.633, 1.57, -0.13),
                                         (0, 6.214, -0.984, -0.086),
                                         (0.021, 11.68, 0, 0.061)])
    }

    func testFireBridge() throws {
        try visit(.fireBridge, through: [(0, -34, 0, -0.117),
                                            (0, -30, 0, -0.211),
                                            (0, -23, -0.96, -0.443),
                                            (0, -12, 0, 0.086),
                                            (0, 0, 0.761, -0.43),
                                            (0, 16, 0, 0.146),
                                            (0.34, 36, 0.04, 0.159),
                                            (1.13, 42.8, .pi, -0.139)])
    }

    func testTowerCity() throws {
        try visit(.towerCity, through: [(0.416, -33, 0, 0.17),
                                           (0.31, -26.49, 0.89, -0.174),
                                           (0.826, -24.91, 1.28, -0.329),
                                           (-0.167, -17, 0.06, 0.22),
                                           (0, 0, 0, 0.246),
                                           (0.06, 16, 0, 0.213),
                                           (0, 22, 0.12, 0.107),
                                           (0.04, 27, 0.12, 0),
                                           (-0.71, 38.69, 0.16, -0.269)])
    }

    func testSeaPalace() throws {
        try visit(.seaPalace, through: [(-1.68, -20, 0.077, 0.147),
                                           (-0.68, -8, 0, 0.198),
                                           (0.67, 0.5, 0, 0.31),
                                           (0.39, 3.41, 0, 0.52),
                                           (0.24, 5.27, 0.063, 0.83),
                                           (0, 8.2, 0.094, 0.68),
                                           (-0.21, 11, 0.44, 0.19),
                                           (-0.66, 17.7, -0.34, 0.16),
                                           (0, 24.89, .pi, 0.08)])
    }

    func testAbyss() throws {
        try visit(.abyss, through: [(0.991, -28, 0.071, 0.274),
                                       (-1.79, -18, 0.037, 0.374),
                                       (-2.61, -13, 0.037, 0.307),
                                       (-1.7, -6, 0.071, 0.556),
                                       (0, 1, 0.011, 0.61),
                                       (0.519, 8.5, 0.13, 0.72),
                                       (0.878, 16.3, 1.03, 0.167),
                                       (0.43, 21.37, .pi, 0.18)])
    }

    func testDaluo() throws {
        try visit(.daluo, through: [(-0.53, -29, -0.21, 0.146),
                                       (0, -20, 0.043, 0.29),
                                       (0, -11, -0.32, 0.277),
                                       (0, -4, 0.023, 0.172),
                                       (0, 7, 0.059, 0.164),
                                       (0, 19, -0.086, 0.16),
                                       (0, 31, 0.177, -0.089),
                                       (0.03, 35.23, 0.31, -0.32),
                                       (0.46, 35.37, 0.72, -0.29)])
    }

    func testShelter() throws {
        try visit(.shelter, through: [(-0.211, -18.476, -0.402, -0.142),
                                         (-0.91, -16.51, -0.927, -0.216),
                                         (-0.59, -7.216, -0.419, -0.079),
                                         (0.039, -4.792, -1.063, -0.203),
                                         (0.731, 0.252, -0.06, 0.018),
                                         (0.16, 7.489, 0, -0.06),
                                         (-0.138, 11.93, 0.147, -0.127),
                                         (0.287, 13.498, -0.129, -0.274),
                                         (0.31, 13.473, 0.952, -0.164)])
    }

    func testNightclub() throws {
        try visit(.nightclub, through: [(-1, -28, 0.107, 0.374),
                                           (0.05, -23, 0, 0.133),
                                           (0.25, -15, 0.03, -0.048),
                                           (0.11, -8.193, 0.714, -0.119),
                                           (0.591, -2.81, -1.465, -0.138),
                                           (-0.021, 6, 0, -0.023),
                                           (-0.721, 13.717, 0.309, -0.118),
                                           (0.43, 15.476, -0.211, -0.11)])
    }

    func testZhenwu() throws {
        try visit(.zhenwu, through: [(0.188, -27, 0, 0.344),
                                        (-0.714, -16, 0.034, 0.226),
                                        (0.06, -6, 0, 0.119),
                                        (1.049, 3, -0.161, 0.017),
                                        (-0.16, 11, 0.011, -0.019),
                                        (0.132, 15.61, -0.039, -0.096),
                                        (0.16, 16.901, -0.079, -0.178),
                                        (-0.918, 16.8, 0.984, -0.112)])
    }

    func testVault() throws {
        try visit(.vault, through: [(0, -24, 0, 0.172),
                                       (1.651, -17.11, 0.749, 0.041),
                                       (-0.119, -12, 0.131, 0.179),
                                       (-1.71, -2.36, -0.875, -0.18),
                                       (0.417, 4.67, 0.682, -0.11),
                                       (0.719, 12, 0.02, 0.061),
                                       (0.064, 18, 0.008, -0.045),
                                       (0.31, 21.31, -0.113, -0.427)])
    }

    func testTigerSword() throws {
        try visit(.tigerSword, through: [(1.073, -30, -0.101, 0.21),
                                            (0.34, -23, 0.04, 0.339),
                                            (0.017, -14, 0.011, 0.012),
                                            (-0.21, -6.43, -1.172, -0.081),
                                            (-1.908, 3.211, 1.476, -0.096),
                                            (0.713, 8.43, 0.71, -0.119),
                                            (0.01, 19.311, 0, 0.011),
                                            (0.07, 23.69, 0.01, -0.084)])
    }

    func testPeachIsle() throws {
        try visit(.peachIsle, through: [(0.41, -27, -0.031, 0.019),
                                           (-0.461, -19, -0.02, 0.164),
                                           (-1.14, -9.32, 0.117, 0.165),
                                           (0.131, 0.118, 0.091, 0.216),
                                           (0.252, 10, 0.012, 0.117),
                                           (0.14, 18.432, 0, -0.052),
                                           (0.299, 23.87, -0.091, -0.192),
                                           (-0.17, 24.886, -0.033, -0.447),
                                           (0.836, 24.876, -0.517, -0.324)])
    }

    func testCloudKiosk() throws {
        try visit(.cloudKiosk, through: [(-2.87, -23, -0.216, 0.171),
                                            (-1.042, -19, 0.221, 0.116),
                                            (0.63, -7, -1.069, -0.083),
                                            (0.17, 1.97, 0.08, 0.154),
                                            (-0.163, 7.26, -0.013, 0.086),
                                            (-0.61, 13.46, 0.078, -0.031),
                                            (0.33, 16.71, -0.144, -0.118),
                                            (0.363, 18.99, -0.571, -0.32)])
    }

    func testSwordMist() throws {
        try visit(.swordMist, through: [(0.344, -32, 0.321, 0.114),
                                           (-0.143, -20, -0.061, 0.01),
                                           (-1.785, -7.63, -1.563, 0.011),
                                           (0.27, 1, 0.106, 0.028),
                                           (0.674, 6.32, 0.021, 0.074),
                                           (1.77, 12, -0.083, 0.112),
                                           (0.497, 18.67, 0.163, 0.073),
                                           (0.476, 22.39, .pi, 0.011),
                                           (0.731, 28.473, -0.192, -0.129),
                                           (-1.071, 31.286, 0.321, -0.266)])
    }

    func testSkyBarge() throws {
        try visit(.skyBarge, through: [(0.059, -17.27, 0.071, 0.083),
                                          (0.01, -9, 0.012, 0.054),
                                          (0.41, -4, 0.099, 0.117),
                                          (-0.761, -0.423, -0.781, -0.091),
                                          (0.439, 8.837, 0.611, 0.341),
                                          (1.316, 14.124, 1.211, -0.184),
                                          (0.937, 20.487, 0.113, 0.112),
                                          (-3.162, 25, -1.621, -0.197),
                                          (0, 28, .pi, 0.201)])
    }

    func testGale() throws {
        try visit(.gale, through: [(0, -21, 0.081, 0.017),
                                      (0.061, -14, 0, 0.142),
                                      (-1.213, -3.233, -0.316, 0.074),
                                      (0.011, -0.721, -0.791, 0.202),
                                      (1.076, -0.134, 0.703, 0.186),
                                      (0.063, 3.442, 0.014, 0.11),
                                      (0.16, 9.174, 0.017, 0.174),
                                      (0.014, 16.49, 0.049, 0.369),
                                      (-1.616, 21, 1.067, 0.715),
                                      (1.661, 27.71, -2.941, 0.134)])
    }

    func testTigerSpire() throws {
        try visit(.tigerSpire, through: [(-2, -30, 0.089, 0.119),
                                            (-0.53, -23, 0.071, -0.307),
                                            (-0.657, -15.31, 0.02, 0.45),
                                            (0.031, -4.11, 0, 0.536),
                                            (0, 3.81, 0, 0.731),
                                            (-0.041, 11.31, 0.039, 0.117),
                                            (-1.143, 16.99, -0.117, -0.127),
                                            (1.467, 17.317, -0.081, -0.199),
                                            (0.112, 17.381, 0.011, 0.251),
                                            (-2.077, 11.331, 2.784, 0.864),
                                            (-2.077, 11.331, 2.784, 0.864),
                                            (-1.473, 17.43, -0.933, -0.179)])
    }

    func testDemonTower() throws {
        try visit(.demonTower, through: [(-2.978, -29.14, 0.219, -0.123),
                                            (-1.06, -21.43, 0.06, -0.087),
                                            (0, -13.215, 0.09, -0.036),
                                            (0.316, -5.13, -0.161, 0.11),
                                            (0.479, 1.25, 0.294, 0.05),
                                            (-0.097, 7.89, -0.35, 0.117),
                                            (0, 11.67, 0.013, 0.18),
                                            (0.194, 14.267, -0.051, 0.227),
                                            (0.079, 15.405, 0.021, 0.337)])
    }

    func testThunderBasin() throws {
        try visit(.thunderBasin, through: [(-5.187, -28.91, 0.274, -0.023),
                                              (-3.337, -19.3, 0.117, -0.22),
                                              (-2.314, -12.583, 0.383, -0.409),
                                              (-0.767, -4.137, 0.294, -0.046),
                                              (0, 0.283, 0.341, 0.018),
                                              (0.483, 3.14, 0.46, -0.056),
                                              (1.331, 6.38, 0.736, -0.181),
                                              (1.823, 8.073, 1.224, -0.159),
                                              (1.093, 9.62, 0.17, -0.561)])
    }

    func testUndercourt() throws {
        try visit(.undercourt, through: [(0, -30.67, 0.063, -0.063),
                                            (0.513, -21.41, -0.03, 0.171),
                                            (0, -15.319, 0, 0.29),
                                            (-0.71, -8.781, 0.149, 0.143),
                                            (0.741, -1.41, -0.07, 0.341),
                                            (0, 5.993, 0, 0.583),
                                            (0, 12.73, 0.07, 0.074),
                                            (-0.468, 17.442, 0.26, -0.119),
                                            (-0.981, 19.163, 0.56, -0.172)])
    }

    func testThunderPrison() throws {
        try visit(.thunderPrison, through: [(0, -26.11, 0, 0.19),
                                               (0.267, -21.33, 0.041, 0.363),
                                               (-1.716, -17.74, -0.134, 0.067),
                                               (-2.434, -14.48, -0.257, -0.025),
                                               (-2.276, -11.653, -0.796, -0.194),
                                               (-1.143, -5.841, -2.317, -0.129),
                                               (0, 0.71, 0.451, 0.279),
                                               (1.331, 6.14, 1.441, 0.019),
                                               (0, 12.37, 0.996, 0.113),
                                               (1.377, 18.24, 1.023, 0.139)])
    }

    func testFarewell() throws {
        try visit(.farewell, through: [(0, -29.19, -0.46, -0.09),
                                          (-0.837, -26.5, -0.201, -0.164),
                                          (-0.796, -22.968, -1.192, -0.103),
                                          (-0.29, -17.971, 0, -0.087),
                                          (0, -11.293, 0, -0.216),
                                          (0.493, -2.613, -0.193, 0.097),
                                          (1.08, 4.561, -0.224, 0.167),
                                          (0.071, 13.391, 0, -0.111),
                                          (0, 22.313, 0.267, 0.163),
                                          (0.513, 29.937, -0.13, 0.097)])
    }

    func testKunlunPeak() throws {
        try visit(.kunlunPeak, through: [(-2, -31.26, 0.229, 0.237),
                                            (0.78, -23.88, 0.263, 0.167),
                                            (1.58, -15.19, -0.106, 0.11),
                                            (0.369, -5.99, 0, 0.284),
                                            (-2.01, 3.187, 0.223, 0.041),
                                            (-0.847, 10.54, -0.126, 0.161),
                                            (0, 15.871, 0.094, 0.441),
                                            (0.657, 20.776, 0.181, 0.194),
                                            (0.811, 24.871, 0.751, 0.123),
                                            (0.573, 26.441, -0.149, 0.341)])
    }

    func testHeavenGate() throws {
        try visit(.heavenGate, through: [(0, -36.37, 0.066, 0.347),
                                            (-1.713, -25.33, 0.091, 0.521),
                                            (0, -14.167, 0.071, 0.34),
                                            (-1.739, -6.413, -0.311, 0.119),
                                            (-1.513, -2.579, -0.363, -0.141),
                                            (-1.381, 0.341, -0.751, -0.289),
                                            (-1.747, 2.44, -1.261, -0.363),
                                            (0, 6.44, 0, 0.331),
                                            (0, 11.991, 0.014, 0.419),
                                            (0.119, 19.61, 0.103, 0.237),
                                            (-0.141, 27.936, -0.17, 0.476)])
    }

    func testColiseum() throws {
        try visit(.coliseum, through: [(0.261, -32.963, -0.47, -0.059),
                                          (-0.931, -28.919, -0.963, -0.107),
                                          (0.15, -23.51, 0.041, -0.161),
                                          (-0.21, -15.22, -0.03, -0.133),
                                          (0, -4.473, 0.17, 0.139),
                                          (0.48, 0.413, 0.477, 0.019),
                                          (1.96, 5.413, 0.706, -0.131),
                                          (2.27, 7.18, 1.117, -0.189),
                                          (1.371, 13.11, 0.671, 0.029),
                                          (2.38, 16.29, 0.641, -0.017),
                                          (1.23, 19.773, 0.911, 0.077),
                                          (0.781, 24.611, 1.847, -0.074),
                                          (0, 26.29, -0.317, 0.431)])
    }

    private func visit(_ id: CangyunWalkRoute.ID, through frames: [View]) throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let format = MetalRenderer.chooseInternalColorPixelFormat(device: device, fallback: .bgra8Unorm)
        let scene = try CangyunRuntimeScene.load(id, device: device, colorFormat: format)
        let route = try XCTUnwrap(scene.walkway)
        XCTAssertEqual(route.id, id)
        XCTAssertNotNil(scene.daylight.region)
        let state = RenderState()
        if id.needsHeroine {
            state.initialize3DCharacter(with: device)
            state.enterArenaPhase(.hidden)
            XCTAssertTrue(state.character3DRuntimeAssetStatus.isReady)
        }
        let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        let layer = CAMetalLayer()
        layer.device = device
        layer.pixelFormat = .bgra8Unorm
        layer.framebufferOnly = false
        layer.drawableSize = CGSize(width: 1600, height: 1000)
        let context = CIContext(mtlDevice: device)
        let srgb = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        func present(_ frame: WorldFrame, _ label: String, _ recording: URL?) throws -> [UInt8] {
            let drawable = try XCTUnwrap(layer.nextDrawable())
            let done = expectation(description: "Presented \(label)")
            let submitted = try renderer.render(frame, renderState: state, outputSize: layer.drawableSize, scale: 1,
                takeDrawable: { drawable }, completed: { seconds in
                    XCTAssertNotNil(seconds)
                    done.fulfill()
                })
            XCTAssertEqual(submitted, .committed)
            wait(for: [done], timeout: 20)
            let raw = try XCTUnwrap(CIImage(mtlTexture: drawable.texture, options: [.colorSpace: srgb]))
            let transform = CGAffineTransform(translationX: 0, y: layer.drawableSize.height).scaledBy(x: 1, y: -1)
            let image = raw.transformed(by: transform)
            if let recording {
                try context.writeJPEGRepresentation(of: image, to: recording, colorSpace: srgb,
                    options: [CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String): 0.96])
                return []
            }
            var pixels = [UInt8](repeating: 0, count: 160 * 100 * 4)
            context.render(image.transformed(by: CGAffineTransform(scaleX: 0.1, y: 0.1)), toBitmap: &pixels,
                           rowBytes: 160 * 4, bounds: CGRect(x: 0, y: 0, width: 160, height: 100),
                           format: .RGBA8, colorSpace: srgb)
            XCTAssertGreaterThan(sampledColorCount(in: pixels, byteStride: 28), 120, label)
            for channel in 0..<3 {
                let levels = Set(stride(from: channel, to: pixels.count, by: 4).map { pixels[$0] })
                XCTAssertGreaterThan(levels.count, 32, "Lost channel \(channel) in \(label)")
            }
            if let path = ProcessInfo.processInfo.environment["DFC_WORLD_EVIDENCE"] {
                let directory = URL(fileURLWithPath: path)
                try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
                try context.writePNGRepresentation(of: image, to: directory.appendingPathComponent(label + ".png"),
                                                   format: .RGBA8, colorSpace: srgb)
            }
            return pixels
        }

        let visits: [View] = [(route.spawn.x, route.spawn.distance, 0, 0)] + frames
        for (index, place) in visits.enumerated() {
            try autoreleasepool {
                let label = "Walk_\(id.rawValue)_\(index)"
                let point = CangyunWalkPoint(x: place.x, distance: place.distance)
                let saved = CangyunWalkCheckpoint(route: id, point: point, facing: place.yaw)
                var stage = try WorldStage(route: route, checkpoint: saved, clips: LegacyLocomotion.walkOnly(), settings: .init())
                var look = InputFrame(context: .world, device: .keyboardMouse)
                look.lookRadians.y = place.pitch
                _ = try stage.advance(look, frameSeconds: 1.0 / 60, directive: roaming)
                if stage.performance.age != nil {
                    let elapsed: Double = switch id {
                    case .northGate: max(0.5, Double(place.distance - 4.5) * 0.46)
                    case .zhongzhou: min(6.4, Double(place.distance + 20) * 0.42)
                    case .coliseum:
                        switch index {
                        case 6: 0.43
                        case 7: 1.623
                        case 8: 2.163
                        case 9: 0.39
                        case 10: 3.817
                        case 11: 4.431
                        default: 6.417
                        }
                    case .heavenGate:
                        switch index {
                        case 6: 1.294
                        case 7: 3.66
                        case 8: 4.161
                        default: min(12.0, max(0, Double(place.distance + 2.74)*0.491))
                        }
                    case .thunderPrison:
                        switch index {
                        case 6: 5.62
                        case 9: 1.881
                        default: min(6.5, max(0, Double(place.distance + 14.8)*0.51))
                        }
                    case .tigerSpire:
                        switch index {
                        case 10: 5.61
                        case 11: 6.44
                        case 12: 7.02
                        default: max(0.1, Double(place.distance - 10.81)*0.61)
                        }
                    case .gale:
                        switch index {
                        case 4: 3.71
                        case 5: 4.16
                        case 7: 7.48
                        case 8: 7.66
                        default: min(9.5, max(0, Double(place.distance + 7) * 0.514))
                        }
                    case .daluo: 2.9
                    case .seaPalace: min(5.2, Double(place.distance - 1.7) * 0.31)
                    default:
                        if let cue = ChapterPerformance.cue(for: id), cue.action == .sequence {
                            min(Double(cue.duration), 0.27 + Double(place.distance - cue.range.lowerBound) * 0.51)
                        } else {
                            0.74
                        }
                    }
                    for _ in 0..<Int(30 * elapsed) {
                        _ = try stage.advance(InputFrame(context: .world), frameSeconds: 1.0 / 30, directive: roaming)
                    }
                }
                let time = 2.7 + Double(index)
                let figure = stage.prepareCharacter(in: state, time: time, seconds: 1.0 / 60)
                var light = state.godRayState
                light.enabled = false
                let frame = WorldFrame(
                    ordinal: index + 1, interval: 1.0 / 60, ambienceSeconds: 1.0 / 60, ambienceTime: time,
                    figure: figure,
                    camera: stage.shown.camera, projection: .outdoor, scene: scene, godRays: light, reduceMotion: false,
                    performance: stage.performance)
                if id.isObserver { XCTAssertTrue(stage.shown.camera.atEyeLevel) }
                XCTAssertEqual(frame.showsTraveller, !stage.shown.camera.atEyeLevel)
                XCTAssertEqual(frame.showsHeroine, id.needsHeroine && (!stage.shown.camera.atEyeLevel || id.hasIndependentHeroine))
                let visible = try present(frame, label, nil)
                if id == .swordMist && (index == 2 || index == 6) {
                    let previous = state.ssaoEnabled
                    defer { state.ssaoEnabled = previous }
                    XCTAssertTrue(previous)
                    state.ssaoEnabled = false
                    let control = try present(frame, "MistWithoutAO_\(index)", nil)
                    // In the upper grove beyond the fog, depth edges of
                    // branches must not appear as black contours in air.
                    var changed = 0
                    for row in 4..<30 {
                        for column in 8..<152 {
                            let pixel = (160 * row + column) * 4
                            if abs(Int(visible[pixel]) - Int(control[pixel])) >= 3 { changed += 1 }
                        }
                    }
                    print("Fog bank · view", index, "· occlusion differences", changed)
                    if index == 2 {
                        XCTAssertLessThan(changed, 5)
                    } else {
                        // The same tree cover is visible beyond the bank.
                        XCTAssertGreaterThan(changed, 20)
                    }
                }
            }
        }
        if let cue = ChapterPerformance.cue(for: id) {
            try verifyChange(cue, scene: scene, state: state, route: route, present: present)
        }
        if let output = ProcessInfo.processInfo.environment["DFC_RECORD_WALKS"],
           let plan = Self.sequences[id] {
            try record(plan, scene: scene, route: route, state: state, directory: URL(fileURLWithPath: output),
                       present: present)
        }
    }

    private typealias Present = (WorldFrame, String, URL?) throws -> [UInt8]

    /// Freeze the sun, camera, wind, foliage, player and post-processing clock.
    /// An identical frame must repeat, while changing the event alone must
    /// leave a visible difference. A moving sky cannot make this pass.
    private static let closeUps: [CangyunWalkRoute.ID: (View, Float)] = [
        .vault: ((0.43, 20.19, -0.181, -0.286), 3.48),
        .tigerSword: ((-0.411, 24.37, 0.163, -0.092), 4.1),
        .peachIsle: ((-0.028, 24.829, -0.163, -0.444), 3.63),
        .cloudKiosk: ((0.39, 19.11, -0.571, -0.371), 4.71),
        .swordMist: ((-1.082, 30.428, 0.225, -0.163), 4.447),
        .skyBarge: ((-0.74, -1.117, -0.69, -0.061), 2.441),
        .gale: ((-0.63, 0.04, -0.232, 0.146), 3.481),
        .tigerSpire: ((-0.119, 16.39, 0, 0.146), 4.633),
        .demonTower: ((0.08, 12.66, 0, 0.16), 3.113),
        .thunderBasin: ((1.113, 5.78, 0.667, -0.113), 3.816),
        .undercourt: ((-0.832, 19.29, 0.549, -0.142), 1.351),
        .thunderPrison: ((-2.07, -12.526, -0.627, -0.113), 4.111),
        .farewell: ((-1.236, -25.791, -0.143, -0.173), 3.69),
        .kunlunPeak: ((0.07, 21.346, 0.14, 0.229), 4.631),
        .heavenGate: ((-1.79, 1.371, -0.904, -0.231), 3.661),
        .coliseum: ((2.688, 6.067, 0.839, -0.127), 2.217),
        .zhenwu: ((-0.161, 15.611, 0.011, -0.084), 2.91),
    ]

    private func verifyChange(_ cue: ChapterPerformance.Cue, scene: CangyunRuntimeScene, state: RenderState,
                              route: CangyunWalkRoute, present: Present) throws {
        let plan: (View, Float) = switch cue.action {
        case .impact: ((0, 12.3, 0, 0.12), 0.58)
        case .restoration: ((0, 9, 0, 0.32), 6.93)
        case .convergence: ((0, -16, 0.04, 0.24), 6.36)
        case .shatter: ((0.39, 3.41, 0, 0.52), 2.93)
        case .assay: ((0.03, 35.23, 0.31, -0.32), 3.25)
        case .sequence: try XCTUnwrap(Self.closeUps[route.id])
        }
        var stage = try placed(plan.0, on: route)
        let settled = stage.shown
        let rider = stage.prepareCharacter(in: state, time: 4, seconds: 1.0/60)
        var light = state.godRayState
        light.enabled = false
        func snapshot(_ n: Int, _ label: String) throws -> [UInt8] {
            try autoreleasepool {
                let frame = WorldFrame(ordinal: 100+n, interval: 1.0 / 60, ambienceSeconds: 0, ambienceTime: 4,
                                       figure: rider, camera: settled.camera,
                                       projection: .outdoor, scene: scene, godRays: light, reduceMotion: false,
                                       performance: stage.performance)
                return try present(frame, "Event_\(route.id.rawValue)_\(label)", nil)
            }
        }
        XCTAssertEqual(stage.performance.age, 0)
        let first = try snapshot(0, "start")
        let repeatFirst = try snapshot(1, "repeat")
        if route.id == .tigerSpire || route.id == .demonTower {
            // Stable central crop of the fixed action camera, in display RGB.
            // Counting differences alone did not detect a white material override.
            var warm = 0, energy = 0
            let centre = 61..<99
            let height = 27..<70
            for row in height {
                for column in centre {
                    let offset = (row * 160 + column) * 4
                    let r = Int(first[offset]), g = Int(first[offset+1]), b = Int(first[offset+2])
                    if r > b+47 && g > b+11 { warm += 1 }
                    energy += r+g+b
                }
            }
            let mean = Double(energy) / Double(3 * centre.count * height.count)
            print("Coat", route.id.rawValue, "· gold", warm, "· mean", mean)
            if route.id == .tigerSpire { XCTAssertGreaterThan(warm, 120, "Missing ochre stripes") }
            else { XCTAssertLessThan(mean, 83, "Black host bleached by guard hair tint") }
        }
        let reduced = stage.performance.phase(reduceMotion: true)
        for _ in 0..<Int(30 * plan.1) {
            _ = try stage.advance(InputFrame(context: .world), frameSeconds: 1.0 / 30, directive: roaming)
        }
        XCTAssertEqual(stage.performance.phase(reduceMotion: true), reduced)
        let played = try snapshot(2, "played")
        func changed(_ a: [UInt8], _ b: [UInt8]) -> Int {
            zip(a,b).reduce(0) { $0 + (abs(Int($1.0) - Int($1.1)) >= 3 ? 1 : 0) }
        }
        let noise = changed(first, repeatFirst)
        let action = changed(repeatFirst, played)
        print("Spatial cue \(route.id.rawValue) · controls \(noise), event \(action)")
        XCTAssertLessThan(noise, 9)
        XCTAssertGreaterThan(action, max(18, 10*noise), "Invisible \(cue.action)")
    }

    private func placed(_ pose: View, on route: CangyunWalkRoute) throws -> WorldStage {
        let point = CangyunWalkPoint(x: pose.x, distance: pose.distance)
        let checkpoint = CangyunWalkCheckpoint(route: route.id, point: point, facing: pose.yaw)
        var stage = try WorldStage(route: route, checkpoint: checkpoint, clips: LegacyLocomotion.walkOnly(),
                                   settings: PlaySettings(autoRecentre: false))
        var look = InputFrame(context: .world)
        look.lookRadians.y = pose.pitch
        _ = try stage.advance(look, frameSeconds: 1.0/60, directive: roaming)
        return stage
    }

    private struct Sequence {
        let start: View
        let seconds: Int
        let walk: ClosedRange<Double>
    }

    /// Optional high-frame-count evidence uses the very same presentation
    /// pass as the assertions. No pre-rendered stills or camera interpolation.
    private static let sequences: [CangyunWalkRoute.ID: Sequence] = [
        .wanqing: Sequence(start: (0, -6, 0, -0.11), seconds: 7, walk: 0.12...6.1),
        .qingyun: Sequence(start: (0, 9.8, 0, 0.1), seconds: 6, walk: 0...2.3),
        .jiange: Sequence(start: (-4.63, -44.9, 0, 0.085), seconds: 9, walk: 0...8.9),
        .wetland: Sequence(start: (0, -5, 0, 0.014), seconds: 8, walk: 0...7.9),
        .zhongzhou: Sequence(start: (0, -19, 0.03, 0.27), seconds: 8, walk: 0.13...7.85),
        .youdu: Sequence(start: (1.591, 26.68, 0.18, 0.054), seconds: 5, walk: 0...3.31),
        .northGate: Sequence(start: (0.17, 5.1, 0, 0.296), seconds: 8, walk: 0...5.2),
        .wedding: Sequence(start: (0, -19.87, 0, -0.039), seconds: 9, walk: 0.4...8.7),
        .canglan: Sequence(start: (0, -3, -0.46, 0.03), seconds: 7, walk: 0.21...3.14),
        .fireBridge: Sequence(start: (0, -17, 0, 0.031), seconds: 8, walk: 0...7.86),
        .seaPalace: Sequence(start: (0.39, 3.41, 0, 0.52), seconds: 6, walk: 0.56...1.47),
        .zhenwu: Sequence(start: (-0.129, 10.82, 0.031, -0.067), seconds: 6, walk: 0.21...3.81),
        .peachIsle: Sequence(start: (-0.041, 23.839, -0.076, -0.362), seconds: 6, walk: 0.09...0.75),
        .swordMist: Sequence(start: (0.63, -1.79, 0.016, 0.012), seconds: 11, walk: 0.01...10.51),
        .gale: Sequence(start: (-0.4, -4.61, -0.056, 0.165), seconds: 11, walk: 0.02...7.17),
        .tigerSpire: Sequence(start: (0.03, 14.61, 0, 0.137), seconds: 9, walk: 0.2...1.7),
        .demonTower: Sequence(start: (0.19, 5.29, 0, 0.129), seconds: 9, walk: 0.2...4.3),
        .thunderBasin: Sequence(start: (0.17, 0.19, 0.46, -0.077), seconds: 7, walk: 0.1...3.09),
        .undercourt: Sequence(start: (-0.767, 14.37, 0.283, -0.099), seconds: 6, walk: 0.12...2.77),
        .thunderPrison: Sequence(start: (-1.017, -15.041, -0.661, -0.133), seconds: 7, walk: 0.03...0.732),
        .farewell: Sequence(start: (0, -30.121, -0.021, -0.119), seconds: 7, walk: 0.1...3.52),
        .kunlunPeak: Sequence(start: (0, 12.579, 0.049, 0.267), seconds: 9, walk: 0.11...6.48),
        .heavenGate: Sequence(start: (-1.339, -3.071, -0.53, -0.141), seconds: 6, walk: 0.14...1.814),
        .coliseum: Sequence(start: (1.168, 3.911, 0.764, -0.101), seconds: 7, walk: 0.13...0.703),
        .daluo: Sequence(start: (0, 29.41, 0, -0.108), seconds: 7, walk: 0.16...4.03)
    ]

    private func record(_ plan: Sequence, scene: CangyunRuntimeScene, route: CangyunWalkRoute,
                        state: RenderState, directory: URL, present: Present) throws {
        let output = directory.appendingPathComponent(route.id.rawValue)
        try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
        var stage = try placed(plan.start, on: route)
        let seconds = 1.0/24
        for index in 0..<(plan.seconds * 24) {
            try autoreleasepool {
                let t = Double(index) * seconds
                var input = InputFrame(context: .world)
                if plan.walk.contains(t) {
                    input.move = [0, 1]
                    input.down = [.moveForward]
                }
                let shown = try stage.advance(input, frameSeconds: seconds, directive: roaming)
                state.update(dt: Float(seconds))
                let figure = stage.prepareCharacter(in: state, time: t, seconds: Float(seconds))
                var light = state.godRayState
                light.enabled = false
                let frame = WorldFrame(ordinal: 200+index, interval: seconds, ambienceSeconds: Float(seconds),
                                       ambienceTime: t, figure: figure,
                                       camera: shown.camera, projection: .outdoor, scene: scene, godRays: light,
                                       reduceMotion: false, performance: stage.performance)
                let file = output.appendingPathComponent(String(format: "%04d.jpg", index))
                _ = try present(frame, file.lastPathComponent, file)
            }
        }
    }
}
