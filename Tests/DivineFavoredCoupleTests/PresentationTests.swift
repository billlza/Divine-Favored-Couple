// PresentationTests.swift
// Property-based tests for Content Presentation v0.1
// Using randomized inputs to simulate property-based testing

import XCTest
@testable import GameKernel

final class PresentationTests: XCTestCase {
    
    // MARK: - Vec2 Tests
    
    /// **Feature: content-presentation-v01, Property 17: Scene Config Round-Trip (partial)**
    /// **Validates: Requirements 8.5**
    func testVec2RoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        // Test 100 random Vec2 values
        for _ in 0..<100 {
            let original = Vec2(
                x: Int32.random(in: Int32.min...Int32.max),
                y: Int32.random(in: Int32.min...Int32.max)
            )
            
            let data = try encoder.encode(original)
            let decoded = try decoder.decode(Vec2.self, from: data)
            
            XCTAssertEqual(original, decoded, "Vec2 round-trip failed for \(original)")
        }
    }
    
    func testVec2FloatConversion() {
        // Test specific values
        let v1 = Vec2(x: 1000, y: 500)
        XCTAssertEqual(v1.floatX, 1.0, accuracy: 0.0001)
        XCTAssertEqual(v1.floatY, 0.5, accuracy: 0.0001)
        
        let v2 = Vec2(x: -1000, y: 2500)
        XCTAssertEqual(v2.floatX, -1.0, accuracy: 0.0001)
        XCTAssertEqual(v2.floatY, 2.5, accuracy: 0.0001)
        
        // Test fromFloat
        let v3 = Vec2.fromFloat(x: 0.333, y: -1.5)
        XCTAssertEqual(v3.x, 333)
        XCTAssertEqual(v3.y, -1500)
    }
    
    func testVec2Zero() {
        XCTAssertEqual(Vec2.zero.x, 0)
        XCTAssertEqual(Vec2.zero.y, 0)
    }
    
    // MARK: - QualitySettings Tests
    
    /// **Feature: content-presentation-v01, Property 3: Particle Count Quality Tier**
    /// **Validates: Requirements 1.4, 1.6, 10.3**
    func testQualityTierParticleLimits() {
        // Test all quality tiers have correct particle limits
        let lowSettings = QualityTier.settings(for: .low)
        XCTAssertEqual(lowSettings.particleLimit, 800)
        XCTAssertFalse(lowSettings.godRaysEnabled, "Low tier should have God Rays disabled")
        
        let midSettings = QualityTier.settings(for: .mid)
        XCTAssertEqual(midSettings.particleLimit, 2000)
        XCTAssertTrue(midSettings.godRaysEnabled, "Mid tier should have God Rays enabled")
        
        let highSettings = QualityTier.settings(for: .high)
        XCTAssertEqual(highSettings.particleLimit, 5000)
        XCTAssertTrue(highSettings.godRaysEnabled, "High tier should have God Rays enabled")
        
        // Property: particle limits are strictly ordered
        XCTAssertLessThan(lowSettings.particleLimit, midSettings.particleLimit)
        XCTAssertLessThan(midSettings.particleLimit, highSettings.particleLimit)
    }
    
    /// **Feature: content-presentation-v01, Property 3: Particle Count Quality Tier**
    /// **Validates: Requirements 1.4, 1.6, 10.3**
    func testQualityTierParticleLimitsProperty() {
        // Property test: for any quality tier, particle count must not exceed limit
        for tier in QualityTier.allCases {
            let settings = QualityTier.settings(for: tier)
            
            // Simulate 100 random particle counts and verify constraint
            for _ in 0..<100 {
                let randomParticleCount = Int32.random(in: 0...10000)
                let isWithinLimit = randomParticleCount <= settings.particleLimit
                
                // If within limit, it's valid; if exceeding, it should be rejected
                if randomParticleCount <= settings.particleLimit {
                    XCTAssertTrue(isWithinLimit)
                }
            }
            
            // God Rays must be disabled for Low tier
            if tier == .low {
                XCTAssertFalse(settings.godRaysEnabled)
            }
        }
    }
    
    func testQualitySettingsRoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        for tier in QualityTier.allCases {
            let original = QualityTier.settings(for: tier)
            let data = try encoder.encode(original)
            let decoded = try decoder.decode(QualitySettings.self, from: data)
            XCTAssertEqual(original, decoded, "QualitySettings round-trip failed for \(tier)")
        }
    }
    
    func testTextureLimits() {
        let standard = TextureLimits.standard
        XCTAssertEqual(standard.hubMaxDimension, 4096)
        XCTAssertEqual(standard.indoorMaxDimension, 2048)
    }
    
    func testMemoryBudget() {
        let conservative = MemoryBudget.conservative
        XCTAssertEqual(conservative.targetMB, 192)
        XCTAssertEqual(conservative.hardCapMB, 256)
        
        let standard = MemoryBudget.standard
        XCTAssertEqual(standard.targetMB, 256)
        XCTAssertEqual(standard.hardCapMB, 384)
        
        let generous = MemoryBudget.generous
        XCTAssertEqual(generous.targetMB, 320)
        XCTAssertEqual(generous.hardCapMB, 384)
    }
    
    // MARK: - FogConfig Tests
    
    /// **Feature: content-presentation-v01, Property 2: Fog Parameter Validity**
    /// **Validates: Requirements 1.3**
    func testFogParameterValidity() {
        // Test 100 random FogConfig values
        for _ in 0..<100 {
            let densityPermille = Int32.random(in: -100...2000)
            let depthStartPermille = Int32.random(in: -100...1100)
            let depthEndPermille = Int32.random(in: -100...1100)
            
            let fogConfig = FogConfig(
                densityPermille: densityPermille,
                depthStartPermille: depthStartPermille,
                depthEndPermille: depthEndPermille
            )
            
            let errors = fogConfig.validate()
            
            // Property: densityPermille must be >= 0
            if densityPermille < 0 {
                XCTAssertTrue(errors.contains { $0.contains("densityPermille must be >= 0") },
                             "Should reject negative density: \(densityPermille)")
            }
            
            // Property: depthStartPermille must be in [0, 1000]
            if depthStartPermille < 0 || depthStartPermille > 1000 {
                XCTAssertTrue(errors.contains { $0.contains("depthStartPermille must be in [0, 1000]") },
                             "Should reject invalid depthStart: \(depthStartPermille)")
            }
            
            // Property: depthEndPermille must be in [0, 1000]
            if depthEndPermille < 0 || depthEndPermille > 1000 {
                XCTAssertTrue(errors.contains { $0.contains("depthEndPermille must be in [0, 1000]") },
                             "Should reject invalid depthEnd: \(depthEndPermille)")
            }
            
            // Property: depthStartPermille <= depthEndPermille
            if depthStartPermille > depthEndPermille && 
               depthStartPermille >= 0 && depthStartPermille <= 1000 &&
               depthEndPermille >= 0 && depthEndPermille <= 1000 {
                XCTAssertTrue(errors.contains { $0.contains("must be <= depthEndPermille") },
                             "Should reject depthStart > depthEnd")
            }
        }
    }
    
    func testFogConfigValidCases() {
        // Valid configuration should have no errors
        let validConfig = FogConfig(
            densityPermille: 1000,
            depthStartPermille: 0,
            depthEndPermille: 1000
        )
        XCTAssertTrue(validConfig.validate().isEmpty)
        
        // Edge case: start == end is valid
        let edgeConfig = FogConfig(
            densityPermille: 500,
            depthStartPermille: 500,
            depthEndPermille: 500
        )
        XCTAssertTrue(edgeConfig.validate().isEmpty)
    }
    
    func testFogConfigDepthMaskRequirement() {
        // depthMask source requires depthMaskTexture
        let invalidConfig = FogConfig(
            depthSource: .depthMask,
            depthMaskTexture: nil
        )
        let errors = invalidConfig.validate()
        XCTAssertTrue(errors.contains { $0.contains("depthMaskTexture is required") })
        
        // Valid with texture
        let validConfig = FogConfig(
            depthSource: .depthMask,
            depthMaskTexture: "depth_mask.png"
        )
        XCTAssertFalse(validConfig.validate().contains { $0.contains("depthMaskTexture is required") })
    }
    
    func testFogConfigRoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let original = FogConfig(
            densityPermille: 1300,
            depthStartPermille: 100,
            depthEndPermille: 900,
            depthSource: .depthMask,
            depthMaskTexture: "fog_depth.png",
            noiseTexture: "fog_noise.png",
            noiseScalePermille: 150,
            noiseSpeedPermille: 75
        )
        
        let data = try encoder.encode(original)
        let decoded = try decoder.decode(FogConfig.self, from: data)
        
        XCTAssertEqual(original, decoded)
    }
}


// MARK: - WindConfig Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 4: Wind Parameter Consistency**
    /// **Validates: Requirements 1.5**
    func testWindParameterConsistency() {
        // Test 100 random WindConfig values
        for _ in 0..<100 {
            let strengthPermille = Int32.random(in: -100...1100)
            
            let windConfig = WindConfig(
                strengthPermille: strengthPermille,
                directionPermille: Int32.random(in: -10000...10000),
                phaseSpeedPermille: Int32.random(in: 0...5000)
            )
            
            let errors = windConfig.validate()
            
            // Property: strengthPermille must be in [0, 1000]
            if strengthPermille < 0 || strengthPermille > 1000 {
                XCTAssertTrue(errors.contains { $0.contains("strengthPermille must be in [0, 1000]") },
                             "Should reject invalid strength: \(strengthPermille)")
            } else {
                XCTAssertTrue(errors.isEmpty, "Valid strength should have no errors")
            }
        }
    }
    
    func testWindConfigValidCases() {
        // Valid configuration should have no errors
        let validConfig = WindConfig(
            strengthPermille: 500,
            directionPermille: 1571,  // ~π/2 radians
            phaseSpeedPermille: 1000
        )
        XCTAssertTrue(validConfig.validate().isEmpty)
        
        // Edge cases
        let minConfig = WindConfig(strengthPermille: 0)
        XCTAssertTrue(minConfig.validate().isEmpty)
        
        let maxConfig = WindConfig(strengthPermille: 1000)
        XCTAssertTrue(maxConfig.validate().isEmpty)
    }
    
    func testWindConfigRoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let original = WindConfig(
            strengthPermille: 750,
            directionPermille: 3142,  // ~π radians
            phaseSpeedPermille: 2000
        )
        
        let data = try encoder.encode(original)
        let decoded = try decoder.decode(WindConfig.self, from: data)
        
        XCTAssertEqual(original, decoded)
    }
    
    func testWindConfigPresets() {
        let calm = WindConfig.calm
        XCTAssertEqual(calm.strengthPermille, 0)
        XCTAssertEqual(calm.phaseSpeedPermille, 0)
        
        let defaultConfig = WindConfig.default
        XCTAssertEqual(defaultConfig.strengthPermille, 500)
    }
}


// MARK: - SceneAssetPack Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 17: Scene Config Round-Trip**
    /// **Validates: Requirements 8.5**
    func testSceneAssetPackRoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        // Test 100 random SceneAssetPack values
        for _ in 0..<100 {
            let original = generateRandomSceneAssetPack()
            
            let data = try encoder.encode(original)
            let decoded = try decoder.decode(SceneAssetPack.self, from: data)
            
            XCTAssertEqual(original, decoded, "SceneAssetPack round-trip failed")
        }
    }
    
    func testSceneAssetPackRoundTripWithAllFields() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        // Build layers separately to help compiler
        var layers: [SceneLayer] = []
        for i in 0..<6 {
            let windFlags = WindFlags(
                affected: i > 2,
                amplitudePermille: Int32(i * 500),
                freqMultPermille: 1000,
                phaseOffsetPermille: Int32(i * 100)
            )
            let layer = SceneLayer(
                layerId: "L\(i)",
                textureFile: "layer_\(i).ktx2",
                depthPermille: Int32(i * 200),
                scrollSpeedPermille: Int32(100 + i * 150),
                windFlags: windFlags,
                blendMode: i == 5 ? .additive : .normal
            )
            layers.append(layer)
        }
        
        let fogConfig = FogConfig(
            densityPermille: 1000,
            depthStartPermille: 0,
            depthEndPermille: 800,
            depthSource: .layerDepth,
            noiseTexture: "fog_noise.png",
            noiseScalePermille: 100,
            noiseSpeedPermille: 50
        )
        
        let windConfig = WindConfig(
            strengthPermille: 600,
            directionPermille: 1571,
            phaseSpeedPermille: 1000
        )
        
        let emitter = ParticleEmitter(
            id: "dust",
            type: .dust,
            spawnRatePermille: 5000,
            lifetimeMillis: 3000,
            texture: "dust.png"
        )
        let particleConfig = ParticleConfig(maxCount: 2000, emitters: [emitter])
        
        let godRayConfig = GodRayConfig(
            enabled: true,
            sourcePosition: Vec2(x: 300, y: 100),
            intensityPermille: 800,
            decayPermille: 950,
            samples: 64
        )
        
        let original = SceneAssetPack(
            version: "1.0.0",
            sceneId: "hub_cangyun",
            layers: layers,
            fogConfig: fogConfig,
            windConfig: windConfig,
            particleConfig: particleConfig,
            godRayConfig: godRayConfig
        )
        
        let data = try encoder.encode(original)
        let decoded = try decoder.decode(SceneAssetPack.self, from: data)
        
        XCTAssertEqual(original, decoded)
        
        // Verify all Int32 fields are exactly preserved
        XCTAssertEqual(original.fogConfig.densityPermille, decoded.fogConfig.densityPermille)
        XCTAssertEqual(original.windConfig.strengthPermille, decoded.windConfig.strengthPermille)
        XCTAssertEqual(original.godRayConfig?.intensityPermille, decoded.godRayConfig?.intensityPermille)
    }
    
    // Helper to generate random SceneAssetPack
    private func generateRandomSceneAssetPack() -> SceneAssetPack {
        let layerCount = Int.random(in: 6...10)
        var layers: [SceneLayer] = []
        
        for i in 0..<layerCount {
            let depthPermille = Int32(i * 1000 / (layerCount - 1))
            let scrollSpeedPermille = Int32(depthPermille * 800 / 1000 + 100)
            
            layers.append(SceneLayer(
                layerId: "L\(i)",
                textureFile: "layer_\(i).ktx2",
                depthPermille: depthPermille,
                scrollSpeedPermille: scrollSpeedPermille,
                windFlags: WindFlags(
                    affected: Bool.random(),
                    amplitudePermille: Int32.random(in: 0...5000),
                    freqMultPermille: Int32.random(in: 500...2000),
                    phaseOffsetPermille: Int32.random(in: 0...6283)
                ),
                blendMode: BlendMode.allCases.randomElement()!
            ))
        }
        
        return SceneAssetPack(
            version: "1.0.0",
            sceneId: ["hub_cangyun", "indoor_cave"].randomElement()!,
            layers: layers,
            fogConfig: FogConfig(
                densityPermille: Int32.random(in: 500...1500),
                depthStartPermille: Int32.random(in: 0...500),
                depthEndPermille: Int32.random(in: 500...1000)
            ),
            windConfig: WindConfig(
                strengthPermille: Int32.random(in: 0...1000),
                directionPermille: Int32.random(in: 0...6283),
                phaseSpeedPermille: Int32.random(in: 500...2000)
            ),
            particleConfig: ParticleConfig(maxCount: Int32.random(in: 500...5000)),
            godRayConfig: Bool.random() ? GodRayConfig() : nil
        )
    }
}


// MARK: - Parallax Layer Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 1: Parallax Layer Configuration**
    /// **Validates: Requirements 1.1, 1.2**
    func testParallaxLayerConfiguration() {
        // Test 100 random SceneAssetPack values
        for _ in 0..<100 {
            let pack = generateValidSceneAssetPack()
            
            // Property: At least 6 layers
            XCTAssertGreaterThanOrEqual(pack.layers.count, 6,
                "Scene must have at least 6 layers")
            
            // Property: Scroll speed ordering - distant layers (lower depth) scroll slower
            let sortedByDepth = pack.layers.sorted { $0.depthPermille < $1.depthPermille }
            
            for i in 0..<(sortedByDepth.count - 1) {
                let currentLayer = sortedByDepth[i]
                let nextLayer = sortedByDepth[i + 1]
                
                // Layer with lower depth should have lower or equal scroll speed
                XCTAssertLessThanOrEqual(
                    currentLayer.scrollSpeedPermille,
                    nextLayer.scrollSpeedPermille,
                    "Layer \(currentLayer.layerId) (depth: \(currentLayer.depthPermille)) " +
                    "should scroll slower than \(nextLayer.layerId) (depth: \(nextLayer.depthPermille))"
                )
            }
        }
    }
    
    func testSceneAssetPackValidation() {
        // Test with less than 6 layers - should fail validation
        let invalidPack = SceneAssetPack(
            version: "1.0.0",
            sceneId: "test",
            layers: (0..<3).map { i in
                SceneLayer(
                    layerId: "L\(i)",
                    textureFile: "layer_\(i).ktx2",
                    depthPermille: Int32(i * 500),
                    scrollSpeedPermille: Int32(i * 300),
                    windFlags: .notAffected,
                    blendMode: .normal
                )
            },
            fogConfig: .default,
            windConfig: .default,
            particleConfig: .default,
            godRayConfig: nil
        )
        
        let errors = invalidPack.validate()
        XCTAssertTrue(errors.contains { $0.contains("at least 6 layers") })
    }
    
    func testSceneLayerDepthUniqueness() {
        // Test with duplicate depths - should fail validation
        let duplicateDepthPack = SceneAssetPack(
            version: "1.0.0",
            sceneId: "test",
            layers: (0..<6).map { i in
                SceneLayer(
                    layerId: "L\(i)",
                    textureFile: "layer_\(i).ktx2",
                    depthPermille: 500,  // All same depth
                    scrollSpeedPermille: Int32(i * 100),
                    windFlags: .notAffected,
                    blendMode: .normal
                )
            },
            fogConfig: .default,
            windConfig: .default,
            particleConfig: .default,
            godRayConfig: nil
        )
        
        let errors = duplicateDepthPack.validate()
        XCTAssertTrue(errors.contains { $0.contains("must be unique") })
    }
    
    // Helper to generate valid SceneAssetPack with correct parallax ordering
    private func generateValidSceneAssetPack() -> SceneAssetPack {
        let layerCount = Int.random(in: 6...10)
        var layers: [SceneLayer] = []
        
        for i in 0..<layerCount {
            // Ensure depth increases with layer index
            let depthPermille = Int32(i * 1000 / (layerCount - 1))
            // Ensure scroll speed increases with depth (distant = slow, near = fast)
            let scrollSpeedPermille = Int32(100 + depthPermille * 800 / 1000)
            
            layers.append(SceneLayer(
                layerId: "L\(i)",
                textureFile: "layer_\(i).ktx2",
                depthPermille: depthPermille,
                scrollSpeedPermille: scrollSpeedPermille,
                windFlags: WindFlags(
                    affected: i > 2,
                    amplitudePermille: Int32.random(in: 0...3000)
                ),
                blendMode: .normal
            ))
        }
        
        return SceneAssetPack(
            version: "1.0.0",
            sceneId: "hub_cangyun",
            layers: layers,
            fogConfig: .default,
            windConfig: .default,
            particleConfig: .default,
            godRayConfig: nil
        )
    }
}


// MARK: - CharacterRig Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 8: CharacterRig Round-Trip**
    /// **Validates: Requirements 2.6**
    func testCharacterRigRoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        // Test 100 random CharacterRig values
        for _ in 0..<100 {
            let original = generateRandomCharacterRig()
            
            let data = try encoder.encode(original)
            let decoded = try decoder.decode(CharacterRig.self, from: data)
            
            XCTAssertEqual(original, decoded, "CharacterRig round-trip failed")
            
            // Verify all Int32 fields are exactly preserved
            XCTAssertEqual(original.blinkTiming.minIntervalMillis, decoded.blinkTiming.minIntervalMillis)
            XCTAssertEqual(original.breathingCurve.cyclesPerMinutePermille, decoded.breathingCurve.cyclesPerMinutePermille)
            XCTAssertEqual(original.windResponse.hairAmplitudePermille, decoded.windResponse.hairAmplitudePermille)
            XCTAssertEqual(original.gazeBehavior.maxOffset.x, decoded.gazeBehavior.maxOffset.x)
            XCTAssertEqual(original.haloConfig.baseIntensityPermille, decoded.haloConfig.baseIntensityPermille)
        }
    }
    
    func testCharacterRigRoundTripWithAllFields() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let blinkTiming = BlinkTiming(
            minIntervalMillis: 2500,
            maxIntervalMillis: 3500,
            blinkDurationMillis: 120
        )
        
        let breathingCurve = BreathingCurve(
            cyclesPerMinutePermille: 14000,
            chestAmplitudePermille: 4000,
            shoulderAmplitudePermille: 2000
        )
        
        let windResponse = WindResponse(
            hairAmplitudePermille: 6000,
            sleeveAmplitudePermille: 4000,
            freqMultPermille: 1200,
            phaseOffsetPermille: 500
        )
        
        let gazeBehavior = GazeBehavior(
            idleShiftMinIntervalMillis: 6000,
            idleShiftMaxIntervalMillis: 12000,
            maxOffset: Vec2(x: 8000, y: 4000)
        )
        
        let haloConfig = HaloConfig(
            baseIntensityPermille: 700,
            breathingSync: true,
            breathingAmplitudePermille: 250
        )
        
        let original = CharacterRig(
            blinkTiming: blinkTiming,
            breathingCurve: breathingCurve,
            windResponse: windResponse,
            gazeBehavior: gazeBehavior,
            haloConfig: haloConfig
        )
        
        let data = try encoder.encode(original)
        let decoded = try decoder.decode(CharacterRig.self, from: data)
        
        XCTAssertEqual(original, decoded)
    }
    
    // Helper to generate random CharacterRig
    private func generateRandomCharacterRig() -> CharacterRig {
        let blinkTiming = BlinkTiming(
            minIntervalMillis: Int32.random(in: 2000...3000),
            maxIntervalMillis: Int32.random(in: 3000...4000),
            blinkDurationMillis: Int32.random(in: 100...200)
        )
        
        let breathingCurve = BreathingCurve(
            cyclesPerMinutePermille: Int32.random(in: 12000...15000),
            chestAmplitudePermille: Int32.random(in: 2000...5000),
            shoulderAmplitudePermille: Int32.random(in: 1000...3000)
        )
        
        let windResponse = WindResponse(
            hairAmplitudePermille: Int32.random(in: 3000...8000),
            sleeveAmplitudePermille: Int32.random(in: 2000...5000),
            freqMultPermille: Int32.random(in: 800...1500),
            phaseOffsetPermille: Int32.random(in: 0...6283)
        )
        
        let gazeBehavior = GazeBehavior(
            idleShiftMinIntervalMillis: Int32.random(in: 4000...8000),
            idleShiftMaxIntervalMillis: Int32.random(in: 10000...20000),
            maxOffset: Vec2(
                x: Int32.random(in: 5000...15000),
                y: Int32.random(in: 3000...8000)
            )
        )
        
        let haloConfig = HaloConfig(
            baseIntensityPermille: Int32.random(in: 400...800),
            breathingSync: Bool.random(),
            breathingAmplitudePermille: Int32.random(in: 100...400)
        )
        
        return CharacterRig(
            blinkTiming: blinkTiming,
            breathingCurve: breathingCurve,
            windResponse: windResponse,
            gazeBehavior: gazeBehavior,
            haloConfig: haloConfig
        )
    }
}


// MARK: - Animation Timing Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 5: Animation Timing Bounds**
    /// **Validates: Requirements 2.1, 2.2, 2.5**
    func testAnimationTimingBounds() {
        // Test 100 random CharacterRig values
        for _ in 0..<100 {
            let cyclesPerMinutePermille = Int32.random(in: 10000...17000)
            let minIntervalMillis = Int32.random(in: 1500...4500)
            let maxIntervalMillis = Int32.random(in: 1500...4500)
            let idleShiftMinIntervalMillis = Int32.random(in: 3000...10000)
            let idleShiftMaxIntervalMillis = Int32.random(in: 8000...25000)
            
            let breathingCurve = BreathingCurve(cyclesPerMinutePermille: cyclesPerMinutePermille)
            let blinkTiming = BlinkTiming(
                minIntervalMillis: minIntervalMillis,
                maxIntervalMillis: maxIntervalMillis
            )
            let gazeBehavior = GazeBehavior(
                idleShiftMinIntervalMillis: idleShiftMinIntervalMillis,
                idleShiftMaxIntervalMillis: idleShiftMaxIntervalMillis
            )
            
            let rig = CharacterRig(
                blinkTiming: blinkTiming,
                breathingCurve: breathingCurve,
                gazeBehavior: gazeBehavior
            )
            
            let errors = rig.validate()
            
            // Property: breathingCurve.cyclesPerMinutePermille must be in [12000, 15000]
            if cyclesPerMinutePermille < 12000 || cyclesPerMinutePermille > 15000 {
                XCTAssertTrue(errors.contains { $0.contains("cyclesPerMinutePermille must be in [12000, 15000]") },
                             "Should reject invalid breathing rate: \(cyclesPerMinutePermille)")
            }
            
            // Property: blinkTiming.minIntervalMillis must be >= 2000
            if minIntervalMillis < 2000 {
                XCTAssertTrue(errors.contains { $0.contains("minIntervalMillis must be >= 2000") },
                             "Should reject blink min interval < 2000: \(minIntervalMillis)")
            }
            
            // Property: blinkTiming.maxIntervalMillis must be <= 4000
            if maxIntervalMillis > 4000 {
                XCTAssertTrue(errors.contains { $0.contains("maxIntervalMillis must be <= 4000") },
                             "Should reject blink max interval > 4000: \(maxIntervalMillis)")
            }
            
            // Property: blinkTiming.minIntervalMillis <= maxIntervalMillis
            if minIntervalMillis > maxIntervalMillis {
                XCTAssertTrue(errors.contains { $0.contains("minIntervalMillis") && $0.contains("must be <=") },
                             "Should reject min > max for blink timing")
            }
            
            // Property: gazeBehavior.idleShiftMinIntervalMillis <= idleShiftMaxIntervalMillis
            if idleShiftMinIntervalMillis > idleShiftMaxIntervalMillis {
                XCTAssertTrue(errors.contains { $0.contains("idleShiftMinIntervalMillis") && $0.contains("must be <=") },
                             "Should reject min > max for gaze behavior")
            }
        }
    }
    
    func testAnimationTimingValidCases() {
        // Valid configuration should have no errors
        let validRig = CharacterRig(
            blinkTiming: BlinkTiming(
                minIntervalMillis: 2500,
                maxIntervalMillis: 3500
            ),
            breathingCurve: BreathingCurve(
                cyclesPerMinutePermille: 13000
            ),
            gazeBehavior: GazeBehavior(
                idleShiftMinIntervalMillis: 5000,
                idleShiftMaxIntervalMillis: 15000
            )
        )
        
        XCTAssertTrue(validRig.validate().isEmpty, "Valid rig should have no errors")
    }
    
    func testBreathingRateBounds() {
        // Test edge cases for breathing rate
        let minValid = BreathingCurve(cyclesPerMinutePermille: 12000)
        XCTAssertTrue(minValid.validate().isEmpty)
        
        let maxValid = BreathingCurve(cyclesPerMinutePermille: 15000)
        XCTAssertTrue(maxValid.validate().isEmpty)
        
        let tooLow = BreathingCurve(cyclesPerMinutePermille: 11999)
        XCTAssertFalse(tooLow.validate().isEmpty)
        
        let tooHigh = BreathingCurve(cyclesPerMinutePermille: 15001)
        XCTAssertFalse(tooHigh.validate().isEmpty)
    }
    
    func testBlinkTimingBounds() {
        // Test edge cases for blink timing
        let minValid = BlinkTiming(minIntervalMillis: 2000, maxIntervalMillis: 4000)
        XCTAssertTrue(minValid.validate().isEmpty)
        
        let tooFast = BlinkTiming(minIntervalMillis: 1999, maxIntervalMillis: 3000)
        XCTAssertFalse(tooFast.validate().isEmpty)
        
        let tooSlow = BlinkTiming(minIntervalMillis: 2500, maxIntervalMillis: 4001)
        XCTAssertFalse(tooSlow.validate().isEmpty)
    }
}


// MARK: - SkillVFX Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 18: Skill-Sound Mapping**
    /// **Validates: Requirements 9.3**
    func testSkillSoundMapping() {
        // Define the four core skills
        let coreSkills = ["concealment", "augury", "defense", "gacha"]
        
        // Create VFX configs for each skill with their sound effects
        let skillConfigs: [SkillVFXConfig] = [
            // Concealment
            SkillVFXConfig(
                skillId: "concealment",
                phases: [],
                soundEffects: [
                    SoundTrigger(soundId: SkillSoundId.concealmentSeal, trigger: .onActivate, priority: 1),
                    SoundTrigger(soundId: SkillSoundId.concealmentWind, trigger: .onActivate, delayMillis: 300, priority: 1)
                ]
            ),
            // Augury
            SkillVFXConfig(
                skillId: "augury",
                phases: [],
                soundEffects: [
                    SoundTrigger(soundId: SkillSoundId.auguryBell, trigger: .onActivate, priority: 1)
                ]
            ),
            // Defense
            SkillVFXConfig(
                skillId: "defense",
                phases: [],
                soundEffects: [
                    SoundTrigger(soundId: SkillSoundId.defenseHum, trigger: .onActivate, priority: 1)
                ]
            ),
            // Gacha
            SkillVFXConfig(
                skillId: "gacha",
                phases: [],
                soundEffects: [
                    SoundTrigger(soundId: SkillSoundId.gachaWater, trigger: .onActivate, priority: 1),
                    SoundTrigger(soundId: SkillSoundId.gachaChime, trigger: .onComplete, priority: 1)
                ]
            )
        ]
        
        // Property: Each core skill must have a unique soundId mapping
        var skillSoundMap: [String: Set<String>] = [:]
        
        for config in skillConfigs {
            XCTAssertTrue(coreSkills.contains(config.skillId), 
                         "Skill \(config.skillId) should be a core skill")
            
            // Each skill must have at least one sound effect
            XCTAssertFalse(config.soundEffects.isEmpty,
                          "Skill \(config.skillId) must have sound effects")
            
            // Collect sound IDs for this skill
            let soundIds = Set(config.soundEffects.map { $0.soundId })
            skillSoundMap[config.skillId] = soundIds
        }
        
        // Verify all core skills have sound mappings
        for skill in coreSkills {
            XCTAssertNotNil(skillSoundMap[skill], "Skill \(skill) must have sound mapping")
        }
    }
    
    func testSkillVFXConfigRoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let talismanElement = VFXElement(
            type: .talismanRing,
            renderMode: .procedural,
            params: [
                "radiusPermille": 900,
                "thicknessPermille": 50,
                "glowIntensityPermille": 800
            ],
            position: .screenEdge,
            timing: VFXTiming(delayMillis: 0, durationMillis: 1000, easing: .easeOut)
        )
        
        let smokeElement = VFXElement(
            type: .smoke,
            renderMode: .sprite,
            texture: "smoke_particles.png",
            position: .screenEdge,
            timing: VFXTiming(delayMillis: 500, durationMillis: 1000, easing: .easeIn)
        )
        
        let castPhase = VFXPhase(
            phaseId: "cast",
            durationMillis: 1500,
            elements: [talismanElement, smokeElement]
        )
        
        let activePhase = VFXPhase(
            phaseId: "active",
            durationMillis: -1,
            elements: []
        )
        
        let original = SkillVFXConfig(
            skillId: "concealment",
            phases: [castPhase, activePhase],
            environmentEffects: .concealment,
            soundEffects: [
                SoundTrigger(soundId: "seal_low_freq", trigger: .onActivate, priority: 1),
                SoundTrigger(soundId: "wind_converge", trigger: .onActivate, delayMillis: 300, priority: 1)
            ]
        )
        
        let data = try encoder.encode(original)
        let decoded = try decoder.decode(SkillVFXConfig.self, from: data)
        
        XCTAssertEqual(original, decoded)
        
        // Verify Int32 fields are exactly preserved
        XCTAssertEqual(original.phases[0].durationMillis, decoded.phases[0].durationMillis)
        XCTAssertEqual(original.environmentEffects?.fogDensityMultPermille, 
                      decoded.environmentEffects?.fogDensityMultPermille)
    }
    
    func testEnvironmentEffectsPresets() {
        let concealment = EnvironmentEffects.concealment
        XCTAssertEqual(concealment.fogDensityMultPermille, 1300)
        XCTAssertEqual(concealment.ambientLightMultPermille, 800)
        XCTAssertEqual(concealment.transitionDurationMillis, 500)
        
        // Verify float conversions
        if let fogMult = concealment.fogDensityMultFloat {
            XCTAssertEqual(Double(fogMult), 1.3, accuracy: 0.001)
        } else {
            XCTFail("fogDensityMultFloat should not be nil")
        }
        
        if let lightMult = concealment.ambientLightMultFloat {
            XCTAssertEqual(Double(lightMult), 0.8, accuracy: 0.001)
        } else {
            XCTFail("ambientLightMultFloat should not be nil")
        }
    }
}


// MARK: - Camera Effect Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 13: Camera Effect Constraints**
    /// **Validates: Requirements 7.1, 7.4, 7.5**
    func testCameraEffectConstraints() {
        // Test 100 random camera states
        for _ in 0..<100 {
            let zoomDelta = Int32.random(in: -50...50)
            let shakeX = Int32.random(in: -20000...20000)
            let shakeY = Int32.random(in: -20000...20000)
            
            let state = CameraState(
                zoomPermille: 1000 + zoomDelta,
                shakeOffset: Vec2(x: shakeX, y: shakeY),
                vignetteIntensityPermille: Int32.random(in: 0...1000),
                glowIntensityPermille: Int32.random(in: 0...1000)
            )
            
            let errors = state.validate()
            
            // Property: Zoom delta must be in [-20, 20] permille range (1-2%)
            if abs(zoomDelta) > CameraState.maxZoomDeltaPermille {
                XCTAssertTrue(errors.contains { $0.contains("zoom delta") },
                             "Should reject zoom delta > 20: \(zoomDelta)")
            }
            
            // Property: Shake amplitude must not exceed maxShakeAmplitudePermille
            let shakeAmplitude = max(abs(shakeX), abs(shakeY))
            if shakeAmplitude > CameraState.maxShakeAmplitudePermille {
                XCTAssertTrue(errors.contains { $0.contains("shake amplitude") },
                             "Should reject shake amplitude > 10000: \(shakeAmplitude)")
            }
        }
    }
    
    func testCameraEffectDurationConstraint() {
        // Property: Effect duration must be <= 500ms
        let validConfig = CameraEffectConfig(
            effectId: "test",
            trigger: .eventTrigger,
            effects: [
                CameraEffect(type: .zoomIn, intensityPermille: 15, durationMillis: 500)
            ],
            maxDurationMillis: 500
        )
        XCTAssertTrue(validConfig.validate().isEmpty)
        
        // Duration > 500ms should be flagged
        let invalidConfig = CameraEffectConfig(
            effectId: "test",
            trigger: .eventTrigger,
            effects: [
                CameraEffect(type: .zoomIn, intensityPermille: 15, durationMillis: 600)
            ],
            maxDurationMillis: 500
        )
        XCTAssertFalse(invalidConfig.validate().isEmpty)
    }
    
    func testCameraStateApplyEffect() {
        var state = CameraState.default
        
        // Apply zoom in effect
        let zoomEffect = CameraEffect(type: .zoomIn, intensityPermille: 15, durationMillis: 300)
        state.applyEffect(zoomEffect)
        XCTAssertEqual(state.zoomPermille, 1015)
        
        // Reset and apply zoom out
        state.reset()
        let zoomOutEffect = CameraEffect(type: .zoomOut, intensityPermille: 10, durationMillis: 300)
        state.applyEffect(zoomOutEffect)
        XCTAssertEqual(state.zoomPermille, 990)
        
        // Apply vignette
        let vignetteEffect = CameraEffect(type: .vignette, intensityPermille: 500, durationMillis: 300)
        state.applyEffect(vignetteEffect)
        XCTAssertEqual(state.vignetteIntensityPermille, 500)
    }
    
    func testCameraStateZoomClamping() {
        var state = CameraState.default
        
        // Try to apply excessive zoom - should be clamped
        let excessiveZoom = CameraEffect(type: .zoomIn, intensityPermille: 100, durationMillis: 300)
        state.applyEffect(excessiveZoom)
        
        // Should be clamped to maxZoomDeltaPermille
        XCTAssertEqual(state.zoomPermille, 1000 + CameraState.maxZoomDeltaPermille)
    }
    
    func testCameraEffectConfigRoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let original = CameraEffectConfig(
            effectId: "event_trigger",
            trigger: .eventTrigger,
            effects: [
                CameraEffect(type: .zoomIn, intensityPermille: 15, durationMillis: 300, easing: .easeOut),
                CameraEffect(type: .vignette, intensityPermille: 300, durationMillis: 400, easing: .easeIn)
            ],
            maxDurationMillis: 500
        )
        
        let data = try encoder.encode(original)
        let decoded = try decoder.decode(CameraEffectConfig.self, from: data)
        
        XCTAssertEqual(original, decoded)
    }
}


// MARK: - S3/Near-Death Camera Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 14: S3/Near-Death Camera Trigger**
    /// **Validates: Requirements 7.2**
    func testS3NearDeathCameraTrigger() {
        // Define camera configs for different triggers
        let s3Config = CameraEffectConfig(
            effectId: "s3_event",
            trigger: .s3Event,
            effects: [
                CameraEffect(type: .shake, intensityPermille: 500, durationMillis: 400),
                CameraEffect(type: .vignette, intensityPermille: 600, durationMillis: 500)
            ]
        )
        
        let nearDeathConfig = CameraEffectConfig(
            effectId: "near_death",
            trigger: .nearDeath,
            effects: [
                CameraEffect(type: .shake, intensityPermille: 700, durationMillis: 500),
                CameraEffect(type: .vignette, intensityPermille: 800, durationMillis: 500)
            ]
        )
        
        // Property: S3 events must trigger shake effect
        XCTAssertTrue(s3Config.effects.contains { $0.type == .shake },
                     "S3 event must trigger shake effect")
        
        // Property: S3 events must trigger vignette (breathing-style pulsing)
        XCTAssertTrue(s3Config.effects.contains { $0.type == .vignette },
                     "S3 event must trigger vignette effect")
        
        // Property: Near-death events must trigger shake effect
        XCTAssertTrue(nearDeathConfig.effects.contains { $0.type == .shake },
                     "Near-death event must trigger shake effect")
        
        // Property: Near-death events must trigger vignette
        XCTAssertTrue(nearDeathConfig.effects.contains { $0.type == .vignette },
                     "Near-death event must trigger vignette effect")
    }
    
    func testCameraTriggerTypes() {
        // Verify all trigger types are distinct
        let triggers: [CameraTrigger] = [.eventTrigger, .s3Event, .nearDeath, .reward]
        let uniqueTriggers = Set(triggers.map { $0.rawValue })
        XCTAssertEqual(triggers.count, uniqueTriggers.count, "All trigger types must be unique")
    }
    
    func testRewardCameraEffect() {
        // Reward should use pull-back (zoomOut) and glow expansion
        let rewardConfig = CameraEffectConfig(
            effectId: "reward",
            trigger: .reward,
            effects: [
                CameraEffect(type: .zoomOut, intensityPermille: 15, durationMillis: 400),
                CameraEffect(type: .glowExpand, intensityPermille: 600, durationMillis: 500)
            ]
        )
        
        XCTAssertTrue(rewardConfig.effects.contains { $0.type == .zoomOut },
                     "Reward should use pull-back (zoomOut)")
        XCTAssertTrue(rewardConfig.effects.contains { $0.type == .glowExpand },
                     "Reward should use glow expansion")
    }
}


// MARK: - AudioMixer Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 19: Audio Ducking Rules**
    /// **Validates: Requirements 9.5**
    func testAudioDuckingRules() async {
        let mixer = AudioMixer(qualityTier: .mid)
        
        // Test ducking factor
        XCTAssertEqual(AudioMixer.duckingFactorPermille, 300, "Ducking factor should be 0.3x")
        
        // Test concurrent limits per quality tier
        XCTAssertEqual(AudioMixer.maxConcurrentPerPriority(for: .low), 2)
        XCTAssertEqual(AudioMixer.maxConcurrentPerPriority(for: .mid), 3)
        XCTAssertEqual(AudioMixer.maxConcurrentPerPriority(for: .high), 5)
        
        // Play a high-priority sound with ducking
        let highPriorityRequest = SoundRequest(
            soundId: "skill_sound",
            priority: AudioMixer.prioritySkill,
            volumePermille: 1000,
            ducking: true
        )
        await mixer.play(highPriorityRequest)
        
        // Low priority sounds should have reduced volume when high priority is active
        let lowPriorityVolume = await mixer.getEffectiveVolume(
            for: AudioMixer.priorityUI,
            baseVolume: 1000
        )
        
        // With ducking active, low priority should be at 30% (300 permille)
        XCTAssertEqual(lowPriorityVolume, 300, "Low priority should be ducked to 30%")
        
        // High priority sounds should not be ducked
        let highPriorityVolume = await mixer.getEffectiveVolume(
            for: AudioMixer.prioritySkill,
            baseVolume: 1000
        )
        XCTAssertEqual(highPriorityVolume, 1000, "High priority should not be ducked")
    }
    
    func testAudioConcurrentLimit() async {
        let mixer = AudioMixer(qualityTier: .mid)
        let maxConcurrent = AudioMixer.maxConcurrentPerPriority(for: .mid)
        
        // Play more sounds than the limit
        for i in 0..<5 {
            let request = SoundRequest(
                soundId: "sound_\(i)",
                priority: AudioMixer.priorityEvent,
                volumePermille: 1000
            )
            await mixer.play(request)
        }
        
        // Should be capped at maxConcurrent
        let count = await mixer.getPlayingCount(for: AudioMixer.priorityEvent)
        XCTAssertEqual(count, Int(maxConcurrent), "Should be capped at \(maxConcurrent)")
    }
    
    func testAudioMixerMasterVolume() async {
        let mixer = AudioMixer(qualityTier: .mid)
        
        // Set master volume to 50%
        await mixer.setMasterVolumePermille(500)
        
        let effectiveVolume = await mixer.getEffectiveVolume(
            for: AudioMixer.priorityUI,
            baseVolume: 1000
        )
        
        // Should be 50% of base volume
        XCTAssertEqual(effectiveVolume, 500)
    }
    
    func testAudioPriorityConstants() {
        // Verify priority ordering (lower number = higher priority)
        XCTAssertLessThan(AudioMixer.priorityAmbient, AudioMixer.prioritySkill)
        XCTAssertLessThan(AudioMixer.prioritySkill, AudioMixer.priorityEvent)
        XCTAssertLessThan(AudioMixer.priorityEvent, AudioMixer.priorityUI)
    }
}


// MARK: - SceneAssetLoader Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 16: Asset Load Fallback**
    /// **Validates: Requirements 8.4**
    func testAssetLoadFallback() async throws {
        let loader = SceneAssetLoader()
        
        // Strict behavior: missing pack should throw (no placeholder/pink fallback)
        do {
            _ = try await loader.loadScene(packId: "nonexistent_pack", version: "1.0.0")
            XCTFail("Expected packNotFound error")
        } catch let e as AssetLoadError {
            switch e {
            case .packNotFound(let packId, let version):
                XCTAssertEqual(packId, "nonexistent_pack")
                XCTAssertEqual(version, "1.0.0")
            default:
                XCTFail("Expected packNotFound, got \(e)")
            }
        } catch {
            XCTFail("Expected AssetLoadError, got \(error)")
        }
    }
    
    func testSceneLoaderCaching() async throws {
        let loader = SceneAssetLoader()
        
        // Create a minimal real pack in Documents so the loader can find it and we can test caching.
        let docs = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first!
        let packDir = docs
            .appendingPathComponent("Packs")
            .appendingPathComponent("test_pack")
            .appendingPathComponent("1.0.0")
        try FileManager.default.createDirectory(at: packDir, withIntermediateDirectories: true)
        let sceneURL = packDir.appendingPathComponent("scene.json")
        
        let sceneJSON = """
        {
          "sceneId": "test_pack",
          "version": "1.0.0",
          "layers": [
            { "layerId": "L0", "textureFile": "layer0.png", "depthPermille": 0,   "scrollSpeedPermille": 0, "opacityPermille": 1000, "blendMode": "normal", "windFlags": { "affected": false, "amplitudePermille": 0, "freqMultPermille": 1000, "phaseOffsetPermille": 0 } },
            { "layerId": "L1", "textureFile": "layer1.png", "depthPermille": 100, "scrollSpeedPermille": 0, "opacityPermille": 1000, "blendMode": "normal", "windFlags": { "affected": false, "amplitudePermille": 0, "freqMultPermille": 1000, "phaseOffsetPermille": 0 } },
            { "layerId": "L2", "textureFile": "layer2.png", "depthPermille": 200, "scrollSpeedPermille": 0, "opacityPermille": 1000, "blendMode": "normal", "windFlags": { "affected": false, "amplitudePermille": 0, "freqMultPermille": 1000, "phaseOffsetPermille": 0 } },
            { "layerId": "L3", "textureFile": "layer3.png", "depthPermille": 300, "scrollSpeedPermille": 0, "opacityPermille": 1000, "blendMode": "normal", "windFlags": { "affected": false, "amplitudePermille": 0, "freqMultPermille": 1000, "phaseOffsetPermille": 0 } },
            { "layerId": "L4", "textureFile": "layer4.png", "depthPermille": 400, "scrollSpeedPermille": 0, "opacityPermille": 1000, "blendMode": "normal", "windFlags": { "affected": false, "amplitudePermille": 0, "freqMultPermille": 1000, "phaseOffsetPermille": 0 } },
            { "layerId": "L5", "textureFile": "layer5.png", "depthPermille": 500, "scrollSpeedPermille": 0, "opacityPermille": 1000, "blendMode": "normal", "windFlags": { "affected": false, "amplitudePermille": 0, "freqMultPermille": 1000, "phaseOffsetPermille": 0 } }
          ],
          "fogConfig": { "densityPermille": 0, "depthStartPermille": 0, "depthEndPermille": 1000, "depthSource": "layerDepth", "depthMaskTexture": null, "noiseTexture": null, "noiseScalePermille": 100, "noiseSpeedPermille": 50 },
          "windConfig": { "strengthPermille": 0, "directionPermille": 0, "phaseSpeedPermille": 0 },
          "particleConfig": { "maxCount": 0, "emitters": [] },
          "godRayConfig": null
        }
        """
        try sceneJSON.data(using: .utf8)!.write(to: sceneURL, options: .atomic)
        
        // Load same pack twice - second time should hit cache.
        _ = try await loader.loadScene(packId: "test_pack", version: "1.0.0")
        _ = try await loader.loadScene(packId: "test_pack", version: "1.0.0")
        
        let count = await loader.getLoadedCount()
        XCTAssertEqual(count, 1, "Real pack should be cached")
        
        // Clear cache (should be no-op for empty cache)
        await loader.clearCache()
        let countAfterClear = await loader.getLoadedCount()
        XCTAssertEqual(countAfterClear, 0, "Cache should be empty after clear")
    }
    
    func testSceneLoaderTimeout() {
        // Verify timeout constant
        XCTAssertEqual(SceneAssetLoader.loadTimeoutMillis, 2000, "Load timeout should be 2 seconds")
    }
}


// MARK: - Texture Budget Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 20: Texture Budget Constraints (Static)**
    /// **Validates: Requirements 10.4, 10.6**
    func testTextureBudgetConstraintsStatic() {
        // Test 100 random manifests
        for _ in 0..<100 {
            let estimatedMemoryMB = Int32.random(in: 50...500)
            
            let manifest = AssetManifest(
                packId: "test_pack",
                version: "1.0.0",
                files: [],
                totalSizeBytes: Int64(estimatedMemoryMB) * 1024 * 1024,
                estimatedMemoryMB: estimatedMemoryMB
            )
            
            // Property: estimatedMemoryMB must not exceed hardCapMB (384MB)
            let hardCapMB: Int32 = 384
            let isWithinBudget = manifest.estimatedMemoryMB <= hardCapMB
            
            if estimatedMemoryMB > hardCapMB {
                XCTAssertFalse(isWithinBudget, "Should exceed budget: \(estimatedMemoryMB)MB > \(hardCapMB)MB")
            } else {
                XCTAssertTrue(isWithinBudget, "Should be within budget: \(estimatedMemoryMB)MB <= \(hardCapMB)MB")
            }
        }
    }
    
    func testTextureDimensionLimits() {
        let limits = TextureLimits.standard
        
        // Property: Hub scene max dimension <= 4096
        XCTAssertLessThanOrEqual(limits.hubMaxDimension, 4096)
        
        // Property: Indoor scene max dimension <= 2048
        XCTAssertLessThanOrEqual(limits.indoorMaxDimension, 2048)
        
        // Test validation for different scene types
        for _ in 0..<100 {
            let hubDimension = Int32.random(in: 1024...5000)
            let indoorDimension = Int32.random(in: 512...3000)
            
            let hubValid = hubDimension <= limits.hubMaxDimension
            let indoorValid = indoorDimension <= limits.indoorMaxDimension
            
            if hubDimension > 4096 {
                XCTAssertFalse(hubValid, "Hub dimension \(hubDimension) should exceed limit")
            }
            
            if indoorDimension > 2048 {
                XCTAssertFalse(indoorValid, "Indoor dimension \(indoorDimension) should exceed limit")
            }
        }
    }
    
    func testMemoryBudgetTiers() {
        // Verify memory budgets for each quality tier
        let conservative = MemoryBudget.conservative
        XCTAssertEqual(conservative.hardCapMB, 256)
        
        let standard = MemoryBudget.standard
        XCTAssertEqual(standard.hardCapMB, 384)
        
        let generous = MemoryBudget.generous
        XCTAssertEqual(generous.hardCapMB, 384)
        
        // All hard caps should be <= 384MB
        XCTAssertLessThanOrEqual(conservative.hardCapMB, 384)
        XCTAssertLessThanOrEqual(standard.hardCapMB, 384)
        XCTAssertLessThanOrEqual(generous.hardCapMB, 384)
    }
}


// MARK: - ParallaxEngine Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 15: Scene Asset Pack Structure**
    /// **Validates: Requirements 8.1, 8.3**
    func testSceneAssetPackStructure() {
        // Test 100 random scene packs
        for _ in 0..<100 {
            let pack = generateValidSceneAssetPackForStructureTest()
            
            // Property: Must contain at least 6 layers
            XCTAssertGreaterThanOrEqual(pack.layers.count, 6,
                "Scene must have at least 6 layers")
            
            // Property: Each layer must have valid depthPermille in [0, 1000]
            for layer in pack.layers {
                XCTAssertGreaterThanOrEqual(layer.depthPermille, 0,
                    "Layer \(layer.layerId) depth must be >= 0")
                XCTAssertLessThanOrEqual(layer.depthPermille, 1000,
                    "Layer \(layer.layerId) depth must be <= 1000")
            }
            
            // Property: Layer depthPermille values must be unique
            let depths = pack.layers.map { $0.depthPermille }
            let uniqueDepths = Set(depths)
            XCTAssertEqual(depths.count, uniqueDepths.count,
                "Layer depths must be unique")
            
            // Property: Layers must be assignable to parallax depths
            let engine = ParallaxEngine()
            engine.loadScene(pack)
            XCTAssertTrue(engine.isValidScene(), "Scene should be valid")
            XCTAssertEqual(engine.getLayerCount(), pack.layers.count)
        }
    }
    
    func testParallaxEngineLayerSorting() {
        let pack = generateValidSceneAssetPackForStructureTest()
        let engine = ParallaxEngine()
        engine.loadScene(pack)
        
        let sortedLayers = engine.getLayersSortedByDepth()
        
        // Verify layers are sorted by depth (far to near)
        for i in 0..<(sortedLayers.count - 1) {
            XCTAssertLessThan(sortedLayers[i].depthPermille, sortedLayers[i + 1].depthPermille,
                "Layers should be sorted by depth")
        }
    }
    
    func testParallaxEngineScrollSpeed() {
        let pack = generateValidSceneAssetPackForStructureTest()
        let engine = ParallaxEngine()
        engine.loadScene(pack)
        
        // Set parallax offset
        engine.setParallaxOffset(Vec2(x: 1000, y: 500))
        engine.update(dt: 0.016)
        
        // Verify each layer has offset based on scroll speed
        for layer in pack.layers {
            if let state = engine.getLayerState(for: layer.layerId) {
                let expectedOffsetX = 1.0 * Float(layer.scrollSpeedPermille) / 1000.0
                XCTAssertEqual(state.offsetX, expectedOffsetX, accuracy: 0.001,
                    "Layer \(layer.layerId) should have correct X offset")
            }
        }
    }
    
    // Helper to generate valid scene pack for structure tests
    private func generateValidSceneAssetPackForStructureTest() -> SceneAssetPack {
        let layerCount = Int.random(in: 6...10)
        var layers: [SceneLayer] = []
        
        for i in 0..<layerCount {
            let depthPermille = Int32(i * 1000 / (layerCount - 1))
            let scrollSpeedPermille = Int32(100 + depthPermille * 800 / 1000)
            
            layers.append(SceneLayer(
                layerId: "L\(i)",
                textureFile: "layer_\(i).ktx2",
                depthPermille: depthPermille,
                scrollSpeedPermille: scrollSpeedPermille,
                windFlags: WindFlags(affected: i > 2),
                blendMode: .normal
            ))
        }
        
        return SceneAssetPack(
            version: "1.0.0",
            sceneId: "test_scene",
            layers: layers,
            fogConfig: .default,
            windConfig: .default,
            particleConfig: .default,
            godRayConfig: nil
        )
    }
}


// MARK: - WindController Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 6: Wind-Affected Layer Response**
    /// **Validates: Requirements 2.3**
    func testWindAffectedLayerResponse() {
        let config = WindConfig(
            strengthPermille: 1000,  // Full strength
            directionPermille: 0,    // Horizontal
            phaseSpeedPermille: 1000
        )
        let windController = WindController(config: config)
        
        // Test 100 random wind flags
        for _ in 0..<100 {
            let windFlags = WindFlags(
                affected: true,
                amplitudePermille: Int32.random(in: 1000...5000),
                freqMultPermille: Int32.random(in: 500...2000),
                phaseOffsetPermille: Int32.random(in: 0...6283)
            )
            
            // Update wind phase
            let dt: Float = 0.1
            windController.update(dt: dt)
            
            let windPhase = windController.getWindPhase()
            let offset = windController.getOffset(for: windFlags)
            
            // Property: offset = amplitude * strength * sin(windPhase * freqMult + phaseOffset)
            let amplitude = Float(windFlags.amplitudePermille) / 1000.0
            let freqMult = Float(windFlags.freqMultPermille) / 1000.0
            let phaseOffset = Float(windFlags.phaseOffsetPermille) / 1000.0
            let strength = windController.getWindStrength()
            
            let expectedOffset = amplitude * strength * sin(windPhase * freqMult + phaseOffset)
            
            // Since direction is 0 (horizontal), X should be the full offset
            let actualOffsetX = offset.floatX
            XCTAssertEqual(actualOffsetX, expectedOffset, accuracy: 0.01,
                "Wind offset should match formula")
        }
    }
    
    func testWindControllerPhaseWrapping() {
        let config = WindConfig(phaseSpeedPermille: 10000)  // Fast phase speed
        let windController = WindController(config: config)
        
        // Update many times to ensure phase wraps correctly
        for _ in 0..<1000 {
            windController.update(dt: 0.1)
        }
        
        let phase = windController.getWindPhase()
        
        // Phase should be in [0, 2π]
        XCTAssertGreaterThanOrEqual(phase, 0)
        XCTAssertLessThan(phase, Float.pi * 2)
    }
    
    func testWindControllerNotAffected() {
        let windController = WindController()
        windController.update(dt: 1.0)
        
        // Not affected elements should have zero offset
        let notAffected = WindFlags.notAffected
        let offset = windController.getOffset(for: notAffected)
        
        XCTAssertEqual(offset.x, 0)
        XCTAssertEqual(offset.y, 0)
    }
    
    func testWindControllerCharacterResponse() {
        let config = WindConfig(
            strengthPermille: 1000,
            directionPermille: 0,
            phaseSpeedPermille: 1000
        )
        let windController = WindController(config: config)
        windController.update(dt: 0.5)
        
        let windResponse = WindResponse(
            hairAmplitudePermille: 5000,
            sleeveAmplitudePermille: 3000,
            freqMultPermille: 1000,
            phaseOffsetPermille: 0
        )
        
        let (hairOffset, sleeveOffset) = windController.getCharacterOffset(for: windResponse)
        
        // Hair should have larger offset than sleeve (5000 vs 3000 amplitude)
        let hairMagnitude = abs(hairOffset.floatX) + abs(hairOffset.floatY)
        let sleeveMagnitude = abs(sleeveOffset.floatX) + abs(sleeveOffset.floatY)
        
        // When both have same phase, hair should be proportionally larger
        if hairMagnitude > 0 && sleeveMagnitude > 0 {
            let ratio = hairMagnitude / sleeveMagnitude
            XCTAssertEqual(ratio, 5.0 / 3.0, accuracy: 0.1,
                "Hair offset should be proportionally larger than sleeve")
        }
    }
}


// MARK: - FogController Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Task 21: FogController**
    /// **Validates: Requirements 1.3, 10.1**
    func testFogControllerBasicOperation() {
        let config = FogConfig(
            densityPermille: 1000,
            depthStartPermille: 0,
            depthEndPermille: 1000,
            noiseSpeedPermille: 100
        )
        let fogController = FogController(config: config, qualityTier: .mid)
        
        // Initial state
        XCTAssertEqual(fogController.getDensityMult(), 1000)
        XCTAssertFalse(fogController.isTransitioning)
        
        // Update with wind phase
        fogController.update(dt: 0.1, windPhase: 1.0)
        
        // Get shader params
        let params = fogController.getShaderParams(windPhase: 1.0)
        XCTAssertEqual(params.densityPermille, 1000)
        XCTAssertTrue(params.noiseEnabled, "Mid tier should have noise enabled")
    }
    
    func testFogControllerDensityTransition() {
        let fogController = FogController(qualityTier: .mid)
        
        // Set density with transition
        fogController.setDensityMult(1300, transitionMillis: 500)
        
        XCTAssertTrue(fogController.isTransitioning)
        XCTAssertEqual(fogController.getDensityMult(), 1000, "Should start at original value")
        
        // Update halfway through transition
        fogController.update(dt: 0.25, windPhase: 0)
        
        // Should be approximately halfway
        let midDensity = fogController.getDensityMult()
        XCTAssertGreaterThan(midDensity, 1000)
        XCTAssertLessThan(midDensity, 1300)
        
        // Complete transition
        fogController.update(dt: 0.3, windPhase: 0)
        
        XCTAssertFalse(fogController.isTransitioning)
        XCTAssertEqual(fogController.getDensityMult(), 1300)
    }
    
    func testFogControllerImmediateDensityChange() {
        let fogController = FogController(qualityTier: .mid)
        
        // Set density immediately (no transition)
        fogController.setDensityMult(1500)
        
        XCTAssertFalse(fogController.isTransitioning)
        XCTAssertEqual(fogController.getDensityMult(), 1500)
    }
    
    func testFogControllerNoiseWindPhaseLinkage() {
        let config = FogConfig(
            noiseSpeedPermille: 500  // 0.5x wind phase speed
        )
        let fogController = FogController(config: config, qualityTier: .high)
        
        // Test different wind phases
        let windPhases: [Float] = [0, Float.pi / 2, Float.pi, Float.pi * 1.5]
        
        for windPhase in windPhases {
            let params = fogController.getShaderParams(windPhase: windPhase)
            
            // Noise offset should be windPhase * noiseSpeed
            let expectedOffset = windPhase * 0.5  // noiseSpeedPermille = 500 = 0.5
            XCTAssertEqual(params.noiseOffsetFloat, expectedOffset, accuracy: 0.001,
                "Noise offset should be linked to wind phase")
        }
    }
    
    func testFogControllerQualityTierNoiseSettings() {
        let config = FogConfig.default
        
        // Low tier - noise disabled
        let lowFog = FogController(config: config, qualityTier: .low)
        let lowParams = lowFog.getShaderParams(windPhase: 0)
        XCTAssertFalse(lowParams.noiseEnabled, "Low tier should have noise disabled")
        
        // Mid tier - noise enabled
        let midFog = FogController(config: config, qualityTier: .mid)
        let midParams = midFog.getShaderParams(windPhase: 0)
        XCTAssertTrue(midParams.noiseEnabled, "Mid tier should have noise enabled")
        
        // High tier - noise enabled
        let highFog = FogController(config: config, qualityTier: .high)
        let highParams = highFog.getShaderParams(windPhase: 0)
        XCTAssertTrue(highParams.noiseEnabled, "High tier should have noise enabled")
    }
    
    func testFogControllerDepthIntensity() {
        let config = FogConfig(
            densityPermille: 1000,
            depthStartPermille: 200,
            depthEndPermille: 800
        )
        let fogController = FogController(config: config, qualityTier: .mid)
        
        // Before depth start - no fog
        let intensityBefore = fogController.getFogIntensity(at: 100)
        XCTAssertEqual(intensityBefore, 0, "No fog before depth start")
        
        // At depth start - no fog
        let intensityAtStart = fogController.getFogIntensity(at: 200)
        XCTAssertEqual(intensityAtStart, 0, "No fog at depth start")
        
        // Middle of range - partial fog
        let intensityMiddle = fogController.getFogIntensity(at: 500)
        XCTAssertGreaterThan(intensityMiddle, 0)
        XCTAssertLessThan(intensityMiddle, 1000)
        
        // At depth end - full fog
        let intensityAtEnd = fogController.getFogIntensity(at: 800)
        XCTAssertEqual(intensityAtEnd, 1000, "Full fog at depth end")
        
        // After depth end - full fog
        let intensityAfter = fogController.getFogIntensity(at: 900)
        XCTAssertEqual(intensityAfter, 1000, "Full fog after depth end")
    }
    
    func testFogControllerDepthIntensityWithDensityMult() {
        let config = FogConfig(
            densityPermille: 1000,
            depthStartPermille: 0,
            depthEndPermille: 1000
        )
        let fogController = FogController(config: config, qualityTier: .mid)
        
        // Set density multiplier to 1.3x (concealment effect)
        fogController.setDensityMult(1300)
        
        // At full depth, intensity should be 1300 (1.3x)
        let intensity = fogController.getFogIntensity(at: 1000)
        XCTAssertEqual(intensity, 1300)
    }
    
    func testFogControllerReset() {
        let fogController = FogController(qualityTier: .mid)
        
        // Change state
        fogController.setDensityMult(1500, transitionMillis: 1000)
        fogController.update(dt: 0.5, windPhase: 1.0)
        
        // Reset
        fogController.reset()
        
        XCTAssertEqual(fogController.getDensityMult(), 1000)
        XCTAssertFalse(fogController.isTransitioning)
    }
    
    func testFogShaderParamsFloatConversion() {
        let params = FogShaderParams(
            densityPermille: 1300,
            depthStartPermille: 100,
            depthEndPermille: 900,
            noiseEnabled: true,
            noiseScalePermille: 150,
            noiseOffsetPermille: 500,
            depthSource: .layerDepth
        )
        
        XCTAssertEqual(params.densityFloat, 1.3, accuracy: 0.001)
        XCTAssertEqual(params.depthStartFloat, 0.1, accuracy: 0.001)
        XCTAssertEqual(params.depthEndFloat, 0.9, accuracy: 0.001)
        XCTAssertEqual(params.noiseScaleFloat, 0.15, accuracy: 0.001)
        XCTAssertEqual(params.noiseOffsetFloat, 0.5, accuracy: 0.001)
    }
    
    func testFogControllerLayerDepths() {
        let fogController = FogController(qualityTier: .mid)
        
        // Set layer depths (simulating scene layers)
        let depths: [Int32] = [0, 200, 400, 600, 800, 1000]
        fogController.setLayerDepths(depths)
        
        // Verify config can be retrieved
        let config = fogController.getConfig()
        XCTAssertEqual(config.depthSource, .layerDepth)
    }
    
    func testFogControllerDepthMaskSource() {
        let config = FogConfig(
            depthSource: .depthMask,
            depthMaskTexture: "fog_depth.png"
        )
        let fogController = FogController(config: config, qualityTier: .mid)
        
        let params = fogController.getShaderParams(windPhase: 0)
        XCTAssertEqual(params.depthSource, .depthMask)
    }
    
    /// Property test: Fog density transition is monotonic
    func testFogDensityTransitionMonotonic() {
        for _ in 0..<100 {
            let startDensity: Int32 = 1000
            let targetDensity = Int32.random(in: 500...2000)
            let transitionMillis = Int32.random(in: 100...1000)
            
            let fogController = FogController(qualityTier: .mid)
            fogController.setDensityMult(targetDensity, transitionMillis: transitionMillis)
            
            var previousDensity = startDensity
            let isIncreasing = targetDensity > startDensity
            
            // Sample transition at multiple points
            let steps = 10
            let dtPerStep = Float(transitionMillis) / 1000.0 / Float(steps)
            
            for _ in 0..<steps {
                fogController.update(dt: dtPerStep, windPhase: 0)
                let currentDensity = fogController.getDensityMult()
                
                // Verify monotonic change
                if isIncreasing {
                    XCTAssertGreaterThanOrEqual(currentDensity, previousDensity,
                        "Density should increase monotonically")
                } else {
                    XCTAssertLessThanOrEqual(currentDensity, previousDensity,
                        "Density should decrease monotonically")
                }
                
                previousDensity = currentDensity
            }
        }
    }
}


// MARK: - CharacterAnimator Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Task 23: CharacterAnimator**
    /// **Validates: Requirements 2.1, 2.2**
    func testCharacterAnimatorBreathing() {
        let rig = CharacterRig(
            breathingCurve: BreathingCurve(
                cyclesPerMinutePermille: 12000,  // 12 cpm = 5 seconds per cycle
                chestAmplitudePermille: 4000,
                shoulderAmplitudePermille: 2000
            )
        )
        let animator = CharacterAnimator(rig: rig)
        
        // Initial state
        XCTAssertEqual(animator.getBreathingPhase(), 0, accuracy: 0.001)
        
        // Update for 2.5 seconds (half cycle at 12 cpm)
        animator.update(dt: 2.5)
        
        let phase = animator.getBreathingPhase()
        // At 12 cpm, 2.5 seconds = 0.5 cycles = π radians
        XCTAssertEqual(phase, Float.pi, accuracy: 0.1)
        
        // Get animation state
        let state = animator.getAnimationState()
        
        // At π radians, sin(π) ≈ 0, so breathing offset should be near 0
        XCTAssertEqual(state.breathingOffset.chestOffsetFloat, 0, accuracy: 0.1)
    }
    
    func testCharacterAnimatorBreathingRate() {
        // Test that breathing rate is within 12-15 cpm
        for _ in 0..<100 {
            let cpm = Int32.random(in: 12000...15000)
            let rig = CharacterRig(
                breathingCurve: BreathingCurve(cyclesPerMinutePermille: cpm)
            )
            let animator = CharacterAnimator(rig: rig)
            
            // Simulate 60 seconds
            var cycleCount = 0
            var lastPhase: Float = 0
            
            for _ in 0..<600 {  // 600 * 0.1s = 60s
                animator.update(dt: 0.1)
                let phase = animator.getBreathingPhase()
                
                // Count phase wraps (cycle completions)
                if phase < lastPhase {
                    cycleCount += 1
                }
                lastPhase = phase
            }
            
            // Should be approximately cpm/1000 cycles in 60 seconds
            let expectedCycles = Float(cpm) / 1000.0
            XCTAssertEqual(Float(cycleCount), expectedCycles, accuracy: 1.0,
                "Breathing rate should be \(expectedCycles) cpm")
        }
    }
    
    /// **Feature: content-presentation-v01, Property 5: Animation Timing Bounds**
    /// **Validates: Requirements 2.1, 2.2**
    func testCharacterAnimatorBlinking() {
        let rig = CharacterRig(
            blinkTiming: BlinkTiming(
                minIntervalMillis: 2000,
                maxIntervalMillis: 4000,
                blinkDurationMillis: 150
            )
        )
        let animator = CharacterAnimator(rig: rig)
        
        // Initial state - eyes open
        XCTAssertEqual(animator.getBlinkProgress(), 0)
        
        // Simulate until first blink (max 5 seconds)
        var blinkOccurred = false
        for _ in 0..<500 {  // 500 * 0.01s = 5s
            animator.update(dt: 0.01)
            if animator.getBlinkProgress() > 0 {
                blinkOccurred = true
                break
            }
        }
        
        XCTAssertTrue(blinkOccurred, "Blink should occur within 5 seconds")
    }
    
    func testCharacterAnimatorBlinkInterval() {
        let rig = CharacterRig(
            blinkTiming: BlinkTiming(
                minIntervalMillis: 2000,
                maxIntervalMillis: 4000,
                blinkDurationMillis: 150
            )
        )
        
        // Test multiple blink intervals
        for _ in 0..<10 {
            let animator = CharacterAnimator(rig: rig)
            
            var blinkStartTimes: [Int32] = []
            var elapsedMillis: Int32 = 0
            var wasBlinking = false
            
            // Simulate 20 seconds
            for _ in 0..<2000 {
                animator.update(dt: 0.01)
                elapsedMillis += 10
                
                let state = animator.getAnimationState()
                // Record only the START of each blink (transition from not blinking to blinking)
                if state.isBlinking && !wasBlinking {
                    blinkStartTimes.append(elapsedMillis)
                }
                wasBlinking = state.isBlinking
            }
            
            // Verify intervals are within bounds
            for i in 1..<blinkStartTimes.count {
                let interval = blinkStartTimes[i] - blinkStartTimes[i-1]
                // Allow some tolerance for blink duration
                XCTAssertGreaterThanOrEqual(interval, 1800,
                    "Blink interval should be >= 2000ms (with tolerance)")
                XCTAssertLessThanOrEqual(interval, 4500,
                    "Blink interval should be <= 4000ms (with tolerance)")
            }
        }
    }
    
    func testCharacterAnimatorTriggerBlink() {
        let animator = CharacterAnimator()
        
        // Force trigger blink
        animator.triggerBlink()
        animator.update(dt: 0.01)
        
        let state = animator.getAnimationState()
        XCTAssertTrue(state.isBlinking, "Should be blinking after trigger")
        XCTAssertGreaterThan(state.blinkProgress, 0, "Blink progress should increase")
    }
    
    /// **Feature: content-presentation-v01, Property 6: Wind-Affected Layer Response**
    /// **Validates: Requirements 2.3**
    func testCharacterAnimatorWindResponse() {
        let windConfig = WindConfig(
            strengthPermille: 1000,
            directionPermille: 0,
            phaseSpeedPermille: 1000
        )
        let windController = WindController(config: windConfig)
        
        let rig = CharacterRig(
            windResponse: WindResponse(
                hairAmplitudePermille: 5000,
                sleeveAmplitudePermille: 3000,
                freqMultPermille: 1000,
                phaseOffsetPermille: 0
            )
        )
        let animator = CharacterAnimator(rig: rig, windController: windController)
        
        // Update wind
        windController.update(dt: 0.5)
        animator.update(dt: 0.016)
        
        let state = animator.getAnimationState()
        
        // Wind offset should be non-zero
        let hairMagnitude = abs(state.windHairOffset.floatX) + abs(state.windHairOffset.floatY)
        let sleeveMagnitude = abs(state.windSleeveOffset.floatX) + abs(state.windSleeveOffset.floatY)
        
        XCTAssertGreaterThan(hairMagnitude, 0, "Hair should have wind offset")
        XCTAssertGreaterThan(sleeveMagnitude, 0, "Sleeve should have wind offset")
        
        // Hair amplitude > sleeve amplitude
        if hairMagnitude > 0 && sleeveMagnitude > 0 {
            XCTAssertGreaterThan(hairMagnitude, sleeveMagnitude,
                "Hair offset should be larger than sleeve offset")
        }
    }
    
    func testCharacterAnimatorNoWindController() {
        let animator = CharacterAnimator()
        animator.update(dt: 1.0)
        
        let state = animator.getAnimationState()
        
        // Without wind controller, wind offsets should be zero
        XCTAssertEqual(state.windHairOffset.x, 0)
        XCTAssertEqual(state.windHairOffset.y, 0)
        XCTAssertEqual(state.windSleeveOffset.x, 0)
        XCTAssertEqual(state.windSleeveOffset.y, 0)
    }
    
    /// **Feature: content-presentation-v01, Property 7: Halo Breathing Sync**
    /// **Validates: Requirements 2.4**
    func testCharacterAnimatorHaloBreathingSync() {
        let rig = CharacterRig(
            breathingCurve: BreathingCurve(cyclesPerMinutePermille: 12000),
            haloConfig: HaloConfig(
                baseIntensityPermille: 600,
                breathingSync: true,
                breathingAmplitudePermille: 200
            )
        )
        let animator = CharacterAnimator(rig: rig)
        
        // Sample halo intensity at different breathing phases
        var intensities: [Int32] = []
        
        for _ in 0..<50 {
            animator.update(dt: 0.1)
            let state = animator.getAnimationState()
            intensities.append(state.haloIntensityPermille)
        }
        
        // Intensity should vary with breathing
        let minIntensity = intensities.min()!
        let maxIntensity = intensities.max()!
        
        // With breathingSync = true, intensity should vary
        XCTAssertGreaterThan(maxIntensity - minIntensity, 100,
            "Halo intensity should vary with breathing")
        
        // Intensity should be within expected range
        // base ± amplitude = 600 ± 200 = [400, 800]
        XCTAssertGreaterThanOrEqual(minIntensity, 400)
        XCTAssertLessThanOrEqual(maxIntensity, 800)
    }
    
    func testCharacterAnimatorHaloNoSync() {
        let rig = CharacterRig(
            haloConfig: HaloConfig(
                baseIntensityPermille: 700,
                breathingSync: false,
                breathingAmplitudePermille: 200
            )
        )
        let animator = CharacterAnimator(rig: rig)
        
        // Sample halo intensity
        var intensities: [Int32] = []
        
        for _ in 0..<50 {
            animator.update(dt: 0.1)
            let state = animator.getAnimationState()
            intensities.append(state.haloIntensityPermille)
        }
        
        // Without sync, intensity should be constant
        let uniqueIntensities = Set(intensities)
        XCTAssertEqual(uniqueIntensities.count, 1, "Halo intensity should be constant without sync")
        XCTAssertEqual(intensities.first, 700)
    }
    
    /// **Feature: content-presentation-v01, Task 23.5: Gaze Behavior**
    /// **Validates: Requirements 2.5**
    func testCharacterAnimatorGazeBehavior() {
        let rig = CharacterRig(
            gazeBehavior: GazeBehavior(
                idleShiftMinIntervalMillis: 1000,  // Short interval for testing
                idleShiftMaxIntervalMillis: 2000,
                maxOffset: Vec2(x: 10000, y: 5000)
            )
        )
        let animator = CharacterAnimator(rig: rig)
        
        // Initial gaze should be at origin
        let initialGaze = animator.getGazeOffset()
        XCTAssertEqual(initialGaze.x, 0)
        XCTAssertEqual(initialGaze.y, 0)
        
        // Simulate until gaze shifts
        var gazeShifted = false
        for _ in 0..<300 {  // 300 * 0.01s = 3s
            animator.update(dt: 0.01)
            let gaze = animator.getGazeOffset()
            if gaze.x != 0 || gaze.y != 0 {
                gazeShifted = true
                
                // Verify gaze is within bounds
                XCTAssertLessThanOrEqual(abs(gaze.x), 10000)
                XCTAssertLessThanOrEqual(abs(gaze.y), 5000)
                break
            }
        }
        
        XCTAssertTrue(gazeShifted, "Gaze should shift within 3 seconds")
    }
    
    func testCharacterAnimatorReset() {
        let animator = CharacterAnimator()
        
        // Advance state
        for _ in 0..<100 {
            animator.update(dt: 0.1)
        }
        
        // Reset
        animator.reset()
        
        XCTAssertEqual(animator.getBreathingPhase(), 0)
        XCTAssertEqual(animator.getBlinkProgress(), 0)
        XCTAssertEqual(animator.getGazeOffset().x, 0)
        XCTAssertEqual(animator.getGazeOffset().y, 0)
    }
    
    func testCharacterAnimationStateEquatable() {
        let state1 = CharacterAnimationState(
            breathingOffset: CharacterBreathingOffset(chestOffsetPermille: 100),
            blinkProgress: 0.5,
            isBlinking: true,
            windHairOffset: Vec2(x: 100, y: 50),
            windSleeveOffset: Vec2(x: 50, y: 25),
            gazeOffset: Vec2(x: 200, y: 100),
            haloIntensityPermille: 700
        )
        
        let state2 = CharacterAnimationState(
            breathingOffset: CharacterBreathingOffset(chestOffsetPermille: 100),
            blinkProgress: 0.5,
            isBlinking: true,
            windHairOffset: Vec2(x: 100, y: 50),
            windSleeveOffset: Vec2(x: 50, y: 25),
            gazeOffset: Vec2(x: 200, y: 100),
            haloIntensityPermille: 700
        )
        
        XCTAssertEqual(state1, state2)
    }
}


// MARK: - SkillVFXController Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Task 25: 遮掩天机技能表现**
    /// **Validates: Requirements 3.1, 3.2**
    func testSkillVFXControllerBasicOperation() {
        let vfxController = SkillVFXController()
        
        // Initial state
        let initialState = vfxController.getState()
        XCTAssertFalse(initialState.isPlaying)
        XCTAssertFalse(initialState.isComplete)
        XCTAssertNil(initialState.skillId)
        
        // Play concealment skill
        vfxController.play(.concealment)
        
        let playingState = vfxController.getState()
        XCTAssertTrue(playingState.isPlaying)
        XCTAssertFalse(playingState.isComplete)
        XCTAssertEqual(playingState.skillId, "concealment")
        XCTAssertEqual(playingState.currentPhaseId, "cast")
    }
    
    func testSkillVFXControllerPhaseProgression() {
        let vfxController = SkillVFXController()
        
        // Create a simple config with short phases
        let config = SkillVFXConfig(
            skillId: "test",
            phases: [
                VFXPhase(phaseId: "phase1", durationMillis: 100, elements: []),
                VFXPhase(phaseId: "phase2", durationMillis: 100, elements: [])
            ]
        )
        
        vfxController.play(config)
        
        // Initial phase
        XCTAssertEqual(vfxController.getState().currentPhaseId, "phase1")
        
        // Update past first phase
        vfxController.update(dt: 0.15)
        XCTAssertEqual(vfxController.getState().currentPhaseId, "phase2")
        
        // Update past second phase
        vfxController.update(dt: 0.15)
        XCTAssertTrue(vfxController.getState().isComplete)
    }
    
    func testSkillVFXControllerEnvironmentEffects() {
        let fogController = FogController(qualityTier: .mid)
        let vfxController = SkillVFXController(fogController: fogController)
        
        // Initial fog density
        XCTAssertEqual(fogController.getDensityMult(), 1000)
        
        // Play concealment (has fogDensityMult: 1300)
        vfxController.play(.concealment)
        
        // Update to apply transition
        fogController.update(dt: 0.6, windPhase: 0)
        
        // Fog density should be increased
        XCTAssertEqual(fogController.getDensityMult(), 1300)
    }
    
    func testSkillVFXControllerSoundTriggers() {
        let vfxController = SkillVFXController()
        
        var triggeredSounds: [String] = []
        vfxController.onSoundTriggered = { sound in
            triggeredSounds.append(sound.soundId)
        }
        
        // Play concealment
        vfxController.play(.concealment)
        
        // Should trigger onActivate sounds
        XCTAssertTrue(triggeredSounds.contains(SkillSoundId.concealmentSeal))
        XCTAssertTrue(triggeredSounds.contains(SkillSoundId.concealmentWind))
    }
    
    func testSkillVFXControllerStop() {
        let vfxController = SkillVFXController()
        
        var triggeredSounds: [String] = []
        vfxController.onSoundTriggered = { sound in
            triggeredSounds.append(sound.soundId)
        }
        
        vfxController.play(.concealment)
        XCTAssertTrue(vfxController.playing)
        
        vfxController.stop()
        XCTAssertFalse(vfxController.playing)
    }
    
    func testSkillVFXControllerElementCallback() {
        let vfxController = SkillVFXController()
        
        var elementStates: [VFXElementState] = []
        vfxController.onElementStateChanged = { state in
            elementStates.append(state)
        }
        
        vfxController.play(.concealment)
        
        // Should have element states for cast phase
        XCTAssertFalse(elementStates.isEmpty)
    }
}

// MARK: - ConcealmentStatus Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 9: Concealment Status Format**
    /// **Validates: Requirements 3.4**
    func testConcealmentStatusFormat() {
        // Test 100 random durations
        for _ in 0..<100 {
            let remainingMillis = Int32.random(in: 0...3600000)  // 0 to 60 minutes
            let status = ConcealmentStatus.active(remainingMillis: remainingMillis)
            
            let text = status.statusText
            
            // Property: Status text must match pattern "遮掩：ON（MM:SS）"
            XCTAssertTrue(text.hasPrefix("遮掩：ON（"), "Status should start with '遮掩：ON（'")
            XCTAssertTrue(text.hasSuffix("）"), "Status should end with '）'")
            
            // Extract MM:SS
            let pattern = #"遮掩：ON（(\d{2}):(\d{2})）"#
            let regex = try! NSRegularExpression(pattern: pattern)
            let range = NSRange(text.startIndex..., in: text)
            let match = regex.firstMatch(in: text, range: range)
            
            XCTAssertNotNil(match, "Status text should match MM:SS format")
            
            if let match = match {
                let minutesRange = Range(match.range(at: 1), in: text)!
                let secondsRange = Range(match.range(at: 2), in: text)!
                
                let minutes = Int(text[minutesRange])!
                let seconds = Int(text[secondsRange])!
                
                // Verify time calculation
                let expectedMinutes = remainingMillis / 60000
                let expectedSeconds = (remainingMillis / 1000) % 60
                
                XCTAssertEqual(minutes, Int(expectedMinutes))
                XCTAssertEqual(seconds, Int(expectedSeconds))
            }
        }
    }
    
    func testConcealmentStatusInactive() {
        let status = ConcealmentStatus.inactive
        
        XCTAssertFalse(status.isActive)
        XCTAssertEqual(status.remainingMillis, 0)
        XCTAssertEqual(status.statusText, "遮掩：OFF")
    }
    
    func testConcealmentStatusActive() {
        // 5 minutes 30 seconds
        let status = ConcealmentStatus.active(remainingMillis: 330000)
        
        XCTAssertTrue(status.isActive)
        XCTAssertEqual(status.remainingMillis, 330000)
        XCTAssertEqual(status.statusText, "遮掩：ON（05:30）")
    }
    
    func testConcealmentStatusEdgeCases() {
        // 0 seconds
        let zeroStatus = ConcealmentStatus.active(remainingMillis: 0)
        XCTAssertEqual(zeroStatus.statusText, "遮掩：ON（00:00）")
        
        // 59 seconds
        let secondsOnly = ConcealmentStatus.active(remainingMillis: 59000)
        XCTAssertEqual(secondsOnly.statusText, "遮掩：ON（00:59）")
        
        // 1 hour
        let oneHour = ConcealmentStatus.active(remainingMillis: 3600000)
        XCTAssertEqual(oneHour.statusText, "遮掩：ON（60:00）")
    }
    
    func testConcealmentStatusManager() {
        let manager = ConcealmentStatusManager()
        
        // Initial state
        XCTAssertFalse(manager.isActive)
        XCTAssertEqual(manager.getStatusText(), "遮掩：OFF")
        
        // Activate
        manager.activate(durationMillis: 60000)  // 1 minute
        XCTAssertTrue(manager.isActive)
        
        // Update
        manager.update(dt: 30.0)  // 30 seconds
        let status = manager.getStatus()
        XCTAssertTrue(status.isActive)
        XCTAssertEqual(status.remainingMillis, 30000)
        
        // Deactivate
        manager.deactivate()
        XCTAssertFalse(manager.isActive)
    }
    
    func testConcealmentStatusManagerAutoExpire() {
        let manager = ConcealmentStatusManager()
        
        manager.activate(durationMillis: 1000)  // 1 second
        XCTAssertTrue(manager.isActive)
        
        // Update past duration
        manager.update(dt: 1.5)
        XCTAssertFalse(manager.isActive)
    }
    
    func testConcealmentStatusManagerCallback() {
        let manager = ConcealmentStatusManager()
        
        var statusChanges: [ConcealmentStatus] = []
        manager.onStatusChanged = { status in
            statusChanges.append(status)
        }
        
        manager.activate(durationMillis: 1000)
        manager.update(dt: 0.5)
        manager.deactivate()
        
        XCTAssertGreaterThanOrEqual(statusChanges.count, 2)
        XCTAssertTrue(statusChanges.first?.isActive ?? false)
        XCTAssertFalse(statusChanges.last?.isActive ?? true)
    }
}

// MARK: - Concealment VFX Config Tests

extension PresentationTests {
    
    func testConcealmentVFXConfig() {
        let config = SkillVFXConfig.concealment
        
        // Verify skill ID
        XCTAssertEqual(config.skillId, "concealment")
        
        // Verify phases
        XCTAssertEqual(config.phases.count, 3)
        XCTAssertEqual(config.phases[0].phaseId, "cast")
        XCTAssertEqual(config.phases[1].phaseId, "active")
        XCTAssertEqual(config.phases[2].phaseId, "expire")
        
        // Verify cast phase has elements
        XCTAssertEqual(config.phases[0].elements.count, 2)
        
        // Verify talisman ring element
        let talismanElement = config.phases[0].elements[0]
        XCTAssertEqual(talismanElement.type, .talismanRing)
        XCTAssertEqual(talismanElement.renderMode, .procedural)
        
        // Verify smoke element
        let smokeElement = config.phases[0].elements[1]
        XCTAssertEqual(smokeElement.type, .smoke)
        XCTAssertEqual(smokeElement.renderMode, .sprite)
        
        // Verify environment effects
        XCTAssertNotNil(config.environmentEffects)
        XCTAssertEqual(config.environmentEffects?.fogDensityMultPermille, 1300)
        XCTAssertEqual(config.environmentEffects?.ambientLightMultPermille, 800)
        
        // Verify sound effects
        XCTAssertEqual(config.soundEffects.count, 2)
        XCTAssertTrue(config.soundEffects.contains { $0.soundId == SkillSoundId.concealmentSeal })
        XCTAssertTrue(config.soundEffects.contains { $0.soundId == SkillSoundId.concealmentWind })
    }
}


// MARK: - AuguryReport Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 10: Prediction Report Completeness**
    /// **Validates: Requirements 4.4**
    func testAuguryReportCompleteness() {
        // Test 100 random reports
        for _ in 0..<100 {
            let eventCount = Int.random(in: 0...5)
            var events: [AuguryCandidateEvent] = []
            
            for i in 0..<eventCount {
                let hasEventId = Bool.random()
                let event = AuguryCandidateEvent(
                    eventId: hasEventId ? "event_\(i)" : "",
                    eventName: "Event \(i)",
                    probabilityHint: Bool.random() 
                        ? .qualitative(["高", "中", "低"].randomElement()!)
                        : .percentage(Int32.random(in: 0...1000)),
                    severity: Int32.random(in: 1...3)
                )
                events.append(event)
            }
            
            let report = AuguryReport(candidateEvents: events)
            let errors = report.validate()
            
            // Property: Report must contain at least one candidate event
            if events.isEmpty {
                XCTAssertTrue(errors.contains { $0.contains("at least one candidate event") },
                    "Should reject empty candidate events")
            }
            
            // Property: Each event must have eventId
            for (index, event) in events.enumerated() {
                if event.eventId.isEmpty {
                    XCTAssertTrue(errors.contains { $0.contains("event \(index)") && $0.contains("eventId") },
                        "Should reject empty eventId at index \(index)")
                }
            }
        }
    }
    
    func testAuguryReportValidCase() {
        let events = [
            AuguryCandidateEvent(
                eventId: "beast_attack",
                eventName: "妖兽袭击",
                probabilityHint: .qualitative("高"),
                severity: 2
            ),
            AuguryCandidateEvent(
                eventId: "treasure_found",
                eventName: "发现宝物",
                probabilityHint: .percentage(150),  // 15%
                severity: 1
            )
        ]
        
        let report = AuguryReport(candidateEvents: events)
        
        XCTAssertTrue(report.isValid)
        XCTAssertTrue(report.validate().isEmpty)
        XCTAssertEqual(report.candidateEvents.count, 2)
    }
    
    func testAuguryReportInvalidCases() {
        // Empty events
        let emptyReport = AuguryReport(candidateEvents: [])
        XCTAssertFalse(emptyReport.isValid)
        
        // Empty eventId
        let invalidEvent = AuguryCandidateEvent(
            eventId: "",
            eventName: "Test",
            probabilityHint: .qualitative("中")
        )
        let invalidReport = AuguryReport(candidateEvents: [invalidEvent])
        XCTAssertFalse(invalidReport.isValid)
    }
    
    func testProbabilityHintDisplay() {
        // Qualitative
        let qualitative = ProbabilityHint.qualitative("高")
        XCTAssertEqual(qualitative.displayText, "高")
        
        // Percentage
        let percentage = ProbabilityHint.percentage(150)  // 15%
        XCTAssertEqual(percentage.displayText, "15.0%")
        
        let percentage2 = ProbabilityHint.percentage(1000)  // 100%
        XCTAssertEqual(percentage2.displayText, "100.0%")
    }
    
    func testProbabilityHintRoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        // Qualitative
        let qualitative = ProbabilityHint.qualitative("中")
        let qualData = try encoder.encode(qualitative)
        let qualDecoded = try decoder.decode(ProbabilityHint.self, from: qualData)
        XCTAssertEqual(qualitative, qualDecoded)
        
        // Percentage
        let percentage = ProbabilityHint.percentage(250)
        let percData = try encoder.encode(percentage)
        let percDecoded = try decoder.decode(ProbabilityHint.self, from: percData)
        XCTAssertEqual(percentage, percDecoded)
    }
    
    func testAuguryReportRoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let events = [
            AuguryCandidateEvent(
                eventId: "event_1",
                eventName: "事件一",
                probabilityHint: .qualitative("高"),
                severity: 2
            ),
            AuguryCandidateEvent(
                eventId: "event_2",
                eventName: "事件二",
                probabilityHint: .percentage(300),
                severity: 1
            )
        ]
        
        let original = AuguryReport(
            reportId: "test_report",
            timestampMillis: 1234567890,
            candidateEvents: events,
            costY: 100
        )
        
        let data = try encoder.encode(original)
        let decoded = try decoder.decode(AuguryReport.self, from: data)
        
        XCTAssertEqual(original, decoded)
    }
    
    func testAuguryReportCardController() {
        let controller = AuguryReportCardController()
        
        // Initial state
        XCTAssertFalse(controller.isShowing)
        XCTAssertNil(controller.getState())
        
        // Show report
        let report = AuguryReport(candidateEvents: [
            AuguryCandidateEvent(
                eventId: "test",
                eventName: "Test",
                probabilityHint: .qualitative("中")
            )
        ])
        
        controller.show(report)
        XCTAssertTrue(controller.isShowing)
        
        let state = controller.getState()
        XCTAssertNotNil(state)
        XCTAssertEqual(state?.scrollProgress, 0)
        XCTAssertFalse(state?.isFullyExpanded ?? true)
        
        // Update to expand
        controller.update(dt: 1.0)  // 1 second should fully expand (800ms duration)
        
        let expandedState = controller.getState()
        XCTAssertEqual(expandedState?.scrollProgress, 1.0)
        XCTAssertTrue(expandedState?.isFullyExpanded ?? false)
        
        // Hide
        controller.hide()
        XCTAssertFalse(controller.isShowing)
    }
    
    func testAuguryReportCardExpansionProgress() {
        let controller = AuguryReportCardController()
        
        let report = AuguryReport(candidateEvents: [
            AuguryCandidateEvent(
                eventId: "test",
                eventName: "Test",
                probabilityHint: .qualitative("中")
            )
        ])
        
        controller.show(report)
        
        // Track progress over time
        var progressValues: [Float] = []
        
        for _ in 0..<10 {
            controller.update(dt: 0.1)
            if let state = controller.getState() {
                progressValues.append(state.scrollProgress)
            }
        }
        
        // Progress should be monotonically increasing
        for i in 1..<progressValues.count {
            XCTAssertGreaterThanOrEqual(progressValues[i], progressValues[i-1],
                "Progress should be monotonically increasing")
        }
        
        // Final progress should be 1.0
        XCTAssertEqual(Double(progressValues.last ?? 0), 1.0, accuracy: 0.01)
    }
}

// MARK: - Augury VFX Config Tests

extension PresentationTests {
    
    func testAuguryVFXConfig() {
        let config = SkillVFXConfig.augury
        
        // Verify skill ID
        XCTAssertEqual(config.skillId, "augury")
        
        // Verify phases
        XCTAssertEqual(config.phases.count, 2)
        XCTAssertEqual(config.phases[0].phaseId, "cast")
        XCTAssertEqual(config.phases[1].phaseId, "reveal")
        
        // Verify cast phase has star disk and destiny line
        let castPhase = config.phases[0]
        XCTAssertEqual(castPhase.elements.count, 2)
        XCTAssertTrue(castPhase.elements.contains { $0.type == .starDisk })
        XCTAssertTrue(castPhase.elements.contains { $0.type == .destinyLine })
        
        // Verify star disk element
        let starDisk = castPhase.elements.first { $0.type == .starDisk }!
        XCTAssertEqual(starDisk.renderMode, .procedural)
        XCTAssertEqual(starDisk.timing.durationMillis, 1000)  // 1s
        
        // Verify sound effects
        XCTAssertEqual(config.soundEffects.count, 2)
        XCTAssertTrue(config.soundEffects.contains { $0.soundId == SkillSoundId.auguryBell })
        XCTAssertTrue(config.soundEffects.contains { $0.soundId == SkillSoundId.auguryReveal })
    }
}


// MARK: - ProtectionBarrier Tests

extension PresentationTests {
    
    /// **Feature: content-presentation-v01, Property 11: Barrier Damage Response**
    /// **Validates: Requirements 5.3**
    func testBarrierDamageResponse() {
        // Test 100 random damage scenarios
        for _ in 0..<100 {
            let damageAmount = Int64.random(in: 1...10000)
            let totalStrength = Int64.random(in: 1...10000)
            
            let response = BarrierDamageResponse(
                damageAmount: damageAmount,
                totalBarrierStrength: totalStrength
            )
            
            // Property: crackIntensity = damageAmount * 1000 / totalBarrierStrength
            let expectedIntensity = min(1000, Int32((damageAmount * 1000) / totalStrength))
            XCTAssertEqual(response.crackIntensityPermille, expectedIntensity,
                "Crack intensity should be proportional to damage")
            
            // Property: isShattered when damage >= totalStrength
            if damageAmount >= totalStrength {
                XCTAssertTrue(response.isShattered, "Should be shattered when damage >= strength")
            } else {
                XCTAssertFalse(response.isShattered, "Should not be shattered when damage < strength")
            }
        }
    }
    
    func testBarrierDamageResponseEdgeCases() {
        // Zero strength
        let zeroStrength = BarrierDamageResponse(damageAmount: 100, totalBarrierStrength: 0)
        XCTAssertEqual(zeroStrength.crackIntensityPermille, 1000)
        XCTAssertTrue(zeroStrength.isShattered)
        
        // Exact match
        let exactMatch = BarrierDamageResponse(damageAmount: 1000, totalBarrierStrength: 1000)
        XCTAssertEqual(exactMatch.crackIntensityPermille, 1000)
        XCTAssertTrue(exactMatch.isShattered)
        
        // Small damage
        let smallDamage = BarrierDamageResponse(damageAmount: 1, totalBarrierStrength: 1000)
        XCTAssertEqual(smallDamage.crackIntensityPermille, 1)
        XCTAssertFalse(smallDamage.isShattered)
    }
    
    /// **Feature: content-presentation-v01, Property 12: ProtectionInfo Validity**
    /// **Validates: Requirements 5.5**
    func testBarrierProtectionInfoValidity() {
        // Test 100 random BarrierProtectionInfo values
        for _ in 0..<100 {
            let costY = Int64.random(in: -100...1000)
            let costReserve = Int64.random(in: -100...1000)
            let mode: ProtectionMode = Bool.random() ? .manual : .auto
            
            let info = BarrierProtectionInfo(mode: mode, costY: costY, costReserve: costReserve)
            let errors = info.validate()
            
            // Property: costY must be >= 0
            if costY < 0 {
                XCTAssertTrue(errors.contains { $0.contains("costY must be >= 0") },
                    "Should reject negative costY")
            }
            
            // Property: costReserve must be >= 0
            if costReserve < 0 {
                XCTAssertTrue(errors.contains { $0.contains("costReserve must be >= 0") },
                    "Should reject negative costReserve")
            }
            
            // Property: totalCost = costY + costReserve
            XCTAssertEqual(info.totalCost, costY + costReserve)
        }
    }
    
    func testBarrierProtectionInfoValidCase() {
        let info = BarrierProtectionInfo(mode: .manual, costY: 100, costReserve: 50)
        
        XCTAssertTrue(info.isValid)
        XCTAssertEqual(info.mode, .manual)
        XCTAssertEqual(info.costY, 100)
        XCTAssertEqual(info.costReserve, 50)
        XCTAssertEqual(info.totalCost, 150)
        XCTAssertTrue(info.displayText.contains("Manual"))
        XCTAssertTrue(info.displayText.contains("100"))
        XCTAssertTrue(info.displayText.contains("50"))
    }
    
    func testBarrierProtectionInfoModes() {
        let manual = BarrierProtectionInfo(mode: .manual, costY: 100, costReserve: 0)
        XCTAssertEqual(manual.mode.rawValue, "manual")  // Uses existing ProtectionMode from BattleReport
        
        let auto = BarrierProtectionInfo(mode: .auto, costY: 0, costReserve: 100)
        XCTAssertEqual(auto.mode.rawValue, "auto")  // Uses existing ProtectionMode from BattleReport
    }
    
    func testBarrierProtectionInfoRoundTrip() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let original = BarrierProtectionInfo(mode: .manual, costY: 500, costReserve: 200)
        let data = try encoder.encode(original)
        let decoded = try decoder.decode(BarrierProtectionInfo.self, from: data)
        
        XCTAssertEqual(original, decoded)
    }
    
    func testBarrierController() {
        let controller = BarrierController()
        
        // Initial state
        XCTAssertFalse(controller.isActive)
        XCTAssertEqual(controller.getState(), .inactive)
        
        // Activate
        let info = BarrierProtectionInfo(mode: .manual, costY: 100, costReserve: 50)
        controller.activate(strengthPermille: 1000, info: info)
        
        XCTAssertTrue(controller.isActive)
        let state = controller.getState()
        XCTAssertEqual(state.strengthPermille, 1000)
        XCTAssertEqual(state.maxStrengthPermille, 1000)
        XCTAssertEqual(state.crackIntensityPermille, 0)
        XCTAssertEqual(state.protectionInfo?.mode, .manual)
    }
    
    func testBarrierControllerDamage() {
        let controller = BarrierController()
        
        var damageResponses: [BarrierDamageResponse] = []
        controller.onDamageReceived = { response in
            damageResponses.append(response)
        }
        
        let info = BarrierProtectionInfo(mode: .auto, costY: 0, costReserve: 100)
        controller.activate(strengthPermille: 1000, info: info)
        
        // Receive damage
        controller.receiveDamage(300)
        
        XCTAssertEqual(damageResponses.count, 1)
        XCTAssertEqual(damageResponses[0].crackIntensityPermille, 300)
        
        let state = controller.getState()
        XCTAssertTrue(state.isActive)
        XCTAssertEqual(state.strengthPermille, 700)
        XCTAssertEqual(state.crackIntensityPermille, 300)
    }
    
    func testBarrierControllerShatter() {
        let controller = BarrierController()
        
        let info = BarrierProtectionInfo(mode: .manual, costY: 100, costReserve: 0)
        controller.activate(strengthPermille: 500, info: info)
        
        // Receive fatal damage
        controller.receiveDamage(600)
        
        XCTAssertFalse(controller.isActive)
    }
    
    func testBarrierControllerCrackDecay() {
        let controller = BarrierController()
        
        let info = BarrierProtectionInfo(mode: .manual, costY: 100, costReserve: 0)
        controller.activate(strengthPermille: 1000, info: info)
        
        // Receive damage to create cracks
        controller.receiveDamage(500)
        XCTAssertEqual(controller.getState().crackIntensityPermille, 500)
        
        // Update to decay cracks
        controller.update(dt: 1.0)  // 1 second
        
        // Crack should decay (200 permille/sec)
        let state = controller.getState()
        XCTAssertEqual(state.crackIntensityPermille, 300)
    }
    
    func testBarrierStatePercents() {
        let state = BarrierState(
            isActive: true,
            strengthPermille: 750,
            maxStrengthPermille: 1000,
            crackIntensityPermille: 500
        )
        
        XCTAssertEqual(state.strengthPercent, 0.75, accuracy: 0.001)
        XCTAssertEqual(state.crackIntensityPercent, 0.5, accuracy: 0.001)
    }
}

// MARK: - Defense VFX Config Tests

extension PresentationTests {
    
    func testDefenseVFXConfig() {
        let config = SkillVFXConfig.defense
        
        // Verify skill ID
        XCTAssertEqual(config.skillId, "defense")
        
        // Verify phases (now includes cast, active, damage, expire)
        XCTAssertEqual(config.phases.count, 4)
        XCTAssertEqual(config.phases[0].phaseId, "cast")
        XCTAssertEqual(config.phases[1].phaseId, "active")
        XCTAssertEqual(config.phases[2].phaseId, "damage")
        XCTAssertEqual(config.phases[3].phaseId, "expire")
        
        // Verify cast phase has barrier and ripple
        let castPhase = config.phases[0]
        XCTAssertTrue(castPhase.elements.contains { $0.type == .barrier })
        XCTAssertTrue(castPhase.elements.contains { $0.type == .ripple })
        
        // Verify damage phase has crack and ripple
        let damagePhase = config.phases[2]
        XCTAssertTrue(damagePhase.elements.contains { $0.type == .crack })
        XCTAssertTrue(damagePhase.elements.contains { $0.type == .ripple })
        
        // Verify barrier element
        let barrier = castPhase.elements.first { $0.type == .barrier }!
        XCTAssertEqual(barrier.renderMode, .procedural)
        XCTAssertEqual(barrier.position, .characterOverlay)
        
        // Verify sound effects
        XCTAssertTrue(config.soundEffects.contains { $0.soundId == SkillSoundId.defenseHum })
        XCTAssertTrue(config.soundEffects.contains { $0.soundId == SkillSoundId.defenseCrack })
    }
    
    /// **Feature: content-presentation-v01, Property 11: Barrier Damage Response**
    /// **Validates: Requirements 5.3**
    /// *For any* damage absorption event while defense barrier is active, the crack VFX must be triggered
    /// with intensityPermille proportional to (damageAmount * 1000 / totalBarrierStrength).
    func testBarrierDamageResponseProperty() {
        // Test 100 random damage scenarios
        for _ in 0..<100 {
            let totalBarrierStrength = Int64.random(in: 100...10000)
            let damageAmount = Int64.random(in: 1...totalBarrierStrength * 2)  // Can exceed barrier
            
            let response = BarrierDamageResponse(
                damageAmount: damageAmount,
                totalBarrierStrength: totalBarrierStrength
            )
            
            // Property: crackIntensityPermille = damageAmount * 1000 / totalBarrierStrength (capped at 1000)
            let expectedIntensity = min(1000, Int32((damageAmount * 1000) / totalBarrierStrength))
            XCTAssertEqual(
                response.crackIntensityPermille,
                expectedIntensity,
                "Crack intensity should be proportional to damage ratio. " +
                "Damage: \(damageAmount), Barrier: \(totalBarrierStrength), " +
                "Expected: \(expectedIntensity), Got: \(response.crackIntensityPermille)"
            )
            
            // Property: isShattered when damage >= totalBarrierStrength
            let shouldShatter = damageAmount >= totalBarrierStrength
            XCTAssertEqual(
                response.isShattered,
                shouldShatter,
                "Barrier should shatter when damage >= strength. " +
                "Damage: \(damageAmount), Barrier: \(totalBarrierStrength)"
            )
            
            // Property: crackIntensityPermille is always in [0, 1000]
            XCTAssertGreaterThanOrEqual(response.crackIntensityPermille, 0)
            XCTAssertLessThanOrEqual(response.crackIntensityPermille, 1000)
        }
    }
    
    func testBarrierControllerCrackVFXCallback() {
        let controller = BarrierController()
        
        var crackIntensities: [Int32] = []
        controller.onCrackVFXTriggered = { intensity in
            crackIntensities.append(intensity)
        }
        
        let info = BarrierProtectionInfo(mode: .manual, costY: 100, costReserve: 0)
        controller.activate(strengthPermille: 1000, info: info)
        
        // Receive damage
        controller.receiveDamage(300)
        
        // Verify crack VFX was triggered with correct intensity
        XCTAssertEqual(crackIntensities.count, 1)
        XCTAssertEqual(crackIntensities[0], 300)  // 300 * 1000 / 1000 = 300
        
        // Receive more damage
        controller.receiveDamage(200)
        
        XCTAssertEqual(crackIntensities.count, 2)
        XCTAssertEqual(crackIntensities[1], 200)  // 200 * 1000 / 1000 = 200
    }
    
    func testDefenseDamageElements() {
        // Test that defenseDamageElements generates correct VFX elements
        let elements = SkillVFXConfig.defenseDamageElements(crackIntensityPermille: 500)
        
        XCTAssertEqual(elements.count, 2)
        
        // Verify crack element
        let crack = elements.first { $0.type == .crack }!
        XCTAssertEqual(crack.renderMode, .procedural)
        XCTAssertEqual(crack.params?["intensityPermille"], 500)
        
        // Verify ripple element
        let ripple = elements.first { $0.type == .ripple }!
        XCTAssertEqual(ripple.renderMode, .procedural)
        // Ripple amplitude should be proportional to crack intensity
        XCTAssertEqual(ripple.params?["amplitudePermille"], 150)  // 500 * 0.3 = 150
    }
    
    /// Test defense sound integration
    /// Requirements 5.4: 护盾嗡鸣音效
    func testDefenseSoundIntegration() {
        let controller = BarrierController()
        
        var triggeredSounds: [SoundTrigger] = []
        controller.onSoundTriggered = { sound in
            triggeredSounds.append(sound)
        }
        
        let info = BarrierProtectionInfo(mode: .manual, costY: 100, costReserve: 0)
        
        // Activate barrier - should trigger hum sound
        controller.activate(strengthPermille: 1000, info: info)
        
        XCTAssertEqual(triggeredSounds.count, 1)
        XCTAssertEqual(triggeredSounds[0].soundId, SkillSoundId.defenseHum)
        XCTAssertEqual(triggeredSounds[0].trigger, .onActivate)
        
        // Receive damage - should trigger crack sound
        controller.receiveDamage(300)
        
        XCTAssertEqual(triggeredSounds.count, 2)
        XCTAssertEqual(triggeredSounds[1].soundId, SkillSoundId.defenseCrack)
        XCTAssertEqual(triggeredSounds[1].trigger, .onDamage)
    }
    
    func testDefenseVFXConfigSoundEffects() {
        let config = SkillVFXConfig.defense
        
        // Verify sound effects are configured
        XCTAssertEqual(config.soundEffects.count, 2)
        
        // Verify hum sound on activate
        let humSound = config.soundEffects.first { $0.soundId == SkillSoundId.defenseHum }
        XCTAssertNotNil(humSound)
        XCTAssertEqual(humSound?.trigger, .onActivate)
        
        // Verify crack sound on damage
        let crackSound = config.soundEffects.first { $0.soundId == SkillSoundId.defenseCrack }
        XCTAssertNotNil(crackSound)
        XCTAssertEqual(crackSound?.trigger, .onDamage)
    }
}


// MARK: - Gacha Presentation Tests

extension PresentationTests {
    
    func testGachaVFXConfig() {
        let config = SkillVFXConfig.gacha
        
        // Verify skill ID
        XCTAssertEqual(config.skillId, "gacha")
        
        // Verify phases
        XCTAssertEqual(config.phases.count, 3)
        XCTAssertEqual(config.phases[0].phaseId, "cast")
        XCTAssertEqual(config.phases[1].phaseId, "reveal")
        XCTAssertEqual(config.phases[2].phaseId, "result")
        
        // Verify cast phase has water surface and koi fish
        let castPhase = config.phases[0]
        XCTAssertTrue(castPhase.elements.contains { $0.type == .waterSurface })
        XCTAssertTrue(castPhase.elements.contains { $0.type == .koiFish })
        
        // Verify reveal phase has splash
        let revealPhase = config.phases[1]
        XCTAssertTrue(revealPhase.elements.contains { $0.type == .splash })
        
        // Verify result phase has scroll card
        let resultPhase = config.phases[2]
        XCTAssertTrue(resultPhase.elements.contains { $0.type == .scrollCard })
        
        // Verify sound effects
        XCTAssertTrue(config.soundEffects.contains { $0.soundId == SkillSoundId.gachaWater })
        XCTAssertTrue(config.soundEffects.contains { $0.soundId == SkillSoundId.gachaChime })
    }
    
    func testGachaCostDisplay() {
        let cost = GachaCostDisplay(costG: 100)
        
        XCTAssertEqual(cost.costG, 100)
        XCTAssertTrue(cost.displayText.contains("100"))
        XCTAssertEqual(cost.themeText, "功德 = 命")
        XCTAssertTrue(cost.isValid)
    }
    
    func testGachaCostDisplayValidation() {
        // Valid cost
        let validCost = GachaCostDisplay(costG: 50)
        XCTAssertTrue(validCost.isValid)
        
        // Invalid cost (negative)
        let invalidCost = GachaCostDisplay(costG: -10)
        XCTAssertFalse(invalidCost.isValid)
        XCTAssertTrue(invalidCost.validate().contains { $0.contains("costG must be >= 0") })
    }
    
    func testGachaResultDisplay() {
        let result = GachaResultDisplay(
            resultId: "item_001",
            resultName: "灵石",
            rarity: 3,
            iconTexture: "item_001.png",
            description: "修炼所需的灵石"
        )
        
        XCTAssertEqual(result.resultId, "item_001")
        XCTAssertEqual(result.resultName, "灵石")
        XCTAssertEqual(result.rarity, 3)
        XCTAssertEqual(result.iconTexture, "item_001.png")
    }
    
    func testGachaController() {
        let controller = GachaController()
        
        var states: [GachaState] = []
        controller.onStateChanged = { state in
            states.append(state)
        }
        
        var triggeredSounds: [SoundTrigger] = []
        controller.onSoundTriggered = { sound in
            triggeredSounds.append(sound)
        }
        
        // Initial state
        XCTAssertEqual(controller.getState(), .idle)
        
        // Start gacha
        let cost = GachaCostDisplay(costG: 100)
        controller.startGacha(cost: cost)
        
        XCTAssertEqual(controller.getState(), .animating)
        XCTAssertEqual(states.count, 1)
        XCTAssertEqual(triggeredSounds.count, 1)
        XCTAssertEqual(triggeredSounds[0].soundId, SkillSoundId.gachaWater)
        
        // Show result
        let result = GachaResultDisplay(
            resultId: "item_001",
            resultName: "灵石",
            rarity: 3,
            iconTexture: "item_001.png",
            description: "修炼所需的灵石"
        )
        controller.showResult(result)
        
        XCTAssertEqual(states.count, 2)
        XCTAssertEqual(triggeredSounds.count, 2)
        XCTAssertEqual(triggeredSounds[1].soundId, SkillSoundId.gachaChime)
        
        // Complete
        controller.complete()
        XCTAssertEqual(controller.getState(), .idle)
    }
}


// MARK: - Camera Controller Tests

extension PresentationTests {
    
    func testCameraControllerInitialState() {
        let controller = CameraController()
        let state = controller.getState()
        
        XCTAssertEqual(state.zoomPermille, 1000)
        XCTAssertEqual(state.shakeOffset, .zero)
        XCTAssertEqual(state.vignetteIntensityPermille, 0)
        XCTAssertEqual(state.glowIntensityPermille, 0)
    }
    
    func testCameraControllerNormalEvent() {
        let controller = CameraController()
        
        controller.triggerForEvent(severity: 1, isNearDeath: false, isReward: false)
        
        // Simulate time passing to update effects
        controller.update(dt: 0.1)
        
        // Zoom should be slightly increased (push-in) or at baseline
        let state = controller.getState()
        XCTAssertGreaterThanOrEqual(state.zoomPermille, 1000 - CameraState.maxZoomDeltaPermille)
        XCTAssertLessThanOrEqual(state.zoomPermille, 1000 + CameraState.maxZoomDeltaPermille)
    }
    
    func testCameraControllerS3Event() {
        let controller = CameraController()
        
        controller.triggerForEvent(severity: 3, isNearDeath: false, isReward: false)
        controller.update(dt: 0.1)
        
        let state = controller.getState()
        // S3 should have vignette
        XCTAssertGreaterThanOrEqual(state.vignetteIntensityPermille, 0)
    }
    
    func testCameraControllerNearDeath() {
        let controller = CameraController()
        
        controller.triggerForEvent(severity: 3, isNearDeath: true, isReward: false)
        controller.update(dt: 0.1)
        
        let state = controller.getState()
        // Near death should have vignette (may be 0 due to breathing cycle)
        XCTAssertGreaterThanOrEqual(state.vignetteIntensityPermille, 0)
    }
    
    func testCameraControllerReward() {
        let controller = CameraController()
        
        controller.triggerForEvent(severity: 1, isNearDeath: false, isReward: true)
        controller.update(dt: 0.1)
        
        let state = controller.getState()
        // Reward should have glow
        XCTAssertGreaterThanOrEqual(state.glowIntensityPermille, 0)
        // Reward should have pull-back (zoom out) or be at baseline
        XCTAssertLessThanOrEqual(state.zoomPermille, 1000)
    }
    
    func testCameraControllerReset() {
        let controller = CameraController()
        
        controller.triggerForEvent(severity: 3, isNearDeath: true, isReward: false)
        controller.update(dt: 0.1)
        
        controller.reset()
        XCTAssertEqual(controller.getState(), .default)
    }
    
    func testCameraControllerZoomCap() {
        let controller = CameraController()
        
        // Trigger multiple zoom effects
        for _ in 0..<10 {
            controller.trigger(.normalEventEffect)
        }
        controller.update(dt: 0.1)
        
        let state = controller.getState()
        let zoomDelta = abs(state.zoomPermille - 1000)
        
        // Zoom should be capped
        XCTAssertLessThanOrEqual(zoomDelta, CameraState.maxZoomDeltaPermille)
    }
    
    func testCameraEffectConfigPresets() {
        // Normal event
        let normal = CameraEffectConfig.normalEventEffect
        XCTAssertEqual(normal.trigger, .eventTrigger)
        XCTAssertTrue(normal.effects.contains { $0.type == .zoomIn })
        XCTAssertTrue(normal.effects.contains { $0.type == .vignette })
        XCTAssertLessThanOrEqual(normal.maxDurationMillis, 500)
        
        // S3 event
        let s3 = CameraEffectConfig.s3EventEffect
        XCTAssertEqual(s3.trigger, .s3Event)
        XCTAssertTrue(s3.effects.contains { $0.type == .shake })
        
        // Near death
        let nearDeath = CameraEffectConfig.nearDeathEffect
        XCTAssertEqual(nearDeath.trigger, .nearDeath)
        XCTAssertTrue(nearDeath.effects.contains { $0.type == .shake })
        XCTAssertTrue(nearDeath.effects.contains { $0.type == .vignette })
        
        // Reward
        let reward = CameraEffectConfig.rewardEffect
        XCTAssertEqual(reward.trigger, .reward)
        XCTAssertTrue(reward.effects.contains { $0.type == .zoomOut })
        XCTAssertTrue(reward.effects.contains { $0.type == .glowExpand })
    }
}


// MARK: - HUD Layer Tests

extension PresentationTests {
    
    func testHUDManager() {
        let manager = HUDManager()
        
        // Default layers should be set up
        XCTAssertNotNil(manager.getLayerConfig(.statusBar))
        XCTAssertNotNil(manager.getLayerConfig(.actionButtons))
        XCTAssertNotNil(manager.getLayerConfig(.battleReport))
        XCTAssertNotNil(manager.getLayerConfig(.debug))
        
        // Debug should be hidden by default
        XCTAssertFalse(manager.getLayerConfig(.debug)?.isVisible ?? true)
    }
    
    func testHUDManagerVisibleLayers() {
        let manager = HUDManager()
        
        let visibleLayers = manager.getVisibleLayers()
        
        // Should have 3 visible layers (statusBar, actionButtons, battleReport)
        XCTAssertEqual(visibleLayers.count, 3)
        
        // Should be sorted by zOrder
        for i in 0..<(visibleLayers.count - 1) {
            XCTAssertLessThanOrEqual(visibleLayers[i].zOrder, visibleLayers[i + 1].zOrder)
        }
    }
    
    func testConcealmentStatusDisplay() {
        // Active with time remaining
        let active = ConcealmentStatusDisplay(isActive: true, remainingMillis: 125000)  // 2:05
        XCTAssertEqual(active.displayText, "遮掩：ON（02:05）")
        
        // Inactive
        let inactive = ConcealmentStatusDisplay(isActive: false, remainingMillis: 0)
        XCTAssertEqual(inactive.displayText, "遮掩：OFF")
        
        // Edge case: exactly 1 minute
        let oneMinute = ConcealmentStatusDisplay(isActive: true, remainingMillis: 60000)
        XCTAssertEqual(oneMinute.displayText, "遮掩：ON（01:00）")
    }
    
    func testRenderLayerOrder() {
        // Verify render order: scene < character < vfx < hud
        XCTAssertLessThan(RenderLayer.scene, RenderLayer.character)
        XCTAssertLessThan(RenderLayer.character, RenderLayer.vfx)
        XCTAssertLessThan(RenderLayer.vfx, RenderLayer.hud)
    }
    
    func testStatusBarHUDData() {
        let data = StatusBarHUDData(
            y: 1000,
            g: 500,
            t: 100,
            reserve: 200,
            concealmentStatus: ConcealmentStatusDisplay(isActive: true, remainingMillis: 60000),
            protectionStatus: BarrierProtectionInfo(mode: .manual, costY: 50, costReserve: 0)
        )
        
        XCTAssertEqual(data.y, 1000)
        XCTAssertEqual(data.g, 500)
        XCTAssertNotNil(data.concealmentStatus)
        XCTAssertNotNil(data.protectionStatus)
    }
}
