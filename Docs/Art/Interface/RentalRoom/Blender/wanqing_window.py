"""Rain caught on the outer face of both panes. Distances in metres above the room floor."""

import math
import random

from surface_image import chart
from wanqing_room import PANE, PANES, SILL
from workshop import MAT, empty, material, mesh

BOTTOM = SILL + .055
TOP = 2.283
RUNNERS = 18


class Drops:
    def __init__(self):
        self.verts, self.uv, self.faces = [], [], []

    def bead(self, x, y, z, radius, stretch, slant=0., *, detail=8):
        """Rounded spherical cap with a longer, receding upper meniscus."""
        base = len(self.verts)
        depth = radius * .704
        self.verts.append((x, y + depth, z))
        self.uv.append((.5, .5))
        for i, (r, layer) in enumerate(((.729, .625), (1., 0))):
            for j in range(detail):
                angle = math.tau * j / detail
                u, v = r * math.cos(angle), r * math.sin(angle)
                h = v * (1 + .23 * v) * radius * stretch
                w = u * (1 - .18 * v) * radius + slant * h
                self.verts.append((x + w, y + layer * depth, z + h))
                self.uv.append((u * .5 + .5, v * .5 + .5))
                a = base + 1 + j
                b = base + 1 + (j + 1) % detail
                self.faces.append((base, b, a) if i == 0 else (a, b, b + detail, a + detail))

    def build(self, name, parent):
        return chart(mesh(name, self.verts, self.faces, "Night rain", parent, smooth=True), self.uv, "Meniscus")


def stream(data, x, z, length, radius, bend):
    samples = max(6, int(length / .023))
    for i in range(samples + 1):
        f = i / samples
        xx = x + bend * math.sin(math.tau * f) * math.sin(math.pi * f)
        r = radius * (.66 + .266 * math.cos(18 * f)) * min(1, .09 + 12 * (1 - f))
        for sign in (-1, 1):
            data.verts.append((xx + sign * r, PANE + .000099, z + f * length))
            data.uv.append((.5 + .5 * sign, f))
        if i:
            n = len(data.verts)
            data.faces.append((n - 4, n - 2, n - 1, n - 3))


def window():
    root = empty("RainOnGlass")
    material("Night rain", (.56, .68, .75), .095)
    material("Water tracks", (.35, .48, .61), .134)
    material("Glass veil", (.67, .773, .89), .085)
    beads, tracks = Drops(), Drops()
    rng = random.Random(99038)
    for start, end in PANES:
        verts = [(start, PANE, BOTTOM), (end, PANE, BOTTOM), (end, PANE, TOP), (start, PANE, TOP)]
        chart(mesh("Window glass", verts, [(0, 1, 2, 3)], "Glass veil", root), [(0, 0), (1, 0), (1, 1), (0, 1)])
        for i in range(1140):
            x = rng.uniform(start + .009, end - .009)
            z = rng.uniform(BOTTOM + .012, TOP - .014)
            r = .00061 + .0038 * rng.random() ** 3.1
            stretch = rng.uniform(.96, 1.8)
            beads.bead(x, PANE, z, r, stretch, rng.uniform(-.18, .18))
            if r > .00254 and rng.random() < .61:
                length = min(TOP - z, rng.uniform(.014, .314) * rng.random() ** 1.55)
                stream(tracks, x, z, length, r * .58, rng.uniform(-.002, .002))
                for _ in range(1 + int(length / .023)):
                    beads.bead(x + rng.uniform(-.001, .001), PANE, z + rng.uniform(0, length - .003), .0014, 1.34)
    empty("RainFoot", (0, PANE, BOTTOM), root)
    empty("RainHead", (0, PANE, TOP), root)
    for i in range(RUNNERS):
        a, b = PANES[i % 2]
        x = a + (b - a) * ((i // 2 + rng.uniform(.135, .87)) / (RUNNERS / 2))
        r = rng.uniform(.00322, .00511)
        stream(tracks, x, BOTTOM, TOP - BOTTOM, r * .51, .0006)
        drop = Drops()
        drop.bead(0, 0, 0, r, rng.uniform(1.66, 2.26), detail=14)
        moving = drop.build(f"Runoff{i:02d}", root)
        fraction = (.6823 * i + .418) % 1
        moving.location = (x, PANE, BOTTOM + (TOP - BOTTOM) * (.025 + .95 * fraction))
    beads.build("Condensation", root)
    chart(mesh("Beaded trails", tracks.verts, tracks.faces, "Water tracks", root), tracks.uv, "Trail")
    return root


def transmission():
    """Cycles uses physical transmission. The game shades the same contours at import."""
    for name, amount in (("Night rain", .94), ("Water tracks", .973), ("Glass veil", .991)):
        bs = MAT[name].node_tree.nodes["Principled BSDF"]
        bs.inputs["Transmission Weight"].default_value = amount
        bs.inputs["IOR"].default_value = 1.51 if name == "Glass veil" else 1.333
        bs.inputs["Base Color"].default_value = (.985, .993, 1., 1.)
        bs.inputs["Alpha"].default_value = .217 if name == "Glass veil" else .943
    # A slightly broken reflection in Cycles. The game uses the same water plane with moving ripples.
    tree = MAT["Pond glass"].node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = .042
    shader.inputs["Metallic"].default_value = .51
    coords = tree.nodes.new("ShaderNodeTexCoord")
    coords.location = (-1170, -32)
    scale = tree.nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (132, 109, 1)
    scale.location = (-950, -32)
    waves = tree.nodes.new("ShaderNodeTexNoise")
    waves.location = (-725, -32)
    waves.inputs["Scale"].default_value = 3
    waves.inputs["Detail"].default_value = 2.95
    waves.inputs["Distortion"].default_value = 1.9
    slope = tree.nodes.new("ShaderNodeBump")
    slope.location = (-407, -38)
    slope.inputs["Strength"].default_value = .65
    slope.inputs["Distance"].default_value = .00147
    tree.links.new(coords.outputs["Generated"], scale.inputs[0])
    tree.links.new(scale.outputs["Vector"], waves.inputs["Vector"])
    tree.links.new(waves.outputs["Fac"], slope.inputs["Height"])
    tree.links.new(slope.outputs["Normal"], shader.inputs["Normal"])
