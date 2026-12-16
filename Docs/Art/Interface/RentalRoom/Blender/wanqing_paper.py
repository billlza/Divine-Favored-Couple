"""The folded notice and the outpatient record below it. Neither is a full-page decal."""

import math

import bmesh
import numpy as np
from surface_image import chart, glaze
from wanqing_lacquer import centre_grid, field, smooth
from wanqing_room import LEVEL
from workshop import empty, material, mesh, textmesh

WIDTH = .215
HEIGHT = .151
CELLS = (100, 70)


def stock():
    rng = np.random.default_rng(191)
    u, v = centre_grid(1024, 768)
    dust = field(rng, u, v, 443, 294)
    tooth = rng.uniform(-1., 1., dust.shape)
    ageing = .62 * field(rng, u, v, 5, 7) + .38 * field(rng, u, v, 36, 36)
    blurred = np.minimum(u, 1 - u) + .017 * ageing
    edge = smooth(1 - np.minimum(blurred, np.minimum(v, 1 - v)) * 14)
    fibre = field(rng, u, v, 92, 321)
    base = .979 + .018 * tooth + .048 * ageing + .026 * dust + .021 * fibre - .087 * edge
    rgb = np.array((.878, .856, .802)) * base[:, :, None]
    glaze("Rag paper", rgb, .828, height=.071 * tooth + .026 * dust + .07 * fibre, repeat=False)
    material("Carbon copy", (.045, .049, .057), .835)
    material("Vermilion title", (.307, .043, .028), .772)
    material("Copy rule", (.088, .168, .203), .828)


def lift(x, y, page):
    """Two softened fold lines with their own centres and a partially upturned corner."""
    u, v = x / WIDTH + .5, y / HEIGHT + .5
    crease = math.exp(-abs(x + .015 - .022 * y) / .0078)
    cross = math.exp(-abs(y + .024 + .031 * x) / .0067)
    ripple = .00019 * math.sin(17 * u + v) + .0001 * math.sin(14 * v + u)
    if page:
        curl = .0048 * u ** 10 * (1 - v) ** 5 + .0026 * (1 - u) ** 7 * v ** 4
        return .00147 + .0019 * crease + .00121 * cross + curl + ripple
    return .00052 + .00021 * crease + .00021 * cross + .00035 * v ** 8 + ripple * .61


def sheet(root, page):
    nx, ny = CELLS
    verts, uv, faces = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x, y = (u - .5) * WIDTH, (v - .5) * HEIGHT
            verts.append((x, y, lift(x, y, page)))
            uv.append((u, v))
            if i and j:
                k = j * (nx + 1) + i
                faces.append((k - nx - 2, k - nx - 1, k, k - 1))
    name = "Folded report" if page else "Outpatient sheet"
    paper = chart(mesh(name, verts, faces, "Rag paper", root, smooth=True), uv, "Paper")
    shell = paper.modifiers.new("Leaf thickness", "SOLIDIFY")
    shell.thickness = .00022
    return paper


def label(parent, name, text, x, y, height, ink="Carbon copy", *, page=True):
    ob = textmesh(name, text, (x, y, 0), height, ink, parent, printed=True)
    if not ob.data.vertices:
        raise ValueError(f"Missing printed glyphs for {name}")
    # A single straight stroke may span several creases even when both of its
    # endpoints clear the paper. Split the type on the underlying sheet grid.
    letters = bmesh.new()
    try:
        letters.from_mesh(ob.data)
        for axis, (offset, size, cells) in enumerate(zip((x, y), (WIDTH, HEIGHT), CELLS, strict=True)):
            normal = (1, 0, 0) if axis == 0 else (0, 1, 0)
            lo = min(v.co[axis] for v in letters.verts)
            hi = max(v.co[axis] for v in letters.verts)
            for index in range(1, cells):
                at = size * (index / cells - .5) - offset
                if lo < at < hi:
                    geometry = [*letters.verts, *letters.edges, *letters.faces]
                    plane = tuple(at * k for k in normal)
                    bmesh.ops.bisect_plane(letters, geom=geometry, dist=1e-8, plane_co=plane, plane_no=normal)
        for vertex in letters.verts:
            p = vertex.co
            p.z += lift(x + p.x, y + p.y, page) + .000143
        letters.to_mesh(ob.data)
    finally:
        letters.free()
    ob.data.update()
    return ob


def line(parent, left, right, y, width, ink="Copy rule", *, page=True):
    verts, faces = [], []
    for i in range(101):
        x = left + (right - left) * i / 100
        for offset in (-width * .5, width * .5):
            z = lift(x, y + offset, page) + .000109
            verts.append((x, y + offset, z))
        if i:
            k = i * 2
            faces.append((k - 2, k, k + 1, k - 1))
    mesh("Stationery rule", verts, faces, ink, parent)


def notification():
    stock()
    folder = empty("ClinicSlip", (-.274, .266, LEVEL - .000135))
    folder.rotation_euler.z = .137
    under = empty("Medical record", (.006, .019, 0), folder)
    under.rotation_euler.z = -.088
    sheet(under, False)
    label(under, "Record heading", "门  诊  病  历", 0, .066, .0102, "Copy rule", page=False)
    line(under, -.095, .095, .057, .00038, page=False)
    sheet(folder, True)
    label(folder, "Printed heading", "病  危  通  知  书", .0, .048, .0173, "Vermilion title")
    line(folder, -.092, .092, .033, .00067, "Vermilion title")
    line(folder, -.092, .092, .0314, .00028, "Vermilion title")
    label(folder, "Patient name", "患者姓名     陈怀安", -.056, .014, .0088)
    line(folder, -.055, -.011, .0078, .00031)
    label(folder, "Notification", "患者病情危重，特此告知。", -.042, -.011, .00747)
    line(folder, -.092, .092, -.034, .00035)
    label(folder, "Unfilled signature", "家属签字", -.072, -.051, .0069)
    line(folder, -.051, .019, -.0551, .00037)
    label(folder, "Patient copy", "（患者留存）", .074, -.060, .0058)
    return folder
