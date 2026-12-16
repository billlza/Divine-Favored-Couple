"""A chipped enamel reading light, its metal hose and Chen's tea mug."""

import math
from itertools import pairwise

import numpy as np
from mathutils import Vector
from surface_image import chart, glaze
from wanqing_lacquer import centre_grid, field, smooth
from wanqing_room import LEVEL, LIGHT
from workshop import box, ellipsoid, empty, lathe, material, mesh, tube

SOCKET = Vector((.617, .468, 1.293))
AXIS = Vector((.374, .456, .807)).normalized()


def spun(name, centre, profile, finish, parent, *, count=84, phase=0):
    """Use meridian length for V and split the seam, including the final pair of corners."""
    part = lathe(name, centre, profile, finish, parent, count)
    lengths = [0.]
    for a, b in pairwise(profile):
        lengths.append(lengths[-1] + math.dist(a, b))
    layer = part.data.uv_layers.new(name="Turned")
    for face in part.data.polygons:
        row, segment = divmod(face.index, count)
        for loop, (dx, dy) in zip(face.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1)), strict=True):
            layer.data[loop].uv = ((segment + dx) / count + phase, lengths[row + dy] / lengths[-1])
    return part


def cup():
    material("Tea infusion", (.068, .029, .011), .089, .145)
    material("Cup lining", (.736, .691, .563), .274, .046)
    mug = empty("EnamelMug", (-.523, .139, LEVEL))
    mug.rotation_euler.z = .267
    profile = [(.0005, .002), (.032, .002), (.036, 0), (.04, 0), (.044, .002), (.0456, .005),
               (.0463, .009), (.048, .089), (.049, .098), (.052, .101), (.052, .103),
               (.051, .104), (.049, .105)]
    # Keep the print on the visible wall, with the handle on the unprinted side.
    lathe("White foot", (0, 0, 0), profile[:5], "Cup lining", mug, 84)
    spun("Bamboo enamel", (0, 0, 0), profile[4:], "Blue leaves", mug, phase=.064)
    lathe("Inside cup", (0, 0, 0), [(.049, .105), (.047, .10), (.0445, .022),
                                    (.042, .012), (.031, .008), (.0001, .008)], "Cup lining", mug, 84)
    lathe("Lip glaze", (0, 0, 0), [(.049, .098), (.0527, .10), (.0531, .103), (.0524, .105),
                                   (.0501, .106), (.0482, .1055), (.0468, .103), (.0469, .101)], "Blue enamel", mug, 84)
    arch = []
    for i in range(29):
        t = math.pi * (i / 28 - .5)
        arch.append((-.044 - .038 * math.cos(t), 0, .054 + .032 * math.sin(t)))
    tube("Rolled handle", arch, .0074, "Cup lining", mug, 16, guide=(0, 1, 0))
    for z in (.022, .086):
        ellipsoid("Handle seat", (-.046, 0, z), (.006, .011, .012), "Cup lining", mug)
    lathe("Tea", (0, 0, .056), [(.046, .0016), (.044, .00021), (.041, 0), (.00001, 0)], "Tea infusion", mug, 84)


def hose(root, start, end):
    """A tightly corrugated tube. Use a fixed binormal to avoid a seam at the bend."""
    b = start + Vector((0, 0, .28))
    c = end + AXIS * .119
    rings, segments = 436, 14
    path, distance = [], [0.]
    for j in range(rings + 1):
        f = j / rings
        g = 1 - f
        p = start * g ** 3 + b * (3 * f * g ** 2) + c * (3 * f * f * g) + end * f ** 3
        if path:
            distance.append(distance[-1] + (path[-1] - p).length)
        path.append(p)
    verts, faces = [], []
    for i, (p, d) in enumerate(zip(path, distance, strict=True)):
        tangent = (path[min(i + 1, rings)] - path[max(i - 1, 0)]).normalized()
        normal = tangent.cross(Vector((1., -.8, 0))).normalized()
        bitangent = tangent.cross(normal)
        radius = .0105 + .00083 * math.cos(math.tau * d / .0064)
        for j in range(segments):
            a = math.tau * j / segments
            verts.append(tuple(p + radius * (math.cos(a) * normal + math.sin(a) * bitangent)))
            if i:
                k, q = i * segments + j, i * segments + (j + 1) % segments
                faces.append((k - segments, q - segments, q, k))
    mesh("Coiled metal neck", verts, faces, "Aged copper", root, smooth=True)


def vents(head):
    """Vent slots in the upper sleeve leave a real opening to the dark ceramic lampholder."""
    verts, faces, coords = [], [], []
    count = 14
    for i in range(count):
        a = math.tau * i / count
        base = len(verts)
        for j, z in enumerate((.086, .099, .133, .144)):
            for k, gap in enumerate((0, .155, .326, .5, .674, .845, 1.)):
                angle = a + gap * math.tau / count
                r = .0476 - (z - .086) * .118
                verts.append((r * math.cos(angle), r * math.sin(angle), z))
                coords.append(((i + gap) / count, (z - .086) / .058))
                if j and k and not (j == 2 and k in (3, 4)):
                    n = base + j * 7 + k
                    faces.append((n - 8, n - 7, n, n - 1))
    shell = chart(mesh("Vented porcelain collar", verts, faces, "Old ivory", head, smooth=True), coords)
    shell.modifiers.new("Spun edge", "SOLIDIFY").thickness = .00175
    lathe("Lampholder", (0, 0, 0), [(.002, .05), (.033, .058), (.036, .081), (.036, .141),
                                    (.002, .148)], "Leather brown", head, 56)
    spun("Terminal cap", (0, 0, 0), [(.041, .142), (.041, .145), (.039, .148), (.033, .151),
                                     (.021, .153), (.018, .155)], "Old ivory", head)


def reflector():
    """Soft falloff from the diffusing globe to the lip of the shade, with small unlit chips."""
    u, v = centre_grid(512, 256)
    rng = np.random.default_rng(37062)
    flecks = field(rng, u, v, 242, 123)
    chips = smooth((.37 * field(rng, u, v, 116, 37) + .73 * flecks + .11 * v - .709) * 17)
    light = .96 - .37 * v ** 1.36 + .063 * np.cos(4 * math.pi * v) + .033 * flecks
    falloff = np.clip(light * (1 - .62 * chips), 0, 1)
    tint = np.array((1, .877, .623)) * falloff[:, :, None]
    glaze("Shade lining", tint, .31, height=.057 * flecks - .163 * chips, metal=.05, emit=2.78)


def lamp():
    reflector()
    material("Edge light", (.871, .514, .228), .247, .15, emission=.625)
    lx, ly = LIGHT
    root = empty("ReadingLamp")
    foot = empty("Iron base", (lx, ly, LEVEL), root)
    lathe("Felt ring", (0, 0, 0), [(.001, 0), (.103, 0), (.104, .0028), (.103, .006)], "Leather brown", foot, 72)
    spun("Cloche base", (0, 0, 0), [(.102, .004), (.103, .007), (.102, .012), (.094, .033),
                                    (.09, .038), (.082, .042), (.055, .045), (.003, .045)], "Old ivory", foot)
    lathe("Weight trim", (0, 0, 0), [(.103, .002), (.105, .003), (.105, .006), (.102, .008)], "Aged copper", foot, 72)
    lathe("Switch surround", (-.035, -.036, .044), [(.012, -.002), (.012, .002), (.009, .0035),
                                                    (.001, .0035)], "Aged copper", foot)
    lathe("Black push button", (-.035, -.036, .047), [(.008, 0), (.008, .006), (.007, .007),
                                                      (.001, .007)], "Resin gasket", foot)
    lathe("Threaded stem", (.021, .021, .044), [(.023, 0), (.021, .014), (.014, .019), (.011, .023),
                                                (.009, .184), (.011, .186), (.012, .191), (.012, .212)],
          "Tarnished edge", foot, 44)
    for up in (.049, .055, .223, .231, .247):
        lathe("Knurled washer", (.021, .021, up), [(.011, -.0015), (.015, -.0004),
                                                   (.015, .0025), (.011, .0033)], "Aged copper", foot)
    hose(root, Vector((lx + .021, ly + .021, LEVEL + .251)), SOCKET + AXIS * .159)
    head = empty("Shade", SOCKET, root)
    head.rotation_euler = AXIS.to_track_quat("Z", "Y").to_euler()
    profile = [(.1221, -.004), (.1227, .0004), (.1211, .006), (.1162, .018), (.1084, .032),
               (.099, .045), (.087, .057), (.072, .068), (.057, .077), (.051, .08),
               (.047, .084), (.047, .087)]
    spun("Scuffed enamel", (0, 0, 0), profile, "Old ivory", head, count=96)
    spun("Warm reflector", (0, 0, 0), [(r - .0021, h) for r, h in reversed(profile)], "Shade lining", head, count=96)
    lathe("Rolled shade rim", (0, 0, 0), [(.12, -.003), (.1188, -.005), (.119, -.006),
                                          (.121, -.007), (.1234, -.005), (.124, -.002), (.1218, .001)], "Edge light", head, 96)
    vents(head)
    lathe("Insulating sleeve", (0, 0, 0), [(.022, .147), (.021, .155), (.014, .16), (.009, .166)],
          "Aged copper", head, 36)
    ellipsoid("Practical bulb", (0, 0, .023), (.039, .039, .048), "LampFilament", head, 54, 28)
    empty("LampPool", SOCKET - AXIS * .035, root)
    empty("LampAim", SOCKET - AXIS * ((SOCKET.z - LEVEL) / AXIS.z), root)
    tube("Braided mains", [(lx + x, ly + y, LEVEL + z) for x, y, z in
                           ((.026, .095, .027), (.019, .12, .014), (-.026, .147, .004), (-.091, .186, .004),
                            (-.152, .238, .004), (-.162, .274, .004), (-.17, .367, .004), (-.18, .391, .004),
                            (-.184, .399, -.001), (-.188, .409, -.04), (-.187, .433, -.246), (-.178, .417, -.607))],
         .00335, "Resin gasket", root, 10, guide=(1, 0, 0))
    box("Cord grommet", (.026, .091, .026), (.021, .017, .011), "Leather brown", .0038, foot)
