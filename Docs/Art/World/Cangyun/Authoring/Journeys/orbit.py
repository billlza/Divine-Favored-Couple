"""Atlas composition and lamp selection. Blender coordinates are in metres, Z up."""

from dataclasses import dataclass

import numpy as np

from book import BASIS, SITES
from journey_layers import FACADES, layer_file


@dataclass(frozen=True)
class Orbit:
    eye: tuple[float, float, float]
    aim: tuple[float, float, float]
    lens: float


# A still may look past a railing, a tree, or a guardian. For interactive
# views, choose an unobstructed arc around a nearer landmark. Keep the source
# camera in the .blend so that a change in framing need not alter the mesh.
ORBIT_VIEWS = {
    "array_edge": Orbit((-0.531, -3.77, 21.83), (4.317, -1.414, 19.79), 57),
    # Look past the western crossing with one chain in the foreground.
    "dragon_lake": Orbit((8, -25, 17.4), (24, 2, 12), 71),
    "yaochi_elixir": Orbit((0.321, 7.773, 15.373), (3.807, 10.637, 14.617), 65),
    "council": Orbit((0.161, 2.812, 10.316), (4.421, 11.368, 9.826), 64),
    "abyss": Orbit((0.21, -27.0, 6.2865), (0.0, 10.0, 7.14), 62),
    "century_avenue": Orbit((-1.0294, -10.47, 6.053), (0.0576, 7.5069, 7.1006), 71),
    "inverted_pool": Orbit((4.17, 3.17, 7.71), (4.97, 11.31, 7.61), 49),
    "clear_pool": Orbit((-0.59, 12.5558, 3.72), (0.07, 22.35, 2.31), 66),
    "cloud_kiosk": Orbit((-1.15, 2.1782, 9.46), (0.85, 21.0, 10.73), 67),
    "coliseum": Orbit((-2.15, 0.2864, 4.4686), (5.2102, 11.5821, 3.8347), 78),
    "dead_site": Orbit((0.03, -36.5927, 4.219), (0, -20.117, 5.642), 72),
    "execution_dais": Orbit((-1.35, 10.46, 12.3535), (0.2, 44.73, 18.31), 77),
    "farewell": Orbit((1.0168, 1.2282, 5.792), (0.1322, -12.725, 6.5037), 67),
    "gale": Orbit((-1.8868, -7.8, 11.4324), (2.68, 10.5, 5.971), 97),
    "heaven_gate": Orbit((-3.83, -29.0, 11.723), (0.8854, 4.93, 20.8032), 69),
    "hunter_house": Orbit((-0.92, 9.36, 2.41), (1.5943, 15.1368, 2.1142), 71),
    "kunlun_peak": Orbit((-1.21, 6.0545, 16.5665), (4.5059, 46.1315, 23.0336), 66),
    "linchuan": Orbit((2.687, -3.731, 9.414), (-3.971, 5.741, 8.631), 69),
    "lingxi": Orbit((-0.3127, -14.15, 9.8721), (-1.013, -3.3733, 9.2747), 69),
    "night_camp": Orbit((-0.21, -13.5271, 6.11), (0.2946, 8.6815, 4.0481), 71),
    "peach_isle": Orbit((-0.4573, 11.57, 6.05), (-0.0594, 21.8108, 5.7977), 71),
    "pingxi_flight": Orbit((-9.86, -41.71, 19.91), (0.37, -24.1, 14.67), 62),
    "sea_palace": Orbit((-0.2, -16.2, 5.93), (1.714, 5.724, 8.6879), 66),
    "soul_room": Orbit((-0.0595, 9.48, 5.81), (1.19, 16.2, 4.27), 69),
    "sword_tomb": Orbit((-0.27, 18.23, 7.717), (4.317, 24.61, 7.216), 63),
    "thunder_prison": Orbit((-3.423, -19.16, 5.017), (-2.644, -2.81, 4.04), 72),
    "tianquan": Orbit((0.565, -22.6, 5.87), (0.04, -8.591, 4.173), 64),
    "tiger_spire": Orbit((0.0295, 4.41, 7.7423), (0.23, 18.14, 8.43), 78),
    "tiger_sword": Orbit((-0.71, -9.42, 4.91), (0.9, 12.73, 5.06), 69),
    "undercourt": Orbit((-0.32, -7.53, 7.1), (-0.0416, 11.7318, 12.5027), 79),
    "vault": Orbit((0.23, -5.03, 4.3585), (0.0995, 9.5947, 4.2554), 70),
    "wedding": Orbit((1.31, -7.0, 8.99), (0.1703, 12.14, 4.8749), 72),
    "zhenwu": Orbit((-0.21, 0.221, 7.41), (0.14, 13.16, 6.15), 72),
}


def atlas_shot(name, illumination, tiles):
    site = SITES[name]
    view = ORBIT_VIEWS.get(name, Orbit(site.eye, site.aim, site.lens))
    eye = BASIS @ np.asarray(view.eye)

    def importance(lamp):
        return lamp[3] / (6.0 + np.linalg.norm(eye - lamp[:3]))

    scheme = site.light
    peak = max(scheme.key)
    positions = illumination["lamps"]
    colours = illumination.get("lampColors", [scheme.lamps] * len(positions))
    ranked = sorted(
        zip(positions, colours, strict=True),
        key=lambda pair: importance(pair[0]),
        reverse=True,
    )
    lamps = [
        dict(position=list(p[:3]), color=list(tint), power=p[3] * 32)
        for p, tint in ranked[:6]
    ]
    shot = dict(
        eye=eye.tolist(),
        aim=(BASIS @ np.asarray(view.aim)).tolist(),
        lens=view.lens,
        far=1900,
        fog=0.94 / scheme.extinction,
        sun=illumination["sun"],
        sunColor=[v / peak for v in scheme.key],
        sunPower=peak * 1.43,
        lamps=lamps,
        horizon=list(scheme.air),
        sky=name + ".sky.png",
        tiles=sorted(tiles),
    )
    if name in FACADES:
        shot["geometryLayer"] = layer_file(name)
    return shot
