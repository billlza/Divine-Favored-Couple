"""Branch sprays, rooted grove instances and field boundaries beyond the playable lane."""
import math
from pathlib import Path
import random

import bpy
import numpy as np
from mathutils import Vector

from build_valley import prism
from build_wanqing_region_study import scatter_object
from elm_boughs import model_landing_boughs
from landscape import grid, ground_at, mesh_object, noise, smooth, surface


def leafy_material():
    material = surface("Elm branch sprays", (.10,.14,.05), .81)
    image = bpy.data.images.load(str(Path(__file__).resolve().parent / "Textures/pingxi_elm_bough.png"), check_existing=True)
    image.pack()
    material["walk_cutout"] = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    photo = nodes.new("ShaderNodeTexImage")
    photo.image, photo.label = image, "Foliage color and coverage"
    shader = nodes["Principled BSDF"]
    links.new(photo.outputs["Color"], shader.inputs["Base Color"])
    links.new(photo.outputs["Alpha"], shader.inputs["Alpha"])
    return material


def add_spray(vertices, faces, base, direction, width, length):
    axis = direction.normalized()
    across = axis.cross(Vector((0,0,1)))
    if across.length_squared < .0001:
        across = Vector((1,0,0))
    across.normalize()
    pivot = len(vertices)
    mid = base + axis * length * .47
    tip = base + axis * length + Vector((0,0,-.17*length))
    for center, half in ((base,width*.82), (mid,width), (tip,width*.92)):
        vertices.extend((tuple(center-across*half),tuple(center+across*half)))
    faces.extend(((pivot,pivot+1,pivot+3,pivot+2),(pivot+2,pivot+3,pivot+5,pivot+4)))


def branch_mesh(name, vertices, faces, collection, material):
    obj = mesh_object(name,vertices,faces,collection,material,"leaf_sprays")
    layer = obj.data.uv_layers.new(name="Branch spray")
    for face in obj.data.polygons:
        v = (face.index % 2)*.5
        for loop, uv in zip(face.loop_indices,((0,v),(1,v),(1,v+.5),(0,v+.5)),strict=True):
            layer.uv[loop].vector = uv
    return obj


def crown_templates(bark, leaves):
    collection = bpy.data.collections.new("Distant coppice crowns")
    for variant in range(3):
        rng = random.Random(527 + variant)
        verts, polygons, shades, sprays, faces = [], [], [], [], []
        top = rng.uniform(5.3,6.0)
        trunk = [Vector((.15*math.sin(t*5+variant),.14*math.sin(t*8),top*t-.22)) for t in np.linspace(0,1,7)]
        prism(verts,polygons,shades,trunk,(.20,.185,.14,.11,.088,.062,.022),9,0,variant)
        for i in range(19):
            a = i * 2.39996 + rng.uniform(-.31,.31)
            level = 1+i/19*4
            span = (2.1-abs(level-3)*.37)*rng.uniform(.80,1.18)
            root = trunk[round(level)]
            out = Vector((math.cos(a),math.sin(a),rng.uniform(.40,.93)))
            tip = root + out*span
            prism(verts,polygons,shades,(root,root.lerp(tip,.54),tip),(.065,.034,.009),5,0,a)
            for j in range(4):
                side = (j-1.5)*.70
                direction = Vector((math.cos(a+side),math.sin(a+side),rng.uniform(.24,1.25)))
                add_spray(sprays,faces,root.lerp(tip,rng.uniform(.38,.90)),direction,rng.uniform(.67,.97),rng.uniform(1.2,1.82))
        trunk_obj = mesh_object(f"Coppice trunk {variant}",verts,polygons,collection,bark,"coppice_trunk")
        obj = branch_mesh(f"Elm crowns {variant}",sprays,faces,collection,leaves)
        # Geometry Nodes picks individual children. Each variant must include both wood and foliage.
        from bmesh import new
        bm = new()
        try:
            bm.from_mesh(obj.data)
            n = len(bm.faces)
            bm.from_mesh(trunk_obj.data)
            bm.faces.ensure_lookup_table()
            for face in list(bm.faces)[n:]:
                face.material_index = 1
            obj.data.materials.append(bark)
            bm.to_mesh(obj.data)
        finally:
            bm.free()
        bpy.data.objects.remove(trunk_obj, do_unlink=True)
    return collection


def landing_sprays(collection, materials, tree, rng):
    vertices, faces = [], []
    # Each branch taper's endpoint is an attachment site, in actual tree coordinates.
    for tip, outward in tree:
        for j in range(6):
            a = math.atan2(outward.y,outward.x) + (j-2.5)*.56
            direction = Vector((math.cos(a),math.sin(a),rng.uniform(-.30,.71)))
            add_spray(vertices,faces,tip-outward*rng.uniform(.01,.30),direction,rng.uniform(.38,.63),rng.uniform(.68,1.10))
    guide = branch_mesh("Fine elm sprays on the two landing trees",vertices,faces,collection,materials["elm"])
    model_landing_boughs(guide, materials["bark"], materials["leaves"])


def hillside_copses(records, hill, distance, spread, seed, rng):
    for _ in range(150):
        cx, cy = rng.uniform(-spread,spread), rng.uniform(distance-28,distance+100)
        if float(noise(cx,cy,28,seed)) < -.24:
            continue
        for _ in range(rng.randint(5,11)):
            x, y = cx+rng.gauss(0,4.2), cy+rng.gauss(0,3.1)
            records.append({"position":(x,y,ground_at(hill,x,y)-.10), "scale":rng.uniform(.61,1.20),
                            "rotation":rng.uniform(0,math.tau), "variant":rng.randrange(3)})


def return_slope(x,y):
    edge = smooth(12,31,-y)
    return -.40 + edge*(2.1 + .089*np.maximum(0,-y-17) + 1.1*noise(x,y,14,878) + .7*noise(x,y,5.8,251))


def field_edges(collection, prototypes, records):
    rng = random.Random(9774)
    x,y = np.meshgrid(np.linspace(-73,75,110),np.linspace(-75,-12,63))
    grid("Wooded rising land behind the clearing",x,y,return_slope(x,y),collection,
                surface("Damp earth beneath elm coppices",(.081,.100,.054),.87),"return_slope")
    for row in range(5):
        for i in range(57):
            xx = i*1.48-39.5+rng.uniform(-1.1,1.1)
            yy = -20-row*8+2.6*math.sin(xx*.11)+rng.uniform(-2.1,1.8)
            records.append({"position":(xx,yy,float(return_slope(xx,yy))-.13), "scale":rng.uniform(.72,1.25),
                            "rotation":rng.uniform(0,math.tau), "variant":rng.randrange(3)})
    scatter_object("Copses and layered woodland around Pingxi",records,prototypes,collection)
