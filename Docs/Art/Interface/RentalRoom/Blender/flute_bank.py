"""Overcast stream bank for the illustrated performance, built in real scene depth."""

import math
import sys
from pathlib import Path
import random
import numpy as np
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workshop import RES, start, material, empty, camera, save_set

MUSICIAN_MARK = (0.04, 0.24, 0.021)
CAMERA_EYE = (-0.90, -2.03, 1.39)


def overcast_light():
    y, x = np.mgrid[:256, :512]
    az = (x + 0.5) / 512 * 2 * math.pi
    el = (y + 0.5) / 256 * math.pi - math.pi / 2
    horizon = np.exp(-((el / 0.24) ** 2))
    sky = np.clip(0.52 + 0.44 * np.sin(el) + 0.16 * horizon, 0, 1)
    key = np.exp(-((np.angle(np.exp(1j * (az - 0.79))) / 0.67) ** 2 + ((el - 0.61) / 0.47) ** 2))
    rgba = np.ones((256, 512, 4), dtype="f")
    rgba[:, :, :3] = np.clip(
        sky[:, :, None] * [0.885, 0.925, 0.977] + key[:, :, None] * [0.34, 0.28, 0.18], 0, 1
    )
    im = bpy.data.images.new("Flute overcast", 512, 256, alpha=False)
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw = str(RES / "RainStage/FluteSky.png")
    im.file_format = "PNG"
    im.save()


def build():
    from bank_flora import foothill_groves, rushes, willows
    from bank_surfaces import assign_scan
    from riverbank import Riverbank, shingle, stranded_willow

    start()
    palette = {
        "Damp silt": ((0.135, 0.109, 0.082), 0.88),
        "Silt green water": ((0.098, 0.195, 0.183), 0.19),
        "Riverstone 0": ((0.164, 0.165, 0.150), 0.53),
        "Riverstone 1": ((0.247, 0.232, 0.195), 0.61),
        "Riverstone 2": ((0.099, 0.119, 0.113), 0.48),
        "Riverstone 3": ((0.277, 0.271, 0.243), 0.62),
        "Willow bark": ((0.105, 0.085, 0.060), 0.79),
        "Willow leaf shadow": ((0.035, 0.074, 0.047), 0.76),
        "Willow leaf green": ((0.074, 0.133, 0.072), 0.69),
        "Willow leaf silver": ((0.139, 0.186, 0.112), 0.68),
        "Sedge shadow": ((0.063, 0.091, 0.048), 0.85),
        "Sedge green": ((0.154, 0.185, 0.096), 0.77),
        "Spent sedge": ((0.284, 0.239, 0.147), 0.83),
        "Pine bark": ((0.075, 0.070, 0.052), 0.88),
        "Pine needles 0": ((0.050, 0.089, 0.065), 0.88),
        "Pine needles 1": ((0.064, 0.110, 0.078), 0.84),
        "Pine needles 2": ((0.085, 0.132, 0.096), 0.84),
        "Ridge 0": ((0.115, 0.166, 0.139), 0.93),
        "Ridge 1": ((0.185, 0.239, 0.218), 0.96),
        "Ridge 2": ((0.289, 0.337, 0.323), 0.95),
    }
    for name, (color, roughness) in palette.items():
        material(name, color, roughness)
    assign_scan(["Damp silt"], "brown_mud_leaves_01", 1.35, 0.017)
    assign_scan([f"Riverstone {i}" for i in range(4)], "rock_01", 0.74, 0.012)
    assign_scan(["Willow bark"], "chinese_cedar_bark", 0.93, 0.018)
    bank = Riverbank(MUSICIAN_MARK)
    bank.earth()
    bank.cutbanks()
    exposed = shingle(bank, random.Random(9863))
    bank.water(exposed)
    stranded_willow(bank)
    bank.ridges()
    willows(bank)
    foothill_groves(bank, random.Random(7411))
    rushes(bank, random.Random(520))
    empty("ActorMark", MUSICIAN_MARK)
    # The optical reflection starts below the deepest wave trough.
    mirror = empty("WaterReflectionDatum", bank.point(0, 2.65, bank.water_z - 0.027))
    mirror.rotation_euler.z = math.atan2(bank.across[1], bank.across[0])
    view = camera("Flute", CAMERA_EYE, (0.09, 0.10, 1.20), 42)
    overcast_light()
    save_set("FluteBank", view)


if __name__ == "__main__":
    build()
