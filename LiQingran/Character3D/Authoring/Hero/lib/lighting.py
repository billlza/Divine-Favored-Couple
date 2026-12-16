"""The lights the review renders are lit by, as plain data: where each light stands, how strong and how large it is, and
its colour. The portrait light is for the head; the full-length light is the same light further out, for the whole of
her. ``lib/studio.py`` makes the lights in Blender."""
from dataclasses import dataclass, replace

from .paths import require

# The subject's side the key light can stand on, as the sign of X on that side.
KEY_SIDES = {"right": -1.0, "left": 1.0}
# How many times further from her face the full-length light stands than the portrait light, every light as many times
# larger and the square of it stronger. The portrait light falls off down her body: on the bare figure in a stand-in of
# the outfit, seen from the front (figure_front, 64 samples, AgX), the median of the black skirt falls from 42 of 255 at
# the hips to 19 at the hem, and that of the white sleeves from 191 at the shoulders to 94 at their ends. Twice as far
# out the hem is at 38; three times as far out the skirt holds 43 to 50 from the hips to the hem and the sleeves' ends
# 137, within 6 of five times as far out, with nothing clipped or crushed. Further out than about 3.6 times the fill
# would stand below her soles, where a floor would hide it (journal, 2026-12-03).
FULL_LENGTH_SCALE = 3.0


@dataclass(frozen=True)
class Light:
    """An area light in the shape of a disk, aimed at the head, whose light is not narrowed into a beam
    (``lib.scene.area_light`` makes it)."""
    name: str
    offset: tuple             # from the point the camera frames: towards the subject's left (+X), behind her (+Y), up (+Z); metres
    power: float              # watts
    size: float               # metres
    color: tuple
    glossy: bool = True       # whether reflections show it


def portrait(key_side):
    """A large warm key above the lens on the subject's ``key_side`` (a name in KEY_SIDES), a fill from below it on the
    other side, and two cool rims behind her that draw the hair, the stronger across from the key. Lit from her left,
    as both paintings are, the light is the light from her right mirrored."""
    require(key_side in KEY_SIDES, f"The key light stands on the subject's {' or '.join(KEY_SIDES)}, not {key_side!r}")
    sign = KEY_SIDES[key_side]

    def rim(across):
        """The rim at ``across``, named after the side of her it stands on."""
        return f"Rim{'Left' if across > 0.0 else 'Right'}"

    return (
        Light("Key", (0.32 * sign, -1.05, 0.52), 16.0, 0.95, (1.0, 0.93, 0.85)),
        # The fill lifts the shadows without a reflection of its own: in both paintings the key's is the only catchlight,
        # and the fill's would lie over the lower half of each iris as a grey veil.
        Light("Fill", (-0.22 * sign, -0.95, -0.42), 5.0, 1.1, (1.0, 0.96, 0.92), glossy=False),
        Light(rim(-sign), (-0.55 * sign, 1.00, 0.60), 9.0, 0.5, (0.93, 0.96, 1.0)),
        Light(rim(sign), (0.60 * sign, 0.95, 0.45), 6.0, 0.5, (0.93, 0.96, 1.0)),
    )


def full_length(key_side):
    """The portrait light from her ``key_side`` (``portrait``) moved out along each light's own bearing from her face to
    FULL_LENGTH_SCALE times its distance, each light as many times larger and the square of it stronger: seen from her
    face each looks as large as before and lights it as strongly, so the face is lit as the portrait light lights it,
    while the rest of her, down to her soles, is lit more nearly as strongly as her face."""
    scale = FULL_LENGTH_SCALE
    return tuple(replace(light, offset=tuple(scale * value for value in light.offset), power=light.power * scale * scale,
                         size=light.size * scale)
                 for light in portrait(key_side))
