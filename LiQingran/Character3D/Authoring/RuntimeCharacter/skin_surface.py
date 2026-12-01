"""Bake the sculpt's tangent normals and varying lip/skin roughness into one linear map."""
import bpy
import numpy as np


def bake(source, uv_name, output):
    size = 2048
    normal = bpy.data.images.new('Skin normal bake', size, size, alpha=False, is_data=True)
    rough = bpy.data.images.new('Skin roughness bake', size, size, alpha=False, is_data=True)
    targets = []
    for mat in set(source.data.materials):
        tree = mat.node_tree
        target = tree.nodes.new('ShaderNodeTexImage')
        tree.nodes.active = target
        targets.append((tree, target))
    try:
        for kind, image in [('NORMAL', normal), ('ROUGHNESS', rough)]:
            for tree, node in targets:
                node.image = image
                tree.nodes.active = node
            bpy.ops.object.bake(type=kind, normal_space='TANGENT', uv_layer=uv_name, use_clear=True)
        values = np.empty(size * size * 4, np.float32)
        rough.pixels.foreach_get(values)
        roughness = values.reshape(-1, 4)[:, 0].copy()
        normal.pixels.foreach_get(values)
        values.reshape(-1, 4)[:, 2] = roughness
        image = bpy.data.images.new('liqingran_skin_surface.png', size, size, alpha=False, is_data=True)
        image.pixels.foreach_set(values)
        image.filepath_raw = str(output / image.name)
        image.file_format = 'PNG'
        image.save()
        image.pack()
        return image
    finally:
        for tree, node in targets:
            tree.nodes.remove(node)
        bpy.data.images.remove(normal)
        bpy.data.images.remove(rough)


def connect(mat, image):
    mat['detailMap'] = image.name
    tree = mat.node_tree
    shader = tree.nodes['Principled BSDF']
    texture = tree.nodes.new('ShaderNodeTexImage')
    texture.image = image
    channels = tree.nodes.new('ShaderNodeSeparateColor')
    tree.links.new(texture.outputs['Color'], channels.inputs[0])
    tree.links.new(channels.outputs['Blue'], shader.inputs['Roughness'])
    normal = tree.nodes.new('ShaderNodeCombineColor')
    tree.links.new(channels.outputs['Red'], normal.inputs['Red'])
    tree.links.new(channels.outputs['Green'], normal.inputs['Green'])
    normal.inputs['Blue'].default_value = 1
    tangent = tree.nodes.new('ShaderNodeNormalMap')
    tangent.uv_map = 'RuntimeUV'
    tree.links.new(normal.outputs[0], tangent.inputs['Color'])
    tree.links.new(tangent.outputs['Normal'], shader.inputs['Normal'])
