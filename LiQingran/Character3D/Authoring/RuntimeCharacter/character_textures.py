"""Bake the reviewed face's diffuse colour, without lights or portrait planes."""
import bpy
import numpy as np


def bake_face(source, output):
    cached=output/'face_albedo.png'
    bpy.ops.object.select_all(action='DESELECT')
    source.hide_set(False);source.select_set(True)
    bpy.context.view_layer.objects.active=source
    # Pin unnamed source UVs before selecting the target atlas. Otherwise the
    # base skin samples unrelated islands around the eyebrows and lower lids.
    source_uv = source.data.uv_layers.active.name
    uv_nodes = []
    for mat in set(source.data.materials):
        tree = mat.node_tree
        implicit = [n for n in tree.nodes if n.type == 'TEX_IMAGE' and not n.inputs['Vector'].is_linked]
        if implicit:
            original = tree.nodes.new('ShaderNodeUVMap')
            original.uv_map = source_uv
            for node in implicit:
                tree.links.new(original.outputs['UV'], node.inputs['Vector'])
            uv_nodes.append((tree, original))
    uv=source.data.uv_layers.new(name='RuntimeUV')
    atlas_uv = uv.name
    source.data.uv_layers.active=uv
    uv.active_render=True
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.1,island_margin=.012)
    bpy.ops.object.mode_set(mode='OBJECT')
    image=bpy.data.images.new('face_albedo.png',width=4096,height=4096,alpha=False)
    replaced=[]
    for mat in set(source.data.materials):
        tree=mat.node_tree
        target=tree.nodes.new('ShaderNodeTexImage');target.image=image;tree.nodes.active=target
        principled=tree.nodes.get('Principled BSDF')
        surface=tree.nodes.get('Material Output').inputs['Surface']
        old=surface.links[0].from_socket
        color=principled.inputs['Base Color']
        emission=tree.nodes.new('ShaderNodeEmission')
        if color.is_linked:tree.links.new(color.links[0].from_socket,emission.inputs['Color'])
        else:emission.inputs['Color'].default_value=color.default_value
        tree.links.new(emission.outputs[0],surface)
        replaced.append((tree,surface,old,emission,target))
    scene=bpy.context.scene
    scene.render.engine='CYCLES';scene.cycles.samples=1
    scene.render.bake.margin=12
    bpy.ops.object.bake(type='EMIT',use_clear=True,uv_layer=atlas_uv)
    image.filepath_raw=str(cached);image.file_format='PNG';image.save();image.pack()
    for tree,surface,old,emission,target in replaced:
        tree.links.new(old,surface);tree.nodes.remove(emission);tree.nodes.remove(target)
    from skin_surface import bake
    detail = bake(source, atlas_uv, output)
    for tree, node in uv_nodes:
        tree.nodes.remove(node)
    return image, detail


def apply_silk(objects,output):
    from garment_pattern import apply as apply_patterns
    apply_patterns(objects, output)
    size=1024
    y,x=np.mgrid[:size,:size]
    warp=(np.cos(x*np.pi/2)*.015+np.cos(y*np.pi/3)*.012)
    grain=np.random.default_rng(117).normal(0,.003,(size,size))
    color=np.clip(.965+warp+grain,0,1)
    pixels=np.ones((size,size,4),dtype=np.float32);pixels[:,:,:3]=color[:,:,None]
    image=bpy.data.images.new('liqingran_silk_weave.png',width=size,height=size,alpha=False)
    image.pixels.foreach_set(pixels.ravel());image.file_format='PNG'
    image.filepath_raw=str(output/image.name);image.save();image.pack()
    used=set()
    for obj in objects:
        if obj.get('group') not in ('innerRobe','outerRobe'):continue
        for mat in obj.data.materials:
            if mat.name in used or mat.get('woven_pattern'):continue
            used.add(mat.name)
            tree=mat.node_tree;shader=tree.nodes.get('Principled BSDF')
            color=shader.inputs['Base Color'].default_value[:]
            image_node=tree.nodes.new('ShaderNodeTexImage');image_node.image=image
            multiply=tree.nodes.new('ShaderNodeMixRGB');multiply.blend_type='MULTIPLY'
            multiply.inputs[0].default_value=1;multiply.inputs[1].default_value=color
            tree.links.new(image_node.outputs['Color'],multiply.inputs[2])
            tree.links.new(multiply.outputs[0],shader.inputs['Base Color'])
