import Foundation

public enum CangyunRenderBackend: String, Codable, Sendable {
    case metal
    case unreal
    case fallback
}

public struct RenderingCapabilityProfile: Codable, Sendable {
    public let targetMetalMajor: Int
    public let targetUnrealMajor: Int
    public let targetUnrealMinor: Int
    public let swiftLanguageTarget: String

    public init(
        targetMetalMajor: Int = 4,
        targetUnrealMajor: Int = 5,
        targetUnrealMinor: Int = 7,
        swiftLanguageTarget: String = "6.2.3"
    ) {
        self.targetMetalMajor = targetMetalMajor
        self.targetUnrealMajor = targetUnrealMajor
        self.targetUnrealMinor = targetUnrealMinor
        self.swiftLanguageTarget = swiftLanguageTarget
    }
}

public struct CangyunRuntimeCompatibility: Codable, Sendable {
    public let selectedBackend: CangyunRenderBackend
    public let reason: String

    public init(selectedBackend: CangyunRenderBackend, reason: String) {
        self.selectedBackend = selectedBackend
        self.reason = reason
    }

    public static func resolve(
        preferUnrealBridge: Bool,
        hasMetalRuntime: Bool,
        hasUnrealBridge: Bool
    ) -> CangyunRuntimeCompatibility {
        if preferUnrealBridge, hasUnrealBridge {
            return CangyunRuntimeCompatibility(
                selectedBackend: .unreal,
                reason: "UE bridge is available and explicitly preferred"
            )
        }

        if hasMetalRuntime {
            return CangyunRuntimeCompatibility(
                selectedBackend: .metal,
                reason: "Metal runtime available, defaulting to native path"
            )
        }

        return CangyunRuntimeCompatibility(
            selectedBackend: .fallback,
            reason: "Neither preferred Unreal bridge nor Metal runtime is available"
        )
    }
}

public struct TianjinGeoBounds: Codable, Sendable {
    public let minLatitude: Double
    public let maxLatitude: Double
    public let minLongitude: Double
    public let maxLongitude: Double

    public init(
        minLatitude: Double = 38.55,
        maxLatitude: Double = 40.25,
        minLongitude: Double = 116.70,
        maxLongitude: Double = 118.07
    ) {
        self.minLatitude = minLatitude
        self.maxLatitude = maxLatitude
        self.minLongitude = minLongitude
        self.maxLongitude = maxLongitude
    }

    public func contains(latitude: Double, longitude: Double) -> Bool {
        latitude >= minLatitude && latitude <= maxLatitude && longitude >= minLongitude && longitude <= maxLongitude
    }
}

public struct TianjinWorldTileID: Hashable, Codable, Sendable {
    public let gridX: Int
    public let gridY: Int
    public let lod: Int

    public init(gridX: Int, gridY: Int, lod: Int) {
        self.gridX = gridX
        self.gridY = gridY
        self.lod = lod
    }
}

public struct TianjinWorldTileEnvelope: Codable, Sendable {
    public let id: TianjinWorldTileID
    public let centerLatitude: Double
    public let centerLongitude: Double
    public let sceneLayerTag: String
    public let hasRoadGraph: Bool
    public let hasWaterGraph: Bool
    public let hasLandmarkCluster: Bool
    public let geoFeatureWeight: UInt8
    public let landmarkDensity: UInt8
    public let districtCode: String
    public let narrativeSeed: UInt16
    public let streamPriority: Int
    public let roadDensityPerKm2: UInt16
    public let waterCoveragePermille: UInt16
    public let landmarkClusterScore: UInt16

    public init(
        id: TianjinWorldTileID,
        centerLatitude: Double,
        centerLongitude: Double,
        sceneLayerTag: String,
        hasRoadGraph: Bool,
        hasWaterGraph: Bool,
        hasLandmarkCluster: Bool,
        geoFeatureWeight: UInt8,
        landmarkDensity: UInt8,
        districtCode: String,
        narrativeSeed: UInt16,
        streamPriority: Int,
        roadDensityPerKm2: UInt16,
        waterCoveragePermille: UInt16,
        landmarkClusterScore: UInt16
    ) {
        self.id = id
        self.centerLatitude = centerLatitude
        self.centerLongitude = centerLongitude
        self.sceneLayerTag = sceneLayerTag
        self.hasRoadGraph = hasRoadGraph
        self.hasWaterGraph = hasWaterGraph
        self.hasLandmarkCluster = hasLandmarkCluster
        self.geoFeatureWeight = geoFeatureWeight
        self.landmarkDensity = landmarkDensity
        self.districtCode = districtCode
        self.narrativeSeed = narrativeSeed
        self.streamPriority = streamPriority
        self.roadDensityPerKm2 = roadDensityPerKm2
        self.waterCoveragePermille = waterCoveragePermille
        self.landmarkClusterScore = landmarkClusterScore
    }
}

public struct TianjinStreamingRequest: Codable, Sendable {
    public let cameraLatitude: Double
    public let cameraLongitude: Double
    public let viewRadiusKilometers: Double
    public let lod: Int

    public init(cameraLatitude: Double, cameraLongitude: Double, viewRadiusKilometers: Double, lod: Int) {
        self.cameraLatitude = cameraLatitude
        self.cameraLongitude = cameraLongitude
        self.viewRadiusKilometers = viewRadiusKilometers
        self.lod = lod
    }
}

public struct TianjinStreamingSnapshot: Codable, Sendable {
    public let focusedTile: TianjinWorldTileID
    public let residentTiles: [TianjinWorldTileEnvelope]
    public let evictedTileIDs: [TianjinWorldTileID]
    public let runtime: CangyunRuntimeCompatibility

    public init(
        focusedTile: TianjinWorldTileID,
        residentTiles: [TianjinWorldTileEnvelope],
        evictedTileIDs: [TianjinWorldTileID],
        runtime: CangyunRuntimeCompatibility
    ) {
        self.focusedTile = focusedTile
        self.residentTiles = residentTiles
        self.evictedTileIDs = evictedTileIDs
        self.runtime = runtime
    }
}

public struct TianjinWorldStreamer: Sendable {
    public let tileEdgeKilometers: Double
    public let residentTileBudget: Int
    public let bounds: TianjinGeoBounds
    public let capabilityProfile: RenderingCapabilityProfile
    public let geoIndex: TianjinGeoIndex

    public init(
        tileEdgeKilometers: Double = 2.0,
        residentTileBudget: Int = 64,
        bounds: TianjinGeoBounds = TianjinGeoBounds(),
        capabilityProfile: RenderingCapabilityProfile = RenderingCapabilityProfile(),
        geoIndex: TianjinGeoIndex = TianjinGeoIndex()
    ) {
        self.tileEdgeKilometers = tileEdgeKilometers
        self.residentTileBudget = max(16, residentTileBudget)
        self.bounds = bounds
        self.capabilityProfile = capabilityProfile
        self.geoIndex = geoIndex
    }

    public func buildSnapshot(
        request: TianjinStreamingRequest,
        currentlyResident: Set<TianjinWorldTileID>,
        preferUnrealBridge: Bool,
        hasMetalRuntime: Bool,
        hasUnrealBridge: Bool
    ) -> TianjinStreamingSnapshot? {
        guard bounds.contains(latitude: request.cameraLatitude, longitude: request.cameraLongitude) else {
            return nil
        }

        let runtime = CangyunRuntimeCompatibility.resolve(
            preferUnrealBridge: preferUnrealBridge,
            hasMetalRuntime: hasMetalRuntime,
            hasUnrealBridge: hasUnrealBridge
        )

        let focus = tileID(latitude: request.cameraLatitude, longitude: request.cameraLongitude, lod: request.lod)
        let radiusInTiles = max(1, Int(ceil(request.viewRadiusKilometers / tileEdgeKilometers)))

        var candidates: [TianjinWorldTileEnvelope] = []
        candidates.reserveCapacity((radiusInTiles * 2 + 1) * (radiusInTiles * 2 + 1))

        for dy in -radiusInTiles...radiusInTiles {
            for dx in -radiusInTiles...radiusInTiles {
                let tileID = TianjinWorldTileID(gridX: focus.gridX + dx, gridY: focus.gridY + dy, lod: request.lod)
                let center = centerCoordinate(for: tileID)
                guard bounds.contains(latitude: center.latitude, longitude: center.longitude) else {
                    continue
                }

                let geoEntry = geoIndex.lookup(tileID: tileID)
                let sampledMetrics = geoIndex.sampledMetrics(for: tileID)
                candidates.append(
                    TianjinWorldTileEnvelope(
                        id: tileID,
                        centerLatitude: center.latitude,
                        centerLongitude: center.longitude,
                        sceneLayerTag: geoEntry?.layerTag ?? layerTag(for: center.latitude, longitude: center.longitude),
                        hasRoadGraph: geoEntry?.hasRoadGraph ?? true,
                        hasWaterGraph: geoEntry?.hasWaterGraph ?? true,
                        hasLandmarkCluster: geoEntry?.hasLandmarkCluster ?? false,
                        geoFeatureWeight: geoEntry?.featureWeight ?? 128,
                        landmarkDensity: geoEntry?.landmarkDensity ?? 0,
                        districtCode: geoEntry?.districtCode ?? "TJ-UNK",
                        narrativeSeed: geoEntry?.narrativeSeed ?? UInt16(((tileID.gridY & 0xFF) << 8) | (tileID.gridX & 0xFF)),
                        streamPriority: streamPriority(
                            focus: focus,
                            tileID: tileID,
                            featureWeight: geoEntry?.featureWeight,
                            landmarkDensity: geoEntry?.landmarkDensity,
                            districtCode: geoEntry?.districtCode,
                            bias: geoEntry?.streamPriorityBias,
                            roadDensityPerKm2: sampledMetrics.roadDensityPerKm2,
                            waterCoveragePermille: sampledMetrics.waterCoveragePermille,
                            landmarkClusterScore: sampledMetrics.landmarkClusterScore
                        ),
                        roadDensityPerKm2: sampledMetrics.roadDensityPerKm2,
                        waterCoveragePermille: sampledMetrics.waterCoveragePermille,
                        landmarkClusterScore: sampledMetrics.landmarkClusterScore
                    )
                )
            }
        }

        let residentTiles = prioritizeAndClamp(candidates: candidates, focus: focus)
        let residentIDs = Set(residentTiles.map(\.id))
        let evicted = currentlyResident.filter { !residentIDs.contains($0) }

        return TianjinStreamingSnapshot(
            focusedTile: focus,
            residentTiles: residentTiles,
            evictedTileIDs: evicted.sorted { lhs, rhs in
                if lhs.gridY == rhs.gridY {
                    return lhs.gridX < rhs.gridX
                }
                return lhs.gridY < rhs.gridY
            },
            runtime: runtime
        )
    }

    private func prioritizeAndClamp(
        candidates: [TianjinWorldTileEnvelope],
        focus: TianjinWorldTileID
    ) -> [TianjinWorldTileEnvelope] {
        let sorted = candidates.sorted { lhs, rhs in
            if lhs.streamPriority == rhs.streamPriority {
                let leftScore = abs(lhs.id.gridX - focus.gridX) + abs(lhs.id.gridY - focus.gridY)
                let rightScore = abs(rhs.id.gridX - focus.gridX) + abs(rhs.id.gridY - focus.gridY)
                if leftScore == rightScore {
                    if lhs.id.gridY == rhs.id.gridY {
                        return lhs.id.gridX < rhs.id.gridX
                    }
                    return lhs.id.gridY < rhs.id.gridY
                }
                return leftScore < rightScore
            }
            return lhs.streamPriority > rhs.streamPriority
        }

        return Array(sorted.prefix(residentTileBudget))
    }

    private func tileID(latitude: Double, longitude: Double, lod: Int) -> TianjinWorldTileID {
        let latitudeSpan = bounds.maxLatitude - bounds.minLatitude
        let longitudeSpan = bounds.maxLongitude - bounds.minLongitude

        let rows = max(1, Int((latitudeSpan * 111.0) / tileEdgeKilometers))
        let avgLatitude = (bounds.minLatitude + bounds.maxLatitude) * 0.5
        let kmPerLonDegree = max(1e-6, 111.0 * cos(avgLatitude * .pi / 180.0))
        let cols = max(1, Int((longitudeSpan * kmPerLonDegree) / tileEdgeKilometers))

        let normalizedLat = (latitude - bounds.minLatitude) / latitudeSpan
        let normalizedLon = (longitude - bounds.minLongitude) / longitudeSpan

        let y = clamp(Int(normalizedLat * Double(rows)), lower: 0, upper: max(0, rows - 1))
        let x = clamp(Int(normalizedLon * Double(cols)), lower: 0, upper: max(0, cols - 1))

        return TianjinWorldTileID(gridX: x, gridY: y, lod: lod)
    }

    private func centerCoordinate(for id: TianjinWorldTileID) -> (latitude: Double, longitude: Double) {
        let latitudeSpan = bounds.maxLatitude - bounds.minLatitude
        let longitudeSpan = bounds.maxLongitude - bounds.minLongitude

        let rows = max(1, Int((latitudeSpan * 111.0) / tileEdgeKilometers))
        let avgLatitude = (bounds.minLatitude + bounds.maxLatitude) * 0.5
        let kmPerLonDegree = max(1e-6, 111.0 * cos(avgLatitude * .pi / 180.0))
        let cols = max(1, Int((longitudeSpan * kmPerLonDegree) / tileEdgeKilometers))

        let latStep = latitudeSpan / Double(rows)
        let lonStep = longitudeSpan / Double(cols)

        let latitude = bounds.minLatitude + (Double(id.gridY) + 0.5) * latStep
        let longitude = bounds.minLongitude + (Double(id.gridX) + 0.5) * lonStep
        return (latitude, longitude)
    }

    private func streamPriority(
        focus: TianjinWorldTileID,
        tileID: TianjinWorldTileID,
        featureWeight: UInt8?,
        landmarkDensity: UInt8?,
        districtCode: String?,
        bias: Int8?,
        roadDensityPerKm2: UInt16?,
        waterCoveragePermille: UInt16?,
        landmarkClusterScore: UInt16?
    ) -> Int {
        let distance = abs(tileID.gridX - focus.gridX) + abs(tileID.gridY - focus.gridY)
        let base = max(0, 10_000 - distance * 120)
        let featureScore = Int(featureWeight ?? 128) * 6
        let landmarkScore = Int(landmarkDensity ?? 0) * 8
        let districtBoost: Int
        switch districtCode {
        case "TJ-HX":
            districtBoost = 500
        case "TJ-BH":
            districtBoost = 300
        default:
            districtBoost = 120
        }
        let roadScore = Int(roadDensityPerKm2 ?? 300) / 3
        let waterScore = Int(waterCoveragePermille ?? 120) / 2
        let clusterScore = Int(landmarkClusterScore ?? 120)
        let biasScore = Int(bias ?? 0) * 16
        return base + featureScore + landmarkScore + districtBoost + roadScore + waterScore + clusterScore + biasScore
    }

    private func layerTag(for latitude: Double, longitude: Double) -> String {
        switch (latitude, longitude) {
        case (let lat, _) where lat < 38.85:
            return "coastal-industrial"
        case (_, let lon) where lon > 117.75:
            return "binhai-marsh"
        case (let lat, let lon) where lat > 39.15 && lon < 117.25:
            return "city-core"
        default:
            return "outer-district"
        }
    }

    private func clamp(_ value: Int, lower: Int, upper: Int) -> Int {
        max(lower, min(upper, value))
    }
}
