"""Pose-space tailoring and contact-corrective hands for the flute performance."""
import math
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from hand_anatomy import hand_source, pose_hand, skin
from hand_topology import unit
from illustration_strands import curve
from workshop import material, mesh, tube, MAT
from flute_performance import AXIS, FRONT, DIGITS


def rest_bind(ob,rig,names,weights):
    # Undo the current skin transform before binding. At the photographed pose
    # the rendered surface then meets exactly the cuff, lip or tone hole used in fitting.
    pts=np.asarray([v.co[:] for v in ob.data.vertices]); mats=[]
    for name in names:
        bone=rig.pose.bones[name]
        mats.append(np.asarray(bone.matrix@bone.bone.matrix_local.inverted()))
    blended=np.einsum('nk,kij->nij',weights,np.array(mats))
    points=np.linalg.solve(blended[:,:3,:3],(pts-blended[:,:3,3])[:,:,None])[:,:,0]
    ob.data.vertices.foreach_set('co',points.astype('f').ravel());ob.data.update();ob.parent=rig
    for idx,name in enumerate(names):
        group=ob.vertex_groups.new(name=name)
        for i in np.flatnonzero(weights[:,idx]>.000001):group.add([int(i)],float(weights[i,idx]),'REPLACE')
    mod=ob.modifiers.new('Performance skin','ARMATURE');mod.object=rig
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)


def fabric(name,grid,slots,materials,inward=False):
    rows,n,_=grid.shape;faces=[]
    for j in range(rows-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    if inward:faces=[f[::-1] for f in faces]
    ob=mesh(name,grid.reshape(-1,3).tolist(),faces,materials[0],smooth=True)
    for m in materials[1:]:ob.data.materials.append(MAT[m])
    for f in ob.data.polygons:f.material_index=slots[f.index//n]
    return ob


def pose_to_world(rig,part,pts):
    p=rig.pose.bones[part];m=np.asarray(p.matrix@p.bone.matrix_local.inverted())
    return pts@m[:3,:3].T+m[:3,3]


def wrap(rig):
    theta=np.arange(88)*2*math.pi/88;s=np.sin(theta);c=np.cos(theta);front=np.maximum(c,0)
    # Collar circle dips at the sternum. Its outer rows run over the shoulder
    # into a continuous silk body; no body triangles are left behind the opening.
    def ring(w,depth,z,offset,fold=0):
        pleat=fold*(.56*np.sin(theta*9+.4)+.44*np.sin(theta*16-.8))
        return np.stack(((w+pleat)*s,offset-(depth+pleat)*c,np.broadcast_to(z,s.shape)),axis=1)
    top=ring(.066,.060,1.426-.109*front**2.6,-.028);top[:,1]-=.051*front**4
    shoulder=ring(.162,.104,1.381-.103*front**2.5,-.033,.001)
    rings=[(top*(1-t)+shoulder*t) for t in np.linspace(0,1,12)]
    slots=[3,2,2,2,1,1,2,1,0,0,0]
    for t in np.linspace(0,1,31)[1:]:
        w=np.interp(t,[0,.27,.55,.79,1],[.162,.166,.149,.130,.147])
        d=np.interp(t,[0,.25,.47,.79,1],[.104,.112,.108,.086,.094])
        z=(1.381-.103*front**2.5)*(1-t)+1.003*t
        rings.append(ring(w,d,z,-.033+.01*t,.002+t*.003))
        slots.append(0 if t<.70 else (3 if t>.94 else 4))
    grid=pose_to_world(rig,'chest',np.asarray(rings))
    ob=fabric('Wrapped ivory silk and jade sash',grid,slots,['Flute ivory','Glacier silk','Woven celadon','Midnight piping','Deep jade sash'],inward=True)
    rest_bind(ob,rig,['chest'],np.ones((len(ob.data.vertices),1)))
    # Broad, curved celadon front insert, tailored to the same chest.
    n=45;rows=28;vs=[];fs=[]
    for j,t in enumerate(np.linspace(0,1,rows)):
        w=.070+.035*t;z=1.27-.159*t
        # The front panel follows the chest ellipse and tucks under both lapels.
        for i,u in enumerate(np.linspace(-1,1,n)):
            x=.007+w*u
            y=-.037-(.115-.015*t)*math.sqrt(max(.01,1-(x/(.165-.024*t))**2))-.002
            vs.append((x,y,z+.006*u-.005*u*u))
            if i and j:
                k=j*n+i;fs.append((k-n-1,k-1,k,k-n))
    pts=pose_to_world(rig,'chest',np.array(vs));ob=mesh('Celadon chest wrap',pts.tolist(),fs,'Woven celadon',smooth=True)
    ob.data.materials.append(MAT['Glacier silk']);ob.data.materials.append(MAT['Midnight piping'])
    for f in ob.data.polygons:
        row=f.index//(n-1);f.material_index=2 if row in (0,5) else 1 if row<5 else 0
    rest_bind(ob,rig,['chest'],np.ones((len(vs),1)))


def sleeve(rig,side,wrist,inner=False):
    p=rig.pose.bones;shoulder=np.array(p['upperarm_'+side].head);elbow=np.array(p['forearm_'+side].head)
    if inner:
        controls=[elbow,elbow*.67+wrist*.33,elbow*.31+wrist*.69,wrist]
        widths=[.042,.038,.030,.024];sag=.002;name='Silk wrist inset '
    else:
        inward=unit(np.array(p['chest'].tail)-shoulder)
        controls=[shoulder+inward*.065,shoulder,(shoulder*.56+elbow*.44),elbow,
                  elbow*.70+wrist*.30,elbow*.37+wrist*.63]
        widths=[.048,.065,.073,.078,.068,.056];sag=.087;name='Falling outer sleeve '
    n=72;N=49;t=np.linspace(0,1,N);centers=curve(controls,N);tangent=np.gradient(centers,axis=0)
    th=np.arange(n)*2*math.pi/n
    rows=[];prior=unit(np.cross(tangent[0],np.array(FRONT)))
    for j,k in enumerate(t):
        axis=unit(tangent[j])
        across=unit(prior-axis*np.dot(axis,prior));prior=across;depth=unit(np.cross(axis,across))
        ray=np.cos(th)[:,None]*across+np.sin(th)[:,None]*depth
        r=np.interp(k,np.linspace(0,1,len(widths)),widths)
        folds=(.0017 if inner else .008)*(.63*np.cos(5*th+4*k)+.31*np.cos(9*th-5*k)+.25*np.sin(3*th+14*k))*(.24+.76*math.sin(k*math.pi*.72))
        pts=centers[j]+ray*(r+folds)[:,None]
        pts[:,2]-=sag*(.18+.82*np.clip(-ray[:,2],0,1))*(math.sin(k*math.pi*.73)**1.2)
        if not inner:
            # A wide Han sleeve hangs in a fold from shoulder to raised wrist.
            # Its lower seam keeps falling under gravity even as the arm bends up.
            trail=unit(np.array([-.75,.32,-.98]))
            fall_dir=unit(trail-axis*np.dot(trail,axis))
            hem=(.5+.5*ray@fall_dir)**2.4
            belly=math.sin(math.pi*k)**.95
            pts+=hem[:,None]*belly*(.20 if side=='R' else .155)*trail
            pts+=ray*(hem*.011*belly*np.sin(11*th+17*k))[:,None]
        rows.append(pts)
    # Turn the cuff under so it has a visible lining and a proper hem.
    rows.extend([centers[-1]+(rows[-1]-centers[-1])*scale-tangent[-1]*shift for scale,shift in [(.98,.21),(.90,.39),(.88,.65)]])
    slots=([0]*(N-2)+[1,2,1,1]) if inner else ([0]*(N-10)+[1,2]+[1]*6+[2,1,2,1])
    ob=fabric(name+side,np.asarray(rows),slots,['Flute ivory','Glacier silk','Midnight piping'])
    blend=np.clip((np.concatenate([t,[1,1,1]])-.45)/.34,0,1) if not inner else np.ones(N+3)
    weights=np.column_stack((1-blend,blend)).repeat(n,axis=0)
    rest_bind(ob,rig,['upperarm_'+side,'forearm_'+side],weights)


def musician_hand(rig,side,source,mouth):
    right=side=='R';direction=np.array(AXIS);up=unit(np.array([0,0,1])-direction*direction[2])
    viewer=unit(np.array(FRONT)-direction*np.dot(FRONT,direction)-up*np.dot(FRONT,up))
    center=.159 if right else .254;grip=mouth+direction*center
    # The basal knuckles sit behind the pipe. The middle joints arc above it,
    # the finger pads return to the upper wall, and the thumb opposes underneath.
    across=direction if right else -direction
    long=unit(up*.82+viewer*.57);normal=np.cross(across,long)
    axes=np.stack((across,long,-normal if right else normal))
    scale=.82;chain=source[2]*scale
    wrist=grip-up*.010-viewer*.008-chain[2,0]@axes
    targets=[]
    for i,rest in enumerate(chain):
        base=wrist+rest[0]@axes
        if i==0:
            contact=grip-across*.021-up*.011-viewer*.004
            targets.append(np.stack((base,base*.64+contact*.36-viewer*.005,contact-up*.007,contact)))
        else:
            stop=grip+across*np.dot(base-grip,across)
            targets.append(np.stack((base,stop+up*.024+viewer*.005,stop+up*.013+viewer*.016,
                                     stop+up*.002+viewer*.0125)))
    before=set(bpy.context.scene.objects)
    ob=pose_hand('Playing hand '+side,None,source,wrist,axes,targets,'QingranHand',scale)
    # Relative movement of each note is driven by the real digit and wrist bones.
    pts=source[0]*scale;dist=[]
    for finger in chain:
        a=finger[0];b=finger[-1];v=b-a
        d=pts-a-np.clip((pts-a)@v/np.dot(v,v),0,1)[:,None]*v;dist.append(np.linalg.norm(d,axis=1))
    weights=np.zeros((len(pts),6));weights[:,0]=1
    chosen=np.argmin(dist,axis=0);amount=np.clip((pts[:,1]-.072*scale)/(.038*scale),0,1)
    weights[:,0]-=amount;weights[np.arange(len(pts)),chosen+1]=amount
    rest_bind(ob,rig,['hand_'+side]+[digit+'_1_'+side for digit in DIGITS],weights)
    for plate in set(bpy.context.scene.objects)-before-{ob}:
        i=int(plate.name.split()[-1]);rest_bind(plate,rig,[DIGITS[i]+'_2_'+side],np.ones((len(plate.data.vertices),1)))
    return wrist


def fit(rig):
    collection=bpy.data.collections['LiQingran full body']
    for obj in list(collection.objects):
        if obj.get('group')=='outerRobe':
            bpy.data.objects.remove(obj,do_unlink=True)
        elif obj.get('group')=='body':
            bm=bmesh.new();bm.from_mesh(obj.data)
            covered=[f for f in bm.faces if (p:=f.calc_center_median()).z>.76 and
                     (p.z<1.307 or (abs(p.x)>.056 and p.z<1.39) or (abs(p.x)>.103 and p.z<1.437))]
            bmesh.ops.delete(bm,geom=covered,context='FACES');bm.to_mesh(obj.data);bm.free();obj.data.update()
    # The long lengths fall away from the instrument in the breeze at the bank.
    hair=bpy.data.objects['Qingran_hair'];a=np.array([v.co[:] for v in hair.data.vertices])
    t=np.clip((1.54-a[:,2])/.69,0,1)
    wave=.83+.23*np.sin(28*a[:,0]+11*a[:,1]+2.1*t)
    wind=unit(np.array([-.40,.91,.04]))
    a+=wind[None,:]*(.31*t**1.45*wave)[:,None]
    a[:,2]+=.056*t*t*(.65+.35*np.sin(31*a[:,0]))
    hair.data.vertices.foreach_set('co',a.astype('f').ravel());hair.data.update()
    for name,rgb,rough in [('Flute ivory',(.76,.74,.78),.79),('Glacier silk',(.28,.53,.58),.68),
                           ('Woven celadon',(.15,.37,.415),.70),('Midnight piping',(.049,.105,.128),.64),
                           ('Deep jade sash',(.044,.132,.145),.69)]:
        material(name,rgb,rough)
    ornaments=bpy.data.objects['Qingran_ornaments']
    bm=bmesh.new();bm.from_mesh(ornaments.data)
    carry={'BlackLacquer','InnerBoreDarkWood','BrushedSilver','TealSilk','Flute carrying cord'}
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if ornaments.data.materials[f.material_index].name in carry],context='FACES')
    pivot=Vector((.030,-.056,1.722))
    turn=Matrix.Rotation(-.31,3,'Y')@Matrix.Rotation(math.pi,3,'Z')
    for v in {v for f in bm.faces if ornaments.data.materials[f.material_index].name.startswith('Pin •') for v in f.verts}:
        v.co=pivot+turn@(v.co-pivot)
    bm.to_mesh(ornaments.data);bm.free();ornaments.data.update()
    for j in range(3):
        path=[(.031+.044*math.cos(t),-.038+.037*math.sin(t),1.730+j*.0028+.006*math.cos(t+.3)) for t in np.linspace(0,2*math.pi,65)]
        ob=tube('Celadon bun ribbon',path,.0033,'Glacier silk',n=9)
        pts=pose_to_world(rig,'head',np.array([v.co[:] for v in ob.data.vertices]))
        ob.data.vertices.foreach_set('co',pts.astype('f').ravel())
        rest_bind(ob,rig,['head'],np.ones((len(pts),1)))
    skin('QingranHand');source=hand_source();mouth=np.array(bpy.data.objects['FlutePerformance'].location)
    wrap(rig)
    for side in ['R','L']:
        wrist=musician_hand(rig,side,source,mouth)
        sleeve(rig,side,wrist);sleeve(rig,side,wrist,True)
