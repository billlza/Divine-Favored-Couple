"""Stand-in shoulders and a crossed robe collar for head look development.

The head base ends at the neck. A face reviewed on a cut-off bust is misjudged,
and loose hair has nothing to rest on, so the look-development stage dresses the
bust in two plain layers shaped like the collars of the character's inner shirt
and robe. Nothing here is exported: the outfit stage replaces the shoulders and
collars with the real garments on the real body. ``fields``, which composes the
fields of the head the hair rests on, here over the stand-in torso, does not go
with them: it moves to what then dresses the body.
"""
import math
from dataclasses import dataclass

import numpy as np

from . import groom
from . import scene as stage
from .ease import smoothstep
from .shading import Graph, float_attribute

SIDE = math.radians(58.0)


def _point(axis_y, bearing, radius, height):
    return np.stack([radius * np.sin(bearing), axis_y - radius * np.cos(bearing), height], axis=-1)


class Torso:
    """Shoulders, chest and back below the neck, as a radius around the body axis. Life size times ``scale``."""

    def __init__(self, axis_y, jaw, scale):
        self.axis_y, self.jaw, self.scale = axis_y, jaw, scale
        self.floor = jaw - 0.26 * scale

    def radius(self, bearing, height):
        side = np.sin(bearing) ** 2
        ahead = np.where(np.cos(bearing) > 0.0, 1.0 - side, 0.0)
        behind = 1.0 - side - ahead
        # Where the neck ends: lowest at the notch between the collarbones, highest over the shoulders.
        start = self.jaw - (0.044 * side + 0.090 * ahead + 0.052 * behind) * self.scale
        neck = 1.0 / np.sqrt((np.sin(bearing) / 0.052) ** 2 + (np.cos(bearing) / 0.036) ** 2)
        depth = np.where(np.cos(bearing) > 0.0, 0.118, 0.106)
        reach = (np.abs(np.sin(bearing) / 0.205) ** 2.4 + np.abs(np.cos(bearing) / depth) ** 2.4) ** (-1.0 / 2.4)
        # The shoulders slope away quickly and then fall; the chest and the back lean out slowly.
        run = (0.070 * side + 0.105 * ahead + 0.085 * behind) * self.scale
        soft = 0.008 * self.scale
        drop = soft * np.logaddexp(0.0, (start - height) / soft)
        return (neck + (reach - neck) * (1.0 - np.exp(-drop / run))) * self.scale


@dataclass(frozen=True)
class Layer:
    """One garment. Edge heights are metres below the chin at life size; the wearer's left panel lies on top."""
    name: str
    back: float
    side: float
    apex: float
    apex_bearing: float     # degrees towards the wearer's left
    offset: float           # how far the cloth stands off the body
    band: float             # width of the collar band
    fold: float             # depth of the drape folds
    color: tuple
    trim: tuple


SHIRT = Layer("Shirt", back=0.030, side=0.038, apex=0.096, apex_bearing=-3.0, offset=0.0030, band=0.016, fold=0.0,
              color=(0.640, 0.725, 0.790), trim=(0.400, 0.520, 0.620))
ROBE = Layer("Robe", back=0.038, side=0.050, apex=0.150, apex_bearing=-5.0, offset=0.0075, band=0.028, fold=0.0040,
             color=(0.800, 0.800, 0.785), trim=(0.150, 0.255, 0.300))
# How far the outermost cloth stands off the body, for hair that rests on it.
CLOTH = ROBE.offset + ROBE.fold + 0.0035


@dataclass(frozen=True, eq=False)
class Fields:
    """The fields of one posed head (``groom.HeadField``): as it is measured, with the stand-in torso under its neck,
    which the garments are made on, and with the torso in their cloth, which the hair rests on."""
    head: groom.HeadField
    body: groom.HeadField
    cloth: groom.HeadField


def fields(model, points, scale, ears, eyes):
    """The fields of the head whose vertices ``points`` holds, ``scale`` times life size: ``ears`` is the ear region's
    weight at every vertex, and ``eyes`` the eyes posed with ``points``, a ``globe.Eye`` for each side.

    The look-development stage dresses the bust and grows the hair on what this returns, and the tests of the groom
    measure it, so that they measure the head the stage builds.
    """
    head = groom.HeadField(model, points, scale, ears, eyes)
    torso = Torso(head.axis_y, head.jaw, scale)
    return Fields(head=head, body=head.dressed(torso, 0.0), cloth=head.dressed(torso, CLOTH * scale))


def _edge_height(layer, relative, jaw, scale):
    """Height of the garment's upper edge at bearings measured from its apex: a V rising to the nape."""
    apex = math.radians(layer.apex_bearing)
    away = np.abs(relative)
    span = np.where(relative >= 0.0, SIDE - apex, SIDE + apex)
    front = layer.apex + (layer.side - layer.apex) * np.clip(away / span, 0.0, 1.0) ** 0.9
    behind = layer.side + (layer.back - layer.side) * smoothstep((away - span) / (math.pi - span), 0.0, 1.0)
    return jaw - np.where(away < span, front, behind) * scale


def cloth_material(layer, scale):
    """Matt woven cloth with darker piping along the collar's edge."""
    g = Graph(layer.name)
    piping = g.smoothstep(g.attribute("edge"), 0.0046 * scale, 0.0036 * scale)
    color = g.mix(piping, (*layer.color, 1.0), (*layer.trim, 1.0))
    weave = g.noise(g.object_coordinates(), scale=2600.0 / scale, detail=2.0)
    shader = g.principled(Base_Color=color, Roughness=0.82, Sheen_Weight=0.5, Sheen_Roughness=0.45,
                          Normal=g.bump(weave, 0.08, 0.0002 * scale))
    return g.surface(shader.outputs[0])


def build(field, destination, layers=(SHIRT, ROBE), columns=288, rows=56):
    """Create one mesh per layer on ``field``'s dressed body outline. Returns ``{name: (object, None)}``."""
    scale, result = field.scale, {}
    floor = field.heights[0]
    for layer in layers:
        relative = np.linspace(-math.pi, math.pi, columns, endpoint=False)
        bearing = np.arctan2(np.sin(relative + math.radians(layer.apex_bearing)), np.cos(relative + math.radians(layer.apex_bearing)))
        top = _edge_height(layer, relative, field.jaw, scale)
        fraction = np.linspace(0.0, 1.0, rows) ** 1.6
        height = top[None, :] - fraction[:, None] * (top - floor)[None, :]
        around = np.broadcast_to(bearing[None, :], height.shape)
        radius = field.body(around, height) + layer.offset * scale
        surface = _point(field.axis_y, around, radius, height)
        # Distance from the upper edge, measured across the edge rather than straight down the column.
        along = np.roll(surface[0], -1, axis=0) - np.roll(surface[0], 1, axis=0)
        along /= np.linalg.norm(along, axis=1, keepdims=True)
        down = surface[1] - surface[0]
        down /= np.linalg.norm(down, axis=1, keepdims=True)
        across = np.sqrt(np.clip(1.0 - (along * down).sum(axis=1) ** 2, 0.0, 1.0))
        travelled = np.concatenate([np.zeros((1, columns)), np.cumsum(np.linalg.norm(np.diff(surface, axis=0), axis=2), axis=0)])
        edge = travelled * across[None, :]
        # The band is a folded strip that stands a little proud; its rim turns in towards the skin.
        radius = radius + 0.0020 * scale * (1.0 - smoothstep(edge, (layer.band - 0.002) * scale, layer.band * scale))
        radius = radius - 0.0030 * scale * (1.0 - np.clip(edge / (0.003 * scale), 0.0, 1.0)) ** 2
        folds = 0.5 * np.sin(7.0 * around + 1.3) + 0.3 * np.sin(13.0 * around + 0.4) + 0.2 * np.sin(23.0 * around + 2.1)
        radius = radius + layer.fold * scale * smoothstep(edge, 0.030 * scale, 0.120 * scale) * folds
        points = _point(field.axis_y, around, radius, height).reshape(-1, 3)
        index = np.arange(rows * columns).reshape(rows, columns)
        here, across_next = index[:-1], np.roll(index, -1, axis=1)[:-1]
        below, below_next = index[1:], np.roll(index, -1, axis=1)[1:]
        quads = np.stack([here, below, below_next, across_next], axis=-1).reshape(-1, 4)
        obj = stage.mesh_object(layer.name, points, quads.reshape(-1), np.arange(0, quads.size, 4), destination)
        float_attribute(obj.data, "edge", edge.reshape(-1).astype(np.float32))
        stage.assign(obj, cloth_material(layer, scale))
        modifier = obj.modifiers.new("Smooth", "SUBSURF")
        modifier.levels, modifier.render_levels = 1, 1
        result[layer.name] = (obj, None)
    return result
