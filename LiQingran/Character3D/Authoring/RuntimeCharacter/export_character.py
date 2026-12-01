"""Export evaluated DCC surfaces, per-part materials and verified skin buffers."""
import hashlib
import json
import struct
from pathlib import Path
import bpy
from mathutils import Vector
from character_rig import CONVERSION


def digest(path):
    return dict(path=path.name,sizeBytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def export(objects,rig,animations,output,source,head_source='Reviewed November 12 fitted face'):
    vertices=bytearray();indices=bytearray();parts=[];materials=[];mat_ids={}
    names=[b.name for b in rig.data.bones]
    bounds=[Vector((1e9,1e9,1e9)),Vector((-1e9,-1e9,-1e9))]
    for obj in objects:
        mesh=obj.data;mesh.calc_loop_triangles()
        flow = mesh.attributes.get('Strand direction')
        cornea = mesh.attributes.get('Corneal normal')
        blink = mesh.shape_keys.key_blocks.get('Blink') if mesh.shape_keys else None
        uv=mesh.uv_layers.get('RuntimeUV') or mesh.uv_layers.active
        if any(mat.get('detailMap') for mat in mesh.materials):
            mesh.calc_tangents(uvmap=uv.name)
        for mi,mat in enumerate(mesh.materials):
            triangles=[t for t in mesh.loop_triangles if t.material_index==mi]
            if not triangles:continue
            if mat.name not in mat_ids:
                mid='material_'+str(len(materials));mat_ids[mat.name]=mid
                node=mat.node_tree.nodes.get('Principled BSDF')
                tex=next((n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.name != mat.get('detailMap')),None)
                color=list(node.inputs['Base Color'].default_value)[:3]
                materials.append(dict(id=mid,name=mat.name,color=[1,1,1] if obj['group']=='face' and tex else color,
                    roughness=float(node.inputs['Roughness'].default_value),metallic=float(node.inputs['Metallic'].default_value),
                    surface=mat.get('surface') or ('skin' if obj['group'] in ('face','body') else 'hair' if obj['group']=='hair' else 'cloth' if obj['group'] in ('innerRobe','outerRobe') else 'metal'),
                    albedo=tex.name if tex else None, detail=mat.get('detailMap')))
            start=len(indices)//4;cache={}
            for triangle in triangles:
                for li in triangle.loops:
                    loop=mesh.loops[li];v=mesh.vertices[loop.vertex_index]
                    texcoord=tuple(uv.data[li].uv) if uv else (v.co.x*20,v.co.z*20)
                    normal=loop.normal if hasattr(loop,'normal') else v.normal
                    if cornea and mat.get('surface') == 'eye':
                        normal = cornea.data[v.index].vector
                    detail_tangent = (*loop.tangent, loop.bitangent_sign) if mat.get('detailMap') else ()
                    key=(v.index,tuple(round(n,5) for n in normal),tuple(round(n,6) for n in texcoord),detail_tangent)
                    if key not in cache:
                        point=CONVERSION@v.co;norm=CONVERSION.to_3x3()@normal
                        for axis in range(3):
                            bounds[0][axis]=min(bounds[0][axis],point[axis]);bounds[1][axis]=max(bounds[1][axis],point[axis])
                        weighted=sorted([(names.index(obj.vertex_groups[g.group].name),g.weight) for g in v.groups if obj.vertex_groups[g.group].name in names],key=lambda p:-p[1])[:4]
                        if not weighted:raise ValueError('Unweighted vertex '+obj.name)
                        total=sum(w for i,w in weighted);bone=[i for i,w in weighted];weights=[w/total for i,w in weighted]
                        while len(bone)<4:bone.append(0);weights.append(0)
                        tangent=norm.cross(Vector((0,1,0)))
                        if flow:
                            strand = CONVERSION.to_3x3() @ flow.data[v.index].vector
                            tangent = strand - norm * strand.dot(norm)
                        if detail_tangent:
                            tangent = CONVERSION.to_3x3() @ Vector(detail_tangent[:3])
                        if tangent.length<.001:tangent=norm.cross(Vector((1,0,0)))
                        tangent.normalize()
                        lid = (blink.data[v.index].co - v.co) if blink else Vector((0, 0, 0))
                        cache[key]=len(vertices)//96
                        vertices.extend(struct.pack('<3ff3ff4f2f2f4I4f',*point,0,*norm,0,*tangent,detail_tangent[3] if detail_tangent else 1,*texcoord,lid.z,lid.y,*bone,*weights))
                    indices.extend(struct.pack('<I',cache[key]))
            parts.append(dict(id=obj.name+'_'+str(mi),group=obj['group'],material=mat_ids[mat.name],indexStart=start,indexCount=len(indices)//4-start))
    vp=output/'liqingran.vertices';vp.write_bytes(vertices)
    ip=output/'liqingran.indices';ip.write_bytes(indices)
    rp=output/'liqingran.rig.json';rp.write_text(json.dumps(animations,separators=(',',':')))
    textures=[]
    for name in sorted({m[k] for m in materials for k in ('albedo', 'detail') if m[k]}):textures.append(digest(output/name))
    manifest=dict(schemaVersion=2,format='dcc-skinned-v1',characterId='li_qingran',displayName='李清然',
        source=dict(file=source.name,sha256=hashlib.sha256(source.read_bytes()).hexdigest(),body='Continuous anatomical MPFB mesh',head=head_source,license='Licenses/BODY_LICENSE.ASSETS.md'),
        vertexStride=96,vertexCount=len(vertices)//96,indexCount=len(indices)//4,bounds=[list(v) for v in bounds],
        vertices=digest(vp),indices=digest(ip),rig=digest(rp),textures=textures,materials=materials,parts=parts)
    (output/'liqingran.native.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print('NATIVE_CHARACTER',manifest['vertexCount'],manifest['indexCount']//3,len(parts),'bounds',manifest['bounds'],flush=True)
    return manifest
