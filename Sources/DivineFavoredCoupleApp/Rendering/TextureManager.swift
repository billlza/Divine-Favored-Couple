// TextureManager.swift
// 纹理管理器
// Requirements: 8.1, 8.2, 8.3

import Foundation
import Metal
import MetalKit

/// 纹理管理器
/// 负责加载、缓存和管理 MTLTexture
public final class TextureManager {
    
    /// Metal 设备
    private let device: MTLDevice
    
    /// 纹理加载器
    private let textureLoader: MTKTextureLoader
    
    /// 纹理缓存
    private var textureCache: [String: MTLTexture] = [:]
    
    /// Placeholder 纹理（粉色棋盘格）
    private var placeholderTexture: MTLTexture?
    
    /// 加载选项
    private let loadOptions: [MTKTextureLoader.Option: Any] = [
        .textureUsage: MTLTextureUsage.shaderRead.rawValue,
        .textureStorageMode: MTLStorageMode.private.rawValue,
        .generateMipmaps: false,
        .SRGB: false
    ]
    
    public init(device: MTLDevice) {
        self.device = device
        self.textureLoader = MTKTextureLoader(device: device)
        self.placeholderTexture = createPlaceholderTexture()
    }
    
    // MARK: - Public Methods
    
    /// 从 bundle 加载纹理
    /// - Parameter named: 纹理名称（不含扩展名）
    /// - Returns: MTLTexture 或 placeholder
    public func loadTexture(named: String) -> MTLTexture {
        // 检查缓存
        if let cached = textureCache[named] {
            return cached
        }
        
        // 尝试从 bundle 加载
        if let texture = loadFromBundle(named: named) {
            textureCache[named] = texture
            return texture
        }
        
        // 返回 placeholder
        return getPlaceholder()
    }

    /// 从 bundle 加载可选纹理。
    /// 与 `loadTexture(named:)` 不同，缺失时返回 nil，避免调试资源缺失时误画 placeholder。
    public func loadOptionalTexture(named: String) -> MTLTexture? {
        let key = "optional:\(named)"
        if let cached = textureCache[key] {
            return cached
        }

        guard let texture = loadFromBundle(named: named) else {
            print("[TextureManager] Optional texture not found: \(named)")
            return nil
        }
        textureCache[key] = texture
        return texture
    }
    
    /// 从文件路径加载纹理
    /// - Parameter path: 文件路径
    /// - Returns: MTLTexture 或 placeholder
    public func loadTexture(path: String) -> MTLTexture {
        // 检查缓存
        if let cached = textureCache[path] {
            return cached
        }
        
        // 尝试从路径加载
        if let texture = loadFromPath(path) {
            textureCache[path] = texture
            return texture
        }
        
        // 返回 placeholder
        return getPlaceholder()
    }
    
    /// 从 URL 加载纹理
    /// - Parameter url: 文件 URL
    /// - Returns: MTLTexture 或 nil
    public func loadTexture(url: URL) -> MTLTexture? {
        let key = url.absoluteString
        
        // 检查缓存
        if let cached = textureCache[key] {
            return cached
        }
        
        do {
            let texture = try textureLoader.newTexture(URL: url, options: loadOptions)
            textureCache[key] = texture
            return texture
        } catch {
            // If the pack ships without PNGs (common during early dev), generate a deterministic procedural
            // texture so the scene pack is still visually distinct (instead of pink checkerboard everywhere).
            if let procedural = createProceduralPackTexture(fileName: url.lastPathComponent) {
                textureCache[key] = procedural
                return procedural
            }
            
            print("[TextureManager] Failed to load texture from URL: \(url), error: \(error)")
            return nil
        }
    }
    
    /// 获取 placeholder 纹理
    /// Property 9: 对于任何缺失的纹理文件，TextureManager 应返回有效的 placeholder 纹理
    public func getPlaceholder() -> MTLTexture {
        if let placeholder = placeholderTexture {
            return placeholder
        }
        
        // 如果 placeholder 创建失败，创建一个最小的纹理
        placeholderTexture = createPlaceholderTexture()
        return placeholderTexture!
    }
    
    /// 清除缓存
    public func clearCache() {
        textureCache.removeAll()
    }

    /// 获取程序化纹理（不依赖 bundle/path/url）
    /// - Parameter fileName: 类似 "fog_noise.png" / "depth_mask.png" / "particle_glow.png"
    public func getProceduralTexture(fileName: String) -> MTLTexture? {
        let key = "procedural:\(fileName)"
        if let cached = textureCache[key] { return cached }
        guard let texture = createProceduralPackTexture(fileName: fileName) else { return nil }
        textureCache[key] = texture
        return texture
    }
    
    /// 从缓存移除指定纹理
    public func removeFromCache(named: String) {
        textureCache.removeValue(forKey: named)
    }
    
    /// 检查纹理是否已缓存
    public func isCached(named: String) -> Bool {
        textureCache[named] != nil
    }
    
    /// 获取缓存大小
    public var cacheCount: Int {
        textureCache.count
    }
    
    // MARK: - Private Methods
    
    /// 从 bundle 加载纹理
    private func loadFromBundle(named: String) -> MTLTexture? {
        // 尝试不同的扩展名
        let extensions = ["png", "jpg", "jpeg", "ktx", "ktx2"]
        // SwiftPM: resources live in AppResources.bundle (not Bundle.main).
        let bundles: [Bundle] = [AppResources.bundle, Bundle.main]
        
        for ext in extensions {
            for b in bundles {
                if let url = b.url(forResource: named, withExtension: ext) {
                    do {
                        return try textureLoader.newTexture(URL: url, options: loadOptions)
                    } catch {
                        print("[TextureManager] Failed to load \(named).\(ext) from \(b): \(error)")
                    }
                }
            }
        }
        
        // 尝试直接使用名称（可能已包含扩展名）
        for b in bundles {
            if let url = b.url(forResource: named, withExtension: nil) {
                do {
                    return try textureLoader.newTexture(URL: url, options: loadOptions)
                } catch {
                    print("[TextureManager] Failed to load \(named) from \(b): \(error)")
                }
            }
        }
        
        return nil
    }
    
    /// 从文件路径加载纹理
    private func loadFromPath(_ path: String) -> MTLTexture? {
        let url: URL
        
        if path.hasPrefix("/") {
            // 绝对路径
            url = URL(fileURLWithPath: path)
        } else {
            // 相对于 Documents 目录
            let documentsPath = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first!
            url = documentsPath.appendingPathComponent(path)
        }
        
        guard FileManager.default.fileExists(atPath: url.path) else {
            print("[TextureManager] File not found: \(url.path)")
            return nil
        }
        
        do {
            return try textureLoader.newTexture(URL: url, options: loadOptions)
        } catch {
            print("[TextureManager] Failed to load texture from path: \(path), error: \(error)")
            return nil
        }
    }
    
    /// 创建 placeholder 纹理（粉色棋盘格）
    private func createPlaceholderTexture() -> MTLTexture? {
        let size = 64
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba8Unorm,
            width: size,
            height: size,
            mipmapped: false
        )
        descriptor.usage = .shaderRead
        
        guard let texture = device.makeTexture(descriptor: descriptor) else {
            return nil
        }
        
        // 创建粉色棋盘格图案
        var pixels = [UInt8](repeating: 0, count: size * size * 4)
        let pink: [UInt8] = [255, 0, 255, 255]    // 粉色
        let black: [UInt8] = [0, 0, 0, 255]       // 黑色
        
        let checkSize = 8
        for y in 0..<size {
            for x in 0..<size {
                let index = (y * size + x) * 4
                let isCheck = ((x / checkSize) + (y / checkSize)) % 2 == 0
                let color = isCheck ? pink : black
                pixels[index] = color[0]
                pixels[index + 1] = color[1]
                pixels[index + 2] = color[2]
                pixels[index + 3] = color[3]
            }
        }
        
        texture.replace(
            region: MTLRegionMake2D(0, 0, size, size),
            mipmapLevel: 0,
            withBytes: pixels,
            bytesPerRow: size * 4
        )
        
        return texture
    }
    
    /// 创建纯色纹理
    public func createSolidColorTexture(r: UInt8, g: UInt8, b: UInt8, a: UInt8 = 255) -> MTLTexture? {
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba8Unorm,
            width: 1,
            height: 1,
            mipmapped: false
        )
        descriptor.usage = .shaderRead
        
        guard let texture = device.makeTexture(descriptor: descriptor) else {
            return nil
        }
        
        let pixels: [UInt8] = [r, g, b, a]
        texture.replace(
            region: MTLRegionMake2D(0, 0, 1, 1),
            mipmapLevel: 0,
            withBytes: pixels,
            bytesPerRow: 4
        )
        
        return texture
    }
    
    /// 创建渐变纹理（用于临时背景）
    public func createGradientTexture(
        width: Int,
        height: Int,
        topColor: (UInt8, UInt8, UInt8),
        bottomColor: (UInt8, UInt8, UInt8)
    ) -> MTLTexture? {
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba8Unorm,
            width: width,
            height: height,
            mipmapped: false
        )
        descriptor.usage = .shaderRead
        
        guard let texture = device.makeTexture(descriptor: descriptor) else {
            return nil
        }
        
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        
        for y in 0..<height {
            let t = Float(y) / Float(height - 1)
            let r = UInt8(Float(topColor.0) * (1 - t) + Float(bottomColor.0) * t)
            let g = UInt8(Float(topColor.1) * (1 - t) + Float(bottomColor.1) * t)
            let b = UInt8(Float(topColor.2) * (1 - t) + Float(bottomColor.2) * t)
            
            for x in 0..<width {
                let index = (y * width + x) * 4
                pixels[index] = r
                pixels[index + 1] = g
                pixels[index + 2] = b
                pixels[index + 3] = 255
            }
        }
        
        texture.replace(
            region: MTLRegionMake2D(0, 0, width, height),
            mipmapLevel: 0,
            withBytes: pixels,
            bytesPerRow: width * 4
        )
        
        return texture
    }

    // MARK: - Procedural Pack Textures (Dev Fallback)

    private func createProceduralPackTexture(fileName: String) -> MTLTexture? {
        let base = fileName
            .lowercased()
            .replacingOccurrences(of: ".png", with: "")
            .replacingOccurrences(of: ".jpg", with: "")
            .replacingOccurrences(of: ".jpeg", with: "")
        
        switch base {
        case "layer0_sky":
            return createGradientTexture(
                width: 768,
                height: 512,
                topColor: (16, 20, 48),
                bottomColor: (92, 44, 140)
            )
        case "layer1_far_mountain":
            return createMountainSilhouetteTexture(
                width: 1024,
                height: 512,
                seed: hash32("layer1"),
                color: (40, 64, 110),
                alpha: 120,
                ridgeCount: 3
            )
        case "layer2_mid_mountain":
            return createMountainSilhouetteTexture(
                width: 1024,
                height: 512,
                seed: hash32("layer2"),
                color: (60, 90, 140),
                alpha: 160,
                ridgeCount: 4
            )
        case "layer3_sect_buildings":
            return createBuildingsTexture(
                width: 1024,
                height: 512,
                seed: hash32("layer3")
            )
        case "layer4_near_trees":
            return createForestTexture(
                width: 1024,
                height: 512,
                seed: hash32("layer4")
            )
        case "layer5_foreground":
            return createGradientTexture(
                width: 1024,
                height: 512,
                topColor: (14, 20, 18),
                bottomColor: (4, 8, 8)
            )
        case "layer6_spirit_ribbon":
            return createSpiritRibbonTexture(
                width: 1024,
                height: 512,
                seed: hash32("layer6")
            )
        case "layer7_particles", "particle_dust", "particle_spiritual":
            return createParticleTexture(
                width: 512,
                height: 512,
                seed: hash32(base),
                tint: base == "particle_spiritual" ? (120, 220, 255) : (220, 210, 190)
            )
        case "particle_light", "particle_lightpoint", "particle_light_point":
            return createParticleTexture(
                width: 512,
                height: 512,
                seed: hash32(base),
                tint: (255, 235, 190)
            )
        // 雾效噪声纹理
        case "fog_noise", "noise_texture":
            return createFogNoiseTexture(width: 256, height: 256, seed: hash32(base))
        // 深度遮罩纹理
        case "depth_mask", "fog_depth":
            return createDepthMaskTexture(width: 512, height: 512)
        // 粒子发光纹理（圆形渐变）
        case "particle_glow", "glow_sprite":
            return createGlowSpriteTexture(width: 64, height: 64)
        // 光线纹理（用于 God Ray）
        case "godray", "light_beam":
            return createLightBeamTexture(width: 256, height: 512)
        default:
            return nil
        }
    }
    
    // MARK: - Fog & Particle Procedural Textures
    
    /// 创建雾效噪声纹理（Perlin-like）
    private func createFogNoiseTexture(width: Int, height: Int, seed: UInt32) -> MTLTexture? {
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba8Unorm,
            width: width,
            height: height,
            mipmapped: false
        )
        descriptor.usage = .shaderRead
        
        guard let texture = device.makeTexture(descriptor: descriptor) else { return nil }
        
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        
        for y in 0..<height {
            for x in 0..<width {
                // 多层噪声叠加（简化版 fractal）
                var noise: Float = 0.0
                var amplitude: Float = 1.0
                var frequency: Float = 1.0
                
                for octave in 0..<4 {
                    let nx = Int(Float(x) * frequency)
                    let ny = Int(Float(y) * frequency)
                    let n = valueNoise01f(x: nx + ny * 256 + octave * 1000, seed: seed &+ UInt32(octave * 13))
                    noise += n * amplitude
                    amplitude *= 0.5
                    frequency *= 2.0
                }
                
                let normalized = noise / 1.875  // 归一化 (1 + 0.5 + 0.25 + 0.125)
                let v = UInt8(max(0, min(255, Int(normalized * 255))))
                
                let i = (y * width + x) * 4
                pixels[i] = v
                pixels[i + 1] = v
                pixels[i + 2] = v
                pixels[i + 3] = 255
            }
        }
        
        texture.replace(
            region: MTLRegionMake2D(0, 0, width, height),
            mipmapLevel: 0,
            withBytes: pixels,
            bytesPerRow: width * 4
        )
        return texture
    }
    
    /// 创建深度遮罩纹理（垂直渐变）
    private func createDepthMaskTexture(width: Int, height: Int) -> MTLTexture? {
        createGradientTexture(
            width: width,
            height: height,
            topColor: (255, 255, 255),
            bottomColor: (0, 0, 0)
        )
    }
    
    /// 创建粒子发光纹理（径向渐变）
    private func createGlowSpriteTexture(width: Int, height: Int) -> MTLTexture? {
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba8Unorm,
            width: width,
            height: height,
            mipmapped: false
        )
        descriptor.usage = .shaderRead
        
        guard let texture = device.makeTexture(descriptor: descriptor) else { return nil }
        
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        let cx = Float(width) / 2.0
        let cy = Float(height) / 2.0
        let maxRadius = min(cx, cy)
        
        for y in 0..<height {
            for x in 0..<width {
                let dx = Float(x) - cx
                let dy = Float(y) - cy
                let dist = sqrt(dx * dx + dy * dy)
                let t = 1.0 - min(1.0, dist / maxRadius)
                let alpha = UInt8(max(0, min(255, Int(t * t * 255))))  // Quadratic falloff
                
                let i = (y * width + x) * 4
                pixels[i] = 255
                pixels[i + 1] = 255
                pixels[i + 2] = 255
                pixels[i + 3] = alpha
            }
        }
        
        texture.replace(
            region: MTLRegionMake2D(0, 0, width, height),
            mipmapLevel: 0,
            withBytes: pixels,
            bytesPerRow: width * 4
        )
        return texture
    }
    
    /// 创建光束纹理（用于 God Ray）
    private func createLightBeamTexture(width: Int, height: Int) -> MTLTexture? {
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba8Unorm,
            width: width,
            height: height,
            mipmapped: false
        )
        descriptor.usage = .shaderRead
        
        guard let texture = device.makeTexture(descriptor: descriptor) else { return nil }
        
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        let cx = Float(width) / 2.0
        
        for y in 0..<height {
            let fy = Float(y) / Float(height - 1)
            // 上部亮，下部暗
            let yFade = 1.0 - fy
            
            for x in 0..<width {
                let dx = abs(Float(x) - cx) / cx
                let xFade = 1.0 - dx * dx  // 中间亮，边缘暗
                let intensity = yFade * xFade
                let luminance = UInt8(max(0, min(255, Int(intensity * 200))))
                let alpha = UInt8(max(0, min(255, Int(intensity * 180))))
                
                let i = (y * width + x) * 4
                pixels[i] = luminance      // R 使用亮度
                pixels[i + 1] = UInt8(min(255, Int(luminance) * 250 / 255))  // G 稍暗
                pixels[i + 2] = UInt8(min(255, Int(luminance) * 220 / 255))  // B 偏暖
                pixels[i + 3] = alpha
            }
        }
        
        texture.replace(
            region: MTLRegionMake2D(0, 0, width, height),
            mipmapLevel: 0,
            withBytes: pixels,
            bytesPerRow: width * 4
        )
        return texture
    }

    private func createTexture(width: Int, height: Int, fill: (Int, Int) -> (UInt8, UInt8, UInt8, UInt8)) -> MTLTexture? {
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba8Unorm,
            width: width,
            height: height,
            mipmapped: false
        )
        descriptor.usage = .shaderRead
        
        guard let texture = device.makeTexture(descriptor: descriptor) else { return nil }
        
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        for y in 0..<height {
            for x in 0..<width {
                let (r, g, b, a) = fill(x, y)
                let i = (y * width + x) * 4
                pixels[i] = r
                pixels[i + 1] = g
                pixels[i + 2] = b
                pixels[i + 3] = a
            }
        }
        
        texture.replace(
            region: MTLRegionMake2D(0, 0, width, height),
            mipmapLevel: 0,
            withBytes: pixels,
            bytesPerRow: width * 4
        )
        return texture
    }
    
    private func createMountainSilhouetteTexture(
        width: Int,
        height: Int,
        seed: UInt32,
        color: (UInt8, UInt8, UInt8),
        alpha: UInt8,
        ridgeCount: Int
    ) -> MTLTexture? {
        // Note: implemented without higher-order closures to keep the Swift type-checker happy
        // (this code runs only as a dev fallback when pack PNGs are missing).
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba8Unorm,
            width: width,
            height: height,
            mipmapped: false
        )
        descriptor.usage = .shaderRead
        
        guard let texture = device.makeTexture(descriptor: descriptor) else { return nil }
        
        let wInv: Float = width > 1 ? (1.0 / Float(width - 1)) : 1.0
        let hInv: Float = height > 1 ? (1.0 / Float(height - 1)) : 1.0
        let count = ridgeCount < 1 ? 1 : ridgeCount
        
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        for y in 0..<height {
            let fy = Float(y) * hInv
            let hazeF = 10.0 + 20.0 * (1.0 - fy)
            let haze = UInt8(max(0, min(255, Int(hazeF))))
            
            for x in 0..<width {
                let fx = Float(x) * wInv
                
                var ridge: Float = 0.0
                for i in 0..<count {
                    let f = Float(2 + i * 2)
                    let p = Float(i) * 1.7
                    let n = valueNoise01f(x: x, seed: seed &+ UInt32(i * 101))
                    let s = sin((fx * f + p + n * 2.0) * .pi)
                    ridge += (0.55 / Float(i + 1)) * (0.5 + 0.5 * s)
                }
                if ridge > 1.0 { ridge = 1.0 }
                
                let line: Float = 0.35 + 0.25 * ridge
                
                let i = (y * width + x) * 4
                if fy > line {
                    pixels[i] = color.0
                    pixels[i + 1] = color.1
                    pixels[i + 2] = color.2
                    pixels[i + 3] = alpha
                } else {
                    pixels[i] = haze
                    pixels[i + 1] = haze
                    pixels[i + 2] = haze
                    pixels[i + 3] = 0
                }
            }
        }
        
        texture.replace(
            region: MTLRegionMake2D(0, 0, width, height),
            mipmapLevel: 0,
            withBytes: pixels,
            bytesPerRow: width * 4
        )
        
        return texture
    }
    
    private func createBuildingsTexture(width: Int, height: Int, seed: UInt32) -> MTLTexture? {
        createTexture(width: width, height: height) { x, y in
            let fy = Float(y) / Float(height - 1)
            // Buildings sit in the lower third.
            guard fy > 0.55 else { return (0, 0, 0, 0) }
            
            // Simple skyline blocks.
            let blockW = 18
            let blockH = 8 + Int(valueNoise01f(x: x / blockW, seed: seed) * 60)
            let localX = x % blockW
            let localY = y % (blockH + 2)
            
            let inBlock = localX < blockW - 2 && localY < blockH
            if !inBlock { return (0, 0, 0, 0) }
            
            // Wall color.
            let base = UInt8(40 + Int(40 * (1 - fy)))
            var r = base
            var g = UInt8(min(255, Int(base) + 15))
            var b = UInt8(min(255, Int(base) + 25))
            var a: UInt8 = 200
            
            // Random warm windows.
            let windowChance = valueNoise01f(x: (x + y * 31) / 7, seed: seed &+ 777)
            if windowChance > 0.92 {
                r = 255
                g = 210
                b = 120
                a = 230
            }
            return (r, g, b, a)
        }
    }
    
    private func createForestTexture(width: Int, height: Int, seed: UInt32) -> MTLTexture? {
        createTexture(width: width, height: height) { x, y in
            let fx = Float(x) / Float(width - 1)
            let fy = Float(y) / Float(height - 1)
            guard fy > 0.45 else { return (0, 0, 0, 0) }
            
            // Tree bands as vertical strokes.
            let band = valueNoise01f(x: Int(fx * 1400), seed: seed)
            let trunk = band > 0.72 ? 1.0 : 0.0
            if trunk < 0.5 { return (0, 0, 0, 0) }
            
            let green = UInt8(40 + Int(90 * (1 - (fy - 0.45) / 0.55)))
            return (20, green, 35, 220)
        }
    }
    
    private func createSpiritRibbonTexture(width: Int, height: Int, seed: UInt32) -> MTLTexture? {
        createTexture(width: width, height: height) { x, y in
            let fx = Float(x) / Float(width - 1)
            let fy = Float(y) / Float(height - 1)
            let wave = 0.55 + 0.08 * sin((fx * 2.5 + 0.2) * .pi * 2)
            let thickness = 0.03 + 0.02 * valueNoise01f(x: Int(fx * 900), seed: seed)
            let d = abs(fy - wave)
            guard d < thickness else { return (0, 0, 0, 0) }
            
            let t = max(0, 1 - d / thickness)
            let r = UInt8(40 + 60 * t)
            let g = UInt8(170 + 60 * t)
            let b = UInt8(255)
            let a = UInt8(180 * t)
            return (r, g, b, a)
        }
    }
    
    private func createParticleTexture(width: Int, height: Int, seed: UInt32, tint: (UInt8, UInt8, UInt8)) -> MTLTexture? {
        createTexture(width: width, height: height) { x, y in
            // Sparse points.
            let n = valueNoise01f(x: x + y * 131, seed: seed)
            guard n > 0.997 else { return (0, 0, 0, 0) }
            let a = UInt8(80 + Int(150 * (n - 0.997) / 0.003))
            return (tint.0, tint.1, tint.2, a)
        }
    }
    
    private func hash32(_ s: String) -> UInt32 {
        var h: UInt32 = 2166136261
        for b in s.utf8 {
            h ^= UInt32(b)
            h &*= 16777619
        }
        return h
    }
    
    private func valueNoise01(x: Int, seed: UInt32) -> Double {
        var v = UInt32(bitPattern: Int32(truncatingIfNeeded: x)) &* 374761393
        v &+= seed &* 668265263
        v = (v ^ (v >> 13)) &* 1274126177
        v ^= (v >> 16)
        return Double(v) / Double(UInt32.max)
    }

    private func valueNoise01f(x: Int, seed: UInt32) -> Float {
        var v = UInt32(bitPattern: Int32(truncatingIfNeeded: x)) &* 374761393
        v &+= seed &* 668265263
        v = (v ^ (v >> 13)) &* 1274126177
        v ^= (v >> 16)
        return Float(v) / Float(UInt32.max)
    }
}
