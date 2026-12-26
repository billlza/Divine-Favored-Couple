import CryptoKit
import Foundation
import zlib

/// The mesh layout describes decompressed GPU bytes. Storage encoding is
/// independent of the vertex format, and absent on existing raw assets.
enum WalkMeshBuffer {
    enum Encoding: String, Decodable { case zlib }

    private static func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    /// The caller has already bounded the element count and verified its stride.
    /// Never derive the allocation size from data inside the compressed stream.
    static func read(_ url: URL, byteCount: Int, encoding: Encoding?,
                     fileHash: String, contentHash: String?) throws -> Data {
        let invalid = CangyunRuntimeScene.LoadError.invalidAsset
        guard byteCount > 0 else { throw invalid }
        let stored = try Data(contentsOf: url, options: .mappedIfSafe)
        guard !stored.isEmpty, digest(stored) == fileHash else { throw invalid }
        switch encoding {
        case nil:
            guard contentHash == nil, stored.count == byteCount else { throw invalid }
            return stored
        case .zlib:
            guard let contentHash, contentHash.utf8.count == 64 else { throw invalid }
            var produced = UInt(byteCount)
            var consumed = UInt(stored.count)
            var decoded = Data(count: byteCount)
            let status = decoded.withUnsafeMutableBytes { output in
                stored.withUnsafeBytes { input in
                    uncompress2(output.bindMemory(to: UInt8.self).baseAddress, &produced,
                                input.bindMemory(to: UInt8.self).baseAddress, &consumed)
                }
            }
            guard status == Z_OK, consumed == stored.count, produced == byteCount,
                  digest(decoded) == contentHash else { throw invalid }
            return decoded
        }
    }
}
