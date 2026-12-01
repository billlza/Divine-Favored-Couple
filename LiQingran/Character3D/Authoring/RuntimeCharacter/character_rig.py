"""Anatomical armature, smooth skin weights and cyclic walk/idle animation."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from character_neck import PORTRAIT_RIM

CONVERSION=Matrix(((-1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1)))


def bind(objects, collection):
    armature=bpy.data.armatures.new('LiQingran anatomical rig')
    rig=bpy.data.objects.new('LiQingran_Rig',armature);collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig;rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    definitions=[]
    def bone(name,head,tail,parent=None):
        b=armature.edit_bones.new(name);b.head=head;b.tail=tail
        if parent:b.parent=armature.edit_bones[parent]
        definitions.append((name,head,tail,parent))
    bone('root',(0,0,1.03),(0,0,1.12))
    bone('spine',(0,0,1.12),(0,-.01,1.26),'root')
    bone('chest',(0,-.01,1.26),(0,-.018,1.39),'spine')
    bone('neck',(0,-.018,1.39),(0,-.022,1.47),'chest')
    bone('head',(0,-.022,1.47),(0,-.022,1.68),'neck')
    for side,label in ((1,'L'),(-1,'R')):
        def q(p):return (p[0]*side,p[1],p[2])
        bone('shoulder_'+label,q((.025,-.018,1.375)),q((.145,-.018,1.365)),'chest')
        bone('upperarm_'+label,q((.145,-.018,1.365)),q((.315,-.075,1.16)),'shoulder_'+label)
        bone('forearm_'+label,q((.315,-.075,1.16)),q((.437,-.17,1.02)),'upperarm_'+label)
        bone('hand_'+label,q((.437,-.17,1.02)),q((.478,-.2,.96)),'forearm_'+label)
        for i,finger in enumerate(('thumb','index','middle','ring','pinky')):
            start=Vector(q((.462+i*.006,-.19+(i-2)*.013,.985-i*.004)))
            for j in range(3):
                end=start+Vector(q((.009,-.006,-.016 if i else -.012)))
                bone(f'{finger}_{j}_{label}',start,end,'hand_'+label if j==0 else f'{finger}_{j-1}_{label}')
                start=end
        bone('thigh_'+label,q((.085,.006,.95)),q((.085,-.018,.51)),'root')
        bone('calf_'+label,q((.085,-.018,.51)),q((.085,.005,.095)),'thigh_'+label)
        bone('foot_'+label,q((.085,.005,.095)),q((.085,-.115,.038)),'calf_'+label)
        bone('toe_'+label,q((.085,-.115,.038)),q((.085,-.19,.026)),'foot_'+label)
    for i in range(3):bone(f'hair_{i}',(0,.10,1.5-i*.20),(0,.13,1.3-i*.20),'head' if i==0 else f'hair_{i-1}')
    for quadrant,(x,y) in enumerate(((.2,0),(-.2,0),(0,-.2),(0,.2))):
        bone(f'skirt_{quadrant}',(x*.5,y*.5,1.04),(x,y,.15),'root')
    for i in range(2):bone(f'sash_{i}',(.04*(-1 if i else 1),-.22,1.08),(.04*(-1 if i else 1),-.25,.47),'root')
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.select_set(False)
    for obj in objects:
        groups=[obj.vertex_groups.new(name=d[0]) for d in definitions]
        coords=np.array([v.co[:] for v in obj.data.vertices])
        values=weights(obj,coords,definitions)
        for vi,row in enumerate(values):
            for bi,w in row:
                if w>.0001:groups[bi].add([vi],float(w),'REPLACE')
        modifier=obj.modifiers.new('Anatomical skin binding','ARMATURE');modifier.object=rig
        obj.parent=rig
    return rig,definitions


def weights(obj,coords,definitions):
    ids={d[0]:i for i,d in enumerate(definitions)}
    group=obj['group'];result=[]
    for p in coords:
        x,y,z=p
        if obj.get('attachment')=='waist':row=[(ids['root'],1)]
        elif group == 'body' and z >= 1.399 and abs(x) < .135:
            t = min(1, (z - 1.399) / (PORTRAIT_RIM - 1.399))
            t = t * t * (3 - 2 * t)
            row = [(ids['neck'], 1 - t), (ids['head'], t)]
        elif group in ('hair','ornaments','face'):
            if group=='hair' and z<1.48:
                i=min(2,max(0,int((1.49-z)/.20)))
                t=min(.8,max(0,(1.49-z)*1.4))
                row=[(ids['head'],1-t),(ids[f'hair_{i}'],t)]
            else:row=[(ids['head'],1)]
        elif obj.name.startswith(('BlackSkirt','TealSash')):
            t=min(.85,max(0,(1.08-z)/.9))
            if obj.name.startswith('TealSash'):target=f'sash_{0 if x>0 else 1}'
            else:target=f'skirt_{0 if abs(x)>abs(y) and x>0 else 1 if abs(x)>abs(y) else 2 if y<0 else 3}'
            row=[(ids['root'],1-t),(ids[target],t)]
        elif obj.name.startswith(('BlackWaist','TealBow','TealWaist')):row=[(ids['root'],1)]
        else:
            # Anatomical distance weighting; garment sleeves follow the arm
            # chain while the long skirt remains a single draping surface.
            candidates=[]
            for i,(name,a,b,parent) in enumerate(definitions):
                if name.startswith(('hair','skirt','sash')):continue
                if group=='outerRobe':
                    if abs(x)<.15 and name not in ('root','spine','chest','neck'):continue
                    if abs(x)>=.15 and not name.endswith('_L' if x>0 else '_R'):continue
                    if any(name.startswith(f) for f in ('thumb','index','middle','ring','pinky','thigh','calf','foot','toe')):continue
                a=np.array(a);b=np.array(b);delta=b-a
                t=np.clip(np.dot(p-a,delta)/np.dot(delta,delta),0,1)
                distance=np.linalg.norm(p-a-t*delta)
                candidates.append((distance,i))
            selected=sorted(candidates)[:4]
            w=np.array([1/(d+.012)**4 for d,i in selected]);w/=w.sum()
            row=[(selected[i][1],float(w[i])) for i in range(len(w))]
        result.append(row)
    return result


def pose(rig,time,walking):
    for pb in rig.pose.bones:
        pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion();pb.location=(0,0,0)
    def rotate(name,axis,angle):
        pb=rig.pose.bones[name]
        orientation=pb.bone.matrix_local.to_quaternion()
        pb.rotation_quaternion=orientation.inverted()@Quaternion(Vector(axis),angle)@orientation
    phase=time*2*math.pi/1.0
    for side,label in ((1,'L'),(-1,'R')):
        rotate('upperarm_'+label,(0,1,0),side*.27)
        if walking:
            pb=rig.pose.bones['upperarm_'+label]
            orientation=pb.bone.matrix_local.to_quaternion()
            pb.rotation_quaternion=pb.rotation_quaternion@(orientation.inverted()@Quaternion(Vector((1,0,0)),side*.16*math.sin(phase))@orientation)
            rotate('thigh_'+label,(1,0,0),side*.24*math.sin(phase))
            rotate('calf_'+label,(1,0,0),-.33*max(0,-side*math.sin(phase)))
            rotate('foot_'+label,(1,0,0),.08*math.sin(phase)*side)
    rotate('chest',(0,0,1),(.009 if walking else .003)*math.sin(phase))
    for i in range(3):rotate(f'hair_{i}',(1,0,0),(.011 if walking else .003)*math.sin(phase-i*.5))
    for i in range(4):rotate(f'skirt_{i}',(1,0,0),.017*math.sin(phase+i*1.3) if walking else 0)
    for i in range(2):rotate(f'sash_{i}',(1,0,0),.026*math.sin(phase-.6-i*.6) if walking else 0)
    bpy.context.view_layer.update()
    # Derive the contact offset from the evaluated foot surfaces, including
    # slippers. One supporting foot remains on the floor throughout the loop.
    floor=1e9
    for child in rig.children:
        if child.name!='LiQingran_ContinuousBody' and not child.name.startswith('Embroidered slipper'):continue
        evaluated=child.evaluated_get(bpy.context.evaluated_depsgraph_get())
        values=np.empty(len(evaluated.data.vertices)*3,dtype=np.float32)
        evaluated.data.vertices.foreach_get('co',values)
        floor=min(floor,float(values.reshape(-1,3)[:,2].min()))
    if floor==1e9:raise ValueError('Foot contact surfaces missing')
    root=rig.pose.bones['root']
    root.location=root.bone.matrix_local.to_3x3().inverted()@Vector((0,0,.002-floor))
    bpy.context.view_layer.update()


def export_rig(rig,output):
    names=[b.name for b in rig.data.bones]
    def transform(matrix):
        loc,rot,scale=matrix.decompose()
        return dict(translation=list(loc),rotation=[rot.x,rot.y,rot.z,rot.w])
    bones=[]
    for b in rig.data.bones:
        world=CONVERSION@b.matrix_local@CONVERSION.inverted()
        parent=CONVERSION@b.parent.matrix_local@CONVERSION.inverted() if b.parent else Matrix.Identity(4)
        bones.append(dict(name=b.name,parent=names.index(b.parent.name) if b.parent else None,
            rest=transform(parent.inverted()@world),inverseBind=[v for column in world.inverted().transposed() for v in column]))
    clips=[]
    for name,walking,duration in [('idle',False,4.0),('walking',True,1.0)]:
        rig.animation_data_create()
        rig.animation_data.action=bpy.data.actions.new('LiQingran '+name)
        rig.animation_data.action.use_fake_user=True
        frames=[]
        for i in range(int(duration*30)):
            t=i/30
            pose(rig,t,walking)
            frame=[]
            for pb in rig.pose.bones:
                world=CONVERSION@pb.matrix@CONVERSION.inverted()
                parent=CONVERSION@pb.parent.matrix@CONVERSION.inverted() if pb.parent else Matrix.Identity(4)
                frame.append(transform(parent.inverted()@world))
                pb.keyframe_insert('rotation_quaternion',frame=i+1,group=name)
                pb.keyframe_insert('location',frame=i+1,group=name)
            frames.append(frame)
        clips.append(dict(name=name,fps=30,frames=frames))
    rig.animation_data.action=bpy.data.actions['LiQingran idle']
    pose(rig,0,False)
    return dict(bones=bones,clips=clips)
