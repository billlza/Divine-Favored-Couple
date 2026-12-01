"""Assemble the reviewed face and continuous body in metres, preserving sources."""
from pathlib import Path
import math
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[4]
ART = ROOT / 'LiQingran/Character3D'
ASSEMBLY = ART / 'Authoring/Character/Candidates/LiQingran_CharacterAssembly_2026-09-06_04/LiQingran_CharacterAssembly_2026-09-06_04.blend'
PORTRAIT = ART / 'Deliverables/Likeness_2026-11-12/LiQingran_Likeness.blend'
HEAD = 'PhotoFit_Head_and_Clean_Shoulders'


def material(name, color, roughness=.55, metallic=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    node = mat.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value = (*color, 1)
    node.inputs['Roughness'].default_value = roughness
    node.inputs['Metallic'].default_value = metallic
    return mat


def mesh_copy(obj, name, destination, transform=Matrix.Identity(4)):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True,
                                         depsgraph=bpy.context.evaluated_depsgraph_get())
    mesh.transform(transform @ obj.matrix_world)
    result = bpy.data.objects.new(name, mesh)
    destination.objects.link(result)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    return result


def cut(obj, height, above):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
        dist=.00001, plane_co=(0,0,height), plane_no=(0,0,1),
        clear_outer=above, clear_inner=not above)
    # A plane cut can leave five-sided faces at the seam. Keep their boundary
    # but give the normal bake and native tangent frame the same triangulation.
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def assemble(scene, destination, output):
    """Keep the source portrait open for colour baking, then append clothes/body."""
    from character_hair import convert_groom, transfer_flow
    from portrait_detail import fit_eyes, add_features, add_blink
    from character_neck import PORTRAIT_RIM, TORSO_RIM, join
    originals=list(bpy.data.objects)
    head_source = bpy.data.objects[HEAD]
    from character_textures import bake_face
    face_texture, skin_surface = bake_face(head_source, output)
    transform = Matrix.Translation((.008,-.013,1.292)) @ Matrix.Rotation(.13,4,'Y') @ Matrix.Scale(.49,4)
    head = mesh_copy(head_source, 'LiQingran_FaceNeck', destination, transform)
    cut(head, PORTRAIT_RIM, above=False)
    head['group'] = 'face'
    head['texture'] = face_texture.name
    # Preserve the portrait's fitted eye polygons and UVs. The atlas contains
    # colour only; the corneal reflection must follow the moving light and view.
    complexion = material('Complexion', (.9, .7, .6), .48)
    cornea = material('Fitted eyes and tear film', (1, 1, 1), .19)
    cornea['surface'] = 'eye'
    eye_slots = [slot for slot, mat in enumerate(head.data.materials) if mat.name.startswith('Eyes •')]
    if len(eye_slots) != 1 or not any(p.material_index == eye_slots[0] for p in head.data.polygons):
        raise ValueError('Reviewed face has no unique fitted eye material')
    iris, contours = fit_eyes(head, eye_slots[0], output, transform)
    for mat, image in ((complexion, face_texture), (cornea, iris)):
        node = mat.node_tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        mat.node_tree.links.new(node.outputs['Color'], mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    for slot in range(len(head.data.materials)):
        head.data.materials[slot] = cornea if slot == eye_slots[0] else complexion
    from skin_surface import connect
    connect(complexion, skin_surface)
    add_features(head, transform, destination, contours)

    hair_collection=bpy.data.collections['Hair • scalp, fringe, knot and long strands']
    groom_sources=list(hair_collection.objects)+list(bpy.data.collections['Eyelashes seated along both fitted eyes'].objects)
    for source in groom_sources:
        if source.hide_render:continue
        if source.type == 'CURVES':
            obj=convert_groom(source,destination,transform)
        elif source.type=='MESH':
            obj=mesh_copy(source,source.name,destination,transform)
        else:continue
        obj['group']='hair'
        if source.name.startswith('Tapered upper and lower eyelash'):
            add_blink(obj, contours)
        if source.name.startswith(('Length fibers','Hanging hair')):
            for v in obj.data.vertices:
                t=max(0,min(1,(1.55-v.co.z)/.32))
                v.co.z-=.32*t*t*(3-2*t)
                # Draw the low hair behind the back and outside the robe.
                v.co.y=max(v.co.y, .13*t-.01)
        if source.type=='MESH':
            obj.data.materials.clear()
            obj.data.materials.append(material('Hair mass '+source.name,(.012,.009,.008),.39))
    transfer_flow(destination)
    for source in originals:
        if source.hide_render or source.type not in ('MESH','CURVE'):continue
        if source.name.startswith('Earring') or any(c.name=='Hairpin • cut silver and silk' for c in source.users_collection):
            obj=mesh_copy(source,source.name,destination,transform)
            obj['group']='ornaments'

    with bpy.data.libraries.load(str(ASSEMBLY),link=False) as (src, dst):
        names=['LiQingran_Body']+[n for n in src.objects if n.startswith(('White','Black','Teal','InnerPanel')) and 'Earring' not in n]
        dst.objects=names
    appended=list(dst.objects)
    for source in appended:
        scene.collection.objects.link(source)
    bpy.context.view_layer.update()
    for source in appended:
        if source.name=='LiQingran_Body':
            source.modifiers['SurfacePreview'].levels=1
            obj=mesh_copy(source,'LiQingran_ContinuousBody',destination)
            cut(obj, TORSO_RIM, above=True)
            skin_color = join(obj, head, face_texture)
            obj.data.materials.clear()
            obj.data.materials.append(material('Complexion body', skin_color, .48))
            obj['group']='body'
            shoes(obj,destination)
            cut(obj,.072,above=False)
        else:
            obj=mesh_copy(source,source.name,destination)
            obj['group']='innerRobe' if source.name.startswith(('Black','Teal','Inner')) else 'outerRobe'
        source.hide_render=True
        source.hide_set(True)
    embroidery(destination)
    flute(scene,destination)
    from character_textures import apply_silk
    apply_silk(list(destination.objects),output)
    for o in originals:
        o.hide_render=True
        o.hide_set(True)
    return list(destination.objects)


def flute(scene, collection):
    """Append the existing bored, fitted flute; carry it at the sash for walking."""
    source=ART/'Authoring/Accessories/LiQingran_BlackFlute_Study_2026-09-06_05.blend'
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        dst.collections=['BlackFlute']
    asset=dst.collections[0]
    scene.collection.children.link(asset)
    bpy.context.view_layer.update()
    transform=Matrix.Translation((.205,-.254,.76))@Matrix.Rotation(-1.36,4,'Y')
    for original in list(asset.all_objects):
        if original.type not in ('MESH','CURVE'):continue
        obj=mesh_copy(original,'Carried flute '+original.name,collection,transform)
        obj['group']='ornaments';obj['attachment']='waist'
    asset.hide_render=True;asset.hide_viewport=True
    from character_hair import tube
    cord=material('Flute carrying cord',(.065,.24,.26),.6)
    path=[(.19+.012*math.sin(math.pi*i/24),-.25,1.092-.12*i/24) for i in range(25)]
    obj=tube('Flute carrying cord',[path],.0014,collection,cord,5)
    obj['group']='ornaments';obj['attachment']='waist'


def shoes(body, collection):
    """Shells follow the anatomical feet; a sole closes each slipper underneath."""
    for side in (-1,1):
        mesh=body.data.copy()
        obj=bpy.data.objects.new('Embroidered slipper '+str(side),mesh)
        collection.objects.link(obj)
        bm=bmesh.new();bm.from_mesh(mesh)
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z>.108 or v.co.x*side<.015],context='VERTS')
        for v in bm.verts:
            v.co += v.normal*.003
            v.co.z=max(.008,v.co.z)
        holes=[e for e in bm.edges if e.is_boundary]
        bmesh.ops.holes_fill(bm,edges=holes,sides=0)
        bm.to_mesh(mesh);bm.free()
        mesh.materials.clear();mesh.materials.append(material('Ink silk slippers',(.018,.025,.029),.6))
        obj['group']='innerRobe'


def embroidery(collection):
    from character_hair import tube
    gold=material('Celadon embroidered silk',(.095,.32,.34),.6)
    # Two slim seams and small leaves run down the overlapping collar.
    for side in (-1,1):
        path=[]
        for i in range(55):
            t=i/54
            path.append((side*(.035+.05*t),-.074-.093*t,1.397-.26*t))
        obj=tube('Celadon collar stitching '+str(side),[path],.001,collection,gold,5)
        obj['group']='outerRobe'
        for j in range(11):
            t=.06+j*.078
            base=Vector((side*(.035+.05*t),-.074-.093*t,1.397-.26*t))
            leaf=[base+Vector((side*.004*math.sin(math.pi*k/8),-.0008,-.011*k/8)) for k in range(9)]
            obj=tube('Collar leaf '+str(side)+' '+str(j),[leaf],.00065,collection,gold,4)
            obj['group']='outerRobe'
