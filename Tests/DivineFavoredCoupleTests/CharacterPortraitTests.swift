import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp
@testable import GameKernel

extension CharacterNativeRuntimeTests {
    /// Follow both eyelid margins through the actual Metal vertex path. Testing the
    /// open and closed endpoints alone misses a cap of iris above the moving lid.
    func testLidsClearTheCorneaOnClosingAndOpening() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: CharacterNativePackage.loadBundled(device: device))
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        func aperture(_ time: Double, _ name: String, checkEdge: Bool) throws -> Int {
            renderer.update(time: time, seconds: 0, traveller: stage.shown.traveller, gaze: stage.shown.gaze)
            let mask = try capture(renderer, device: device, eye: [0.009, 1.553, -0.229], target: [0, 1.545, -0.082],
                                   name: "Lids_" + name, eyeMask: true)
            return try opening(in: mask, checkEdge: checkEdge)
        }
        let open = try aperture(2.51, "open", checkEdge: false)
        let middle = try aperture(2.565, "closing", checkEdge: true)
        let narrow = try aperture(2.58, "narrow", checkEdge: true)
        let closed = try aperture(2.625, "shut", checkEdge: false)
        let returning = try aperture(2.72, "opening", checkEdge: true)
        XCTAssertGreaterThan(open, 30_000)
        XCTAssertTrue((0.40...0.53).contains(Double(middle) / Double(open)))
        XCTAssertTrue((0.12...0.23).contains(Double(narrow) / Double(open)))
        XCTAssertEqual(closed, 0)
        XCTAssertEqual(Double(returning), Double(middle), accuracy: Double(open) * 0.01)
    }

    private func opening(in mask: [UInt8], checkEdge: Bool) throws -> Int {
        var top = Array(repeating: 1000, count: 1200)
        var visible = 0
        for i in stride(from: 0, to: mask.count, by: 4) where mask[i] == 255 {
            let column = (i / 4) % 1200
            top[column] = min(top[column], i / (4 * 1200))
            visible += 1
        }
        if checkEdge {
            for columns in [0..<600, 600..<1200] {
                let edge = top[columns].filter { $0 < 1000 }
                XCTAssertGreaterThan(edge.count, 170, "Missing eye")
                // Between the two shoulders of a half-closed lid there should be
                // only a slight arch. The old chord let a 28-pixel dome protrude.
                let inner = edge.dropFirst(edge.count / 4).dropLast(edge.count / 5)
                let left = Double(try XCTUnwrap(inner.first))
                let right = Double(try XCTUnwrap(inner.last))
                let overshoot = inner.enumerated().map { i, y in
                    left + (right - left) * Double(i) / Double(inner.count - 1) - Double(y)
                }
                XCTAssertLessThan(try XCTUnwrap(overshoot.max()), 7)
            }
        }
        return visible
    }

    func testKeyShadowKeepsTheFringeOffTheLowerCheek() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: CharacterNativePackage.loadBundled(device: device))
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        renderer.update(time: 0, seconds: 0, traveller: stage.shown.traveller, gaze: stage.shown.gaze)
        func draw(_ strength: Float) throws -> [UInt8] {
            try capture(renderer, device: device, eye: [0.009, 1.553, -0.229], target: [0, 1.545, -0.082],
                        name: "Cheek_\(strength)", shadowStrength: strength)
        }
        let lit = try draw(0.65)
        let reference = try draw(0)
        func shadowed(_ columns: Range<Int>, _ rows: Range<Int>) -> Int {
            var count = 0
            for y in rows {
                for x in columns {
                    let i = offset(x, y)
                    if (0..<3).contains(where: { Int(reference[i + $0]) - Int(lit[i + $0]) > 1 }) { count += 1 }
                }
            }
            return count
        }
        // The bangs still cast a shadow. The unobstructed cheek should not
        // accumulate parallel bands from neighbouring depth taps on the same surface.
        XCTAssertGreaterThan(shadowed(160..<1000, 120..<345), 100_000)
        XCTAssertLessThan(shadowed(179..<391, 706..<871), 2_000)
    }

    /// Re-submit the same pose with a different camera in between. Semi-transparent
    /// locks expose the skirt and other locks. None of those layers may change
    /// its mip level according to which neighbouring fragments happened to run.
    func testAStationaryBackViewKeepsTheSameStrandsAndCloth() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: CharacterNativePackage.loadBundled(device: device))
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        renderer.update(time: 0, seconds: 0, traveller: stage.shown.traveller, gaze: stage.shown.gaze)
        func back(_ name: String) throws -> [UInt8] {
            try capture(renderer, device: device, eye: [0, 1.08, 3], target: [0, 0.92, 0], name: name)
        }
        let first = try back("Hair_still")
        let side = try capture(renderer, device: device, eye: [1.7, 1.4, 2.1], target: [0, 1.1, 0], name: "Hair_turn")
        XCTAssertFalse(first.elementsEqual(side))
        let returned = try back("Hair_return")
        let held = try back("Hair_held")
        XCTAssertTrue(first.elementsEqual(returned), "The original camera changed after a turn")
        XCTAssertTrue(returned.elementsEqual(held), "The hair shimmers with the camera and pose held still")
    }

    /// Fixed 1200 × 1000 views at the entrance, including the real sky map and both shadow passes.
    /// The centre of the curtain should show fine variation across the fibres without reproducing
    /// the hard horizon of the sky map. The forehead should appear only between the tapered ends.
    func testOutdoorHairInMorningLight() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let renderer = try Character3DRenderer(device: device, asset: CharacterNativePackage.loadBundled(device: device))
        let road = try CangyunRuntimeScene.load(.pingxi, device: device)
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        let foot = stage.simulation.motor.position
        renderer.modelMatrix.columns.3 = SIMD4(foot, 1)
        renderer.update(time: 0, seconds: 0, traveller: stage.shown.traveller, gaze: stage.shown.gaze)
        let back = try capture(renderer, device: device, eye: foot + SIMD3(-0.056, 1.568, 1.06),
                               target: foot + SIMD3(0, 1.363, 0), name: "Pingxi_hair", scene: road)
        let front = try capture(renderer, device: device, eye: foot + SIMD3(0.041, 1.54, -0.61),
                                target: foot + SIMD3(0, 1.485, 0), name: "Pingxi_fringe", scene: road)
        try checkCurtain(back)
        checkForelocksAndEyes(front)
        checkSkinAndLips(front)
        let temple = try capture(renderer, device: device, eye: foot + SIMD3(-0.215, 1.522, -0.328),
                                 target: foot + SIMD3(0, 1.562, 0), name: "Pingxi_temple", scene: road)
        let cheek = try capture(renderer, device: device, eye: foot + SIMD3(0.54, 1.538, -0.29),
                                target: foot + SIMD3(0, 1.488, 0), name: "Pingxi_sidelocks", scene: road)
        checkSidelocks(temple, cheek)
        let profile = try capture(renderer, device: device, eye: foot + SIMD3(-0.63, 1.49, -0.014),
                                  target: foot + SIMD3(0, 1.488, 0), name: "Pingxi_profile", scene: road)
        // Almost edge-on, the fringe and the cap used to part above the sideburn.
        // Keep the ear and cheek in view to distinguish a covered seam from a hidden face.
        XCTAssertLessThan(skinPixels(profile, 405..<510, 238..<354), 24, "Exposed scalp above the temple")
        XCTAssertGreaterThan(skinPixels(profile, 535..<613, 427..<492), 1200, "Ear hidden behind the side lock")
    }

    /// The camera and regions below are calibrated to the BGRA target shared by the character tests.
    private func offset(_ x: Int, _ y: Int) -> Int { (y * 1200 + x) * 4 }

    private func skinPixels(_ image: [UInt8], _ columns: Range<Int>, _ rows: Range<Int>) -> Int {
        var exposed = 0
        for y in rows {
            for x in columns {
                let i = offset(x, y)
                let red = Int(image[i + 2])
                if red > 64 && red - Int(image[i]) > 22 { exposed += 1 }
            }
        }
        return exposed
    }

    private func checkSidelocks(_ temple: [UInt8], _ cheek: [UInt8]) {
        XCTAssertLessThan(skinPixels(temple, 628..<729, 252..<381), 48, "The swept and hanging locks part above the temple")

        // A nearly edge-on ribbon fragments into a dotted line on the cheek.
        // Count short, isolated dips in the red channel along the fall of the hair.
        func red(_ x: Int, _ y: Int) -> Int { Int(cheek[offset(x, y) + 2]) }
        var speckles = 0
        for y in 445..<526 {
            for x in 698..<728 {
                if min(red(x, y - 5), red(x, y + 5)) - red(x, y) > 11 { speckles += 1 }
            }
        }
        XCTAssertLessThan(speckles, 44, "Oblique wisps turn into dark speckles")
    }

    private func checkCurtain(_ back: [UInt8]) throws {
        let columns = 541..<660
        var across = 0.0
        let rows = (211..<417).map { y in
            let row = columns.map { x -> Double in
                let i = offset(x, y)
                return 0.2126 * Double(back[i + 2]) + 0.7152 * Double(back[i + 1]) + 0.0722 * Double(back[i])
            }
            for (a, b) in zip(row, row.dropFirst()) { across += abs(a - b) }
            return row.reduce(0, +) / Double(columns.count)
        }
        let jumps = zip(rows, rows.dropFirst(18)).map { abs($0 - $1) }
        XCTAssertLessThan(try XCTUnwrap(jumps.max()), 7, "A sharp horizontal band crosses the hair")
        XCTAssertGreaterThan(across / Double(rows.count * (columns.count - 1)), 0.7, "Lost individual strands")
    }

    private func checkForelocksAndEyes(_ front: [UInt8]) {
        func skinCount(_ rows: Range<Int>) -> Int {
            var count = 0
            for y in rows {
                for x in 502..<698 {
                    let i = offset(x, y)
                    if Int(front[i + 2]) - Int(front[i]) > 12 { count += 1 }
                }
            }
            return count
        }
        XCTAssertLessThan(skinCount(188..<257), 20, "Slits above the parting")
        XCTAssertGreaterThan(skinCount(283..<333), 1200, "The fringe has become an opaque strip")
        for eye in [516..<558, 666..<708] {
            var brightest: UInt8 = 0
            for y in 349..<376 {
                for x in eye { brightest = max(brightest, front[offset(x, y) + 1]) }
            }
            XCTAssertGreaterThan(brightest, 138, "Missing sky reflection in the eye at \(eye)")
        }
    }

    /// Interpolated normals near the silhouette may face slightly away from the viewer.
    /// Flipping them used to produce isolated white dots along the jaw and nostrils.
    private func checkSkinAndLips(_ front: [UInt8]) {
        func green(_ x: Int, _ y: Int) -> Int { Int(front[offset(x, y) + 1]) }
        func peak(_ columns: Range<Int>, _ rows: Range<Int>) -> Int {
            var largest = 0
            for y in rows {
                for x in columns {
                    let neighbours = max(green(x - 1, y), green(x + 1, y), green(x, y - 1), green(x, y + 1))
                    largest = max(largest, green(x, y) - neighbours)
                }
            }
            return largest
        }
        XCTAssertLessThan(peak(528..<694, 549..<592), 36, "Grazing highlights on the jaw")
        XCTAssertLessThan(peak(575..<662, 439..<468), 36, "Grazing highlights on the nostrils")

        // The lips are barely parted in the first idle pose. The enamel seen through
        // that narrow opening should take the warm shade of the surrounding tissue.
        var brightNeutral = 0
        for y in 504..<519 {
            for x in 580..<651 {
                let red = Int(front[offset(x, y) + 2])
                let g = green(x, y)
                if g > 48 && red - g < 14 { brightNeutral += 1 }
            }
        }
        XCTAssertLessThan(brightNeutral, 5, "The mouth contains an exposed white line")
    }
}
