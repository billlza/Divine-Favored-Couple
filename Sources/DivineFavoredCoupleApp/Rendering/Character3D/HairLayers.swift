import Foundation

/// The same four meshes carry the loose back lengths in both exports. The native
/// exporter appends the material slot. USD represents spaces as underscores.
/// The crown and bangs can share an atlas with the lengths, so a texture
/// alone is insufficient to decide whether to write depth.
enum HairLayers {
    private static let lengths = ["Inner cascade", "Layered black silk", "HairCards_LOD0_back", "HairCards_LOD0_flyaways"]
    // The inner sheet covers the sideburn. The outer locks blend
    // in a second slot of the same skinned mesh and use the same atlas.
    private static let native = Set(lengths.map { $0 + "_0" } + ["Falling sidelocks_1"])
    private static let back = Set(lengths.map { $0 + "_0" } + ["Silhouette Tail_0"])
    static func followsCollar(_ part: String) -> Bool { back.contains(part) }

    static let riverside = Set(lengths.map { $0.replacingOccurrences(of: " ", with: "_") })

    private static let cap = "Combed crown"
    private static let nativeCap = cap + "_0"
    static let sceneCap = cap.replacingOccurrences(of: " ", with: "_")

    /// The continuous undercoat represents fibres with more directions than a
    /// single lock. Spread the reflection on that layer only. The outer locks
    /// use the same detail map and retain the narrower, moving highlights.
    static func fibreVariance(part: String) -> Float {
        part == nativeCap ? 0.12 : 0
    }

    static func readsDepthOnly(part: String, material: CharacterSurfaceMaterial) -> Bool {
        material.surface == .hair && (material.coverage == .strand || native.contains(part))
    }
}
