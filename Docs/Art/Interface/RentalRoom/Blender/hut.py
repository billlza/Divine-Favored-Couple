"""The Wanqing interior, both roof states and the forest path outside its door."""
from workshop import *
from landscape import hills
from stage_props import earthen_hearth
import random


def wolf(name,loc,scale):
    pack=empty(name,loc);pack.scale=(scale,scale,scale)
    # Anatomical lobes give the shoulder line, tucked waist and haunch a distinct silhouette.
    ellipsoid('Rib cage',(0,-.025,.54),(.155,.36,.198),'Wolf',pack)
    ellipsoid('Haunch',(0,.275,.51),(.144,.206,.165),'Wolf',pack)
    o=ellipsoid('Neck ruff',(0,-.33,.66),(.132,.188,.170),'Wolf',pack);o.rotation_euler.x=-.35
    ellipsoid('Skull',(0,-.455,.75),(.117,.142,.115),'Wolf',pack)
    ellipsoid('Tapering muzzle',(0,-.574,.709),(.064,.120,.058),'WolfMuzzle',pack)
    ellipsoid('Nose',(0,-.678,.723),(.045,.033,.030),'Rubber',pack)
    for s in [-1,1]:
        mesh('Pointed ear',[(s*.044,-.482,.816),(s*.108,-.437,.821),(s*.088,-.419,.962),
                             (s*.069,-.385,.817)],[(0,1,2),(0,2,3),(1,3,2),(0,3,1)],'Wolf',pack)
        ellipsoid('Amber eye',(s*.069,-.545,.767),(.012,.010,.008),'Bronze',pack,14,8)
        for j,y in enumerate([-.224,.25]):
            k=s*.107
            pts=[(k,y,.55),(k*1.07,y+(.05 if j else -.015),.32),
                 (k,y+(.13 if j else .010),.18),(k,y-.02,.056)]
            tube('Foreleg' if not j else 'Hind leg',pts,[.076,.048,.029,.023],'Wolf',pack,16)
            ellipsoid('Paw',(k,y-.051,.044),(.043,.069,.035),'WolfMuzzle',pack,18,8)
    tube('Brush tail',[(0,.38,.57),(.026,.55,.58),(.082,.71,.49),(.117,.76,.32)],
         [.063,.085,.067,.009],'Wolf',pack,20)
    return pack


def hut():
    start();palette();rng=random.Random(27)
    box('Foundation',(0,0,-.105),(5.1,4.7,.20),'Stone',.035)
    for j in range(18):
        box('Floor plank',(0,-2.17+j*.253,-.004+rng.uniform(-.001,.001)),(4.8,.247,.044),'Timber',.004)
    box('Wattle behind stove',(-2.08,.15,1.30),(.17,4.4,2.60),'Plaster',.037)
    box('Rear pier',(1.62,1.63,1.34),(1.29,.16,2.68),'Plaster',.035)
    box('Beneath lattice',(-.34,1.63,.51),(2.63,.16,1.04),'Plaster',.025)
    box('Above lattice',(-.34,1.63,2.43),(2.67,.16,.51),'Plaster',.025)
    for x in (-1.72,-1.43,-1.15,-.88,-.59,-.30,-.01,.27,.55,.84,1.0):
        box('Window lattice',(x,1.60,1.60),(.028,.058,1.15),'Walnut',.005)
    for z in (1.04,1.28,1.55,1.83,2.16):
        box('Lattice rail',(-.33,1.60,z),(2.7,.075,.036),'Timber',.006)
    for x in (-1.93,.95,2.1):
        rod('Hewn post',(x,1.45,0),(x+.019,1.46,2.68),.075,'Bark')
    for x in (-2.02,-1.23,-.38,.47,1.30,2.12):
        for side in (-1,1):rod('Rafter',(x,side*1.81,2.48),(x,.025,3.13),.060,'Bark')
    for j in range(13):
        y=-1.63+j*.27;h=3.10-abs(y)*.33
        o=box('Roof board',(0,y,h),(4.78,.29,.055),'Timber',.008);o.rotation_euler.x=.31 if y<0 else -.31
    broken=empty('Leaking');mended=empty('Mended')
    for j in range(13):
        x=-1.76+j*.18
        h=.74 if j in (5,6,7) else .98+rng.uniform(-.09,.07)
        box('Split sill',(x,1.47,h/2),(.17,.075,h),'Timber',.012,broken)
        box('Shutter board',(x,1.455,.58),(.172,.071,1.16),'Oak',.009,mended)
    box('Cross brace',(-.61,1.39,.72),(2.27,.067,.093),'Timber',.013,mended)
    for j in range(43):
        y=rng.uniform(.75,1.35);x=rng.uniform(-1.8,-.78)
        rod('Torn thatch',(x,y,2.76),(x+.037,y+.23,2.24+rng.uniform(-.19,.14)),.007,'Thatch',broken)
    box('Bed frame',(-1.16,.37,.33),(1.3,.69,.15),'Timber',.019)
    for x in (-1.69,-.62):
        for y in (.09,.63):box('Bed leg',(x,y,.17),(.08,.08,.33),'Timber',.01)
    for j in range(23):
        rod('Rush mat',(-1.77,.045+j*.026,.42),(-.55,.045+j*.026,.42+rng.uniform(-.003,.003)),.014,'Thatch',broken)
    vs=[];fs=[];nx=42;ny=27
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx;v=j/ny
            vs.append((-1.84+u*1.39,.01+v*.74,.445+.061*math.sin(u*math.pi)*math.sin(v*math.pi)+
                       .026*math.sin(u*18.3+v*6.4)*(.42+.55*v)-.070*(abs(v-.5)*2)**12))
            if j and i:
                k=j*(nx+1)+i;fs.append((k-nx-2,k-nx-1,k,k-1))
    quilt=mesh('Quilt folds',vs,fs,'Linen',mended,smooth=True)
    q=quilt.modifiers.new('Quilt loft','SOLIDIFY');q.thickness=.017
    for x,y in ((-.9,-.59),(.56,-.59),(-.9,-.10),(.56,-.1)):
        box('Dining leg',(x,y,.43),(.055,.058,.86),'Walnut',.008)
    for j in range(4):
        box('Serving table',(-.16,-.60+j*.16,.891),(1.68,.156,.076),'Timber',.012)
    for x,y,s in [(-.29,-.43,1),(.38,-.51,.71)]:
        lathe('Rice bowl',(x,y,.93),[(.025,0),(.031,.003),(.035,.013),(.057,.025),(.083,.057),(.085,.065),
                                       (.081,.065),(.073,.052),(.043,.031),(.005,.024)],'Enamel',n=56).scale=(s,s,s)
        for k in range(50):
            th=rng.random()*6.283;rr=.060*math.sqrt(rng.random())*s
            ellipsoid('Rice grain',(x+rr*math.cos(th),y+rr*math.sin(th),.93+s*.057+.012*(1-rr/(s*.061))),
                      (.0047*s,.0028*s,.0033*s),'Paper',segments=7,rings=4)
    utensils=empty('MealChopsticks',(-.12,-.39,.935))
    for k in range(2):
        rod('Chopstick',(-.082+k*.014,-.14,0),(.058+k*.013,.05,.001),.003,'Walnut',utensils)
    earthen_hearth()
    st=(-1.06,1.04)
    lathe('Brazier',(st[0],st[1],.47),[(.135,0),(.167,.045),(.176,.125),(.162,.155),(.139,.147),(.105,.053)],'Iron' if 'Iron' in MAT else 'Ink')
    for j in range(16):
        ellipsoid('Live coal',(st[0]+rng.uniform(-.103,.105),st[1]+rng.uniform(-.09,.09),.589+rng.uniform(-.008,.014)),(.024,.019,.013),'Embers',segments=12,rings=6)
    lathe('Soot kettle',(-1.48,1.04,.47),[(.06,0),(.112,.043),(.121,.116),(.087,.164),(.05,.175)],'Ink')
    for i in range(12):
        x=rng.uniform(2.25,7);y=rng.uniform(.4,5)
        ellipsoid('Stream stone',(x,y,-.013),(rng.uniform(.16,.47),rng.uniform(.15,.28),rng.uniform(.06,.15)),'Stone',segments=12,rings=6)
    box('Forest path',(4.7,2,-.13),(6.1,11,.23),'Stone',.041)
    for i in range(22):
        x=rng.uniform(3.4,10.5);y=rng.uniform(2.5,13)
        rod('Rain cedar',(x,y,-.015),(x+.06,y+.10,rng.uniform(2.9,5.9)),rng.uniform(.08,.18),'Bark')
        for h in [2.4,3.0,3.6]:
            lathe('Canopy',(x,y,h),[(1.1,0),(.62,.49),(.03,1.15)],'Wetland',n=11)
    for i,(x,y,s) in enumerate([(3.02,.69,.95),(3.57,1.62,.88),(4.31,.37,1.02),(4.91,2.0,.89),(5.63,1.33,.82)]):
        dog=wolf('Wolf'+str(i),(x,y,0),s);dog.rotation_euler.z=-.45-i*.07
    empty('ActorMark',(.04,.24,.021))
    hills()
    camera('Leak',(.79,-1.64,1.44),(-.20,.20,1.28),34)
    portrait=camera('Meal',(.39,-1.04,1.49),(.058,.16,1.48),57)
    camera('Reply',(-.39,-1.04,1.52),(.067,.16,1.50),59)
    camera('Fingers',(-.69,-.79,1.32),(-.18,.01,1.08),53)
    camera('Wolves',(2.13,-1.42,1.12),(3.79,1.21,.58),42)
    camera('Shelter',(-.56,-1.68,1.43),(.04,.21,1.46),55)
    light('Window',(-.8,1.72,2.0),(0,.12,1.3),125,(.52,.71,1),1.34)
    light('Fire bounce',(-1,-.43,1.20),(.06,.16,1.38),48,(1,.55,.25),.63)
    light('Door bounce',(1.1,-1.22,2.06),(0,.19,1.43),95,(.89,.82,.70),1.42)
    save_set('Hut',portrait,actor_mark=(.04,.24,.021))

if __name__=='__main__':hut()
