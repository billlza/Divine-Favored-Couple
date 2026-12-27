"""The failed readings on the travelling phoenix carriage, chapter 315."""

import bpy
from augury import retinue
from geometry import Model
from inspections import examine
from mathutils import Matrix, Vector
from movement import clip
from phoenix_exit import END, SCREEN, X, mistress_exit
from phoenix_hall import cabinet, fly
from phoenix_seat import chair
from replay_camera import dolly, moves
from silk_screen import hang

# The doorway looks diagonally down the open aisle. Keep the foot locks,
# seat and hanging folds together in a single rigid coordinate system.
BEARING = -0.64
BAY = (
    Matrix.Translation((4.34, 17.284, 0))
    @ Matrix.Rotation(BEARING, 4, "Z")
    @ Matrix.Translation((-X, -SCREEN, 0))
)


def facing(xyz):
    return BAY @ Vector(xyz)


def bay(p):
    scene = bpy.context.scene
    outside = set(scene.objects)
    cabinet()
    chair()
    hang()
    mistress_exit(p)
    roots = [o for o in scene.objects if o not in outside and not o.parent]
    holder = bpy.data.objects.new("Phoenix | angled dais", None)
    scene.collection.objects.link(holder)
    holder.matrix_world = BAY
    for obj in roots:
        obj.parent = holder


def lenses():
    def angle(t, eye, target, fov):
        return t, facing(eye), facing(target), fov

    examine("mirror", (2.173, 6.661, 18.19), (4.19, 5.611, 17.983), 51.387)
    examine("report", (3.671, 13.191, 18.061), (4.457, 11.553, 17.953), 32.376)
    examine(
        "curtain",
        facing((2.773, 14.117, 18.214)),
        facing((4.927, 16.011, 17.746)),
        35.714,
    )
    # Stay outside the curtain and use its opening as a frame.
    # The gaze follows the listeners before reaching the woman inside.
    dolly(
        "curtain",
        moves(
            (0, (1.874, 9.491, 18.207), (4.193, 5.563, 17.968), 28.339),
            (2.218, (2.864, 13.147, 18.117), (4.433, 11.57, 17.966), 25.114),
            (3.253, (3.232, 13.646, 18.066), (6.046, 12.213, 17.91), 34.611),
            angle(4.974, (4.423, 15.926, 17.821), (4.839, 19.37, 17.71), 20.053),
            angle(6.472, (4.284, 16.464, 17.791), (4.881, 19.371, 17.681), 16.113),
            angle(7.671, (4.57, 16.067, 17.771), (4.813, 19.111, 17.703), 24.114),
            angle(8.741, (4.263, 15.534, 18.103), (4.907, 19.013, 17.366), 34.731),
            angle(10.247, (4.126, 15.81, 18.157), (4.973, 17.864, 17.819), 26.241),
            angle(11.474, (3.927, 16.166, 17.968), (5.127, 17.541, 17.863), 27.456),
            angle(12.846, (4.191, 15.176, 18.017), (4.921, 17.172, 17.683), 36.693),
            angle(14.237, (4.056, 14.027, 18.124), (4.738, 16.137, 17.893), 26.441),
            angle(15.566, (4.327, 14.314, 18.053), (4.931, 15.713, 17.911), 25.411),
            angle(END, (2.317, 13.497, 18.428), (4.893, 15.548, 17.718), 38.114),
            turn=True,
        ),
    )


def phoenix_litter(p, rng):
    clip(END, (4.917, 16.83, 17.817), 28, still=END)
    fly(p, rng)
    bay(p)
    audience = Model("Outer hall | bronze and disciples")
    retinue(audience, rng)
    audience.build()
    lenses()
