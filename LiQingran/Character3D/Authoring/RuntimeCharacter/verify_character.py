"""Independently reopen the delivered model and test the exported skin frames."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree


def neck_fit(head, body):
    """Compare each actual rim and its skin weights after reopening the source."""
    from character_neck import PORTRAIT_RIM, rim
    rings = []
    for obj in (head, body):
        bm = bmesh.new()
        try:
            bm.from_mesh(obj.data)
            contour = rim(bm, PORTRAIT_RIM)
            weights = bm.verts.layers.deform.active
            head_index = obj.vertex_groups['head'].index
            assert all(v[weights].get(head_index, 0) > .9999 for v in contour)
            rings.append([v.co.copy() for v in contour])
        finally:
            bm.free()
    assert len(rings[0]) == len(rings[1])
    tree = KDTree(len(rings[0]))
    for i, point in enumerate(rings[0]):
        tree.insert(point, i)
    tree.balance()
    distance = max(tree.find(p)[2] for p in rings[1])
    assert distance < .00001, distance
    return dict(rimVertices=len(rings[0]), maxSeparationMeters=distance)


def matrix(transform):
    x,y,z,w=transform['rotation']
    result=Quaternion((w,x,y,z)).to_matrix().to_4x4()
    result.translation=Vector(transform['translation'])
    return np.array(result,dtype=np.float32)


def verify(folder):
    manifest=json.loads((folder/'liqingran.native.json').read_text())
    for entry in [manifest[k] for k in ('vertices','indices','rig')]+manifest['textures']:
        data=(folder/entry['path']).read_bytes()
        assert len(data)==entry['sizeBytes']
        assert hashlib.sha256(data).hexdigest()==entry['sha256']
    source=folder/manifest['source']['file']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest['source']['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    group=bpy.data.collections['LiQingran full body']
    head=bpy.data.objects['LiQingran_FaceNeck']
    assert head in list(group.objects) and not head.hide_render
    assert all(not obj.hide_render for obj in group.objects)
    assert len(head.data.vertices)>10000
    assert len(bpy.data.objects['LiQingran_Rig'].data.bones)==60
    assert bpy.data.actions.get('LiQingran walking') and bpy.data.actions.get('LiQingran idle')
    assert not [i.filepath for i in bpy.data.images if i.source=='FILE' and i.packed_file is None]
    dtype=np.dtype({'names':['position','normal','joints','weights'],
        'formats':[('f4',3),('f4',3),('u4',4),('f4',4)],'offsets':[0,16,64,80],'itemsize':96})
    mesh=np.frombuffer((folder/manifest['vertices']['path']).read_bytes(),dtype=dtype)
    points=np.column_stack((mesh['position'],np.ones(len(mesh),dtype=np.float32)))
    indices=np.frombuffer((folder/manifest['indices']['path']).read_bytes(),dtype='<u4')
    assert indices.max()<len(mesh)
    assert np.isfinite(points).all() and np.allclose(mesh['weights'].sum(axis=1),1,atol=.0001)
    rig=json.loads((folder/manifest['rig']['path']).read_text())
    inverse=[np.array(b['inverseBind'],dtype=np.float32).reshape(4,4).T for b in rig['bones']]
    probes=[]
    for clip in rig['clips']:
        for frame in range(0,len(clip['frames']),max(1,int(clip['fps']/10))):
            worlds=[]
            for i,(bone,transform) in enumerate(zip(rig['bones'],clip['frames'][frame])):
                local=matrix(transform)
                worlds.append(local if bone['parent'] is None else worlds[bone['parent']]@local)
            skin=np.array([worlds[i]@inverse[i] for i in range(len(worlds))])
            deformed=np.zeros_like(points)
            for slot in range(4):
                deformed+=np.einsum('nij,nj->ni',skin[mesh['joints'][:,slot]],points)*mesh['weights'][:,slot,None]
            assert np.isfinite(deformed).all()
            low=deformed[:,:3].min(axis=0);high=deformed[:,:3].max(axis=0)
            assert -.008<low[1]<.015, (clip['name'],frame,low)
            assert 1.65<high[1]<1.9
            probes.append(dict(clip=clip['name'],frame=frame,minHeight=float(low[1]),maxHeight=float(high[1])))
    report=dict(source=source.name,vertexCount=len(mesh),triangles=len(indices)//3,bones=len(rig['bones']),
        checkedFrames=len(probes),footContact=probes,scope='Reopened DCC source, packed images, hashed native geometry and 10 Hz animation surfaces; visual likeness remains a review judgment.')
    if any(m['surface'] == 'eye' for m in manifest['materials']):
        report['neckFit'] = neck_fit(head, bpy.data.objects['LiQingran_ContinuousBody'])
    if manifest['schemaVersion'] >= 2:
        blink = head.data.shape_keys.key_blocks['Blink']
        assert blink.value == 0
        eye = next(i for i, mat in enumerate(head.data.materials) if mat.get('surface') == 'eye')
        ocular = sorted({i for p in head.data.polygons if p.material_index == eye for i in p.vertices})
        rest = np.array([head.data.vertices[i].co[:] for i in ocular])
        closed = np.array([blink.data[i].co[:] for i in ocular])
        center = (rest[:, 0].min() + rest[:, 0].max()) / 2
        gaps = []
        for side in (rest[:, 0] < center, rest[:, 0] >= center):
            x = rest[side, 0]
            band = side & (abs(rest[:, 0] - (x.max() + x.min()) / 2) < .0018)
            opened, shut = float(np.ptp(rest[band, 2])), float(np.ptp(closed[band, 2]))
            assert opened > .007 and shut < opened * .25, (opened, shut)
            gaps.append(dict(openMetres=opened, closedMetres=shut))
        stream = np.ndarray((len(mesh), 2), dtype='<f4', buffer=mesh, offset=56, strides=(96, 4))
        active = np.count_nonzero(np.linalg.norm(stream, axis=1) > .0001)
        assert active > len(ocular) and np.isfinite(stream).all() and np.max(np.abs(stream)) < .03
        report['lidMotion'] = dict(eyes=gaps, movingExportedVertices=int(active))
    (folder/'Verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print('VERIFIED_CHARACTER',len(mesh),len(probes),'frames',flush=True)


if __name__=='__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    parser=argparse.ArgumentParser();parser.add_argument('--folder',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);verify(args.folder.resolve())
