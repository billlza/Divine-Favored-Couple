import GameKernel
import Metal
import simd

/// A moving set piece and its light-space projection for one presentation.
/// Both the camera and depth passes use the same placement and gait.
struct JourneyActor {
    let part: CangyunRuntimeScene.Anchor
    let placement: SIMD4<Float>
    let step: SIMD4<Float>
    let contact: SIMD4<Float>
    let back: SIMD4<Float>
    let shadow: ShadowUniforms
    let detailShadow: ShadowUniforms?
    let pose: [simd_float4x4]
    let weights: JourneyMorph.Uniforms
    private let coverage: [Float]
    private let regrowing: Bool

    /// Only a shared flight has two independently transformed anchors. The
    /// leader keeps walking when the blade vanishes. Depth and colour use
    /// exactly the same placements, including a reverse trip.
    private struct Landing {
        let feet: SIMD3<Float>
        let step: SIMD2<Float>
        let bladeOpacity: Float
    }
    private let landing: Landing?

    init?(route: CangyunWalkRoute, rider: WorldFrame.Figure, time: Float, sun: SIMD3<Float>) {
        let origin: SIMD3<Float>
        let yaw: Float
        let stride: SIMD2<Float>
        let span: Float
        var moving = true
        let company = route.sharedFlight(for: rider.position)
        landing = company.map { Landing(feet: $0.leader, step: rider.stride, bladeOpacity: $0.bladeOpacity) }
        switch route.id {
        case .wedding:
            part = .escort
            yaw = rider.facing
            let height = route.grade(near: -rider.position.z).rise(by: 0.676 * sin(yaw) + 0.09 * cos(yaw))
            origin = rider.position + SIMD3(0, height, 0)
            stride = rider.stride
            span = 1.74
        case .jiange, .pingxiFlight:
            guard let dock = route.swordPosition(for: rider.position) else { return nil }
            part = .flyingSword
            origin = dock
            yaw = 0
            stride = .zero
            moving = false
            span = 4.6
        case .canglan:
            part = .speaker
            // A short walk, a pause to look across at the guest, then a turn.
            let arc = time * 0.52
            let s = sin(arc), c = cos(arc)
            yaw = .pi * 0.5 * (1 - tanh(4 * c))
            let z = -4.36 - 2.9 * s
            let x: Float = -3.79
            origin = SIMD3(x, 2.16, z)
            stride = SIMD2(time * 0.83, min(1, abs(c) * 1.38))
            span = 1.83
        default:
            return nil
        }
        placement = SIMD4(origin, moving ? (part == .speaker ? 2 : 1) : 0)
        step = SIMD4(cos(yaw), sin(yaw), stride.x, stride.y)
        let ground: SIMD3<Float>
        switch part {
        case .escort:
            ground = origin + SIMD3(-0.676 * cos(yaw) + 0.09 * sin(yaw), 0,
                                    -0.676 * sin(yaw) - 0.09 * cos(yaw))
        case .flyingSword: ground = company?.leader ?? (origin + SIMD3(-0.93, 0.12, -1.524))
        default: ground = origin
        }
        contact = SIMD4(ground, 0.51)
        back = .zero
        let focus = (moving || company != nil ? ground : origin) + SIMD3(0, 0.89, 0)
        pose = []
        weights = .init()
        coverage = []
        regrowing = false
        shadow = Self.light(focus: focus, span: span, sun: sun)
        detailShadow = nil
    }

    init(motion: JourneyMotion, morph: JourneyMorph?, frame: WorldFrame, sun: SIMD3<Float>) {
        part = .sequence
        landing = nil
        let phase = frame.performance?.phase(reduceMotion: frame.reduceMotion)
        let forming = frame.scene?.route == .thunderBasin
        placement = SIMD4(0, 0, 0, forming ? -1 : 0)
        // The shadow pass does not carry region lighting. Share this event
        // explicitly with it so that invisible parts never cast a shadow.
        step = forming ? phase?.originAndAge ?? SIMD4(motion.focus, -1) : .zero
        let seconds = phase?.originAndAge.w ?? 0
        regrowing = motion.revealsAlongArm(at: seconds)
        let sample = motion.sampleFrame(seconds: seconds)
        pose = motion.pose(seconds: seconds, ambience: frame.reduceMotion ? 0 : frame.ambienceTime)
        weights = morph?.uniform(at: sample) ?? .init()
        let shadowAxis = morph?.contact(in: pose)
        contact = shadowAxis?.foot ?? .zero
        back = shadowAxis?.back ?? .zero
        if frame.scene?.route == .arrayEdge {
            coverage = motion.tracks.map { RidgeCast.present($0.name, at: seconds) ? 1 : 0 }
        } else {
            coverage = motion.tracks.map { $0.coverage(at: max(0, seconds)) }
        }
        shadow = Self.light(focus: motion.focus, span: motion.radius, sun: sun)
        detailShadow = JourneyShadowDetail.local(wide: shadow, radius: motion.radius, camera: frame.camera)
    }

    private static func light(focus: SIMD3<Float>, span: Float, sun: SIMD3<Float>) -> ShadowUniforms {
        let side = simd_normalize(simd_cross(SIMD3<Float>(0, 1, 0), sun))
        let rise = simd_cross(sun, side) / span
        let forward = -sun / (span * 7)
        var light = ShadowUniforms()
        light.lightViewProjectionMatrix = simd_float4x4(rows: [
            SIMD4(side / span, -simd_dot(side / span, focus)),
            SIMD4(rise, -simd_dot(rise, focus)),
            SIMD4(forward, 0.5 - simd_dot(forward, focus)), SIMD4(0,0,0,1)
        ])
        light.strength = 1
        light.bias = 0.00063
        light.texelSize = SIMD2(repeating: 1 / Float(Self.resolution))
        return light
    }

    static let resolution = 512

    func drives(_ anchor: CangyunRuntimeScene.Anchor?) -> Bool {
        anchor == part || (landing != nil && anchor == .escort)
    }

    func opacity(for anchor: CangyunRuntimeScene.Anchor?, track: Int?) -> Float {
        if let landing, anchor == .flyingSword { return landing.bladeOpacity }
        return track.map { coverage[$0] } ?? 1
    }

    func applying(to source: WalkDaylight.Frame, anchor: CangyunRuntimeScene.Anchor?,
                  opacity: Float) -> WalkDaylight.Frame {
        var result = source
        if let landing, anchor == .escort {
            // Local +d faces the path. Use a gait centred between Chen's feet.
            result.anchor = SIMD4(landing.feet, 2)
            result.escort = SIMD4(1, 0, landing.step.x, landing.step.y)
        } else {
            result.anchor = placement
            result.escort = step
        }
        result.escortGround = contact
        result.backGround = back
        result.morph = weights
        if opacity < 1 {
            result.anchor.w = regrowing ? -3 : -2
            result.escort.w = opacity
        }
        return result
    }
}

extension CangyunRuntimeScene {
    /// Render only the moving company. The static day map stays reusable.
    func movingShadow(on buffer: MTLCommandBuffer, for frame: WorldFrame) throws -> JourneyActor? {
        guard let walkway else { return nil }
        let actor: JourneyActor
        if let motion = daylight.motion {
            actor = JourneyActor(motion: motion, morph: morph, frame: frame, sun: daylight.direction)
        } else if let rider = JourneyActor(route: walkway, rider: frame.figure,
                                           time: frame.reduceMotion ? 0 : Float(frame.ambienceTime),
                                           sun: daylight.direction) {
            actor = rider
        } else {
            return nil
        }
        guard let depth = daylight.actorMap, let pipeline = daylight.actorPipeline else { throw LoadError.invalidAsset }
        try cast(actor, light: actor.shadow, on: buffer, depth: depth, pipeline: pipeline)
        if let detail = actor.detailShadow {
            guard let near = daylight.actorDetailMap else { throw LoadError.invalidAsset }
            try cast(actor, light: detail, on: buffer, depth: near, pipeline: pipeline)
        }
        return actor
    }

    private func cast(_ actor: JourneyActor, light projection: ShadowUniforms, on buffer: MTLCommandBuffer,
                      depth: MTLTexture, pipeline: MTLRenderPipelineState) throws {
        let pass = MTLRenderPassDescriptor()
        pass.depthAttachment.texture = depth
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.storeAction = .store
        pass.depthAttachment.clearDepth = 1
        guard let encoder = buffer.makeRenderCommandEncoder(descriptor: pass) else { throw LoadError.allocationFailed }
        defer { encoder.endEncoding() }
        encoder.setDepthStencilState(daylight.depth)
        encoder.setRenderPipelineState(pipeline)
        bindGeometry(encoder)
        let light = WalkDaylight.Frame(projection: projection.lightViewProjectionMatrix, eyeTime: .zero)
        var boundOpacity: Float?
        var boundAnchor: Anchor?
        for batch in batches where actor.drives(parts[batch.part].anchor) {
            let part = parts[batch.part]
            let opacity = actor.opacity(for: part.anchor, track: part.track)
            guard opacity > 0, materials[part.material].journeySurface.castsShadow else { continue }
            if opacity != boundOpacity || part.anchor != boundAnchor {
                boundAnchor = part.anchor
                var uniform = actor.applying(to: light, anchor: part.anchor, opacity: opacity)
                encoder.setVertexBytes(&uniform, length: MemoryLayout<WalkDaylight.Frame>.stride, index: 1)
                boundOpacity = opacity
            }
            batch.encode(encoder, parts: parts, indices: indices, pose: actor.pose)
        }
    }
}
