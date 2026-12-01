"""The wetland flat, a practical CRT and lamp, and the threshold where the gift arrives."""
from workshop import *
from handset import make_phone
from landscape import hills, curtain
from stage_props import folded_parcel, opened_wrapper, tablet_strip
import random


def cup(x,y,z):
    lathe('Chipped enamel cup',(x,y,z),[(.034,0),(.042,.010),(.046,.087),(.046,.092),(.042,.092),(.041,.017),(.007,.013)],'Enamel')
    lathe('Cup blue rim',(x,y,z+.09),[(.045,0),(.0468,.001),(.045,.003)],'CeramicRim')
    angle=[math.pi*(i/18-.5) for i in range(19)]
    tube('Cup handle',[(x-.042-.033*math.cos(a),y,z+.048+.029*math.sin(a)) for a in angle],.005,'Enamel')
    lathe('Tea',(x,y,z+.061),[(.0004,0),(.041,0)],'Walnut')


def rental():
    start();palette();rng=random.Random(9)
    setroot=empty('RentalArchitecture')
    box('Floor',(0,0,-.08),(5.6,5,.16),'Timber',.009)
    box('Left wall',(-2.15,.25,1.53),(.14,4.7,3.06),'Plaster',.012)
    box('Right wall',(2.14,.25,1.53),(.14,4.7,3.06),'Plaster',.012)
    for x,w in [(-1.80,.76),(1.67,1.02)]:
        box('Window reveal',(x,1.47,1.52),(w,.19,3.04),'Plaster',.013)
    box('Knee wall',(-.12,1.47,.45),(2.7,.2,.9),'Plaster',.012)
    box('Window lintel',(-.12,1.47,2.92),(2.7,.2,.24),'Plaster',.014)
    for x in (-1.40,-.62,.18,1.19):
        box('Mullion',(x,1.41,1.84),(.043,.12,1.92),'Timber',.004)
    for z in (.91,1.97,2.78):
        box('Transom',(-.11,1.41,z),(2.66,.115,.048),'Timber',.005)
    box('Sill',(-.10,1.35,.89),(2.79,.32,.072),'Timber',.008)
    for j in range(5):
        y=.16+j*.17
        box('Desk boards',(0,y,.751),(2.93,.166,.068),'Timber',.007)
    for x in (-1.27,1.26):
        for y in (.22,.82):box('Tapered desk leg',(x,y,.37),(.074,.07,.74),'Walnut',.007)
    for x in (-.71,.70):
        box('Desk drawer',(x,.11,.642),(1.30,.31,.14),'Timber',.012)
        rod('Drawer pull',(x-.055,-.052,.65),(x+.055,-.052,.65),.011,'Bronze')
    tv=empty('Receiver',(-.91,.59,.79))
    material('Old bakelite',(.039,.034,.030),.58)
    box('Television casing',(0,.035,.250),(.71,.445,.51),'Old bakelite',.058,tv)
    box('CRT bezel',(0,-.189,.270),(.650,.090,.435),'Rubber',.042,tv)
    # A convex CRT front. Native drawing supplies only the broadcast signal on this glass.
    vs=[];fs=[];nx=23;nz=16
    for j in range(nz+1):
        for i in range(nx+1):
            u=i/nx;v=j/nz;x=(u-.5)*.497;z=(v-.5)*.348+.27
            y=-.237-.026*(1-(2*u-1)**2)*(1-(2*v-1)**2)
            vs.append((x-.043,y,z))
            if i and j:
                k=j*(nx+1)+i;fs.append((k-nx-2,k-nx-1,k,k-1))
    glass=mesh('SignalGlass',vs,fs,'TVGlass',tv,smooth=True)
    uv=glass.data.uv_layers.new(name='Broadcast')
    for po in glass.data.polygons:
        for q in po.loop_indices:
            i=glass.data.loops[q].vertex_index;uv.data[q].uv=((i%(nx+1))/nx,(i//(nx+1))/nz)
    for z in (.31,.225):
        o=lathe('TV tuning dial',(.263,-.238,z),[(.019,0),(.020,.015),(.016,.021),(.001,.021)],'Bronze',tv);o.rotation_euler.x=math.pi/2
    for i in range(9):box('Speaker grille',(.253,-.237,.110+i*.006),(.075,.004,.0023),'Ink',.0008,tv)
    for x in (-.294,.294):
        for z in (.074,.444):
            ellipsoid('Recessed screw',(x,-.235,z),(.004,.0018,.004),'Nickel',tv,12,6)
    for x in (-.06,.06):
        rod('Telescopic antenna',(x,.13,.49),(x*2.8,.15,.77+abs(x)) , .003,'Nickel',tv)
    for x in (-.24,.235):box('TV foot',(x,0,.015),(.075,.26,.045),'Ink',.008,tv)
    cup(-.57,.23,.785)
    remote=empty('Remote',(.63,.31,.795));remote.rotation_euler.z=-.21
    box('Remote shell',(0,0,0),(.051,.142,.016),'Ink',.007,remote)
    for i in range(2):
        for j in range(6):box('Remote key',((i-.5)*.018,(j-2.5)*.018,.009),(.011,.009,.003),'Rubber' if j else 'Cord',.001,remote)
    slip=empty('ClinicSlip',(-.28,.256,.789));slip.rotation_euler.z=.10
    box('Folded report',(0,0,.001),(.215,.145,.0015),'Paper',.0006,slip)
    textmesh('Printed heading','门 诊 病 历',(0,.028,.0024),.022,'Print',slip)
    textmesh('Patient name','姓名    陈怀安',(-.032,-.014,.0024),.012,'Print',slip)
    for i in range(3):box('Paper rule',(0,-.026-i*.013,.0023),(.169,.0006,.0001),'Print',0,slip)
    tablet_strip()
    lx=.94;ly=.62
    lathe('Desk lamp foot',(lx,ly,.785),[(.101,0),(.102,.016),(.085,.034),(.023,.040)],'Bronze')
    tube('Articulated lamp stem',[(lx,ly,.81),(lx+.028,ly,1.03),(lx+.119,ly,1.32),(lx+.068,ly,1.45),(lx-.055,ly,1.43)],.009,'Bronze',n=16)
    lamp=lathe('Enamel lamp shade',(lx-.075,ly,1.43),[(.024,.07),(.045,.053),(.089,.01),(.133,-.075),(.129,-.078),(.082,.003),(.023,.05)],'Bronze')
    lamp.rotation_euler.y=.34
    ellipsoid('Practical bulb',(lx-.108,ly-.005,1.425),(.028,.028,.039),'LampFilament')
    make_phone(setroot)
    box('Wetland beyond',(0,12,-.12),(36,31,.12),'Water',.02)
    for i in range(27):
        x=rng.uniform(-15,16);y=rng.uniform(5,22);hh=rng.uniform(2.1,6.1)
        box('Across the water',(x,y,hh/2-.1),(rng.uniform(.9,2.4),1.3,hh),'Wetland',.025)
        for j in range(4):
            if rng.random()<.50: box('Distant window',(x+(j%2-.5)*.31,y-.66,hh*.33+(j//2)*.53),(.09,.018,.15),'WindowGlow',.008)
    for i in range(47):
        x=rng.uniform(-5,5);y=rng.uniform(2.1,5);h=rng.uniform(.4,1.0)
        tube('Wet reed',[(x,y,0),(x+.013,y,h*.67),(x+.07,y+.08,h)],[.011,.006,.0003],'Wetland',n=5)
    for i in range(105):
        x=rng.uniform(-1.37,1.15);z=rng.uniform(.96,2.74)
        if i%3==0:tube('Rain trace',[(x,1.421,z),(x+.001,1.421,z-.026-rng.random()*.07)],.00075,'Water',n=5)
        ellipsoid('Rain bead',(x,1.422,z),(.0022,.001,.0038),'Water',segments=7,rings=5)
    hills(wetland=True);curtain()
    main=camera('Desk',(.62,-1.74,1.47),(-.11,.56,1.125),32)
    camera('Held',(.193,-.619,1.377),(.19,-.38,1.24),43)
    camera('Portrait',(.191,-.740,1.424),(.19,-.38,1.244),42)
    camera('Paper',(-.18,-.12,1.065),(-.28,.245,.79),44)
    light('Lamp',(.80,.49,1.41),(.08,.26,.80),44,(1,.64,.36),.27)
    light('Window softbox',(-.55,1.34,2.02),(0,0,.80),125,(.54,.70,1),1.55)
    light('Room bounce',(0,-1.16,2.14),(0,.48,.83),63,(.95,.77,.59),1.9)
    save_set('Rental',main)


def landing():
    start();palette()
    box('Terrazzo sill',(0,0,-.10),(3.1,3.4,.2),'Stone',.012)
    box('Weathered door',(-1.13,.27,1.12),(.12,1.25,2.24),'Timber',.025)
    for i in range(8):
        box('Stair tread',(.98,.58+i*.245,.075+i*.16),(.96,.26,.15),'Stone',.014)
        rod('Iron baluster',(.48,.62+i*.245,.14+i*.16),(.48,.62+i*.245,1.00+i*.16),.013,'Ink')
    rod('Handrail',(.48,.55,1.00),(.48,2.48,2.27),.028,'Walnut')
    box('Landing wall',(0,2.63,1.32),(3.5,.16,2.64),'Plaster',.014)
    wrapped=empty('Wrapped',(0,0,0))
    box('Parcel on sill',(0,.21,.062),(.22,.166,.12),'Paper',.014,wrapped)
    folded_parcel(wrapped)
    textmesh('Parcel recipient','陈前辈 收',(.018,.212,.124),.018,'Print',wrapped)
    gift=empty('Opened')
    opened_wrapper(gift)
    o=ellipsoid('Sewn charm',(0,.20,.034),(.073,.078,.021),'Linen',gift,48,24)
    for i in range(54):
        a=i*2*math.pi/54;b=a+.056
        rod('Hand stitch',(.069*math.cos(a),.20+.071*math.sin(a),.043),(.069*math.cos(b),.20+.071*math.sin(b),.044),.00075,'Paper',gift)
    for i,ch in enumerate('陈怀安'):
        glyph=textmesh('Charm ink '+str(i),ch,(-.013+(.002 if i%2 else 0),.224-i*.019,.055),.022,'Cord',gift)
        glyph.rotation_euler.z=(-.12,.08,-.07)[i]
    angles=[i*2*math.pi/36 for i in range(37)]
    for k in range(3):
        tube('Interlaced red cord',[(.043+.014*math.sin(2*a+k),.25+.014*math.cos(3*a+k),.045+.002*math.sin(a)) for a in angles],.0016,'Cord',gift)
    main=camera('Door',(.22,-.64,.46),(.02,.24,.12),42)
    camera('Charm',(.105,-.045,.217),(0,.204,.039),44)
    light('Landing skylight',(-.4,-.1,2.45),(0,.2,0),105,(.75,.83,1),1.2)
    light('Warm doorway',(1,-1.1,1.3),(0,.22,0),39,(1,.73,.49),.8)
    save_set('Landing',main)
