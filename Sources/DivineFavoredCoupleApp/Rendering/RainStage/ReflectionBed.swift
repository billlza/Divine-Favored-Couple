import SceneKit

/// SceneKit draws a planar image behind its mirror. A solid riverbed there
/// occludes the reflected geometry even if excluded from the reflection pass.
/// Keep only the part of the bed above the mirror within its finite extent.
struct ReflectionBed {
    let surfaces: [SCNMaterial]

    init(in set: RainSet, below mirror: SCNNode, names: [String], reflectionWarp: String? = nil) throws {
        guard let floor = mirror.geometry as? SCNFloor, floor.width > 0, floor.length > 0,
              abs(mirror.simdWorldUp.y - 1) < 0.0001 else {
            throw StageAssetError.missing("水平反射面")
        }
        // Clipping runs on world positions after the assembled set is placed.
        let unit = set.stage.metresPerUnit
        let centre = mirror.simdWorldPosition * unit
        let right = mirror.simdWorldRight
        let size = NSValue(scnVector4: SCNVector4(centre.x, centre.z, unit * Float(floor.width / 2),
                                                  unit * Float(floor.length / 2)))
        let axis = NSValue(scnVector3: SCNVector3(SIMD3(right.x, right.z, centre.y)))
        var clipped: [SCNMaterial] = []
        for name in names {
            // Several rocks use the same materials as the banks. Leave their surfaces independent.
            let nodes = set.scene.rootNode.childNodes { node, _ in node.geometry?.name == name }
            guard nodes.count == 1, let geometry = nodes.first?.geometry, !geometry.materials.isEmpty else {
                throw StageAssetError.missing(name)
            }
            geometry.materials = try geometry.materials.map { source in
                guard let material = source.copy() as? SCNMaterial, material.shaderModifiers?[.fragment] == nil else {
                    throw StageAssetError.missing("水底材质 " + name)
                }
                var modifiers = material.shaderModifiers ?? [:]
                if let reflectionWarp {
                    guard modifiers[.geometry] == nil else { throw StageAssetError.missing("倒影顶点材质 " + name) }
                    modifiers[.geometry] = reflectionWarp
                }
                modifiers[.fragment] = Self.clip
                material.shaderModifiers = modifiers
                material.setValue(size, forKey: "extentXZ")
                material.setValue(axis, forKey: "axisLevel")
                material.setValue(NSNumber(value: Float(1)), forKey: "exposeMirror")
                clipped.append(material)
                return material
            }
        }
        surfaces = clipped
    }

    func expose(_ enabled: Bool) {
        for material in surfaces {
            material.setValue(NSNumber(value: Float(enabled ? 1 : 0)), forKey: "exposeMirror")
        }
    }

    private static let clip = """
        #pragma arguments
        float4 extentXZ;
        float3 axisLevel;
        float exposeMirror;
        #pragma body
        float3 point = (scn_frame.inverseViewTransform * float4(_surface.position, 1.)).xyz;
        float2 delta = point.xz - extentXZ.xy;
        float2 local = float2(dot(delta, axisLevel.xy), dot(delta, float2(-axisLevel.y, axisLevel.x)));
        if (exposeMirror > .5 && point.y < axisLevel.z && all(abs(local) < extentXZ.zw)) discard_fragment();
        """
}
