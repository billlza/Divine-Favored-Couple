"""Refine the fitted portrait in the common skinned rest mesh. Lengths are metres."""
from pathlib import Path
import sys
import numpy as np
import bpy

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'LiQingran/Character3D/Authoring/RuntimeCharacter'))
from portrait_reference import PortraitRelief, lid_rings
from character_neck import PORTRAIT_RIM, TORSO_RIM


def smooth(a, b, value):
    t=np.clip((value-a)/(b-a),0,1)
    return t*t*(3-2*t)


def gaussian(x, z, cx, cz, w, h):
    return np.exp(-((x-cx)/w)**2-((z-cz)/h)**2)


def positions(block):
    out=np.empty(len(block)*3,np.float32)
    block.foreach_get('co',out)
    return out.reshape((-1,3))


class FaceFrame:
    def __init__(self, head):
        self.relief=PortraitRelief(head)
        self.rings=lid_rings(head)
        centers=np.asarray([(u.mean(0)+l.mean(0))*.5 for u,l in self.rings])
        self.origin=centers.mean(0)
        right=centers[1]-centers[0];right/=np.linalg.norm(right)
        forward=np.cross(right,[0,0,1]);forward/=np.linalg.norm(forward)
        self.axes=np.asarray([right,forward,np.cross(forward,right)])
        self.eyes=self.local(centers)

    def local(self, xyz):
        return (xyz-self.origin) @ self.axes.T

    def world(self, local):
        return local @ self.axes+self.origin

    def lid_folds(self, x, z):
        crease=np.zeros_like(x); cushion=np.zeros_like(x)
        for upper,lower in self.rings:
            upper=self.local(upper); lower=self.local(lower)
            upper=upper[np.argsort(upper[:,0])]; lower=lower[np.argsort(lower[:,0])]
            u=(x-upper[0,0])/(upper[-1,0]-upper[0,0])
            arch=np.sin(np.pi*np.clip(u,0,1))
            above=z-np.interp(x,upper[:,0],upper[:,2])
            below=np.interp(x,lower[:,0],lower[:,2])-z
            crease+=arch*np.exp(-((above-.0022-.0038*arch)/.0021)**2)
            cushion+=arch*(np.exp(-((above-.0015)/.0022)**2)+.60*np.exp(-((below-.002)/.0031)**2))
        return crease,cushion

    def shaped(self, xyz):
        local = self.local(np.asarray(xyz, dtype=np.float64))
        x, depth, z = local.T
        front = smooth(-.045, -.009, depth)
        # Keep the fitted portrait's eye-to-mouth distance, malar planes and neck rim.
        # Narrow just the soft tissue of the tip, leaving the nasal bridge in relief.
        tip = gaussian(x, z, 0, -.044, .014, .014) * front
        cheeks = gaussian(abs(x), z, .046, -.030, .032, .023) * front
        lip = gaussian(x, z, 0, -.075, .023, .011) * front
        fitted = local.copy()
        fitted[:, 0] -= .09 * x * tip
        fitted[:, 1] += .0011 * cheeks - .0024 * tip + .0009 * lip
        # The original front fit has strong depth ridges beside the nasal tip.
        # Blend just the nose and its wings into a continuous bridge-to-alar surface.
        bridge = .0105 + .014*gaussian(x,z,0,-.040,.013,.014) + .008*gaussian(x,z,0,-.012,.010,.036)
        bridge += .0032*gaussian(abs(x),z,.011,-.044,.008,.007)
        nasal = .74*gaussian(x,z,0,-.039,.031,.028)*front
        fitted[:,1] += nasal*(bridge-fitted[:,1])
        crease,cushion=self.lid_folds(x,z)
        fitted[:,1] += front*(.0018*cushion-.0014*crease)
        for eye_x, _, eye_z in self.eyes:
            dx, dz = x - eye_x, z - eye_z
            orbit = np.exp(-(dx/.029)**2 - (dz/.024)**2) * front
            fitted[:, 2] += .045 * dz * orbit
        points=self.world(fitted)
        above_neck = smooth(1.432, 1.454, points[:, 2])
        return self.relief.apply(points, smooth(-.075, -.024, depth) * above_neck,
                                 smooth(-.159, -.063, depth) * above_neck)

    def refit(self, obj):
        old=positions(obj.data.vertices)
        if obj.data.shape_keys:
            keys=[(block,positions(block.data)) for block in obj.data.shape_keys.key_blocks]
            for block,coords in keys:
                dest=self.shaped(coords)
                block.data.foreach_set('co',dest.astype('f').ravel())
        # The raw bind mesh and the Basis key are separate Blender arrays.
        # Both the USD and Metal exporters must see the same rest positions.
        obj.data.vertices.foreach_set('co',self.shaped(old).astype('f').ravel())
        obj.data.update()
        return old


def continue_neck(points, torso):
    """Continue the torso tangent across the join, fading out below the jaw."""
    ring=torso[np.abs(torso[:,2]-PORTRAIT_RIM)<.000025]
    previous_height=TORSO_RIM+.70*(PORTRAIT_RIM-TORSO_RIM)
    lower=torso[np.abs(torso[:,2]-previous_height)<.000025]
    if len(ring)<24 or len(lower)!=len(ring):
        raise ValueError('Missing matching upper neck rings')
    center=ring[:,:2].mean(0)
    def radii(loop,angle):
        delta=loop[:,:2]-center
        return np.interp(angle,np.arctan2(delta[:,1],delta[:,0]),np.linalg.norm(delta,axis=1),period=2*np.pi)
    height=points[:,2]-PORTRAIT_RIM
    use=(height>.000025)&(height<.015)
    delta=points[use,:2]-center
    radius=np.linalg.norm(delta,axis=1);angle=np.arctan2(delta[:,1],delta[:,0])
    at_seam=radii(ring,angle)
    slope=(at_seam-radii(lower,angle))/(PORTRAIT_RIM-previous_height)
    # Work on the neck wall only. The front of the chin overlaps these heights
    # but can be several centimetres in front of the collar contour.
    to_wall=at_seam+height[use]*slope-radius
    on_neck=1-smooth(.007,.019,np.abs(to_wall))
    offset=to_wall*on_neck*(1-smooth(0,.015,height[use]))
    points[use,:2]+=delta*(offset/np.maximum(radius,1e-8))[:,None]


def sculpt(head, collection):
    frame=FaceFrame(head)
    rest=frame.refit(head)
    # Relax the lower convex surface without touching the eyelid seam, lip line or cut rim.
    base=head.data.shape_keys.key_blocks['Basis']
    before=positions(base.data);pts=before.copy()
    edges=np.array([e.vertices[:] for e in head.data.edges])
    left,right=np.concatenate([edges,edges[:,::-1]]).T
    count=np.bincount(left,minlength=len(pts)); loc=frame.local(rest); x,d,z=loc.T
    coverage=np.asarray([p.value for p in head.data.attributes['Lip surface weight'].data])
    strength=.16*(1-smooth(-.071,-.037,z))*smooth(-.13,-.09,d)*smooth(1.425,1.439,rest[:,2])
    nasal = gaussian(x,z,0,-.042,.027,.021)*smooth(-.035,-.004,d)
    strength=(strength+.22*nasal)*(1-.85*coverage/coverage.max())
    for _ in range(8):
        adjacent=np.zeros_like(pts);np.add.at(adjacent,left,pts[right])
        pts+=strength[:,None]*(adjacent/np.maximum(count[:,None],1)-pts)
    torso=next(ob for ob in collection.objects if ob.name.startswith('LiQingran_ContinuousBody'))
    continue_neck(pts,positions(torso.data.vertices))
    correction=pts-before
    for key in head.data.shape_keys.key_blocks:
        key.data.foreach_set('co',(positions(key.data)+correction).astype('f').ravel())
    head.data.vertices.foreach_set('co',pts.astype('f').ravel());head.data.update()
    # Eyelids, lashes and tear margins move with the ocular opening in all expressions.
    for ob in collection.objects:
        if ob.type=='MESH' and ob!=head and any(k in ob.name for k in ('brow fibres','lash roots','eyelash fibers','tear menisci')):
            frame.refit(ob)
    shaped=pts
    local=frame.local(rest);x,d,z=local.T
    lips=head.data.attributes['Lip surface weight']
    coverage=np.asarray([v.value for v in lips.data]);use=coverage>coverage.max()*.75
    lip_z=np.average(z[use],weights=coverage[use])
    key=head.shape_key_add(name='Speak')
    weight=gaussian(x,z,0,lip_z-.006,.026,.011)*smooth(-.014,.006,d)
    chin=gaussian(x,z,0,lip_z-.024,.029,.013)*smooth(-.014,.006,d)
    key.data.foreach_set('co',(shaped-((.0052*weight+.0016*chin)[:,None]*frame.axes[2])-
                                 (.0013*weight[:,None]*frame.axes[1])).astype('f').ravel())
    return frame, rest
