"""Real silhouettes occupy different depths beyond the two windows."""
from workshop import *
import random
from mathutils import noise,Vector


def hills(wetland=False):
    rng=random.Random(82 if wetland else 116)
    for band in range(3):
        color=[(.053,.097,.103),(.085,.143,.153),(.128,.186,.203)][band]
        mat=material('Distant ridge '+str(band),color,.94,emission=.28+band*.14)
        y=(9+band*6) if wetland else (6.0+band*6)
        verts=[];faces=[]; n=80
        for j in range(4):
            for i in range(n+1):
                x=-25+i*50/n;t=noise.fractal(Vector((x*.15,band*.77,j*.05)),1.0,2.0,3)
                h=(.58 if wetland else 1.51)+band*.65+(t+1)*(.78 if wetland else 1.63)
                verts.append((x,y+j*1.75,(h if j==1 else (h*.52 if j==2 else -.44))))
                if i and j:
                    k=j*(n+1)+i;faces.append((k-n-2,k-n-1,k,k-1))
        mesh('Distant earth '+str(band),verts,faces,mat,smooth=True)
    m=material('Wet canopy',(.053,.099,.082),.95,emission=.18)
    for i in range(31):
        x=rng.uniform(-8,9);y=rng.uniform(3.7,8.4);height=rng.uniform(.95,3.6)
        rod('Branching trunk',(x,y,0),(x+.03,y+.09,height),.053,'Bark')
        for j in range(4):
            z=height-rng.uniform(.01,.6);rx=rng.uniform(-.47,.47);ry=rng.uniform(-.31,.31)
            o=ellipsoid('Wetland crown',(x+rx,y+ry,z),(rng.uniform(.33,.75),rng.uniform(.31,.61),rng.uniform(.25,.52)),m,
                        segments=13,rings=7)
            for v in o.data.vertices:
                p=o.matrix_local@v.co
                t=noise.noise_vector(p*6.4)
                v.co+=t*.14


def curtain():
    cloth=material('Old cotton',(.23,.26,.234),.95)
    for side,x0 in [(-1,-1.35),(1,1.15)]:
        verts=[];fs=[];nx=30;ny=24
        for j in range(ny+1):
            v=j/ny
            for i in range(nx+1):
                u=i/nx;gather=(.23+.13*abs(v-.58)*2)+.12*(1-v)
                x=x0-side*(u*gather);y=1.30+.034*math.sin(u*24+.5*v)+.021*v
                z=2.75-v*(1.67+.06*math.cos(u*6))
                verts.append((x,y,z))
                if j and i:
                    k=j*(nx+1)+i;fs.append((k-nx-2,k-nx-1,k,k-1))
        o=mesh('Gathered curtain',verts,fs,cloth,smooth=True)
        solid=o.modifiers.new('Cloth thickness','SOLIDIFY');solid.thickness=.0023
