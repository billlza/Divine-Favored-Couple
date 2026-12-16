import SceneKit

/// The same stage serves the unopened parcel, the one-time reach and the static keepsake.
final class GiftDelivery {
    private static let motionKey = "taking-gift"
    private let wrapped, opened, hand: SCNNode
    private let approach: SCNAnimation
    let doorEdge: SIMD3<Float>

    init(in set: RainSet) throws {
        wrapped = try set.required("Wrapped")
        opened = try set.required("Opened")
        hand = try set.required("Reaching")
        doorEdge = try set.required("OpenDoor").simdWorldPosition
        // SceneKit loads the USD transform with the scene's looping policy.
        // Take ownership before the stage is attached to the view.
        guard hand.parent === opened, hand.animationKeys == ["transform"],
              let clip = hand.animationPlayer(forKey: "transform")?.animation,
              clip.duration.isFinite, clip.duration > 0 else { throw StageAssetError.missing("伸手取信物") }
        approach = clip
        hand.removeAnimation(forKey: "transform")
        hand.isHidden = true
        approach.repeatCount = 1
        approach.isRemovedOnCompletion = true
    }

    func stage(_ moment: RentalMoment, after previous: RentalMoment?, reducedMotion: Bool) {
        wrapped.isHidden = moment != .landing
        opened.isHidden = moment == .landing
        guard moment == .parcel, !reducedMotion else {
            hand.removeAction(forKey: Self.motionKey)
            hand.removeAnimation(forKey: Self.motionKey)
            hand.isHidden = true
            return
        }
        guard previous == .landing else { return }
        hand.isHidden = false
        hand.addAnimation(approach, forKey: Self.motionKey)
        // Follow the presentation clock even during pause or offscreen replay. Removing the imported
        // animation alone would restore the visible first pose outside the original camera's frustum.
        hand.runAction(.sequence([.wait(duration: approach.duration), .hide()]), forKey: Self.motionKey)
    }
}
