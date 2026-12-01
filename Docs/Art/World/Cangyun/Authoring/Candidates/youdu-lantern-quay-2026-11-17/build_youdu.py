"""Build an editable scene or render its standalone review camera."""

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
SHARED = ROOT.parent / "mountain-sect-and-cliff-2026-11-12"
VEGETATION = ROOT.parent / "yueying-and-north-gate-2026-11-16"
sys.path[:0] = [str(ROOT), str(SHARED), str(VEGETATION)]
sys.dont_write_bytecode = True

from build_landmarks import main


if __name__ == "__main__":
    main({"youdu": "Cangyun_Youdu.blend"}, ROOT)
