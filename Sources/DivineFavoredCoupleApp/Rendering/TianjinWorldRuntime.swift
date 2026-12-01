import Foundation
import GameKernel

private extension UInt8 {
    func saturatingAdd(_ value: UInt8) -> UInt8 {
        let (result, overflow) = addingReportingOverflow(value)
        return overflow ? .max : result
    }
}

public struct TianjinRuntimeLoadPlan: Sendable {
    public let tileID: TianjinWorldTileID
    public let priority: UInt16
    public let layerTag: String
    public let backend: CangyunRenderBackend
    public let protocolSchemaVersion: Int
    public let apiCompatLevel: Int
    public let backendTag: String
    public let geodataAuthorityTag: String
    public let geodataRevision: Int
    public let geodataTileMatrixTag: String
    public let geodataBoundsVersion: UInt8
    public let tianjinBoundsCgcs84: TianjinRuntimeGeoBounds
    public let districtMask16: UInt16
    public let streamBucketHint: UInt8
    public let streamSliceTier: UInt8
    public let streamIngressBudgetHint: UInt8
    public let worldStreamingSliceTier: UInt8
    public let worldLodBudgetHint: UInt8
    public let streamChunkTag: String

    public init(
        tileID: TianjinWorldTileID,
        priority: UInt16,
        layerTag: String,
        backend: CangyunRenderBackend,
        protocolSchemaVersion: Int,
        apiCompatLevel: Int,
        backendTag: String,
        geodataAuthorityTag: String,
        geodataRevision: Int,
        geodataTileMatrixTag: String,
        geodataBoundsVersion: UInt8,
        tianjinBoundsCgcs84: TianjinRuntimeGeoBounds,
        districtMask16: UInt16,
        streamBucketHint: UInt8,
        streamSliceTier: UInt8,
        streamIngressBudgetHint: UInt8,
        worldStreamingSliceTier: UInt8,
        worldLodBudgetHint: UInt8,
        streamChunkTag: String
    ) {
        self.tileID = tileID
        self.priority = priority
        self.layerTag = layerTag
        self.backend = backend
        self.protocolSchemaVersion = protocolSchemaVersion
        self.apiCompatLevel = apiCompatLevel
        self.backendTag = backendTag
        self.geodataAuthorityTag = geodataAuthorityTag
        self.geodataRevision = geodataRevision
        self.geodataTileMatrixTag = geodataTileMatrixTag
        self.geodataBoundsVersion = geodataBoundsVersion
        self.tianjinBoundsCgcs84 = tianjinBoundsCgcs84
        self.districtMask16 = districtMask16
        self.streamBucketHint = streamBucketHint
        self.streamSliceTier = streamSliceTier
        self.streamIngressBudgetHint = streamIngressBudgetHint
        self.worldStreamingSliceTier = worldStreamingSliceTier
        self.worldLodBudgetHint = worldLodBudgetHint
        self.streamChunkTag = streamChunkTag
    }
}

public struct TianjinRuntimeSceneQueue: Sendable {
    public let loads: [TianjinRuntimeLoadPlan]
    public let unloads: [TianjinWorldTileID]
    public let selectedBackendTag: String
    public let protocolSchemaVersion: Int
    public let apiCompatLevel: Int
    public let geodataBoundsVersion: UInt8
    public let queueBoundsCgcs84: TianjinRuntimeGeoBounds
    public let fallbackEngaged: Bool
    public let boundsProtocolMismatch: Bool

    public init(
        loads: [TianjinRuntimeLoadPlan],
        unloads: [TianjinWorldTileID],
        selectedBackendTag: String,
        protocolSchemaVersion: Int,
        apiCompatLevel: Int,
        geodataBoundsVersion: UInt8,
        queueBoundsCgcs84: TianjinRuntimeGeoBounds,
        fallbackEngaged: Bool,
        boundsProtocolMismatch: Bool
    ) {
        self.loads = loads
        self.unloads = unloads
        self.selectedBackendTag = selectedBackendTag
        self.protocolSchemaVersion = protocolSchemaVersion
        self.apiCompatLevel = apiCompatLevel
        self.geodataBoundsVersion = geodataBoundsVersion
        self.queueBoundsCgcs84 = queueBoundsCgcs84
        self.fallbackEngaged = fallbackEngaged
        self.boundsProtocolMismatch = boundsProtocolMismatch
    }
}

public struct TianjinRuntimeNarrativeTick: Sendable {
    public let storyEpoch: Int
    public let globalResonance: [TianjinNarrativeAxis: Double]
    public let regionStates: [TianjinNarrativeRegionState]

    public init(
        storyEpoch: Int,
        globalResonance: [TianjinNarrativeAxis: Double],
        regionStates: [TianjinNarrativeRegionState]
    ) {
        self.storyEpoch = storyEpoch
        self.globalResonance = globalResonance
        self.regionStates = regionStates
    }
}

public struct TianjinWorldRuntimeTick: Sendable {
    public let focusedTile: TianjinWorldTileID
    public let residentTiles: [TianjinWorldTileEnvelope]
    public let evictedTileIDs: [TianjinWorldTileID]
    public let runtimeBackend: CangyunRenderBackend
    public let backendReason: String
    public let sceneQueue: TianjinRuntimeSceneQueue
    public let narrative: TianjinRuntimeNarrativeTick

    public init(
        focusedTile: TianjinWorldTileID,
        residentTiles: [TianjinWorldTileEnvelope],
        evictedTileIDs: [TianjinWorldTileID],
        runtimeBackend: CangyunRenderBackend,
        backendReason: String,
        sceneQueue: TianjinRuntimeSceneQueue,
        narrative: TianjinRuntimeNarrativeTick
    ) {
        self.focusedTile = focusedTile
        self.residentTiles = residentTiles
        self.evictedTileIDs = evictedTileIDs
        self.runtimeBackend = runtimeBackend
        self.backendReason = backendReason
        self.sceneQueue = sceneQueue
        self.narrative = narrative
    }
}

public struct TianjinWorldRuntimeConfig: Sendable {
    public let initialCameraLatitude: Double
    public let initialCameraLongitude: Double
    public let initialViewRadiusKilometers: Double
    public let lod: Int
    public let preferUnrealBridge: Bool
    public let hasMetalRuntime: Bool
    public let hasUnrealBridge: Bool

    public init(
        initialCameraLatitude: Double = 39.125,
        initialCameraLongitude: Double = 117.200,
        initialViewRadiusKilometers: Double = 6.0,
        lod: Int = 0,
        preferUnrealBridge: Bool = false,
        hasMetalRuntime: Bool = true,
        hasUnrealBridge: Bool = false
    ) {
        self.initialCameraLatitude = initialCameraLatitude
        self.initialCameraLongitude = initialCameraLongitude
        self.initialViewRadiusKilometers = initialViewRadiusKilometers
        self.lod = lod
        self.preferUnrealBridge = preferUnrealBridge
        self.hasMetalRuntime = hasMetalRuntime
        self.hasUnrealBridge = hasUnrealBridge
    }
}

public final class TianjinWorldRuntime {
    private enum ProtocolCompatibility {
        static let expectedSchemaVersion = 3
        static let expectedCompatLevel = 1
    }

    private enum TianjinGeodataAuthority {
        static let tianjinStatsBureau = "tj-stats-gov-cn"
        static let geofabrikChinaExtract = "geofabrik-china"
    }

    private var streamer: TianjinWorldStreamer
    private var residentTileIDs: Set<TianjinWorldTileID>
    private var config: TianjinWorldRuntimeConfig
    private let narrativeEngine: TianjinNarrativeStateEngine
    private var storyEpoch: Int

    public init(
        streamer: TianjinWorldStreamer = TianjinWorldStreamer(),
        config: TianjinWorldRuntimeConfig = TianjinWorldRuntimeConfig(),
        narrativeEngine: TianjinNarrativeStateEngine = TianjinNarrativeStateEngine(),
        initialStoryEpoch: Int = 0
    ) {
        self.streamer = streamer
        self.config = config
        self.residentTileIDs = []
        self.narrativeEngine = narrativeEngine
        self.storyEpoch = initialStoryEpoch
    }

    public func bootstrap() -> TianjinWorldRuntimeTick? {
        tick(
            cameraLatitude: config.initialCameraLatitude,
            cameraLongitude: config.initialCameraLongitude,
            viewRadiusKilometers: config.initialViewRadiusKilometers,
            lod: config.lod,
            worldClockMinutes: 8 * 60
        )
    }

    public func tick(
        cameraLatitude: Double,
        cameraLongitude: Double,
        viewRadiusKilometers: Double,
        lod: Int,
        worldClockMinutes: Int
    ) -> TianjinWorldRuntimeTick? {
        let request = TianjinStreamingRequest(
            cameraLatitude: cameraLatitude,
            cameraLongitude: cameraLongitude,
            viewRadiusKilometers: viewRadiusKilometers,
            lod: lod
        )

        guard let snapshot = streamer.buildSnapshot(
            request: request,
            currentlyResident: residentTileIDs,
            preferUnrealBridge: config.preferUnrealBridge,
            hasMetalRuntime: config.hasMetalRuntime,
            hasUnrealBridge: config.hasUnrealBridge
        ) else {
            residentTileIDs.removeAll(keepingCapacity: true)
            return nil
        }

        residentTileIDs = Set(snapshot.residentTiles.map(\.id))

        let narrativeWorldState = narrativeEngine.buildWorldState(
            snapshot: snapshot,
            previousEpoch: storyEpoch,
            worldClockMinutes: worldClockMinutes
        )
        storyEpoch = narrativeWorldState.storyEpoch

        return TianjinWorldRuntimeTick(
            focusedTile: snapshot.focusedTile,
            residentTiles: snapshot.residentTiles,
            evictedTileIDs: snapshot.evictedTileIDs,
            runtimeBackend: snapshot.runtime.selectedBackend,
            backendReason: snapshot.runtime.reason,
            sceneQueue: buildSceneQueue(from: snapshot),
            narrative: TianjinRuntimeNarrativeTick(
                storyEpoch: narrativeWorldState.storyEpoch,
                globalResonance: narrativeWorldState.globalResonance,
                regionStates: narrativeWorldState.regionStates
            )
        )
    }

    public func updateRuntimeCapabilities(
        preferUnrealBridge: Bool? = nil,
        hasMetalRuntime: Bool? = nil,
        hasUnrealBridge: Bool? = nil
    ) {
        config = TianjinWorldRuntimeConfig(
            initialCameraLatitude: config.initialCameraLatitude,
            initialCameraLongitude: config.initialCameraLongitude,
            initialViewRadiusKilometers: config.initialViewRadiusKilometers,
            lod: config.lod,
            preferUnrealBridge: preferUnrealBridge ?? config.preferUnrealBridge,
            hasMetalRuntime: hasMetalRuntime ?? config.hasMetalRuntime,
            hasUnrealBridge: hasUnrealBridge ?? config.hasUnrealBridge
        )
    }

    private func buildSceneQueue(from snapshot: TianjinStreamingSnapshot) -> TianjinRuntimeSceneQueue {
        let protocolProfile = protocolProfile(for: snapshot.runtime.selectedBackend)
        let fallbackEngaged = protocolProfile.schemaVersion != ProtocolCompatibility.expectedSchemaVersion
            || protocolProfile.compatLevel != ProtocolCompatibility.expectedCompatLevel

        let sortedLoads = snapshot.residentTiles.sorted { lhs, rhs in
            let leftScore = priorityScore(for: lhs, focus: snapshot.focusedTile)
            let rightScore = priorityScore(for: rhs, focus: snapshot.focusedTile)
            if leftScore == rightScore {
                if lhs.id.gridY == rhs.id.gridY {
                    return lhs.id.gridX < rhs.id.gridX
                }
                return lhs.id.gridY < rhs.id.gridY
            }
            return leftScore < rightScore
        }

        let loadPlans = sortedLoads.map { tile in
            let streamProfile = streamer.geoIndex.streamProfile(for: tile.id)
            let upgradeProfile = streamer.geoIndex.streamingUpgradeProfile(for: tile.id)
            let tileSchemaVersion = Int(streamProfile.protocolSchemaVersion)
            let tileCompatLevel = Int(streamProfile.apiCompatLevel)
            let tileAuthorityTag = streamProfile.authorityTag
            let tileChunkTag = streamProfile.streamChunkTag
            let callsiteEnvelope = streamer.geoIndex.buildStreamCallsiteEnvelope(for: tile.id)
            let tileFallbackNeeded = requiresFallback(
                schemaVersion: tileSchemaVersion,
                compatLevel: tileCompatLevel,
                authorityTag: tileAuthorityTag
            )

            return TianjinRuntimeLoadPlan(
                tileID: tile.id,
                priority: UInt16(priorityScore(for: tile, focus: snapshot.focusedTile)),
                layerTag: "\(tile.sceneLayerTag)-ld\(tile.landmarkDensity)",
                backend: tileFallbackNeeded ? .fallback : snapshot.runtime.selectedBackend,
                protocolSchemaVersion: tileFallbackNeeded ? 1 : tileSchemaVersion,
                apiCompatLevel: tileFallbackNeeded ? 0 : tileCompatLevel,
                backendTag: tileFallbackNeeded ? "fallback" : protocolProfile.backendTag,
                geodataAuthorityTag: tileFallbackNeeded
                    ? TianjinGeodataAuthority.geofabrikChinaExtract
                    : tileAuthorityTag,
                geodataRevision: tileFallbackNeeded ? 20251001 : streamProfile.geodataRevision,
                geodataTileMatrixTag: tileFallbackNeeded ? "cgcs2000-z8" : streamProfile.geodataTileMatrixTag,
                geodataBoundsVersion: tileFallbackNeeded ? 1 : streamProfile.geodataBoundsVersion,
                tianjinBoundsCgcs84: tileFallbackNeeded ? fallbackTianjinBounds() : streamProfile.tianjinBoundsCgcs84,
                districtMask16: tileFallbackNeeded
                    ? TianjinGeoDistrictMask.fullCoverage
                    : callsiteEnvelope.districtMaskNormalized16,
                streamBucketHint: tileFallbackNeeded ? 1 : streamProfile.streamBucketHint,
                streamSliceTier: tileFallbackNeeded ? 0 : callsiteEnvelope.streamSliceTier,
                streamIngressBudgetHint: tileFallbackNeeded ? 2 : callsiteEnvelope.streamIngressBudgetHint,
                worldStreamingSliceTier: worldStreamingSliceTier(
                    for: tile.id,
                    backend: tileFallbackNeeded ? .fallback : snapshot.runtime.selectedBackend,
                    streamSliceTier: tileFallbackNeeded ? 0 : callsiteEnvelope.streamSliceTier,
                    boundsProtocolMismatch: false
                ),
                worldLodBudgetHint: worldLodBudgetHint(
                    for: tile.id,
                    backend: tileFallbackNeeded ? .fallback : snapshot.runtime.selectedBackend,
                    boundsProtocolMismatch: false
                ),
                streamChunkTag: tileFallbackNeeded
                    ? "tj-fallback"
                    : runtimeChunkTag(baseChunkTag: tileChunkTag, upgradeProfile: upgradeProfile, callsiteEnvelope: callsiteEnvelope)
            )
        }

        let queueFallback = fallbackEngaged || loadPlans.contains(where: { $0.backend == .fallback })

        let queueBoundsVersion = loadPlans.map(\.geodataBoundsVersion).max() ?? 1
        let queueBounds = selectQueueBounds(from: loadPlans, backend: snapshot.runtime.selectedBackend)
        let narrativeMismatch = narrativeEngine.isBoundsProtocolMismatch(
            backend: snapshot.runtime.selectedBackend,
            geodataBoundsVersion: Int(queueBoundsVersion)
        )
        let queueBoundsMismatch = narrativeMismatch
            || protocolProfile.schemaVersion != ProtocolCompatibility.expectedSchemaVersion
            || protocolProfile.compatLevel != ProtocolCompatibility.expectedCompatLevel

        let effectiveLoadPlans = queueBoundsMismatch
            ? degradeLoadPlansForProtocolMismatch(loadPlans)
            : loadPlans

        let effectiveQueueBounds = queueBoundsMismatch ? fallbackTianjinBounds() : queueBounds

        return TianjinRuntimeSceneQueue(
            loads: effectiveLoadPlans,
            unloads: snapshot.evictedTileIDs,
            selectedBackendTag: protocolProfile.backendTag,
            protocolSchemaVersion: protocolProfile.schemaVersion,
            apiCompatLevel: protocolProfile.compatLevel,
            geodataBoundsVersion: queueBoundsMismatch ? 1 : queueBoundsVersion,
            queueBoundsCgcs84: effectiveQueueBounds,
            fallbackEngaged: queueFallback || queueBoundsMismatch,
            boundsProtocolMismatch: queueBoundsMismatch
        )
    }

    private func requiresFallback(schemaVersion: Int, compatLevel: Int, authorityTag: String) -> Bool {
        if schemaVersion != ProtocolCompatibility.expectedSchemaVersion {
            return true
        }
        if compatLevel < ProtocolCompatibility.expectedCompatLevel {
            return true
        }
        let recognizedAuthority = authorityTag == TianjinGeodataAuthority.tianjinStatsBureau
            || authorityTag == TianjinGeodataAuthority.geofabrikChinaExtract
        return !recognizedAuthority
    }

    private func protocolProfile(for backend: CangyunRenderBackend) -> (schemaVersion: Int, compatLevel: Int, backendTag: String) {
        switch backend {
        case .unreal:
            return (3, 1, "ue5.7-bridge")
        case .metal:
            return (3, 1, "metal4")
        case .fallback:
            return (1, 0, "fallback")
        }
    }

    private func selectQueueBounds(from loadPlans: [TianjinRuntimeLoadPlan], backend: CangyunRenderBackend) -> TianjinRuntimeGeoBounds {
        if let maxVersionPlan = loadPlans.max(by: { $0.geodataBoundsVersion < $1.geodataBoundsVersion }) {
            return maxVersionPlan.tianjinBoundsCgcs84
        }

        switch backend {
        case .metal, .unreal:
            return TianjinRuntimeGeoBounds(west: 116.7167, south: 38.5667, east: 118.0667, north: 40.25)
        case .fallback:
            return fallbackTianjinBounds()
        }
    }

    private func degradeLoadPlansForProtocolMismatch(_ loadPlans: [TianjinRuntimeLoadPlan]) -> [TianjinRuntimeLoadPlan] {
        loadPlans.map { plan in
            TianjinRuntimeLoadPlan(
                tileID: plan.tileID,
                priority: plan.priority,
                layerTag: plan.layerTag,
                backend: .fallback,
                protocolSchemaVersion: 1,
                apiCompatLevel: 0,
                backendTag: "fallback",
                geodataAuthorityTag: TianjinGeodataAuthority.geofabrikChinaExtract,
                geodataRevision: min(plan.geodataRevision, 20251001),
                geodataTileMatrixTag: "cgcs2000-z8",
                geodataBoundsVersion: 1,
                tianjinBoundsCgcs84: fallbackTianjinBounds(),
                districtMask16: TianjinGeoDistrictMask.fullCoverage,
                streamBucketHint: max(1, min(plan.streamBucketHint, 1)),
                streamSliceTier: 0,
                streamIngressBudgetHint: 2,
                worldStreamingSliceTier: worldStreamingSliceTier(
                    for: plan.tileID,
                    backend: .fallback,
                    streamSliceTier: 0,
                    boundsProtocolMismatch: true
                ),
                worldLodBudgetHint: worldLodBudgetHint(
                    for: plan.tileID,
                    backend: .fallback,
                    boundsProtocolMismatch: true
                ),
                streamChunkTag: "tj-fallback"
            )
        }
    }

    private func fallbackTianjinBounds() -> TianjinRuntimeGeoBounds {
        TianjinRuntimeGeoBounds(
            west: 116.800,
            south: 38.620,
            east: 117.950,
            north: 40.100
        )
    }

    private func normalizedDistrictMask16(_ districtMask16: UInt16, geodataBoundsVersion: UInt8) -> UInt16 {
        let normalized = districtMask16 == 0 ? TianjinGeoDistrictMask.fullCoverage : districtMask16

        if geodataBoundsVersion >= 4 {
            let tianjinCoreMask: UInt16 = 0b0000001111111111
            return normalized & tianjinCoreMask
        }

        return normalized
    }

    private func runtimeChunkTag(
        baseChunkTag: String,
        upgradeProfile: TianjinGeoStreamingUpgradeProfile,
        callsiteEnvelope: TianjinGeoStreamCallsiteEnvelope
    ) -> String {
        let normalizedMask = callsiteEnvelope.districtMaskNormalized16
        let sceneEpoch = Int(geodataEpochHint(mask: normalizedMask, boundsVersion: upgradeProfile.geodataBoundsVersion))
        let shard = worldStateShardTag(mask: normalizedMask)
        let narrativeLane = narrativeLaneHint(
            mask: normalizedMask,
            shardID: upgradeProfile.worldStateShardID,
            boundsVersion: upgradeProfile.geodataBoundsVersion
        )
        let streamSliceTier = max(
            callsiteEnvelope.streamSliceTier,
            streamSliceTierHint(
                mask: normalizedMask,
                boundsVersion: upgradeProfile.geodataBoundsVersion,
                narrativeLane: narrativeLane
            )
        )
        let adjustedStreamSliceTier = adjustedStreamSliceTierForHydroBand(
            baseTier: streamSliceTier,
            hydroNarrativeBandTag: callsiteEnvelope.tianjinHydroNarrativeBandTag,
            authorityEvidenceTag: callsiteEnvelope.tianjinAuthorityEvidenceTag,
            digestVersionTag: resolveDigestVersionTag(
                requested: callsiteEnvelope.digestVersionTag,
                authorityEvidenceTag: callsiteEnvelope.tianjinAuthorityEvidenceTag,
                streamContractRevision: callsiteEnvelope.streamContractRevision
            )
        )
        let chronoBand = max(
            upgradeProfile.worldChronoBandHint,
            worldChronoBandHint(
                mask: normalizedMask,
                shardID: upgradeProfile.worldStateShardID,
                boundsVersion: upgradeProfile.geodataBoundsVersion,
                narrativeLane: narrativeLane
            )
        )
        let backendUpgradeHint = backendUpgradeHintTag(baseChunkTag: baseChunkTag)
        let districtHex = String(format: "%04x", Int(normalizedMask))
        let districtHiHex = String(format: "%02x", Int((normalizedMask >> 8) & 0x00FF))
        let districtLoHex = String(format: "%02x", Int(normalizedMask & 0x00FF))
        let sourceTag = sanitizedAuthorityTag(upgradeProfile.worldDataAuthorityTag)
        let tileGridHash = tileGridHashTag(from: baseChunkTag)
        let districtMaskOverflow = (upgradeProfile.districtMask16 & 0xFF00) != 0
        let laneOverflow = districtMaskOverflow ? "ovf-dm" : "ovf-none"
        let digestVersionTag = resolveDigestVersionTag(
            requested: callsiteEnvelope.digestVersionTag,
            authorityEvidenceTag: callsiteEnvelope.tianjinAuthorityEvidenceTag,
            streamContractRevision: callsiteEnvelope.streamContractRevision
        )
        let digestFallbackSignal = digestFallbackSignalTag(
            requested: callsiteEnvelope.digestVersionTag,
            resolved: digestVersionTag,
            authorityEvidenceTag: callsiteEnvelope.tianjinAuthorityEvidenceTag,
            streamContractRevision: callsiteEnvelope.streamContractRevision
        )
        let digestFallbackCounter = digestFallbackCounterTag(
            fallbackSignal: digestFallbackSignal,
            districtMask: normalizedMask,
            streamSliceTier: streamSliceTier,
            streamContractRevision: callsiteEnvelope.streamContractRevision
        )
        let worldStateEpochBridgeTag = worldStateEpochBridgeTag(
            worldClockBandTag: callsiteEnvelope.tianjinWorldClockBandTag,
            digestVersionTag: digestVersionTag,
            streamContractRevision: callsiteEnvelope.streamContractRevision,
            worldStreamingSliceTier: streamSliceTier,
            hydroNarrativeBandTag: callsiteEnvelope.tianjinHydroNarrativeBandTag
        )
        let engineBridgeTag = engineBridgeProtocolTag(
            backendUpgradeHint: backendUpgradeHint,
            digestVersionTag: digestVersionTag,
            streamContractRevision: callsiteEnvelope.streamContractRevision
        )
        let renderBridgeModeTag = renderBridgeModeTag(
            backendUpgradeHint: backendUpgradeHint,
            digestVersionTag: digestVersionTag,
            streamContractRevision: callsiteEnvelope.streamContractRevision,
            geodataBoundsVersion: upgradeProfile.geodataBoundsVersion,
            authorityEvidenceTag: callsiteEnvelope.tianjinAuthorityEvidenceTag,
            hydroNarrativeBandTag: callsiteEnvelope.tianjinHydroNarrativeBandTag
        )
        let narrativeBridgeModeTag = resolveNarrativeBridgeModeTag(
            authorityEvidenceTag: callsiteEnvelope.tianjinAuthorityEvidenceTag,
            digestVersionTag: digestVersionTag,
            digestFallbackSignal: digestFallbackSignal,
            hydroNarrativeBandTag: callsiteEnvelope.tianjinHydroNarrativeBandTag,
            worldStreamingSliceTier: adjustedStreamSliceTier
        )
        let narrativeSceneStateTag = narrativeSceneStateTag(
            worldClockBandTag: callsiteEnvelope.tianjinWorldClockBandTag,
            districtNarrativePhaseTag: callsiteEnvelope.tianjinDistrictNarrativePhaseTag,
            hydroNarrativeBandTag: callsiteEnvelope.tianjinHydroNarrativeBandTag,
            narrativeBridgeModeTag: narrativeBridgeModeTag,
            digestVersionTag: digestVersionTag,
            storyEpoch: storyEpoch
        )
        let hydroBridgeGuardTag = resolveHydroBridgeGuardTag(
            hydroNarrativeBandTag: callsiteEnvelope.tianjinHydroNarrativeBandTag,
            worldStreamingSliceTier: adjustedStreamSliceTier,
            authorityEvidenceTag: callsiteEnvelope.tianjinAuthorityEvidenceTag,
            digestVersionTag: digestVersionTag,
            narrativeBridgeModeTag: narrativeBridgeModeTag
        )
        let storyStateDigest = storyStateDigestTag(
            mask: normalizedMask,
            boundsVersion: upgradeProfile.geodataBoundsVersion,
            narrativeVersion: upgradeProfile.narrativeStreamStateVersion,
            chronoBand: chronoBand,
            shardID: upgradeProfile.worldStateShardID,
            upgradeDigestSeed: UInt32(upgradeProfile.tianjinGeoDatasetEpoch),
            bridgeCompatLevel: UInt8(upgradeProfile.crossBackendRenderBridgeVersion & 0x0F),
            digestVersionTag: digestVersionTag
        )
        let worldStateTopologyTag = worldStateTopologyTag(
            geoShardID: callsiteEnvelope.geoShardID,
            districtMask16: normalizedMask,
            geodataBoundsVersion: upgradeProfile.geodataBoundsVersion,
            worldStreamingSliceTier: adjustedStreamSliceTier,
            worldLodBudgetHint: upgradeProfile.streamIngressBudgetHint
        )
        return "\(baseChunkTag)|\(upgradeProfile.renderBridgeTag)|api\(backendUpgradeHint)|ebp\(engineBridgeTag)|rbm\(renderBridgeModeTag)|rbv\(upgradeProfile.crossBackendRenderBridgeVersion)|scr\(callsiteEnvelope.streamContractRevision)|spf\(upgradeProfile.streamProtocolFloor)|sfm\(upgradeProfile.streamFallbackMode)|lane\(upgradeProfile.worldStreamLaneTag)|lp\(upgradeProfile.worldStreamLanePriority)|hlod\(upgradeProfile.worldPartitionHLODHint)|p\(upgradeProfile.worldPartitionCellMeters)|bv\(upgradeProfile.geodataBoundsVersion)|dm\(districtHex)|dms\(String(format: "%04x", Int(callsiteEnvelope.geoShardID)))|gcc\(callsiteEnvelope.geoCellCodeTag)|gst\(callsiteEnvelope.geoShardTag)|grb\(callsiteEnvelope.geoRingBandTag)|ghc\(callsiteEnvelope.geoHydroCellTag)|glb\(callsiteEnvelope.geoTianjinLodBandTag)|gsg\(callsiteEnvelope.geoStreamingGridTag)|wst\(worldStateTopologyTag)|dmh\(districtHiHex)|dml\(districtLoHex)|ib\(upgradeProfile.streamIngressBudgetHint)|pf\(upgradeProfile.streamPrefetchWindowHint)|rt\(upgradeProfile.streamRingTierHint)|nsv\(upgradeProfile.narrativeStreamStateVersion)|auth\(sourceTag)|aev\(callsiteEnvelope.tianjinAuthorityEvidenceTag)|agr\(callsiteEnvelope.tianjinGeoAnchorTag)|asg\(callsiteEnvelope.tianjinWorldSliceGridTag)|awp\(callsiteEnvelope.tianjinWorldPartitionTag)|ahb\(callsiteEnvelope.tianjinHydroNarrativeBandTag)|adl\(callsiteEnvelope.tianjinDockLogisticsTierTag)|acb\(callsiteEnvelope.tianjinWorldClockBandTag)|acm\(callsiteEnvelope.tianjinCanalMobilityIndexTag)|adp\(callsiteEnvelope.tianjinDistrictNarrativePhaseTag)|dse\(upgradeProfile.tianjinGeoDatasetEpoch)|wpw\(upgradeProfile.worldPartitionStreamingWeight)|gh\(tileGridHash)|se\(sceneEpoch)|ws\(shard)|wsi\(upgradeProfile.worldStateShardID)|nl\(narrativeLane)|st\(adjustedStreamSliceTier)|cb\(chronoBand)|gcr\(upgradeProfile.tianjinGeoCellRevision)|gcid\(upgradeProfile.tianjinGeoCellID)|ssdv\(digestVersionTag)|dfs\(digestFallbackSignal)|dfc\(digestFallbackCounter)|wep\(worldStateEpochBridgeTag)|nbm\(narrativeBridgeModeTag)|nss\(narrativeSceneStateTag)|hbg\(hydroBridgeGuardTag)|ssdo\(laneOverflow)|ssd\(storyStateDigest)"
    }

    private func sanitizedAuthorityTag(_ rawTag: String) -> String {
        let lowered = rawTag.lowercased()
        let allowed = lowered.unicodeScalars.filter { scalar in
            (scalar.value >= 97 && scalar.value <= 122)
                || (scalar.value >= 48 && scalar.value <= 57)
                || scalar == "-"
        }
        return allowed.isEmpty ? "unknown" : String(String.UnicodeScalarView(allowed))
    }

    private func backendUpgradeHintTag(baseChunkTag: String) -> String {
        let normalizedTag = baseChunkTag.lowercased()

        if normalizedTag.contains("ue5.7") || normalizedTag.contains("ue57") || normalizedTag.contains("unreal") {
            return "ue57"
        }
        if normalizedTag.contains("metal4") || normalizedTag.contains("mtl4") || normalizedTag.contains("metal") {
            return "mtl4"
        }
        return "compat"
    }

    private func worldStateTopologyTag(
        geoShardID: UInt16,
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        worldStreamingSliceTier: UInt8,
        worldLodBudgetHint: UInt8
    ) -> String {
        let shardNibble = UInt16(geoShardID & 0x000F)
        let districtNibble = UInt16((districtMask16 >> 12) & 0x000F)
        let boundsNibble = UInt16(geodataBoundsVersion & 0x0F)
        let sliceNibble = UInt16(worldStreamingSliceTier & 0x0F)
        let lodNibble = UInt16(worldLodBudgetHint & 0x0F)
        let packed = (shardNibble << 16)
            | (districtNibble << 12)
            | (boundsNibble << 8)
            | (sliceNibble << 4)
            | lodNibble
        return String(format: "%05x", Int(packed))
    }

    private func tileGridHashTag(from baseChunkTag: String) -> String {
        let hashValue = baseChunkTag.unicodeScalars.reduce(UInt32(2166136261)) { partial, scalar in
            let mixed = partial ^ UInt32(scalar.value)
            return mixed &* 16777619
        }
        return String(format: "%08x", hashValue)
    }

    private func engineBridgeProtocolTag(
        backendUpgradeHint: String,
        digestVersionTag: String,
        streamContractRevision: UInt8
    ) -> String {
        let backendToken: String
        switch backendUpgradeHint {
        case "ue57":
            backendToken = "ue57"
        case "mtl4":
            backendToken = "mtl4"
        default:
            backendToken = "compat"
        }

        let digestToken = digestVersionTag == "v2" ? "d2" : "d1"
        let revisionToken = streamContractRevision >= 6 ? "r6p" : "r5m"
        return "\(backendToken)-\(digestToken)-\(revisionToken)"
    }

    private func renderBridgeModeTag(
        backendUpgradeHint: String,
        digestVersionTag: String,
        streamContractRevision: UInt8,
        geodataBoundsVersion: UInt8,
        authorityEvidenceTag: String,
        hydroNarrativeBandTag: String
    ) -> String {
        let trustedAuthority = authorityEvidenceTag == "cn-tj-stats-v2"
            || authorityEvidenceTag == "cn-tj-stats-v3"
        let hydroReady = !hydroNarrativeBandTag.contains("hdelta") || trustedAuthority
        let upgradeReady = streamContractRevision >= 6
            && geodataBoundsVersion >= 4
            && trustedAuthority
            && hydroReady

        if backendUpgradeHint == "mtl4", digestVersionTag == "v2", upgradeReady {
            return "metal4-ready"
        }
        if backendUpgradeHint == "ue57", digestVersionTag == "v2", upgradeReady {
            return "ue57-ready"
        }
        if digestVersionTag == "v2", streamContractRevision >= 5, trustedAuthority {
            return "compat"
        }
        return "fallback"
    }

    private func geodataEpochHint(mask: UInt16, boundsVersion: UInt8) -> UInt16 {
        let activeDistrictBits = UInt16(mask.nonzeroBitCount)
        return UInt16(boundsVersion) * 100 + activeDistrictBits
    }

    private func worldStateShardTag(mask: UInt16) -> String {
        let sectors = [
            (bit: UInt16(1 << 0), tag: "core"),
            (bit: UInt16(1 << 1), tag: "port"),
            (bit: UInt16(1 << 2), tag: "river"),
            (bit: UInt16(1 << 3), tag: "north"),
            (bit: UInt16(1 << 4), tag: "west")
        ]
        let selected = sectors.compactMap { (mask & $0.bit) == 0 ? nil : $0.tag }
        return selected.isEmpty ? "all" : selected.joined(separator: ".")
    }

    private func narrativeLaneHint(mask: UInt16, shardID: UInt8, boundsVersion: UInt8) -> UInt8 {
        let activeDistricts = UInt8(mask.nonzeroBitCount)
        let shardBand = shardID % 4

        if boundsVersion >= 4 {
            return min(3, max(shardBand, activeDistricts / 3))
        }

        return min(2, max(shardBand, activeDistricts / 4))
    }

    private func streamSliceTierHint(mask: UInt16, boundsVersion: UInt8, narrativeLane: UInt8) -> UInt8 {
        let activeDistricts = UInt8(mask.nonzeroBitCount)
        let densityBase: UInt8

        if boundsVersion >= 4 {
            densityBase = min(3, activeDistricts / 3)
        } else {
            densityBase = min(2, activeDistricts / 4)
        }

        return min(3, max(densityBase, narrativeLane))
    }

    private func worldChronoBandHint(
        mask: UInt16,
        shardID: UInt8,
        boundsVersion: UInt8,
        narrativeLane: UInt8
    ) -> UInt8 {
        let activeDistricts = UInt8(mask.nonzeroBitCount)
        let districtBand = min(3, activeDistricts / 3)
        let shardBand = shardID % 4
        let versionLift: UInt8 = boundsVersion >= 4 ? 1 : 0
        return min(4, max(narrativeLane.saturatingAdd(versionLift), max(districtBand, shardBand)))
    }

    private func storyStateDigestTag(
        mask: UInt16,
        boundsVersion: UInt8,
        narrativeVersion: UInt8,
        chronoBand: UInt8,
        shardID: UInt8,
        upgradeDigestSeed: UInt32,
        bridgeCompatLevel: UInt8,
        digestVersionTag: String
    ) -> String {
        let narrativeLane = narrativeLaneHint(mask: mask, shardID: shardID, boundsVersion: boundsVersion)
        let streamSliceTier = streamSliceTierHint(
            mask: mask,
            boundsVersion: boundsVersion,
            narrativeLane: narrativeLane
        )
        let narrativeEpochHint = UInt32(geodataEpochHint(mask: mask, boundsVersion: boundsVersion))
        let packed = buildStoryStateDigest(
            mask: mask,
            boundsVersion: boundsVersion,
            narrativeVersion: narrativeVersion,
            worldStreamingSliceTier: streamSliceTier,
            narrativeEpochHint: narrativeEpochHint,
            digestVersionTag: digestVersionTag
        )
        let compatNibble = UInt32(bridgeCompatLevel & 0x0F)
        let seedTail = UInt32(((chronoBand & 0x03) << 6) | ((bridgeCompatLevel & 0x03) << 4) | (narrativeLane & 0x0F))
        let stabilizedSeed = (upgradeDigestSeed & 0xFFFF_FF00) | seedTail
        let compatMixed = packed ^ (compatNibble << 20)
        let merged = compatMixed ^ stabilizedSeed
        return String(format: "%08x", merged)
    }

    private func resolveDigestVersionTag(
        requested: String,
        authorityEvidenceTag: String,
        streamContractRevision: UInt8
    ) -> String {
        let normalized = requested.lowercased()
        let trustedV2Authority = authorityEvidenceTag == "cn-tj-stats-v2"
            || authorityEvidenceTag == "cn-tj-stats-v3"

        if normalized == "v2", trustedV2Authority, streamContractRevision >= 6 {
            return "v2"
        }

        return "v1"
    }

    private func digestFallbackSignalTag(
        requested: String,
        resolved: String,
        authorityEvidenceTag: String,
        streamContractRevision: UInt8
    ) -> String {
        let requestedNormalized = requested.lowercased()
        if requestedNormalized == resolved {
            return "ok"
        }

        if requestedNormalized == "v2", resolved == "v1" {
            if authorityEvidenceTag == "authority-unverified" || authorityEvidenceTag == "osm-geofabrik-fallback" {
                return "aev"
            }
            if streamContractRevision < 6 {
                return "scr"
            }
            return "guard"
        }

        return "compat"
    }

    private func digestFallbackCounterTag(
        fallbackSignal: String,
        districtMask: UInt16,
        streamSliceTier: UInt8,
        streamContractRevision: UInt8
    ) -> String {
        if fallbackSignal == "ok" {
            return "00"
        }

        let fallbackBase: UInt8
        switch fallbackSignal {
        case "aev":
            fallbackBase = 0xA0
        case "scr":
            fallbackBase = 0xC0
        case "guard":
            fallbackBase = 0x90
        default:
            fallbackBase = 0x80
        }

        let districtBucket = UInt8(min(0x0F, districtMask.nonzeroBitCount))
        let tierPenalty = min(UInt8(0x0F), streamSliceTier.saturatingAdd(streamContractRevision % 3))
        let signalCount = fallbackBase | max(districtBucket, tierPenalty)
        return String(format: "%02x", signalCount)
    }

    private func adjustedStreamSliceTierForHydroBand(
        baseTier: UInt8,
        hydroNarrativeBandTag: String,
        authorityEvidenceTag: String,
        digestVersionTag: String
    ) -> UInt8 {
        if hydroNarrativeBandTag.contains("hdelta") {
            let trustedAuthority = authorityEvidenceTag == "cn-tj-stats-v2"
                || authorityEvidenceTag == "cn-tj-stats-v3"
            if trustedAuthority && digestVersionTag == "v2" {
                return max(baseTier, 2)
            }
            return min(baseTier, 1)
        }

        return baseTier
    }

    private func resolveNarrativeBridgeModeTag(
        authorityEvidenceTag: String,
        digestVersionTag: String,
        digestFallbackSignal: String,
        hydroNarrativeBandTag: String,
        worldStreamingSliceTier: UInt8
    ) -> String {
        let trustedAuthority = authorityEvidenceTag == "cn-tj-stats-v2"
            || authorityEvidenceTag == "cn-tj-stats-v3"
        let deltaHydroBand = hydroNarrativeBandTag.contains("hdelta")

        if trustedAuthority,
           digestVersionTag == "v2",
           digestFallbackSignal == "ok",
           (!deltaHydroBand || worldStreamingSliceTier >= 2) {
            return "nbm-v2"
        }

        if digestFallbackSignal == "ok", trustedAuthority {
            return "nbm-safe"
        }

        if digestFallbackSignal == "aev" || digestFallbackSignal == "scr" || deltaHydroBand {
            return "nbm-fallback"
        }

        return "nbm-safe"
    }

    private func narrativeSceneStateTag(
        worldClockBandTag: String,
        districtNarrativePhaseTag: String,
        hydroNarrativeBandTag: String,
        narrativeBridgeModeTag: String,
        digestVersionTag: String,
        storyEpoch: Int
    ) -> String {
        let clockCode: UInt8
        switch worldClockBandTag {
        case "pre-dawn":
            clockCode = 1
        case "day":
            clockCode = 2
        case "dusk":
            clockCode = 3
        default:
            clockCode = 0
        }

        let phaseCode: UInt8
        switch districtNarrativePhaseTag {
        case "phase-core":
            phaseCode = 1
        case "phase-port":
            phaseCode = 2
        case "phase-mixed":
            phaseCode = 3
        default:
            phaseCode = 0
        }

        let hydroCode: UInt8
        if hydroNarrativeBandTag.contains("hdelta") {
            hydroCode = 3
        } else if hydroNarrativeBandTag.contains("hcanal") {
            hydroCode = 2
        } else if hydroNarrativeBandTag.contains("htributary") {
            hydroCode = 1
        } else {
            hydroCode = 0
        }

        let bridgeCode: UInt8
        switch narrativeBridgeModeTag {
        case "nbm-v2":
            bridgeCode = 2
        case "nbm-fallback":
            bridgeCode = 3
        default:
            bridgeCode = 1
        }

        let digestCode: UInt8 = digestVersionTag == "v2" ? 2 : 1
        let epochCode = UInt8((storyEpoch & 0x3F) % 4)
        let packed = (UInt16(clockCode & 0x03) << 10)
            | (UInt16(phaseCode & 0x03) << 8)
            | (UInt16(hydroCode & 0x03) << 6)
            | (UInt16(bridgeCode & 0x03) << 4)
            | (UInt16(digestCode & 0x03) << 2)
            | UInt16(epochCode & 0x03)

        return String(format: "%03x", packed)
    }

    private func resolveHydroBridgeGuardTag(
        hydroNarrativeBandTag: String,
        worldStreamingSliceTier: UInt8,
        authorityEvidenceTag: String,
        digestVersionTag: String,
        narrativeBridgeModeTag: String
    ) -> String {
        let isDeltaBand = hydroNarrativeBandTag.contains("hdelta")
        if !isDeltaBand {
            return "hbg-open"
        }

        let trustedAuthority = authorityEvidenceTag == "cn-tj-stats-v2"
            || authorityEvidenceTag == "cn-tj-stats-v3"
        if !trustedAuthority {
            return "hbg-auth"
        }
        if digestVersionTag != "v2" {
            return "hbg-digest"
        }
        if worldStreamingSliceTier < 2 {
            return "hbg-tier"
        }
        if narrativeBridgeModeTag != "nbm-v2" {
            return "hbg-mode"
        }

        return "hbg-lock"
    }

    private func worldStateEpochBridgeTag(
        worldClockBandTag: String,
        digestVersionTag: String,
        streamContractRevision: UInt8,
        worldStreamingSliceTier: UInt8,
        hydroNarrativeBandTag: String
    ) -> String {
        let clockBandCode: UInt8
        switch worldClockBandTag {
        case "pre-dawn":
            clockBandCode = 1
        case "day":
            clockBandCode = 2
        case "dusk":
            clockBandCode = 3
        default:
            clockBandCode = 0
        }

        let digestCode: UInt8 = digestVersionTag == "v2" ? 2 : 1
        let revisionCode: UInt8 = streamContractRevision >= 6 ? 2 : 1
        let hydroCode: UInt8
        if hydroNarrativeBandTag.contains("hdelta") {
            hydroCode = 3
        } else if hydroNarrativeBandTag.contains("hcanal") {
            hydroCode = 2
        } else if hydroNarrativeBandTag.contains("htributary") {
            hydroCode = 1
        } else {
            hydroCode = 0
        }

        let packed = (UInt16(clockBandCode & 0x03) << 6)
            | (UInt16(digestCode & 0x03) << 4)
            | (UInt16(revisionCode & 0x03) << 2)
            | UInt16(min(worldStreamingSliceTier, hydroCode) & 0x03)
        return String(format: "%02x", packed)
    }

    private func buildStoryStateDigest(
        mask: UInt16,
        boundsVersion: UInt8,
        narrativeVersion: UInt8,
        worldStreamingSliceTier: UInt8,
        narrativeEpochHint: UInt32,
        digestVersionTag: String
    ) -> UInt32 {
        let districtMaskByte = UInt32(mask & 0x00FF)
        let boundsVersionMod100 = UInt32(boundsVersion % 100)
        let narrativeVersionByte = UInt32(narrativeVersion)
        let sliceTierByte = UInt32(worldStreamingSliceTier & 0xFF)
        let epochByte = UInt32(narrativeEpochHint & 0xFF)

        if digestVersionTag == "v2" {
            return (districtMaskByte << 24)
                | (boundsVersionMod100 << 16)
                | (narrativeVersionByte << 8)
                | sliceTierByte
        }

        return (districtMaskByte << 24)
            | (boundsVersionMod100 << 16)
            | (narrativeVersionByte << 8)
            | epochByte
    }

    private func worldStreamingSliceTier(
        for tileID: TianjinWorldTileID,
        backend: CangyunRenderBackend,
        streamSliceTier: UInt8,
        boundsProtocolMismatch: Bool
    ) -> UInt8 {
        let radialDistance = abs(tileID.gridX) + abs(tileID.gridY)
        let nearCoreTile = tileID.gridX >= 18 && tileID.gridX <= 24 && tileID.gridY >= 30 && tileID.gridY <= 36

        let backendCeiling: UInt8
        switch backend {
        case .unreal:
            backendCeiling = 3
        case .metal:
            backendCeiling = 2
        case .fallback:
            backendCeiling = 1
        }

        let basePenalty: UInt8 = radialDistance <= 2 ? 0 : (radialDistance <= 5 ? 1 : 2)
        let distancePenalty: UInt8 = nearCoreTile ? (basePenalty > 0 ? basePenalty - 1 : 0) : basePenalty
        let liftedTier = min(backendCeiling, streamSliceTier.saturatingAdd(1))
        let tier = liftedTier > distancePenalty ? (liftedTier - distancePenalty) : 0

        if boundsProtocolMismatch {
            return min(1, tier)
        }
        return tier
    }

    private func worldLodBudgetHint(
        for tileID: TianjinWorldTileID,
        backend: CangyunRenderBackend,
        boundsProtocolMismatch: Bool
    ) -> UInt8 {
        let radialDistance = abs(tileID.gridX) + abs(tileID.gridY)

        let baseBudget: UInt8
        switch backend {
        case .unreal:
            baseBudget = radialDistance <= 2 ? 6 : (radialDistance <= 5 ? 5 : 4)
        case .metal:
            baseBudget = radialDistance <= 2 ? 5 : (radialDistance <= 5 ? 4 : 3)
        case .fallback:
            baseBudget = radialDistance <= 2 ? 3 : 2
        }

        if boundsProtocolMismatch {
            return max(2, baseBudget - 1)
        }
        return baseBudget
    }

    private func priorityScore(for tile: TianjinWorldTileEnvelope, focus: TianjinWorldTileID) -> Int {
        let distance = abs(tile.id.gridX - focus.gridX) + abs(tile.id.gridY - focus.gridY)
        let featureBoost = Int(tile.geoFeatureWeight)
        let landmarkBoost = tile.hasLandmarkCluster ? 80 : 0
        let landmarkDensityBoost = Int(tile.landmarkDensity) * 2
        let waterBoost = tile.hasWaterGraph ? 24 : 0
        let roadBoost = tile.hasRoadGraph ? 18 : 0

        let boosted = 2000 - featureBoost - landmarkBoost - landmarkDensityBoost - waterBoost - roadBoost
        return max(0, distance * 100 + boosted)
    }
}
