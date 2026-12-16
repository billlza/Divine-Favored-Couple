"""Facial morph domains, in Blender names. USD converts spaces to underscores."""

FACE = "Qingran complexion"
LASHES = ("Live lashes upper", "Live lashes lower")
BROW_BASES = ("Brush brow R", "Brush brow L")
BROW_HAIRS = "Sable eyebrows"
BROWS = (*BROW_BASES, BROW_HAIRS)

# The blink is an animated track. Pain and speech are layered onto it by
# the story player. Both chapters share the same point and normal domains.
CHANNELS = {
    FACE: ("Blink", "LidArc", "Pain", "Speak", "Composed", "Embouchure"),
    **{mesh: ("Blink", "LidArc") for mesh in LASHES},
    **{mesh: ("Pain",) for mesh in BROWS},
    "Teeth": ("Speak",),
    "GumsTongue": ("Speak",),
}
