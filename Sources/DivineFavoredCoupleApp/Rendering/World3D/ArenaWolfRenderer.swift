import Foundation
import MetalKit
import simd

/// The fitted Blender wolf, animated in combat metres with the pose used by its ground shadow.
@MainActor
final class ArenaWolfRenderer {
  typealias File = CharacterNativePackage.File
  struct Asset: Decodable {
    let version, vertexCount, indexCount: Int
    let sourceSHA256: String
    let mesh, albedo, normal, orm: File
  }
  struct Frame {
    var projection, model: simd_float4x4
    var eye: SIMD4<Float>
    var pose: SIMD4<Float>
    var sunLocal: SIMD4<Float>
  }
  private let data: MTLBuffer
  private let indexOffset, indexCount: Int
  private let material: [MTLTexture]
  private let shadow: MTLTexture
  private let fur, silhouette, receiver: MTLRenderPipelineState
  private let bodyDepth, shadowDepth: MTLDepthStencilState

  init(device: MTLDevice, format: MTLPixelFormat) throws {
    func invalid(_ field: String) -> CharacterNativePackage.PackageError {
      .invalid("山中狂兽 · " + field)
    }
    guard let directory = AppResources.bundle.resourceURL?.appendingPathComponent("ArenaWolf")
    else { throw invalid("资源目录") }
    let doc = try JSONDecoder().decode(
      Asset.self, from: Data(contentsOf: directory.appendingPathComponent("mountain_wolf.json")))
    guard doc.version == 1, doc.sourceSHA256.count == 64, (3...160000).contains(doc.vertexCount),
      (3...480000).contains(doc.indexCount), doc.indexCount.isMultiple(of: 3)
    else { throw invalid("网格清单") }
    let blob = try doc.mesh.read(in: directory)
    let offset = doc.vertexCount * 96
    guard blob.count == offset + 4 * doc.indexCount else { throw invalid("网格长度") }
    let valid = blob.withUnsafeBytes { bytes in
      let values = UnsafeRawBufferPointer(rebasing: bytes[..<offset]).bindMemory(to: Float.self)
      let ids = UnsafeRawBufferPointer(rebasing: bytes[offset...]).bindMemory(to: UInt32.self)
      return values.allSatisfy(\.isFinite) && ids.allSatisfy { $0 < doc.vertexCount }
    }
    guard valid,
      let buffer = blob.withUnsafeBytes({ b in
        b.baseAddress.flatMap { device.makeBuffer(bytes: $0, length: b.count) }
      })
    else { throw invalid("顶点索引") }
    data = buffer
    indexOffset = offset
    indexCount = doc.indexCount
    let loader = MTKTextureLoader(device: device)
    material = try [doc.albedo, doc.normal, doc.orm].enumerated().map { i, file in
      try loader.newTexture(
        data: file.read(in: directory),
        options: [
          .SRGB: i == 0, .generateMipmaps: true, .textureUsage: MTLTextureUsage.shaderRead.rawValue,
        ])
    }
    let desc = MTLTextureDescriptor.texture2DDescriptor(
      pixelFormat: .r8Unorm, width: 384, height: 384, mipmapped: false)
    desc.usage = [.renderTarget, .shaderRead]
    desc.storageMode = .private
    guard let map = device.makeTexture(descriptor: desc),
      let library = MetalLibraryLoader.loadLibrary(device: device)
    else { throw invalid("阴影资源") }
    shadow = map
    func pipeline(_ vert: String, _ frag: String, mask: Bool = false, blend: Bool = false) throws
      -> MTLRenderPipelineState
    {
      let p = MTLRenderPipelineDescriptor()
      p.vertexFunction = library.makeFunction(name: vert)
      p.fragmentFunction = library.makeFunction(name: frag)
      guard p.vertexFunction != nil, p.fragmentFunction != nil else { throw invalid("着色器") }
      let color = p.colorAttachments[0]!
      color.pixelFormat = mask ? .r8Unorm : format
      p.depthAttachmentPixelFormat = mask ? .invalid : .depth32Float
      if blend {
        color.isBlendingEnabled = true
        color.sourceRGBBlendFactor = .sourceAlpha
        color.destinationRGBBlendFactor = .oneMinusSourceAlpha
        color.sourceAlphaBlendFactor = .one
        color.destinationAlphaBlendFactor = .oneMinusSourceAlpha
      }
      return try device.makeRenderPipelineState(descriptor: p)
    }
    fur = try pipeline("wolfSurfaceVertex", "wolfFurFragment")
    silhouette = try pipeline("wolfSilhouetteVertex", "wolfSilhouetteFragment", mask: true)
    receiver = try pipeline("wolfGroundVertex", "wolfGroundFragment", blend: true)
    let depth = MTLDepthStencilDescriptor()
    depth.depthCompareFunction = .lessEqual
    depth.isDepthWriteEnabled = true
    guard let body = device.makeDepthStencilState(descriptor: depth) else { throw invalid("深度") }
    depth.isDepthWriteEnabled = false
    guard let ground = device.makeDepthStencilState(descriptor: depth) else {
      throw invalid("阴影深度")
    }
    bodyDepth = body
    shadowDepth = ground
  }

  func frame(_ state: RenderState, view: WorldFrame, projection: simd_float4x4) -> Frame {
    let enemy = state.combatEnemy
    let delta = state.character3DPosition - enemy.position
    let yaw = atan2(-delta.x, -delta.z)
    var model = simd_float4x4(simd_quatf(angle: yaw, axis: SIMD3(0, 1, 0)))
    model.columns.3 = SIMD4(enemy.position, 1)
    let travel = sin(state.wolfStridePhase) * state.wolfStrideWeight
    let age = state.secondsSinceWolfStrike
    let pounce = age >= 0 && age < 0.42 ? sin(.pi * age / 0.42) : 0
    let localSun = model.transpose * SIMD4(WalkDaylight.sun, 0)
    return Frame(
      projection: projection, model: model, eye: SIMD4(view.camera.eye, 1),
      pose: SIMD4(
        max(0, travel), max(0, -travel), 0.48 + 0.43 * sin(state.arenaCombatSeconds * 2.7), pounce),
      sunLocal: localSun)
  }

  private func drawMesh(_ e: MTLRenderCommandEncoder, _ f: inout Frame) {
    e.setVertexBuffer(data, offset: 0, index: 0)
    e.setVertexBytes(&f, length: MemoryLayout<Frame>.stride, index: 1)
    e.drawIndexedPrimitives(
      type: .triangle, indexCount: indexCount, indexType: .uint32, indexBuffer: data,
      indexBufferOffset: indexOffset)
  }
  func shadowPass(_ command: MTLCommandBuffer, frame: Frame) throws {
    let pass = MTLRenderPassDescriptor()
    let color: MTLRenderPassColorAttachmentDescriptor
    color = pass.colorAttachments[0]
    color.texture = shadow
    color.loadAction = .clear
    color.storeAction = .store
    color.clearColor = MTLClearColorMake(0, 0, 0, 0)
    guard let e = command.makeRenderCommandEncoder(descriptor: pass) else {
      throw CharacterNativePackage.PackageError.invalid("狂兽投影")
    }
    e.setRenderPipelineState(silhouette)
    e.setCullMode(.none)
    var f = frame
    drawMesh(e, &f)
    e.endEncoding()
  }
  func encode(_ e: MTLRenderCommandEncoder, frame: Frame, swordLamps: SwordLamps = .init()) {
    var lights = swordLamps
    e.setFragmentBytes(&lights,length:MemoryLayout<SwordLamps>.stride,index:7)
    var f = frame
    e.setCullMode(.none)
    e.setDepthStencilState(shadowDepth)
    e.setRenderPipelineState(receiver)
    e.setVertexBytes(&f, length: MemoryLayout<Frame>.stride, index: 1)
    e.setFragmentTexture(shadow, index: 0)
    e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
    e.setRenderPipelineState(fur)
    e.setDepthStencilState(bodyDepth)
    for (i, texture) in material.enumerated() { e.setFragmentTexture(texture, index: i) }
    e.setFragmentBytes(&f, length: MemoryLayout<Frame>.stride, index: 0)
    drawMesh(e, &f)
  }
}
