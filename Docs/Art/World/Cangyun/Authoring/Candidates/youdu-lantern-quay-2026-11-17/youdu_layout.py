"""Metre-scale layout shared by the quay, street buildings and review checks."""

from dataclasses import dataclass
import math

import bpy
import numpy as np

from landscape import smooth


WATER_LEVEL = 0.0
QUAY_LEVEL = .95
RIVER_START, RIVER_END = -26.0, 173.0
BRIDGE_Y = 59.8
BOAT_CENTER = (-5.04, 18.05, WATER_LEVEL)
BOAT_YAW = -math.pi / 2 - .271


def east_bank(y):
    return -.06 - 1.68 * smooth(15, 40, y) + 4.21 * smooth(38, 67, y) - 1.08 * smooth(82, 132, y)


def west_bank(y):
    narrows = smooth(31, 55, y) * (1 - smooth(66, 93, y))
    return east_bank(y) - (12.7 + .93 * np.sin((np.asarray(y) + 8) * .023) - 1.48 * narrows)


def street_width(y):
    return 6.79 + .53 * np.sin((np.asarray(y) + 6) * .037)


@dataclass(frozen=True)
class Lot:
    name: str
    y: float
    span: float
    depth: float
    floors: int = 1
    gable: bool = False
    inset: float = 0


EAST_LOTS = (
    Lot("Riverside teahouse", 4.20, 10.7, 6.37, floors=2),
    Lot("Plastered dye shop", 14.40, 8.9, 5.9, gable=True, inset=.27),
    Lot("Cloth and paper shop", 23.6, 8.7, 5.15, inset=.22),
    Lot("House by the willow court", 32.8, 8.2, 5.88, floors=2, inset=.49),
    Lot("Lantern maker", 41.8, 7.8, 5.1, gable=True),
    Lot("Quay residence", 49.7, 7.5, 5.7, inset=.32),
    Lot("Bridge approach shop", 56.35, 5.29, 5.23, inset=.25),
    Lot("North of the bridge", 64.8, 8.7, 6.7, floors=2, gable=True, inset=1.12),
    Lot("Timber market hall", 75.6, 10.2, 6.0, inset=.54),
    Lot("Far east houses", 87.8, 12.9, 8.2, floors=2, inset=1.92),
    Lot("Outer east ward", 103.1, 15.3, 8.6, gable=True),
)
WEST_LOTS = (
    Lot("West bank pottery house", 14.6, 9.2, 6.3, floors=2),
    Lot("West bank steps watchhouse", 24.6, 9.2, 7.6, floors=2, gable=True),
    Lot("West bank lantern walk", 35.6, 10.27, 6.2, floors=2, inset=.51),
    Lot("West bank paper mill", 47.3, 11.1, 8.5, gable=True, inset=.45),
    Lot("West bridge terrace", 58.4, 9.8, 6.8, inset=1.05),
    Lot("West bank uphill house", 69.7, 9.4, 7.4, floors=2),
    Lot("Far west houses", 82.5, 13.5, 8.2, gable=True),
    Lot("Outer west ward", 98.1, 15.2, 8.3, floors=2, inset=1.23),
)
WEST_BACK_LOTS = (
    Lot("Dye works behind the west riverbank", 44.7, 12.4, 6.1, floors=2, gable=True, inset=8.4),
    Lot("West ward tiled second row", 58.6, 13.2, 6.7, floors=2, inset=8.6),
    Lot("Hillside lamps above the west ward", 77.3, 16.6, 6.9, floors=2, gable=True, inset=8.3),
    Lot("Roofs behind the west bridge", 93.1, 13.58, 6.3, floors=2, inset=9.1),
)


def place(parts, origin, yaw):
    """Keep a house or boat editable in its own local frame."""
    objects = tuple(obj for obj in parts.all_objects if obj.parent is None)
    assembly = bpy.data.objects.new(f"{parts.name} placement", None)
    parts.objects.link(assembly)
    assembly.empty_display_size = .46
    assembly.location = origin
    assembly.rotation_euler.z = yaw
    for obj in objects:
        obj.parent = assembly
    return assembly
