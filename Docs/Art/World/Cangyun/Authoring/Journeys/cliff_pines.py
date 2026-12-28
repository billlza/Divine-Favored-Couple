"""Wind, fractures and trees on the nearer mountainside at Luoxia."""

from math import cos, sin, tau
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mountains import mesa
from stonework import boulder
from garden import blades
from needle_growth import whorl

UP = Vector((0, 0, 1))


def spray(m, rng, p, d, size, key):
    """Spreading whorl with a broken silhouette and lighter tips."""
    tangent = Vector((-d.y, d.x, 0))
    top = m.point(p + UP * (size * 0.33))
    foot = m.point(p - UP * (size * 0.21))
    ring = []
    for i in range(13):
        a = tau * i / 13
        delta = (d * cos(a) + tangent * (0.623 * sin(a))) * rng.uniform(0.591, 1.27)
        ring.append(m.point(p + size * (delta + UP * rng.uniform(-0.163, 0.093))))
    for i, u in enumerate(ring):
        w = ring[i - 1]
        m.face(key, top, w, u)
        m.face("pine", foot, u, w)
        if i % 3 == 2:
            start = Vector(m.points[u])
            twig = UP * size * rng.uniform(0.127, 0.43)
            width = tangent * size * 0.131
            m.face(key, m.point(start - width), m.point(start + width), m.point(start + twig))


def cliff_pine(m, hit, sign, h, rng, *, verge=False):
    """Trunk leaves the wall and bends back up. Space the fans along a
    few long boughs, with a bare spur below the edge of the live crown."""
    lean = sign * rng.uniform(0.116, 0.413)
    base = hit + Vector((0, 0.07, -0.133))

    def trunk(t):
        return base + h * Vector((lean * t + 0.073 * sin(7 * t), -0.315 * sin(2.3 * t) - 0.071 * t, t))

    stations=tuple(i/25 for i in range(26)) if verge else (0, 0.13, 0.32, 0.51, 0.69, 0.89, 1)
    m.cable("bark", [trunk(u) for u in stations], .036*h, sides=11 if verge else 6,end_radius=.006*h)

    def crown(tip,d,size,key):
        if verge:
            whorl(m,tip,d,size)
        else:
            spray(m,rng,tip,d,size,key)
    for j in range(rng.randint(4, 7)):
        a = rng.uniform(-0.736, 0.311)
        side = sign if j % 3 else -sign
        d = Vector((side * cos(a), sin(a), 0))
        u = rng.uniform(0.267, 0.894) if j else 0.234
        origin = trunk(u)
        reach = h * rng.uniform(0.411, 0.792) * (1.331 - u)
        if verge and side != sign:
            # A storm-pruned inner spur leaves the narrow track open below.
            reach = min(.451, reach)
        branch = [
            origin,
            origin + reach * (0.41 * d - 0.02 * UP),
            origin + reach * (0.79 * d + 0.082 * UP),
            origin + reach * (d + 0.176 * UP),
        ]
        m.cable("bark", branch, 0.024 * reach, sides=4, end_radius=0.009 * reach)
        if not j:
            continue
        for k in range(3):
            centre = branch[1 + k]
            tip = centre + reach * Vector((0.024, k * 0.133 - 0.097, 0.107))
            m.pole("bark", centre, tip, 0.014 * reach, 0.006 * reach, sides=4)
            crown(tip, d, reach * rng.uniform(0.217, 0.421), "spruce" if k else "pine")
    crown(trunk(1), Vector((1, 0, 0)), 0.186 * h, "spruce")
    return trunk(.32)  # attachment for a close branch


def ledges(m, x, y, z, a, b, rng):
    """Grow clusters in individual cracks, never across the empty space
    between two ridges. The rock beneath each trunk owns its anchor."""
    offset = len(m.points)
    start = len(m.faces)
    mesa(m, (x, y, z), (a, b, z + 23.713), rng, resolution=67)
    stone = BVHTree.FromPolygons(m.points[offset:], [[i - offset for i in polygon] for polygon in m.faces[start:]])
    relief = min(21.37, z + 3.93)
    for j in range(rng.randint(7, 12)):
        grade = rng.uniform(0.107, 1)
        w = a * (0.327 + min(1, grade * 1.771) * 0.529)
        u = x + rng.uniform(-w, w)
        slope = rng.uniform(-0.184, 0.204)
        length = rng.uniform(1.846, 6.747)
        thick = rng.uniform(0.251, 0.566)
        plant = rng.choice((0, 1, 2, None))
        for i in range(rng.randint(3, 7)):
            h = z - 0.817 - grade * relief + length * (0.213 - i * 0.19)
            v = u + (h - z + grade * relief) * slope + rng.uniform(-0.247, 0.247)
            hit = stone.ray_cast((v, y - 2.7 * b, h), (0, 1, 0), 5.4 * b)[0]
            if hit is None:
                continue
            width = thick * rng.uniform(0.573, 1.591)
            depth = width * rng.uniform(0.533, 1.39)
            boulder(
                m,
                "shale" if i % 2 else "ridge",
                hit,
                (width, depth, length * rng.uniform(0.169, 0.428)),
                rng,
                sides=7,
                lean=0.099,
            )
            if i == plant:
                cliff_pine(m, hit, -1 if v < x else 1, rng.uniform(1.61, 4.157), rng)
                for k in range(6):
                    p = hit + Vector((rng.uniform(-0.114, 0.097), -depth * 0.63, k * 0.081))
                    spray(m, rng, p, Vector((1, 0, 0)), rng.uniform(0.174, 0.571), "pine")


def roots(m,x,d,z,s,h,rng):
    """Fit the roots to this patch of rock, including its uneven crown."""
    i=len(m.points)
    j=len(m.faces)
    key=rng.choice(("rock","ridge","shale"))
    boulder(m,key,(x+.047*s,d,z-.931),(.911,1.071,1.19),rng,sides=13,lean=.09)
    patch=BVHTree.FromPolygons(m.points[i:],[[k-i for k in face] for face in m.faces[j:]])
    def point(x,y):
        return patch.ray_cast((x,y,z+2.113),(0.,0.,-1.),3.61)[0]
    hit=point(x,d)
    if hit is None:
        raise ValueError("Uprooted pine")
    cliff_pine(m,hit,s,h,rng,verge=True)
    for k in range(7):
        a=k*2.399-.37
        u=Vector((s*cos(a),sin(a),0))
        r=.027*h
        line=[hit+Vector((.031*h,.071,.12))]
        for n in range(1,7):
            v=hit+u*(.086*n)
            p=point(v.x,v.y)
            if p is None:
                break
            line.append(p+Vector((.017*sin(k+n),.07*(1-n/6),.019-.0013*n*n)))
        if len(line)>2:
            m.cable("bark",line,r*.43,end_radius=.003,sides=6)
    for i in range(5):
        a=i*2.41
        p=point(x+.361*cos(a),d+.39*sin(a))
        if p is not None:
            blades(m,p-Vector((0,0,.029)),rng.uniform(.171,.437),rng,stems=11)
