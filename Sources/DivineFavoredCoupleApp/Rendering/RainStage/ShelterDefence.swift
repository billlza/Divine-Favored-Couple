import AppKit
import SceneKit
import simd

/// The table, stool and contact points live in the Z-up Blender set.
/// Camera and performance targets are in the unscaled, Y-up chapter.
final class ShelterDefence {
    typealias Point = RetreatPath.Point
    typealias Path = RetreatPath
    typealias Shot = (eye: Point, aim: Point, lens: Float)

    static let cut: Float = 6.38
    private let table, stool, southWall: SCNNode
    private let tableRest, stoolRest: Point
    private let scale: Float
    private let assault: WolfAssault
    private let windowLamp, doorLamp: Lantern

    /// The old bamboo frames and silk tassels hang on unequal cords.
    /// Keep each top fastening still in the Z-up model as the light moves.
    private struct Lantern {
        let node: SCNNode
        let rest: simd_float4x4
        let cord: Point
        let frequency: Float

        init(_ node: SCNNode) throws {
            self.node = node
            rest = node.simdTransform
            // Both indoor hangers terminate at the same roof beam.
            let length = 2.55 - node.simdPosition.z
            guard (0.7...1.1).contains(length) else { throw StageAssetError.missing("竹灯吊绳") }
            cord = Point(0, 0, length)
            frequency = sqrt(9.81 / length)
        }

        func sample(_ time: Float, atDoor: Bool) {
            func recoil(_ hit: Float) -> Float {
                let age = max(0, time - hit)
                return exp(-0.47 * age) * sin(frequency * age)
            }
            let pressure = 0.064 * recoil(Path.shut) + 0.105 * recoil(Path.doorStrike)
            let gust = 0.107 * recoil(Path.windowStrike) + 0.054 * recoil(Path.lastStrike)
            let still = 1 - Path.ease(time, RefugePath.arrive, Path.rest)
            let swing = Path.pitch(still * gust * (atDoor ? 0.3 : 1))
                * Path.yaw(still * pressure * (atDoor ? 1 : 0.28))
            var aroundBeam = simd_float4x4(swing)
            aroundBeam.columns.3 = SIMD4(cord - swing.act(cord), 1)
            node.simdTransform = rest * aroundBeam
        }
    }

    var lampPosition: Point { doorLamp.node.simdWorldPosition }

    init(_ set: RainSet) throws {
        southWall = try set.required("SouthBoards")
        windowLamp = try Lantern(set.required("BambooLamp"))
        doorLamp = try Lantern(set.required("BambooLamp_001"))
        assault = try WolfAssault(set)
        table = try set.required("ServingTable")
        stool = try set.required("ElmStool")
        tableRest = table.simdPosition
        stoolRest = stool.simdPosition
        scale = set.stage.metresPerUnit
    }

    private func placeFurniture(_ fraction: Float) {
        // The stool was put away under the near end after supper. It stays
        // put when she pulls the heavier piece towards the barred door.
        stool.simdPosition = stoolRest + Point(0, -0.82, 0)
        table.simdPosition = tableRest + Point(0.264, -0.502, 0) * fraction
    }

    func reset(afterAttack: Bool) {
        southWall.isHidden = true
        windowLamp.node.simdTransform = windowLamp.rest
        doorLamp.node.simdTransform = doorLamp.rest
        assault.reset()
        if afterAttack {
            placeFurniture(1)
        } else {
            table.simdPosition = tableRest
            stool.simdPosition = stoolRest
        }
    }

    func tableGrips(at t: Float, body: Path.Pose) -> (left: Point, right: Point) {
        placeFurniture(Path.dragging(t))
        let arrive = sin(.pi * Path.ease(t, 6.30, Path.grip))
        let leave = sin(.pi * Path.ease(t, Path.recoil, 8.91))
        let height: Float = 0.696 + 0.12 * arrive + 0.19 * leave
        func grip(_ z: Float, depth: Float) -> Point {
            return body.local(table.simdConvertPosition(Point(0.838, -z, height - depth), to: nil) / scale)
        }
        return (grip(0.621, depth: 0.0023), grip(0.266, depth: 0.0058))
    }

    func stage(_ t: Float) {
        // Earlier low angles borrow the space behind the fourth wall.
        // Restore it before the camera turns to face the aisle.
        southWall.isHidden = t < WindowSalute.watch
        windowLamp.sample(t, atDoor: false)
        doorLamp.sample(t, atDoor: true)
        assault.stage(t)
    }

    func camera(at t: Float) -> Shot? {
        guard t >= Self.cut, t < WindowSalute.watch else { return nil }
        if t < 8.72 {
            let shift = Path.dragging(t)
            return (Point(-0.49, 1.013, 1.74) + shift * Point(0.42, -0.06, 0.20),
                    Point(1.20, 0.92, 0.46) + shift * Point(0.26, -0.04, 0.47), 31)
        }
        if t < 10.68 {
            let pan = Path.ease(t, 8.74, 10.65)
            return (Point(0.013, 1.47, 1.97), Point(1.43 - 2.02 * pan, 0.94, 0.22 - 0.61 * pan), 21.5)
        }
        if t < 10.97 {
            return (Point(0.89, 1.38, 1.24), Point(-0.686, 1.24, -0.262), 37)
        }
        if t < 12.34 {
            return (Point(7.09, 2.40, 0.20), Point(3.11, 0.90, -0.34), 28)
        }
        if t < 14.01 {
            let move = Path.ease(t, 12.34, 13.61)
            return (Point(-0.35, 1.19, -4.17) + Point(-0.20, 0.04, -0.07) * move,
                    Point(-0.527, 1.14, -1.766), 21.5)
        }
        if t < Path.pursuit + 0.20 {
            return (Point(3.71, 1.235, -1.56), Point(5.19, 0.95, -2.36), 32)
        }
        let chase = Path.ease(t, Path.pursuit + 0.20, Path.lastStrike)
        return (Point(3.42, 1.12, -4.44) + Point(-0.06, 0.26, 0.12) * chase,
                Point(5.91, 1.02, -3.19) + Point(-0.16, -0.16, -1.66) * chase, 22.0 + 2 * chase)
    }
}
