"""Small mesh operations shared by the hair, the jewellery and the clothes."""

import math
from typing import NamedTuple

import numpy as np
from lib import scene, skinning
from lib.paths import require


def bend(start, end, pole, upper, lower):
    """Two rigid links and a preferred bend direction in the same coordinate system."""
    ray = end - start
    distance = ray.length
    require(abs(upper - lower) < distance < upper + lower, f"Unreachable two-link span of {distance:.6f} m")
    direction = ray.normalized()
    axis = pole - direction * direction.dot(pole)
    require(axis.length > 1.e-7, "Pole parallel to the limb")
    along = .5 * (distance + (upper * upper - lower * lower) / distance)
    joint = start + direction * along + axis.normalized() * math.sqrt(upper * upper - along * along)
    require(max(abs((joint - start).length - upper), abs((joint - end).length - lower)) < 1.e-5, "Stretched limb")
    return joint


def unit(vectors):
    lengths = np.linalg.norm(vectors, axis=-1, keepdims=True)
    require(np.isfinite(lengths).all() and np.all(lengths > 1e-10), "Degenerate surface frame")
    return vectors / lengths


def subset(influences, indices):
    return skinning.Influences(influences.bones[indices], influences.weights[indices])


def shape(obj, name, points):
    require(points.shape == (len(obj.data.vertices), 3) and np.isfinite(points).all(), f"Invalid {name} shape of {obj.name}")
    if not obj.data.shape_keys:
        obj.shape_key_add(name="Basis", from_mix=False).value = 0.0
    target = obj.shape_key_add(name=name, from_mix=False)
    target.value = 0.0
    target.data.foreach_set("co", points.astype(np.float32).ravel())
    return target


def strand_data(obj):
    curves = obj.data
    samples = len(curves.points) // len(curves.curves)
    starts = np.empty(len(curves.curves) + 1, dtype=np.int32)
    curves.curve_offset_data.foreach_get("value", starts)
    require(samples >= 2 and np.all(np.diff(starts) == samples), f"Inconsistent strand lengths on {obj.name}")
    points = np.empty((len(curves.curves), samples, 3), dtype=np.float32)
    curves.points.foreach_get("position", points.ravel())
    radii = np.empty(points.shape[:2], dtype=np.float32)
    curves.attributes["radius"].data.foreach_get("value", radii.ravel())
    return points.astype(np.float64), radii


def ribbons(points, radius, across):
    """Sweep a tapered strand with consistently oriented edges, free of camera dependencies."""
    return _ribbon_edges(points, radius, across, unit(np.gradient(points, axis=1)))


def _ribbon_edges(points, radius, across, tangent):
    guide = np.broadcast_to(across, points.shape)
    direction = guide - (tangent * guide).sum(axis=2, keepdims=True) * tangent
    # A strand running exactly along the guide is given the most transverse axis.
    parallel = np.linalg.norm(direction, axis=2) < .05
    if parallel.any():
        axis = tangent[parallel]
        direction[parallel] = np.cross(axis, np.eye(3)[np.argmin(np.abs(axis), axis=1)])
    direction = unit(direction)
    signs = np.where((direction[:, 1:] * direction[:, :-1]).sum(axis=2) < 0, -1.0, 1.0)
    direction[:, 1:] *= np.cumprod(signs, axis=1)[:, :, None]
    edge = direction * np.asarray(radius)[..., None]
    return np.stack((points - edge, points + edge), axis=2).reshape(-1, 3)


def padded_width(radius, padding=.00052):
    """Support a narrow strand with a wider translucent strip. The atlas returns its true coverage."""
    return np.hypot(radius, padding)


def cheek_axis(curves):
    """Present some of the fine ribbon to both the frontal and the profile view."""
    axis = np.zeros_like(curves)
    axis[:, :, 0] = 1.
    axis[:, :, 1] = .957 * np.sign(curves[:, :, 0])
    return axis


class FibreGroup(NamedTuple):
    """Guides sharing a sample count, with per-point widths and ribbon direction."""
    points: np.ndarray
    radius: np.ndarray
    across: np.ndarray | tuple[float, float, float] = (1., 0., 0.)


def fibres(name, collection, points, radius, material, across=(1, 0, 0), *, padding=.00052):
    return fibre_groups(name, collection, material, (FibreGroup(points, radius, across),), padding=padding)


def fibre_groups(name, collection, material, groups: tuple[FibreGroup, ...], *, padding=.00052):
    """Pack locks with different sample counts into one draw. Never connect two different paths."""
    require(groups, f"Missing strands on {name}")
    fine = material.get("fibreCoverage", False)
    parts, faces, charts, tangents = [], [], [], []
    offset = 0
    for points, radius, across in groups:
        widths = padded_width(radius, padding) if fine else radius
        tangent = unit(np.gradient(points, axis=1))
        coords = _ribbon_edges(points, widths, across, tangent)
        first = np.arange(0, len(coords), 2).reshape(points.shape[:2])[:, :-1].ravel()
        faces.append((first[:, None] + [0, 1, 3, 2] + offset).ravel())
        if fine:
            fraction = np.broadcast_to(np.asarray(radius) / widths, points.shape[:2]).ravel()
            charts.append(np.column_stack((np.tile((.008, .992), len(fraction)), np.repeat(.008 + .984 * fraction, 2))))
        parts.append(coords)
        tangents.append(tangent.reshape(-1, 3))
        offset += len(coords)
    loops = np.concatenate(faces)
    uv = np.concatenate(charts)[loops] if fine else None
    obj = scene.mesh_object(name, np.concatenate(parts), loops, np.arange(0, len(loops), 4), collection, uv=uv)
    scene.assign(obj, material)
    flow = obj.data.attributes.new("Strand direction", "FLOAT_VECTOR", "POINT")
    flow.data.foreach_set("vector", np.repeat(np.concatenate(tangents), 2, axis=0).astype(np.float32).ravel())
    return obj


def piping(name, collection, points, facing, radius, material, sides=6):
    """A closed rolled edge. The seam shares the longitudinal samples of the cloth's last row."""
    ahead = unit(np.roll(points, -1, axis=0) - np.roll(points, 1, axis=0))
    lateral = unit(np.cross(facing, ahead))
    outward = np.cross(ahead, lateral)
    angle = np.arange(sides) * (2 * np.pi / sides)
    circle = np.cos(angle)[:, None] * outward[:, None, :] + np.sin(angle)[:, None] * lateral[:, None, :]
    vertices = (points[:, None, :] + radius * circle).reshape(-1, 3)
    index = np.arange(len(vertices)).reshape(-1, sides)
    following = np.roll(index, -1, axis=1)
    # The cloth normal can rotate by half a turn across a tight pleat. Join the
    # nearest orientation of each pair of cross-sections, including the closing one.
    neighbour = np.roll(circle, -1, axis=0)
    alignment = [np.sum(circle * np.roll(neighbour, -step, axis=1), axis=(1, 2)) for step in range(sides)]
    shift = np.argmax(alignment, axis=0)
    other = np.take_along_axis(np.roll(index, -1, axis=0), (index + shift[:, None]) % sides, axis=1)
    loops = np.stack((index, other, np.roll(other, -1, axis=1), following), axis=2).ravel()
    obj = scene.mesh_object(name, vertices, loops, np.arange(0, len(loops), 4), collection)
    scene.assign(obj, material)
    return obj
