"""Qingyun gate, stepped approach and front courtyard in metre units."""

import math
from pathlib import Path
import random

import bpy
import numpy as np

from landscape import (
    LONG_CREST, SADDLE_CREST, Ridge, area, axis, ground_at, group, mix,
    mountains, rock_mass, smooth, surface, terrain, terrain_tree,
)
from architecture import box, dressed_stone, flagstone, lantern, ridge_finials, roof
from joinery import bearing_column, bracket_stack, gate_frieze, stair_balustrade
from mountain_light import ClearAir, CloudBand, set_views, setup_scene, sky
from mountain_materials import material_set
from vegetation import WoodlandPatch, fern_bank, grasses, grove, woodland_sites

VIEWS = {
    "Qingyun_approach": ((-1.32, -29.5, 8.10), (.1, 8.5, 17.0), 32, (1800, 1500)),
    "Qingyun_courtyard": ((11.0, 8.3, 11.56), (-1.0, 32.0, 13.8), 32, (1560, 1040)),
}
BASE = 1.9
RISE = .17
TREAD = .60
STARTS = (-42.0,-28.56,-15.12)
WIDTH = 10.1
COURT = BASE + 45*RISE
GATE_Y = -3.1
TERRACE_EDGE = -3.6
RIDGES = (
    Ridge((-104, 58), 82, 87, 111, -.27, LONG_CREST),
    Ridge((113, 91), 83, 97, 135, .24),
    Ridge((-152, 174), 104, 122, 208, -.19, SADDLE_CREST),
    Ridge((174, 212), 104, 144, 235, .20, LONG_CREST),
    Ridge((-78, 278), 87, 92, 202, .20),
    Ridge((63, 352), 100, 134, 214, -.18, SADDLE_CREST),
    Ridge((-285, 445), 171, 193, 367, .23),
    Ridge((269, 506), 163, 202, 372, -.22),
    Ridge((-178, 635), 208, 174, 431, -.18, LONG_CREST),
    Ridge((147, 743), 192, 222, 471, .24),
    Ridge((-382, 910), 240, 239, 581, -.19, LONG_CREST),
    Ridge((391, 1045), 248, 275, 685, .21, SADDLE_CREST),
    Ridge((-70, 1330), 268, 258, 765, .26, LONG_CREST),
    Ridge((104, 1710), 375, 285, 1146, -.15, LONG_CREST),
    Ridge((-393, 1900), 383, 302, 1150, .23, LONG_CREST),
)
RIDGE_WOODLAND = (
    WoodlandPatch((-57, 42), (32, 47), 174), WoodlandPatch((63, 48), (38, 41), 173),
    WoodlandPatch((-73, 121), (45, 48), 177), WoodlandPatch((56, 126), (34, 55), 168),
    WoodlandPatch((-112, 219), (57, 81), 211), WoodlandPatch((87, 228), (60, 76), 198),
    WoodlandPatch((-34, 259), (36, 58), 155), WoodlandPatch((52, 331), (56, 75), 155),
    WoodlandPatch((-18, 341), (39, 64), 106),
    WoodlandPatch((-55, 263), (25, 38), 94), WoodlandPatch((81, 235), (24, 38), 89),
)
STAIR_FERNS = tuple(WoodlandPatch((x, y), (.68, 2.6), count, (.46, .92)) for x, y, count in (
    (-6.5, -24, 27), (-7.2, -15.6, 32), (-7.45, -9.5, 27), (6.65, -21.4, 21), (7.4, -12.8, 35),
))


def grade(y):
    stations=[(-58.0,BASE)]
    for i,a in enumerate(STARTS):
        stations.extend(((a,BASE+15*i*RISE),(a+15*TREAD,BASE+15*(i+1)*RISE)))
    stations.extend(((60.0,COURT),(103.0,COURT+3.0)))
    xy=np.asarray(stations)
    return np.interp(y,xy[:,0],xy[:,1])


def field(x,y):
    wild=mountains(x,y,RIDGES,-25.0+.042*np.maximum(y,0),110)
    width=10+27*smooth(-11,4,y)
    approach=1-smooth(width,width+27,abs(x))
    approach*=smooth(-96,-60,y)*(1-smooth(67,125,y))
    stair_footprint = (1 - smooth(WIDTH / 2 - .12, WIDTH / 2 + .20, abs(x)))
    stair_footprint *= smooth(STARTS[0] - .72, STARTS[0] + .27, y)
    stair_footprint *= 1 - smooth(TERRACE_EDGE - .54, TERRACE_EDGE + .45, y)
    court_footprint = (1 - smooth(20.48, 21.05, abs(x)))
    court_footprint *= smooth(TERRACE_EDGE - .70, TERRACE_EDGE + .36, y) * (1 - smooth(40.4, 42.0, y))
    bed = grade(y) - .083 * np.maximum(stair_footprint, court_footprint)
    return mix(wild, bed, approach)


def platform_cladding(m, collection):
    rng=random.Random(3271)
    wear = random.Random(1106)
    for i,start in enumerate(STARTS):
        bottom=BASE+15*i*RISE
        for s in range(15):
            top=bottom+(s+1)*RISE
            yy=start+(s+.5)*TREAD
            key=f"Flight {i+1} tread {s+1:02}"
            # Every row has a continuous solid tread beneath the individual slabs.
            box(key,(0,yy,top-.286),(WIDTH,TREAD+.015,.502),collection,m["stone"],.015)
            edges=np.linspace(-WIDTH/2,WIDTH/2,9)
            edges[1:-1]+=[rng.uniform(-.16,.16) for _ in edges[1:-1]]
            for j,(a,b) in enumerate(zip(edges,edges[1:])):
                material = rng.choice(m["flagstones"])
                flagstone(f"{key} · slab {j+1}", ((a+b)*.5, yy, top-.044),
                          (b-a-.017, TREAD-.012, .103), collection, material, wear)
                dressed_stone(f"{key} · riser {j+1}", ((a+b)*.5, yy-TREAD*.47, top-.127),
                              (b-a-.026, .116, .158), collection, material, wear)
        end=start+15*TREAD
        stop=STARTS[i+1] if i+1<len(STARTS) else TERRACE_EDGE
        landing = bottom + 15 * RISE
        box(f"Stair landing {i+1}",(0,(end+stop)*.5,landing-.166),(WIDTH,stop-end,.37),
            collection,m["stone"],.035)
        for y in np.linspace(end + .28, stop - .28, math.ceil((stop-end) / .91)):
            for x in np.arange(-4.55, 4.6, 1.30):
                flagstone("Landing granite flagstone", (x, y, landing + .008), (1.28, .86, .054),
                          collection, rng.choice(m["flagstones"]), wear)
    for x in (-5.34,5.34):
        stair_balustrade(x, np.linspace(-44, -6, 20), grade, collection, m)
    box("Gate and courtyard terrace",(0,19.0,COURT-.33),(42.0,46.0,.60),collection,m["stone"],.045)
    for row,y in enumerate(np.arange(-3.68,42,1.34)):
        edges=np.arange(-21.0,22,1.72)+(.86 if row%2 else 0)
        for j,(a,b) in enumerate(zip(edges,edges[1:])):
            a,b=max(a,-20.96),min(b,20.96)
            if b-a>.15:
                flagstone("Courtyard paving", ((a+b)*.5,y,COURT-.051), (b-a-.022,1.315,.12),
                          collection, rng.choice(m["flagstones"]), wear)


def gate_wings(collection, materials):
    banks = ((-7.68, 1, 0), (-4.68, .70, .13), (4.68, .70, .13), (7.68, 1, 0))
    for x, width, recess in banks:
        front = GATE_Y - 1.43 + recess
        z = COURT
        box("Wing masonry infill", (x, front + .40, z + 1.69), (3.37 * width, .47, 3.37),
            collection, materials["masonry"], .039)
        for offset in np.linspace(-1.54, 1.54, 11):
            box("Gate wing timber panel", (x + offset * width, front + .065, z + 2.04),
                (.274 * width, .23, 3.52), collection, materials["oldwood"], .012)
        for offset in (-1.64, 0, 1.64):
            box("Framed wing door stile", (x + offset * width, front - .085, z + 2.07), (.17, .15, 3.65),
                collection, materials["oldwood"], .016)
        for height in (.40, 1.31, 3.03, 3.86):
            box("Framed wing door rail", (x, front - .09, z + height), (3.50 * width, .15, .16),
                collection, materials["oldwood"], .016)
        for offset in np.linspace(-1.42, 1.42, 12):
            box("Wing transom slat", (x + offset * width, front - .105, z + 3.59), (.061, .11, .51),
                collection, materials["oldwood"], .013)
        for height in (3.35, 3.76):
            box("Wing transom rail", (x, front - .139, z + height), (3.12 * width, .09, .077),
                collection, materials["wood"], .012)


def portal(collection,m):
    z=COURT
    for x in (-9.4,-6.8,-3.15,3.15,6.8,9.4):
        h=6.62 if abs(x)<4 else 4.75
        for y in (GATE_Y-1.84,GATE_Y+1.85):
            bearing_column("Main gate",x,y,z,h,.31 if abs(x)<4 else .235,collection,m)
    for y in (GATE_Y-1.86,GATE_Y+1.87):
        for h,d in ((5.21,.42),(5.93,.39),(6.77,.43)):
            box("Open bay lintel",(0,y,z+h),(7.75,.59,d),collection,m["wood"],.041)
        box("Recessed backing between the bay lintels", (0, y + .17, z + 5.58), (6.43, .22, .63),
            collection, m["oldwood"], .021)
        gate_frieze(0, y - .29, z + 6.37, 6.52, 7, collection, m)
        for x in (-7.1,7.1):
            for h in (3.94,4.70,5.0):
                box("Wing lintel",(x,y,z+h),(5.96,.51,.27),collection,m["wood"],.036)
            gate_frieze(x, y - .24, z + 4.28, 5.14, 6, collection, m)
        for x in (-1.65, 0, 1.65):
            bracket_stack("Intercolumn dougong", (x, y, z + 6.64), .77, collection, m)
        for x in (-8.15, -7.27, 7.27, 8.15):
            bracket_stack("Wing dougong", (x, y, z + 4.89), .66, collection, m)
        front = y - .313
        for height, length in ((5.09, 6.04), (5.30, 6.30), (6.71, 7.72)):
            box("Layered gate moulding", (0, front, z + height), (length, .15, .098),
                collection, m["oldwood"], .019)
    gate_wings(collection, m)
    roof("Central lifted roof",(0,GATE_Y,z+7.22),(10.4,5.95),2.03,.97,collection,m["eave"],m["oldwood"])
    ridge_finials("Central ridge finial", (0, GATE_Y, z + 10.15), 5.12, collection, m["eave"])
    for x in (-7.1,7.1):
        roof("Wing lifted roof",(x,GATE_Y,z+5.33),(6.62,5.08),1.46,.71,collection,m["eave"],m["oldwood"])
        ridge_finials("Wing ridge finial", (x, GATE_Y, z + 7.46), 3.25, collection, m["eave"])
    for x in (-3.16,3.16):
        box("Central connecting beam",(x,GATE_Y,z+6.68),(.66,4.51,.52),collection,m["wood"],.042)
    # The timber plaque is readable in the render. Convert text to local geometry.
    plaque=surface("Near black blue lacquer",(.016,.029,.033),.37)
    gilding=surface("Aged gilt plaque lettering",(.59,.389,.101),.40,.44)
    box("Gate plaque",(0,GATE_Y-2.24,z+6.02),(3.4,.23,.75),collection,plaque,.055)
    for height in (5.66, 6.38):
        box("Plaque gilt frame", (0, GATE_Y - 2.36, z + height), (3.42, .063, .049),
            collection, gilding, .020)
    font_path=Path("/System/Library/Fonts/Hiragino Sans GB.ttc")
    if font_path.is_file():
        data=bpy.data.curves.new("青云宗","FONT")
        data.font=bpy.data.fonts.load(str(font_path))
        data.body="青 云 宗"
        data.align_x="CENTER"
        data.align_y="CENTER"
        data.size=.49
        data.extrude=.016
        data.materials.append(gilding)
        label=bpy.data.objects.new("青云宗牌匾",data)
        collection.objects.link(label)
        label.location=(0,GATE_Y-2.38,z+6.02)
        label.rotation_euler=(math.pi/2,0,0)
        bpy.context.view_layer.objects.active=label
        label.select_set(True)
        bpy.ops.object.convert(target="MESH")
        bpy.context.object.select_set(False)


def hall(collection,m):
    z,y=COURT,32.5
    box("Hall masonry plinth",(0,y,z+.47),(16.3,10.4,.94),collection,m["stone"],.058)
    for s in range(5):
        box(f"Hall porch stair {s+1}",(0,y-7.2+s*.42,z+(s+1)*.175-.18),(6.15,.44,.36),
            collection,m["flagstones"][s%4],.026)
    for x in (-7.0,-4.0,-1.88,1.88,4.0,7.0):
        for v in (-4.21,4.1):
            bearing_column("Courtyard hall",x,y+v,z+.94,4.55,.215,collection,m)
    for x in (-5.44,5.44):
        box("Hall front screen frame",(x,y-3.73,z+2.62),(3.0,.28,3.35),
            collection,m["wood"],.036)
        for d in np.linspace(-1.33,1.33,9):
            box("Hall screen slat",(x+d,y-3.91,z+2.66),(.11,.095,3.26),collection,m["oldwood"],.014)
    for x in (-6.87,6.87):
        box("Hall side masonry",(x,y+.2,z+2.47),(.35,8.25,3.0),collection,m["masonry"],.031)
    box("Hall back masonry",(0,y+3.98,z+2.47),(13.7,.39,3.0),collection,m["masonry"],.031)
    roof("Hall tiled roof",(0,y,z+5.99),(17.6,11.02),2.31,.84,collection,m["eave"],m["oldwood"])
    for side in (-1,1):
        for y0 in (5.0,18.4,24.2):
            lantern("Court stone light",side*9.4,y0,z,.82,collection,m)


def build():
    scene=setup_scene("Cangyun • Qingyun sect gate")
    ground_group=group("Mountain shelf and distant ridges")
    structure=group("Stair, gate and forecourt")
    gardens=group("Pines, cliff toes and grasses")
    illumination=group("Mountain daylight and lanterns")
    m=material_set()
    xs=axis(((-1500,12),(-670,6.0),(-180,3.2),(-40,.71),(40,.71),(190,3.2),(670,6.0),(1500,12)))
    ys=axis(((-180,5),(-66,.68),(61,.68),(163,3.1),(660,4.6),(1290,7.5),(2440,12)))
    ground=terrain("Qingyun ridges and temple shelf",xs,ys,field,
                   lambda x,y:(1-smooth(4,6.4,abs(x)))*(1-smooth(-47,-41,y)),m,ground_group)
    bpy.context.view_layer.update()
    surface_tree=terrain_tree([ground]).tree
    rng=random.Random(71)
    fins = []
    for i,(x,y,w,d,h) in enumerate((
            (-31,-17,9,11,17),(23,-26,10,13,16),(-48,13,25,18,41),(47,14,20,18,34),
            (-67,48,33,32,61),(51,89,27,31,69),(-83,132,39,42,93),(115,168,45,39,112),
            (-121,198,37,45,75),(45,236,29,41,65),(196,296,62,69,143),
            (-43,106,21,30,69),(31,145,19,27,61),(-39,179,23,32,76),(43,211,25,30,83),
            (-55,263,24,38,103),(81,235,20,31,88),(39,371,25,40,115))):
        fins.append(rock_mass(f"Limestone fin {i+1:02}", gardens, m["cliff"],
                              (x, y, ground_at(surface_tree,x,y)-h*.43), (w,d,h),
                              rng.uniform(-9,8), rng, layers=40, sides=24, ground=surface_tree))
    for i, (x, y, width, height) in enumerate(((-7.7, -18.6, 1.8, 2.6), (-8.1, -15.5, 2.1, 3.4),
                                               (-6.9, -11.2, 1.18, 1.48), (7.8, -13.6, 1.88, 2.18))):
        rock_mass(f"Stair shoulder bedrock {i + 1}", gardens, m["cliff"],
                  (x, y, ground_at(surface_tree, x, y) - .30 * height),
                  (width, width * 1.22, height), rng.uniform(-.32, .29), rng, layers=16, sides=17)
    for i in range(60):
        x=rng.choice((-1,1))*rng.uniform(6.1,22.0)
        y=rng.uniform(-54,-6)
        a=rng.uniform(.15,.95)
        rock_mass(f"Stair side rock {i+1}",gardens,m["cliff"],(x,y,ground_at(surface_tree,x,y)-a*.38),
                  (a,a*.77,a*.85),a*.18,rng,layers=7,sides=10)
    hero=((-8.70,-18.55,1.33,1),(8.4,-34.7,.95,2),(-9.24,-13.7,.77,0),
          (10.4,-12.7,.91,3),(-14.5,7.7,1.17,1),(14.9,9.4,.98,2),
          (-12.8,22.7,.74,2),(13.6,26.2,.81,0))
    trees=[]
    for _ in range(2400):
        y=rng.uniform(-91,1000)
        x=rng.uniform(-540,565)
        if abs(x)<24 and y<70 or abs(x)<44 and -60<y<-8:
            continue
        trees.append((x,y,rng.uniform(.62,1.21),rng.randrange(4)))
    trees.extend(site for site in woodland_sites(RIDGE_WOODLAND, 2482)
                 if not (abs(site[0]) < 24 and site[1] < 75))
    bpy.context.view_layer.update()
    tree_ground = terrain_tree([ground, *fins]).tree
    tree_count = grove(tree_ground, gardens, m, hero, trees, 816)
    tufts=[]
    for _ in range(480):
        x=rng.choice((-1,1))*rng.uniform(5.64,18)
        y=rng.uniform(-57,-5)
        tufts.append((x,y,ground_at(surface_tree,x,y)-.015,rng.uniform(.25,.76)))
    grasses("Moss and grasses beside the steps",tufts,gardens,[m["pine1"],m["pine2"]],81)
    fern_bank("Ferns at the stair shoulder", surface_tree, STAIR_FERNS, gardens,
              [m["pine1"], m["pine2"]], 4902)
    platform_cladding(m,structure)
    portal(structure,m)
    hall(structure,m)
    for side in (-1,1):
        for x in (11.65,16.9):
            box("Outer courtyard wall",(side*x,GATE_Y+.7,COURT+1.25),(5.3,.65,2.5),
                structure,m["masonry"],.042)
            box("Wall cap",(side*x,GATE_Y+.7,COURT+2.55),(5.41,.83,.18),
                structure,m["eave"],.03)
        lantern("Gate light",side*5.84,-5.1,COURT,1.13,structure,m)
    sky(scene, illumination, (1, .82, .58), (.67, -.25, .71), (0, 865, 365), (
        CloudBand(62, 33, .012), CloudBand(139, 37, .008, 225),
        CloudBand(244, 44, .0052, 370), CloudBand(377, 55, .0032, 620),
    ), ClearAir((0, -14), 82, 199), ambient_strength=.53, horizon=(.56, .44, .34))
    area("Soft bounce at the gate", (-8, -22, 21), (0, -2, 13), 1600, (.87, .92, 1), 15, illumination)
    set_views(scene,VIEWS)
    scene["entry_marker"]="qingyun.gate_approach"
    scene["route_type"]="Authored stair, gate, courtyard and hall threshold"
    scene["tree_instances"]=tree_count
    return scene
