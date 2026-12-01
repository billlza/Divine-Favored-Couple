"""Separate mountains at four depths beyond the visible precipice."""

from dataclasses import dataclass

import numpy as np

from cangbo_layout import point
from landscape import grid, noise, smooth, surface


@dataclass(frozen=True)
class Ridge:
    name: str
    depth: float
    base: float
    profile: tuple[tuple[float, float], ...]
    tint: tuple[float, float, float]
    seed: int


RIDGES = (
    Ridge("Inner side ridge of the V-shaped canyon", 410, -194,
          ((-140, 255), (230, 189), (335, 288), (441, 270), (580, 369), (663, 357),
           (740, 437), (793, 490), (818, 544), (861, 501), (917, 448), (980, 383),
           (1034, 343), (1097, 266), (1179, 187), (1245, 227), (1434, 191), (1875, 280)),
          (.093, .137, .154), 981),
    Ridge("Broken ascending cirques behind the floating stone", 643, -280,
          ((-175, 223), (436, 242), (535, 257), (622, 218), (705, 250), (764, 226), (809, 251),
           (863, 323), (906, 305), (952, 277), (1004, 274), (1043, 253), (1084, 246),
           (1126, 194), (1226, 211), (1442, 176), (1840, 228)),
          (.108, .153, .174), 431),
    Ridge("High mountain behind the bands of cloud", 916, -413,
          ((-175, 206), (529, 209), (616, 194), (705, 207), (777, 180), (838, 200), (882, 182),
           (893, 174), (911, 189), (929, 177), (950, 172), (995, 191), (1014, 203), (1071, 224),
           (1147, 243), (1319, 220), (1853, 200)), (.117, .166, .199), 957),
    Ridge("Far graphite peaks at the horizon", 1575, -612,
          ((-180, 197), (466, 168), (553, 159), (614, 153), (654, 140), (679, 133), (709, 144),
           (724, 139), (747, 151), (770, 147), (796, 168), (820, 177), (851, 189), (883, 183),
           (956, 204), (1007, 204), (1044, 194), (1085, 199), (1111, 193), (1175, 208), (1850, 194)),
          (.149, .193, .227), 717),
)


def backdrop(collection):
    for plan in RIDGES:
        labels, row_y = np.asarray(plan.profile).T
        px, descent = np.meshgrid(np.linspace(labels[0], labels[-1], 483), np.linspace(-1, 1, 130))
        lean = 53 * descent * np.sin(px * .015 + .59 * plan.seed)
        py = np.interp(px + lean, labels, row_y)
        sharp = .53 * noise(px, plan.seed, 16.8, plan.seed) + .47 * noise(px, plan.seed, 5.9, plan.seed + 1)
        crest = point(px, py + 8.3 * sharp, plan.depth)
        x, y, z = np.moveaxis(crest, -1, 0)
        y += plan.depth * (.18 * descent + .020 * noise(px, descent * 68, 45, plan.seed + 2))
        grade = np.interp(descent, (-1, -.78, -.56, -.32, -.16, 0, .27, .65, 1),
                          (0, .16, .33, .55, .77, 1, .77, .40, 0))
        drift = noise(px + descent * 46, descent * 260, 31.5, plan.seed + 3)
        ribs = (1 - smooth(.035, .42, abs(drift)))
        inner = noise(px - descent * 67, descent * 265, 12.7, plan.seed + 4)
        scree = noise(px + descent * 24, descent * 330, 6.9, plan.seed + 5)
        rock = .066 * drift - .101 * ribs + .047 * inner + .029 * scree
        relief = (z - plan.base) * grade * (1 + smooth(.031, .51, abs(descent)) * rock)
        material = surface(plan.name + " stone in blue haze", plan.tint, .91, texture=True)
        grid(plan.name, x, y, plan.base + relief, collection, material, "distant_range")
