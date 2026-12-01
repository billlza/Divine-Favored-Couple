"""Sword Pavilion cave dwellings, stone house and planted terraces."""

import math
import random

import bpy
from mathutils import Vector
import numpy as np

from landscape import (
    LONG_CREST, SADDLE_CREST, Ridge, area, axis, ground_at, group, mesh_object,
    mix, mountains, noise, rock_mass, smooth, surface, terrain, terrain_tree, vertex_tint,
)
from architecture import beam, box, flagstone, profile_prism
from cliff_trail import cliff_brink, footway, ledge_profile, ledge_rim, wayside_plants
from dwellings import Cave, cave_front, cave_wall, lower_terrace, stepped_terrace, stone_house
from mountain_light import ClearAir, CloudBand, set_views, setup_scene, sky
from mountain_materials import material_set
from vegetation import WoodlandPatch, broadleaf_cover, fern_bank, grasses, grove, ledge_pine, woodland_sites

VIEWS={
    "Jiange_cliff_path": ((-13.8, -17.9, 6.0), (-1.3, 23.0, 5.4), 28, (1800, 1440)),
    "Jiange_overlook": ((-55, -66, 24.7), (3.4, 30.0, 7.6), 31, (1560, 1040)),
    "Jiange_terrace_trail": ((-7.08, -12.8, 3.18), (1.0, 26.5, 5.2), 24, (1536, 1440)),
}
CAVES = (Cave(16.4, 2.58, 3.95, 31.1), Cave(43.5, 2.33, 3.48, 29.8),
         Cave(57.4, 2.26, 3.66, 29.4, rise=11.0))
LOWER_STATIONS = (
    (-25.5, 10.0, -21.8), (-22.4, 20.0, -17.1), (-23.5, 28.0, -14.3),
    (-22.1, 35.0, -13.8), (-18.4, 44.0, -9.0), (-19.1, 52.0, -5.3),
    (-14.7, 62.0, -1.4), (-9.8, 71.0, 2.85),
)
RIDGES=(
    Ridge((-87, 104), 43, 56, 109, -.19, LONG_CREST),
    Ridge((-190, 184), 72, 85, 184, .23),
    Ridge((-120, 239), 58, 74, 183, .15, SADDLE_CREST),
    Ridge((-282, 269), 91, 118, 235, -.33),
    Ridge((-155, 329), 73, 106, 228, -.14),
    Ridge((-345, 425), 114, 133, 289, .18, SADDLE_CREST),
    Ridge((-190, 452), 92, 116, 248, .14, LONG_CREST),
    Ridge((-259, 555), 112, 146, 306, .21),
    Ridge((-502, 649), 144, 182, 372, -.14),
    Ridge((-144, 742), 144, 145, 262, .22, SADDLE_CREST),
    Ridge((-568, 879), 168, 196, 406, -.27),
    Ridge((-336, 982), 205, 221, 358, .23, LONG_CREST),
    Ridge((51, 1040), 203, 192, 358, -.18),
    Ridge((-699, 1230), 233, 221, 474, -.24, SADDLE_CREST),
    Ridge((-180, 1435), 273, 248, 493, .18),
    Ridge((-332, 1815), 346, 284, 602, -.22, LONG_CREST),
    Ridge((214, 1970), 321, 281, 623, .23, SADDLE_CREST),
    Ridge((-476, 2160), 417, 296, 682, .11),
)
GORGE_WOODLAND = (
    WoodlandPatch((-72, 96), (31, 45), 144), WoodlandPatch((-114, 176), (43, 57), 174),
    WoodlandPatch((-166, 234), (53, 78), 195), WoodlandPatch((-106, 301), (52, 64), 169),
    WoodlandPatch((-228, 372), (61, 79), 224), WoodlandPatch((-318, 458), (76, 89), 207),
)
LEDGE_FERNS = tuple(WoodlandPatch((x, y), (rx, ry), count, (.53, 1.07)) for x, y, rx, ry, count in (
    (-8.4, -6.0, .49, 1.8, 24), (-8.8, 9.4, .49, 1.6, 21),
    (4.8, -10.8, 1.3, 2.7, 41), (1.8, -5.6, .91, 2.1, 32),
    (6.3, 4.5, 1.5, 3.4, 53), (8.0, 8.4, 1.15, 2.1, 28),
    (6.8, 25.7, 1.5, 2.5, 38), (6.6, 36.7, 1.3, 1.8, 31), (5.7, 53.8, 1.4, 2.6, 39),
))


def shelf(y):
    return .025*(np.asarray(y)+43)+.18+.15*np.sin((y+37)*.045)


def approach_x(y):
    return -1.9+2.6*np.sin((y-8)*.044)+.8*np.sin(y*.083)


def terrace_steps(profile, count):
    x, y, z = np.asarray(profile).T
    bounds = np.linspace(y[0], y[-1], count + 1)
    stations = (bounds[:-1] + bounds[1:]) * .5
    return list(zip(np.interp(stations, y, x), stations, np.interp(stations, y, z),
                    np.diff(bounds), strict=True))


def lower_steps():
    return terrace_steps(LOWER_STATIONS, 110)


def upper_steps():
    cave = CAVES[-1]
    landing = cave.floor(shelf)
    profile = ((3.17, 52.4, landing), (3.18, 61.0, landing), (2.56, 66.2, landing - 2.15),
               (2.09, 73.5, landing - 5.40), (1.13, 79.0, landing - 8.10),
               (float(approach_x(84)), 84, float(shelf(84)) + .075))
    return terrace_steps(profile, 58)


def footpaths(x, y):
    edge = abs(x - approach_x(y)) + .21 * noise(x, y, 2.25, 202)
    main = (1 - smooth(.66, 1.73, edge)) * (1 - smooth(82, 89, y))
    for cave in CAVES[:2]:
        court = (1 - smooth(1.45, cave.radius + 1.35, abs(y - cave.y))) * smooth(1.8, 5.0, x)
        main = np.maximum(main, court * .71)
    return main


def field(x,y):
    wild=mountains(x,y,RIDGES,-133+.032*np.maximum(y,0),430)
    plateau = ledge_profile(x, y) * (1 - smooth(109, 169, y)) * smooth(-108, -65, y)
    high = shelf(y) + .61 * noise(x, y, 4.2, 168) + .118 * noise(x, y, 1.7, 175)
    pressed = shelf(y) + .046 * noise(x, y, 1.4, 138)
    high = mix(high, pressed, 1 - smooth(.74, 2.33, abs(x - approach_x(y))))
    # The stone house and front of both caves share the same mountain shelf.
    for cave in CAVES[:2]:
        mask=(1-smooth(2.9,6.3,abs(y-cave.y)))*smooth(5,9,x)*(1-smooth(34,40,x))
        high=mix(high,cave.floor(shelf)-.075,mask)
    ground = mix(wild, high, plateau)
    # Reserve the low route's hewn stone treads where it rejoins the upper ledge.
    lower_x, lower_y, lower_z = np.asarray(LOWER_STATIONS).T
    near_stair = 1 - smooth(1.1, 2.55, abs(x - np.interp(y, lower_y, lower_x)))
    near_stair *= smooth(8.2, 10, y) * (1 - smooth(71, 73.0, y))
    bed = np.interp(y, lower_y, lower_z) - .46
    return mix(ground, np.minimum(ground, bed), near_stair)


def cliff_face(y,z):
    shear = y + .31 * z + 2.4 * noise(y, z, 16, 815)
    bedding = z + .27 * y + 3.8 * noise(y, z, 21, 912)
    beds = 1.26 * np.tanh(4.2 * noise(.33 * shear, bedding, 6.0, 204))
    slabs = 2.5 * np.tanh(2.9 * noise(shear, .31 * z, 11.8, 721))
    joints = 1 - smooth(.025, .30, abs(noise(shear, .49 * z, 4.5, 752)))
    chips = .56 * noise(shear, bedding, 1.9, 745) + .23 * noise(shear, bedding, .78, 763)
    shoulder = 4.2 * np.sin(y * .081 + .13) + 2.2 * np.sin(y * .168 - z * .010)
    wall = 14.1 + shoulder + beds + slabs + 1.48 * joints + chips
    laminae = np.tanh(4.3 * noise(.43 * shear, bedding, 3.62, 841))
    joints_crossing_beds = 1 - smooth(.02, .19, abs(noise(shear, .57 * z, 3.8, 495)))
    wall += .68 * laminae + .56 * joints_crossing_beds
    wall += .068 * np.maximum(z - 25, 0)
    for cave in CAVES:
        cy, h = cave.y, cave.height
        center = 8.22 if cave.rise else 13.0 + 1.67 * np.sin(cy * .13)
        seat = (1 - smooth(2.0, 8.9, abs(y - cy))) * (
            1 - smooth(h * .55, h * 1.96, abs(z - cave.floor(shelf) - h * .37)))
        wall=mix(wall,center+.55*noise(y,z,3.0,17),seat*.82)
    # Flaring strata beneath the upper walk tie its projecting end into the cliff.
    upper_cave = CAVES[-1]
    below = z - upper_cave.floor(shelf)
    center_y = upper_cave.y - 4.1 + .19 * below
    taper = (1 - smooth(2.3, 10.4, abs(y - center_y))) * smooth(-16, -7, below)
    taper *= 1 - smooth(-2.4, -.36, below)
    spur = 2.01 + .067 * below + 1.35 * noise(y, z * .80, 4.8, 95)
    return mix(wall, np.minimum(wall, spur), taper * .96)


def garden_stones(center, width, length, collection, materials, rng):
    x, y, z = center
    for course, height in enumerate((.020, .236, .463, .684)):
        for side in (-1, 1):
            along = np.linspace(-length * .49, length * .49, 8)
            end = np.linspace(-width * .47, width * .47, 7)
            along[1:-1] += [rng.uniform(-.34, .34) for _ in along[1:-1]]
            end[1:-1] += [rng.uniform(-.25, .25) for _ in end[1:-1]]
            edges = (
                [(x + side * (width * .5 - course * .027), y + (a + b) * .5, .43, b - a - .015)
                 for a, b in zip(along, along[1:])],
                [(x + (a + b) * .5, y + side * (length * .5 - course * .027), b - a - .015, .43)
                 for a, b in zip(end, end[1:])],
            )
            for edge in edges:
                for sx, sy, w, d in edge:
                    slab = flagstone("Garden retaining stone",
                                     (sx+rng.uniform(-.064,.064), sy+rng.uniform(-.064,.064),
                                      z+height+rng.uniform(-.044,.036)),
                                     (w*rng.uniform(.99,1.16),d*rng.uniform(.98,1.14),.27),
                                     collection, rng.choice(materials), rng)
                    slab.rotation_euler.z = rng.uniform(-.115, .115)


def beds(collection,m,ground):
    rng=random.Random(9165)
    stems=surface("Chrysanthemum stems and leaves",(.072,.145,.031),.75)
    petals=[surface("Yellow chrysanthemum",(.63,.315,.026),.68),
            surface("Russet chrysanthemum",(.45,.072,.019),.73)]
    cactus=surface("Matte wax on cactus",(.079,.231,.101),.51)
    layouts=((-6.16,1.3,4.25,5.8,"flowers"),(-5.65,19.6,4.3,5.3,"cacti"),(3.9,29.2,4.0,7.1,"green"))
    for px,py,w,d,kind in layouts:
        z=ground_at(ground,px,py)
        soil = z + .752
        box(f"Raised {kind} soil",(px,py,soil-.435),(w-.11,d-.11,.87),collection,m["earth"],.054)
        garden_stones((px, py, z), w, d, collection, m["flagstones"], rng)
        if kind=="cacti":
            for j in range(14):
                x=px+rng.uniform(-w*.41,w*.41)
                y=py+rng.uniform(-d*.40,d*.40)
                height=rng.uniform(.62,1.55)
                zz=soil-.028
                beam("Ribbed cactus stem",(x,y,zz),(x+.09,y+.1,zz+height),rng.uniform(.15,.26),
                    collection,cactus,vertices=11)
                for v in range(rng.randrange(1,4)):
                    a=rng.uniform(0,math.tau)
                    side=Vector((math.cos(a),math.sin(a),0))
                    root=Vector((x,y,zz+height*rng.uniform(.31,.72)))
                    elbow=root+side*rng.uniform(.19,.37)+Vector((0,0,.10))
                    end=elbow+side*.045+Vector((0,0,rng.uniform(.24,.54)))
                    beam("Cactus arm",root,elbow,.107,collection,cactus,vertices=9)
                    beam("Cactus arm tip",elbow,end,.098,collection,cactus,vertices=9)
        else:
            greens=[]
            vertices,faces,inds=[],[],[]
            for j in range(168):
                x=px+rng.uniform(-w*.45,w*.45)
                y=py+rng.uniform(-d*.45,d*.45)
                h=rng.uniform(.30,.67)
                greens.append((x,y,soil-.008,rng.uniform(.38,.77)))
                if kind=="green" or (abs(y - py) > d * .34 and j % 3):
                    continue
                p=Vector((x,y,soil+h))
                for ring in (0,1):
                    for k in range(12):
                        a=math.tau*k/12+.26*ring
                        direction=Vector((math.cos(a),math.sin(a),0))
                        across=Vector((-direction.y,direction.x,0))
                        length=rng.uniform(.065,.105)*(1+.27*ring)
                        outer=p+direction*length+Vector((0,0,.021+ring*.010))
                        offset=len(vertices)
                        vertices.extend((tuple(p+direction*.009),tuple(p+direction*length*.61+across*.019),
                                         tuple(outer),tuple(p+direction*length*.61-across*.019)))
                        faces.append((offset,offset+1,offset+2,offset+3))
                        inds.append(0 if j % 6 < 2 else 1)
                beam("Chrysanthemum stem",(x,y,soil-.012),p,.010,collection,stems,vertices=5)
            broadleaf_cover(f"Foliage in {kind} garden", greens, collection, [m["pine1"], m["pine2"], stems], 52)
            if faces:
                obj=mesh_object("Chrysanthemum heads",vertices,faces,collection,petals[0],"chrysanthemum")
                obj.data.materials.append(petals[1])
                obj.data.polygons.foreach_set("material_index",inds)



def cliff_greenery(collection,m):
    rng=random.Random(6271)
    vertices,faces,tints=[],[],[]
    colonies = [(y, z, rng.uniform(.6, 2.2), 1.38) for y, z in (
        (rng.uniform(-19, 87), rng.triangular(2.8, 58, 13.4)) for _ in range(322))
        if rng.random() < .63 + .24 * float(noise(y, z, 11, 294))]
    colonies.extend(((26.9, 8.4, 1.5, 2.6), (40.5, 19.8, 1.7, 2.3), (51.7, 19.3, 1.8, 2.7),
                    (67.7, 12.7, 2.0, 2.1), (30.3, 34.1, 1.6, 2.2), (18.7, 31.0, 1.4, 2.55)))
    for cy, cz, spread, vertical_spread in colonies:
        for j in range(rng.randrange(14,29)):
            y=cy+rng.uniform(-spread,spread)
            z=cz+rng.uniform(-spread*vertical_spread*.72,spread*.58)
            if any(abs(y - cave.y) < .91 * cave.radius and
                   abs(z - cave.floor(shelf) - cave.height * .54) < .54 * cave.height for cave in CAVES):
                continue
            p=Vector((float(cliff_face(y,z))-.13,y,z))
            if j%3==0:
                branch=Vector((float(cliff_face(y+.17,z-.42))-.098,y+.17,z-.42))
                beam("Roots on the rock face",p,branch,.021,collection,m["oldwood"],vertices=6)
            for _ in range(rng.randrange(2,5)):
                a=rng.uniform(0,math.tau)
                leaf_length=rng.uniform(.14,.41)
                forward=Vector((-.10,math.cos(a),math.sin(a)))*leaf_length
                across=Vector((-.14,-math.sin(a),math.cos(a)))*leaf_length*.29
                idx=len(vertices)
                vertices.extend((tuple(p),tuple(p+forward*.50+across),
                                 tuple(p+forward+Vector((-.08,0,0))),tuple(p+forward*.49-across)))
                faces.append((idx,idx+1,idx+2,idx+3))
                tints.append(rng.randrange(3))
    obj=mesh_object("Fern and moss colonies clinging to cliff joints",vertices,faces,collection,m["pine0"],"cliff_vegetation")
    obj.data.materials.append(m["pine1"])
    obj.data.materials.append(surface("Gold and olive leaves among the rock joints", (.148, .118, .041), .78))
    obj.data.polygons.foreach_set("material_index",tints)


def hanging_pine(collection, materials):
    y, z = 48.8, 19.8
    cliff_x = float(cliff_face(y, z))
    outline = ((-2.3, -.9), (-1.55, -2.4), (-.58, -2.8), (1.29, -1.8),
               (2.54, -.62), (2.03, -.14), (.95, 0), (-.76, 0), (-1.87, -.28))
    rock = profile_prism("Pine rooting ledge", (cliff_x + 1.08, y, z), outline, 5.6, collection,
                         materials["cliff"], turn=math.pi/2, bevel=.13)
    for vertex in rock.data.vertices:
        if vertex.co.y > 0:
            vertex.co.y *= 1 - .115 * abs(vertex.co.x) + .096 * vertex.co.z
    rock.data.update()
    vertex_tint(rock, [(.114, .132, .114)] * len(rock.data.vertices), "RockTint")
    palette = [materials[f"pine{i}"] for i in range(3)]
    pine = ledge_pine("Pine leaning from the high cliff", collection, [materials["bark"], *palette], 807)
    pine.location = (cliff_x - .84, y, z - .09)
    pine.rotation_euler = (.10, .41, math.pi - .10)
    pine.scale = (1.58, 1.38, 1.52)


def cliff_buttresses(collection, material):
    rng = random.Random(467)
    for index, (y, width, depth, height) in enumerate(((-12, 2.6, 4.0, 27), (4.8, 2.3, 3.5, 19),
            (28.6, 3.2, 4.2, 30), (68.9, 3.45, 4.6, 37))):
        bottom = float(shelf(y)) - 1.4
        x = max(float(cliff_face(y, bottom + 3)) - .52, 8.8)
        rock_mass(f"Broken cliff buttress {index + 1}", collection, material,
                  (x, y, bottom), (width, depth, height), rng.uniform(1.0, 3.0),
                  rng, layers=28, sides=22)


def build():
    scene=setup_scene("Cangyun • Jiange cliff dwellings")
    geol=group("Cliff face and drop")
    dwellings=group("Dwellings and cliff path")
    plants=group("Pines and cultivation beds")
    lights=group("Daylight, valley cloud and lanterns")
    m=material_set()
    xs=axis(((-1350,12),(-600,6.0),(-146,3.2),(-39,.71),(-27,.41),(25,.48),(146,3.2),(650,8),(1180,12)))
    ys=axis(((-180,5.6),(-59,.48),(85,.72),(163,2.6),(610,4.4),(1230,7.5),(2550,12)))
    ground = terrain("Jiange ledge and mountain drop", xs, ys, field, footpaths, m, geol, trail_rock=.67)
    bpy.context.view_layer.update()
    tree=terrain_tree([ground]).tree
    wall=cave_wall(geol, m, CAVES, shelf, cliff_face)
    cliff_buttresses(geol, m["cliff"])
    cliff_brink(tree, geol, dwellings, plants, m)
    lower = lower_steps()
    lower_terrace(lower, dwellings, m)
    upper = upper_steps()
    stepped_terrace("Upper gallery", upper, dwellings, m, back_x=24, drop=9.0,
                    bed_material=m["cliff"], nose=4.2)
    grasses("Cliff plants above the lower steps",
            [(x + .98, y, z - .16, .40 + .24 * float(noise(y, z, 6.2, 279)))
             for x, y, z, _ in lower[::2]],
            plants, [m["pine1"], m["pine2"]], 661)
    rng=random.Random(588)
    fins = []
    for i,(x,y,w,d,h) in enumerate((
            (-60,34,19,28,61),(-71,85,24,33,79),(-121,122,31,37,114),
            (-155,206,37,44,138),(-105,252,32,49,119),(-214,301,48,53,141),
            (-289,335,47,57,138),(-143,355,45,54,129),(-385,473,67,61,177),
            (-69,151,18,24,79),(-102,198,25,32,96),(-144,279,32,38,113),(-178,337,34,43,128))):
        fins.append(rock_mass(f"Distant cliff fin {i+1:02}",geol,m["cliff"],(x,y,ground_at(tree,x,y)-h*.44),
                             (w,d,h),rng.uniform(-14,12),rng,layers=39,sides=24,ground=tree))
    for i in range(65):
        y=rng.uniform(-51,60)
        x=rng.choice((rng.uniform(-10,-8),rng.uniform(5.7,10.7)))
        if any(abs(y-cave.y)<3.5 and x>0 for cave in CAVES):
            continue
        a=rng.uniform(.18,1.05)
        rock_mass(f"Shelf boulder {i+1}",geol,m["cliff"],(x,y,ground_at(tree,x,y)-a*.40),
                  (a,a*.86,a*.93),a*.19,rng,layers=8,sides=11)
    footway(tree, approach_x, dwellings, m)
    wear = random.Random(3277)
    for cave in CAVES:
        cy, level = cave.y, cave.floor(shelf)
        stop = float(cliff_face(cy, level + cave.height * .49)) - 3.18
        start = 3.65 if cave.rise else float(approach_x(cy)) + .74
        for x in np.arange(start, stop + .32, .67):
            z = level - .066 if cave.rise else ground_at(tree, x, cy)
            box("Cave side path slab",(x,cy+rng.uniform(-.15,.15),z+.021),(.69,1.61,.17),
                dwellings,rng.choice(m["flagstones"]),.040)
    cave_front(dwellings, m, lights, CAVES, shelf, cliff_face)
    cliff_greenery(plants,m)
    hanging_pine(plants, m)
    house_x, house_y = -5.15, 29.2
    house_z = ground_at(tree, house_x, house_y)
    stone_house(house_x, house_y, house_z, dwellings, m)
    store_x, store_y = 8.25, 2.35
    stone_house(store_x, store_y, ground_at(tree, store_x, store_y), dwellings, m,
                name="Cliff storehouse", scale=.70)
    for x, y in zip(np.linspace(approach_x(24.3) - 1, house_x, 9), np.linspace(24.3, 26.31, 9), strict=True):
        flagstone("Stone house approach slab", (x, y, ground_at(tree, x, y) + .025),
                  (.64, .95, .13), dwellings, m["flagstones"][2], wear)
    beds(plants,m,tree)
    wayside_plants(tree, approach_x, CAVES, plants, m)
    reeds = (
        WoodlandPatch((2.48, 6.8), (1.52, 2.8), 83, (.76, 1.44)),
        WoodlandPatch((-6.92, 10.0), (1.12, 1.85), 59, (.68, 1.22)),
        WoodlandPatch((6.64, 33.5), (1.35, 1.68), 45, (.54, 1.08)),
    )
    straw = surface("Sun-dried field grasses", (.27, .175, .055), .79)
    grasses("Dry grass beyond the planted terraces",
            [(x, y, ground_at(tree, x, y) - .025, scale) for x, y, scale, _ in woodland_sites(reeds, 289)],
            plants, [straw, m["pine2"], m["pine1"]], 735)
    hero = tuple((float(ledge_rim(y)) + inset, y, scale, variant) for y, inset, scale, variant in (
        (-25.2, 2.08, .79, 2), (16.4, 2.65, .82, 0), (38.0, 2.85, 1.05, 3),
        (46.2, 2.38, .84, 2), (61.8, 2.78, 1.11, 1),
    )) + ((7.9,57.8,.89,0),(7.3,-13.8,.63,1),(6.9,-24.5,.69,3))
    trees=[]
    for _ in range(1450):
        x,y=rng.uniform(-637,-31),rng.uniform(-65,1110)
        trees.append((x,y,rng.uniform(.51,1.12),rng.randrange(4)))
    trees.extend(site for site in woodland_sites(GORGE_WOODLAND, 3391) if site[0] < -22)
    bpy.context.view_layer.update()
    tree_count = grove(terrain_tree([ground, *fins]).tree, plants, m, hero, trees, 1588)
    tufts=[]
    for _ in range(570):
        y=rng.uniform(-50,68)
        x=rng.uniform(-9.3,9)
        if abs(x-approach_x(y))<1.38 or any(abs(y-cave.y)<3.8 and x>3 for cave in CAVES):
            continue
        tufts.append((x,y,ground_at(tree,x,y)-.023,rng.uniform(.25,.68)))
    grasses("Ledge grasses and small ferns",tufts,plants,[m["pine1"],m["pine2"]],155)
    fern_bank("Ferns rooted beside the cliff path", tree, LEDGE_FERNS, plants,
              [m["pine1"], m["pine2"]], 5303)
    sky(scene, lights, (1, .67, .42), (-.67, -.26, .72), (-300, 920, 275), (
        CloudBand(-55, 45, .013), CloudBand(11, 22, .0098, 157),
        CloudBand(72, 25, .0074, 370), CloudBand(138, 27, .0048, 690),
    ), ClearAir((5, 14), 31, 113), ambient_strength=.53,
        horizon=(1.22, .85, .65), cloud_tint=(1.05, .93, .86))
    area("Soft cliff bounce", (-13, -13, 17), (15, 24, 5), 1900, (.91, .94, 1), 19, lights)
    set_views(scene,VIEWS)
    scene["entry_marker"]="jiange.cliff_path"
    scene["route_type"] = "Three excavated chambers linked by ledge routes and planted terraces"
    scene["tree_instances"]=tree_count
    scene["cliff_object"]=wall.name
    return scene
