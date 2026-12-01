"""Continuous tailored torso covering, cut at a curved V and bound to the spine."""
import math
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from illustration_strands import Shells,surface


def make_bodice(collection,rig,body,robe):
    for ob in list(collection.objects):
        if ob.name.startswith(('WhiteCollar_', 'Celadon collar stitching','Collar leaf ','InnerPanel_GrayTeal')):
            bpy.data.objects.remove(ob,do_unlink=True)
    def index(ob):
        return BVHTree.FromPolygons([v.co for v in ob.data.vertices],[p.vertices[:] for p in ob.data.polygons])
    # The rear collar crosses the seam between the torso and the neck mesh.
    neck=collection.objects['LiQingran_FaceNeck']
    trees=[index(body),index(neck),index(robe)]
    silk=surface('Woven ivory silk',(.68,.685,.715),.72,'cloth')
    pearl=surface('Collar piping',(.50,.52,.55),.64,'cloth')
    trim=surface('Collar stitch',(.32,.41,.43),.69,'cloth')
    size=96;rows=35
    angles=np.arange(size)*2*math.pi/size
    center=np.array([.002,-.028])
    ring=np.column_stack([np.sin(angles),-np.cos(angles)])
    grid=np.zeros((rows,size,3));raw=np.full((rows,size),np.nan)
    for i,(a,axis) in enumerate(zip(angles,ring)):
        front=max(math.cos(a),0)
        top=1.425-.116*front**3.2-.022*math.sin(a)**2
        for j,t in enumerate(np.linspace(0,1,rows)):
            z=top*(1-t)+1.067*t
            # A ray from the body's centre exits the continuous torso before reaching the sleeve.
            hits=[]
            for tree in trees:
                h=tree.ray_cast(Vector((*center,z)),Vector((*axis,0)))[0]
                if h is not None:
                    distance=float(np.dot(np.asarray(h[:2])-center,axis))
                    if .034<distance<.214:hits.append(distance)
            if hits:raw[j,i]=max(hits)+.009
            elif abs(axis[0])<.79:raise ValueError(f'Missing chest support at angle {a:.3f}, height {z:.3f}')
            grid[j,i,2]=z
    # The radial cut runs out through the sleeve at an open armhole. Bridge the
    # cloth between the nearest measured front and back scye points at that height.
    for row in raw:
        measured=np.flatnonzero(np.isfinite(row))
        if len(measured)<size*.61:raise ValueError('Insufficient torso circumference')
        row[:]=np.interp(np.arange(size),measured,row[measured],period=size)
    # The underarm intersects several sleeve folds. Fit the bodice to the
    # envelope of the torso instead of reproducing individual sleeve ridges.
    pad=np.pad(raw,((3,3),(0,0)),mode='edge')
    bands=np.lib.stride_tricks.sliding_window_view(pad,7,axis=0)
    relaxed=np.median(bands,axis=-1)
    for _ in range(24):
        vertical=np.pad(relaxed,((1,1),(0,0)),mode='edge')
        relaxed=.40*relaxed+.17*(np.roll(relaxed,1,1)+np.roll(relaxed,-1,1))+.13*(vertical[:-2]+vertical[2:])
    for j,t in enumerate(np.linspace(0,1,rows)):
        fold=(.0022+.0024*t)*(1+np.sin(angles*14+4.2*t))*.5
        front=np.clip((.84-abs(np.sin(angles)))/.34,0,1)
        sleeves=np.clip((abs(np.sin(angles))-.68)/.31,0,1)*np.clip((grid[j,:,2]-1.215)/.135,0,1)
        radii=relaxed[j]+.003+front*np.clip(raw[j]-relaxed[j],0,.0028)+fold-.024*sleeves
        grid[j,:,:2]=center[None,:]+ring*radii[:,None]
    vs=grid.reshape(-1,3).tolist();fs=[]
    for j in range(rows-1):
        for i in range(size):
            a=j*size+i;b=j*size+(i+1)%size
            fs.append((a,a+size,b+size,b))
    data=bpy.data.meshes.new('Silk bodice');data.from_pydata(vs,[],fs);data.update()
    ob=bpy.data.objects.new('Tailored wrap bodice',data);collection.objects.link(ob);ob.parent=rig
    ob['group']='outerRobe';data.materials.append(silk);data.polygons.foreach_set('use_smooth',[True]*len(fs))
    chest=ob.vertex_groups.new(name='chest');spine=ob.vertex_groups.new(name='spine')
    for i,v in enumerate(vs):
        weight=np.clip((v[2]-1.14)/.18,0,1)
        if weight:chest.add([i],float(weight),'REPLACE')
        if weight<1:spine.add([i],float(1-weight),'REPLACE')
    mod=ob.modifiers.new('Skin','ARMATURE');mod.object=rig
    # A genuine rounded selvage follows the cut rather than stepping from vertex to vertex.
    bound=Shells();seam=np.vstack([grid[0],grid[0,0]])
    bound.tube(seam,.0022,.0018,(0,-1,.2),0,9)
    line=np.vstack([grid[1],grid[1,0]])
    bound.tube(line,.00052,.00038,(0,-1,.2),1,7)
    bound.build(collection,rig,'Collar edge',[pearl,trim],'outerRobe',bone='chest')
    return ob
