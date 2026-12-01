"""Shared solids, railings, pantile roofs, and stone lanterns."""

import math

import bpy
from mathutils import Vector
import numpy as np

from landscape import grid, mesh_object, require
from surface_scans import ROOF_UV, TIMBER_UV


def timber_uv(obj, axis, *, radius=None, sides=0):
    """Lay out grain in metres along a box or around an extruded beam."""
    material = obj.data.materials[0]
    if material is None or material.get("scan_uv") != TIMBER_UV:
        return
    mesh = obj.data
    grain = Vector((int(axis == i) for i in range(3)))
    uv = mesh.uv_layers.new(name=TIMBER_UV).uv
    for polygon in mesh.polygons:
        cross = polygon.normal.cross(grain)
        end_grain = cross.length < .001
        for loop in polygon.loop_indices:
            index = mesh.loops[loop].vertex_index
            point = mesh.vertices[index].co
            if radius is not None and polygon.index < sides:
                ring_index = index % sides
                if ring_index == 0 and polygon.index == sides - 1:
                    ring_index = sides
                uv[loop].vector = (math.tau * radius * ring_index / sides, point[axis])
            elif end_grain:
                uv[loop].vector = (point[(axis + 1) % 3], point[(axis + 2) % 3])
            else:
                uv[loop].vector = (point.dot(cross), point[axis])


def box(name, position, dimensions, target, material, bevel=.003):
    """Build local solid geometry without re-evaluating the full scene for each slab."""
    require(min(dimensions)>0,f"Nonpositive box dimensions: {name}")
    x,y,z=np.asarray(dimensions)*.5
    corners=((-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
             (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z))
    faces=((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
    obj=mesh_object(name,corners,faces,target,material,"architectural_solid")
    obj.location=position
    timber_uv(obj, int(np.argmax(dimensions)))
    if bevel:
        edge=obj.modifiers.new("Bevel on worn edges","BEVEL")
        edge.width=min(bevel,min(dimensions)*.35)
        edge.segments=2
    return obj


def beam(name, start, end, radius, target, material, vertices=12):
    a,b=Vector(start),Vector(end)
    span=b-a
    require(span.length>0 and radius>0,f"Nonpositive beam dimensions: {name}")
    profile=[(radius*math.cos(t),radius*math.sin(t)) for t in np.linspace(0,math.tau,vertices,endpoint=False)]
    coords=[(x,y,z) for z in (-span.length*.5,span.length*.5) for x,y in profile]
    faces=[(i,(i+1)%vertices,vertices+(i+1)%vertices,vertices+i) for i in range(vertices)]
    faces.extend((tuple(reversed(range(vertices))),tuple(range(vertices,vertices*2))))
    obj=mesh_object(name,coords,faces,target,material,"beam")
    obj.location=(a+b)*.5
    obj.rotation_mode="QUATERNION"
    obj.rotation_quaternion=span.to_track_quat("Z","Y")
    timber_uv(obj, 2, radius=radius, sides=vertices)
    if vertices>8:
        for p in obj.data.polygons:
            p.use_smooth=p.index<vertices
    return obj


def profile_prism(name, origin, outline, depth, target, material, *, turn=0, bevel=.018):
    """Extrude an ordered cross-section from its local XZ plane."""
    count = len(outline)
    vertices = [(u, v, z) for v in (-depth / 2, depth / 2) for u, z in outline]
    faces = [tuple(range(count)), tuple(reversed(range(count, 2 * count)))]
    faces.extend((i, i + count, (i + 1) % count + count, (i + 1) % count) for i in range(count))
    obj = mesh_object(name, vertices, faces, target, material, "shaped_solid")
    obj.location = origin
    obj.rotation_euler.z = turn
    timber_uv(obj, 0)
    if bevel:
        edge = obj.modifiers.new("Dressed corners", "BEVEL")
        edge.width = min(bevel, depth * .25)
        edge.segments = 2
    return obj


def dressed_stone(name, origin, dimensions, target, material, rng, *, turn=0):
    """Chip the outline of a block and vary each corner in depth."""
    width, depth, height = dimensions
    w, h = width / 2, height / 2
    chip = [min(w, h) * rng.uniform(.12, .39) for _ in range(4)]
    outline = ((-w + chip[0], -h), (w - chip[1], -h), (w, -h + chip[1]),
               (w, h - chip[2]), (w - chip[2], h), (-w + chip[3], h),
               (-w, h - chip[3]), (-w, -h + chip[0]))
    stone = profile_prism(name, origin, outline, depth, target, material, turn=turn, bevel=.026)
    for vertex in stone.data.vertices:
        vertex.co.y *= rng.uniform(.76, 1.08)
    stone.data.update()
    return stone


def flagstone(name, position, dimensions, target, material, rng):
    """Break the outline and round the worn edge of a traversable slab."""
    require(min(dimensions) > 0, f"Nonpositive slab dimensions: {name}")
    x, y, half_height = np.asarray(dimensions) * .5
    chip = [min(x, y) * rng.uniform(.08, .27) for _ in range(4)]
    corners = ((-x + chip[0], -y), (x - chip[1], -y), (x, -y + chip[1]), (x, y - chip[2]),
               (x - chip[2], y), (-x + chip[3], y), (-x, y - chip[3]), (-x, -y + chip[0]))
    outline = []
    for i, (a, b) in enumerate(zip(corners, (*corners[1:], corners[0]), strict=True)):
        outline.append(a)
        if i % 2 == 0:
            t = rng.uniform(.21, .78)
            u, v = (1 - t) * np.asarray(a) + t * np.asarray(b)
            wear = rng.uniform(.014, .073)
            outline.append((u * (1 - wear), v * (1 - wear)))
    vertices = [(u, v, -half_height) for u, v in outline]
    vertices.extend((u, v, half_height + rng.uniform(-.007, .004)) for u, v in outline)
    count = len(outline)
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    faces.extend((i, (i + 1) % count, count + (i + 1) % count, count + i) for i in range(count))
    slab = mesh_object(name, vertices, faces, target, material, "worn_flagstone")
    slab.location = position
    bevel = slab.modifiers.new("Soft stone edges", "BEVEL")
    bevel.width = min(.034, half_height * .56)
    bevel.segments = 2
    return slab


def lantern(name, x, y, z, scale, collection, m):
    stone, metal = m["stone"], m["oldwood"]
    for h,w,d in ((.14,.95,.28),(.39,.60,.23),(.73,.34,.49),(1.04,.58,.15)):
        box(name,(x,y,z+h*scale),(w*scale,w*scale,d*scale),collection,stone,.035*scale)
    box(f"{name} • paper", (x,y,z+1.34*scale),(.48*scale,.48*scale,.43*scale),collection,m["paper"],.036*scale)
    for a in (-.25,.25):
        for b in (-.25,.25):
            box(f"{name} • lattice", (x+a*scale,y+b*scale,z+1.33*scale),(.073*scale,.073*scale,.53*scale),
                collection,metal,.010*scale)
    for edge in (-1, 1):
        for offset in (-.13, 0, .13):
            box(f"{name} • window slat", (x + scale * offset, y + edge * .245 * scale, z + 1.32 * scale),
                (.022 * scale, .026 * scale, .44 * scale), collection, metal, .004)
    corners = ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0))
    canopy = ((1.57, .38, .025), (1.64, .39, .071), (1.74, .258, .029),
              (1.84, .165, .009), (1.91, .09, 0))
    points = [(x + scale * span * u, y + scale * span * v, z + scale * (h + uplift * abs(u * v)))
              for h, span, uplift in canopy for u, v in corners]
    count = len(corners)
    faces = [(i * count + j, i * count + (j + 1) % count,
              (i + 1) * count + (j + 1) % count, (i + 1) * count + j)
             for i in range(len(canopy) - 1) for j in range(count)]
    faces.extend((tuple(reversed(range(count))), tuple(range(len(points) - count, len(points)))))
    mesh_object(f"{name} • curved canopy", points, faces, collection, stone, "stone_lantern_canopy")
    beam(f"{name} • roof finial", (x, y, z + 1.90 * scale), (x, y, z + 2.06 * scale),
         .084 * scale, collection, stone, vertices=10)
    lamp=bpy.data.lights.new(f"{name} • amber glow","POINT")
    lamp.color=(1,.48,.21)
    lamp.energy=40*scale*scale
    lamp.shadow_soft_size=.27*scale
    obj=bpy.data.objects.new(lamp.name,lamp)
    collection.objects.link(obj)
    obj.location=(x,y-.30*scale,z+1.42*scale)


def roof(name, center, size, rise, flare, collection, tile, ridge, *, slate=False):
    """Continuous pantile surface with dressed eaves, rafters and ridge caps."""
    x,y,z=center
    half_x,half_y=size[0]*.5,size[1]*.5
    def top(a,b):
        u=np.abs(b)/half_y
        sweep = (np.abs(a) / half_x) ** 5
        return z + rise * (1 - u) ** 1.52 + flare * sweep * (.84 + .43 * u**2) + .19 * u**6
    a=np.linspace(-half_x,half_x,math.ceil(size[0]/.048)+1)
    b=np.linspace(-half_y,half_y,math.ceil(size[1]/.065)+1)
    u,v=np.meshgrid(a,b)
    tilebed = top(u, v)
    if not slate:
        channel = .5 + .5 * np.cos(u * math.tau / .26)
        course = (np.abs(v) / .39) % 1.0
        tilebed += .142 * channel**2.5 + .034 * course**3
    obj=grid(name,u+x,v+y,tilebed,collection,tile,"tiled_roof")
    if slate:
        vertex_uv = np.stack((u, np.abs(v)), axis=-1).reshape(-1, 2)
        indices = np.empty(len(obj.data.loops), dtype=np.int32)
        obj.data.loops.foreach_get("vertex_index", indices)
        uv = obj.data.uv_layers.new(name=ROOF_UV)
        uv.uv.foreach_set("vector", np.ascontiguousarray(vertex_uv[indices], dtype=np.float32).ravel())
    mod=obj.modifiers.new("Tile edge thickness","SOLIDIFY")
    mod.thickness=.15
    # The front tiles sit on separate fascia and rafter ends.
    for b0 in (-half_y,0,half_y):
        samples=np.linspace(-half_x,half_x,31)
        guide=[(x+a0,y+b0,float(top(a0,b0)+.10)) for a0 in samples]
        for p,q in zip(guide,guide[1:]):
            beam(f"{name} • curved cap",p,q,.095 if b0 else .18,collection,ridge,vertices=8)
    if not slate:
        for a0 in .26 * np.arange(math.ceil(-half_x / .26), math.floor(half_x / .26) + 1):
            for side in (-1, 1):
                b0 = side * half_y
                level = float(top(a0, b0) + .106)
                beam(f"{name} • tile end", (x + a0, y + b0 - side * .105, level + .016),
                     (x + a0, y + b0 + side * .075, level), .110, collection, tile, vertices=12)
    for a0 in np.linspace(-half_x+.14,half_x-.14,max(8,round(size[0]/.43))):
        for side in (-1,1):
            b0=side*half_y
            height=float(top(a0,b0)-.19)
            beam(f"{name} • exposed rafters",(x+a0,y+b0-side*.54,height-.11),
                 (x+a0,y+b0+side*.22,height),.073,collection,ridge,vertices=8)
    return obj


def ridge_finials(name, center, span, collection, material):
    """Small ceramic end ornaments following the upsweep of the ridge."""
    x, y, z = center
    for side in (-1, 1):
        offsets = ((-.23, -.08), (.02, .04), (.11, .28), (.06, .48), (-.12, .52), (-.19, .40))
        profile = [(x + side * (span + dx), y, z + dz) for dx, dz in offsets]
        for i, (a, b) in enumerate(zip(profile, profile[1:])):
            beam(name, a, b, .116 - .012 * i, collection, material, vertices=10)


def rail(name, points, collection, material, height=1.07, thickness=.088):
    for i, point in enumerate(points):
        x,y,z=point
        box(f"{name} • post {(i+1):02}",(x,y,z+height*.49),(.19,.19,height*1.14),
            collection,material,.022)
    for a,b in zip(points,points[1:]):
        for h in (.49,.98):
            beam(f"{name} • horizontal rail",(a[0],a[1],a[2]+height*h),(b[0],b[1],b[2]+height*h),
                 thickness,collection,material,vertices=10)
