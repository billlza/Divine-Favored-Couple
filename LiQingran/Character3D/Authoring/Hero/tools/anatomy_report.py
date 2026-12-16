"""Where the faces of styles sit in the population the anatomy priors describe, as a table for a gate's review: the
fifth gate's pack.sh writes the table of H and G to ``anatomy.txt``, beside the measurements.

    python3.13 -I -B -W error LiQingran/Character3D/Authoring/Hero/tools/anatomy_report.py NAME [NAME ...]

with Blender's own Python, as the gate scripts run the tree's tools. Each NAME is a style under ``params/styles``. For
every measurement that ``params/anatomy_priors.json`` gives a mean and a standard deviation for, the table gives its
value on each face as ``Subject.shape`` makes it by default, in its neutral expression with the lids following a level
gaze and laid over the eyes, and its score: how many standard deviations from the mean it lies. A score beyond the limit
the priors set for one measurement is marked with ``*``. The last rows give the root-mean-square of each face's scores
and the priors' two limits. Pure numpy; reads the packed head base, the anchors and the parameter files.
"""
import atexit
import os
import sys
import tempfile
from pathlib import Path

# Bytecode is neither written nor read, as in the stage scripts, however the tool is run: Blender's Python with -I
# alone would write the library's into lib/__pycache__, which stops every later render (tools/gate.sh), and with -B
# alone it would still load what an earlier run left there (journal, 2026-11-22). Under a cache prefix Python looks
# for bytecode only there; this one stays empty and is removed at exit.
sys.dont_write_bytecode = True
sys.pycache_prefix = tempfile.mkdtemp(prefix="hero-no-bytecode-")
atexit.register(os.rmdir, sys.pycache_prefix)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib import priors, subject  # noqa: E402
from lib.paths import PARAMS, require  # noqa: E402

TOTAL = "root-mean-square score"


def table(names):
    """The lines of the table for the styles ``names``, one pair of columns for each in that order."""
    require(len(names) > 0 and len(set(names)) == len(names), f"Name at least one style, and each once: {list(names)}")
    for name in names:
        require((PARAMS / "styles" / f"{name}.json").is_file(), f"There is no style {name} under params/styles")
    limits = priors.load()
    base = subject.Base.load()
    measured, verdicts = {}, {}
    for name in names:
        measured[name] = base.gauge.measure(subject.Subject.styled(base, PARAMS / "styles" / f"{name}.json").shape())
        verdicts[name] = limits.verdict(measured[name])
    lines = [f"{'measure':<28}{'mean':>9}{'sd':>8}" + "".join(f"{name.upper():>12}{'score':>8}" for name in names)]
    for measure, prior in limits.measurements.items():
        line = f"{measure:<28}{prior.mean:>9.2f}{prior.sd:>8.2f}"
        for name in names:
            scores, beyond, _ = verdicts[name]
            line += f"{measured[name][measure]:>12.2f}{scores[measure]:>+7.2f}{'*' if measure in beyond else ' '}"
        lines.append(line.rstrip())
    lines.append((f"{TOTAL:<45}" + "".join(f"{'':>12}{verdicts[name][2]:>7.2f} " for name in names)).rstrip())
    lines.append(f"limits: {limits.item_limit:g} for one score (* beyond it), {limits.total_limit:g} for the root-mean-square")
    return lines


def main(argv):
    print("\n".join(table(argv)))


if __name__ == "__main__":
    main(sys.argv[1:])
