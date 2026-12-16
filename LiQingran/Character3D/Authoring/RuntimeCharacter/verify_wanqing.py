"""Check the saved Blender sources and the actual distributable files in a fresh Blender process.

Use --stage PATH for build_wanqing's output. Without it, inspect the installed project assets.
No file is saved, including the scene used to play both actions.
"""

import argparse
import sys
from pathlib import Path


def main(stage):
    import bpy

    if not bpy.app.background:
        raise RuntimeError("Verify in a new background Blender process")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_wanqing import HERO, ROOT, WORKSHOP

    sys.path[:0] = [str(HERO), str(WORKSHOP), str(ROOT / "Scripts")]
    from wanqing.reopen import verify

    verify(stage.resolve() if stage else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    main(args.stage)
