"""Ivory silk folds, a black sash and the silver-and-jade ornament in the sword drawing."""
import math
import bmesh
import bpy
import numpy as np
from illustration_strands import Shells,surface,curve,SurfaceRay
from wrap_bodice import make_bodice


def dye_silk():
    # USD uses the connected colour map directly. Dye the actual weave so the
    # wrapped waist keeps its ink and celadon colours in both game renderers.
    y,x=np.mgrid[:256,:256]
    warp=.025*np.cos(2*np.pi*x/4)+.018*np.cos(2*np.pi*y/5.12)+.017*np.sin(2*np.pi*(x+y)/32)
    for original,name,srgb in [('Waist_BlackSilk','Waist',(.14,.139,.161)),
                                ('Sash_TealSilk','Ribbon',(.103,.41,.436)),
                                ('Skirt_BlackFabric','Skirt',(.154,.222,.246))]:
        mat=bpy.data.materials[original];tree=mat.node_tree;shader=tree.nodes['Principled BSDF']
        image=bpy.data.images.new('Qingran'+name+'Silk.png',256,256,alpha=False)
        rgba=np.ones((256,256,4),dtype='f');rgba[:,:,:3]=np.array(srgb)*(1+warp[:,:,None])
        image.pixels.foreach_set(rgba.ravel());image.file_format='PNG';image.pack()
        node=next((n for n in tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.name!=mat.get('detailMap')),None)
        if node is None:node=tree.nodes.new('ShaderNodeTexImage')
        node.image=image;tree.links.new(node.outputs['Color'],shader.inputs['Base Color'])
        shader.inputs['Base Color'].default_value=(1,1,1,1)


def finish_sleeves(robe, bodice):
    # The source garment is a single shell. The wrap replaces its front and
    # back down to the waist; keep the sleeve caps, side seams and lower drape.
    mesh = bmesh.new()
    try:
        mesh.from_mesh(robe.data)
        cut = [face for face in mesh.faces
               if (center := face.calc_center_median()).z > 1.079
               and abs(center.x) < .139]
        if not cut:
            raise ValueError('The wrap did not cover any original robe panels')
        bmesh.ops.delete(mesh, geom=cut, context='FACES')
        mesh.to_mesh(robe.data)
    finally:
        mesh.free()
    robe.data.materials[0] = bodice.data.materials[0]
    robe.data.update()


def tailor(collection,rig):
    dye_silk()
    shell=next(o for o in collection.objects if o.name.startswith('WhiteRobe_JoinedCloth') and o.get('group')=='outerRobe')
    mesh=shell.data
    points=np.asarray([v.co[:] for v in mesh.vertices]);normals=np.asarray([v.normal[:] for v in mesh.vertices])
    x,y,z=points.T;a=np.abs(x)
    # Cloth gathers at the elbow and loosens at the cuff. Displace the surface
    # along its existing normals so both the lining and the fabric keep their volume.
    arm=np.clip((a-.15)/.14,0,1)*np.clip((1.45-z)/.09,0,1)
    angle=np.arctan2(y+.08,z-(1.42-.75*a))
    pleat=(.0046*np.sin(68*a+3.6*angle)+.0028*np.sin(39*a-4.3*angle))*(.27+.73*np.sin(angle*.5)**2)
    mesh.vertices.foreach_set('co',(points+normals*(arm*pleat)[:,None]).astype('f').ravel());mesh.update()
    body=next(o for o in collection.objects if o.name.startswith('LiQingran_ContinuousBody'))
    bodice=make_bodice(collection,rig,body,shell)
    chest=SurfaceRay([shell,body,bodice])
    silk=surface('Moon white lapel',(.74,.74,.77),.77,'cloth')
    thread=surface('Silver selvedge',(.47,.50,.53),.64,'cloth')
    panels=Shells()
    for sign in [-1,1]:
        t=np.linspace(0,1,49)
        center=curve([(sign*.083,-.014,1.413),(sign*.072,-.040,1.382),
                      (sign*.040,-.071,1.325),(-sign*.013,-.102,1.247),(-sign*.072,-.112,1.139)],49)
        rows=[]
        for v in np.linspace(-1,1,11):
            c=center.copy()
            w=.014+.008*np.sin(t*np.pi)
            c[:,0]+=v*w;c[:,2]-=sign*v*w*.41
            ys=np.array([chest.front(x,z,fallback=y) for x,y,z in c])
            ys=np.convolve(np.pad(ys,(2,2),mode='edge'),[.10,.20,.40,.20,.10],mode='valid')
            c[:,1]=ys-.0033-(1-v*v)*.0026-(.0022 if sign>0 else 0)
            rows.append(c)
        grid=np.transpose(rows,(1,0,2))
        panels.fabric(grid,[0]*10,.0018)
        for i in (1,9):
            c=grid[:,i].copy();c[:,1]-=.0004
            panels.tube(c,.00052,.00030,(0,-1,0),1,7)
    lapels=panels.build(collection,rig,'Crossed silk lapels',[silk,thread,silk,silk,thread],'outerRobe',bone='chest')
    finish_sleeves(shell, bodice)
    spine=lapels.vertex_groups.new(name='spine')
    for i,v in enumerate(lapels.data.vertices):
        w=np.clip((1.32-v.co.z)/.20,0,1)*.76
        if w:
            spine.add([i],float(w),'REPLACE');lapels.vertex_groups['chest'].add([i],float(1-w),'REPLACE')
    waist=next(o for o in collection.objects if o.name.startswith('BlackWaistWrap') and o.get('group')=='innerRobe')
    wp=np.asarray([v.co[:] for v in waist.data.vertices])
    waistz=(wp[:,2].min()+wp[:,2].max())*.5
    plane=SurfaceRay([waist]);side=.132;front=plane.front(side,waistz,fallback=wp[:,1].min())-.013
    ink=surface('Braided charcoal silk',(.023,.022,.034),.76,'cloth')
    silver=surface('Engraved silver at waist',(.39,.44,.47),.35,'metal',.71)
    jade=surface('Peacock silk thread',(.022,.214,.234),.53,'cloth')
    gem=surface('Inlaid celadon',(.034,.30,.29),.24,'metal',.22)
    threads=Shells()
    for j in [-1,1]:
        t=np.linspace(0,1,31)
        c=curve([(side-.041*j,front+.013,waistz+.014),(side-.029*j,front-.005,waistz-.017),
                 (side-.010*j,front-.008,waistz-.043),(side,front-.006,waistz-.047)],31)
        threads.tube(c,.00165+.00045*np.sin(t*np.pi),.00115,(0,-1,0),0,9)
    center=(side,front-.007,waistz-.065)
    for radius,width,slot in [(.018,.0020,1),(.0141,.0010,1),(.0094,.00125,3)]:
        t=np.linspace(0,2*math.pi,49)
        c=np.column_stack([center[0]+radius*np.cos(t),center[1]+.0018*np.sin(t),center[2]+radius*np.sin(t)])
        threads.tube(c,width,width*.74,(0,-1,0),slot,9)
    for j in range(5):
        a=j*2*math.pi/5; t=np.linspace(0,2*math.pi,25)
        rr=.006+.005*np.cos(t)
        c=np.column_stack([center[0]+rr*np.cos(a)-.0033*np.sin(t)*np.sin(a),
                          center[1]-.0012+0*t,center[2]+rr*np.sin(a)+.0033*np.sin(t)*np.cos(a)])
        threads.tube(c,.00090,.00055,(0,-1,0),1,8)
    for j in range(5):
        c=curve([(side,front-.006,waistz-.083),(side+.001*j,front-.004,waistz-.094),
                 (side+.004*(j-2),front+.002,waistz-.128-.004*math.cos(j))],18)
        width=np.linspace(.00125,.00020,18)
        threads.tube(c,width,width*.60,(0,-1,0),2,8)
    threads.build(collection,rig,'Jade cord and silver waist medallion',[ink,silver,jade,gem],'ornaments',bone='root')
