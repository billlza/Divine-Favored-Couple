"""Pine sprays for the riverbank and clearing, grown on the branches of the Cangyun library trees."""

import math
from dataclasses import dataclass
from itertools import pairwise

import numpy as np
import wanqing_needles as needles
from illustration_strands import curve
from surface_image import tile
from wanqing_mesh import components, points
from wanqing_willow import BARK, Crown, foot_of
from workshop import MAT, material

SPRAY = "Pine spray"


@dataclass(frozen=True)
class Stand:
    """The packed bank and the Yueying library use different names for the same four slots."""
    names: tuple[str, ...]
    palette: tuple[str, ...]
    bark: str
    total: int
    near: int


BANK = Stand(("Lower hillside pine", "Pine on ridge"), ("Pine bark", *(f"Pine needles {i}" for i in range(3))), BARK, 68, 4)
FOREST = Stand(("Pine in mist",), ("Fissured pine bark", *(f"Pine needles {i}" for i in range(1, 4))), "Bark", 26, 6)


def forks(bough, rng):
    """Stagger the twigs on alternate sides of a bough, from its elbow to its tip."""
    heading = bough[-1, :2] - bough[0, :2]
    azimuth = math.atan2(heading[1], heading[0])
    for i, fraction in enumerate(np.linspace(.28, .96, 6)):
        distance = fraction * (len(bough) - 1)
        segment = int(distance)
        origin = bough[segment] + (distance % 1) * (bough[segment + 1] - bough[segment])
        angle = azimuth + (-1) ** i * rng.uniform(.54, 1.19)
        length = rng.uniform(.71, 1.31) * (1.18 - .35 * fraction)
        yield origin, origin + (math.cos(angle) * length, math.sin(angle) * length, rng.uniform(.09, .36))


def pigment():
    colour, coverage = needles.atlas()
    material(SPRAY, (.05, .098, .072), .89)
    tree = MAT[SPRAY].node_tree
    bs = tree.nodes["Principled BSDF"]
    brush = tree.nodes.new("ShaderNodeTexImage")
    brush.image = tile("PinesprayAlbedo.png", colour, coverage=coverage)
    brush.extension = "EXTEND"
    brush.location = (-480, 0)
    tree.links.new(brush.outputs["Color"], bs.inputs["Base Color"])
    tree.links.new(brush.outputs["Alpha"], bs.inputs["Alpha"])


def leader(crown, rings, near, rng):
    """Retain the planted axis and inclination. Round the trunk and taper it into the wind."""
    axis = rings.mean(axis=1)
    trunk = curve(axis, 25 if near else 17)
    u = np.linspace(0., 1., len(trunk))
    phase = rng.uniform(0., math.tau)
    trunk[:, 0] += (.084 * np.sin(17 * u + phase) + .161 * np.sin(9.2 * u)) * u
    trunk[:, 1] += .133 * np.cos(13 * u + phase) * u
    width = np.linalg.norm(rings - axis[:, None], axis=2).mean(axis=1)
    radii = np.interp(u, np.linspace(0., 1., len(width)), width)
    crown.wood(trunk, radii.tolist(), 12 if near else 6, .96)
    return trunk


def branch(crown, spine, trunk, near, rng):
    """Support the spray with a sweeping branch. Thicken the collar at the fork."""
    spine[0] = foot_of(spine[0], trunk)
    bough = curve(spine, 13 if near else 10)
    along = bough[-1] - bough[0]
    across = np.array((-along[1], along[0], 0.))
    t = np.linspace(0., 1., len(bough))
    phase = rng.uniform(0., math.tau)
    lift = rng.uniform(-.24, .31)
    reach = np.linalg.norm(across)
    bough += np.sin(math.pi * t)[:, None] * (.084 * np.sin(6.72 * t + phase))[:, None] * across
    bough[:, 2] += lift * t + reach * .032 * np.sin(math.tau * t) * np.sin(8.84 * t + phase)
    altitude = (bough[0, 2] - trunk[0, 2]) / (trunk[-1, 2] - trunk[0, 2])
    shoulder = min(.051 + .012 * reach, .187 * (1 - altitude) + .014)
    radii = .008 + shoulder * (1 - t) ** 1.14 * (1 + .167 * np.exp(-14 * t))
    crown.wood(bough, radii.tolist(), 7 if near else 5, .53)
    return bough


def refit(model, near, seed, stand):
    """Regrow a crown on the original Cangyun trunk and primary branches."""
    rng = np.random.default_rng(seed)
    if tuple(slot.name for slot in model.materials) != stand.palette:
        raise ValueError(f"Missing pine palette on {model.name}")
    xyz = points(model).astype(float)
    parts = [xyz[i:j] for i, j in pairwise(components(model))]
    ring_count, sides = (12, 11) if near else (8, 6)
    rings = parts[0].reshape(ring_count, sides, 3)
    # Both source pines have 24 vertices per primary limb. Only the near one
    # carries separate 21-vertex buttress roots. Discard the old foliage.
    limbs = [part for part in parts if len(part) == 24]
    if len(limbs) != (15 if near else 9):
        raise ValueError(f"Unexpected branch pattern on {model.name}")
    crown = Crown()
    trunk = leader(crown, rings, near, rng)
    if near:
        roots = [part for part in parts if len(part) == 21]
        if len(roots) != 5:
            raise ValueError(f"Unrecognised root flare on {model.name}")
        for root in roots:
            axis = root.reshape(3, 7, 3).mean(axis=1)
            axis[0] = foot_of(axis[0], trunk)
            crown.wood(curve(axis, 5), [.19, .139, .105, .054, .019], 7, .86)
    shoots = []
    for limb in limbs:
        spine = limb.reshape(-1, 8 if near else 6, 3).mean(axis=1)
        bough = branch(crown, spine, trunk, near, rng)
        shoots.extend(forks(bough, rng))
    for i in range(5):
        angle = math.tau * i / 5
        origin = trunk[-1] + (.074 + .213 * i) * (trunk[-2] - trunk[-1])
        shoots.append((origin, origin + (.53 * math.cos(angle), .53 * math.sin(angle), .319)))
    for shoot in shoots:
        crown.wood(np.asarray(shoot), [.033, .009], 4 if near else 3, .32)
    tips, quads, coordinates = needles.sprays(shoots, near, rng)
    crown.add(tips, quads, coordinates[quads.ravel()], 1)
    crown.replace(model, bark=stand.bark, foliage=SPRAY)


def grow(stage, stand=BANK):
    pigment()
    trees = {obj.data for obj in stage.objects if obj.name.startswith(stand.names)}
    for name, near in (("Near pine ", True), ("Distant pine ", False)):
        models = sorted((m for m in trees if m.name.startswith(name)), key=lambda m: m.name)
        if len(models) != 2:
            raise ValueError(f"Expected two {name}models, found {len(models)}")
        for i, model in enumerate(models):
            refit(model, near, 8003 + i, stand)
