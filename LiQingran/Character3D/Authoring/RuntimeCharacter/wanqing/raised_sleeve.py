"""Riverside outer sleeves. Cut one wide bag over each elbow in the playing pose.

A tube swept down the upper arm and back up to the wrist crosses itself inside
the acute bend. Instead, cut vertical sections through the axis of the folded arm.
Their angles increase monotonically up to the lip of the cuff. Only the turned-in
lining reverses direction. The under-sleeve and hands keep the musician's own fit.
"""

import numpy as np
from flute_costume import fabric, pose_to_world, rest_bind
from flute_performance import AXIS
from lib.paths import require

from . import breeze, folds, silk_motion, yoke
from .binding import positions
from .drapery import SLEEVE_COLUMNS as COLUMNS
from .geometry import unit
from .loom import smooth

ROWS = 65
INSET_COLUMNS = 72
INSET_ROWS = 49
PIVOT_Y = -.088

# Section angle, minimum / maximum radius, dropped seam and dorsal ridge in mm.
# The left wrist reaches further along the instrument so it takes a longer dart.
RIGHT = (
    (-.09, 156, 241, 1029, 1373), (.07, 150, 250, 993, 1352),
    (.27, 143, 249, 931, 1340), (.48, 129, 238, 903, 1327),
    (.66, 99, 222, 910, 1329), (.804, 85, 206, 963, 1340),
    (.93, 88, 195, 1035, 1354), (1.035, 81, 188, 1115, 1363),
    (1.117, 77, 177, 1186, 1372),
)
LEFT = (
    (-.09, 156, 237, 1051, 1373), (.10, 151, 245, 1019, 1352),
    (.33, 138, 240, 973, 1344), (.54, 116, 235, 944, 1333),
    (.715, 96, 232, 947, 1327), (.876, 90, 231, 987, 1332),
    (1.01, 91, 234, 1043, 1336), (1.11, 96, 233, 1112, 1347),
    (1.192, 100, 232, 1160, 1356),
)


def drape(side, cap):
    require(side in ("R", "L"), f"Unknown arm {side}")
    profile = np.asarray(RIGHT if side == "R" else LEFT)
    sign = 1 if side == "L" else -1
    t = np.linspace(0, 1, ROWS)
    cut = np.stack([np.interp(t, np.linspace(1 / 3, 1, len(column)), column) for column in profile.T])
    for _ in range(5):
        cut[:, 1:-1] = .5 * cut[:, 1:-1] + .25 * (cut[:, 2:] + cut[:, :-2])
    angle, inner, outer, bottom, top = cut[:, :, None]
    centre, width = .5 * (inner + outer), .5 * (outer - inner)
    middle, height = .5 * (bottom + top), .5 * (top - bottom)
    a = np.arange(COLUMNS) * (2 * np.pi / COLUMNS)
    t = t[:, None]
    # Folds pinch at the elbow, pick up a little at the wrist and open beneath the seam.
    under = .5 - .5 * np.sin(a)
    fold = (.58 * np.sin(9 * a - 4 * t) + .35 * np.sin(17 * a + 6.7 * t) + .30 * np.cos(5 * a - 12.5 * t))
    height_change = (4.1 + 6.2 * under) * fold * smooth(.06, .25, t)
    r = (centre + (width + height_change) * np.cos(a)) * .001
    z = (middle + (height + height_change) * np.sin(a)) * .001
    require(np.min(r) > 0 and np.all(np.diff(angle[ROWS // 3:, 0]) > 0), "Reversed sleeve pattern")
    grid = np.stack((sign * r * np.cos(angle), PIVOT_Y - r * np.sin(angle), z), axis=2)
    # The original armhole and the bend have different angular origins. Start at the
    # shoulder notch, ease the outside around the deltoid, and carry the fold under the arm.
    pattern = np.roll(cap, yoke.NOTCH, axis=1)
    shoulder = pattern[0]
    stop = 29  # The section just beyond the underarm.
    u = np.arange(stop)[:, None, None] / stop
    grid[:stop] = shoulder + (grid[stop] - shoulder) * u
    grid[:stop, :, 0] += sign * .032 * np.sin(u[:, :, 0] * np.pi) * (.5 + .5 * np.cos(a))
    for _ in range(6):
        grid[2:stop + 5] = .5 * grid[2:stop + 5] + .25 * (grid[1:stop + 4] + grid[3:stop + 6])
    yoke.shoulder(grid, pattern, sign)
    lining = []
    for k, scale in enumerate((.978, .951, .933)):
        behind = grid[-1 - k]
        centre = behind.mean(axis=0)
        lining.append(centre + scale * (behind - centre))
    return np.concatenate((grid, lining))


def ease_waist(grid, side, free):
    """Clear the gathered robe above the sash and let the right fold fall in front of the bow.

    Use the playing pose before inverse binding. The two faces of a folded
    section undergo the same shear, fading out above the raised wrists.
    """
    x, y, z = np.moveaxis(grid, -1, 0)
    low = free[:, None] * smooth(1.283, 1.165, z)
    if side == "L":
        # The gathered silk projects farthest just above the sash. Carry
        # the lining through the same easing as the over-sleeve.
        x += .021 * low
    else:
        y -= .036 * low * smooth(-.145, -.008, x) * smooth(-.015, -.108, y)


def elbow_drop(grid):
    """Lower the unsupported ridge between shoulder and wrist into the bend of the right arm."""
    row = np.arange(len(grid))[:, None]
    free = smooth(18, 31, row) * smooth(ROWS - 4, ROWS - 15, row)
    x, y, z = np.moveaxis(grid, -1, 0)
    # The descent from the shoulder is longer than the rise towards the hand.
    arc = np.exp(-((x - .026) / np.where(x < .026, .074, .058)) ** 2)
    ridge = smooth(1.116, 1.342, z) * smooth(-.137, -.189, y)
    lowered = grid.copy()
    lowered[:, :, 2] -= .12 * free * arc * ridge
    folds.check_facing(grid, lowered)
    return lowered


def turn_cuff(grid):
    """Ease the inside bend, then carry the near cuff around to the back of the hand.

    Work in the playing pose. Displacing perpendicular to the flute by a function of
    height and distance along the flute keeps the two sides of the cuff together.
    The free hem still hangs from the elbow and the shoulder stays sewn in place.
    """
    row = np.arange(len(grid))[:, None]
    v = np.arange(COLUMNS)[None, :] / COLUMNS
    bend = smooth(43, 54, row) * smooth(ROWS - 1, ROWS - 7, row)
    free = bend * smooth(.40, .55, v) * smooth(1., .90, v)
    cuff = grid.copy()
    for _ in range(4):
        neighbours = sum(np.roll(cuff, step, axis=axis) for step in (-1, 1) for axis in (0, 1))
        cuff += .195 * free[:, :, None] * (neighbours - 4 * cuff)
    folds.check_panels(cuff, "right sleeve bend")
    along = unit(np.asarray(AXIS[:2]))
    offset = cuff[:, :, 2] - 1.13  # height above the elbow in metres
    lift = .5 * (offset + np.hypot(offset, .044)) / (1.36 - 1.13)
    reach = smooth(12, 29, row) * smooth(.045, .15, cuff[:, :, :2] @ along)
    turn = cuff.copy()
    turn[:, :, :2] += (.129 * reach * lift**1.18)[:, :, None] * [along[1], -along[0]]
    folds.check_facing(cuff, turn)
    folds.check_panels(turn, "right cuff")
    return turn


def outer(rig, side, cap):
    grid = drape(side, cap)
    xyz = pose_to_world(rig, "chest", grid.reshape(-1, 3)).reshape(grid.shape)
    if side == "R":
        # Hold the cap to the seam. The trailing edge responds to wind below the shoulder.
        free = smooth(5, yoke.CAP_ROWS, np.arange(len(grid)))[:, None]
        cut = xyz.copy()
        breeze.trailing_panel(xyz, ROWS)
        xyz = cut + (xyz - cut) * free[:, :, None]
    yoke.relax(xyz)
    folds.gather(xyz, side)
    ease_waist(xyz, side, smooth(yoke.CAP_ROWS, 33, np.arange(len(grid))))
    if side == "R":
        xyz = turn_cuff(elbow_drop(xyz))
        xyz = folds.fan(xyz)
        xyz = folds.trailing_fold(xyz)
    xyz = folds.wrist_drop(xyz, side)
    xyz = folds.bound_edge(xyz)
    lip = ROWS - 1
    start = lip - folds.TRIM_ROWS
    panels = [0] * start + [1] * (len(xyz) - 1 - start)
    for offset, _ in folds.PIPING:
        panels[lip + offset] = 2
    obj = fabric("Falling outer sleeve " + side, xyz, panels,
                 ["Flute ivory", "Glacier silk", "Midnight piping"], inward=side == "R")
    # The shoulder is attached to the bodice. The lower edge follows both parts of the raised arm.
    coordinate = np.minimum(np.arange(len(grid)) / (ROWS - 1), 1)
    chest = 1 - smooth(.23, .61, coordinate)
    forearm = smooth(.61, .94, coordinate)
    weights = np.column_stack((chest, 1 - chest - forearm, forearm)).repeat(COLUMNS, axis=0)
    names = ["chest", "upperarm_" + side, "forearm_" + side]
    if side == "R":
        # Fit the influence gradient after the folds and edging have
        # settled. Compressed panels need a gentler change across a ring.
        distance = breeze.bias_distance(xyz)
        amount = smooth(.052, .491, distance) * free
        leading, corner = silk_motion.split(amount, distance)
        weights = np.column_stack((weights * (1. - amount.reshape(-1, 1)), leading.ravel(), corner.ravel()))
        require(np.all(np.count_nonzero(weights, axis=1) <= 4), "Too many joints influence the sleeve")
        names.extend((breeze.HEM, breeze.CORNER))
    rest_bind(obj, rig, names, weights)
    return obj


def fit_inset(rig, obj, side):
    """Follow the outer folds below the elbows, keeping the turned edges fixed to each wrist."""
    def matrix(name):
        bone = rig.pose.bones[name]
        return np.asarray(bone.matrix @ bone.bone.matrix_local.inverted())[:3, :3]

    grid = positions(obj).reshape(-1, INSET_COLUMNS, 3)
    require(len(grid) == INSET_ROWS + 3, "Unexpected inset pattern")
    along = np.arange(len(grid)) / (INSET_ROWS - 1)
    arm = "forearm_" + side
    if side == "R":
        # Work in forearm bind coordinates. The measured elbow offset is relative to the moving bodice.
        change = np.linalg.solve(matrix(arm), matrix("chest") @ np.array([-.012, -.016, 0]))
        elbow = (1 - smooth(.36, .925, along))[:, None, None]
        grid += elbow * (change - .2 * (grid - grid.mean(axis=1, keepdims=True)))
        # The inner hand turns back towards the mouthpiece. Ease 14 mm out of
        # the distal half, keeping all three layers of the rolled edge together.
        centre = grid.mean(axis=1)
        direction = unit(centre[INSET_ROWS - 1] - centre[INSET_ROWS - 5])
        grid -= .014 * smooth(.48, .98, along)[:, None, None] * direction
    # The lining is bound to a single bone. Apply the same spatial shift as
    # the oversleeve in the playing pose, then take it back to bind space.
    played = pose_to_world(rig, arm, grid)
    adjusted = played.copy()
    ease_waist(adjusted, side, smooth(.86, .57, along))
    grid += (adjusted - played) @ np.linalg.inv(matrix(arm)).T
    grid = folds.arm_wrap(grid, side)
    obj.data.vertices.foreach_set("co", grid.astype(np.float32).ravel())
    obj.data.update()
