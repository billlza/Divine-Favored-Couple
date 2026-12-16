"""The five layers of loose hair in the travelling pose and their still-air guides.

Keep the source on each mesh as a named Blender point attribute. A seated
pose and the river gust must each start from the same unbent hair. Only
the posed vertices, normals and shading frame enter the Metal package.
"""

import numpy as np
from lib.paths import require
from wanqing_mesh import components

from . import feather, fringe, geometry, hair_frames
from .binding import positions
from .loom import smooth

STILL = "Still air"
FIBRES = "Silhouette Tail"


def locks(obj, rest, moved):
    """Let neighbouring cards share a turn while their tips separate."""
    broad = obj.name == "Layered black silk"
    rng = np.random.default_rng(2829 if broad else 728)
    stray = obj.name == "HairCards_LOD0_flyaways"
    for row in feather.sections(obj):
        lock = moved[row].reshape(-1, 3, 3)
        start = rest[row].reshape(lock.shape)
        turn = smooth(1.52, 1.27, start[:, 1, 2]) * (1. if broad else .65)
        # Near the far shoulder the forward wisps must clear the raised
        # collar before leaving the main fall.
        free = stray and start[-1, 1, 0] < .05
        hair_frames.loose_lock(start, lock, turn, tip_width=.459 if broad else .146,
                               gust=rng.uniform(-1., 1.), stray=free)


def fibres(mesh, rest, moved, *, riverside=False):
    """Transport the section of each flyaway without stretching its coverage profile."""
    bounds = components(mesh)
    spans = np.diff(bounds)
    require(len(spans) and spans[0] >= 6 and spans[0] % 2 == 0 and np.all(spans == spans[0]),
            "Unequal sections on the long flyaways")
    edges = rest.reshape(len(spans), -1, 2, 3)
    centre = edges.mean(axis=2)
    curve = moved.reshape(edges.shape).mean(axis=2)
    for i, line in enumerate(centre):
        gust = np.cos(2.39 * i)
        if riverside:
            curve[i] = hair_frames.wind_guide(line, curve[i], gust)
        else:
            curve[i] = hair_frames.hanging_guide(line, curve[i], gust, stray=line[-1, 0] < -.019)
    reference = np.stack((edges[:, :, 0], centre, edges[:, :, 1]), axis=2)
    transported = np.repeat(curve[:, :, None], 3, axis=2)
    hair_frames.follow_guide(reference, transported, np.ones(centre.shape[:2]), curl=riverside)
    across = geometry.unit(transported[:, :, 2] - transported[:, :, 0])
    radius = .5 * np.linalg.norm(edges[:, :, 1] - edges[:, :, 0], axis=2)
    return geometry.ribbons(curve, radius, across)


def place(obj, points):
    if obj.name == FIBRES:
        centre = points.reshape(len(components(obj.data)) - 1, -1, 2, 3).mean(axis=2)
        direction = geometry.unit(np.gradient(centre, axis=1))
        flow = np.repeat(direction.reshape(-1, 3), 2, axis=0)
        obj.data.attributes["Strand direction"].data.foreach_set("vector", flow.astype(np.float32).ravel())
    feather.draped(obj, points)


def dress(obj, rest):
    """Pose the five rear layers from their common still-air fitting."""
    if obj.name == "Inner cascade":
        return hair_frames.gather_lining(rest, fringe.LINING_COLUMNS)
    moved = hair_frames.shoulder_sweep(rest)
    if obj.name == FIBRES:
        return fibres(obj.data, rest, moved)
    require(obj.name.startswith("HairCards_") or obj.name == "Layered black silk", f"Unknown hair layer {obj.name}")
    locks(obj, rest, moved)
    return moved


def travelling(collection):
    for name in fringe.BACK:
        obj = collection.objects[name]
        mesh = obj.data
        require(STILL not in mesh.attributes, f"Wind already applied to {name}")
        rest = positions(obj)
        if name.startswith("HairCards_"):
            for row in feather.sections(obj):
                hair_frames.tuck_behind_ear(rest[row].reshape(-1, 3, 3))
        if name != "Inner cascade":
            hair_frames.waist_cut(rest, 2 if name == FIBRES else 3)
        attribute = mesh.attributes.new(STILL, "FLOAT_VECTOR", "POINT")
        attribute.data.foreach_set("vector", rest.astype(np.float32).ravel())
        place(obj, dress(obj, rest))


def check_lengths(obj, rest, moved):
    """Check individual sections after the round trip through two float32 vertex arrays."""
    if obj.name == "Inner cascade":
        return
    columns = 2 if obj.name == FIBRES else 3
    bounds = components(obj.data)
    require(np.all(np.diff(bounds) % columns == 0), f"Partial hair section on {obj.name}")
    edges = np.arange(len(rest) // columns - 1)
    connected = ~np.isin(edges + 1, bounds[1:-1] // columns)

    def lengths(points):
        rows = points.reshape(-1, columns, 3)
        centre = rows[:, 1] if columns == 3 else rows.mean(axis=1)
        return np.linalg.norm(np.diff(centre, axis=0)[connected], axis=1)

    drift = np.abs(lengths(rest) - lengths(moved))
    require(drift.max() < 5.e-7, f"Stretch on {obj.name}: {drift.max() * 1.e6:.3f} µm")


def guides(obj):
    attribute = obj.data.attributes.get(STILL)
    require(attribute and attribute.domain == "POINT" and attribute.data_type == "FLOAT_VECTOR",
            f"Missing still-air guides on {obj.name}")
    rest = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    attribute.data.foreach_get("vector", rest.ravel())
    current = positions(obj)
    pinned = rest[:, 2] > 1.55
    require(np.isfinite(rest).all() and np.allclose(rest[pinned], current[pinned], atol=2.e-6, rtol=0.)
            and (rest[:, 0] - current[:, 0]).max() > .16, f"Invalid sweep or displaced root on {obj.name}")
    rest = rest.astype(np.float64)
    check_lengths(obj, rest, current)
    return rest


def release(collection):
    """Supply each performance with undeformed lengths. The active file is a fresh copy of the master."""
    for name in fringe.BACK:
        obj = collection.objects[name]
        place(obj, guides(obj))
        obj.data.attributes.remove(obj.data.attributes[STILL])
