"""Art direction for the chapter walks, in metres. Blender is Z-up."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[5]
ASSETS = PROJECT / "Sources/DivineFavoredCoupleApp/Resources"
ATLAS = ASSETS / "CangyunAtlas"
WALK = ASSETS / "CangyunWalk"
CONFIG = PROJECT / "Sources/GameKernel/Config"
MODELS = HERE / "Models"

BASIS = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), dtype="f")
AMBER = (1.0, 0.437, 0.121)
BLUE = (0.162, 0.617, 1.0)


@dataclass(frozen=True)
class Atmosphere:
    sky: tuple
    key: tuple
    fill: tuple
    air: tuple
    extinction: float
    lamps: tuple = AMBER


DAWN = Atmosphere((1.0, 0.99, 0.925), (2.64, 2.12, 1.46), (0.77, 0.79, 0.85), (0.49, 0.56, 0.61), 0.0083)
MOON = Atmosphere((0.45, 0.54, 0.69), (0.51, 0.78, 1.14), (0.32, 0.42, 0.63), (0.129, 0.181, 0.283), 0.011)
HOUR = Atmosphere((0.26, 0.29, 0.51), (0.281, 0.392, 0.59), (0.287, 0.345, 0.518), (0.071, 0.113, 0.191), 0.0091)
FOG = Atmosphere((0.76, 0.81, 0.875), (1.43, 1.64, 1.78), (0.59, 0.69, 0.746), (0.265, 0.341, 0.418), 0.0038, BLUE)
GLACIER = Atmosphere((1.1, 1.12, 1.2), (2.69, 2.42, 2.27), (0.68, 0.87, 0.98), (0.47, 0.562, 0.63), 0.0061)
SILVER = Atmosphere((0.762, 0.91, 1.19), (1.93, 2.3, 3.09), (0.59, 0.71, 0.804), (0.34, 0.419, 0.578), 0.0068, BLUE)
SULPHUR = Atmosphere(
    (0.233, 0.117, 0.235),
    (1.37, 0.68, 0.454),
    (0.54, 0.37, 0.496),
    (0.217, 0.056, 0.108),
    0.012,
    (1.0, 0.111, 0.094),
)
VERDANT = Atmosphere((0.926, 0.96, 0.973), (2.14, 2.42, 2.16), (0.63, 0.82, 0.83), (0.245, 0.403, 0.356), 0.009)
SPRING = Atmosphere((1.28, 1.04, 1.12), (2.89, 2.24, 1.86), (0.95, 0.856, 0.821), (0.594, 0.514, 0.566), 0.0081)


@dataclass(frozen=True)
class Site:
    light: Atmosphere
    focus: tuple
    span: tuple
    # A new district builds its own atlas mesh. Other entries keep their
    # existing atlas panorama and contribute extra pieces to its walking path.
    sky_from: str = ""
    eye: tuple = ()
    aim: tuple = ()
    lens: float = 60.0

    def source(self, key):
        return self.sky_from or key


SITES = {
    "wanqing": Site(DAWN, (0, -13, 1.8), (39, 36, 248)),
    "qingyun": Site(DAWN, (0, -10, 9), (55, 43, 223)),
    "jiange": Site(DAWN, (-1, 0, 3), (79, 52, 322)),
    "yueying": Site(MOON, (0, -1, 3), (41, 41, 183)),
    "cangbo": Site(FOG, (0, -7, 3), (52, 39, 230)),
    "youdu": Site(HOUR, (2, 42, 2), (73, 66, 226)),
    "north_gate": Site(GLACIER, (0, -13, 5), (63, 49, 249)),
    "wetland": Site(HOUR, (0, -14, 3), (58, 46, 200), "youdu", (-4, -25, 4.6), (0, -5, 4.7), 78),
    "zhongzhou": Site(SILVER, (0, 0, 5), (78, 58, 310), "qingyun", (0, -11, 9.5), (-1, 13, 10.2), 72),
    "ruins": Site(VERDANT, (0, 5, 2), (79, 55, 262), "wanqing", (0, -10, 7.97), (4, 3, 4.15), 66),
    "wilds": Site(VERDANT, (0, -6, 3), (64, 45, 254), "wanqing", (2, -17, 6.85), (-0.54, -3, 6.6), 69),
    "wedding": Site(SPRING, (0, 0, 4), (63, 44, 219), "qingyun", (1.31, -7, 8.27), (0, 15, 4.26), 72),
    "canglan": Site(
        Atmosphere((0.93, 0.83, 0.729), (2.67, 1.713, 0.976), (0.492, 0.42, 0.394), (0.287, 0.219, 0.176), 0.01),
        (0, -1, 3),
        (43, 38, 147),
        "qingyun",
        (0, -4, 4.64),
        (3.7, 8, 3.64),
        64,
    ),
    "fire_bridge": Site(SULPHUR, (0, 0, 1), (72, 48, 284), "cangbo", (-2.0, -12, 5.0), (3.0, 12.0, 1.6), 67),
    "tower_city": Site(MOON, (0, 0, 4), (81, 61, 264), "youdu", (0, -17, 6.7), (-1.0, 14.0, 10.0), 72),
    "sea_palace": Site(SILVER, (0, 0, 4), (59, 47, 205), "yueying", (-5, -21, 4.2), (2, 9, 9.1), 66),
    "abyss": Site(SULPHUR, (0, 0, 2), (66, 47, 206), "cangbo", (-1, -27, 5.02), (0, 10, 7.14), 62),
    "daluo": Site(SPRING, (0, 0, 6), (82, 63, 314), "qingyun", (-2, -10, 7.98), (0, 3, 9.47), 78),
}


def route_file(name):
    return CONFIG / ("cangyun_walk_" + name + ".json")


class PathProfile:
    """Both the mesh and the body follow linear station spans, even in a bend."""

    def __init__(self, name):
        self.name = name
        self.site = SITES[name]
        doc = json.loads(route_file(name).read_text())
        if doc["id"] != name or doc["version"] != 3:
            raise ValueError(f"Route mismatch for {name}")
        rows = np.array([[s[k] for k in ("distance", "left", "right", "height")] for s in doc["stations"]])
        self.d, self.left, self.right, self.z = rows.T
        self.flight = doc.get("flight")
        if not np.all(np.isfinite(rows)) or np.any(np.diff(self.d) <= 0):
            raise ValueError(name)

    def edge(self, y, side):
        return float(np.interp(y, self.d, self.left if side < 0 else self.right))

    def centre(self, y):
        return (self.edge(y, 1) + self.edge(y, -1)) * 0.5

    def elevation(self, y):
        return float(np.interp(y, self.d, self.z))

    def bands(self, start, end, spacing):
        interior = self.d[(self.d > start) & (self.d < end)]
        breaks = [start, *interior, end]
        for a, b in zip(breaks, breaks[1:]):
            stations = np.linspace(a, b, 1 + int(np.ceil((b - a) / spacing)))
            yield from zip(stations, stations[1:])
