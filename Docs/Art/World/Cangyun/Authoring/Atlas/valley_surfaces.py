"""Surface scale for Wanqing's kilometre-wide terrain, local crags and close pine bark."""

import sys
from pathlib import Path
import bpy

SOIL = "Valley / soil, granite and moss"
ROCK = "Crags / weathered slate"
BARK = "Pine / fissured bark"
METRES = {SOIL: (3.8, 4.6, 4.0), ROCK: (14.0, 16.0, 19.0), BARK: (0.82, 0.98, 1.67)}


def bind_scans():
    shared = Path(__file__).resolve().parents[1] / "Candidates/mountain-sect-and-cliff-2026-11-12"
    sys.path.insert(0, str(shared))
    from surface_scans import BARK as bark_scan, CLIFF, EARTH, photograph_material

    specs = (
        (SOIL, EARTH, (0.46, 0.64, 0.40), 0.62, 0.058, "TerrainTint"),
        (ROCK, CLIFF, (0.45, 0.53, 0.57), 0.29, 0.26, "RockTint"),
        (BARK, bark_scan, (0.64, 0.68, 0.59), 0.56, 0.081, None),
    )
    for name, scan, gain, saturation, relief, attribute in specs:
        photograph_material(
            bpy.data.materials[name],
            scan,
            METRES[name],
            gain,
            saturation,
            relief,
            (0.58, 0.91),
            vertex_color=attribute,
        )
