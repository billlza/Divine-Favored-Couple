import AppKit
import SceneKit

/// The USD marks are in metres. RainStrike is on the water between the fallen
/// pieces of daub. A wave starts on impact, even after a pause or a camera move.
final class RoofLeak {
    private let drops = SCNParticleSystem()
    private let waves = SCNParticleSystem()
    private var running = false

    /// Four hollows share one level. The sloping earth cuts their outlines from this film.
    /// Install before recording the materials that the clay inspector will restore.
    static func installPool(in set: RainSet) throws -> SCNNode {
        let pool = try set.required("DripPool")
        let mark = try set.required("RainStrike").simdWorldPosition
        let layers = pool.childNodes { node, _ in node.geometry?.firstMaterial?.name == "Roof_seep" }
        guard layers.count == 1, let layer = layers.first, let mesh = layer.geometry,
              mesh.sources(for: .texcoord).count == 1, mesh.materials.count == 1, let film = mesh.firstMaterial else {
            throw StageAssetError.missing("屋内积水")
        }
        let a = layer.simdConvertPosition(SIMD3(mesh.boundingBox.min), to: nil)
        let b = layer.simdConvertPosition(SIMD3(mesh.boundingBox.max), to: nil)
        let centre = (a + b) / 2
        let size = abs(b - a)
        guard size.y < 0.0001, abs(mark.y - centre.y) < 0.0001,
              abs(mark.x - centre.x) + 0.08 < size.x / 2, abs(mark.z - centre.z) + 0.08 < size.z / 2 else {
            throw StageAssetError.missing("水面高度或落点")
        }
        let floor = RiverWater.reflector(width: CGFloat(size.x), length: CGFloat(size.z), falloff: 3.4,
                                         tint: NSColor(srgbRed: 0.21, green: 0.172, blue: 0.132, alpha: 1))
        floor.reflectivity = 0.76
        floor.reflectionResolutionScaleFactor = 0.51
        let mirror = SCNNode(geometry: floor)
        mirror.name = "Reflected roof"
        mirror.castsShadow = false
        // Inherit the broken hut's visibility, while keeping the mirror horizontal in world space.
        pool.addChildNode(mirror)
        mirror.simdWorldTransform = matrix_identity_float4x4
        mirror.simdWorldPosition = centre - SIMD3(0, 0.00045, 0)
        _ = try ReflectionBed(in: set, below: mirror, names: ["Damp_earth"])
        layer.castsShadow = false
        layer.renderingOrder = 2
        film.writesToDepthBuffer = false
        film.shaderModifiers = [.fragment: """
            #pragma transparent
            #pragma body
            float facing = saturate(abs(dot(normalize(_surface.view), normalize(_surface.normal))));
            float fresnel = pow(1.0 - facing, 5.0);
            float mud = smoothstep(.032, .096, _surface.diffuse.r);
            _output.color.rgb = mix(_output.color.rgb, _surface.diffuse.rgb, .47);
            _output.color.rgb += fresnel * float3(.112, .173, .212);
            _output.color.a = .38 + .31 * mud + .12 * facing;
            """]
        return mirror
    }

    init(_ set: RainSet) throws {
        let outlet = try set.required("Drip")
        let water = try set.required("RainStrike").simdWorldPosition
        let offset = outlet.simdWorldPosition - water
        guard abs(offset.x) < 0.001, abs(offset.z) < 0.001, (2...3).contains(offset.y) else {
            throw StageAssetError.missing("屋漏与积水位置")
        }
        // A particle can travel several centimetres in a single simulation step.
        // Give the level pool a collision volume below the visible surface.
        let box = SCNBox(width: 0.16, height: 0.28, length: 0.16, chamferRadius: 0)
        let surface = SCNNode(geometry: box)
        surface.name = "WaterContact"
        surface.categoryBitMask = 0
        surface.castsShadow = false
        surface.opacity = 0
        set.scene.rootNode.addChildNode(surface)
        // Render the wave crest 0.6 mm above the pool, otherwise it shares
        // the exact depth of the underlying water and breaks into arcs.
        surface.simdWorldPosition = water - SIMD3(0, Float(box.height / 2) - 0.0006, 0)
        drops.colliderNodes = [surface]
        drops.particleDiesOnCollision = true
        drops.birthDirection = .constant
        // Velocity uses the emitter frame, while acceleration is already in world coordinates.
        drops.emittingDirection = SCNVector3(outlet.simdConvertVector([0, -1, 0], from: nil))
        drops.particleVelocity = 0.48
        drops.particleVelocityVariation = 0.06
        drops.acceleration = SCNVector3(0, -9.81, 0)
        drops.particleLifeSpan = 0.86
        drops.particleImage = Self.droplet()
        drops.particleSize = 0.004
        drops.stretchFactor = 0.008
        drops.particleColor = NSColor(srgbRed: 0.69, green: 0.83, blue: 0.93, alpha: 0.49)
        drops.birthRate = 0

        waves.loops = false
        waves.emissionDuration = 0
        waves.birthRate = 1
        waves.particleLifeSpan = 0.51
        waves.particleVelocity = 0
        waves.orientationMode = .free
        waves.orientationDirection = SCNVector3(0, 1, 0)
        waves.blendMode = .alpha
        waves.particleImage = Self.reflectedSky()
        let size = CAKeyframeAnimation()
        size.keyTimes = [0, 0.31, 0.74, 1]
        size.values = [0.012, 0.074, 0.137, 0.167]
        let opacity = CAKeyframeAnimation()
        opacity.keyTimes = [0, 0.1, 0.54, 1]
        opacity.values = [0.2, 0.39, 0.15, 0]
        waves.propertyControllers = [.size: SCNParticlePropertyController(animation: size),
                                     .opacity: SCNParticlePropertyController(animation: opacity)]
        drops.systemSpawnedOnCollision = waves
        outlet.addParticleSystem(drops)
    }

    func stage(active: Bool) {
        guard running != active else { return }
        running = active
        drops.birthRate = active ? 4.7 : 0
        if !active {
            drops.reset()
            waves.reset()
        }
    }

    private static func droplet() -> NSImage {
        NSImage(size: .init(width: 32, height: 32), flipped: false) { rect in
            for (margin, alpha) in [(1.0, 0.14), (4, 0.54), (9, 0.97)] {
                NSColor.white.withAlphaComponent(alpha).setFill()
                NSBezierPath(ovalIn: rect.insetBy(dx: margin, dy: margin)).fill()
            }
            return true
        }
    }

    private static func reflectedSky() -> NSImage {
        NSImage(size: .init(width: 128, height: 128), flipped: false) { rect in
            let sky = NSColor(srgbRed: 0.64, green: 0.79, blue: 0.89, alpha: 1)
            for (margin, width, alpha) in [(6.0, 8.0, 0.29), (6, 3, 0.94), (16, 3, 0.37)] {
                sky.withAlphaComponent(alpha).setStroke()
                let circle = NSBezierPath(ovalIn: rect.insetBy(dx: margin, dy: margin))
                circle.lineWidth = width
                circle.stroke()
            }
            return true
        }
    }
}
