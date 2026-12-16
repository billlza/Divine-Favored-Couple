"""Common local metre frame, surfaces and closed sweeps for the Pingxi residents."""

from dataclasses import dataclass
from pathlib import Path

import bpy
import numpy as np
import pingxi_flax
import pingxi_palms
import pingxi_skin
from build_valley import vertex_tint
from landscape import group, mesh_object, surface
from pingxi_materials import FLAX, HESSIAN, PALMS, PORTRAITS, paint, scanned

from .weave import lay_out

TAU = 2 * np.pi
DYE = "Complexion and fibre"
SOIL = "Wear on the hem"


def unit(vectors):
    scale = np.linalg.norm(vectors, axis=-1, keepdims=True)
    if not np.isfinite(scale).all() or scale.min() < 1.e-9:
        raise ValueError("Collapsed direction in a garment fitting")
    return vectors / scale


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def wear(points):
    """Sample stains in garment coordinates. Adjacent panels share the same field."""
    x, y, z = points.T
    cloud = np.sin(28 * x + 7.3 * z + 4 * np.cos(17 * y + 5 * z))
    grain = np.cos(96 * z + 7 * np.sin(27 * x + 28 * y)) * np.sin(75 * x - 36 * y + 3.2 * cloud)
    fleck = .078 * np.sin(192 * x - 121 * y + 148 * z)
    worn = .248 * smooth(.09, 1., cloud + .618 * grain + fleck)
    splashed = .49 * smooth(.232 + .031 * cloud + .058 * grain, .055, z)
    return np.repeat((worn + splashed)[:, None], 3, axis=1)


def stain(material):
    """The scanned weave stays visible under a thin layer of road dust."""
    tree = material.node_tree
    mask = tree.nodes.new("ShaderNodeAttribute")
    mask.attribute_name = SOIL
    shader = tree.nodes["Principled BSDF"].inputs["Base Color"]
    dust = tree.nodes.new("ShaderNodeMixRGB")
    dust.inputs[2].default_value = (.043, .029, .018, 1.)
    tree.links.new(mask.outputs["Fac"], dust.inputs[0])
    tree.links.new(shader.links[0].from_socket, dust.inputs[1])
    tree.links.new(dust.outputs[0], shader)
    material["walk_stain"] = dust.inputs[2].default_value[:3]


def palette():
    result = {}
    for name, color, rough in (
        ("skin", (.38, .205, .126), .63), ("hair", (.025, .016, .013), .61),
        ("eye", (.184, .121, .074), .168), ("straw", (.37, .229, .11), .82)
    ):
        mat = surface("Townsfolk " + name, color, rough)
        tree = mat.node_tree
        pigment = tree.nodes.new("ShaderNodeAttribute")
        pigment.attribute_name = DYE
        tree.links.new(pigment.outputs["Color"], tree.nodes["Principled BSDF"].inputs["Base Color"])
        if name == "eye":
            tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.376
            mat["walk_cornea"] = True
        result[name] = mat
    result["face"] = scanned("Townsfolk complexion", PORTRAITS, (.41, .21, .142), (1., 1., 1.),
                             pingxi_skin.SPAN, .00084, uv=pingxi_skin.UV, warm=1.)
    paint(result["face"], DYE, .75)
    result["palm"] = scanned("Townsfolk hands", PALMS, (.36, .19, .12), (1., 1., 1.),
                             pingxi_palms.SPAN, pingxi_palms.RELIEF, uv=pingxi_palms.UV, warm=1.)
    paint(result["palm"], DYE, .58)
    # The patched coats have their own weave. Bindings, loads and narrow trims
    # use the original jute scan with the same set of linear dye gains.
    for name, color in (
        ("madder", (.55, .19, .111)), ("flax", (.79, .722, .538)), ("reed", (.48, .423, .291)),
        ("walnut", (.165, .11, .075)), ("slate", (.139, .225, .264)), ("sedge", (.35, .396, .249)),
        ("clay", (.394, .235, .143)), ("ink", (.069, .091, .101)), ("moss", (.117, .213, .169))
    ):
        result[name] = scanned("Homespun " + name, HESSIAN, color, color, (.238, .238, .238), .00134, warm=.43)
        stain(result[name])
        if any(p.coat == name for p in PEOPLE):
            cloth = scanned("Patched flax " + name, FLAX, color, color, pingxi_flax.SPAN, pingxi_flax.RELIEF, warm=.76)
            stain(cloth)
            result["jacket_" + name] = cloth
    for material in result.values():
        material["fine_occlusion"] = True
    return result


@dataclass(frozen=True)
class Pattern:
    role: str
    height: float  # eye height above level ground
    skin: tuple
    hair: tuple
    coat: str
    under: str
    lower: str
    patch: str
    waist: str
    pitch: float
    look: float

    @property
    def jacket(self):
        return "jacket_" + self.coat


PEOPLE = (
    Pattern("mender", 1.382, (.415, .225, .151), (.082, .067, .054), "slate", "reed", "walnut", "flax", "ink", .175, -.19),
    Pattern("porter", 1.559, (.325, .159, .092), (.024, .018, .014), "walnut", "reed", "ink", "sedge", "slate", .117, .16),
    Pattern("dyer", 1.456, (.498, .266, .165), (.026, .017, .014), "moss", "slate", "reed", "clay", "madder", .063, .215),
)


class Figure:
    def __init__(self, pattern, target, paints):
        self.pattern = pattern
        self.paints = paints
        self.home = group(pattern.role.capitalize(), target)
        self.root = bpy.data.objects.new(pattern.role.capitalize() + " on the lane", None)
        self.root.empty_display_size = .16
        self.home.objects.link(self.root)
        with np.load(Path(__file__).with_name("fittings.npz"), allow_pickle=False) as fitted:
            labels = ("head", "quads", "eyes", "ears", "lips", "hand", "knuckles", "nails")
            self.parts = {key: fitted[pattern.role + "_" + key] for key in labels}
            self.parts["grip"] = fitted["palm_quads"]
            self.parts["palm_uv"] = fitted["palm_uv"]
        self.h = pattern.height
        self.man = pattern.role == "porter"
        self.older = pattern.role == "mender"

    def make(self, name, vertices, faces, dye, *, tint=None, smooth_faces=True):
        points = np.asarray(vertices, dtype=float).reshape(-1, 3)
        if len(points) < 3 or not np.isfinite(points).all():
            raise ValueError(f"Incomplete mesh for {name}")
        if (dye in ("skin", "hair", "eye", "straw", "face", "palm")) != (tint is not None):
            raise ValueError(f"Wrong pigment type for {name}")
        obj = mesh_object(name, points.tolist(), faces, self.home, self.paints[dye], "townsfolk")
        obj["detail"] = name
        obj.parent = self.root
        if smooth_faces:
            obj.data.polygons.foreach_set("use_smooth", np.ones(len(obj.data.polygons), dtype=bool))
        if tint is not None:
            rgb = np.broadcast_to(tint, (len(points), 3))
            if not np.isfinite(rgb).all() or rgb.min() < 0 or rgb.max() > 1:
                raise ValueError(f"Bad pigment on {name}")
            vertex_tint(obj, rgb, DYE)
        else:
            vertex_tint(obj, wear(points), SOIL)
        return obj

    def cloth(self, name, rings, dye, *, cap=False, tint=None, flip=False, seams=1, ease=False):
        """Ring zero at the foot. Columns walk from the front towards the wearer's left."""
        points = np.asarray(rings)
        rows, count, _ = points.shape
        grid = np.arange(rows * count).reshape(rows, count)
        after = np.roll(grid, -1, axis=1)
        faces = np.stack((grid[:-1], after[:-1], after[1:], grid[1:]), axis=-1).reshape(-1, 4).tolist()
        if cap:
            faces.extend((grid[0, ::-1].tolist(), grid[-1].tolist()))
        if flip:
            faces = [face[::-1] for face in faces]
        obj = self.make(name, points, faces, dye, tint=tint)
        if tint is None and not cap:
            if flip:
                raise ValueError(f"Reversed winding on a weft chart for {name}")
            lay_out(obj, points, seams, ease=ease)
        return obj

    def panel(self, name, grid, dye, *, tint=None):
        points = np.array(grid)
        rows, columns, _ = points.shape
        base = np.arange(rows * columns).reshape(rows, columns)[:-1, :-1].ravel()
        faces = (base[:, None] + [0, 1, columns + 1, columns]).tolist()
        obj = self.make(name, points, faces, dye, tint=tint)
        if tint is None:
            lay_out(obj, points)
        return obj

    def bead(self, name, centre, size, dye, *, axes=None, tint=None, sides=24, rings=12):
        if axes is None:
            axes = np.eye(3)
        angle = TAU * np.arange(sides) / sides
        y = np.linspace(-np.pi / 2, np.pi / 2, rings + 1)[1:-1, None]
        p = np.stack(np.broadcast_arrays(np.cos(y) * np.sin(angle), -np.cos(y) * np.cos(angle), np.sin(y)), axis=2)
        p = np.vstack((p.reshape(-1, 3), (0., 0., -1.), (0., 0., 1.)))
        ids = np.arange(len(p) - 2).reshape(-1, sides)
        following = np.roll(ids, -1, axis=1)
        faces = np.stack((ids[:-1], following[:-1], following[1:], ids[1:]), axis=2).reshape(-1, 4).tolist()
        for j in range(sides):
            faces.append((len(p) - 2, int(following[0, j]), int(ids[0, j])))
            faces.append((len(p) - 1, int(ids[-1, j]), int(following[-1, j])))
        return self.make(name, (p * size) @ axes.T + centre, faces, dye, tint=tint)


class Cords:
    """Accumulate separate lengths of thread, reeds or hair in a single editable mesh."""
    def __init__(self, sides=6):
        self.sides = sides
        self.vertices = []
        self.faces = []
        self.colors = []

    def length(self, path, radius, color=None, *, closed=False):
        points = np.asarray(path, dtype=float)
        if len(points) < 2:
            raise ValueError("A sweep needs a centre line")
        count = self.sides
        angle = np.arange(count) * (TAU / count)
        tangent = unit(np.roll(points, -1, 0) - np.roll(points, 1, 0)) if closed else unit(np.gradient(points, axis=0))
        lateral = np.eye(3)[np.argmin(np.abs(tangent[0]))]
        section = []
        for axis in tangent:
            lateral = unit(lateral - np.dot(lateral, axis) * axis)
            section.append(np.cos(angle)[:, None] * lateral + np.sin(angle)[:, None] * np.cross(axis, lateral))
        widths = np.broadcast_to(radius, (len(points),))
        if np.any(widths <= 0) or not np.isfinite(widths).all():
            raise ValueError("Nonpositive thread radius")
        tube = (points[:, None, :] + np.array(section) * widths[:, None, None]).reshape(-1, 3)
        ids = np.arange(len(tube)).reshape(-1, count) + len(self.vertices)
        self.vertices.extend(tube)
        if color is not None:
            self.colors.extend(np.broadcast_to(color, (len(tube), 3)))
        start, end = ids[:-1], ids[1:]
        if closed:
            start = ids
            end = np.roll(ids, -1, axis=0)
            shift = np.argmax([np.sum(section[-1] * np.roll(section[0], k, axis=0)) for k in range(count)])
            end[-1] = np.roll(end[-1], shift)
        else:
            self.faces.extend((ids[0, ::-1].tolist(), ids[-1].tolist()))
        loops = np.stack((start, np.roll(start, -1, axis=1), np.roll(end, -1, axis=1), end), axis=2)
        self.faces.extend(loops.reshape(-1, 4).tolist())

    def emit(self, figure, name, dye):
        return figure.make(name, self.vertices, self.faces, dye, tint=self.colors or None)
