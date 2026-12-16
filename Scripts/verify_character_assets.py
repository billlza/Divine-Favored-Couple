"""Check the shipped Li Qingran model, materials and story scenes with NumPy and OpenUSD.

The Blender verifier uses the same file checks before reopening the seven authoring scenes.
Run this script from a checkout, independent of prior Blender builds or cached source meshes.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTHOR = ROOT / "LiQingran/Character3D/Authoring/RuntimeCharacter"
WORKSHOP = ROOT / "Docs/Art/Interface/RentalRoom/Blender"
RESOURCES = ROOT / "Sources/DivineFavoredCoupleApp/Resources"


def main():
    sys.path[:0] = [str(AUTHOR), str(WORKSHOP)]
    from wanqing.packages import verify_runtime

    verify_runtime(RESOURCES / "LiQingran3D", WORKSHOP / "Qingran_Wanqing.blend", RESOURCES / "RainStage")


if __name__ == "__main__":
    main()
