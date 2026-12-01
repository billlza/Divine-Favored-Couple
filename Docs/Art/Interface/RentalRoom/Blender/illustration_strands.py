"""Solid, skinned hair locks and fine surface accents for the two illustrated views."""
import math
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def surface(name,rgb,rough,kind,metal=0):
    mat=bpy.data.materials.new(name);mat['surface']=kind
    mat.diffuse_color=(*rgb,1)
    p=mat.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal;p.inputs['Specular IOR Level'].default_value=.23
    return mat


def curve(points,count=29):
    data=np.asarray(points,float);p=np.vstack([data[0],data,data[-1]])
    t=np.linspace(0,len(data)-1,count)
    i=np.minimum(t.astype(int),len(data)-2);f=(t-i)[:,None]
    a,b,c,d=p[i],p[i+1],p[i+2],p[i+3]
    return .5*(2*b+(-a+c)*f+(2*a-5*b+4*c-d)*f**2+(-a+3*b-3*c+d)*f**3)


def unit(v):
    return v / np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)


class SurfaceRay:
    def __init__(self,objects):
        self.trees=[BVHTree.FromPolygons([v.co for v in o.data.vertices],[f.vertices[:] for f in o.data.polygons]) for o in objects]
    def front(self,x,z,fallback=None):
        values=[hit[0].y for tree in self.trees if (hit:=tree.ray_cast(Vector((x,-.55,z)),Vector((0,1,0))))[0] is not None]
        if values:return min(values)
        if fallback is not None:return fallback
        raise ValueError(f'Surface ray missed at x={x:.4f}, z={z:.4f}')


class Shells:
    def __init__(self):
        self.v=[];self.f=[];self.indices=[];self.tangents=[];self.closed=[]
    def tube(self,p,width,depth,normal,slot=0,sides=10,closure=None):
        p=np.asarray(p);N=len(p);t=unit(np.gradient(p,axis=0))
        n=np.broadcast_to(np.array(normal,float),p.shape)
        across=unit(np.cross(t,n));out=unit(np.cross(across,t))
        width=np.broadcast_to(width,(N,));depth=np.broadcast_to(depth,(N,))
        pos=len(self.v)
        for j in range(N):
            for k in range(sides):
                a=2*math.pi*k/sides
                self.v.append(tuple(p[j]+across[j]*width[j]*math.cos(a)+out[j]*depth[j]*math.sin(a)))
                self.tangents.append(tuple(t[j]));self.closed.append((0,0,0) if closure is None else tuple(closure[j]))
                if j:
                    l=pos+(j-1)*sides+k;r=pos+(j-1)*sides+(k+1)%sides
                    self.f.append((l,l+sides,r+sides,r));self.indices.append(slot)
        self.f.extend([tuple(pos+k for k in range(sides)),tuple(pos+(N-1)*sides+k for k in reversed(range(sides)))])
        self.indices.extend([slot,slot])

    def fabric(self,grid,slots,thickness):
        # Two continuous curved surfaces meet at a thin, irregular fringe edge.
        rows,cols,_=grid.shape;start=len(self.v);directions=unit(np.gradient(grid,axis=0))
        layer=rows*cols
        for back in (False,True):
            for j in range(rows):
                for i in range(cols):
                    pt=grid[j,i].copy()
                    if back:pt[1]+=thickness
                    self.v.append(tuple(pt));self.tangents.append(tuple(directions[j,i]));self.closed.append((0,0,0))
                    if j and i:
                        k=start+j*cols+i+(layer if back else 0)
                        face=(k-cols-1,k-1,k,k-cols)
                        self.f.append(face[::-1] if back else face);self.indices.append(slots[i-1])
        edge=list(range(cols))+[j*cols+cols-1 for j in range(1,rows)]+list(range(layer-2,layer-cols-1,-1))+[j*cols for j in range(rows-2,0,-1)]
        for a,b in zip(edge,edge[1:]+edge[:1]):
            self.f.append(tuple(start+k for k in (a,b,b+layer,a+layer)));self.indices.append(4)

    def build(self,col,rig,name,mats,kind,bone='head',blink=False):
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f);mesh.update()
        ob=bpy.data.objects.new(name,mesh);col.objects.link(ob);ob.parent=rig;ob['group']=kind
        for mat in mats:mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',self.indices)
        mesh.polygons.foreach_set('use_smooth',[True]*len(self.f))
        mesh.attributes.new('Strand direction','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.asarray(self.tangents,dtype='f').ravel())
        group=ob.vertex_groups.new(name=bone);group.add(list(range(len(self.v))),1,'REPLACE')
        if name=='Loose lengths':
            # Bind the lower locks to the same three-link groom as the walking character.
            z=np.array(self.v)[:,2]
            for j in range(3):
                g=ob.vertex_groups.new(name='hair_'+str(j))
                for i in np.flatnonzero(z<1.5):
                    k=np.clip((1.5-z[i])/.21,0,2)
                    amount=max(0,1-abs(k-j))*.72
                    if amount:g.add([int(i)],amount,'REPLACE')
            ids=np.flatnonzero(z<1.5).tolist()
            if ids:group.add(ids,.28,'REPLACE')
        mod=ob.modifiers.new('Character armature','ARMATURE');mod.object=rig
        if blink:
            ob.shape_key_add(name='Basis');key=ob.shape_key_add(name='Blink')
            key.data.foreach_set('co',(np.asarray(self.v)+np.asarray(self.closed)).astype('f').ravel())
        return ob


def groom(head,frame,col,rig):
    # Retain the source-registered crown, fringe, lashes and brows. Only the
    # rear lengths need rebuilding to follow the full-body walking skeleton.
    for ob in list(col.objects):
        if ob.name.startswith(('Length fibers','Hanging hair interior')):
            bpy.data.objects.remove(ob,do_unlink=True)
    from portrait_hair import front_groom
    front_groom(col,rig)
    cx=frame.origin[0]
    mats=[surface(n,c,r,'hair') for n,c,r in [
      ('Ink locks',(.014,.009,.007),.45),('Espresso locks',(.024,.015,.012),.45),
      ('Mulberry locks',(.033,.021,.016),.47),('Silk ridges',(.036,.025,.020),.46),
      ('Dark edge',(.008,.005,.004),.48)]]
    L=Shells();rng=np.random.default_rng(9863)
    # Turn from the cap into individual flowing back sections. These have thickness
    # on both sides and remain legible in profile with the material removed.
    for side in [-1,1]:
        # A few locks fall in front of the ear and continue over the shoulder.
        # Their roots are head-bound and the ends join the moving back lengths.
        for i in range(8):
            q=i/7;turn=rng.uniform(-.013,.014);end=rng.uniform(-.055,.053)
            c=curve([(cx+side*(.054+.014*q),-.082,1.650),
                     (cx+side*(.081+.010*q),-.110,1.605),
                     (cx+side*(.095+.012*q),-.105,1.535),
                     (cx+side*(.092+.026*q+turn),-.082-turn,1.474),
                     (cx+side*(.099+.034*q+1.5*turn),-.092+turn,1.418),
                     (cx+side*(.112+.039*q+turn),-.068+.039*q,1.365+end*.46),
                     (cx+side*(.107+.055*q+turn),-.037+.043*q,1.310-.065*q+end)],45)
            t=np.linspace(0,1,len(c))
            width=rng.uniform(.0011,.0048)*np.interp(t,[0,.17,.41,.68,.92,1],[.20,.94,.83,.53,.11,.008])
            L.tube(c,width,width*.28,(.28*side,-1,0),i%3,10)
        for i in range(11):
            q=i/10;u=np.linspace(0,1,39)
            swing=side*(.115+.10*q)+(.025 if side>0 else -.046)
            base=side*(.080+.018*q)
            pts=[(cx+side*(.026+.008*q),-.043+.004*q,1.663+.003*math.sin(i*.81)),
                 (cx+base*.88,-.033+.040*q,1.642+.016*math.sin(i*.62)),(cx+side*.097,.025+.080*q,1.51),
                 (cx+side*(.102+.048*q),.070+.105*q,1.33),(cx+swing,.110+.086*q,1.11),
                 (cx+swing+side*.04*np.sin(i*.89),.128+.08*q,.95+.035*np.cos(i)),
                 (cx+swing-side*(.030+.022*np.sin(i)),.115+.12*q,.750+.17*q+.051*np.sin(i*2))]
            c=curve(pts,39)
            prof=np.interp(u,[0,.14,.51,.80,.95,1],[.27,.89,1,.60,.16,.012])
            radius=.012+.004*q
            L.tube(c,radius*prof,radius*.40*prof,(.30*side,-1,0),i%3,12)
            line=c.copy();line[:,0]+=radius*.24*prof;line[:,1]-=radius*.41*prof
            L.tube(line,.00057*prof,.00030*prof,(.25*side,-1,0),3,6)
        for i in range(2):
            f=i; t=np.linspace(0,1,29)
            vs=curve([(cx+side*.098,-.018,1.583),(cx+side*(.111+.013*f),-.043,1.51),
                      (cx+side*(.124+.032*f),-.04+.09*f,1.40),(cx+side*(.134+.030*f),.065,1.33+.11*f),
                      (cx+side*(.131+.032*f),.151,1.25+.13*f)])
            r=(.00075+.00042*f)*np.maximum(.013,np.sin(np.pi*t)**.68)
            L.tube(vs,r,r*.7,(0,-1,0),1,6)
    # Fill the back of the hairstyle with overlapping convex sections, flowing
    # from the actual nape before separating at the shoulder blades.
    for i,a in enumerate(np.linspace(-1.17,1.17,21)):
        s=math.sin(a);co=math.cos(a);t=np.linspace(0,1,37)
        pts=[(cx+.023*s,-.044+.005*co,1.665),(cx+.080*s,.010+.043*co,1.605),(cx+.091*s,.020+.061*co,1.54),
             (cx+.117*s,.062+.079*co,1.38),(cx+.147*s-.036,.086+.086*co,1.20),
             (cx+.171*s-.044,.093+.098*co,1.01),(cx+.193*s-.074,.115+.106*co,.82+.060*math.cos(3*a+i*.49))]
        c=curve(pts,37);w=(.016+.004*co)*np.interp(t,[0,.16,.48,.80,.94,1],[.25,.95,1,.76,.32,.012])
        L.tube(c,w,w*.36,(s,co,.07),i%3,12)
    for s in [-1,1]:
        c=curve([(cx+s*.014,-.044,1.665),(cx+s*.039,.017,1.610),(cx+s*.054,.055,1.473),
                 (cx+s*.065,.079,1.33),(cx+s*.083,.096,1.16),(cx+s*.118-.027,.114,.945),(cx+s*.149-.051,.129,.807)],39)
        t=np.linspace(0,1,39);w=np.interp(t,[0,.15,.37,.66,.9,1],[.006,.044,.052,.047,.026,.001])
        L.tube(c,w,w*.37,(s*.27,1,.07),0,18)
    L.build(col,rig,'Loose lengths',mats,'hair')
