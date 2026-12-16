"""Procedural eyes in Blender: the globe and cornea of ``globe``, with an iris disc behind the cornea."""
import math

import numpy as np
from mathutils import Vector

from . import globe
from . import scene as stage
from .shading import Graph, float_attribute

# Points round each ring of the eye's mesh, and rings across its iris. A 48-gon round a globe 12 mm in radius stands
# 0.026 mm inside the round between its corners, under a twentieth of a pixel at the closest of the game's cameras.
SEGMENTS = 48
IRIS_RINGS = 13


def _eye_mesh(radius, spec):
    theta, distance, cornea = globe.outer_profile(radius, spec)
    azimuth = np.linspace(0.0, 2.0 * math.pi, SEGMENTS, endpoint=False)
    points, weights, loops, starts, materials = [(0.0, -distance[0], 0.0)], [1.0], [], [], []

    def ring(first, count=SEGMENTS):
        return first + np.arange(count)

    def quad_strip(a, b, material):
        for index in range(SEGMENTS):
            nxt = (index + 1) % SEGMENTS
            starts.append(len(loops))
            loops.extend((int(a[index]), int(b[index]), int(b[nxt]), int(a[nxt])))
            materials.append(material)

    def fan(pole, a, material, flip):
        for index in range(SEGMENTS):
            nxt = (index + 1) % SEGMENTS
            starts.append(len(loops))
            loops.extend((pole, int(a[nxt]), int(a[index])) if flip else (pole, int(a[index]), int(a[nxt])))
            materials.append(material)

    rings = []
    for t, d, c in zip(theta[1:-1], distance[1:-1], cornea[1:-1]):
        rings.append(ring(len(points)))
        for a in azimuth:
            points.append((d * math.sin(t) * math.cos(a), -d * math.cos(t), d * math.sin(t) * math.sin(a)))
            weights.append(float(c))
    fan(0, rings[0], 0, flip=False)
    for a, b in zip(rings[:-1], rings[1:]):
        quad_strip(a, b, 0)
    back = len(points)
    points.append((0.0, distance[-1], 0.0))
    weights.append(0.0)
    fan(back, rings[-1], 0, flip=True)

    limbus = 0.5 * spec.iris_diameter
    plane = math.sqrt(radius ** 2 - limbus ** 2) - spec.iris_recess
    centre = len(points)
    points.append((0.0, -(plane - spec.iris_dish), 0.0))
    weights.append(0.0)
    iris_rings = []
    # The iris reaches 0.6 mm under the limbus, or as far as the shell leaves it room.
    for rho in np.linspace(0.0, min(limbus + 0.0006, globe.iris_room(radius, spec, plane)), IRIS_RINGS + 1)[1:]:
        iris_rings.append(ring(len(points)))
        depth = plane - spec.iris_dish * max(0.0, 1.0 - rho / limbus)
        for a in azimuth:
            points.append((rho * math.cos(a), -depth, rho * math.sin(a)))
            weights.append(0.0)
    fan(centre, iris_rings[0], 1, flip=False)
    for a, b in zip(iris_rings[:-1], iris_rings[1:]):
        quad_strip(a, b, 1)
    return np.array(points), np.array(weights, dtype=np.float32), np.array(loops), np.array(starts), np.array(materials)


def outer_material():
    g = Graph("EyeOuter")
    position = g.object_coordinates()
    length = g.vector_math("LENGTH", position)
    forward = g.math("DIVIDE", g.math("MULTIPLY", g.out(g.separate(position), "Y"), -1.0), length)
    theta = g.math("ARCCOSINE", forward)
    cornea = g.attribute("cornea")
    # Off-white rather than white: in both paintings the whites of the eyes are no brighter than the cheek beside them.
    white = g.ramp(g.math("DIVIDE", theta, math.pi), [
        (0.0, (0.62, 0.575, 0.535)), (0.20, (0.63, 0.58, 0.535)), (0.34, (0.60, 0.48, 0.44)), (0.6, (0.53, 0.33, 0.30)),
    ])
    veins = g.noise(g.vector_math("SCALE", position, scale=1.0), scale=260.0, detail=7.0, roughness=0.62)
    veins = g.smoothstep(g.math("ABSOLUTE", g.math("SUBTRACT", veins, 0.5)), 0.022, 0.0)
    veins = g.math("MULTIPLY", veins, g.smoothstep(theta, math.radians(27.0), math.radians(58.0)))
    white = g.mix(g.math("MULTIPLY", veins, 0.45), white, (0.55, 0.16, 0.13, 1.0))
    white = g.mix(g.smoothstep(cornea, 0.0, 0.55), white, (0.16, 0.13, 0.12, 1.0))
    occlusion = g.node("ShaderNodeAmbientOcclusion", {"Distance": 0.004}, samples=8, only_local=False)
    white = g.mix(g.math("MULTIPLY", g.smoothstep(g.out(occlusion, "AO"), 0.95, 0.45), 0.75), white, (0.30, 0.22, 0.20, 1.0))
    sclera = g.principled(
        Base_Color=white, Roughness=0.10, IOR=1.40,
        Subsurface_Weight=0.55, Subsurface_Radius=(1.0, 0.45, 0.32), Subsurface_Scale=0.0018,
        Coat_Weight=1.0, Coat_Roughness=0.025, Coat_IOR=1.34,
    )
    glass = g.principled(Base_Color=(1.0, 1.0, 1.0, 1.0), Roughness=0.0, IOR=1.376, Transmission_Weight=1.0)
    clear = g.node("ShaderNodeBsdfTransparent")
    shadow = g.out(g.node("ShaderNodeLightPath"), "Is Shadow Ray")
    lens = g.mix_shader(shadow, glass.outputs[0], clear.outputs[0])
    return g.surface(g.mix_shader(g.smoothstep(cornea, 0.45, 0.75), sclera.outputs[0], lens))


def iris_material(spec):
    g = Graph("EyeIris")
    position = g.separate(g.object_coordinates())
    x, z = g.out(position, "X"), g.out(position, "Z")
    rho = g.math("SQRT", g.math("ADD", g.math("POWER", x, 2.0), g.math("POWER", z, 2.0)))
    t = g.math("DIVIDE", rho, 0.5 * spec.iris_diameter)
    unit_x, unit_z = g.math("DIVIDE", x, g.math("MAXIMUM", rho, 1e-6)), g.math("DIVIDE", z, g.math("MAXIMUM", rho, 1e-6))
    fibres = g.noise(g.combine(g.math("MULTIPLY", unit_x, 7.0), g.math("MULTIPLY", unit_z, 7.0), g.math("MULTIPLY", t, 0.9)),
                     scale=3.2, detail=9.0, roughness=0.68)
    crypts = g.noise(g.combine(g.math("MULTIPLY", unit_x, 2.2), g.math("MULTIPLY", unit_z, 2.2), g.math("MULTIPLY", t, 2.6)),
                     scale=2.4, detail=4.0, roughness=0.5)
    # Deep, dark greyish brown, as both paintings have it: an even body from the collarette two thirds of the way out,
    # where it reflects about a fiftieth of the red light, two thirds as much of the green and half as much of the
    # blue, falling to black at the limbus. Beside the paintings, the fourth gate's iris was redder and lighter in a
    # ring round the collarette that neither painting has (journal, 2026-11-21).
    base = g.ramp(t, [
        (0.00, (0.0060, 0.0036, 0.0026)), (0.33, (0.0164, 0.0111, 0.0082)), (0.42, (0.0205, 0.0139, 0.0102)),
        (0.60, (0.0205, 0.0139, 0.0102)), (0.80, (0.0157, 0.0106, 0.0078)), (0.92, (0.0020, 0.0014, 0.0012)),
    ])
    shade = g.math("ADD", 0.55, g.math("MULTIPLY", fibres, 0.90))
    shade = g.math("MULTIPLY", shade, g.math("ADD", 0.72, g.math("MULTIPLY", crypts, 0.56)))
    color = g.vector_math("SCALE", base, scale=shade)
    pupil = spec.pupil_diameter / spec.iris_diameter
    edge = g.math("ADD", pupil, g.math("MULTIPLY", g.math("SUBTRACT", fibres, 0.5), 0.035))
    color = g.mix(g.smoothstep(t, g.math("ADD", edge, 0.02), g.math("SUBTRACT", edge, 0.01)), color, (0.0, 0.0, 0.0, 1.0))
    height = g.math("MULTIPLY", fibres, g.smoothstep(t, pupil, pupil + 0.1))
    # The iris lies in the aqueous humour, about 1.336 against its own 1.40, so it reflects almost nothing: with the
    # index it has against air, a sheen of the lights lay over it and greyed it.
    shader = g.principled(Base_Color=color, Roughness=0.55, IOR=1.05, Normal=g.bump(height, 0.35, 0.0004))
    return g.surface(shader.outputs[0])


def build(name, eye, destination, materials):
    """The object of one ``globe.Eye``. Its origin is the globe's centre and its local -Y the optical axis."""
    points, cornea, loops, starts, slots = _eye_mesh(eye.radius, eye.spec)
    obj = stage.mesh_object(name, points, loops, starts, destination)
    float_attribute(obj.data, "cornea", cornea)
    for material in materials:
        obj.data.materials.append(material)
    obj.data.polygons.foreach_set("material_index", slots.astype(np.int32))
    obj.location = Vector(eye.centre)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0.0, -1.0, 0.0)).rotation_difference(Vector(eye.axis).normalized())
    obj["globe_radius_m"] = float(eye.radius)
    obj["iris_diameter_m"] = eye.spec.iris_diameter
    return obj
