"""Pose the original anatomical phalanges and seat curved nail plates in the skin."""
import json
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from hand_topology import HERE, hand_source, unit
from workshop import MAT, material, mesh, tube


def skin(prefix='ChenHand'):
    name=prefix+' skin'
    material(name,(.59,.39,.35),.71)
    material(prefix+' nail',(.67,.44,.416) if prefix=='ChenHand' else (.83,.65,.64),.53)
    material(prefix+' nail tip',(.74,.58,.54) if prefix=='ChenHand' else (.87,.76,.73),.64)
    mat=MAT[name];bs=mat.node_tree.nodes['Principled BSDF'];bs.inputs['Specular IOR Level'].default_value=.24
    def texture(kind):
        node=mat.node_tree.nodes.new('ShaderNodeTexImage')
        node.image=bpy.data.images.load(str(HERE/(prefix+kind+'.png')),check_existing=True)
        node.image.pack();return node
    mat.node_tree.links.new(texture('Albedo').outputs['Color'],bs.inputs['Base Color'])
    detail=texture('Detail');detail.image.colorspace_settings.name='Non-Color'
    normal=mat.node_tree.nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.42
    mat.node_tree.links.new(detail.outputs['Color'],normal.inputs['Color'])
    mat.node_tree.links.new(normal.outputs['Normal'],bs.inputs['Normal'])


def retarget(points,rest_chains,targets,wrist,axes):
    initial=wrist+points@axes;sums=np.zeros_like(initial);total=np.zeros(len(points));nearest=np.full(len(points),np.inf)
    for chain,target in zip(rest_chains,targets):
        for j in range(3):
            a,b=chain[j:j+2];start,end=target[j:j+2]
            along=b-a;u=np.clip((points-a)@along/np.dot(along,along),0,1)
            residual=points-a-u[:,None]*along
            dist=np.linalg.norm(residual,axis=1)
            rotate=Vector(along@axes).rotation_difference(Vector(end-start)).to_matrix()
            posed=start+u[:,None]*(end-start)+(residual@axes)@np.asarray(rotate).T
            weight=(dist*dist+.003**2)**-3.0
            sums+=posed*weight[:,None];total+=weight;nearest=np.minimum(nearest,dist)
    thumb=np.clip((-points[:,0]-.013)/.023,0,1)
    blend=np.clip((points[:,1]-(.080-.051*thumb))/.020,0,1)*np.clip((.028-nearest)/.013,0,1)
    return initial+(sums/total[:,None]-initial)*blend[:,None]


def fitted_nail(tree,chain,index):
    distal=unit(chain[-1]-chain[-2])
    dorsal=np.array([-.63,0.,-.78]) if index==0 else np.array([0.,0.,-1.])
    dorsal=unit(dorsal-distal*np.dot(distal,dorsal));across=unit(np.cross(distal,dorsal))
    center=chain[-1]-(.0072 if index==0 else .0048)*distal
    width,length=(.0061,.0074) if index==0 else (.0043,.0057)
    points=[];polys=[];rings=7;count=28
    for j in range(rings+1):
        t=max(.004,j/rings)
        for k in range(count):
            a=2*math.pi*k/count
            p=center+distal*t*length*math.cos(a)+across*t*width*math.sin(a)*(.93+.07*math.cos(a))
            hit=tree.ray_cast(Vector(p+dorsal*.027),Vector(-dorsal),.055)[0]
            if hit is None:
                hit,_,_,distance=tree.find_nearest(Vector(p+dorsal*.003))
                if hit is None or distance>.012:raise ValueError('Missing distal skin for nail '+str(index))
            points.append(np.asarray(hit)+dorsal*(.00019+.00049*(1-t*t)))
            if j:
                a0=(j-1)*count+k;b0=(j-1)*count+(k+1)%count
                polys.append((a0,b0,b0+count,a0+count))
    return np.asarray(points),polys,rings,count


def pose_hand(name,parent,source,wrist,axes,targets,prefix,scale=1):
    rest,faces,fingers,source_uv=source
    rest=rest*scale;fingers=fingers*scale
    def deform(points):return retarget(points,fingers,targets,wrist,axes)
    vs=deform(rest);flip=np.linalg.det(axes)<0
    polys=[f[::-1] for f in faces] if flip else faces
    ob=mesh(name,vs.tolist(),polys,prefix+' skin',parent,smooth=True)
    bounds=json.loads((HERE/'HandUV.json').read_text())
    uv=(source_uv-np.array(bounds['min']))/(np.array(bounds['max'])-bounds['min'])
    if flip:uv=uv[:,::-1,:]
    ob.data.uv_layers.new(name='Hand atlas').data.foreach_set('uv',uv.astype('f').ravel())
    sub=ob.modifiers.new('Anatomical smoothing','SUBSURF');sub.levels=2;sub.render_levels=2
    tree=BVHTree.FromPolygons([Vector(p) for p in rest],faces)
    final=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    outer=BVHTree.FromPolygons([v.co.copy() for v in final.vertices],[p.vertices[:] for p in final.polygons])
    for i,chain in enumerate(fingers):
        pts,fs,rings,count=fitted_nail(tree,chain,i)
        points=deform(pts)
        outward=[]
        for j,point in enumerate(points):
            hit,normal,_,distance=outer.find_nearest(Vector(point))
            if hit is None or distance>.010:raise ValueError('Nail left its finger on '+name)
            t=(j//count)/rings;points[j]=np.array(hit)+np.array(normal)*(.00022+.00038*(1-t*t))
            outward.append(np.array(normal))
        face=fs[len(fs)//2];a,b,c=points[list(face[:3])]
        if np.dot(np.cross(b-a,c-a),outward[face[0]])<0:fs=[f[::-1] for f in fs]
        plate=mesh(name+' nail '+str(i),points.tolist(),fs,prefix+' nail',parent,smooth=True)
        plate.data.materials.append(MAT[prefix+' nail tip'])
        for poly in plate.data.polygons:
            if poly.index//count==rings-1 and math.cos(2*math.pi*(poly.index%count)/count)>.76:poly.material_index=1
    return ob


def grip(side,parent,source):
    long=unit(np.array([-.36,.929,-.075]))
    across=np.array([.43,.11,-.897]);across=unit(across-long*np.dot(across,long))
    axes=np.stack((across,long,-np.cross(across,long)))
    wrist=np.array([.137,-.063,-.018])
    guides=[
        [(.096,-.029,.002),(.080,-.018,.011),(.062,-.010,.0068)],
        [(.096,.041,-.002),(.084,.046,-.003),(.069,.041,-.0057)],
        [(.096,.031,-.020),(.080,.031,-.016),(.062,.026,-.009)],
        [(.101,.014,-.037),(.086,.014,-.023),(.068,.010,-.012)],
        [(.103,-.004,-.044),(.093,-.009,-.031),(.081,-.009,-.015)]]
    mirror=np.array([side,1,1])
    targets=[np.vstack((wrist+chain[0]@axes,guide))*mirror for chain,guide in zip(source[2],guides)]
    pose_hand('RightGrip' if side>0 else 'LeftGrip',parent,source,wrist*mirror,axes*mirror,targets,'ChenHand')
    pts=np.array([[.153,-.102,-.015],[.167,-.126,-.020],[.202,-.178,-.037],[.245,-.215,-.048]])*mirror
    tube('Knitted sleeve',pts.tolist(),[.032,.036,.043,.050],'Wool',parent,48)
