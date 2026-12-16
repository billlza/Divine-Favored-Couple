import SceneKit

/// SceneKit's USD reader drops normals on skinned blend shapes. Reattach the normals
/// evaluated on each sculpt in Blender, using the original position index channel.
struct ExpressionNormals {
    private struct Entry: Decodable { let points: Int; let offsets: [String: Int] }
    private let manifest: [String: Entry]
    private let data: Data

    enum Subject: String {
        case portrait = "expression_normals"
        case forest = "forest_normals"
    }

    init(bundle: Bundle, subject: Subject = .portrait) throws {
        guard let index = bundle.url(forResource: subject.rawValue, withExtension: "json", subdirectory: "RainStage"),
              let source = bundle.url(forResource: subject.rawValue, withExtension: "bin", subdirectory: "RainStage")
        else { throw StageAssetError.missing(subject.rawValue) }
        manifest = try JSONDecoder().decode([String: Entry].self, from: Data(contentsOf: index))
        data = try Data(contentsOf: source, options: .mappedIfSafe)
    }

    func install(on root: SCNNode) throws {
        var nodes: [SCNNode] = []
        root.enumerateChildNodes { node, _ in if node.morpher != nil { nodes.append(node) } }
        guard !nodes.isEmpty else { throw StageAssetError.missing("表情节点") }
        for node in nodes {
            guard let name = node.geometry?.name, let entry = manifest[name], let mesh = node.geometry,
                  let morpher = node.morpher, let skin = node.skinner else { throw StageAssetError.missing(node.name ?? "曲面") }
            let basis = try geometry(mesh, entry: entry, shape: "Basis")
            let shapes = try morpher.targets.map { try geometry($0, entry: entry, shape: $0.name ?? "") }
            skin.baseGeometry = basis
            node.geometry = basis
            morpher.targets = shapes
        }
    }

    private func geometry(_ source: SCNGeometry, entry: Entry, shape: String) throws -> SCNGeometry {
        // A nil channel list is SceneKit's single shared index stream.
        let channels = source.geometrySourceChannels ?? Array(repeating: 0, count: source.sources.count)
        guard let offset = entry.offsets[shape], let position = source.sources.firstIndex(where: { $0.semantic == .vertex }),
              channels.count == source.sources.count,
              (1...300_000).contains(entry.points), entry.points == source.sources[position].vectorCount,
              offset >= 0, offset <= data.count - entry.points*12 else { throw StageAssetError.missing(shape) }
        let normal = SCNGeometrySource(data: data, semantic: .normal, vectorCount: entry.points, usesFloatComponents: true,
                                       componentsPerVector: 3, bytesPerComponent: 4, dataOffset: offset, dataStride: 12)
        let indices = source.sources.indices.filter { source.sources[$0].semantic != .normal }
        let mesh = SCNGeometry(sources: indices.map { source.sources[$0] } + [normal], elements: source.elements,
                               sourceChannels: indices.map { channels[$0] } + [channels[position]])
        mesh.name = source.name
        mesh.materials = source.materials
        return mesh
    }
}
