import Foundation
import GameKernel
import Metal
import simd

@MainActor
final class SwordArtRenderer {
  /// What the sword draws in a frame: every cast the picture shows, oldest first, in one buffer.
  struct Packet {
    /// One cast's share of the packet.
    struct Part {
      /// The cast's vertices in the packet's buffer, and the White Stag's own surface among them.
      let vertices: Range<Int>
      let spirit: Range<Int>
      /// The cast's own time, the wind, and how strongly the cast's light glows, for the shaders.
      let flow: SIMD4<Float>
    }
    let effects: MTLBuffer?
    let parts: [Part]
    let bladeModel: simd_float4x4
    let bladeAlpha: Float
    let mount: SwordMount
    let lights: SwordLamps
    /// A landed blow's bloom: its world point and gain, its colour, and how far it lifts the glow's ceiling.
    let flare: SIMD4<Float>
    let flareTint: SIMD3<Float>
    let glowLift: Float
    /// How far the world drawn before the heroine and her effects is darkened, from 0 to 1.
    let dim: Float
    /// How strongly the cast's light glows into the bloom: less under reduced motion.
    let glow: Float

    /// The parts lie one after another from the buffer's first vertex, each with its stag's surface inside it, and
    /// `effects` holds every vertex of them; there is no buffer when there are no vertices.
    init(
      effects: MTLBuffer?, parts: [Part], bladeModel: simd_float4x4, bladeAlpha: Float, lights: SwordLamps,
      flare: SIMD4<Float>, flareTint: SIMD3<Float>, glowLift: Float, dim: Float, glow: Float,
      mount: SwordMount = .suxian
    ) {
      var next = 0
      for part in parts {
        precondition(part.vertices.lowerBound == next, "a cast's effects follow the cast's before it")
        precondition(
          part.vertices.lowerBound <= part.spirit.lowerBound && part.spirit.upperBound <= part.vertices.upperBound,
          "a stag's surface lies among its cast's effects")
        next = part.vertices.upperBound
      }
      precondition((effects == nil) == (next == 0), "the effects' buffer is there exactly when there are effects")
      precondition(
        (effects?.length ?? 0) >= next * MemoryLayout<SwordVertex>.stride, "the effects' buffer holds every vertex")
      self.effects = effects
      self.parts = parts
      self.bladeModel = bladeModel
      self.bladeAlpha = bladeAlpha
      self.mount = mount
      self.lights = lights
      self.flare = flare
      self.flareTint = flareTint
      self.glowLift = glowLift
      self.dim = dim
      self.glow = glow
    }

    var effectCount: Int { parts.last?.vertices.upperBound ?? 0 }
    /// Whether a White Stag runs in the picture.
    var hasStag: Bool { parts.contains { !$0.spirit.isEmpty } }
  }
  /// What the glow composite needs of a landed blow: where its bloom centres in the picture (0 to 1, y down), its
  /// gain and the picture's aspect; its colour and how far it lifts the glow's ceiling.
  struct Flare: Equatable {
    var centre: SIMD4<Float>
    var tint: SIMD4<Float>
  }
  /// The textures the heroine's pass and the cast's glow are drawn through.
  struct Canvas {
    /// The picture the heroine and the cast are drawn over, and the scene's depth under it, which she and her steel
    /// add to. The frame lies in their top left `area`.
    let picture: MTLTexture
    let depth: MTLTexture
    /// The world's picture before her pass, which the cast's water bends.
    let background: MTLTexture
    /// Where the cast's light is gathered for the bloom.
    let glow: MTLTexture
    /// The White Stag's nearest surface, in the depth's format, and how much of what lies behind it the stag covers,
    /// in `SwordArtRenderer.coverFormat`: textures as large as the picture that nothing else reads or writes while the
    /// cast is drawn.
    let stagDepth: MTLTexture
    let stagCover: MTLTexture
    let area: MetalRenderer.ContentArea

    /// - Precondition: The stag's depth is in the scene depth's format and its cover in `coverFormat`, both drawn into
    ///   and read by the sword's shaders; every texture holds the frame's `area`.
    init(
      picture: MTLTexture, depth: MTLTexture, background: MTLTexture, glow: MTLTexture, stagDepth: MTLTexture,
      stagCover: MTLTexture, area: MetalRenderer.ContentArea
    ) {
      precondition(stagDepth.pixelFormat == depth.pixelFormat, "the stag's depth is in the scene depth's format")
      precondition(stagCover.pixelFormat == SwordArtRenderer.coverFormat, "the stag's cover is in the cover format")
      let drawnAndRead: MTLTextureUsage = [.renderTarget, .shaderRead]
      precondition(
        stagDepth.usage.isSuperset(of: drawnAndRead) && stagCover.usage.isSuperset(of: drawnAndRead),
        "the stag's depth and cover are drawn into and read")
      precondition(
        [picture, depth, background, glow, stagDepth, stagCover].allSatisfy {
          $0.width >= area.width && $0.height >= area.height
        }, "every texture of the canvas holds the frame")
      self.picture = picture
      self.depth = depth
      self.background = background
      self.glow = glow
      self.stagDepth = stagDepth
      self.stagCover = stagCover
      self.area = area
    }
  }
  /// The format of the canvas's `stagCover`: one channel of how much the stag covers, from 0 to 1.
  nonisolated static let coverFormat: MTLPixelFormat = .r8Unorm
  /// How far the stag's nearest surface is pushed back in the depth it leaves, in least steps of that depth near it.
  /// Its own fragments are later drawn and tested against that depth through other pipelines than the one that left
  /// it. Their positions are invariant where the library is compiled preserving invariance, as `MetalLibraryLoader`
  /// compiles it; a library compiled otherwise need not round them alike. Pushed back this little, the nearest
  /// surface finds itself in front either way, and a far side even a couple of millimetres behind it stays behind.
  static let stagDepthBias: Float = 16
  /// The command buffer would not take a pass the cast needs, so the cast cannot be drawn this frame.
  struct PassUnavailable: LocalizedError {
    let pass: String
    var errorDescription: String? { "\(pass)无法绘制" }
  }
  private struct Uniforms {
    var viewProjection: simd_float4x4
    var model: simd_float4x4
    var eyeAlpha: SIMD4<Float>
    var flow: SIMD4<Float>
    var viewport: SIMD4<Float>
    /// x: 1 when the stag's textures hold a White Stag that veils what lies behind it, 0 when there is none.
    var veil: SIMD4<Float>
  }
  let source: String
  private let device: MTLDevice
  /// The colour and depth formats the sword's pipelines draw in.
  private let colorFormat: MTLPixelFormat
  private let depthFormat: MTLPixelFormat
  private let pipeline: MTLRenderPipelineState
  private let emission: MTLRenderPipelineState
  let glowComposite: MTLRenderPipelineState
  private let dimmer: MTLRenderPipelineState
  private let stagNearest: MTLRenderPipelineState
  private let stagSurface: MTLRenderPipelineState
  private let depthWrite: MTLDepthStencilState
  private let depthRead: MTLDepthStencilState
  private let depthIgnored: MTLDepthStencilState
  private let blade: MTLBuffer
  private let bladeRanges: [Range<Int>]

  /// `format` and `depth` are the colour and depth formats of the passes the sword is drawn into.
  init(device: MTLDevice, format: MTLPixelFormat, depth: MTLPixelFormat, bank: SwordArtBank) throws {
    self.device = device
    colorFormat = format
    depthFormat = depth
    source = bank.sourceSHA256
    guard let lib = MetalLibraryLoader.loadLibrary(device: device),
      let vertex = lib.makeFunction(name: "swordArtVertex"),
      let fragment = lib.makeFunction(name: "swordArtFragment"),
      let emit = lib.makeFunction(name: "swordArtEmission"),
      let stag = lib.makeFunction(name: "swordStagFragment"),
      let quad = lib.makeFunction(name: "fullscreenQuadVertexShader3D"),
      let glow = lib.makeFunction(name: "swordGlowComposite"),
      let dim = lib.makeFunction(name: "swordWorldDim")
    else {
      throw CharacterNativePackage.PackageError.invalid("剑技着色器")
    }
    let pass = MTLRenderPipelineDescriptor()
    pass.vertexFunction = vertex
    pass.fragmentFunction = fragment
    pass.depthAttachmentPixelFormat = depth
    let color = pass.colorAttachments[0]!
    color.pixelFormat = format
    color.isBlendingEnabled = true
    // The fragment premultiplies: light adds itself with no coverage, matter covers what is behind it.
    color.sourceRGBBlendFactor = .one
    color.destinationRGBBlendFactor = .oneMinusSourceAlpha
    color.sourceAlphaBlendFactor = .one
    color.destinationAlphaBlendFactor = .oneMinusSourceAlpha
    pipeline = try device.makeRenderPipelineState(descriptor: pass)
    // The stag's pass also keeps, beside the picture, how much of what lies behind the stag it covers: written as is,
    // once a pixel, by the stag's nearest surface.
    let cover = pass.colorAttachments[1]!
    cover.pixelFormat = Self.coverFormat
    cover.isBlendingEnabled = false
    pass.fragmentFunction = stag
    stagSurface = try device.makeRenderPipelineState(descriptor: pass)
    pass.fragmentFunction = nil
    color.writeMask = []
    cover.writeMask = []
    stagNearest = try device.makeRenderPipelineState(descriptor: pass)
    color.writeMask = .all
    cover.writeMask = .all
    cover.pixelFormat = .invalid
    pass.fragmentFunction = emit
    color.sourceRGBBlendFactor = .one
    color.destinationRGBBlendFactor = .one
    color.sourceAlphaBlendFactor = .zero
    color.destinationAlphaBlendFactor = .one
    emission = try device.makeRenderPipelineState(descriptor: pass)
    // The world dims by scaling what is drawn by the blend colour; it shares the character pass's depth target.
    pass.vertexFunction = quad
    pass.fragmentFunction = dim
    color.sourceRGBBlendFactor = .zero
    color.destinationRGBBlendFactor = .blendColor
    color.sourceAlphaBlendFactor = .zero
    color.destinationAlphaBlendFactor = .one
    dimmer = try device.makeRenderPipelineState(descriptor: pass)
    pass.fragmentFunction = glow
    pass.depthAttachmentPixelFormat = .invalid
    color.sourceRGBBlendFactor = .one
    color.destinationRGBBlendFactor = .one
    color.sourceAlphaBlendFactor = .zero
    color.destinationAlphaBlendFactor = .one
    glowComposite = try device.makeRenderPipelineState(descriptor: pass)
    let depth = MTLDepthStencilDescriptor()
    depth.depthCompareFunction = .lessEqual
    depth.isDepthWriteEnabled = true
    guard let write = device.makeDepthStencilState(descriptor: depth) else {
      throw CangyunRuntimeScene.LoadError.allocationFailed
    }
    depth.isDepthWriteEnabled = false
    guard let read = device.makeDepthStencilState(descriptor: depth) else {
      throw CangyunRuntimeScene.LoadError.allocationFailed
    }
    depth.depthCompareFunction = .always
    guard let ignored = device.makeDepthStencilState(descriptor: depth) else {
      throw CangyunRuntimeScene.LoadError.allocationFailed
    }
    depthWrite = write
    depthRead = read
    depthIgnored = ignored
    let steel = try SwordSteel(bank)
    guard
      let buffer = steel.vertices.withUnsafeBufferPointer({ v in
        v.baseAddress.flatMap {
          device.makeBuffer(
            bytes: $0, length: v.count * MemoryLayout<SwordVertex>.stride,
            options: .storageModeShared)
        }
      })
    else { throw CangyunRuntimeScene.LoadError.allocationFailed }
    blade = buffer
    bladeRanges = steel.ranges
  }

  /// Prepares every cast the picture shows, oldest first and each as shown with the others (see
  /// `RenderState.swordMomentsShown`), as `player` now holds her steel: their effects in one buffer, and their steel,
  /// lights, bloom and darkness as one. What is drawn of the steel and lit by it is where the drawn hand holds it, which
  /// the oldest cast poses first and the newest last.
  func prepare(
    moments: [SwordMoment], player: CharacterRigPlayer, model: simd_float4x4,
    eye: SIMD3<Float>, reduced: Bool, wind: SIMD3<Float>
  ) throws -> Packet {
    precondition(!moments.isEmpty, "a packet holds at least one cast")
    guard let bank = player.rig.swordplay else {
      throw CharacterNativePackage.PackageError.invalid("素弦剑")
    }
    let bladeModel = model * player.handSkin
    func attached(_ value: [Float]) -> SIMD3<Float> {
      let p = bladeModel * SIMD4(value[0], value[1], value[2], 1)
      return SIMD3(p.x, p.y, p.z)
    }
    let glow: Float = reduced ? 0.55 : 1
    var vertices: [SwordVertex] = []
    var parts: [Packet.Part] = []
    var shown: [Float] = []
    var darkened: [Float] = []
    var lamps: [SwordLamps] = []
    var blows: [(point: SIMD3<Float>, gain: Float, tint: SIMD3<Float>)] = []
    var lift: Float = 0
    for moment in moments {
      guard let action = player.swordActions[moment.form.rawValue] else {
        throw CharacterNativePackage.PackageError.invalid(moment.form.title)
      }
      var geometry = SwordArtGeometry(moment: moment, eye: eye, reduced: reduced, wind: wind)
      geometry.build(
        action: action, bank: bank, model: model, liveHeel: attached(bank.heel),
        liveTip: attached(bank.tip))
      let start = vertices.count
      vertices.append(contentsOf: geometry.vertices)
      parts.append(
        Packet.Part(
          vertices: start..<vertices.count,
          spirit: (start + geometry.spiritSurface.lowerBound)..<(start + geometry.spiritSurface.upperBound),
          flow: SIMD4(moment.seconds, wind.x, wind.z, glow)))
      let p = moment.progress
      // The steel goes into cloud with her, and goes first: it is gone well before the body is. It never comes back
      // while a cast cut short lets go of the picture, and a cast started over it draws its steel only as she gathers.
      shown.append(
        SwordMoment.ease(0, 0.065, p) * (1 - SwordMoment.ease(0.93, 1, p))
          * pow(1 - moment.steelDissolve, 3) * moment.closing)
      darkened.append(moment.worldDim(reduced: reduced))
      lamps.append(SwordLamps(moment, tip: attached(bank.tip), reduced: reduced))
      blows.append(
        (SIMD3(geometry.flare.x, geometry.flare.y, geometry.flare.z), geometry.flare.w, geometry.flareTint))
      lift = max(lift, geometry.glowLift)
    }
    let buffer: MTLBuffer?
    if vertices.isEmpty {
      buffer = nil
    } else {
      buffer = vertices.withUnsafeBufferPointer { ptr in
        ptr.baseAddress.flatMap {
          device.makeBuffer(
            bytes: $0, length: ptr.count * MemoryLayout<SwordVertex>.stride, options: .storageModeShared)
        }
      }
      guard buffer != nil else { throw CangyunRuntimeScene.LoadError.allocationFailed }
    }
    // Coverings over one another leave uncovered only what each leaves; one cast's comes out as it went in.
    func together(_ amounts: [Float]) -> Float { amounts.dropFirst().reduce(amounts[0]) { $0 + $1 - $0 * $1 } }
    // Blows washing the picture at once wash it as hard as all of them, centred where their gain lies.
    let gain = blows.reduce(Float(0)) { $0 + $1.gain }
    var point = SIMD3<Float>.zero
    var tint = SIMD3<Float>.zero
    if gain > 0 {
      for blow in blows where blow.gain > 0 {
        point += blow.point * (blow.gain / gain)
        tint += blow.tint * (blow.gain / gain)
      }
    }
    return Packet(
      effects: buffer, parts: parts, bladeModel: bladeModel, bladeAlpha: together(shown),
      lights: SwordLamps(combining: lamps), flare: SIMD4(point, gain), flareTint: tint, glowLift: lift,
      dim: together(darkened), glow: glow, mount: moments[moments.count - 1].mount)
  }

  /// Places a landed blow's bloom in the picture. A blow behind the lens, or none, washes nothing.
  static func flare(_ packet: Packet, viewProjection: simd_float4x4, aspect: Float) -> Flare {
    let clip = viewProjection * SIMD4(packet.flare.x, packet.flare.y, packet.flare.z, 1)
    guard packet.flare.w > 0, clip.w > 0.01 else {
      return Flare(centre: SIMD4(0.5, 0.5, 0, aspect), tint: SIMD4(0, 0, 0, packet.glowLift))
    }
    return Flare(
      centre: SIMD4(0.5 + 0.5 * clip.x / clip.w, 0.5 - 0.5 * clip.y / clip.w, packet.flare.w, aspect),
      tint: SIMD4(packet.flareTint, packet.glowLift))
  }

  /// Draws the heroine's pass with the cast in it, then the cast's glow mask.
  ///
  /// In the heroine's pass, `world` draws the picture the cast goes over, which the gathering storm then darkens;
  /// `heroine` draws her, whose steel follows; then come the rest of the cast and, last, `sprites`, which go over
  /// everything. A White Stag is drawn in a pass of its own between her steel and the rest of the cast, against the
  /// depth of the world, of her and of her steel: what lies behind it shows through it as much as it leaves uncovered,
  /// in the picture and in the glow, and nothing before it is veiled.
  ///
  /// - Parameter keepDepth: Whether the scene's depth is wanted once the glow mask is taken.
  /// - Precondition: The canvas's picture and glow are in the colour format the sword was made for, and its depth in
  ///   the depth format.
  /// - Throws: When the command buffer will not take a pass; every encoder made before has been ended by then.
  func encodeOverlay(
    _ packet: Packet, on command: MTLCommandBuffer, canvas: Canvas, viewProjection: simd_float4x4,
    eye: SIMD3<Float>, keepDepth: Bool,
    world: (MTLRenderCommandEncoder) -> Void, heroine: (MTLRenderCommandEncoder) -> Void,
    sprites: (MTLRenderCommandEncoder) -> Void
  ) throws(PassUnavailable) {
    precondition(
      canvas.picture.pixelFormat == colorFormat && canvas.glow.pixelFormat == colorFormat
        && canvas.depth.pixelFormat == depthFormat,
      "the canvas is in the formats the sword's pipelines draw in")
    var uniforms = Self.uniforms(
      packet, viewProjection: viewProjection, eye: eye, background: canvas.background, area: canvas.area)
    guard let first = command.makeRenderCommandEncoder(descriptor: Self.overlayPass(canvas, clearing: true))
    else { throw PassUnavailable(pass: "李清然与剑技") }
    first.setViewport(canvas.area.viewport)
    world(first)
    // A gathering storm darkens the world, not the heroine or her effects drawn after it.
    encodeDim(packet, in: first)
    heroine(first)
    bindVeil(first, canvas)
    encodeSteel(packet, in: first, uniforms: &uniforms)
    var overlay = first
    if packet.hasStag {
      first.endEncoding()
      try encodeStag(packet, on: command, canvas: canvas, uniforms: &uniforms)
      guard let resumed = command.makeRenderCommandEncoder(descriptor: Self.overlayPass(canvas, clearing: false))
      else { throw PassUnavailable(pass: "剑光") }
      resumed.setViewport(canvas.area.viewport)
      bindVeil(resumed, canvas)
      uniforms.veil.x = 1
      overlay = resumed
    }
    encodeEffects(packet, in: overlay, uniforms: &uniforms, emissionOnly: false)
    sprites(overlay)
    overlay.endEncoding()
    guard packet.effectCount > 0 else { return }
    let mask = MTLRenderPassDescriptor()
    mask.colorAttachments[0].texture = canvas.glow
    mask.colorAttachments[0].loadAction = .clear
    mask.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 1)
    mask.colorAttachments[0].storeAction = .store
    mask.depthAttachment.texture = canvas.depth
    mask.depthAttachment.loadAction = .load
    mask.depthAttachment.storeAction = keepDepth ? .store : .dontCare
    mask.renderTargetWidth = canvas.area.width
    mask.renderTargetHeight = canvas.area.height
    // Only the cast's light that survives the world's, the heroine's and her steel's depth glows.
    guard let glow = command.makeRenderCommandEncoder(descriptor: mask) else {
      throw PassUnavailable(pass: "剑光深度遮罩")
    }
    glow.setViewport(canvas.area.viewport)
    bindVeil(glow, canvas)
    encodeEffects(packet, in: glow, uniforms: &uniforms, emissionOnly: true)
    glow.endEncoding()
  }

  /// The heroine's pass over `canvas`: cleared to begin with, or carried on after the stag's pass. It keeps the depth
  /// for the passes after it.
  private static func overlayPass(_ canvas: Canvas, clearing: Bool) -> MTLRenderPassDescriptor {
    let pass = MTLRenderPassDescriptor()
    pass.colorAttachments[0].texture = canvas.picture
    pass.colorAttachments[0].loadAction = clearing ? .clear : .load
    pass.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 1)
    pass.colorAttachments[0].storeAction = .store
    pass.depthAttachment.texture = canvas.depth
    pass.depthAttachment.loadAction = .load
    pass.depthAttachment.storeAction = .store
    pass.renderTargetWidth = canvas.area.width
    pass.renderTargetHeight = canvas.area.height
    return pass
  }

  /// Darkens everything drawn so far in `encoder`'s pass by the packet's dim. Draw it after the world and before
  /// the heroine and her effects, which keep their light.
  func encodeDim(_ packet: Packet, in encoder: MTLRenderCommandEncoder) {
    guard packet.dim > 0 else { return }
    let keep = 1 - packet.dim
    encoder.setRenderPipelineState(dimmer)
    encoder.setDepthStencilState(depthIgnored)
    encoder.setBlendColor(red: keep, green: keep, blue: keep, alpha: 1)
    encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
  }

  /// The stag's textures, which every sword fragment reads; the uniforms say whether they hold a stag.
  private func bindVeil(_ encoder: MTLRenderCommandEncoder, _ canvas: Canvas) {
    encoder.setFragmentTexture(canvas.background, index: 0)
    encoder.setFragmentTexture(canvas.stagDepth, index: 1)
    encoder.setFragmentTexture(canvas.stagCover, index: 2)
  }

  /// The steel, solid, in the drawn hand. It writes depth, so the stag and the effects drawn after it go behind it.
  private func encodeSteel(_ packet: Packet, in encoder: MTLRenderCommandEncoder, uniforms: inout Uniforms) {
    guard packet.bladeAlpha > 0.02 else { return }
    encoder.setRenderPipelineState(pipeline)
    encoder.setCullMode(.none)
    encoder.setDepthStencilState(depthWrite)
    uniforms.model = packet.bladeModel
    uniforms.eyeAlpha.w = packet.bladeAlpha
    uniforms.flow = packet.parts.last?.flow ?? uniforms.flow
    encoder.setFragmentBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 0)
    encoder.setVertexBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 1)
    encoder.setVertexBuffer(blade, offset: 0, index: 0)
    let range = bladeRanges[packet.mount.rawValue]
    encoder.drawPrimitives(type: .triangle, vertexStart: range.lowerBound, vertexCount: range.count)
  }

  /// Every cast's effects but the stag's own surface, tested against the scene's depth without writing it; with
  /// `emissionOnly`, the light of every effect, the stag's nearest surface included, for the glow mask.
  private func encodeEffects(
    _ packet: Packet, in encoder: MTLRenderCommandEncoder, uniforms: inout Uniforms, emissionOnly: Bool
  ) {
    guard let effects = packet.effects else { return }
    encoder.setRenderPipelineState(emissionOnly ? emission : pipeline)
    encoder.setCullMode(.none)
    encoder.setDepthStencilState(depthRead)
    encoder.setVertexBuffer(effects, offset: 0, index: 0)
    uniforms.model = matrix_identity_float4x4
    uniforms.eyeAlpha.w = 1
    for part in packet.parts {
      uniforms.flow = part.flow
      encoder.setVertexBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 1)
      encoder.setFragmentBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 0)
      let ranges =
        emissionOnly
        ? [part.vertices]
        : [part.vertices.lowerBound..<part.spirit.lowerBound, part.spirit.upperBound..<part.vertices.upperBound]
      for range in ranges where !range.isEmpty {
        encoder.drawPrimitives(type: .triangle, vertexStart: range.lowerBound, vertexCount: range.count)
      }
    }
  }

  /// The White Stag's pass: its nearest surface's depth first, pushed back by `stagDepthBias`, then that surface alone
  /// over the picture where the world, the heroine and her steel do not stand before it, keeping how much it covers
  /// there.
  private func encodeStag(
    _ packet: Packet, on command: MTLCommandBuffer, canvas: Canvas, uniforms: inout Uniforms
  ) throws(PassUnavailable) {
    guard let effects = packet.effects else {
      preconditionFailure("a packet with a stag holds the stag's vertices in its effects")
    }
    let pass = MTLRenderPassDescriptor()
    pass.colorAttachments[0].texture = canvas.picture
    pass.colorAttachments[0].loadAction = .load
    pass.colorAttachments[0].storeAction = .store
    pass.colorAttachments[1].texture = canvas.stagCover
    pass.colorAttachments[1].loadAction = .clear
    pass.colorAttachments[1].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)
    pass.colorAttachments[1].storeAction = .store
    pass.depthAttachment.texture = canvas.stagDepth
    pass.depthAttachment.loadAction = .clear
    pass.depthAttachment.clearDepth = 1
    pass.depthAttachment.storeAction = .store
    pass.renderTargetWidth = canvas.area.width
    pass.renderTargetHeight = canvas.area.height
    guard let encoder = command.makeRenderCommandEncoder(descriptor: pass) else {
      throw PassUnavailable(pass: "白鹿之形")
    }
    encoder.setViewport(canvas.area.viewport)
    encoder.setCullMode(.none)
    encoder.setVertexBuffer(effects, offset: 0, index: 0)
    encoder.setFragmentTexture(canvas.background, index: 0)
    encoder.setFragmentTexture(canvas.depth, index: 1)
    uniforms.model = matrix_identity_float4x4
    uniforms.eyeAlpha.w = 1
    for (state, depth, bias) in [(stagNearest, depthWrite, Self.stagDepthBias), (stagSurface, depthRead, 0)] {
      encoder.setRenderPipelineState(state)
      encoder.setDepthStencilState(depth)
      encoder.setDepthBias(bias, slopeScale: 0, clamp: 0)
      for part in packet.parts where !part.spirit.isEmpty {
        uniforms.flow = part.flow
        encoder.setVertexBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 1)
        encoder.setFragmentBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 0)
        encoder.drawPrimitives(
          type: .triangle, vertexStart: part.spirit.lowerBound, vertexCount: part.spirit.count)
      }
    }
    encoder.endEncoding()
  }

  private static func uniforms(
    _ packet: Packet, viewProjection: simd_float4x4, eye: SIMD3<Float>, background: MTLTexture,
    area: MetalRenderer.ContentArea
  ) -> Uniforms {
    Uniforms(
      viewProjection: viewProjection, model: packet.bladeModel,
      eyeAlpha: SIMD4(eye, packet.bladeAlpha), flow: packet.parts.last?.flow ?? .zero,
      viewport: SIMD4(
        Float(area.width), Float(area.height), 1 / Float(background.width),
        1 / Float(background.height)),
      veil: .zero)
  }
}
