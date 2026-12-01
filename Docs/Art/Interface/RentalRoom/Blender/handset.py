"""Galaxy S26 Ultra in metres, with a portrait banking hold and a landscape game hold."""
import math
import numpy as np
import bpy
from mathutils import Matrix
from workshop import empty, mesh, material, box, rod, tube, ellipsoid
from hand_anatomy import hand_source, skin, grip

LENGTH, WIDTH, THICKNESS = .1636, .0781, .0079
DISPLAY = (.15872, .07326)


def outline(length, width, radius, count=16):
    rim=[]
    for sx,sy,a in [(1,1,0),(-1,1,math.pi/2),(-1,-1,math.pi),(1,-1,3*math.pi/2)]:
        for theta in np.linspace(a,a+math.pi/2,count):
            rim.append((sx*(length/2-radius)+radius*math.cos(theta), sy*(width/2-radius)+radius*math.sin(theta)))
    return rim


def slab(name, loc, size, radius, depth, bevel, mat, parent):
    w,h=size;pts=[];faces=[]
    for shrink,z in [(bevel,-depth/2),(0,-depth/2+bevel),(0,depth/2-bevel),(bevel,depth/2)]:
        pts.extend((x,y,z) for x,y in outline(w-2*shrink,h-2*shrink,radius-shrink))
    n=len(pts)//4
    for j in range(3):
        for i in range(n):
            k=j*n+i;l=j*n+(i+1)%n;faces.append((k,l,l+n,k+n))
    faces.extend([tuple(reversed(range(n))),tuple(range(3*n,4*n))])
    ob=mesh(name,pts,faces,mat,parent,loc,smooth=True)
    ob.data.polygons[-1].use_smooth=False;ob.data.polygons[-2].use_smooth=False
    return ob


def make_phone(parent):
    phone=empty('Handset',(.24,.27,.795),parent)
    material('Graphite aluminium',(.14,.151,.168),.33,.77)
    material('Polished rail',(.31,.329,.35),.24,.83)
    material('Back graphite glass',(.059,.068,.078),.47,.24)
    material('Lens sapphire',(.015,.035,.060),.17,.44)
    material('OLED mask',(.009,.010,.013),.29,.04)
    material('ScreenPixels',(.02,.02,.02),.32)
    slab('S26 aluminium frame',(0,0,0),(LENGTH,WIDTH),.0089,THICKNESS,.00066,'Graphite aluminium',phone)
    slab('Back cover',(0,0,-.00363),(.16225,.07675),.0083,.00098,.00023,'Back graphite glass',phone)
    slab('Edge polish',(0,0,.00315),(.16313,.07761),.00869,.00052,.00011,'Polished rail',phone)
    slab('Cover glass',(0,0,.00363),(.16259,.07711),.00845,.00071,.00016,'OLED mask',phone)
    rim=outline(*DISPLAY,.0069)
    panel=mesh('DisplayPixels',[(0,0,.00401)]+[(x,y,.00401) for x,y in rim],[(0,i+1,(i+1)%len(rim)+1) for i in range(len(rim))],'ScreenPixels',phone)
    uv=panel.data.uv_layers.new(name='Pixels')
    for loop in panel.data.loops:
        v=panel.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(v.x/DISPLAY[0]+.5,v.y/DISPLAY[1]+.5)
    for r,z,mat in [(.00173,.00403,'OLED mask'),(.00096,.00410,'Lens sapphire')]:
        ellipsoid('Front camera',(DISPLAY[0]/2-.00415,0,z),(r,r,.00010),mat,phone,48,8)
    for x,label,sz in [(.027,'VolumeRocker',.0195),(.003,'Power key',.010)]:
        slab(label,(x,WIDTH/2+.00036,0),(sz,.00145),.00067,.00215,.0002,'Polished rail',phone)
    for x in [-.057,.054]:
        for s in [-1,1]:box('Antenna break',(x,s*(WIDTH/2-.00016),0),(.00105,.00048,.0058),'Rubber',.00012,phone)
    box('USB C socket',(-LENGTH/2-.00005,0,0),(.0003,.0086,.0027),'Rubber',.00013,phone)
    for i in range(6):box('Speaker slot',(-LENGTH/2,-.009-i*.0019,-.0002),(.00034,.00086,.00165),'Ink',.00016,phone)
    # Three main lenses share the raised island on the upper rear quarter.
    slab('Rear camera island',(.046,.020,-.0051),(.061,.0215),.0105,.0033,.00052,'Back graphite glass',phone)
    for x,y,r in [(.067,.020,.0082),(.046,.020,.0082),(.025,.020,.0082),(.056,.0005,.0052),(.034,.0005,.004)]:
        for z,rr,h,mat in [(-.0069,r,.0011,'Graphite aluminium'),(-.0079,r*.92,.00043,'Polished rail'),(-.0081,r*.80,.00032,'Lens sapphire')]:
            ellipsoid('Optical ring',(x,y,z),(rr,rr,h),mat,phone,44,12)
    ellipsoid('Flash diffuser',(.065,.002,-.0044),(.0021,.0021,.00055),'Enamel',phone)
    for i in range(7):
        x=-.062+i*.0027;rod('Edge abrasion',(x,-.03885,.0026),(x+.00075,-.03888,.0024),.00006,'ScrapedEdge',phone)
    source=hand_source();skin()
    wide=empty('Grip',parent=phone);vertical=empty('PortraitGrip',parent=phone)
    vertical.rotation_euler.z=-math.pi/2
    for side in [-1,1]:
        hand=empty('Hand mount',parent=wide);grip(side,hand,source)
        mount=empty('Portrait hand',(-side*(.0425 if side>0 else .043),-.025 if side>0 else -.047,-.0006),vertical)
        mount.rotation_euler.z=.045 if side>0 else -.082
        for child in list(hand.children):
            duplicate=child.copy();bpy.context.collection.objects.link(duplicate);duplicate.parent=mount
    empty('PhoneRest',phone.location,parent)
    held=empty('PhoneRaised',(.19,-.38,1.24),parent)
    held.rotation_euler=(math.radians(64),math.radians(-3),math.radians(-2.5))
    upright=empty('PhoneUpright',held.location,parent)
    upright.rotation_euler=(held.rotation_euler.to_matrix()@Matrix.Rotation(math.pi/2,3,'Z')).to_euler()
    return phone
