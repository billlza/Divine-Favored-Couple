"""Measured scene-building tools. All positions and profile dimensions are metres."""
from pathlib import Path
import math
import bpy
import bmesh
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
RES=ROOT/'Sources/DivineFavoredCoupleApp/Resources'
MAT={}


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    MAT.clear()


def material(name, rgb, rough=.65, metal=0., texture=None, emission=0):
    data=bpy.data.materials.new(name)
    p=data.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    data.diffuse_color=(*rgb,1)
    if texture:
        pic=bpy.data.images.load(str(RES/'CangyunWalk'/texture),check_existing=True)
        node=data.node_tree.nodes.new('ShaderNodeTexImage');node.image=pic
        data.node_tree.links.new(node.outputs['Color'],p.inputs['Base Color'])
        data['uv_meters']=.6 if 'wood' in texture else 1.45
    if emission:
        p.inputs['Emission Color'].default_value=(*rgb,1)
        p.inputs['Emission Strength'].default_value=emission
    MAT[name]=data
    return name


def palette():
    material('Timber',(.23,.12,.066),.64,texture='rough_wood_diff_2k.jpg')
    material('Plaster',(.52,.46,.36),.86,texture='worn_plaster_wall_diff_2k.jpg')
    material('Stone',(.19,.18,.16),.85,texture='rock_01_diff_2k.jpg')
    material('Bark',(.085,.05,.027),.89,texture='chinese_cedar_bark_diff_2k.jpg')
    for name,rgb,rough,metal in [
        ('Walnut',(.145,.073,.034),.52,0),('Oak',(.31,.18,.085),.66,0),
        ('Ink',(.021,.029,.031),.47,.08),('Rubber',(.019,.020,.020),.85,0),
        ('Nickel',(.35,.36,.34),.37,.78),('ScrapedEdge',(.51,.49,.43),.38,.72),
        ('Bronze',(.36,.23,.107),.39,.65),('Enamel',(.57,.63,.56),.27,.04),
        ('CeramicRim',(.19,.34,.35),.21,.13),('Paper',(.73,.66,.50),.87,0),
        ('Print',(.068,.058,.045),.83,0),('Wool',(.075,.077,.068),.93,0),
        ('Linen',(.30,.35,.29),.94,0),('Cord',(.33,.092,.055),.83,0),
        ('Skin',(.54,.324,.235),.50,0),('Nail',(.68,.42,.35),.39,0),
        ('Roof',(.28,.218,.119),.91,0),('Thatch',(.43,.34,.19),.92,0),
        ('Wetland',(.058,.094,.081),.87,0),('Water',(.081,.15,.17),.18,.24),
        ('Wolf',(.070,.078,.080),.91,0),('WolfMuzzle',(.121,.128,.123),.86,0)]:
        material(name,rgb,rough,metal)
    material('LampFilament',(1,.69,.30),.22,0,emission=3.8)
    material('WindowGlow',(.64,.43,.22),.7,0,emission=.7)
    material('Embers',(1,.24,.035),.75,0,emission=3)
    material('PhoneGlass',(.017,.028,.033),.23,.2)
    material('TVGlass',(.051,.091,.091),.19,.22)


def empty(name,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o)
    o.parent=parent;o.location=loc;o.empty_display_size=.06
    return o


def finish(o,name,loc,mat,parent=None):
    o.name=name;o.parent=parent;o.location=loc
    if mat:o.data.materials.append(MAT[mat])
    return o


def mesh(name,vs,faces,mat,parent=None,loc=(0,0,0),smooth=False):
    data=bpy.data.meshes.new(name);data.from_pydata(vs,[],faces);data.update()
    o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o)
    finish(o,name,loc,mat,parent)
    for poly in data.polygons:poly.use_smooth=smooth
    return o


def metric_uv(o):
    m=o.data;tile=m.materials[0].get('uv_meters')
    if not tile:return
    layer=m.uv_layers.active or m.uv_layers.new(name='Grain')
    for f in m.polygons:
        a=max(range(3),key=lambda i:abs(f.normal[i]))
        for li in f.loop_indices:
            p=m.vertices[m.loops[li].vertex_index].co
            coords=(p.y,p.z) if a==0 else ((p.x,p.z) if a==1 else (p.x,p.y))
            layer.data[li].uv=(coords[0]/tile+.11,coords[1]/tile+.23)


def box(name,loc,dims,mat,bevel=.0,parent=None):
    x,y,z=(a*.5 for a in dims)
    vs=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    o=mesh(name,vs,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,parent,loc)
    metric_uv(o)
    if bevel:
        mod=o.modifiers.new('Worn arrises','BEVEL');mod.width=bevel;mod.segments=3
        mod=o.modifiers.new('Face normals','WEIGHTED_NORMAL');mod.keep_sharp=True
    return o


def ellipsoid(name,loc,radii,mat,parent=None,segments=24,rings=14):
    vs=[(0,0,-radii[2])];faces=[]
    for j in range(1,rings):
        lat=-math.pi/2+math.pi*j/rings
        for k in range(segments):
            a=2*math.pi*k/segments
            vs.append((radii[0]*math.cos(lat)*math.cos(a),radii[1]*math.cos(lat)*math.sin(a),radii[2]*math.sin(lat)))
    vs.append((0,0,radii[2]));top=len(vs)-1
    for k in range(segments):
        q=(k+1)%segments;faces.append((0,1+q,1+k))
        for j in range(rings-2):
            i=1+j*segments;faces.append((i+k,i+q,i+q+segments,i+k+segments))
        i=1+(rings-2)*segments;faces.append((i+k,i+q,top))
    return mesh(name,vs,faces,mat,parent,loc,True)


def lathe(name,loc,profile,mat,parent=None,n=48):
    vs=[];faces=[]
    for r,h in profile:
        for i in range(n):
            a=2*math.pi*i/n;vs.append((r*math.cos(a),r*math.sin(a),h))
    for j in range(len(profile)-1):
        for i in range(n):
            k=j*n+i;q=j*n+(i+1)%n;faces.append((k,q,q+n,k+n))
    o=mesh(name,vs,faces,mat,parent,loc,True)
    return o


def tube(name,points,radii,mat,parent=None,n=10):
    points=[Vector(v) for v in points];vs=[];fs=[]
    for j,p in enumerate(points):
        axis=(points[min(j+1,len(points)-1)]-points[max(j-1,0)]).normalized()
        base=Vector((0,0,1)) if abs(axis.z)<.87 else Vector((0,1,0))
        u=axis.cross(base).normalized();v=axis.cross(u).normalized()
        r=radii[j] if isinstance(radii,list) else radii
        for k in range(n):
            angle=2*math.pi*k/n;vs.append(tuple(p+r*(math.cos(angle)*u+math.sin(angle)*v)))
        if j:
            for k in range(n):
                a=(j-1)*n+k;b=(j-1)*n+(k+1)%n;fs.append((a,b,b+n,a+n))
    fs.extend([tuple(reversed(range(n))),tuple(range((len(points)-1)*n,len(points)*n))])
    return mesh(name,vs,fs,mat,parent,smooth=True)


def rod(name,a,b,r,mat,parent=None):
    return tube(name,[a,b],r,mat,parent,12)


def textmesh(name,words,loc,size,mat,parent=None,flat=True):
    c=bpy.data.curves.new(name,'FONT');c.body=words;c.size=size;c.align_x='CENTER';c.align_y='CENTER'
    font=Path('/System/Library/Fonts/Supplemental/Songti.ttc')
    if font.exists(): c.font=bpy.data.fonts.load(str(font),check_existing=True)
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);o.parent=parent;o.location=loc
    c.materials.append(MAT[mat]);c.extrude=.00004
    if not flat:o.rotation_euler.x=math.pi/2
    dg=bpy.context.evaluated_depsgraph_get();data=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    matrix=o.matrix_local.copy();bpy.data.objects.remove(o,do_unlink=True)
    obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj);obj.parent=parent;obj.matrix_local=matrix
    return obj


def light(name,loc,target,power,rgb,size=1):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.color=rgb;data.shape='DISK';data.size=size
    o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o


def camera(name,eye,aim,focal):
    empty(name+'Eye',eye);empty(name+'Aim',aim)
    data=bpy.data.cameras.new(name);data.lens=focal;data.clip_start=.006
    o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o);o.location=eye
    o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()
    return o


def save_set(name,cam,actor_mark=None):
    from actor import export_usdz
    scene=bpy.context.scene;scene.camera=cam;scene.world=bpy.data.worlds.new('Rain and practicals')
    scene.world.color=(.11,.14,.17);scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
    scene.render.resolution_x=1440;scene.render.resolution_y=900;scene.render.resolution_percentage=100
    scene.view_settings.view_transform='AgX'
    export_usdz(name)
    if actor_mark is not None:
        with bpy.data.libraries.load(str(HERE/'Qingran_Performance.blend'),link=True) as (_,dst):
            dst.collections=['LiQingran full body']
        inst=empty('LiQingran',actor_mark);inst.instance_type='COLLECTION';inst.instance_collection=dst.collections[0]
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/(name+'.blend')),compress=True)
    # Linked character paths are relative, so the production scene opens as a folder on another Mac.
    if actor_mark is not None:
        for lib in bpy.data.libraries: lib.filepath=bpy.path.relpath(lib.filepath)
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/(name+'.blend')),compress=True)
