import XCTest
@testable import GameKernel

final class CoreLogicTests: XCTestCase {
    func testShopUsesCouponsWhenPreferred() async throws {
        var wallet = Wallet(merit: MeritState(gongde: 0, cap: 50, daily: 100), coupons: 100, vipRate: 1.0)
        let shop = ShopService()

        let result = await shop.purchase(cost: 30, preferCoupons: true, wallet: &wallet)

        guard case .success(let spentG, let spentCoupons, _) = result else {
            return XCTFail("Expected success, got \(result)")
        }
        XCTAssertEqual(spentG, 0, accuracy: 0.0001)
        XCTAssertEqual(spentCoupons, 30, accuracy: 0.0001)
        XCTAssertEqual(wallet.merit.gongde, 0)
    }

    func testAuguryBacklashClamp() {
        var backlash = BacklashState(points: 10)
        XCTAssertEqual(backlash.luckPenalty, 30, accuracy: 0.0001)

        let baseLuck = LuckScore(clamped: 20)  // value = 20000 milli
        let effective = backlash.effectiveLuck(baseLuck: baseLuck)
        XCTAssertEqual(effective.value, -10000)  // (20-30) * 1000 = -10000

        backlash.cleanse(by: 5)
        XCTAssertEqual(backlash.points, 5)
        XCTAssertLessThan(backlash.luckPenalty, 30)
    }

    func testDailyGrantBackwardDetection() async throws {
        let service = DailyRewardService(calendar: .current)
        var merit = MeritState(gongde: 0, cap: 1000, daily: 120)
        let now = Date()
        let mono = MonotonicClock.shared.now()

        _ = await service.attemptGrant(wallDate: now, monotonicInstant: mono, merit: &merit)
        let backward = await service.attemptGrant(wallDate: now.addingTimeInterval(-86_400), monotonicInstant: mono, merit: &merit)
        XCTAssertEqual(backward, .backwardTimeDetected)
    }

    func testGachaLegendaryHardPity() async throws {
        let config = GachaEngine.Config(
            rarities: [("common", 1.0), ("legendary", 0.0)],
            epicPity: 5,
            legendaryPity: 10,
            legendarySoftPityStart: 100,
            legendarySoftPitySlope: 0
        )
        let engine = GachaEngine(config: config, random: { _ in 0 })

        var legendaryFound = false
        for i in 1...10 {
            let result = await engine.singlePull()
            if result.rarity == "legendary" {
                legendaryFound = true
                XCTAssertGreaterThanOrEqual(i, 9)
                break
            }
        }
        XCTAssertTrue(legendaryFound, "Legendary should appear due to hard pity by the 10th pull.")
    }

    func testEventEngineS3LimitAndProtection() async throws {
        var reserve: Double = 200
        var y: Double = 150
        let engine = EventEngine(calendar: .current, severityProvider: { _ in .s3 })
        let luck = LuckScore(clamped: 0)
        let start = Date()

        // First S3 should consume reserve
        let first = await engine.rollEvent(wallDate: start, luck: luck, reserve: &reserve, yBuffer: &y)
        XCTAssertEqual(first.originalSeverity, .s3)
        XCTAssertTrue(first.preventedByProtection)
        XCTAssertLessThan(reserve, 200)
        XCTAssertNil(first.rescueDeadline)

        // Deplete protection to trigger rescue window
        reserve = 0
        y = 0

        // Next hour still within 24h -> downgraded to S2 and rescue window created
        let second = await engine.rollEvent(
            wallDate: start.addingTimeInterval(3600),
            luck: luck,
            reserve: &reserve,
            yBuffer: &y
        )
        XCTAssertEqual(second.originalSeverity, .s3)
        XCTAssertEqual(second.finalSeverity, .s2)
        XCTAssertNotNil(second.rescueDeadline)
    }

    func testConcealmentForcesDowngrade() async throws {
        let concealment = ConcealmentService()
        await concealment.activate(evasionMultiplier: 0.5, duration: nil)
        var reserve: Double = 0
        var y: Double = 0
        let engine = EventEngine(
            calendar: .current,
            concealment: concealment,
            randomDouble: { _ in 1.0 }, // force concealment check to trigger downgrade
            severityProvider: { _ in .s3 }
        )
        let result = await engine.rollEvent(
            wallDate: Date(),
            luck: LuckScore(clamped: 0),
            reserve: &reserve,
            yBuffer: &y
        )
        XCTAssertEqual(result.finalSeverity, EventSeverity.s1)
        XCTAssertTrue(result.concealmentApplied)
    }

    func testPaymentDebugToggle() async throws {
        let payment = PaymentDebugService(enabled: false)
        let blocked = await payment.process(amount: 10)
        switch blocked {
        case .blocked(let reason):
            XCTAssertEqual(reason, "debug-payment-disabled")
        default:
            XCTFail("Expected blocked")
        }
        await payment.setEnabled(true)
        let success = await payment.process(amount: 10)
        if case .blocked = success { XCTFail("Expected success") }
    }
}
