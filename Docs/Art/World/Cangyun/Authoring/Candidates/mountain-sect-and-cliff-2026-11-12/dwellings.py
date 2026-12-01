"""Excavated cliff solid and small stone and timber dwellings."""

import math
import random
from dataclasses import dataclass

import bmesh
import bpy
import numpy as np

from landscape import axis, mesh_object, mix, noise, require, smooth, vertex_tint
from architecture import beam, box, dressed_stone, flagstone, lantern, profile_prism, rail, roof


@dataclass(frozen=True)
class Cave:
    y: float
    radius: float
    height: float
    back: float
    rise: float = 0

    def floor(self, shelf):
        return float(shelf(self.y)) + self.rise

def recalc(obj):
    bm=bmesh.new()
    try:
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        require(not any(e.is_boundary for e in bm.edges),f"Open wall shell: {obj.name}")
        bm.to_mesh(obj.data)
    finally:
        bm.free()
    obj.data.update()


def arch_points(center, radius, height, floor):
    spring=floor+.59*height
    return [(center-radius,floor),(center+radius,floor)]+[
        (center+radius*math.cos(a),spring+.41*height*math.sin(a)) for a in np.linspace(0,math.pi,36)
    ]


def cave_wall(collection, m, caves, shelf, cliff_face):
    ys = axis(((-74, 2.2), (-16, .57), (63, .31), (103, .76), (162, 2.5)))
    zs = axis(((-168, 4.1), (-20, 1.35), (-5, .48), (32, .32), (58, .76), (165, 2.9)))
    y,z=np.meshgrid(ys,zs)
    x=cliff_face(y,z)
    rows,cols=x.shape
    n=rows*cols
    front=np.stack((x,y,z),axis=-1).reshape(-1,3)
    rear=np.stack((np.full_like(x,93)+.014*z,y,z),axis=-1).reshape(-1,3)
    faces=[]
    for j in range(rows-1):
        for i in range(cols-1):
            a=j*cols+i
            faces.extend(((a,a+cols,a+cols+1,a+1),(n+a,n+a+1,n+a+cols+1,n+a+cols)))
    perimeter=([i for i in range(cols)]+[j*cols+cols-1 for j in range(1,rows)]
               +[(rows-1)*cols+i for i in range(cols-2,-1,-1)]+[j*cols for j in range(rows-2,0,-1)])
    faces.extend((a,b,n+b,n+a) for a,b in zip(perimeter,perimeter[1:]+perimeter[:1]))
    wall=mesh_object("Fractured cliff with excavated rooms",np.concatenate((front,rear)).tolist(),faces,
                     collection,m["cliff"],"solid_cliff")
    wall.data.materials.append(m["masonry"])
    s=.41+.28*noise(y+z*.18,z*3.0,10.0,53)+.18*noise(y+z*.15,z*6,5.5,55)
    colors=mix(np.array((.040,.053,.066)),np.array((.200,.199,.186)),s[...,None])
    moss=smooth(.48,.72,.52+.36*noise(y,z,12.7,96))*smooth(-45,3,z)
    colors=mix(colors,np.array((.066,.102,.045)),moss[...,None]*.32)
    vertex_tint(wall,np.tile(colors.reshape(-1,3),(2,1)),"RockTint")
    recalc(wall)
    for i, cave in enumerate(caves, 1):
        shape = arch_points(cave.y, cave.radius, cave.height, cave.floor(shelf))
        count=len(shape)
        points=[(x0,a,b) for x0 in (1.3,cave.back) for a,b in shape]
        cutter_faces=[tuple(reversed(range(count))),tuple(range(count,2*count))]
        cutter_faces.extend((a,(a+1)%count,count+(a+1)%count,count+a) for a in range(count))
        cutter=mesh_object(f"Excavation {i}",points,cutter_faces,collection,m["cliff"],"cutter")
        cutter.data.materials.append(m["masonry"])
        for p in cutter.data.polygons:
            p.material_index=1
        recalc(cutter)
        before=len(wall.data.polygons)
        mod=wall.modifiers.new(f"Excavated cavity {i}","BOOLEAN")
        mod.operation="DIFFERENCE"
        mod.solver="EXACT"
        mod.object=cutter
        bpy.context.view_layer.objects.active=wall
        bpy.ops.object.modifier_apply(modifier=mod.name)
        require(len(wall.data.polygons)!=before,"Cave Boolean left cliff unchanged")
        bpy.data.objects.remove(cutter,do_unlink=True)
    for p in wall.data.polygons:
        p.use_smooth=p.material_index==0
    return wall


def cave_front(collection, m, lights, caves, shelf, cliff_face):
    wear = random.Random(3989)
    for i, cave in enumerate(caves, 1):
        cy, r, h, back = cave.y, cave.radius, cave.height, cave.back
        floor = cave.floor(shelf)
        entrance = float(cliff_face(cy, floor + h * .49))
        prefix = f"Cave {i}"
        box(f"{prefix} • threshold to interior", ((entrance - 3.8 + back) * .5, cy, floor - .13),
            (back - entrance + 3.8, r * 1.87, .32), collection, m["flagstones"][(i - 1) % 4], .035)
        spring = floor + .59 * h
        for sign in (-1, 1):
            for j in range(5):
                z = floor + (j + .5) * (spring - floor) / 5
                y = cy + sign * (r + .24)
                x = float(cliff_face(y, z)) - .08
                dressed_stone(f"{prefix} • jamb stone", (x, y, z),
                              (.49, .63, (spring - floor) / 5), collection, m["flagstones"][(i + j) % 4],
                              wear, turn=math.pi / 2)
        divisions = np.linspace(0, math.pi, 15)
        for j, (start, end) in enumerate(zip(divisions, divisions[1:])):
            a, b = start + .011, end - .011
            rim = wear.uniform(.27, .53)
            outline = (((r + .035) * math.cos(a), (.41 * h + .04) * math.sin(a)),
                       ((r + rim) * math.cos(a), (.41 * h + rim) * math.sin(a)),
                       ((r + rim) * math.cos(b), (.41 * h + rim) * math.sin(b)),
                       ((r + .035) * math.cos(b), (.41 * h + .04) * math.sin(b)))
            x = min(float(cliff_face(cy + u, spring + z)) for u, z in outline) + .05
            profile_prism(f"{prefix} • radial voussoir", (x, cy, spring), outline, .56 + rim * .40,
                          collection, m["flagstones"][(i + j) % 4], turn=math.pi / 2, bevel=.031)
        door_x = entrance + 1.03
        lintel = h * .65
        for sign in (-1, 1):
            for offset in (.53, .67, .81):
                box(f"{prefix} • recessed shutter plank", (door_x, cy + sign * offset * r, floor + lintel * .45),
                    (.14, .135 * r, lintel * .89), collection, m["oldwood"], .021)
            box(f"{prefix} • shutter brace", (door_x - .09, cy + sign * .65 * r, floor + .67),
                (.12, .45 * r, .13), collection, m["wood"], .019)
            box(f"{prefix} • door post", (door_x, cy + sign * r * .83, floor + lintel * .5),
                (.26, .24, lintel), collection, m["oldwood"], .024)
        box(f"{prefix} • carved lintel", (door_x, cy, floor + lintel), (.28, r * 1.74, .23),
            collection, m["wood"], .028)
        for offset in np.linspace(-r * .61, r * .61, 11):
            box(f"{prefix} • transom", (door_x, cy + offset, floor + lintel + .18),
                (.14, .066, .34), collection, m["oldwood"], .011)
        lantern(f"{prefix} lamp", entrance - .45, cy - r - .60, floor, .48, collection, m)
        lamp=bpy.data.lights.new(f"{prefix} interior light","POINT")
        lamp.energy=136
        lamp.color=(1,.52,.22)
        lamp.shadow_soft_size=.51
        o=bpy.data.objects.new(lamp.name,lamp)
        lights.objects.link(o)
        o.location=(entrance+2.7,cy+.73,floor+1.74)
        box(f"{prefix} bench",(entrance+5.9,cy+r*.63,floor+.45),(1.67,.54,.17),
            collection,m["oldwood"],.035)
        for d in (-.63,.63):
            box(f"{prefix} bench foot",(entrance+5.9+d,cy+r*.63,floor+.21),(.14,.43,.43),
                collection,m["oldwood"],.024)
        marker=bpy.data.objects.new(f"jiange.cave_{i}.threshold",None)
        collection.objects.link(marker)
        marker.location=(entrance-2.0,cy,floor+.03)
        marker.empty_display_size=.35


def stepped_terrace(name, steps, collection, materials, *, back_x, drop, bed_material, nose=0):
    """Seat the stair and parapet on a rock shelf extending into the cliff."""
    wear = random.Random(4631)
    sections = []
    for i, (x, y, z, tread) in enumerate(steps):
        box(f"{name} stair {i + 1}", (x, y, z - .18),
            (1.75, tread + .015, .33), collection, materials["stone"], .019)
        flagstone(f"{name} paving", (x, y, z - .028),
                  (1.69, tread - .016, .066), collection, wear.choice(materials["flagstones"]), wear)
        if i % 2 == 0 or i == len(steps) - 1:
            bulge = float(noise(y, z, 6.1, 219))
            lip = x - 1.13 - .28 * bulge
            edge = y - tread * .5 if i == 0 else y + tread * .5 if i == len(steps) - 1 else y
            retreat = max(.21 * drop, nose * 1.27) + drop * .1225 * bulge
            toe = min(lip + retreat, back_x - .6)
            sections.append(((lip, edge, z - .19), (lip - .68 + .91 * bulge, edge, z - drop * .225),
                             (toe, edge, z - drop * .9),
                             (back_x, edge, z - drop), (back_x, edge, z - .14)))
    if nose:
        start = sections[0]
        for extension, settling in ((.46, 1.25), (1, 3.7)):
            sections.insert(0, tuple((mix(x, back_x - .32, extension * .87),
                                      y - nose * extension, z - settling) for x, y, z in start))
    width = len(sections[0])
    verts = [point for section in sections for point in section]
    faces = [(i * width + a, (i + 1) * width + a, (i + 1) * width + b, i * width + b)
             for i in range(len(sections) - 1) for a, b in zip(range(width), (*range(1, width), 0), strict=True)]
    faces.extend((tuple(reversed(range(width))), tuple(range(len(verts) - width, len(verts)))))
    bed = mesh_object(f"Rock shelf beneath {name.lower()}", verts, faces, collection, bed_material, "rock_shelf")
    recalc(bed)
    colors = [(.105 + .039 * n, .122 + .048 * n, .109 + .039 * n)
              for _, y, z in verts for n in (float(noise(y, z, 10.2, 421)),)]
    vertex_tint(bed, colors, "RockTint")
    rail(f"{name} railing", [(x - .99, y, z) for x, y, z, _ in steps[::4]],
         collection, materials["oldwood"], height=.88, thickness=.057)
    return bed


def lower_terrace(steps, collection, materials):
    stepped_terrace("Lower terrace", steps, collection, materials, back_x=-7.6, drop=20,
                    bed_material=materials["ledge"])
    x, y, z, _ = min(steps, key=lambda step: abs(step[1] - 33))
    x += 2.16
    box("Lower lookout plinth", (x, y, z - .09), (2.64, 3.08, .27), collection, materials["stone"], .049)
    for dx in (-.96, .96):
        for dy in (-1.06, 1.06):
            beam("Lower lookout post", (x + dx, y + dy, z), (x + dx, y + dy, z + 1.84),
                 .102, collection, materials["oldwood"])
        box("Lower lookout side beam", (x + dx, y, z + 1.74), (.19, 2.37, .22),
            collection, materials["wood"], .024)
    roof("Lower lookout roof", (x, y, z + 1.88), (2.99, 3.16), .62, .16,
         collection, materials["roof"], materials["oldwood"], slate=True)


def stone_house(x, y, z, collection, m, *, name="Stone house", scale=1):
    width, depth = 7.85, 5.45
    rng = random.Random(336)

    def point(u, v, h):
        return x + u * scale, y + v * scale, z + h * scale

    def block(label, local, size, material, *, stone=False, turn=0):
        dims = tuple(s * scale for s in size)
        if stone:
            return dressed_stone(f"{name} {label}", point(*local), dims, collection, material, rng, turn=turn)
        return box(f"{name} {label}", point(*local), dims, collection, material, .031 * scale)

    block("floor", (0, 0, -.13), (width, depth, .30), m["stone"])
    for j in range(8):
        zz = .22 + .37 * j
        for side in (-1,1):
            for k in range(8):
                dy=-depth*.5+(k+.5)*depth/8
                block("side masonry", (side * (width * .5 - .18), dy, zz),
                      (depth/8-.009, .41, .373), rng.choice(m["flagstones"]), stone=True, turn=math.pi/2)
        for side in (-1,1):
            edges = np.linspace(-width * .5, width * .5, 12)
            edges[1:-1] += [rng.uniform(-.071, .079) + (-1)**j * .09 for _ in edges[1:-1]]
            for a, b in zip(edges,edges[1:]):
                if side==-1 and j<6 and a<.92 and b>-.92:
                    continue
                block("end masonry", ((a+b)*.5, side*(depth*.5-.18), zz),
                      (b-a-.009,.45,.373), rng.choice(m["flagstones"]), stone=True)
    for a in (-1.10,1.10):
        block("open door jamb", (a, -depth*.5-.02, 1.19), (.20,.34,2.38), m["oldwood"])
    block("open door lintel", (0,-depth*.5-.02,2.42), (2.46,.36,.26), m["oldwood"])
    for side in (-1, 1):
        end = [(-2.57, 0), (2.57, 0), (2.57, .18), (1.72, .34), (.92, .56),
               (0, 1.42), (-.92, .56), (-1.72, .34), (-2.57, .18)]
        profile_prism(f"{name} gable", point(side * 3.65, 0, 2.91),
                      [(u * scale, v * scale) for u, v in end], .34 * scale, collection,
                      m["masonry"], turn=math.pi/2)
    roof(f"{name} slate", point(0,0,3.09), ((width+.66)*scale,(depth+.84)*scale), 1.21*scale,.051*scale,
         collection,m["roof"],m["oldwood"], slate=True)
    lantern(f"{name} approach lantern", *point(2.05,-depth*.5-.43,0), .64*scale,collection,m)
