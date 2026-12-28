import Foundation
import GameKernel
import Metal

public final class CharacterAsset: @unchecked Sendable {
    public let descriptor: Character3DRuntimePackageDescriptor
    public let manifestURL: URL
    public let assetRoot: URL
    public let materialSurfaceById: [String: Character3DMaterialSurface]
    private let meshLODs: [Int: CharacterMeshCollection]
    let authoredRig: CharacterRigAnimation?
    let soles: TravelFooting.Pair?
    let stageFace: StageFace?
    let authoredMaterials: [String: CharacterSurfaceMaterial]
    var usesMetreCoordinates: Bool { authoredRig != nil }

    public var availableLODLevels: [Int] {
        meshLODs.keys.sorted()
    }

    public convenience init(
        descriptor: Character3DRuntimePackageDescriptor,
        manifestURL: URL,
        assetRoot: URL,
        materialSurfaceById: [String: Character3DMaterialSurface],
        meshLODs: [Int: CharacterMeshCollection]
    ) throws {
        try self.init(descriptor: descriptor, manifestURL: manifestURL, assetRoot: assetRoot,
                      materialSurfaceById: materialSurfaceById, meshLODs: meshLODs,
                      authoredRig: nil, authoredMaterials: [:])
    }

    init(
        descriptor: Character3DRuntimePackageDescriptor,
        manifestURL: URL,
        assetRoot: URL,
        materialSurfaceById: [String: Character3DMaterialSurface],
        meshLODs: [Int: CharacterMeshCollection],
        authoredRig: CharacterRigAnimation?,
        authoredMaterials: [String: CharacterSurfaceMaterial],
        soles: TravelFooting.Pair? = nil,
        stageFace: StageFace? = nil
    ) throws {
        guard let baseMesh = meshLODs[0] else {
            throw CharacterAssetError.missingBaseLOD
        }
        try Self.requireCompleteMesh(baseMesh, lodLevel: 0)
        for (lodLevel, mesh) in meshLODs {
            try Self.requireCompleteMesh(mesh, lodLevel: lodLevel)
        }

        self.descriptor = descriptor
        self.manifestURL = manifestURL
        self.assetRoot = assetRoot
        self.materialSurfaceById = materialSurfaceById
        self.meshLODs = meshLODs
        self.authoredRig = authoredRig
        self.soles = soles
        self.stageFace = stageFace
        self.authoredMaterials = authoredMaterials
    }

    public func mesh(forLOD lodLevel: Int) -> CharacterMeshCollection? {
        meshLODs[lodLevel]
    }

    public func materialSurface(for materialId: String) -> Character3DMaterialSurface? {
        materialSurfaceById[materialId]
    }

    public func materialGroup(for materialId: String, defaultGroup: MeshGroup) -> MeshGroup? {
        guard let surface = materialSurfaceById[materialId] else { return nil }
        switch surface {
        case .skin, .lip, .eye:
            return .face
        case .hair:
            return .hair
        case .cloth:
            return defaultGroup == .innerRobe ? .innerRobe : .outerRobe
        case .metal, .jade, .weapon, .wood:
            return .ornaments
        }
    }

    private static func requireCompleteMesh(_ mesh: CharacterMeshCollection, lodLevel: Int) throws {
        guard mesh.isComplete else {
            throw CharacterAssetError.incompleteMeshLOD(
                lodLevel: lodLevel,
                missingGroups: mesh.missingGroups.map(\.rawValue).sorted()
            )
        }
    }
}

public enum CharacterAssetError: Error, Sendable, Equatable {
    case missingBaseLOD
    case incompleteMeshLOD(lodLevel: Int, missingGroups: [String])
}
