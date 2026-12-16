"""Build or render the Pingxi woodland approach."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def configure_paths():
    """The build and reopen check use the same shared terrain and materials."""
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(ROOT), str(ROOT.parents[1]), str(ROOT.parents[6] / "Scripts"), *(str(ROOT.parent / name) for name in (
        "mountain-sect-and-cliff-2026-11-12", "youdu-lantern-quay-2026-11-17", "wanqing-valley-2026-11-12",
    ))]


if __name__ == "__main__":
    configure_paths()
    from build_landmarks import main

    main({"pingxi": "Cangyun_Pingxi.blend"}, ROOT)
