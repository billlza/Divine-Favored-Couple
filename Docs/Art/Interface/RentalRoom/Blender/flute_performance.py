"""Author the illustrated flute pose on the regular walking skeleton, in metres."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from workshop import empty, lathe, material, MAT
from illustration_face import positions
from portrait_globes import globes
from flute_bank import CAMERA_EYE, MUSICIAN_MARK

DIGITS=('thumb','index','middle','ring','pinky')
UP=Vector((0,0,1))
AXIS=Vector((.833,-.448,-.303)).normalized()
FRONT=Vector((-.42,-.907,.055)).normalized()


def lip_shape(head):
    base=positions(head.data.shape_keys.reference_key.data)
    weight=np.asarray([v.value for v in head.data.attributes['Lip surface weight'].data])
    weight/=weight.max()
    active=weight>.76
    center=np.average(base[active],axis=0,weights=weight[active])
    delta=base-center
    lip=head.shape_key_add(name='Embouchure')
    shaped=base.copy()
    shaped[:,0]-=.125*weight*delta[:,0]
    shaped[:,1]-=.0021*weight*np.exp(-(delta[:,0]/.019)**2)
    shaped[:,2]+=.0009*np.tanh(delta[:,2]/.002)*weight
    lip.data.foreach_set('co',shaped.astype('f').ravel())
    # The air edge touches the front of the lower lip at the drawn corner.
    return Vector((center[0]+.005,float(np.min(shaped[active,1]))-.0007,center[2]-.0005))


def flute_prop():
    material('Smoked bamboo',(.072,.035,.028),.37)
    material('Bamboo bore',(.012,.008,.006),.77)
    material('Dark ferrule',(.12,.129,.148),.36,.67)
    material('Thread winding',(.122,.071,.044),.65)
    parent=empty('FlutePerformance')
    n=72
    pipe=lathe('Hollow bamboo tube',(0,0,0),[(.00875,0),(.0102,.014),(.0091,.065),
        (.00865,.34),(.0082,.505),(.0064,.505),(.0064,.024),(.00645,0),(.00875,0)],'Smoked bamboo',parent,n)
    pipe.data.materials.append(MAT['Bamboo bore'])
    for poly in pipe.data.polygons:
        if 5<=poly.index//n<=7:poly.material_index=1
    # Subtract an actual opening in the upper wall of the bore at each stop.
    for i,dist in enumerate((.137,.158,.179,.233,.254,.275)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.0034 if i<3 else .0030,depth=.012)
        cutter=bpy.context.object;cutter.location=(.0086,0,dist);cutter.rotation_euler.y=math.pi/2
        mod=pipe.modifiers.new('Finger hole','BOOLEAN');mod.operation='DIFFERENCE';mod.object=cutter
        bpy.context.view_layer.objects.active=pipe;bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter,do_unlink=True)
    for dist,length,radius in [(0,.012,.0106),(.095,.009,.0100),(.317,.012,.0094),(.482,.022,.0090)]:
        lathe('Bound metal ferrule',(0,0,dist),[(radius-.0007,0),(radius,.0012),(radius,length-.0012),
              (radius-.0007,length),(radius-.0016,length),(radius-.0016,0),(radius-.0007,0)],'Dark ferrule',parent,n)
        for j in range(3):
            z=dist+.002+j*.0013
            lathe('Binding turn',(0,0,z),[(radius,0),(radius+.0002,.00025),(radius,.00050)],'Thread winding',parent,48)
    return parent


def frame(long,across):
    forward=long.normalized()
    right=(across-forward*across.dot(forward)).normalized()
    return Matrix((right,forward,right.cross(forward))).transposed()


class Pose:
    def __init__(self,rig):
        self.rig=rig;self.world={}
    def base(self,name):
        b=self.rig.data.bones[name]
        if b.parent is None:return b.matrix_local.copy()
        return self.matrix(b.parent.name)@b.parent.matrix_local.inverted()@b.matrix_local
    def matrix(self,name):
        if name not in self.world:self.world[name]=self.base(name)
        return self.world[name]
    def orientation(self,name,desired,at):
        ref=self.base(name);q=ref.to_quaternion().inverted()@desired
        pb=self.rig.pose.bones[name];pb.rotation_quaternion=q
        pb.keyframe_insert(data_path='rotation_quaternion',frame=at,group=name)
        self.world[name]=ref@q.to_matrix().to_4x4()
    def twist(self,name,axis,angle,at):
        self.orientation(name,Quaternion(axis,angle)@self.base(name).to_quaternion(),at)
    def aim(self,name,target,at):
        base=self.base(name);q=base.to_quaternion()
        self.orientation(name,(q@Vector((0,1,0))).rotation_difference((target-base.translation).normalized())@q,at)
    def two_links(self,first,second,target,pole,at):
        base=self.base(first).translation
        axis=(target-base).normalized();d=(target-base).length
        l1=self.rig.data.bones[first].length;l2=self.rig.data.bones[second].length
        reach=max(abs(l1-l2)+.0001,min(d,l1+l2-.0001))
        along=(l1*l1-l2*l2+reach*reach)/(2*reach)
        perpendicular=pole-axis*pole.dot(axis)
        elbow=base+axis*along+perpendicular.normalized()*math.sqrt(max(0,l1*l1-along*along))
        self.aim(first,elbow,at);self.aim(second,target,at)


def hand_phrase(pose,side,mouth,at,breath):
    right=side=='R'
    center=.161 if right else .253
    prefix=lambda n:n+'_'+side
    rig=pose.rig
    palm_axis=(UP*.89+FRONT*.36+AXIS*(.16 if right else -.12)).normalized()
    grip=mouth+AXIS*center
    hand=prefix('hand')
    hb=rig.data.bones[hand];middle=rig.data.bones[prefix('middle_0')]
    spread=rig.data.bones[prefix('pinky_0')].head_local-rig.data.bones[prefix('index_0')].head_local
    src=frame(middle.head_local-hb.head_local,spread)
    desired=frame(palm_axis,AXIS if right else -AXIS)@src.inverted()
    # Aim with the real offset from wrist joint to middle MCP in this hand.
    wrist=grip-UP*.051-FRONT*.004-desired@(middle.head_local-hb.head_local)
    pose.two_links(prefix('upperarm'),prefix('forearm'),wrist,
                   Vector((-.11 if right else .24,-.17,-.51)),at)
    pose.orientation(hand,desired.to_quaternion()@hb.matrix_local.to_quaternion(),at)
    for i,digit in enumerate(DIGITS):
        names=[prefix(digit+'_'+str(j)) for j in range(3)]
        base=pose.base(names[0]).translation
        along=(i-2)*(.019 if right else -.019)
        if i==0:
            target=grip-AXIS*.019-UP*.008-FRONT*.008
            pole=-FRONT
        else:
            lift=.004*max(0,breath)*int((i==2 and right) or (i==3 and not right))
            target=grip+AXIS*along+UP*(.006+lift)+FRONT*.006
            pole=UP+FRONT*.64
        last=rig.data.bones[names[2]].length
        direction=(-UP*.78+FRONT*.48).normalized() if i else (UP*.48+FRONT*.69).normalized()
        dip=target-direction*last
        pose.two_links(names[0],names[1],dip,pole,at)
        pose.aim(names[2],target,at)


def record(rig,head,contact):
    scene=bpy.context.scene
    for ob in [rig]+[o.data.shape_keys for o in scene.objects if o.type=='MESH' and o.data.shape_keys]:
        ob.animation_data_clear()
    for pb in rig.pose.bones:
        pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion();pb.location=(0,0,0)
    prop=flute_prop();prop.rotation_mode='QUATERNION'
    # Local +X runs over the finger holes; the pipe itself follows local +Z.
    radial=(UP-AXIS*AXIS.dot(UP)).normalized()
    prop.rotation_quaternion=Matrix((radial,AXIS.cross(radial),AXIS)).transposed().to_quaternion()
    for at in range(1,98,8):
        at=min(96,at);phase=2*math.pi*(at-1)/95;breath=math.sin(phase)
        pose=Pose(rig)
        pose.twist('root',UP,.78,at)
        pose.twist('chest',UP,.13,at)
        pose.twist('neck',UP,-.35,at)
        head_rot=Quaternion(UP,-.62) @ Quaternion((0,1,0),-.13) @ Quaternion((1,0,0),.14+.004*breath)
        pose.orientation('head',head_rot@pose.base('head').to_quaternion(),at)
        mouth=pose.matrix('head')@rig.data.bones['head'].matrix_local.inverted()@contact
        prop.location=mouth;prop.keyframe_insert(data_path='location',frame=at)
        for side in ['R','L']:hand_phrase(pose,side,mouth,at,breath)
    for ob in [o for o in scene.objects if o.type=='MESH' and o.data.shape_keys]:
        keys=ob.data.shape_keys.key_blocks
        if 'Embouchure' in keys:
            for at in [1,96]:
                keys['Embouchure'].value=1;keys['Embouchure'].keyframe_insert(data_path='value',frame=at)
        if 'Speak' in keys:keys['Speak'].value=0
        if 'Blink' in keys:
            for at,w in [(1,.30),(60,.31),(62,.98),(64,.92),(67,.31),(96,.30)]:
                keys['Blink'].value=w;keys['Blink'].keyframe_insert(data_path='value',frame=at)
    scene.frame_set(1)
    # Look just past the listener at the end of a phrase. Both eyes converge on
    # this single point beside the lens. The pose and camera share stage metres.
    head_bone=rig.pose.bones['head']
    deformation=rig.matrix_world @ head_bone.matrix @ head_bone.bone.matrix_local.inverted()
    listener=Vector(CAMERA_EYE)+Vector((.18,-.055,-.065))
    fixation=deformation.inverted() @ (listener-Vector(MUSICIAN_MARK))
    globes(head,fixation)
