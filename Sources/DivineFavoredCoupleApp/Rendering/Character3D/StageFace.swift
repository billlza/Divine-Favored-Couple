import Foundation
import Metal
import simd

/// Three fitted expression keys and two eyelid poses, indexed in the native mesh's UV-split
/// vertex domain. Slot zero is neutral. Unrelated geometry needs only a
/// two-byte lookup during a blink or line of dialogue.
struct StageFace {
    // Disk stride for the three expression poses, excluding the separate lid frames.
    static let vectorCount = 6
    static let stride = vectorCount * MemoryLayout<SIMD4<Int16>>.stride

    static let blocksPerTarget = 4
    static let targetStride = blocksPerTarget * MemoryLayout<SIMD8<Int16>>.stride

    let slots: MTLBuffer
    let targets: MTLBuffer

    struct Record: Decodable {
        let vertexSHA256: String
        let sections: [Section]
    }

    /// Half and full closure use signed rotation vectors and the measured
    /// change in local contact shade. The two skin charts share this layout.
    struct LidFrames: Decodable {
        let sha256: String
        let data: Data

        func validate(count: Int) throws {
            typealias Failure = CharacterNativePackage.PackageError
            let width = MemoryLayout<SIMD4<Int16>>.stride
            guard (1...Int(UInt16.max)).contains(count), data.count == 2 * count * width,
                  CharacterNativePackage.File.hash(data) == sha256 else { throw Failure.invalid("lid frames") }
            try data.withUnsafeBytes { raw in
                var moving = SIMD2<Int>.zero
                var shade = SIMD2<Float>.zero
                for i in 0..<(2 * count) {
                    let row = raw.loadUnaligned(fromByteOffset: i * width, as: SIMD4<Int16>.self)
                    let turn = simd_length(SIMD3<Float>(Float(row.x), Float(row.y), Float(row.z)))
                    let shadow = abs(Float(row.w))
                    guard turn <= 31_417, shadow <= 10_000 else { throw Failure.invalid("lid response") }
                    if turn > 100 { moving[i % 2] += 1 }
                    shade[i % 2] = max(shade[i % 2], shadow)
                }
                guard min(moving.x, moving.y) >= 50, min(shade.x, shade.y) >= 100 else {
                    throw Failure.invalid("empty lid response")
                }
            }
        }
    }

    struct Section: Decodable {
        let id: String
        let firstVertex: Int
        let vertexCount: Int
        let sha256: String
        let data: Data
        let closure: LidFrames?

        /// One aligned block for each expression, followed by both lids.
        /// Unrelated sections have no disk payload for the fourth block.
        func appendTargets(to values: inout [SIMD8<Int16>]) {
            let width = MemoryLayout<SIMD8<Int16>>.stride
            data.withUnsafeBytes { expressions in
                (closure?.data ?? Data()).withUnsafeBytes { lids in
                    for i in 0..<vertexCount {
                        let offset = i * StageFace.stride
                        for j in 0..<3 {
                            values.append(expressions.loadUnaligned(fromByteOffset: offset + j * width,
                                                                     as: SIMD8<Int16>.self))
                        }
                        values.append(lids.isEmpty ? .zero : lids.loadUnaligned(fromByteOffset: i * width,
                                                                                as: SIMD8<Int16>.self))
                    }
                }
            }
        }

        func validate() throws {
            typealias Failure = CharacterNativePackage.PackageError
            let width = MemoryLayout<SIMD4<Int16>>.stride
            guard (1...Int(UInt16.max)).contains(vertexCount), data.count == vertexCount * StageFace.stride,
                  CharacterNativePackage.File.hash(data) == sha256 else { throw Failure.invalid("expression payload") }
            try data.withUnsafeBytes { raw in
                var extent = SIMD8<Float>.zero
                for i in 0..<(StageFace.vectorCount * vertexCount) {
                    let v = raw.loadUnaligned(fromByteOffset: i * width, as: SIMD4<Int16>.self)
                    guard v.w == 0 else { throw Failure.invalid("expression padding") }
                    let component = i % StageFace.vectorCount
                    extent[component] = max(extent[component], simd_length(SIMD4<Float>(v)))
                }
                let brow = id == "Sable eyebrows_0" || id.hasPrefix("Brush brow ")
                let skin = id == "Qingran complexion_0" || id == "Qingran complexion_1"
                guard skin == (closure != nil) else { throw Failure.invalid("eyelid chart") }
                try closure?.validate(count: vertexCount)
                guard extent[0] <= 6100, extent[1] <= 3200, extent[2] <= 17_000, extent[3] <= 15_000,
                      extent[4] <= 5000, extent[5] <= 8300, (extent[4] > 0) == id.hasPrefix("Qingran complexion_"),
                      extent[4] > 0 || extent[5] == 0,
                      (extent[0] > 0) == (brow || skin), (extent[2] > 0) == !brow,
                      extent[0] > 0 || extent[1] == 0, extent[2] > 0 || extent[3] == 0,
                      id != "Qingran complexion_0" || (extent[0] >= 2600 && extent[2] >= 8100 && extent[4] >= 3900)
                else { throw Failure.invalid("expression range \(id)") }
            }
        }
    }

    static let parts: Set<String> = [
        "Qingran complexion_0", "Qingran complexion_1", "Qingran complexion_2",
        "Brush brow R_0", "Brush brow L_0", "Sable eyebrows_0", "GumsTongue_0", "Teeth_0"
    ]

    init(_ record: Record, package: CharacterNativePackage, indices: Data, device: MTLDevice) throws {
        typealias Failure = CharacterNativePackage.PackageError
        guard record.vertexSHA256 == package.vertices.sha256,
              record.sections.count == Self.parts.count,
              Set(record.sections.map(\.id)) == Self.parts,
              (1...1_000_000).contains(package.vertexCount),
              indices.count == package.indexCount * 4 else { throw Failure.invalid("expression binding") }
        var table = [UInt16](repeating: 0, count: package.vertexCount)
        var data = [SIMD8<Int16>](repeating: .zero, count: Self.blocksPerTarget)
        for section in record.sections {
            try section.validate()
            let base = data.count / Self.blocksPerTarget
            guard let part = package.parts.first(where: { $0.id == section.id }),
                  part.indexStart >= 0, part.indexCount > 0, part.indexStart <= package.indexCount - part.indexCount,
                  section.firstVertex >= 0, section.firstVertex <= table.count - section.vertexCount,
                  base + section.vertexCount <= Int(UInt16.max) + 1 else {
                throw Failure.invalid("expression indices")
            }
            try indices.withUnsafeBytes { bytes in
                for i in part.indexStart..<(part.indexStart + part.indexCount) {
                    let index = Int(bytes.loadUnaligned(fromByteOffset: 4 * i, as: UInt32.self))
                    let relative = index - section.firstVertex
                    guard (0..<section.vertexCount).contains(relative) else {
                        throw Failure.invalid("foreign vertex in \(section.id)")
                    }
                    let slot = UInt16(relative + base)
                    guard table[index] == 0 || table[index] == slot else { throw Failure.invalid("expression overlap") }
                    table[index] = slot
                }
            }
            for i in 0..<section.vertexCount where Int(table[section.firstVertex + i]) != base + i {
                throw Failure.invalid("incomplete expression section")
            }
            section.appendTargets(to: &data)
        }
        guard let lookup = device.makeBuffer(bytes: table, length: table.count * MemoryLayout<UInt16>.stride),
              let payload = data.withUnsafeBytes({ bytes -> MTLBuffer? in
                  guard let raw = bytes.baseAddress else { return nil }
                  return device.makeBuffer(bytes: raw, length: bytes.count)
              }) else { throw Failure.invalid("GPU expression allocation") }
        slots = lookup
        targets = payload
    }
}
