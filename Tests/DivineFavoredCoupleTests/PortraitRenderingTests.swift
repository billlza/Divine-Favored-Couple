import AppKit
import Metal
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class PortraitRenderingTests: XCTestCase {
    func testEyelidsCoverTheIndependentEyeballsAcrossTheBlink() throws {
        let hut = try RainSet(.hut)
        let actor = try XCTUnwrap(hut.actor)
        actor.removeFromParentNode()
        actor.simdPosition = .zero
        let scene = SCNScene()
        scene.rootNode.addChildNode(actor)
        scene.background.contents = NSColor.black

        var eyes: [SCNNode] = []
        var blinks: [(SCNMorpher, Int)] = []
        var arcs: [(SCNMorpher, Int)] = []
        actor.enumerateHierarchy { node, _ in
            node.removeAllAnimations()
            if let morph = node.morpher {
                for (index, target) in morph.targets.enumerated() {
                    morph.setWeight(0, forTargetAt: index)
                    if target.name == "Blink" { blinks.append((morph, index)) }
                    if target.name == "LidArc" { arcs.append((morph, index)) }
                }
            }
            guard let geometry = node.geometry else { return }
            let eyeMaterial = "Fitted_eyes_and_tear_film"
            if geometry.materials.first?.name == eyeMaterial,
               geometry.materials.allSatisfy({ $0.name == eyeMaterial }) { eyes.append(node) }
            for material in geometry.materials {
                material.shaderModifiers = nil
                material.lightingModel = .constant
                material.diffuse.contents = material.name == eyeMaterial ? NSColor.white : NSColor.black
                material.emission.contents = NSColor.black
                material.specular.contents = NSColor.black
                material.reflective.contents = NSColor.black
                material.clearCoat.contents = 0
            }
        }
        XCTAssertEqual(eyes.count, 2)
        XCTAssertTrue(eyes.allSatisfy { $0.skinner != nil && $0.morpher == nil })
        XCTAssertEqual(blinks.count, 3)
        XCTAssertEqual(arcs.count, 3)
        let skin = try XCTUnwrap(actor.childNodes(passingTest: { node, _ in
            node.morpher != nil && (node.skinner?.bones.count ?? 0) > 1
        }).first?.skinner)
        try resetToBindPose(skin)

        // The original 520 portrait registration expressed in the game's coordinate system.
        let view = SCNNode()
        let camera = SCNCamera()
        camera.usesOrthographicProjection = true
        camera.projectionDirection = .horizontal
        camera.orthographicScale = 0.58906126 / 2
        camera.zNear = 0.01
        camera.zFar = 8
        view.camera = camera
        view.simdTransform = simd_float4x4(columns: (
            SIMD4(0.990538, -0.128692, 0.047680, 0),
            SIMD4(0.128930, 0.991652, -0.001928, 0),
            SIMD4(-0.047034, 0.008057, 0.998861, 0),
            SIMD4(-0.057079, 1.581259, 1.479761, 1)
        ))
        scene.rootNode.addChildNode(view)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = scene
        renderer.pointOfView = view
        scene.isPaused = true

        let open = try visibleEyePixels(renderer)
        for (morph, index) in blinks { morph.setWeight(0.5, forTargetAt: index) }
        // Isolate the error from a straight interpolation. At the same amount
        // of closure the convex lid must cover the protruding corneal pixels.
        let chord = try visibleEyePixels(renderer)
        for (morph, index) in arcs { morph.setWeight(1, forTargetAt: index) }
        let half = try visibleEyePixels(renderer)
        for (morph, index) in arcs { morph.setWeight(0, forTargetAt: index) }
        for (morph, index) in blinks { morph.setWeight(1, forTargetAt: index) }
        let closed = try visibleEyePixels(renderer)
        XCTAssertGreaterThan(open, 250)
        XCTAssertLessThan(half, chord)
        XCTAssertGreaterThan(half, open / 4)
        XCTAssertLessThan(half, open * 3 / 4)
        XCTAssertLessThanOrEqual(closed, 4, "The cornea penetrates the closed lids")
    }

    private func resetToBindPose(_ skin: SCNSkinner) throws {
        let transforms = try XCTUnwrap(skin.boneInverseBindTransforms)
        XCTAssertEqual(transforms.count, skin.bones.count)
        var bind: [ObjectIdentifier: simd_float4x4] = [:]
        for (bone, inverse) in zip(skin.bones, transforms) {
            bind[ObjectIdentifier(bone)] = simd_inverse(simd_float4x4(inverse.scnMatrix4Value))
        }
        for bone in skin.bones {
            let absolute = try XCTUnwrap(bind[ObjectIdentifier(bone)])
            if let parent = bone.parent, let parentBind = bind[ObjectIdentifier(parent)] {
                bone.simdTransform = simd_inverse(parentBind) * absolute
            } else {
                bone.simdTransform = absolute
            }
        }
    }

    private func visibleEyePixels(_ renderer: SCNRenderer) throws -> Int {
        let width = 780, height = 640
        let bounds = CGRect(x: 0, y: 0, width: width, height: height)
        let image = renderer.snapshot(atTime: 0, with: bounds.size, antialiasingMode: .multisampling4X)
        let source = try XCTUnwrap(image.cgImage(forProposedRect: nil, context: nil, hints: nil))
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                                               bytesPerRow: width, space: CGColorSpaceCreateDeviceGray(),
                                               bitmapInfo: CGImageAlphaInfo.none.rawValue))
        context.draw(source, in: bounds)
        let bytes = try XCTUnwrap(context.data).assumingMemoryBound(to: UInt8.self)
        return UnsafeBufferPointer(start: bytes, count: width * height).count { $0 > 160 }
    }
}
