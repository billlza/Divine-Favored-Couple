import Foundation

private extension UInt8 {
    func saturatingAdd(_ value: UInt8) -> UInt8 {
        let (result, overflow) = addingReportingOverflow(value)
        return overflow ? .max : result
    }
}

public struct TianjinRuntimeGeoBounds: Codable, Sendable {
    public let west: Double
    public let south: Double
    public let east: Double
    public let north: Double

    public init(west: Double, south: Double, east: Double, north: Double) {
        self.west = west
        self.south = south
        self.east = east
        self.north = north
    }

    public func contains(latitude: Double, longitude: Double) -> Bool {
        longitude >= west && longitude <= east && latitude >= south && latitude <= north
    }
}

public struct TianjinGeoIndexKey: Hashable, Codable, Sendable {
    public let gridX: Int
    public let gridY: Int
    public let lod: Int

    public init(gridX: Int, gridY: Int, lod: Int) {
        self.gridX = gridX
        self.gridY = gridY
        self.lod = lod
    }
}

public struct TianjinGeoFeatureFlags: OptionSet, Codable, Sendable {
    public let rawValue: Int

    public static let roadGraph = TianjinGeoFeatureFlags(rawValue: 1 << 0)
    public static let waterGraph = TianjinGeoFeatureFlags(rawValue: 1 << 1)
    public static let landmark = TianjinGeoFeatureFlags(rawValue: 1 << 2)

    public init(rawValue: Int) {
        self.rawValue = rawValue
    }
}

public struct TianjinGeoIndexEntry: Codable, Sendable {
    public let key: TianjinGeoIndexKey
    public let layerTag: String
    public let features: TianjinGeoFeatureFlags
    public let featureWeight: UInt8
    public let landmarkDensity: UInt8
    public let districtCode: String
    public let narrativeSeed: UInt16
    public let streamPriorityBias: Int8
    public let roadDensityPerKm2: UInt16
    public let waterCoveragePermille: UInt16
    public let landmarkClusterScore: UInt16
    public let streamChunkTag: String
    public let authorityTag: String
    public let protocolSchemaVersion: UInt8
    public let apiCompatLevel: UInt8

    public init(
        key: TianjinGeoIndexKey,
        layerTag: String,
        features: TianjinGeoFeatureFlags,
        featureWeight: UInt8 = 128,
        landmarkDensity: UInt8 = 0,
        districtCode: String = "TJ-UNK",
        narrativeSeed: UInt16 = 0,
        streamPriorityBias: Int8 = 0,
        roadDensityPerKm2: UInt16 = 300,
        waterCoveragePermille: UInt16 = 120,
        landmarkClusterScore: UInt16 = 100,
        streamChunkTag: String = "tj-default",
        authorityTag: String = "tj-stats-gov-cn",
        protocolSchemaVersion: UInt8 = 2,
        apiCompatLevel: UInt8 = 1
    ) {
        self.key = key
        self.layerTag = layerTag
        self.features = features
        self.featureWeight = featureWeight
        self.landmarkDensity = landmarkDensity
        self.districtCode = districtCode
        self.narrativeSeed = narrativeSeed
        self.streamPriorityBias = streamPriorityBias
        self.roadDensityPerKm2 = roadDensityPerKm2
        self.waterCoveragePermille = waterCoveragePermille
        self.landmarkClusterScore = landmarkClusterScore
        self.streamChunkTag = streamChunkTag
        self.authorityTag = authorityTag
        self.protocolSchemaVersion = protocolSchemaVersion
        self.apiCompatLevel = apiCompatLevel
    }

    public var hasRoadGraph: Bool {
        features.contains(.roadGraph)
    }

    public var hasWaterGraph: Bool {
        features.contains(.waterGraph)
    }

    public var hasLandmarkCluster: Bool {
        features.contains(.landmark)
    }
}

public struct TianjinGeoTileStreamProfile: Codable, Sendable {
    public let streamChunkTag: String
    public let authorityTag: String
    public let protocolSchemaVersion: UInt8
    public let apiCompatLevel: UInt8
    public let geodataRevision: Int
    public let geodataTileMatrixTag: String
    public let geodataBoundsVersion: UInt8
    public let tianjinBoundsCgcs84: TianjinRuntimeGeoBounds
    public let districtMask16: UInt16
    public let streamBucketHint: UInt8
    public let streamSliceTier: UInt8
    public let streamChunkEnvelopeHint: UInt8
    public let streamIngressBudgetHint: UInt8
    public let streamPrefetchWindowHint: UInt8

    public init(
        streamChunkTag: String,
        authorityTag: String,
        protocolSchemaVersion: UInt8,
        apiCompatLevel: UInt8,
        geodataRevision: Int,
        geodataTileMatrixTag: String,
        geodataBoundsVersion: UInt8,
        tianjinBoundsCgcs84: TianjinRuntimeGeoBounds,
        districtMask16: UInt16,
        streamBucketHint: UInt8,
        streamSliceTier: UInt8,
        streamChunkEnvelopeHint: UInt8,
        streamIngressBudgetHint: UInt8,
        streamPrefetchWindowHint: UInt8
    ) {
        self.streamChunkTag = streamChunkTag
        self.authorityTag = authorityTag
        self.protocolSchemaVersion = protocolSchemaVersion
        self.apiCompatLevel = apiCompatLevel
        self.geodataRevision = geodataRevision
        self.geodataTileMatrixTag = geodataTileMatrixTag
        self.geodataBoundsVersion = geodataBoundsVersion
        self.tianjinBoundsCgcs84 = tianjinBoundsCgcs84
        self.districtMask16 = districtMask16
        self.streamBucketHint = streamBucketHint
        self.streamSliceTier = streamSliceTier
        self.streamChunkEnvelopeHint = streamChunkEnvelopeHint
        self.streamIngressBudgetHint = streamIngressBudgetHint
        self.streamPrefetchWindowHint = streamPrefetchWindowHint
    }
}

public struct TianjinGeoBoundsProfile: Sendable {
    public let version: UInt8
    public let bounds: TianjinRuntimeGeoBounds

    public init(version: UInt8, bounds: TianjinRuntimeGeoBounds) {
        self.version = version
        self.bounds = bounds
    }
}

public struct TianjinGeoDistrictMask {
    public static let cityCore: UInt16 = 0b0000000000111111
    public static let binhai: UInt16 = 0b0000011111000000
    public static let outerRing: UInt16 = 0b1111100000000000
    public static let fullCoverage: UInt16 = 0b1111111111111111
}

public struct TianjinGeoStreamCallsiteEnvelope: Codable, Sendable {
    public let streamChunkTag: String
    public let storyStateDigestHex: String
    public let geoShardID: UInt16
    public let geoCellCode: UInt16
    public let geoCellCodeTag: String
    public let geoShardTag: String
    public let geoRingBandTag: String
    public let geoHydroCellTag: String
    public let geoTianjinLodBandTag: String
    public let geoStreamingGridTag: String
    public let geoCellAnchorTag: String
    public let districtMaskNormalized16: UInt16
    public let districtMaskHighByte: UInt8
    public let districtMaskLowByte: UInt8
    public let streamSliceTier: UInt8
    public let streamIngressBudgetHint: UInt8
    public let streamPrefetchWindowHint: UInt8
    public let geodataBoundsVersion: UInt8
    public let protocolSchemaVersion: UInt8
    public let renderBridgeVersion: UInt8
    public let streamContractRevision: UInt8
    public let digestVersionTag: String
    public let tianjinAuthorityEvidenceTag: String
    public let tianjinGeoAnchorTag: String
    public let tianjinWorldSliceGridTag: String
    public let tianjinWorldPartitionTag: String
    public let tianjinHydroNarrativeBandTag: String
    public let tianjinDockLogisticsTierTag: String
    public let tianjinWorldClockBandTag: String
    public let tianjinCanalMobilityIndexTag: String
    public let tianjinDistrictNarrativePhaseTag: String

    public init(
        streamChunkTag: String,
        storyStateDigestHex: String,
        geoShardID: UInt16,
        geoCellCode: UInt16,
        geoCellCodeTag: String,
        geoShardTag: String,
        geoRingBandTag: String,
        geoHydroCellTag: String,
        geoTianjinLodBandTag: String,
        geoStreamingGridTag: String,
        geoCellAnchorTag: String,
        districtMaskNormalized16: UInt16,
        districtMaskHighByte: UInt8,
        districtMaskLowByte: UInt8,
        streamSliceTier: UInt8,
        streamIngressBudgetHint: UInt8,
        streamPrefetchWindowHint: UInt8,
        geodataBoundsVersion: UInt8,
        protocolSchemaVersion: UInt8,
        renderBridgeVersion: UInt8,
        streamContractRevision: UInt8,
        digestVersionTag: String,
        tianjinAuthorityEvidenceTag: String,
        tianjinGeoAnchorTag: String,
        tianjinWorldSliceGridTag: String,
        tianjinWorldPartitionTag: String,
        tianjinHydroNarrativeBandTag: String,
        tianjinDockLogisticsTierTag: String,
        tianjinWorldClockBandTag: String,
        tianjinCanalMobilityIndexTag: String,
        tianjinDistrictNarrativePhaseTag: String
    ) {
        self.streamChunkTag = streamChunkTag
        self.storyStateDigestHex = storyStateDigestHex
        self.geoShardID = geoShardID
        self.geoCellCode = geoCellCode
        self.geoCellCodeTag = geoCellCodeTag
        self.geoShardTag = geoShardTag
        self.geoRingBandTag = geoRingBandTag
        self.geoHydroCellTag = geoHydroCellTag
        self.geoTianjinLodBandTag = geoTianjinLodBandTag
        self.geoStreamingGridTag = geoStreamingGridTag
        self.geoCellAnchorTag = geoCellAnchorTag
        self.districtMaskNormalized16 = districtMaskNormalized16
        self.districtMaskHighByte = districtMaskHighByte
        self.districtMaskLowByte = districtMaskLowByte
        self.streamSliceTier = streamSliceTier
        self.streamIngressBudgetHint = streamIngressBudgetHint
        self.streamPrefetchWindowHint = streamPrefetchWindowHint
        self.geodataBoundsVersion = geodataBoundsVersion
        self.protocolSchemaVersion = protocolSchemaVersion
        self.renderBridgeVersion = renderBridgeVersion
        self.streamContractRevision = streamContractRevision
        self.digestVersionTag = digestVersionTag
        self.tianjinAuthorityEvidenceTag = tianjinAuthorityEvidenceTag
        self.tianjinGeoAnchorTag = tianjinGeoAnchorTag
        self.tianjinWorldSliceGridTag = tianjinWorldSliceGridTag
        self.tianjinWorldPartitionTag = tianjinWorldPartitionTag
        self.tianjinHydroNarrativeBandTag = tianjinHydroNarrativeBandTag
        self.tianjinDockLogisticsTierTag = tianjinDockLogisticsTierTag
        self.tianjinWorldClockBandTag = tianjinWorldClockBandTag
        self.tianjinCanalMobilityIndexTag = tianjinCanalMobilityIndexTag
        self.tianjinDistrictNarrativePhaseTag = tianjinDistrictNarrativePhaseTag
    }
}

public struct TianjinGeoStreamingUpgradeProfile: Codable, Sendable {
    public let streamSchemaTag: String
    public let streamSchemaVersion: UInt8
    public let geodataBoundsVersion: UInt8
    public let renderBridgeTag: String
    public let districtMask16: UInt16
    public let matrixTag: String
    public let worldPartitionCellMeters: UInt16
    public let streamIngressBudgetHint: UInt8
    public let streamPrefetchWindowHint: UInt8
    public let worldStateShardID: UInt8
    public let worldChronoBandHint: UInt8
    public let streamRingTierHint: UInt8
    public let narrativeStreamStateVersion: UInt8
    public let worldDataAuthorityTag: String
    public let tianjinGeoDatasetEpoch: UInt16
    public let worldPartitionStreamingWeight: UInt8
    public let crossBackendRenderBridgeVersion: UInt8
    public let streamContractRevision: UInt8
    public let worldPartitionHLODHint: UInt8
    public let storyStateDigestSeed: UInt32
    public let streamProtocolFloor: UInt8
    public let streamFallbackMode: String
    public let tianjinGeoCellRevision: UInt16
    public let tianjinGeoCellID: String
    public let worldStreamLaneTag: String
    public let worldStreamLanePriority: UInt8

    public init(
        streamSchemaTag: String,
        streamSchemaVersion: UInt8,
        geodataBoundsVersion: UInt8,
        renderBridgeTag: String,
        districtMask16: UInt16,
        matrixTag: String,
        worldPartitionCellMeters: UInt16,
        streamIngressBudgetHint: UInt8,
        streamPrefetchWindowHint: UInt8,
        worldStateShardID: UInt8,
        worldChronoBandHint: UInt8,
        streamRingTierHint: UInt8,
        narrativeStreamStateVersion: UInt8,
        worldDataAuthorityTag: String,
        tianjinGeoDatasetEpoch: UInt16,
        worldPartitionStreamingWeight: UInt8,
        crossBackendRenderBridgeVersion: UInt8,
        streamContractRevision: UInt8,
        worldPartitionHLODHint: UInt8,
        storyStateDigestSeed: UInt32,
        streamProtocolFloor: UInt8,
        streamFallbackMode: String,
        tianjinGeoCellRevision: UInt16,
        tianjinGeoCellID: String,
        worldStreamLaneTag: String,
        worldStreamLanePriority: UInt8
    ) {
        self.streamSchemaTag = streamSchemaTag
        self.streamSchemaVersion = streamSchemaVersion
        self.geodataBoundsVersion = geodataBoundsVersion
        self.renderBridgeTag = renderBridgeTag
        self.districtMask16 = districtMask16
        self.matrixTag = matrixTag
        self.worldPartitionCellMeters = worldPartitionCellMeters
        self.streamIngressBudgetHint = streamIngressBudgetHint
        self.streamPrefetchWindowHint = streamPrefetchWindowHint
        self.worldStateShardID = worldStateShardID
        self.worldChronoBandHint = worldChronoBandHint
        self.streamRingTierHint = streamRingTierHint
        self.narrativeStreamStateVersion = narrativeStreamStateVersion
        self.worldDataAuthorityTag = worldDataAuthorityTag
        self.tianjinGeoDatasetEpoch = tianjinGeoDatasetEpoch
        self.worldPartitionStreamingWeight = worldPartitionStreamingWeight
        self.crossBackendRenderBridgeVersion = crossBackendRenderBridgeVersion
        self.streamContractRevision = streamContractRevision
        self.worldPartitionHLODHint = worldPartitionHLODHint
        self.storyStateDigestSeed = storyStateDigestSeed
        self.streamProtocolFloor = streamProtocolFloor
        self.streamFallbackMode = streamFallbackMode
        self.tianjinGeoCellRevision = tianjinGeoCellRevision
        self.tianjinGeoCellID = tianjinGeoCellID
        self.worldStreamLaneTag = worldStreamLaneTag
        self.worldStreamLanePriority = worldStreamLanePriority
    }
}


public struct TianjinGeoSampledMetrics: Codable, Sendable {
    public let roadDensityPerKm2: UInt16
    public let waterCoveragePermille: UInt16
    public let landmarkClusterScore: UInt16

    public init(roadDensityPerKm2: UInt16, waterCoveragePermille: UInt16, landmarkClusterScore: UInt16) {
        self.roadDensityPerKm2 = roadDensityPerKm2
        self.waterCoveragePermille = waterCoveragePermille
        self.landmarkClusterScore = landmarkClusterScore
    }
}

public struct TianjinGeoIndex: Sendable {
    public static func boundsProfile(for schemaVersion: UInt8) -> TianjinGeoBoundsProfile {
        if schemaVersion >= 3 {
            return TianjinGeoBoundsProfile(
                version: 3,
                bounds: TianjinRuntimeGeoBounds(
                    west: 116.702,
                    south: 38.545,
                    east: 118.090,
                    north: 40.270
                )
            )
        }

        if schemaVersion >= 2 {
            return TianjinGeoBoundsProfile(
                version: 2,
                bounds: TianjinRuntimeGeoBounds(
                    west: 116.710,
                    south: 38.555,
                    east: 118.067,
                    north: 40.255
                )
            )
        }

        return TianjinGeoBoundsProfile(
            version: 1,
            bounds: TianjinRuntimeGeoBounds(
                west: 116.800,
                south: 38.620,
                east: 117.950,
                north: 40.100
            )
        )
    }
    private let entries: [TianjinGeoIndexKey: TianjinGeoIndexEntry]

    public init(entries: [TianjinGeoIndexEntry]) {
        self.entries = Dictionary(uniqueKeysWithValues: entries.map { ($0.key, $0) })
    }

    public init(seedLod lod: Int = 0) {
        var seeded: [TianjinGeoIndexEntry] = []
        seeded.reserveCapacity(16)

        let cityCore = TianjinGeoFeatureFlags([.roadGraph, .waterGraph, .landmark])
        let periUrban = TianjinGeoFeatureFlags([.roadGraph, .waterGraph])
        let portBinhai = TianjinGeoFeatureFlags([.roadGraph, .waterGraph, .landmark])

        for y in 0..<4 {
            for x in 0..<4 {
                let key = TianjinGeoIndexKey(gridX: x, gridY: y, lod: lod)
                let layer: String
                let flags: TianjinGeoFeatureFlags

                if y <= 1 && x <= 1 {
                    layer = "city-core"
                    flags = cityCore
                } else if x >= 3 || y == 0 {
                    layer = "binhai-marsh"
                    flags = portBinhai
                } else {
                    layer = "outer-district"
                    flags = periUrban
                }

                let weight: UInt8
                let density: UInt8
                let districtCode: String
                switch layer {
                case "city-core":
                    weight = 240
                    density = 220
                    districtCode = "TJ-HX"
                case "binhai-marsh":
                    weight = 200
                    density = 140
                    districtCode = "TJ-BH"
                default:
                    weight = 144
                    density = 72
                    districtCode = "TJ-WQ"
                }

                let seedBase = UInt16((y * 4) + x)
                let narrativeSeed: UInt16
                let priorityBias: Int8
                let roadDensity: UInt16
                let waterCoverage: UInt16
                let clusterScore: UInt16
                let streamChunkTag: String
                let authorityTag: String
                let schemaVersion: UInt8
                let compatLevel: UInt8
                switch districtCode {
                case "TJ-HX":
                    narrativeSeed = 300 + seedBase
                    priorityBias = 24
                    roadDensity = 1280
                    waterCoverage = 210
                    clusterScore = 870
                    streamChunkTag = "tj-core-hx"
                    authorityTag = "tj-stats-gov-cn"
                    schemaVersion = 3
                    compatLevel = 1
                case "TJ-BH":
                    narrativeSeed = 700 + seedBase
                    priorityBias = 12
                    roadDensity = 860
                    waterCoverage = 420
                    clusterScore = 620
                    streamChunkTag = "tj-binhai-bh"
                    authorityTag = "tj-stats-gov-cn"
                    schemaVersion = 3
                    compatLevel = 1
                default:
                    narrativeSeed = 1100 + seedBase
                    priorityBias = -4
                    roadDensity = 540
                    waterCoverage = 160
                    clusterScore = 320
                    streamChunkTag = "tj-outer-wq"
                    authorityTag = "geofabrik-china"
                    schemaVersion = 1
                    compatLevel = 0
                }

                seeded.append(
                    TianjinGeoIndexEntry(
                        key: key,
                        layerTag: layer,
                        features: flags,
                        featureWeight: weight,
                        landmarkDensity: density,
                        districtCode: districtCode,
                        narrativeSeed: narrativeSeed,
                        streamPriorityBias: priorityBias,
                        roadDensityPerKm2: roadDensity,
                        waterCoveragePermille: waterCoverage,
                        landmarkClusterScore: clusterScore,
                        streamChunkTag: streamChunkTag,
                        authorityTag: authorityTag,
                        protocolSchemaVersion: schemaVersion,
                        apiCompatLevel: compatLevel
                    )
                )
            }
        }

        self.init(entries: seeded)
    }

    public func lookup(tileID: TianjinWorldTileID) -> TianjinGeoIndexEntry? {
        let key = TianjinGeoIndexKey(gridX: tileID.gridX, gridY: tileID.gridY, lod: tileID.lod)
        return entries[key]
    }

    public func streamProfile(for tileID: TianjinWorldTileID) -> TianjinGeoTileStreamProfile {
        if let entry = lookup(tileID: tileID) {
            let geodataRevision = entry.protocolSchemaVersion >= 3 ? 20260214 : 20251001
            let geodataTileMatrixTag = entry.protocolSchemaVersion >= 3 ? "cgcs2000-z11" : "cgcs2000-z8"
            let districtMask16: UInt16
            switch entry.districtCode {
            case "TJ-HX":
                districtMask16 = TianjinGeoDistrictMask.cityCore
            case "TJ-BH":
                districtMask16 = TianjinGeoDistrictMask.binhai
            default:
                districtMask16 = TianjinGeoDistrictMask.outerRing
            }

            let streamBucketHint: UInt8
            let streamSliceTier: UInt8
            let streamChunkEnvelopeHint: UInt8
            let streamIngressBudgetHint: UInt8
            let streamPrefetchWindowHint: UInt8
            switch entry.districtCode {
            case "TJ-HX":
                streamBucketHint = 3
                streamSliceTier = 3
                streamChunkEnvelopeHint = 6
                streamIngressBudgetHint = 7
                streamPrefetchWindowHint = 8
            case "TJ-BH":
                streamBucketHint = 2
                streamSliceTier = 2
                streamChunkEnvelopeHint = 5
                streamIngressBudgetHint = 6
                streamPrefetchWindowHint = 6
            default:
                streamBucketHint = 1
                streamSliceTier = 1
                streamChunkEnvelopeHint = 4
                streamIngressBudgetHint = 4
                streamPrefetchWindowHint = 4
            }

            let boundsProfile = Self.boundsProfile(for: entry.protocolSchemaVersion)

            return TianjinGeoTileStreamProfile(
                streamChunkTag: entry.streamChunkTag,
                authorityTag: entry.authorityTag,
                protocolSchemaVersion: entry.protocolSchemaVersion,
                apiCompatLevel: entry.apiCompatLevel,
                geodataRevision: geodataRevision,
                geodataTileMatrixTag: geodataTileMatrixTag,
                geodataBoundsVersion: boundsProfile.version,
                tianjinBoundsCgcs84: boundsProfile.bounds,
                districtMask16: districtMask16,
                streamBucketHint: streamBucketHint,
                streamSliceTier: streamSliceTier,
                streamChunkEnvelopeHint: streamChunkEnvelopeHint,
                streamIngressBudgetHint: streamIngressBudgetHint,
                streamPrefetchWindowHint: streamPrefetchWindowHint
            )
        }

        let ringDistance = abs(tileID.gridX - 1) + abs(tileID.gridY - 1)
        let fallbackSchemaVersion: UInt8
        switch ringDistance {
        case 0...1:
            fallbackSchemaVersion = 3
        case 2...3:
            fallbackSchemaVersion = 2
        default:
            fallbackSchemaVersion = 1
        }
        let fallbackCompatLevel: UInt8 = fallbackSchemaVersion >= 3 ? 1 : 0
        let fallbackAuthority = fallbackSchemaVersion >= 2 ? "tj-stats-gov-cn" : "geofabrik-china"
        let fallbackChunkTag: String
        let fallbackDistrictMask: UInt16
        let fallbackStreamBucketHint: UInt8
        let fallbackStreamSliceTier: UInt8
        let fallbackStreamChunkEnvelopeHint: UInt8
        let fallbackStreamIngressBudgetHint: UInt8
        let fallbackStreamPrefetchWindowHint: UInt8
        switch fallbackSchemaVersion {
        case 3:
            fallbackChunkTag = "tj-adaptive-ring-v3"
            fallbackDistrictMask = TianjinGeoDistrictMask.cityCore | TianjinGeoDistrictMask.binhai
            fallbackStreamBucketHint = 2
            fallbackStreamSliceTier = 2
            fallbackStreamChunkEnvelopeHint = 5
            fallbackStreamIngressBudgetHint = 6
            fallbackStreamPrefetchWindowHint = 6
        case 2:
            fallbackChunkTag = "tj-transition-ring-v2"
            fallbackDistrictMask = TianjinGeoDistrictMask.binhai | TianjinGeoDistrictMask.outerRing
            fallbackStreamBucketHint = 2
            fallbackStreamSliceTier = 1
            fallbackStreamChunkEnvelopeHint = 4
            fallbackStreamIngressBudgetHint = 5
            fallbackStreamPrefetchWindowHint = 5
        default:
            fallbackChunkTag = "tj-fallback-ring-v1"
            fallbackDistrictMask = TianjinGeoDistrictMask.fullCoverage
            fallbackStreamBucketHint = 1
            fallbackStreamSliceTier = 0
            fallbackStreamChunkEnvelopeHint = 3
            fallbackStreamIngressBudgetHint = 3
            fallbackStreamPrefetchWindowHint = 3
        }

        let boundsProfile = Self.boundsProfile(for: fallbackSchemaVersion)

        return TianjinGeoTileStreamProfile(
            streamChunkTag: fallbackChunkTag,
            authorityTag: fallbackAuthority,
            protocolSchemaVersion: fallbackSchemaVersion,
            apiCompatLevel: fallbackCompatLevel,
            geodataRevision: fallbackSchemaVersion >= 3 ? 20260214 : (fallbackSchemaVersion == 2 ? 20251201 : 20251001),
            geodataTileMatrixTag: fallbackSchemaVersion >= 3 ? "cgcs2000-z11" : (fallbackSchemaVersion == 2 ? "cgcs2000-z9" : "cgcs2000-z8"),
            geodataBoundsVersion: boundsProfile.version,
            tianjinBoundsCgcs84: boundsProfile.bounds,
            districtMask16: fallbackDistrictMask,
            streamBucketHint: fallbackStreamBucketHint,
            streamSliceTier: fallbackStreamSliceTier,
            streamChunkEnvelopeHint: fallbackStreamChunkEnvelopeHint,
            streamIngressBudgetHint: fallbackStreamIngressBudgetHint,
            streamPrefetchWindowHint: fallbackStreamPrefetchWindowHint
        )
    }

    public func streamingUpgradeProfile(for tileID: TianjinWorldTileID) -> TianjinGeoStreamingUpgradeProfile {
        let streamProfile = streamProfile(for: tileID)
        let coreAndBinhaiMask = TianjinGeoDistrictMask.cityCore | TianjinGeoDistrictMask.binhai
        let normalizedMask: UInt16 = streamProfile.geodataBoundsVersion >= 3
            ? (streamProfile.districtMask16 & coreAndBinhaiMask)
            : streamProfile.districtMask16

        let bridgeTag: String
        switch streamProfile.protocolSchemaVersion {
        case 3...:
            bridgeTag = "metal4-ue57-ready"
        case 2:
            bridgeTag = "metal3-compatible"
        default:
            bridgeTag = "fallback-compatible"
        }

        let partitionCellMeters: UInt16
        switch streamProfile.streamSliceTier {
        case 3...:
            partitionCellMeters = 384
        case 2:
            partitionCellMeters = 512
        case 1:
            partitionCellMeters = 768
        default:
            partitionCellMeters = 1024
        }

        let ingressBudgetHint = min(UInt8(9), streamProfile.streamIngressBudgetHint.saturatingAdd(1))
        let prefetchWindowHint = min(UInt8(10), streamProfile.streamPrefetchWindowHint.saturatingAdd(1))
        let effectiveMask = normalizedMask == 0 ? TianjinGeoDistrictMask.fullCoverage : normalizedMask
        let worldStateShardID = UInt8(effectiveMask.nonzeroBitCount % 13)
        let activeDistricts = UInt8(effectiveMask.nonzeroBitCount)
        let versionLift: UInt8 = streamProfile.geodataBoundsVersion >= 4 ? 1 : 0
        let laneBand = min(UInt8(3), max(worldStateShardID % 4, activeDistricts / 3))
        let worldChronoBandHint = min(UInt8(4), max(laneBand.saturatingAdd(versionLift), prefetchWindowHint / 3))
        let streamRingTierHint: UInt8
        switch streamProfile.geodataBoundsVersion {
        case 4...:
            streamRingTierHint = min(UInt8(4), max(UInt8(2), worldChronoBandHint))
        case 3:
            streamRingTierHint = min(UInt8(3), max(UInt8(1), worldChronoBandHint))
        case 2:
            streamRingTierHint = 1
        default:
            streamRingTierHint = 0
        }

        let narrativeStreamStateVersion: UInt8 = streamProfile.geodataBoundsVersion >= 4 ? 3 : 2
        let datasetEpoch: UInt16
        switch streamProfile.geodataBoundsVersion {
        case 4...:
            datasetEpoch = 2026
        case 3:
            datasetEpoch = 2025
        default:
            datasetEpoch = 2024
        }

        let worldPartitionStreamingWeight: UInt8
        switch streamProfile.geodataBoundsVersion {
        case 4...:
            worldPartitionStreamingWeight = min(UInt8(15), UInt8(effectiveMask.nonzeroBitCount).saturatingAdd(5))
        case 3:
            worldPartitionStreamingWeight = min(UInt8(12), UInt8(effectiveMask.nonzeroBitCount).saturatingAdd(3))
        default:
            worldPartitionStreamingWeight = min(UInt8(9), UInt8(effectiveMask.nonzeroBitCount).saturatingAdd(1))
        }

        let crossBackendRenderBridgeVersion: UInt8 = streamProfile.protocolSchemaVersion >= 3 ? 2 : 1
        let streamContractRevision: UInt8 = streamProfile.geodataBoundsVersion >= 4 ? 6 : 5
        let streamProtocolFloor: UInt8
        let streamFallbackMode: String
        switch streamProfile.geodataBoundsVersion {
        case 4...:
            streamProtocolFloor = 3
            streamFallbackMode = "degrade-slice-only"
        case 3:
            streamProtocolFloor = 2
            streamFallbackMode = "degrade-budget-then-schema"
        default:
            streamProtocolFloor = 1
            streamFallbackMode = "schema-fallback"
        }
        let worldPartitionHLODHint: UInt8
        switch streamProfile.geodataBoundsVersion {
        case 4...:
            worldPartitionHLODHint = min(UInt8(6), UInt8(effectiveMask.nonzeroBitCount / 2).saturatingAdd(2))
        case 3:
            worldPartitionHLODHint = min(UInt8(5), UInt8(effectiveMask.nonzeroBitCount / 3).saturatingAdd(1))
        default:
            worldPartitionHLODHint = min(UInt8(3), UInt8(effectiveMask.nonzeroBitCount / 4).saturatingAdd(1))
        }

        let storyStateDigestSeed = buildStoryStateDigestSeed(
            districtMask16: effectiveMask,
            geodataBoundsVersion: streamProfile.geodataBoundsVersion,
            narrativeVersion: narrativeStreamStateVersion,
            streamSliceTier: streamProfile.streamSliceTier,
            datasetEpoch: datasetEpoch
        )
        let laneTag = buildWorldStreamLaneTag(
            districtMask16: effectiveMask,
            geodataBoundsVersion: streamProfile.geodataBoundsVersion,
            streamRingTierHint: streamRingTierHint,
            matrixTag: streamProfile.geodataTileMatrixTag
        )
        let lanePriority = buildWorldStreamLanePriority(
            districtMask16: effectiveMask,
            geodataBoundsVersion: streamProfile.geodataBoundsVersion,
            streamSliceTier: streamProfile.streamSliceTier,
            streamRingTierHint: streamRingTierHint
        )
        let cellRevision = buildCellRevision(
            districtMask16: effectiveMask,
            geodataBoundsVersion: streamProfile.geodataBoundsVersion,
            worldPartitionCellMeters: partitionCellMeters,
            streamRingTierHint: streamRingTierHint
        )
        let cellID = buildCellID(
            tileID: tileID,
            geodataBoundsVersion: streamProfile.geodataBoundsVersion,
            matrixTag: streamProfile.geodataTileMatrixTag,
            districtMask16: effectiveMask
        )

        return TianjinGeoStreamingUpgradeProfile(
            streamSchemaTag: streamProfile.streamChunkTag,
            streamSchemaVersion: streamProfile.protocolSchemaVersion,
            geodataBoundsVersion: streamProfile.geodataBoundsVersion,
            renderBridgeTag: bridgeTag,
            districtMask16: effectiveMask,
            matrixTag: streamProfile.geodataTileMatrixTag,
            worldPartitionCellMeters: partitionCellMeters,
            streamIngressBudgetHint: ingressBudgetHint,
            streamPrefetchWindowHint: prefetchWindowHint,
            worldStateShardID: worldStateShardID,
            worldChronoBandHint: worldChronoBandHint,
            streamRingTierHint: streamRingTierHint,
            narrativeStreamStateVersion: narrativeStreamStateVersion,
            worldDataAuthorityTag: streamProfile.authorityTag,
            tianjinGeoDatasetEpoch: datasetEpoch,
            worldPartitionStreamingWeight: worldPartitionStreamingWeight,
            crossBackendRenderBridgeVersion: crossBackendRenderBridgeVersion,
            streamContractRevision: streamContractRevision,
            worldPartitionHLODHint: worldPartitionHLODHint,
            storyStateDigestSeed: storyStateDigestSeed,
            streamProtocolFloor: streamProtocolFloor,
            streamFallbackMode: streamFallbackMode,
            tianjinGeoCellRevision: cellRevision,
            tianjinGeoCellID: cellID,
            worldStreamLaneTag: laneTag,
            worldStreamLanePriority: lanePriority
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

    private func buildStoryStateDigestSeed(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        narrativeVersion: UInt8,
        streamSliceTier: UInt8,
        datasetEpoch: UInt16
    ) -> UInt32 {
        let districtField = UInt32(districtMask16) << 16
        let boundsField = UInt32(geodataBoundsVersion % 100) << 8
        let narrativeField = UInt32(narrativeVersion & 0x0F) << 4
        let streamField = UInt32(streamSliceTier & 0x0F)
        let epochField = UInt32(datasetEpoch & 0x00FF) << 24
        return districtField | boundsField | narrativeField | streamField | epochField
    }

    private func buildCellRevision(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        worldPartitionCellMeters: UInt16,
        streamRingTierHint: UInt8
    ) -> UInt16 {
        let districtNibble = UInt16(districtMask16.nonzeroBitCount & 0x0F)
        let boundsNibble = UInt16(geodataBoundsVersion & 0x0F)
        let cellNibble = UInt16((worldPartitionCellMeters / 128) & 0x0F)
        let ringNibble = UInt16(streamRingTierHint & 0x0F)
        return (boundsNibble << 12) | (districtNibble << 8) | (cellNibble << 4) | ringNibble
    }

    private func buildCellID(
        tileID: TianjinWorldTileID,
        geodataBoundsVersion: UInt8,
        matrixTag: String,
        districtMask16: UInt16
    ) -> String {
        let matrixHash = matrixTag.unicodeScalars.reduce(UInt16(0)) { partial, scalar in
            let value = UInt16(scalar.value & 0xFF)
            return partial &* 31 &+ value
        }
        let districtByte = Int(districtMask16 & 0x00FF)
        return String(
            format: "tj-c%02d-%02d-%02d-l%d-m%04x-d%02x",
            Int(geodataBoundsVersion),
            tileID.gridX,
            tileID.gridY,
            tileID.lod,
            Int(matrixHash),
            districtByte
        )
    }

    private func buildWorldStreamLaneTag(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        streamRingTierHint: UInt8,
        matrixTag: String
    ) -> String {
        let activeDistricts = UInt8(districtMask16.nonzeroBitCount)
        let laneTier = min(UInt8(3), max(streamRingTierHint, activeDistricts / 4))
        let matrixBand = matrixTag.contains("z11") ? "z11" : (matrixTag.contains("z9") ? "z9" : "z8")
        return "tj-lane-v\(geodataBoundsVersion)-\(matrixBand)-t\(laneTier)"
    }

    private func buildWorldStreamLanePriority(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        streamSliceTier: UInt8,
        streamRingTierHint: UInt8
    ) -> UInt8 {
        let districtWeight = UInt8(min(7, districtMask16.nonzeroBitCount / 2))
        let versionLift: UInt8 = geodataBoundsVersion >= 4 ? 2 : (geodataBoundsVersion >= 3 ? 1 : 0)
        let tierBase = max(streamSliceTier, streamRingTierHint)
        return min(UInt8(9), districtWeight.saturatingAdd(tierBase).saturatingAdd(versionLift))
    }

    public func buildStreamCallsiteEnvelope(for tileID: TianjinWorldTileID) -> TianjinGeoStreamCallsiteEnvelope {
        let streamProfile = streamProfile(for: tileID)
        let upgradeProfile = streamingUpgradeProfile(for: tileID)
        let normalizedMask = normalizedDistrictMask16(
            upgradeProfile.districtMask16,
            geodataBoundsVersion: upgradeProfile.geodataBoundsVersion
        )
        let digest = buildStoryStateDigestSeed(
            districtMask16: normalizedMask,
            geodataBoundsVersion: upgradeProfile.geodataBoundsVersion,
            narrativeVersion: upgradeProfile.narrativeStreamStateVersion,
            streamSliceTier: streamProfile.streamSliceTier,
            datasetEpoch: upgradeProfile.tianjinGeoDatasetEpoch
        )

        return TianjinGeoStreamCallsiteEnvelope(
            streamChunkTag: streamProfile.streamChunkTag,
            storyStateDigestHex: String(format: "%08x", digest),
            geoShardID: geoShardID(for: tileID, districtMask16: normalizedMask, geodataBoundsVersion: streamProfile.geodataBoundsVersion),
            geoCellCode: geoCellCode(for: tileID, districtMask16: normalizedMask, geodataBoundsVersion: streamProfile.geodataBoundsVersion, geodataTileMatrixTag: streamProfile.geodataTileMatrixTag),
            geoCellCodeTag: geoCellCodeTag(for: tileID, districtMask16: normalizedMask, geodataBoundsVersion: streamProfile.geodataBoundsVersion, geodataTileMatrixTag: streamProfile.geodataTileMatrixTag),
            geoShardTag: geoShardTag(for: tileID, districtMask16: normalizedMask, geodataBoundsVersion: streamProfile.geodataBoundsVersion),
            geoRingBandTag: geoRingBandTag(for: tileID, districtMask16: normalizedMask, geodataBoundsVersion: streamProfile.geodataBoundsVersion),
            geoHydroCellTag: geoHydroCellTag(for: tileID, districtMask16: normalizedMask, geodataBoundsVersion: streamProfile.geodataBoundsVersion, streamSliceTier: streamProfile.streamSliceTier),
            geoTianjinLodBandTag: geoTianjinLodBandTag(for: tileID, districtMask16: normalizedMask, geodataBoundsVersion: streamProfile.geodataBoundsVersion, streamSliceTier: streamProfile.streamSliceTier),
            geoStreamingGridTag: geoStreamingGridTag(for: tileID, districtMask16: normalizedMask, geodataBoundsVersion: streamProfile.geodataBoundsVersion, geodataTileMatrixTag: streamProfile.geodataTileMatrixTag),
            geoCellAnchorTag: geoCellAnchorTag(for: tileID, geodataBoundsVersion: streamProfile.geodataBoundsVersion, geodataTileMatrixTag: streamProfile.geodataTileMatrixTag, districtMask16: normalizedMask),
            districtMaskNormalized16: normalizedMask,
            districtMaskHighByte: UInt8((normalizedMask >> 8) & 0x00FF),
            districtMaskLowByte: UInt8(normalizedMask & 0x00FF),
            streamSliceTier: streamProfile.streamSliceTier,
            streamIngressBudgetHint: streamProfile.streamIngressBudgetHint,
            streamPrefetchWindowHint: streamProfile.streamPrefetchWindowHint,
            geodataBoundsVersion: streamProfile.geodataBoundsVersion,
            protocolSchemaVersion: streamProfile.protocolSchemaVersion,
            renderBridgeVersion: upgradeProfile.crossBackendRenderBridgeVersion,
            streamContractRevision: upgradeProfile.streamContractRevision,
            digestVersionTag: upgradeProfile.streamContractRevision >= 6 ? "v2" : "v1",
            tianjinAuthorityEvidenceTag: authorityEvidenceTag(
                authorityTag: streamProfile.authorityTag,
                geodataBoundsVersion: streamProfile.geodataBoundsVersion
            ),
            tianjinGeoAnchorTag: tianjinGeoAnchorTag(
                districtMask16: normalizedMask,
                geodataBoundsVersion: streamProfile.geodataBoundsVersion,
                geodataTileMatrixTag: streamProfile.geodataTileMatrixTag
            ),
            tianjinWorldSliceGridTag: tianjinWorldSliceGridTag(
                districtMask16: normalizedMask,
                geodataBoundsVersion: streamProfile.geodataBoundsVersion,
                geodataTileMatrixTag: streamProfile.geodataTileMatrixTag,
                streamSliceTier: streamProfile.streamSliceTier
            ),
            tianjinWorldPartitionTag: tianjinWorldPartitionTag(
                districtMask16: normalizedMask,
                geodataBoundsVersion: streamProfile.geodataBoundsVersion,
                streamSliceTier: streamProfile.streamSliceTier,
                worldPartitionCellMeters: upgradeProfile.worldPartitionCellMeters
            ),
            tianjinHydroNarrativeBandTag: tianjinHydroNarrativeBandTag(
                districtMask16: normalizedMask,
                geodataBoundsVersion: streamProfile.geodataBoundsVersion,
                waterCoveragePermilleHint: sampledMetrics(for: tileID).waterCoveragePermille,
                narrativeStreamStateVersion: upgradeProfile.narrativeStreamStateVersion
            ),
            tianjinDockLogisticsTierTag: tianjinDockLogisticsTierTag(
                districtMask16: normalizedMask,
                geodataBoundsVersion: streamProfile.geodataBoundsVersion,
                streamSliceTier: streamProfile.streamSliceTier,
                waterCoveragePermilleHint: sampledMetrics(for: tileID).waterCoveragePermille,
                authorityTag: streamProfile.authorityTag
            ),
            tianjinWorldClockBandTag: tianjinWorldClockBandTag(
                districtMask16: normalizedMask,
                geodataBoundsVersion: streamProfile.geodataBoundsVersion,
                streamSliceTier: streamProfile.streamSliceTier,
                waterCoveragePermilleHint: sampledMetrics(for: tileID).waterCoveragePermille
            ),
            tianjinCanalMobilityIndexTag: tianjinCanalMobilityIndexTag(
                districtMask16: normalizedMask,
                geodataBoundsVersion: streamProfile.geodataBoundsVersion,
                roadDensityPerKm2Hint: sampledMetrics(for: tileID).roadDensityPerKm2,
                waterCoveragePermilleHint: sampledMetrics(for: tileID).waterCoveragePermille,
                streamSliceTier: streamProfile.streamSliceTier,
                authorityTag: streamProfile.authorityTag
            ),
            tianjinDistrictNarrativePhaseTag: tianjinDistrictNarrativePhaseTag(
                districtMask16: normalizedMask,
                geodataBoundsVersion: streamProfile.geodataBoundsVersion,
                worldClockBandTag: tianjinWorldClockBandTag(
                    districtMask16: normalizedMask,
                    geodataBoundsVersion: streamProfile.geodataBoundsVersion,
                    streamSliceTier: streamProfile.streamSliceTier,
                    waterCoveragePermilleHint: sampledMetrics(for: tileID).waterCoveragePermille
                ),
                authorityTag: streamProfile.authorityTag
            )
        )
    }

    private func geoShardID(
        for tileID: TianjinWorldTileID,
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8
    ) -> UInt16 {
        let normalizedMask = districtMask16 == 0 ? TianjinGeoDistrictMask.fullCoverage : districtMask16
        let districtBits = UInt16(normalizedMask.nonzeroBitCount & 0x1F)
        let xNibble = UInt16(abs(tileID.gridX) & 0x0F)
        let yNibble = UInt16(abs(tileID.gridY) & 0x0F)
        let lodNibble = UInt16(tileID.lod & 0x07)
        let versionNibble = UInt16(geodataBoundsVersion & 0x0F)
        return (versionNibble << 12) | (districtBits << 7) | (xNibble << 3) | (yNibble ^ lodNibble)
    }

    private func geoCellCode(
        for tileID: TianjinWorldTileID,
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        geodataTileMatrixTag: String
    ) -> UInt16 {
        let matrixBand: UInt16
        if geodataTileMatrixTag.contains("z11") {
            matrixBand = 0xB
        } else if geodataTileMatrixTag.contains("z9") {
            matrixBand = 0x9
        } else {
            matrixBand = 0x8
        }

        let xBand = UInt16(abs(tileID.gridX) & 0x1F)
        let yBand = UInt16(abs(tileID.gridY) & 0x1F)
        let districtBand = UInt16(min(0x0F, max(1, districtMask16.nonzeroBitCount)))
        let versionBand = UInt16(geodataBoundsVersion & 0x0F)
        return (versionBand << 12) | (matrixBand << 8) | (districtBand << 4) | ((xBand ^ yBand) & 0x0F)
    }

    private func geoCellCodeTag(
        for tileID: TianjinWorldTileID,
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        geodataTileMatrixTag: String
    ) -> String {
        let code = geoCellCode(
            for: tileID,
            districtMask16: districtMask16,
            geodataBoundsVersion: geodataBoundsVersion,
            geodataTileMatrixTag: geodataTileMatrixTag
        )
        return String(format: "%04x", Int(code))
    }

    private func geoShardTag(
        for tileID: TianjinWorldTileID,
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8
    ) -> String {
        let shardID = geoShardID(for: tileID, districtMask16: districtMask16, geodataBoundsVersion: geodataBoundsVersion)
        return String(
            format: "tj-gs-v%u-x%02d-y%02d-l%d-s%04x",
            Int(geodataBoundsVersion),
            tileID.gridX,
            tileID.gridY,
            tileID.lod,
            Int(shardID)
        )
    }

    private func geoRingBandTag(
        for tileID: TianjinWorldTileID,
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8
    ) -> String {
        let activeDistricts = districtMask16.nonzeroBitCount
        let radialDistance = abs(tileID.gridX - 1) + abs(tileID.gridY - 1)
        let ringBand: String
        switch radialDistance {
        case 0...1:
            ringBand = "core"
        case 2...3:
            ringBand = "inner"
        case 4...6:
            ringBand = "mid"
        default:
            ringBand = "outer"
        }

        let districtBand = min(15, activeDistricts)
        return "tj-ring-v\(geodataBoundsVersion)-\(ringBand)-d\(districtBand)"
    }

    private func geoHydroCellTag(
        for tileID: TianjinWorldTileID,
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        streamSliceTier: UInt8
    ) -> String {
        let activeDistricts = max(1, districtMask16.nonzeroBitCount)
        let radialDistance = abs(tileID.gridX - 1) + abs(tileID.gridY - 1)
        let hydroBand: String
        switch radialDistance {
        case 0...1:
            hydroBand = "delta"
        case 2...4:
            hydroBand = "canal"
        default:
            hydroBand = "inland"
        }

        let cellScale = max(1, 6 - min(5, radialDistance))
        return "tj-hc-v\(geodataBoundsVersion)-\(hydroBand)-s\(streamSliceTier)-d\(min(15, activeDistricts))-c\(cellScale)"
    }

    private func geoTianjinLodBandTag(
        for tileID: TianjinWorldTileID,
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        streamSliceTier: UInt8
    ) -> String {
        let activeDistricts = max(1, districtMask16.nonzeroBitCount)
        let radialDistance = abs(tileID.gridX - 1) + abs(tileID.gridY - 1)
        let lodBand: String
        switch radialDistance {
        case 0...1:
            lodBand = "city-core"
        case 2...3:
            lodBand = "inner-ring"
        case 4...6:
            lodBand = "mid-ring"
        default:
            lodBand = "outer-ring"
        }

        let districtBand = min(15, activeDistricts)
        let lodTier = min(7, max(0, Int(streamSliceTier) + (radialDistance <= 3 ? 2 : 1)))
        return "tj-lod-v\(geodataBoundsVersion)-\(lodBand)-d\(districtBand)-t\(lodTier)"
    }

    private func geoStreamingGridTag(
        for tileID: TianjinWorldTileID,
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        geodataTileMatrixTag: String
    ) -> String {
        let matrixBand: String
        if geodataTileMatrixTag.contains("z11") {
            matrixBand = "z11"
        } else if geodataTileMatrixTag.contains("z9") {
            matrixBand = "z9"
        } else {
            matrixBand = "z8"
        }

        let radialDistance = abs(tileID.gridX - 1) + abs(tileID.gridY - 1)
        let ringBand: String
        switch radialDistance {
        case 0...1:
            ringBand = "core"
        case 2...4:
            ringBand = "inner"
        case 5...7:
            ringBand = "mid"
        default:
            ringBand = "outer"
        }

        let districtBand = min(15, max(1, districtMask16.nonzeroBitCount))
        let tileHash = (abs(tileID.gridX) * 31 + abs(tileID.gridY) * 17 + tileID.lod * 13) & 0xFF
        return String(format: "tj-grid-v%u-%@-%@-d%02d-h%02x", Int(geodataBoundsVersion), matrixBand, ringBand, districtBand, tileHash)
    }

    private func geoCellAnchorTag(
        for tileID: TianjinWorldTileID,
        geodataBoundsVersion: UInt8,
        geodataTileMatrixTag: String,
        districtMask16: UInt16
    ) -> String {
        let matrixBand: String
        if geodataTileMatrixTag.contains("z11") {
            matrixBand = "z11"
        } else if geodataTileMatrixTag.contains("z9") {
            matrixBand = "z9"
        } else {
            matrixBand = "z8"
        }

        let anchorX = tileID.gridX >= 0 ? tileID.gridX % 32 : ((tileID.gridX % 32) + 32) % 32
        let anchorY = tileID.gridY >= 0 ? tileID.gridY % 32 : ((tileID.gridY % 32) + 32) % 32
        let districtBand = min(15, max(1, districtMask16.nonzeroBitCount))
        return String(format: "tj-cell-v%u-%@-ax%02d-ay%02d-d%02d", Int(geodataBoundsVersion), matrixBand, anchorX, anchorY, districtBand)
    }

    private func tianjinGeoAnchorTag(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        geodataTileMatrixTag: String
    ) -> String {
        let districtCount = districtMask16.nonzeroBitCount
        let zoneTag = geodataTileMatrixTag.contains("z11") ? "z11" : (geodataTileMatrixTag.contains("z9") ? "z9" : "z8")
        return "tj-anchor-v\(geodataBoundsVersion)-\(zoneTag)-d\(districtCount)"
    }

    private func authorityEvidenceTag(authorityTag: String, geodataBoundsVersion: UInt8) -> String {
        if authorityTag == "tj-stats-gov-cn" {
            return geodataBoundsVersion >= 3 ? "cn-tj-stats-v3" : "cn-tj-stats-v2"
        }

        if authorityTag == "geofabrik-china" {
            return "osm-geofabrik-fallback"
        }

        return "authority-unverified"
    }

    private func tianjinWorldSliceGridTag(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        geodataTileMatrixTag: String,
        streamSliceTier: UInt8
    ) -> String {
        let matrixBand: String
        if geodataTileMatrixTag.contains("z11") {
            matrixBand = "z11"
        } else if geodataTileMatrixTag.contains("z9") {
            matrixBand = "z9"
        } else {
            matrixBand = "z8"
        }

        let districtBand = min(15, districtMask16.nonzeroBitCount)
        return "tj-sg-v\(geodataBoundsVersion)-\(matrixBand)-d\(districtBand)-s\(streamSliceTier)"
    }

    private func tianjinWorldPartitionTag(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        streamSliceTier: UInt8,
        worldPartitionCellMeters: UInt16
    ) -> String {
        let activeDistricts = min(15, districtMask16.nonzeroBitCount)
        let partitionBand = max(1, Int(worldPartitionCellMeters / 128))
        return "tj-wp-v\(geodataBoundsVersion)-c\(partitionBand)-d\(activeDistricts)-s\(streamSliceTier)"
    }

    private func tianjinHydroNarrativeBandTag(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        waterCoveragePermilleHint: UInt16,
        narrativeStreamStateVersion: UInt8
    ) -> String {
        let districtBand = min(15, districtMask16.nonzeroBitCount)
        let hydroBand: String
        switch waterCoveragePermilleHint {
        case 360...:
            hydroBand = "delta"
        case 220...:
            hydroBand = "canal"
        case 120...:
            hydroBand = "tributary"
        default:
            hydroBand = "dry"
        }
        return "tj-hn-v\(geodataBoundsVersion)-n\(narrativeStreamStateVersion)-h\(hydroBand)-d\(districtBand)"
    }

    private func tianjinDockLogisticsTierTag(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        streamSliceTier: UInt8,
        waterCoveragePermilleHint: UInt16,
        authorityTag: String
    ) -> String {
        let districtBand = min(15, districtMask16.nonzeroBitCount)
        let ringBand = districtMask16 & TianjinGeoDistrictMask.binhai != 0 ? "bh" : "inland"
        let hydroBand: String
        switch waterCoveragePermilleHint {
        case 360...:
            hydroBand = "delta"
        case 220...:
            hydroBand = "canal"
        default:
            hydroBand = "inland"
        }
        let authorityBand = authorityTag == "tj-stats-gov-cn" ? "gov" : "fallback"
        return "tj-dl-v\(geodataBoundsVersion)-\(ringBand)-h\(hydroBand)-s\(streamSliceTier)-d\(districtBand)-\(authorityBand)"
    }

    private func tianjinWorldClockBandTag(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        streamSliceTier: UInt8,
        waterCoveragePermilleHint: UInt16
    ) -> String {
        let activeDistricts = districtMask16.nonzeroBitCount
        let hydroLift: UInt8 = waterCoveragePermilleHint >= 360 ? 1 : 0
        let expandedTier = min(UInt8(3), streamSliceTier.saturatingAdd(hydroLift))

        let clockBand: String
        if geodataBoundsVersion >= 3, expandedTier >= 2, activeDistricts >= 6 {
            clockBand = "day"
        } else if geodataBoundsVersion >= 2, expandedTier >= 1 {
            clockBand = "dusk"
        } else {
            clockBand = "pre-dawn"
        }

        return clockBand
    }

    private func tianjinCanalMobilityIndexTag(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        roadDensityPerKm2Hint: UInt16,
        waterCoveragePermilleHint: UInt16,
        streamSliceTier: UInt8,
        authorityTag: String
    ) -> String {
        let districtBand = min(15, districtMask16.nonzeroBitCount)
        let hydroBand: String
        switch waterCoveragePermilleHint {
        case 360...:
            hydroBand = "estuary"
        case 220...:
            hydroBand = "canal"
        default:
            hydroBand = "inland"
        }

        let mobilityBand: String
        switch roadDensityPerKm2Hint {
        case 1000...:
            mobilityBand = "arterial"
        case 650...:
            mobilityBand = "mixed"
        default:
            mobilityBand = "sparse"
        }

        let authorityBand = authorityTag == "tj-stats-gov-cn" ? "gov" : "fallback"
        return "tj-cm-v\(geodataBoundsVersion)-h\(hydroBand)-m\(mobilityBand)-s\(streamSliceTier)-d\(districtBand)-\(authorityBand)"
    }

    private func tianjinDistrictNarrativePhaseTag(
        districtMask16: UInt16,
        geodataBoundsVersion: UInt8,
        worldClockBandTag: String,
        authorityTag: String
    ) -> String {
        let districtBand = min(15, districtMask16.nonzeroBitCount)
        let authorityBand = authorityTag == "tj-stats-gov-cn" ? "gov" : "fallback"

        let phaseBand: String
        if worldClockBandTag == "day", geodataBoundsVersion >= 3, districtBand >= 6 {
            phaseBand = "ascend"
        } else if worldClockBandTag == "dusk", geodataBoundsVersion >= 2 {
            phaseBand = "converge"
        } else {
            phaseBand = "veil"
        }

        return "tj-dnp-v\(geodataBoundsVersion)-p\(phaseBand)-d\(districtBand)-\(authorityBand)"
    }

    public func sampledMetrics(for tileID: TianjinWorldTileID) -> TianjinGeoSampledMetrics {
        if let entry = lookup(tileID: tileID) {
            return TianjinGeoSampledMetrics(
                roadDensityPerKm2: entry.roadDensityPerKm2,
                waterCoveragePermille: entry.waterCoveragePermille,
                landmarkClusterScore: entry.landmarkClusterScore
            )
        }

        let ringDistance = abs(tileID.gridX - 1) + abs(tileID.gridY - 1)
        let lodScale = max(1, tileID.lod + 1)

        let roadBase = max(260, 1240 - ringDistance * 140)
        let waterBase = min(520, 140 + ringDistance * 45)
        let clusterBase = max(180, 900 - ringDistance * 120)

        return TianjinGeoSampledMetrics(
            roadDensityPerKm2: UInt16(max(200, roadBase / lodScale)),
            waterCoveragePermille: UInt16(max(80, min(560, waterBase + tileID.lod * 12))),
            landmarkClusterScore: UInt16(max(120, clusterBase / lodScale))
        )
    }
}
