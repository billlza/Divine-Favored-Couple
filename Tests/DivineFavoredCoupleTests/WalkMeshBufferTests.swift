import CryptoKit
import Foundation
import XCTest
@testable import DivineFavoredCoupleApp

final class WalkMeshBufferTests: XCTestCase {
    // A byte-for-byte fixture produced by the Python exporter using zlib level 6.
    private let raw = Data("Pingxi valley".utf8)
    private let stream = Data([120, 156, 11, 200, 204, 75, 175, 200, 84, 40, 75, 204, 201, 73, 173, 4, 0, 35, 9, 5, 29])

    private func hash(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    private func read(_ bytes: Data, size: Int, encoding: WalkMeshBuffer.Encoding?,
                      fileHash: String? = nil, contentHash: String?) throws -> Data {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try bytes.write(to: url, options: .withoutOverwriting)
        defer { try? FileManager.default.removeItem(at: url) }
        return try WalkMeshBuffer.read(url, byteCount: size, encoding: encoding,
                                       fileHash: fileHash ?? hash(bytes), contentHash: contentHash)
    }

    func testExportedStreamAndLegacyRawDataProduceIdenticalBytes() throws {
        XCTAssertEqual(try read(raw, size: raw.count, encoding: nil, contentHash: nil), raw)
        XCTAssertEqual(try read(stream, size: raw.count, encoding: .zlib, contentHash: hash(raw)), raw)
    }

    func testRejectsDamagedTrailingAndMisdeclaredStreams() {
        for data in [stream.dropLast(), stream + Data([0]), stream + stream, raw] {
            XCTAssertThrowsError(try read(data, size: raw.count, encoding: .zlib, contentHash: hash(raw)))
        }
        for count in [0, raw.count - 1, raw.count + 1] {
            XCTAssertThrowsError(try read(stream, size: count, encoding: .zlib, contentHash: hash(raw)))
        }
        XCTAssertThrowsError(try read(raw, size: raw.count - 1, encoding: nil, contentHash: nil))
    }

    func testBothDigestsAreBoundToTheDeclaredEncoding() {
        XCTAssertThrowsError(try read(stream, size: raw.count, encoding: .zlib, fileHash: hash(raw), contentHash: hash(raw)))
        XCTAssertThrowsError(try read(stream, size: raw.count, encoding: .zlib, contentHash: hash(stream)))
        XCTAssertThrowsError(try read(stream, size: raw.count, encoding: .zlib, contentHash: nil))
        XCTAssertThrowsError(try read(raw, size: raw.count, encoding: nil, contentHash: hash(raw)))
        XCTAssertThrowsError(try JSONDecoder().decode(WalkMeshBuffer.Encoding.self, from: Data("\"unknown\"".utf8)))
    }
}
