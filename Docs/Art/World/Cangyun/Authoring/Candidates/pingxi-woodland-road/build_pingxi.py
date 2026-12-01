"""Build or render the Pingxi woodland approach."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parents[1]), *(str(ROOT.parent / name) for name in (
    "mountain-sect-and-cliff-2026-11-12", "youdu-lantern-quay-2026-11-17",
    "wanqing-valley-2026-11-12",
))]
sys.dont_write_bytecode = True

from build_landmarks import main


if __name__ == "__main__":
    main({"pingxi": "Cangyun_Pingxi.blend"}, ROOT)
