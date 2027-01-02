import GameKernel
import XCTest

final class JourneyReadingTests: XCTestCase {
    private func matches(_ input: String) -> [CangyunWalkRoute.ID] {
        CangyunJourney.search(input).map(\.walkingRoute)
    }

    func testPrintedNumbersSelectBothEditionsButAPageSelectsItsOwnScene() throws {
        let pages = CangyunJourney.search(" 第 ２９４ 章 ")
        XCTAssertEqual(pages.map(\.walkingRoute), [.auction, .spiritSight])
        let auction = try XCTUnwrap(pages.first)
        let sight = try XCTUnwrap(pages.last)
        XCTAssertEqual(auction.primary.title, "第 294 章 · 第 1 篇")
        XCTAssertEqual(sight.primary.title, "第 294 章 · 第 2 篇")
        XCTAssertEqual(matches("7480100072932246041"), [.auction])
        XCTAssertEqual(matches("https://fanqienovel.com/reader/7480154468563042841"), [.spiritSight])
        XCTAssertTrue(matches("https://example.com/reader/7480154468563042841").isEmpty)
        XCTAssertTrue(matches("https://fanqienovel.com/reader/748015446856304284").isEmpty)
    }

    func testLookupsUseExactCitationsIncludingAnotherStopsPrimaryPage() throws {
        let boat = try XCTUnwrap(CangyunJourney.search("飞舟 王守一").first)
        XCTAssertEqual(boat.walkingRoute, .greyOmen)
        XCTAssertEqual(boat.readings.map(\.number), [374, 375, 376])
        XCTAssertEqual(boat.source, boat.primary.url)
        XCTAssertEqual(matches("第375章"), [.greyOmen])
        for query in ["376", "7490227595376607769", "https://fanqienovel.com/reader/7490227595376607769"] {
            XCTAssertEqual(matches(query), [.greyOmen, .skyBarge], query)
        }
        XCTAssertEqual(matches(" 583 章 "), [.pingxiFlight, .pingxi])
        XCTAssertEqual(matches("王守一 李清然"), matches("李清然　王守一"))
    }

    func testDisplayedRangeDoesNotInventAnUncitedPage() {
        XCTAssertTrue(matches("2").contains(.wanqing))
        XCTAssertFalse(matches("3").contains(.wanqing))
        XCTAssertTrue(matches("4").contains(.wanqing))
        XCTAssertTrue(matches("915").allSatisfy { $0 != .coliseum })
        XCTAssertTrue(matches("999999999999999999999999999").isEmpty)
        XCTAssertTrue(matches("99999").isEmpty)
        XCTAssertEqual(CangyunJourney.search("  \n　"), CangyunJourney.stops)
    }

    func testEverySourceKeepsItsWholeAddressAndTheOrderOfTheAtlas() {
        var index = [String: [CangyunWalkRoute.ID]]()
        for stop in CangyunJourney.stops {
            XCTAssertEqual(Set(stop.readings.map(\.id)).count, stop.readings.count)
            for page in stop.readings {
                let address = "https://fanqienovel.com/reader/" + String(page.id)
                XCTAssertEqual(page.url.absoluteString, address)
                index[address, default: []].append(stop.walkingRoute)
            }
        }
        for (url, order) in index {
            XCTAssertEqual(matches(url), order, url)
        }
    }
}
