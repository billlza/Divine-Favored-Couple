"""Reopen two editable actors and measure the same anatomical vertices in each."""
import argparse
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from illustration_face import FaceFrame,positions


def opened(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    c=bpy.data.collections['LiQingran full body']
    head=next(o for o in c.objects if o.name=='LiQingran_FaceNeck')
    body=next(o for o in c.objects if o.name.startswith('LiQingran_ContinuousBody'))
    basis=positions(head.data.shape_keys.key_blocks['Basis'].data)
    head.data.vertices.foreach_set('co',basis.astype('f').ravel())
    head.data.update()
    return head,body


def match_seam(head,body):
    mesh=positions(body.data.vertices)
    tree=KDTree(len(mesh))
    for i,p in enumerate(mesh):tree.insert(Vector(p),i)
    tree.balance()
    source=positions(head.data.vertices)
    rim=np.flatnonzero(abs(source[:,2]-1.422)<.000025)
    pairs=[(int(i),tree.find(Vector(source[i]))[1]) for i in rim]
    if len(pairs)<24:raise ValueError('Missing shared neck ring')
    return np.asarray(pairs)


def inspect(head,body,seam):
    ff=FaceFrame(head);p=positions(head.data.vertices);points=ff.local(p)
    lip=np.asarray([a.value for a in head.data.attributes['Lip surface weight'].data])
    marked=lip>.8*lip.max()
    centre=np.average(points[marked],axis=0,weights=lip[marked])
    ipd=float(ff.eyes[1,0]-ff.eyes[0,0])
    gaps=[]
    for frame in [1,15,28,40,68,96]:
        bpy.context.scene.frame_set(frame)
        dg=bpy.context.evaluated_depsgraph_get()
        hp=positions(head.evaluated_get(dg).data.vertices)[seam[:,0]]
        bp=positions(body.evaluated_get(dg).data.vertices)[seam[:,1]]
        gaps.append(round(float(np.linalg.norm(hp-bp,axis=1).max()*1000),4))
    return {'eye_opening_separation_mm':round(ipd*1000,3),
            'eye_line_to_lip_pigment_mm':round(float(-centre[2]*1000),3),
            'eye_line_to_lip_over_eye_spacing':round(float(-centre[2]/ipd),3),
            'neck_ring_samples':len(seam),'neck_frames':[1,15,28,40,68,96],'max_seam_mm_at_frames':gaps,
            'face_vertices':len(p),'face_shapes':list(head.data.shape_keys.key_blocks.keys()),
            'bones':len(head.parent.data.bones)}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--before',type=Path,required=True);parser.add_argument('--after',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    old,torso=opened(args.before);pairs=match_seam(old,torso)
    result={'before':inspect(old,torso,pairs)}
    new,torso=opened(args.after);result['after']=inspect(new,torso,pairs)
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print('REOPENED',json.dumps(result))

if __name__=='__main__':main()
