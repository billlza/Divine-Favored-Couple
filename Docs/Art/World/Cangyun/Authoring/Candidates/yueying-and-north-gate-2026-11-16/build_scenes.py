"""Build and render the separate Yueying and far-north study scenes."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
SHARED = ROOT.parent / "mountain-sect-and-cliff-2026-11-12"
sys.path[:0] = [str(ROOT), str(SHARED)]
sys.dont_write_bytecode = True

from build_landmarks import main


if __name__ == "__main__":
    main({"yueying": "Cangyun_Yueying.blend", "north_gate": "Cangyun_North_Gate.blend"}, ROOT)
