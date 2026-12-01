"""Build or render the editable Cangbo mountain scene."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
SHARED = ROOT.parent / "mountain-sect-and-cliff-2026-11-12"
NORTH = ROOT.parent / "yueying-and-north-gate-2026-11-16"
sys.path[:0] = [str(ROOT), str(SHARED), str(NORTH)]
sys.dont_write_bytecode = True

from build_landmarks import main


if __name__ == "__main__":
    main({"cangbo": "Cangyun_Cangbo.blend"}, ROOT)
