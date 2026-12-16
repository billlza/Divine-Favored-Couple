"""Metre-scale street frontage and the shared walk-corridor alignment."""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[6]
ROUTE_PATH = PROJECT / "Sources/GameKernel/Config/cangyun_walk_pingxi.json"
ROUTE = json.loads(ROUTE_PATH.read_text())
STATIONS = np.array([[row[key] for key in ("distance", "left", "right", "height")] for row in ROUTE["stations"]])
SIZE = (1672, 941)
CAMERA = (-.12, -4.07, 1.64)
VIEWS = {"Pingxi_woodland_road": (CAMERA, (-1.20, 23, 1.64), 38, SIZE)}
# Direction towards the sun in Blender coordinates. WalkDaylight.sun uses (X, Z, -Y).
MORNING_SUN = (-.83, -.54, .46)
WOODLAND = "Woodland backdrop around the village"

# Ground reservations shared by the cloth fittings and the undergrowth scatter.
# Blender X, distance down the lane, counterclockwise turn about Z.
RESIDENT_SITES = {
    "mender": (-1.201, 10.112, 1.048),
    "porter": (3.53, 9.164, -1.108),
    "dyer": (4.24, 16.056, -.936),
}


def road(distance):
    """Interpolate the two sides and the support height in the asset's +Y axis."""
    return tuple(np.interp(distance, STATIONS[:, 0], bounds) for bounds in STATIONS.T[1:])


@dataclass(frozen=True)
class House:
    name: str
    x: float
    y: float
    yaw: float
    width: float
    depth: float
    wall: float
    ridge: float
    earth: bool = False


HOUSES = (
    House("Whitewashed field cottage", -1.69, 9.55, math.pi / 2, 6.68, 6.13, 2.67, 1.39),
    House("Rammed-earth house at the street mouth", 7.18, 9.55, .028, 6.13, 5.55, 2.32, 1.10, True),
    House("Wattle workshop", -1.02, 17.06, math.pi / 2 + .035, 5.53, 4.98, 2.44, 1.10, True),
    House("Field store", 5.29, 19.78, -math.pi / 2 - .04, 6.14, 5.17, 2.52, 1.28, True),
    House("Lane farmhouse", -.58, 23.47, math.pi / 2 - .05, 5.37, 5.22, 2.69, 1.28),
    House("Deep lane cottage", 5.97, 28.10, -math.pi / 2 + .03, 5.49, 4.98, 2.40, 1.37),
    House("Plastered grain shed", .02, 31.31, math.pi / 2 + .04, 4.55, 4.87, 2.43, 1.18, True),
    House("Grain house at the bend", 8.8, 39.9, -1.27, 7.6, 5.7, 2.9, 1.7),
    House("Inner street corner", 5.3, 52.6, -.35, 6.0, 4.8, 2.8, 1.65, True),
    House("Lower croft above the lane", -7.3, 57.1, .44, 8.1, 6.0, 2.5, 1.85),
    House("Far roof behind the bend", 9.5, 62.4, .36, 7.5, 4.9, 3.4, 1.42),
    House("Distant clustered roof", -1.04, 48.17, .16, 6.54, 5.27, 2.61, 1.42),
)

OLD_TREES = ((-3.10, 1.90, .53, 6.45, 412), (3.38, 1.40, .51, 6.70, 521))
