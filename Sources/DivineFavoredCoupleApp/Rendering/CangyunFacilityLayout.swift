// CangyunFacilityLayout.swift
// Shared facility anchors for Metal buildings and SwiftUI hotspots.

import Foundation
import simd

public enum CangyunFacility: String, CaseIterable, Sendable {
    case mainHall
    case masterPeak
    case alchemyPavilion
    case trainingGround
    case scriptureLibrary
    case playerHut
    case starPlatform
}

public struct CangyunFacilityLayoutItem: Sendable {
    public let facility: CangyunFacility
    public let buildingType: BuildingType?
    /// Shader anchor. For buildings this is the local UV top/start anchor, not the visual center.
    public let shaderAnchor: SIMD2<Float>
    public let scale: Float
    public let depth: Float
    public let hotspotLift: Float

    public var hotspotPosition: SIMD2<Float> {
        SIMD2<Float>(shaderAnchor.x, shaderAnchor.y + hotspotLift)
    }
}

public enum CangyunFacilityLayout {
    private static let items: [CangyunFacility: CangyunFacilityLayoutItem] = [
        .mainHall: CangyunFacilityLayoutItem(
            facility: .mainHall,
            buildingType: .mainHall,
            shaderAnchor: SIMD2<Float>(0.50, 0.35),
            scale: 0.18,
            depth: 0.45,
            hotspotLift: 0.09
        ),
        .masterPeak: CangyunFacilityLayoutItem(
            facility: .masterPeak,
            buildingType: .masterPeak,
            shaderAnchor: SIMD2<Float>(0.35, 0.55),
            scale: 0.12,
            depth: 0.40,
            hotspotLift: 0.06
        ),
        .alchemyPavilion: CangyunFacilityLayoutItem(
            facility: .alchemyPavilion,
            buildingType: .alchemyPavilion,
            shaderAnchor: SIMD2<Float>(0.22, 0.32),
            scale: 0.08,
            depth: 0.50,
            hotspotLift: 0.04
        ),
        .trainingGround: CangyunFacilityLayoutItem(
            facility: .trainingGround,
            buildingType: .trainingGround,
            shaderAnchor: SIMD2<Float>(0.72, 0.28),
            scale: 0.12,
            depth: 0.55,
            hotspotLift: 0.055
        ),
        .scriptureLibrary: CangyunFacilityLayoutItem(
            facility: .scriptureLibrary,
            buildingType: .scriptureLibrary,
            shaderAnchor: SIMD2<Float>(0.65, 0.48),
            scale: 0.10,
            depth: 0.42,
            hotspotLift: 0.05
        ),
        .playerHut: CangyunFacilityLayoutItem(
            facility: .playerHut,
            buildingType: .playerHut,
            shaderAnchor: SIMD2<Float>(0.82, 0.22),
            scale: 0.06,
            depth: 0.65,
            hotspotLift: 0.03
        ),
        .starPlatform: CangyunFacilityLayoutItem(
            facility: .starPlatform,
            buildingType: nil,
            shaderAnchor: SIMD2<Float>(0.45, 0.18),
            scale: 0.08,
            depth: 0.55,
            hotspotLift: 0.04
        )
    ]

    public static func item(_ facility: CangyunFacility) -> CangyunFacilityLayoutItem {
        items[facility]!
    }

    public static var buildingFacilities: [CangyunFacilityLayoutItem] {
        [.mainHall, .masterPeak, .alchemyPavilion, .trainingGround, .scriptureLibrary, .playerHut]
            .map { item($0) }
    }
}
