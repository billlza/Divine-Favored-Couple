"""The heroine's skeleton (``lib/skeleton.py``), laid out on her as the figure's review builds her (plan, appendix B.5).

    PY -I -B LiQingran/Character3D/Authoring/Hero/tools/produce.py s70_rig

with Blender's own Python as PY. tools/produce.py runs the stage in Blender and puts its folder BUILD/s70_rig in place
whole (``lib/products.py``).

She is built as the figure's review builds her (``heroine.build``), from the products s13_hero_figure and s60_outfit,
without the hair's cards, which the skeleton is not laid on: her hair is grown, and laid over her garments as Blender
draws them, in Blender. The skeleton is laid out in plain numpy (``skeleton.laid_out``) on the body generator's skeleton
as s12_hero_body fits it (``skeleton.Generated``); her eyes' globes as the subject poses them (``Subject.posed``), which
must be where her eyes were built; her garments as s60_outfit holds them (``skeleton.worn``); every strand set the
groom grows, as laid over the garments, of which the loose back hair and its tail hang as one curtain and the side locks
beside her face below the jaw's height they are laid by (``groom.HeadField.jaw``), and the rest stay above it
(``skeleton.hair_of``); and what hangs from her (``skeleton.hung``): the pendant on the outfit's socket,
its bails where the pendant is made (``props.pendant_bails``), the earrings from her lobes (``jewellery.lobes``) and the
hairpin's drop from its hook (``jewellery.drop_hook``), their tassels as the ornaments are made (``jewellery.pieces``).
The stage prints what it measured on the line ``HERO_RIG`` and refuses a skeleton that fails its checks
(``skeleton.checks``), naming each.

``rig.npz`` holds the skeleton as ``skeleton.Skeleton.arrays`` lays it out, in the head's frame (metres, -y ahead, +z
up, +x her left).
"""
import atexit
import json
import os
import sys
import tempfile
from pathlib import Path

# Bytecode is neither written nor read, as in every stage (stages/s30_lookdev.py says why).
sys.dont_write_bytecode = True
sys.pycache_prefix = tempfile.mkdtemp(prefix="hero-no-bytecode-")
atexit.register(os.rmdir, sys.pycache_prefix)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib import halt  # noqa: E402

# Every warning stops the stage, and what it prints reaches its log a line at a time, as in the look development stage.
halt.on_warnings()
sys.stdout.reconfigure(line_buffering=True)

import numpy as np  # noqa: E402

from lib import figure, garments, heroine, jewellery, products, props, skeleton, subject  # noqa: E402
from lib import scene as stage  # noqa: E402
from lib.paths import PARAMS, require  # noqa: E402

STAGE = "s70_rig"
STYLE = PARAMS / "styles" / "h.json"        # the face chosen at the fifth gate, which the figure was made with
# How far an eye object, which Blender holds in single precision, may lie from its globe, in metres and in its line of
# sight's direction.
EYE_PLACE = 1e-6


def eyes_where_built(globes, built):
    """The eyes for the skeleton (``skeleton.Eye`` by side), from the subject's posed ``globes``, once each is found where
    the figure's eye object ``built[side]`` was made: its origin at the globe's centre, its local -Y along the line of
    sight (``eyes.build``)."""
    made = {}
    for side, globe in globes.items():
        obj = built[f"Eye_{side}"]
        matrix = np.array(obj.matrix_world, dtype=np.float64)
        axis = np.asarray(globe.axis, dtype=np.float64) / np.linalg.norm(globe.axis)
        place = float(np.linalg.norm(matrix[:3, 3] - globe.centre))
        sight = float(np.linalg.norm(-matrix[:3, 1] / np.linalg.norm(matrix[:3, 1]) - axis))
        require(place <= EYE_PLACE and sight <= EYE_PLACE,
                f"The {side} eye was built {place:.2e} m from its globe and {sight:.2e} off its line of sight")
        made[side] = skeleton.Eye(centre=np.asarray(globe.centre, dtype=np.float64), axis=axis, radius=float(globe.radius))
    return made


def main(arguments):
    making = products.Making(STAGE, arguments[arguments.index("--output") + 1])
    with np.load(products.load("s12_hero_body")["body.npz"], allow_pickle=False) as pack:
        generated = skeleton.Generated.of({name: pack[name] for name in ("bones", "parents", "rest", "tails", "floor")})
    made, vertices, offsets = figure.read(products.load("s13_hero_figure")["figure.npz"])
    with np.load(products.load("s60_outfit")["outfit.npz"], allow_pickle=False) as pack:
        outfit = garments.Outfit.of({name: pack[name] for name in pack.files})
    sitter = subject.Subject.styled(subject.Base.load(), STYLE)
    pendant = props.made()["Pendant"]
    stage.new_scene("Rig")
    her = heroine.build(made, vertices, offsets, sitter, outfit, pendant, stage.collection("Heroine"))
    # A warning that Blender dropped while she was built stops the stage here.
    halt.if_warned()
    _, globes = sitter.posed()
    eyes = eyes_where_built(globes, her.objects["figure"])
    hair = skeleton.hair_of({name: positions for name, (positions, _) in her.groomed.strands.items()}, her.fields.cloth.jaw)
    knot = her.groomed.knot
    lobes = jewellery.lobes(her.points, sitter.base.ears)
    ornaments = jewellery.pieces(knot, lobes, her.scale)
    hangings = skeleton.hung(outfit.socket, props.pendant_bails(), pendant.pieces["Pendant_Tassel"].shape.positions,
                             {side: (lobes[side], ornaments[f"Earring_{side}_Tassel"].shape.positions) for side, _ in skeleton.SIDES},
                             jewellery.drop_hook(knot, her.scale), ornaments["Hairpin_Tassel"].shape.positions)
    laid = skeleton.laid_out(generated, eyes, skeleton.worn(outfit), hair, hangings)
    refusals = skeleton.checks(laid, generated.floor)
    lengths, groups = np.linalg.norm(laid.tails - laid.heads, axis=1), np.array(laid.groups)
    numbers = {"bones": len(laid.names), "groups": {group: laid.groups.count(group) for group in skeleton.GROUPS},
               "shortest_mm": {group: round(1000.0 * float(lengths[groups == group].min()), 2) for group in skeleton.GROUPS},
               "sockets_mm": {name: [round(1000.0 * value, 1) for value in laid.heads[laid.index(name)]]
                              for name in laid.names if name.startswith("socket_")},
               "jaw_mm": round(1000.0 * float(her.fields.cloth.jaw), 2)}
    print("HERO_RIG", json.dumps({**numbers, "refusals": refusals}, allow_nan=False))
    require(not refusals, f"The skeleton is refused: {'; '.join(refusals)}")
    halt.if_warned()
    np.savez_compressed(making.path("rig.npz"), **laid.arrays())
    making.finish()


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
    halt.if_warned()
