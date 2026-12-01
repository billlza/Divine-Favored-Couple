/// Count distinct colour triples in the sampled BGRA pixels. Alpha does not contribute.
func sampledColorCount(in bgra: [UInt8], byteStride: Int) -> Int {
    var colors = Set<SIMD3<UInt8>>()
    for offset in stride(from: 0, to: bgra.count - 4, by: byteStride) {
        colors.insert(SIMD3(bgra[offset], bgra[offset + 1], bgra[offset + 2]))
    }
    return colors.count
}
