import Foundation

public enum TianjinNarrativeAxis: String, Codable, Sendable, CaseIterable {
    case celestialOrder
    case mortalPulse
    case harborMachina
}

public struct TianjinNarrativeDelta: Codable, Sendable {
    public let axis: TianjinNarrativeAxis
    public let amount: Double

    public init(axis: TianjinNarrativeAxis, amount: Double) {
        self.axis = axis
        self.amount = amount
    }
}

public struct TianjinNarrativeRegionState: Codable, Sendable {
    public let regionTag: String
    public let districtCode: String
    public let resonance: [TianjinNarrativeAxis: Double]
    public let activeChapterHint: String

    public init(regionTag: String, districtCode: String, resonance: [TianjinNarrativeAxis: Double], activeChapterHint: String) {
        self.regionTag = regionTag
        self.districtCode = districtCode
        self.resonance = resonance
        self.activeChapterHint = activeChapterHint
    }
}

public struct TianjinStoryStateDigestDiagnostics: Codable, Sendable {
    public let districtMask: UInt8
    public let boundsVersionNibble: UInt8
    public let narrativeVersionNibble: UInt8
    public let sliceTierNibble: UInt8
    public let epochByte: UInt8
    public let digestHex: String
    public let expectedDigestHex: String
    public let isConsistent: Bool

    public init(
        districtMask: UInt8,
        boundsVersionNibble: UInt8,
        narrativeVersionNibble: UInt8,
        sliceTierNibble: UInt8,
        epochByte: UInt8,
        digestHex: String,
        expectedDigestHex: String,
        isConsistent: Bool
    ) {
        self.districtMask = districtMask
        self.boundsVersionNibble = boundsVersionNibble
        self.narrativeVersionNibble = narrativeVersionNibble
        self.sliceTierNibble = sliceTierNibble
        self.epochByte = epochByte
        self.digestHex = digestHex
        self.expectedDigestHex = expectedDigestHex
        self.isConsistent = isConsistent
    }
}

public struct TianjinNarrativeWorldState: Codable, Sendable {
    public let storyEpoch: Int
    public let focusedTile: TianjinWorldTileID
    public let globalResonance: [TianjinNarrativeAxis: Double]
    public let regionStates: [TianjinNarrativeRegionState]
    public let districtOverlay: [String: Double]
    public let worldStreamingBudgetHint: [String: Int]
    public let worldStreamingChunkHint: [String: Int]
    public let worldLodBudgetHint: [String: Int]
    public let worldStreamingSliceTier: [String: Int]
    public let runtimeBackend: CangyunRenderBackend
    public let renderBridgeSchemaVersion: Int
    public let renderBridgeCompatLevel: Int
    public let geodataAuthorityTag: String
    public let geodataBoundsVersion: Int
    public let tianjinRuntimeBoundsCgcs84: [Double]
    public let boundsProtocolMismatch: Bool
    public let storyStateDigest: String
    public let storyStateDigestDiagnostics: TianjinStoryStateDigestDiagnostics

    public init(
        storyEpoch: Int,
        focusedTile: TianjinWorldTileID,
        globalResonance: [TianjinNarrativeAxis: Double],
        regionStates: [TianjinNarrativeRegionState],
        districtOverlay: [String: Double],
        worldStreamingBudgetHint: [String: Int],
        worldStreamingChunkHint: [String: Int],
        worldLodBudgetHint: [String: Int],
        worldStreamingSliceTier: [String: Int],
        runtimeBackend: CangyunRenderBackend,
        renderBridgeSchemaVersion: Int,
        renderBridgeCompatLevel: Int,
        geodataAuthorityTag: String,
        geodataBoundsVersion: Int,
        tianjinRuntimeBoundsCgcs84: [Double],
        boundsProtocolMismatch: Bool,
        storyStateDigest: String,
        storyStateDigestDiagnostics: TianjinStoryStateDigestDiagnostics
    ) {
        self.storyEpoch = storyEpoch
        self.focusedTile = focusedTile
        self.globalResonance = globalResonance
        self.regionStates = regionStates
        self.districtOverlay = districtOverlay
        self.worldStreamingBudgetHint = worldStreamingBudgetHint
        self.worldStreamingChunkHint = worldStreamingChunkHint
        self.worldLodBudgetHint = worldLodBudgetHint
        self.worldStreamingSliceTier = worldStreamingSliceTier
        self.runtimeBackend = runtimeBackend
        self.renderBridgeSchemaVersion = renderBridgeSchemaVersion
        self.renderBridgeCompatLevel = renderBridgeCompatLevel
        self.geodataAuthorityTag = geodataAuthorityTag
        self.geodataBoundsVersion = geodataBoundsVersion
        self.tianjinRuntimeBoundsCgcs84 = tianjinRuntimeBoundsCgcs84
        self.boundsProtocolMismatch = boundsProtocolMismatch
        self.storyStateDigest = storyStateDigest
        self.storyStateDigestDiagnostics = storyStateDigestDiagnostics
    }
}

public struct TianjinNarrativeStateEngine: Sendable {
    public init() {}

    public func buildWorldState(
        snapshot: TianjinStreamingSnapshot,
        previousEpoch: Int,
        worldClockMinutes: Int
    ) -> TianjinNarrativeWorldState {
        let epoch = max(previousEpoch, worldClockMinutes / 15)

        var aggregate: [TianjinNarrativeAxis: Double] = [:]
        for axis in TianjinNarrativeAxis.allCases {
            aggregate[axis] = 0
        }

        let regionStates = snapshot.residentTiles.map { tile in
            let resonance = resonanceProfile(for: tile, worldClockMinutes: worldClockMinutes)
            for axis in TianjinNarrativeAxis.allCases {
                aggregate[axis, default: 0] += resonance[axis, default: 0]
            }
            return TianjinNarrativeRegionState(
                regionTag: tile.sceneLayerTag,
                districtCode: tile.districtCode,
                resonance: resonance,
                activeChapterHint: chapterHint(for: tile.sceneLayerTag, districtCode: tile.districtCode, worldClockMinutes: worldClockMinutes)
            )
        }

        let count = max(1, Double(snapshot.residentTiles.count))
        let normalized = aggregate.mapValues { min(1.0, max(0.0, $0 / count)) }
        let districtOverlay = districtHeatOverlay(for: regionStates, worldClockMinutes: worldClockMinutes)
        let worldStreamingBudgetHint = streamingBudgetHint(
            districtOverlay: districtOverlay,
            globalResonance: normalized,
            backend: snapshot.runtime.selectedBackend
        )
        var worldStreamingChunkHint = streamingChunkHint(
            districtOverlay: districtOverlay,
            globalResonance: normalized,
            backend: snapshot.runtime.selectedBackend
        )
        let streamEnvelopeHint = streamingEnvelopeHint(
            districtOverlay: districtOverlay,
            backend: snapshot.runtime.selectedBackend
        )

        let bridgeSchemaVersion = 3
        let bridgeCompatLevel = 1
        let geodataAuthorityTag = geodataAuthorityTag(for: snapshot.runtime.selectedBackend)
        let geodataBoundsVersion = geodataBoundsVersion(for: snapshot.runtime.selectedBackend)
        let runtimeBounds = runtimeBoundsCgcs84(
            backend: snapshot.runtime.selectedBackend,
            geodataBoundsVersion: geodataBoundsVersion,
            pressureByDistrict: districtOverlay
        )
        let boundsProtocolMismatch = isBoundsProtocolMismatch(
            backend: snapshot.runtime.selectedBackend,
            geodataBoundsVersion: geodataBoundsVersion
        )
        if boundsProtocolMismatch {
            worldStreamingChunkHint = worldStreamingChunkHint.mapValues { max(2, $0 - 1) }
        }
        let boundedStreamingChunkHint = boundedChunkHint(
            worldStreamingChunkHint,
            envelopeHint: streamEnvelopeHint,
            mismatch: boundsProtocolMismatch
        )
        let worldLodBudgetHint = lodBudgetHint(
            districtOverlay: districtOverlay,
            backend: snapshot.runtime.selectedBackend,
            mismatch: boundsProtocolMismatch
        )
        let worldStreamingSliceTier = streamingSliceTierHint(
            districtOverlay: districtOverlay,
            backend: snapshot.runtime.selectedBackend,
            mismatch: boundsProtocolMismatch
        )

        let districtMask = districtMaskForOverlay(districtOverlay)
        let narrativeVersionNibble: UInt8 = UInt8(bridgeSchemaVersion & 0x0F)
        let sliceTierNibble = digestSliceTierNibble(worldStreamingSliceTier)
        let digestValue = buildStoryStateDigest(
            districtMask: districtMask,
            boundsVersion: geodataBoundsVersion,
            narrativeVersion: narrativeVersionNibble,
            sliceTier: sliceTierNibble,
            storyEpoch: epoch
        )
        let digestHex = String(format: "%08X", digestValue)
        let digestDiagnostics = decodeStoryStateDigest(
            digestValue,
            districtMask: districtMask,
            boundsVersion: geodataBoundsVersion,
            narrativeVersion: narrativeVersionNibble,
            sliceTier: sliceTierNibble,
            storyEpoch: epoch
        )

        return TianjinNarrativeWorldState(
            storyEpoch: epoch,
            focusedTile: snapshot.focusedTile,
            globalResonance: normalized,
            regionStates: regionStates,
            districtOverlay: districtOverlay,
            worldStreamingBudgetHint: worldStreamingBudgetHint,
            worldStreamingChunkHint: boundedStreamingChunkHint,
            worldLodBudgetHint: worldLodBudgetHint,
            worldStreamingSliceTier: worldStreamingSliceTier,
            runtimeBackend: snapshot.runtime.selectedBackend,
            renderBridgeSchemaVersion: bridgeSchemaVersion,
            renderBridgeCompatLevel: bridgeCompatLevel,
            geodataAuthorityTag: geodataAuthorityTag,
            geodataBoundsVersion: geodataBoundsVersion,
            tianjinRuntimeBoundsCgcs84: runtimeBounds,
            boundsProtocolMismatch: boundsProtocolMismatch,
            storyStateDigest: digestHex,
            storyStateDigestDiagnostics: digestDiagnostics
        )
    }

    private func districtMaskForOverlay(_ overlay: [String: Double]) -> UInt8 {
        let orderedDistricts = ["TJ-HP", "TJ-HX", "TJ-HB", "TJ-BH"]
        var mask: UInt8 = 0
        for (index, district) in orderedDistricts.enumerated() {
            if overlay[district, default: 0.0] > 0.0 {
                mask |= UInt8(1 << index)
            }
        }
        return mask
    }

    private func digestSliceTierNibble(_ tiers: [String: Int]) -> UInt8 {
        guard let highestTier = tiers.values.max() else {
            return 0
        }
        return UInt8(max(0, min(15, highestTier)))
    }

    private func buildStoryStateDigest(
        districtMask: UInt8,
        boundsVersion: Int,
        narrativeVersion: UInt8,
        sliceTier: UInt8,
        storyEpoch: Int
    ) -> UInt32 {
        let epochByte = UInt8(storyEpoch & 0xFF)
        let boundsNibble = UInt8(boundsVersion & 0x0F)
        let fusedNibble = UInt8((narrativeVersion ^ sliceTier) & 0x0F)
        return (UInt32(epochByte) << 24)
            | (UInt32(districtMask) << 8)
            | (UInt32(boundsNibble) << 4)
            | UInt32(fusedNibble)
    }

    private func decodeStoryStateDigest(
        _ digest: UInt32,
        districtMask: UInt8,
        boundsVersion: Int,
        narrativeVersion: UInt8,
        sliceTier: UInt8,
        storyEpoch: Int
    ) -> TianjinStoryStateDigestDiagnostics {
        let epochByte = UInt8((digest >> 24) & 0xFF)
        let maskByte = UInt8((digest >> 8) & 0xFF)
        let boundsNibble = UInt8((digest >> 4) & 0x0F)
        let fusedNibble = UInt8(digest & 0x0F)
        let expected = buildStoryStateDigest(
            districtMask: districtMask,
            boundsVersion: boundsVersion,
            narrativeVersion: narrativeVersion,
            sliceTier: sliceTier,
            storyEpoch: storyEpoch
        )
        let expectedHex = String(format: "%08X", expected)
        let digestHex = String(format: "%08X", digest)
        let expectedBoundsNibble = UInt8(boundsVersion & 0x0F)
        let expectedEpoch = UInt8(storyEpoch & 0xFF)
        let expectedFused = UInt8((narrativeVersion ^ sliceTier) & 0x0F)
        let consistent = maskByte == districtMask
            && boundsNibble == expectedBoundsNibble
            && fusedNibble == expectedFused
            && epochByte == expectedEpoch
            && digest == expected

        return TianjinStoryStateDigestDiagnostics(
            districtMask: maskByte,
            boundsVersionNibble: boundsNibble,
            narrativeVersionNibble: narrativeVersion,
            sliceTierNibble: sliceTier,
            epochByte: epochByte,
            digestHex: digestHex,
            expectedDigestHex: expectedHex,
            isConsistent: consistent
        )
    }

    private func resonanceProfile(
        for tile: TianjinWorldTileEnvelope,
        worldClockMinutes: Int
    ) -> [TianjinNarrativeAxis: Double] {
        let diurnal = (sin((Double(worldClockMinutes % 1440) / 1440.0) * 2.0 * .pi - (.pi / 2.0)) + 1.0) * 0.5

        switch tile.sceneLayerTag {
        case "city-core":
            return [
                .celestialOrder: 0.65 + 0.15 * (1.0 - diurnal),
                .mortalPulse: 0.60 + 0.35 * diurnal,
                .harborMachina: tile.hasRoadGraph ? 0.45 : 0.25
            ]
        case "binhai-marsh":
            return [
                .celestialOrder: 0.40 + 0.20 * (1.0 - diurnal),
                .mortalPulse: 0.30 + 0.20 * diurnal,
                .harborMachina: tile.hasWaterGraph ? 0.80 : 0.50
            ]
        case "coastal-industrial":
            return [
                .celestialOrder: 0.35 + 0.10 * (1.0 - diurnal),
                .mortalPulse: 0.45 + 0.30 * diurnal,
                .harborMachina: 0.75
            ]
        default:
            return [
                .celestialOrder: 0.55 + 0.20 * (1.0 - diurnal),
                .mortalPulse: 0.35 + 0.20 * diurnal,
                .harborMachina: tile.hasRoadGraph ? 0.40 : 0.20
            ]
        }
    }

    private func chapterHint(for regionTag: String, districtCode: String, worldClockMinutes: Int) -> String {
        let isNight = (worldClockMinutes % 1440) >= (19 * 60) || (worldClockMinutes % 1440) < (6 * 60)
        if districtCode == "TJ-BH" || regionTag == "binhai-marsh" {
            return isNight ? "Chapter.BinhaiAetherDock" : "Chapter.BinhaiSurveyPatrol"
        }
        if districtCode == "TJ-HP" || districtCode == "TJ-HX" || regionTag == "city-core" {
            return isNight ? "Chapter.CityLanternTrial" : "Chapter.MorningGuildEdict"
        }
        if districtCode == "TJ-JN" {
            return isNight ? "Chapter.JinnanReedRitual" : "Chapter.JinnanCanalConvoy"
        }
        return isNight ? "Chapter.OuterDistrictStarRite" : "Chapter.RoadsideAscensionRumor"
    }

    private func districtHeatOverlay(
        for regions: [TianjinNarrativeRegionState],
        worldClockMinutes: Int
    ) -> [String: Double] {
        var overlay: [String: Double] = [
            "TJ-HP": 0,
            "TJ-HX": 0,
            "TJ-HB": 0,
            "TJ-BH": 0
        ]

        let isNight = (worldClockMinutes % 1440) >= (19 * 60) || (worldClockMinutes % 1440) < (6 * 60)
        for region in regions {
            let base = region.resonance[.mortalPulse, default: 0.3]
            if region.regionTag == "city-core" {
                overlay["TJ-HP", default: 0] += base * (isNight ? 0.85 : 1.15)
                overlay["TJ-HX", default: 0] += base * 0.65
            } else if region.regionTag == "binhai-marsh" || region.regionTag == "coastal-industrial" {
                overlay["TJ-BH", default: 0] += (region.resonance[.harborMachina, default: 0.4] + base) * 0.70
            } else {
                overlay["TJ-HB", default: 0] += base * (isNight ? 0.75 : 1.05)
            }
        }

        let normalizer = max(1.0, Double(regions.count))
        return overlay.mapValues { min(1.0, max(0.0, $0 / normalizer)) }
    }

    private func geodataAuthorityTag(for backend: CangyunRenderBackend) -> String {
        switch backend {
        case .metal, .unreal:
            return "tj-stats-gov-cn"
        case .fallback:
            return "geofabrik-china"
        }
    }

    private func geodataBoundsVersion(for backend: CangyunRenderBackend) -> Int {
        switch backend {
        case .metal, .unreal:
            return 2026021401
        case .fallback:
            return 2025100101
        }
    }

    public func isBoundsProtocolMismatch(backend: CangyunRenderBackend, geodataBoundsVersion: Int) -> Bool {
        switch backend {
        case .metal, .unreal:
            return geodataBoundsVersion < 2026021401
        case .fallback:
            return false
        }
    }

    private func runtimeBoundsCgcs84(
        backend: CangyunRenderBackend,
        geodataBoundsVersion: Int,
        pressureByDistrict: [String: Double]
    ) -> [Double] {
        let nominal = nominalBoundsCgcs84(backend: backend)
        guard backend == .metal || backend == .unreal else {
            return nominal
        }

        if geodataBoundsVersion < 2026021401 {
            return [116.78, 38.62, 117.96, 40.16]
        }

        let pressure = pressureByDistrict.values.max() ?? 0.0
        if pressure > 0.72 {
            return [116.75, 38.60, 118.03, 40.20]
        }

        return nominal
    }

    private func nominalBoundsCgcs84(backend: CangyunRenderBackend) -> [Double] {
        switch backend {
        case .metal, .unreal:
            return [116.7167, 38.5667, 118.0667, 40.25]
        case .fallback:
            return [116.75, 38.58, 117.95, 40.20]
        }
    }

    private func streamingBudgetHint(
        districtOverlay: [String: Double],
        globalResonance: [TianjinNarrativeAxis: Double],
        backend: CangyunRenderBackend
    ) -> [String: Int] {
        let baseBudgetByBackend: Int
        switch backend {
        case .metal:
            baseBudgetByBackend = 18
        case .unreal:
            baseBudgetByBackend = 16
        case .fallback:
            baseBudgetByBackend = 10
        }

        let harborBoost = globalResonance[.harborMachina, default: 0.4]
        var budget: [String: Int] = [:]
        for (district, heat) in districtOverlay {
            let scaled = Double(baseBudgetByBackend) * (0.50 + heat * 0.85 + harborBoost * 0.35)
            budget[district] = max(4, min(48, Int(scaled.rounded())))
        }
        return budget
    }

    private func streamingEnvelopeHint(
        districtOverlay: [String: Double],
        backend: CangyunRenderBackend
    ) -> [String: Int] {
        let baseEnvelope: Int
        switch backend {
        case .metal:
            baseEnvelope = 8
        case .unreal:
            baseEnvelope = 7
        case .fallback:
            baseEnvelope = 5
        }

        var envelope: [String: Int] = [:]
        for (district, heat) in districtOverlay {
            let scaled = Double(baseEnvelope) * (0.90 + heat * 0.60)
            envelope[district] = max(4, min(12, Int(scaled.rounded())))
        }
        return envelope
    }

    private func boundedChunkHint(
        _ chunkHint: [String: Int],
        envelopeHint: [String: Int],
        mismatch: Bool
    ) -> [String: Int] {
        var bounded: [String: Int] = [:]
        for (district, chunk) in chunkHint {
            let envelope = envelopeHint[district] ?? 6
            let loweredEnvelope = mismatch ? max(3, envelope - 2) : envelope
            bounded[district] = max(2, min(chunk, loweredEnvelope))
        }
        return bounded
    }

    private func lodBudgetHint(
        districtOverlay: [String: Double],
        backend: CangyunRenderBackend,
        mismatch: Bool
    ) -> [String: Int] {
        let baseLod: Int
        switch backend {
        case .metal:
            baseLod = 5
        case .unreal:
            baseLod = 4
        case .fallback:
            baseLod = 3
        }

        var lod: [String: Int] = [:]
        for (district, heat) in districtOverlay {
            let scaled = Double(baseLod) * (0.85 + heat * 0.55)
            let value = Int(scaled.rounded())
            let lowered = mismatch ? max(2, value - 1) : value
            lod[district] = max(2, min(6, lowered))
        }
        return lod
    }

    private func streamingSliceTierHint(
        districtOverlay: [String: Double],
        backend: CangyunRenderBackend,
        mismatch: Bool
    ) -> [String: Int] {
        let baseTier: Int
        switch backend {
        case .metal, .unreal:
            baseTier = 3
        case .fallback:
            baseTier = 1
        }

        var tiers: [String: Int] = [:]
        for (district, heat) in districtOverlay {
            var tier = baseTier
            if heat < 0.25 {
                tier = max(1, tier - 2)
            } else if heat < 0.55 {
                tier = max(1, tier - 1)
            }
            if mismatch {
                tier = max(0, tier - 1)
            }
            tiers[district] = tier
        }
        return tiers
    }

    private func streamingChunkHint(
        districtOverlay: [String: Double],
        globalResonance: [TianjinNarrativeAxis: Double],
        backend: CangyunRenderBackend
    ) -> [String: Int] {
        let baseChunkByBackend: Int
        switch backend {
        case .metal:
            baseChunkByBackend = 6
        case .unreal:
            baseChunkByBackend = 5
        case .fallback:
            baseChunkByBackend = 3
        }

        let pulseBoost = globalResonance[.mortalPulse, default: 0.4]
        var chunks: [String: Int] = [:]
        for (district, heat) in districtOverlay {
            let scaled = Double(baseChunkByBackend) * (0.70 + heat * 0.80 + pulseBoost * 0.35)
            chunks[district] = max(2, min(14, Int(scaled.rounded())))
        }
        return chunks
    }
}
