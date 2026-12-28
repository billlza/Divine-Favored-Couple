import Foundation
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

final class JourneyPhoneTests: XCTestCase {
    func testRewardStatusIsAPortraitStripAndRequiresWorkingChineseText() throws {
        let screen = JourneyPhone.reward
        let pages = screen.cards
        XCTAssertEqual(pages.map(\.title), ["体感雨衣", "体感雨衣", "神游太虚"])
        XCTAssertEqual(pages.map(\.mark), [.coat, .thread, .stars])
        XCTAssertEqual(pages[1].detail, "已销毁")
        XCTAssertTrue(pages[2].heading.contains("105"))
        XCTAssertTrue(pages[2].detail.contains("100"))
        let image = try screen.render()
        XCTAssertEqual(image.width, JourneyPhone.width * pages.count)
        XCTAssertEqual(image.height, JourneyPhone.width * 2)
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let texture = try screen.texture(loader: MTKTextureLoader(device: device))
        XCTAssertEqual(texture.width, image.width)
        XCTAssertEqual(texture.height, image.height)
        XCTAssertGreaterThan(texture.mipmapLevelCount, 1)
        XCTAssertTrue(texture.usage.contains(.shaderRead))
        XCTAssertTrue([.rgba8Unorm_srgb, .bgra8Unorm_srgb].contains(texture.pixelFormat))
    }

    func testBackpackCardsFollowTheTransferWithoutChangingTheRewardPages() throws {
        let card = JourneyPhone.pocket
        XCTAssertEqual(card.cards.map(\.mark), [.closed, .opening, .empty])
        XCTAssertEqual(card.cards.map(\.detail), ["尚未收纳", "已收纳", "已取出"])
        let image = try card.render()
        let initial = try JourneyPhone.reward.render()
        XCTAssertEqual(image.width, initial.width)
        XCTAssertEqual(image.height, initial.height)
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let texture = try card.texture(loader: MTKTextureLoader(device: device))
        XCTAssertEqual(texture.mipmapLevelCount, 11)
        XCTAssertEqual(texture.width, 3 * JourneyPhone.width)
        XCTAssertEqual(texture.height, JourneyPhone.height)
        XCTAssertTrue([.rgba8Unorm_srgb, .bgra8Unorm_srgb].contains(texture.pixelFormat))
    }

    func testGlassHasOneContinuousFaceAndFacesTheReader() {
        func valid(_ indices: [UInt32], mirror: Bool = false, depth: Float = 0.18) -> Bool {
            var points = [Float]()
            for v: Float in [0, 1] {
                for u: Float in [0, 1] {
                    points += [4 - u * 0.09, 1, 2 - v * depth, 0, mirror ? 1 - u : u, v, 0, 1, 0, 0]
                }
            }
            return WalkVertexLayout.painted.validPhone(vertices: points.withUnsafeBytes { Data($0) },
                indices: indices.withUnsafeBytes { Data($0) }, range: indices.indices)
        }
        let face: [UInt32] = [0, 2, 3, 0, 3, 1]
        XCTAssertTrue(valid(face))
        XCTAssertTrue(valid([0, 2, 1, 1, 2, 3]))
        XCTAssertFalse(valid(face, mirror: true))
        XCTAssertFalse(valid(face, depth: 0.16))
        XCTAssertFalse(valid([0, 2, 3, 0, 1, 3]))
        XCTAssertFalse(valid([0, 2, 3, 1, 2, 3]))
        XCTAssertFalse(valid([0, 3, 1, 0, 3, 1]))
        XCTAssertFalse(valid([0, 2, 4, 0, 3, 1]))
        XCTAssertFalse(valid([0, 2, 3]))
    }
}
