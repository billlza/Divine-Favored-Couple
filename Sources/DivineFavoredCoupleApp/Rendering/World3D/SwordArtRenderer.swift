import GameKernel
import Metal
import simd

@MainActor
final class SwordArtRenderer {
  struct Packet {
    let effects: MTLBuffer?
    let effectCount: Int
    let spiritSurface: Range<Int>
    let bladeModel: simd_float4x4
    let bladeAlpha: Float
    let lights: SwordLamps
    let flow: SIMD4<Float>
  }
  private struct Uniforms {
    var viewProjection: simd_float4x4
    var model: simd_float4x4
    var eyeAlpha: SIMD4<Float>
    var flow: SIMD4<Float>
    var viewport: SIMD4<Float>
  }
  let source: String
  private let device: MTLDevice
  private let pipeline: MTLRenderPipelineState
  private let emission: MTLRenderPipelineState
  let glowComposite: MTLRenderPipelineState
  private let depthWrite: MTLDepthStencilState
  private let depthRead: MTLDepthStencilState
  private let blade: MTLBuffer
  private let bladeCount: Int

  init(device: MTLDevice, format: MTLPixelFormat, bank: SwordArtBank) throws {
    self.device = device
    source = bank.sourceSHA256
    guard let lib = MetalLibraryLoader.loadLibrary(device: device),
      let vertex = lib.makeFunction(name: "swordArtVertex"),
      let fragment = lib.makeFunction(name: "swordArtFragment"),
      let emit = lib.makeFunction(name: "swordArtEmission"),
      let quad = lib.makeFunction(name: "fullscreenQuadVertexShader3D"),
      let glow = lib.makeFunction(name: "swordGlowComposite")
    else {
      throw CharacterNativePackage.PackageError.invalid("剑技着色器")
    }
    let pass = MTLRenderPipelineDescriptor()
    pass.vertexFunction = vertex
    pass.fragmentFunction = fragment
    pass.depthAttachmentPixelFormat = .depth32Float
    let color = pass.colorAttachments[0]!
    color.pixelFormat = format
    color.isBlendingEnabled = true
    color.sourceRGBBlendFactor = .sourceAlpha
    color.destinationRGBBlendFactor = .oneMinusSourceAlpha
    color.sourceAlphaBlendFactor = .one
    color.destinationAlphaBlendFactor = .oneMinusSourceAlpha
    pipeline = try device.makeRenderPipelineState(descriptor: pass)
    pass.fragmentFunction = emit
    color.sourceRGBBlendFactor = .one
    color.destinationRGBBlendFactor = .one
    color.sourceAlphaBlendFactor = .zero
    color.destinationAlphaBlendFactor = .one
    emission = try device.makeRenderPipelineState(descriptor: pass)
    pass.vertexFunction = quad
    pass.fragmentFunction = glow
    pass.depthAttachmentPixelFormat = .invalid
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
    depthWrite = write
    depthRead = read
    let steel = bank.blade.map { v in
      SwordVertex(
        position: SIMD4(v[0], v[1], v[2], 1), normal: SIMD4(v[3], v[4], v[5], 1),
        color: SIMD4(v[6], v[7], v[8], 1))
    }
    guard
      let buffer = steel.withUnsafeBufferPointer({ v in
        v.baseAddress.flatMap {
          device.makeBuffer(
            bytes: $0, length: v.count * MemoryLayout<SwordVertex>.stride,
            options: .storageModeShared)
        }
      })
    else { throw CangyunRuntimeScene.LoadError.allocationFailed }
    blade = buffer
    bladeCount = steel.count
  }

  func prepare(
    moment: SwordMoment, player: CharacterRigPlayer, model: simd_float4x4,
    eye: SIMD3<Float>, reduced: Bool, wind: SIMD3<Float>
  ) throws -> Packet {
    guard let action = player.swordActions[moment.form.rawValue] else {
      throw CharacterNativePackage.PackageError.invalid(moment.form.title)
    }
    var geometry = SwordArtGeometry(moment: moment, eye: eye, reduced: reduced, wind: wind)
    let bladeModel = model * player.handSkin
    guard let bank = player.rig.swordplay else {
      throw CharacterNativePackage.PackageError.invalid("素弦剑")
    }
    func attached(_ value: [Float]) -> SIMD3<Float> {
      let p = bladeModel * SIMD4(value[0], value[1], value[2], 1)
      return SIMD3(p.x, p.y, p.z)
    }
    geometry.build(
      action: action, bank: bank, model: model, liveHeel: attached(bank.heel),
      liveTip: attached(bank.tip))
    let count = geometry.vertices.count
    let buffer: MTLBuffer?
    if count > 0 {
      buffer = geometry.vertices.withUnsafeBufferPointer { ptr in
        ptr.baseAddress.flatMap {
          device.makeBuffer(
            bytes: $0, length: count * MemoryLayout<SwordVertex>.stride, options: .storageModeShared
          )
        }
      }
      guard buffer != nil else { throw CangyunRuntimeScene.LoadError.allocationFailed }
    } else {
      buffer = nil
    }
    let p = moment.progress
    let opacity =
      SwordMoment.ease(0, 0.065, p) * (1 - SwordMoment.ease(0.93, 1, p)) * (1 - moment.bodyDissolve)
    return Packet(
      effects: buffer, effectCount: count, spiritSurface: geometry.spiritSurface,
      bladeModel: bladeModel, bladeAlpha: opacity,
      lights: SwordLamps(moment, tip: attached(bank.tip), reduced: reduced),
      flow: SIMD4(moment.seconds, wind.x, wind.z, reduced ? 0.55 : 1))
  }

  func encode(
    _ packet: Packet, in encoder: MTLRenderCommandEncoder, viewProjection: simd_float4x4,
    eye: SIMD3<Float>, background: MTLTexture, area: MetalRenderer.ContentArea,
    emissionOnly: Bool = false
  ) {
    encoder.setRenderPipelineState(emissionOnly ? emission : pipeline)
    encoder.setFragmentTexture(background, index: 0)
    encoder.setCullMode(.none)
    var uniforms = Uniforms(
      viewProjection: viewProjection, model: packet.bladeModel,
      eyeAlpha: SIMD4(eye, packet.bladeAlpha), flow: packet.flow,
      viewport: SIMD4(
        Float(area.width), Float(area.height), 1 / Float(background.width),
        1 / Float(background.height)))
    encoder.setFragmentBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 0)
    if !emissionOnly && packet.bladeAlpha > 0.02 {
      encoder.setDepthStencilState(depthWrite)
      encoder.setVertexBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 1)
      encoder.setVertexBuffer(blade, offset: 0, index: 0)
      encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: bladeCount)
    }
    if let effects = packet.effects {
      uniforms.model = matrix_identity_float4x4
      uniforms.eyeAlpha.w = 1
      encoder.setVertexBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 1)
      encoder.setVertexBuffer(effects, offset: 0, index: 0)
      if emissionOnly {
        encoder.setDepthStencilState(depthRead)
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: packet.effectCount)
        return
      }
      if !packet.spiritSurface.isEmpty {
        encoder.setDepthStencilState(depthWrite)
        encoder.drawPrimitives(
          type: .triangle, vertexStart: packet.spiritSurface.lowerBound,
          vertexCount: packet.spiritSurface.count)
      }
      encoder.setDepthStencilState(depthRead)
      for range in [
        0..<packet.spiritSurface.lowerBound, packet.spiritSurface.upperBound..<packet.effectCount,
      ] where !range.isEmpty {
        encoder.drawPrimitives(
          type: .triangle, vertexStart: range.lowerBound, vertexCount: range.count)
      }
    }
  }
}
