"""Hair-curve objects and their material. Import only inside Blender."""
import bpy
import numpy as np

from .paths import require
from .shading import Graph


def curves_object(name, strands, radii, destination, material):
    """Create a Curves object from ``strands`` (S, P, 3) with per-point ``radii`` (P,) or (S, P)."""
    strands = np.asarray(strands, dtype=np.float32)
    require(strands.ndim == 3 and strands.shape[2] == 3 and strands.shape[1] >= 2, "Strands must be (S, P, 3)")
    require(bool(np.isfinite(strands).all()), f"{name} has non-finite strand points")
    count, points = strands.shape[:2]
    radii = np.broadcast_to(np.asarray(radii, dtype=np.float32), (count, points))
    curves = bpy.data.hair_curves.new(name)
    curves.add_curves([points] * count)
    require(len(curves.points) == count * points, "Curve allocation did not produce the requested points")
    curves.points.foreach_set("position", strands.reshape(-1))
    attribute = curves.attributes.get("radius") or curves.attributes.new("radius", "FLOAT", "POINT")
    attribute.data.foreach_set("value", np.ascontiguousarray(radii).reshape(-1))
    curves.materials.append(material)
    result = bpy.data.objects.new(name, curves)
    destination.objects.link(result)
    return result


def hair_material(name, melanin=0.92, redness=0.55, roughness=0.26, radial_roughness=0.45, tint=(1.0, 1.0, 1.0), variation=0.12):
    g = Graph(name)
    info = g.node("ShaderNodeHairInfo")
    shader = g.node("ShaderNodeBsdfHairPrincipled", parametrization="MELANIN")
    g.set(shader, "Melanin", melanin)
    g.set(shader, "Melanin Redness", redness)
    g.set(shader, "Roughness", roughness)
    g.set(shader, "Radial Roughness", radial_roughness)
    g.set(shader, "Tint", (*tint, 1.0))
    g.set(shader, "IOR", 1.55)
    g.set(shader, "Random Color", variation)
    g.set(shader, "Random Roughness", 0.18)
    g.set(shader, "Random", g.out(info, "Random"))
    return g.surface(shader.outputs[0])


def fibre_material(name, color, roughness=0.45):
    """An opaque fibre, for lashes: the hair shader lets too much light through a single dark hair."""
    g = Graph(name)
    shader = g.principled(Base_Color=(*color, 1.0), Roughness=roughness)
    return g.surface(shader.outputs[0])


def polyline(roots, directions, lengths, bend, points=8):
    """Integrate strands whose heading follows ``bend(t, heading)``.

    ``directions`` (S, 3) are unit start headings. ``bend`` maps the fraction
    ``t`` in [0, 1] and the start headings to the headings at ``t``.
    """
    roots = np.asarray(roots, dtype=np.float64)
    steps = np.linspace(0.0, 1.0, points)
    result = np.empty((len(roots), points, 3))
    result[:, 0] = roots
    for index in range(1, points):
        middle = 0.5 * (steps[index - 1] + steps[index])
        heading = bend(middle, directions)
        heading = heading / np.linalg.norm(heading, axis=1, keepdims=True)
        result[:, index] = result[:, index - 1] + heading * (lengths * (steps[index] - steps[index - 1]))[:, None]
    return result


def taper(root, tip, points):
    return np.linspace(root, tip, points)
