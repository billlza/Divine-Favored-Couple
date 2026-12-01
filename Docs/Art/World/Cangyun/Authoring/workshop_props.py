"""Editable village cart, fishing creels and practice post. Units are metres."""

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from architecture import beam, box
from landscape import ground_at, group, mesh_object, surface, terrain_tree
from surface_scans import TIMBER_UV

TAU = math.tau


def clay(role):
    name = "Workshop clay - " + role
    material = bpy.data.materials.get(name)
    if material is None:
        material = surface(name, (.48, .48, .48), .85)
        material["workshop_finish"] = role
        if role in ("wood", "darkwood"):
            material["scan_uv"] = TIMBER_UV
    return material


def tubes(name, paths, radius, destination, role, sides=7):
    """Sweep closed-section mesh strands. A parallel-transport frame keeps bends untwisted."""
    verts, faces = [], []
    for path in paths:
        points = [Vector(p) for p in path]
        first = len(verts)
        for i, p in enumerate(points):
            tangent = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
            if i == 0:
                normal = tangent.orthogonal().normalized()
            else:
                normal = previous.rotation_difference(tangent) @ normal
            across = tangent.cross(normal).normalized()
            for j in range(sides):
                a = TAU * j / sides
                verts.append(tuple(p + radius * (math.cos(a) * normal + math.sin(a) * across)))
            if i:
                start = first + (i - 1) * sides
                for j in range(sides):
                    k = (j + 1) % sides
                    faces.append((start+j, start+k, start+k+sides, start+j+sides))
            previous = tangent
        faces.extend((tuple(reversed(range(first, first+sides))), tuple(range(len(verts)-sides, len(verts)))))
    obj = mesh_object(name, verts, faces, destination, clay(role), "workshop_strands")
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


def assembly(name, destination, origin, yaw=0):
    members = list(destination.objects)
    root = bpy.data.objects.new(name, None)
    destination.objects.link(root)
    root.location = origin
    root.rotation_euler.z = yaw
    root.empty_display_size = .22
    for obj in members:
        obj.parent = root
    return root


def wheel(c, x):
    # The felloes form eight keyed wooden segments inside a continuous iron tyre.
    z, radius = .515, .515
    for segment in range(8):
        a = TAU * segment / 8
        angles = np.linspace(a + .004, a + TAU / 8 - .004, 6)
        verts = [(x+dx, r*math.cos(t), z+r*math.sin(t)) for t in angles
                 for dx, r in ((-.041, .440), (.041, .440), (.041, .502), (-.041, .502))]
        faces = [(i+j, i+4+j, i+4+(j+1)%4, i+(j+1)%4)
                 for i in range(0, len(verts)-4, 4) for j in range(4)]
        faces.extend(((0, 1, 2, 3), tuple(reversed(range(len(verts)-4, len(verts))))))
        obj = mesh_object("Keyed elm felloe", verts, [tuple(reversed(face)) for face in faces], c,
                          clay("wood"), "wheel_rim")
        uv = obj.data.uv_layers.new(name=TIMBER_UV).uv
        for loop in obj.data.loops:
            index = loop.vertex_index
            uv[loop.index].vector = ((index % 4) * .059, (angles[index//4] - a) * radius)
    # Rolled band has a rectangular section, including the two exposed sidewalls.
    ring = []
    for i in range(64):
        a = TAU * i / 64
        ring.extend((x+dx, r*math.cos(a), z+r*math.sin(a))
                    for dx, r in ((-.046, .500), (.046, .500), (.046, radius), (-.046, radius)))
    faces = [(4*i+j, 4*i+(j+1)%4, 4*((i+1)%64)+(j+1)%4, 4*((i+1)%64)+j)
             for i in range(64) for j in range(4)]
    mesh_object("Rolled iron tyre", ring, faces, c, clay("iron"), "wheel_tyre")
    for i in range(12):
        a = TAU * (i+.25) / 12
        beam("Drawn spoke", (x,.077*math.cos(a),z+.077*math.sin(a)),
             (x,.451*math.cos(a),z+.451*math.sin(a)), .023, c, clay("wood"), vertices=8)
    beam("Turned wheel hub", (x-.108,0,z), (x+.108,0,z), .102, c, clay("darkwood"), vertices=20)
    tip = x + math.copysign(.128, x)
    beam("Axle pin", (x,0,z), (tip,0,z), .044, c, clay("iron"))
    beam("Retaining cotter", (tip,-.039,z-.029), (tip,.039,z+.029), .011, c, clay("iron"), vertices=8)


def sack_uv(obj, sides=32):
    mesh = obj.data
    ring = [v.co for v in mesh.vertices[2*sides:3*sides]]
    perimeter = sum((ring[(j+1)%sides]-p).length for j,p in enumerate(ring))
    uv = mesh.uv_layers.new(name="Sack weave").uv
    for face in mesh.polygons:
        seam = face.loop_total == 4 and face.index % sides == sides-1
        for loop in face.loop_indices:
            index = mesh.loops[loop].vertex_index
            v = mesh.vertices[index].co
            j = index % sides
            if face.loop_total == 4:
                uv[loop].vector = (perimeter*(sides if seam and j==0 else j)/sides,v.z)
            else:
                uv[loop].vector = (v.x,v.y)


def grain_sack(c, center, size, turn):
    profile = ((0,.43),(.09,.83),(.28,1),(.56,.95),(.81,.69),(.93,.19),(1,.25))
    count = 32
    verts = []
    for level, radius in profile:
        for j in range(count):
            a = TAU*j/count
            puckers = 1 + (.025 + .093*level**3)*math.sin(9*a+level) + .033*math.sin(3*a-.5)
            verts.append((size[0]*radius*puckers*math.cos(a), size[1]*radius*puckers*math.sin(a),
                          size[2]*(level + .027*level*math.sin(3*a))))
    faces = [(j*count+i,j*count+(i+1)%count,(j+1)*count+(i+1)%count,(j+1)*count+i)
             for j in range(len(profile)-1) for i in range(count)]
    faces += [tuple(reversed(range(count))),tuple(range(len(verts)-count,len(verts)))]
    sack = mesh_object("Gathered grain sack", verts, faces, c, clay("canvas"), "grain_sack")
    sack_uv(sack, count)
    sack.location, sack.rotation_euler.z = center, turn
    for p in sack.data.polygons:
        p.use_smooth = True
    seams = []
    for j in (0, count//2):
        line = [Vector(verts[k*count+j]) for k in range(len(profile)-1)]
        seams.append(line)
        for a,b in zip(line, line[1:]):
            for f in (.14,.43,.72):
                q=a.lerp(b,f)
                seams.append([q+Vector((.002,-.008,-.003)),q+Vector((.002,.009,.005))])
    seam = tubes("Stitched sack selvedges", seams, .0035, c, "rope", 5)
    seam.location, seam.rotation_euler.z = center, turn
    knots = [[(size[0]*.205*math.cos(a),size[1]*.205*math.sin(a),size[2]*.929+.002*a)
              for a in np.linspace(0, TAU*1.85, 55)],
             [(size[0]*.20,0,size[2]*.93),(size[0]*.34,.016,size[2]*.91),
              (size[0]*.47,.032,size[2]*.82)]]
    binding = tubes("Twine at the gathered mouth", knots, .008, c, "rope")
    binding.location, binding.rotation_euler.z = center, turn


def village_cart(land):
    c = group("Field cart with grain at the lane entrance")
    for x in (-.60,.60):
        wheel(c, x)
    beam("Hardwood axle", (-.69,0,.515), (.69,0,.515), .069, c, clay("darkwood"))
    for x in (-.39,.39):
        box("Underfloor bearer", (x,.14,.588), (.084,1.69,.116), c, clay("darkwood"), .009)
        beam("Shaped cart shaft", (x,-.38,.61), (x*1.22,-1.75,.77), .043, c, clay("wood"))
        beam("Handle grip", (x*1.22,-1.74,.77), (x*1.25,-1.99,.80), .039, c, clay("darkwood"))
    beam("Parking leg", (0,-.65,.64), (0,-.91,.017), .037, c, clay("darkwood"))
    box("Parking shoe", (0,-.91,.027), (.21,.14,.052), c, clay("darkwood"), .012)
    for i in range(7):
        box("Bed plank", ((i-3)*.133,.10,.665), (.129,1.66,.068), c, clay("wood"), .006)
    for x in (-.468,.468):
        for y in (-.64,.10,.84):
            box("Staked cart side", (x,y,.866), (.055,.061,.43), c, clay("darkwood"), .007)
        for z in (.774, .943):
            box("Side board", (x,.101,z), (.042,1.67,.113), c, clay("wood"), .008)
    for z in (.773,.943):
        box("Tail board", (0,.891,z), (.90,.044,.114), c, clay("wood"), .008)
    for offset, size, turn in (((-.17,-.31,.696),(.25,.29,.38),-.19),
                               ((.16,.17,.696),(.24,.33,.41),.18),
                               ((-.16,.54,.696),(.257,.30,.42),-.25),
                               ((-.10,.25,.99),(.25,.32,.38),-.43)):
        grain_sack(c, offset, size, turn)
    x, y, yaw = 3.69, 7.05, .38
    support = terrain_tree([land]).tree
    rotation = Matrix.Rotation(yaw, 3, "Z")
    feet = [rotation @ Vector(point) for point in ((-.60,0,0),(.60,0,0),(0,-.91,0))]
    heights = [ground_at(support,x+p.x,y+p.y) for p in feet]
    dx,dy,base = np.linalg.solve([[p.x,p.y,1] for p in feet], heights)
    root = assembly("Parked cart on both wheels and its shoe", c, (x,y,base-.004))
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = Vector((0,0,1)).rotation_difference(Vector((-dx,-dy,1)).normalized()) @ rotation.to_quaternion()
    return c


def creel(c, name, origin, size, yaw):
    # A pair of opposed diagonal weaves run between graduated hoops. The throat
    # turns inwards behind the open lip so it reads correctly from either end.
    body = group(name, c)
    stations = ((0,.25),(.08,.30),(.24,.315),(.52,.28),(.74,.204),(.91,.074),(.94,.031))
    def ring(y, r, n=48):
        return [(size*r*math.cos(a),size*y,size*(.315+r*math.sin(a))) for a in np.linspace(0,TAU,n+1)]
    hoops = [ring(y,r) for y,r in stations]
    hoops += [ring(-.014,.251),ring(.17,.145),ring(.27,.081)]
    tubes("Willow hoops and the inward throat", hoops, .012*size, body, "reed", 8)
    for direction in (-1,1):
        strands = []
        for j in range(26):
            path = []
            for y in np.linspace(0,.94,37):
                r = np.interp(y,*np.asarray(stations).T) + .0048*direction*math.cos(y*32)
                a = TAU*j/26 + direction*y*1.48
                path.append((size*r*math.cos(a),size*y,size*(.315+r*math.sin(a))))
            strands.append(path)
        tubes("Diagonal split willow", strands, .0068*size, body, "reed" if direction==1 else "rope", 6)
    prongs = []
    for j in range(21):
        a = TAU*j/21
        prongs.append([(size*r*math.cos(a),size*y,size*(.315+r*math.sin(a)))
                       for y,r in ((0,.247),(.06,.226),(.17,.145),(.29,.069))])
    tubes("Inward funnel staves", prongs, .008*size, body, "reed", 6)
    return assembly("Creel on the loading skid", body, origin, yaw)


def quay_creels(level):
    c = group("Fishers' loading skid at the river stairs")
    # Low skids cross the quay and support both traps clear of the damp paving.
    for y in (-.22,.38):
        box("Skid runner", (0,y,.048), (1.60,.105,.096), c, clay("darkwood"), .012)
    for i in range(6):
        box("Split loading batten", ((i-2.5)*.245,.105,.113), (.200,1.02,.056), c, clay("wood"), .008)
    roots = [creel(c,"Large willow creel",(-.37,-.32,.141),1.08,.12),creel(c,"Small willow creel",(.36,-.23,.141),.93,-.11)]
    # Set aside the hand line in a broad, low spiral beside the skid.
    coil=[]
    for a in np.linspace(0,TAU*4.4,185):
        r = .075+.0075*a
        coil.append((.94+r*math.cos(a),.18+.71*r*math.sin(a),.021+.004*math.sin(a*2)))
    coil += [(1.18,.35,.021),(1.27,.52,.020),(1.31,.68,.020)]
    tubes("Coiled hand line", [coil], .014, c, "rope", 8)
    base = assembly("Fisher's landing", c, (1.17,-.94,level-.003), -.28)
    for root in roots:
        root.parent = base
    return c


def practice_post():
    c = group("Replaceable rope-wrapped training post")
    # Split stone foot, fitted socket and a drawbored through-arm.
    box("Practice post stone foot", (0,0,.092), (.59,.49,.184), c, clay("stone"), .035)
    box("Socket collar", (0,0,.192), (.37,.32,.064), c, clay("iron"), .013)
    beam("Hewn heartwood upright", (0,0,.16), (0,0,1.89), .168, c, clay("wood"), vertices=12)
    beam("Truncated post crown", (0,0,1.879), (0,0,1.926), .153, c, clay("darkwood"), vertices=12)
    box("Crossarm through the mortise", (0,-.013,1.46), (1.51,.129,.148), c, clay("wood"), .028)
    for x in (-.64,.64):
        beam("Rounded arm grip", (x-.142,-.013,1.46), (x+.142,-.013,1.46), .089, c, clay("darkwood"))
    for z in (.33,1.46):
        beam("Visible hardwood drawpin", (0,-.183,z), (0,.184,z), .035, c, clay("darkwood"),vertices=10)
    # Each stroke pad is a continuous helical winding, not a cylinder with painted stripes.
    for low, turns, pitch, radius in ((.54,5,.028,.176),(.82,13,.037,.181),(1.63,4,.029,.169)):
        strands = []
        # The three plies roll about the helix; their ridges survive the clay pass.
        for ply in range(3):
            path = []
            for t in np.linspace(0, turns*TAU, turns*104+1):
                twist = 15*t + TAU*ply/3
                r = radius + .010*math.sin(t/(2*turns)) + pitch*.218*math.cos(twist)
                z = low + pitch*t/TAU + pitch*.218*math.sin(twist)
                path.append((r*math.cos(t),r*math.sin(t),z))
            strands.append(path)
        tubes("Three-ply wound striking pad", strands, pitch*.352, c, "rope", 6)
    for side in (-1,1):
        turns=6
        ts=np.linspace(0,turns*TAU,turns*20+1)
        path=[(side*(.50+.032*t/TAU),-.013+.088*math.cos(t),1.46+.088*math.sin(t)) for t in ts]
        tubes("Arm-end binding", [path], .016, c, "reed", 8)
    for side in (-1,1):
        t=np.linspace(0,TAU*2,84)
        lash=[(.196*math.cos(a), .171*math.sin(a),1.454+side*.100*math.cos(a)+.003*a) for a in t]
        tubes("Crossed keeper lashing", [lash], .013, c, "reed", 7)
    root=assembly("Training dummy socket origin", c, (-3.2,-1.8,0))
    root["runtime_anchor"]="trainingDummy"
    return c


def finish(destination, palette):
    for obj in destination.all_objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            role = slot.material.get("workshop_finish")
            if role:
                slot.material = palette[role]


def fibre_palette():
    return {"rope": surface("Twisted flax cord", (.28,.172,.079), .87),
            "reed": surface("Polished split willow", (.43,.296,.135), .69),
            "iron": surface("Forged iron and worn pins", (.095,.087,.074), .51,.63)}
