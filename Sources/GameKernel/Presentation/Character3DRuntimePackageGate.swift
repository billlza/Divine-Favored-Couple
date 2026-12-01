import CryptoKit
import Foundation

public struct Character3DRuntimePackageDescriptor: Sendable, Equatable {
    public let characterId: String
    public let displayName: String
    public let manifestSHA256: String
    public let outfitIds: [String]
    public let runtimeFiles: [Character3DRuntimeFileDescriptor]
    public let requiredRuntimeFileCount: Int
    public let requiredRuntimeBytes: Int64
    public let metalRuntimeDecision: Character3DMetalRuntimeDecision?

    public init(
        characterId: String,
        displayName: String,
        manifestSHA256: String,
        outfitIds: [String],
        runtimeFiles: [Character3DRuntimeFileDescriptor],
        requiredRuntimeFileCount: Int,
        requiredRuntimeBytes: Int64,
        metalRuntimeDecision: Character3DMetalRuntimeDecision? = nil
    ) {
        self.characterId = characterId
        self.displayName = displayName
        self.manifestSHA256 = manifestSHA256
        self.outfitIds = outfitIds
        self.runtimeFiles = runtimeFiles
        self.requiredRuntimeFileCount = requiredRuntimeFileCount
        self.requiredRuntimeBytes = requiredRuntimeBytes
        self.metalRuntimeDecision = metalRuntimeDecision
    }
}

public struct Character3DRuntimeFileDescriptor: Sendable, Equatable {
    public let id: String
    public let path: String
    public let kind: Character3DAssetFileKind
    public let sizeBytes: Int64
    public let sha256: String

    public init(
        id: String,
        path: String,
        kind: Character3DAssetFileKind,
        sizeBytes: Int64,
        sha256: String
    ) {
        self.id = id
        self.path = path
        self.kind = kind
        self.sizeBytes = sizeBytes
        self.sha256 = sha256
    }
}

public struct Character3DRuntimePackageGate: Sendable {
    public init() {}

    public func loadValidatedPackage(
        manifestURL: URL,
        assetRoot: URL,
        metalProfile: Character3DMetalRuntimeProfile? = nil
    ) throws -> Character3DRuntimePackageDescriptor {
        let data: Data
        do {
            data = try Data(contentsOf: manifestURL)
        } catch {
            throw Character3DRuntimePackageGateError.manifestReadFailed(path: manifestURL.path)
        }

        let manifest: Character3DAssetManifest
        do {
            manifest = try JSONDecoder().decode(Character3DAssetManifest.self, from: data)
        } catch {
            throw Character3DRuntimePackageGateError.manifestDecodeFailed(path: manifestURL.path)
        }

        do {
            try manifest.requireValidForProduction(root: assetRoot)
        } catch let error as Character3DAssetManifestError {
            throw Character3DRuntimePackageGateError.invalidRuntimePackage(error)
        }

        let runtimeFiles = manifest.files.filter(\.requiredAtRuntime)
        let metalRuntimeDecision: Character3DMetalRuntimeDecision?
        do {
            metalRuntimeDecision = try metalProfile.map { try manifest.runtime.decision(for: $0) }
        } catch let error as Character3DMetalRuntimeIssue {
            throw Character3DRuntimePackageGateError.unsupportedMetalRuntime(error)
        }
        let runtimeBytes = runtimeFiles.reduce(Int64(0)) { $0 + $1.sizeBytes }
        let manifestSHA256 = SHA256.hash(data: data)
            .map { String(format: "%02x", $0) }
            .joined()
        return Character3DRuntimePackageDescriptor(
            characterId: manifest.characterId,
            displayName: manifest.displayName,
            manifestSHA256: manifestSHA256,
            outfitIds: manifest.outfits.map(\.id),
            runtimeFiles: runtimeFiles.map {
                Character3DRuntimeFileDescriptor(
                    id: $0.id,
                    path: $0.path,
                    kind: $0.kind,
                    sizeBytes: $0.sizeBytes,
                    sha256: $0.sha256
                )
            },
            requiredRuntimeFileCount: runtimeFiles.count,
            requiredRuntimeBytes: runtimeBytes,
            metalRuntimeDecision: metalRuntimeDecision
        )
    }
}

public enum Character3DRuntimePackageGateError: Error, Sendable, Equatable {
    case manifestReadFailed(path: String)
    case manifestDecodeFailed(path: String)
    case invalidRuntimePackage(Character3DAssetManifestError)
    case unsupportedMetalRuntime(Character3DMetalRuntimeIssue)
}
