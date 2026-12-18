"""The washing place and the barred door, in the shelter's Z-up metre frame."""

import math

from mathutils import Vector
from wanqing_table import lamp, seal
from workshop import box, ellipsoid, empty, rod, tube

# The hands reach the near rim and the edge of the propped platter.
# The other seat is inside, clear of the moving door bolt and the table.
WASH = (2.520, 1.005, -.7848)
WASH_ROTATION = (.18, 0., .23)
REFUGE = (1.671, -.282, -.7562)
REFUGE_ROTATION = (.11, 0., -1.103)


def stations():
    empty("WashMark", WASH).rotation_euler = WASH_ROTATION
    empty("RefugeMark", REFUGE).rotation_euler = REFUGE_ROTATION


def porch(root):
    """Short eave above the wash bench, with a mortised lamp arm on the door post."""
    eave = empty("WashEave", parent=root)
    for y in (-1.038, .307, 1.528):
        box("Cantilever", (2.566, y, 2.175), (.962, .098, .116), "Timber", .005, eave)
        slope = box("Lean-to rafter", (2.596, y, 2.399), (.971, .072, .089), "Timber", .005, eave)
        slope.rotation_euler.y = .319
        brace = box("Knee brace", (2.355, y, 1.91), (.632, .08, .084), "Cedar joinery", .004, eave)
        brace.rotation_euler.y = -.856
        for x in (2.21, 2.592):
            rod("Iron pin", (x, y - .055, 2.177), (x, y + .055, 2.177), .012, "Ink", eave)
    box("Drip edge", (3.026, .248, 2.226), (.077, 2.907, .108), "Timber", .003, eave)
    for i in range(8):
        course = box("Lapped cedar", (2.209 + i * .119, .248, 2.59 - i * .039),
                     (.153, 2.951, .046), "Timber", .003, eave)
        course.rotation_euler.y = .358
    # The post stands outside the jamb. Its lantern only lights the wash place.
    box("Lamp post", (2.206, .298, 1.09), (.082, .089, 2.179), "Timber", .003, eave)
    box("Post shoe", (2.206, .298, .073), (.113, .129, .194), "Stone", .004, eave)
    box("Lamp arm", (2.337, .298, 1.55), (.404, .049, .065), "Walnut", .003, eave)
    rod("Lantern peg", (2.478, .298, 1.488), (2.478, .298, 1.61), .011, "Bronze", eave)
    lantern = lamp(eave, 2.478, .298, 1.315, suspension=1.5)
    lantern.name = "EaveLantern"
    # Keep the long wet ends of the tassel out of the pail.
    for sign in (-1, 1):
        cord = [(2.478, .298, 1.594), (2.478, .298 + sign * .043, 1.536),
                (2.478, .298 + sign * .032, 1.478), (2.478, .298, 1.452)]
        tube("Lantern hanger", cord, .003, "Cord", eave, 6)
    empty("RainLip", (3.057, .25, 2.176), eave)


# Inside edge of the hinge stile. The open leaf lies along the bed side
# of the doorway and clears the stone sill by five millimetres.
HINGE = (2.015, .167, 0.)


def door(wall):
    """Move the boards, bronze pull, charm and inner guides as one leaf."""
    root = empty("DoorPivot", parent=wall)
    box("Door", (2.068, -.381, 1.131), (.068, 1.089, 2.118), "Timber", .007, root)
    for i in range(7):
        board = box("Door facing", (2.028, -.849 + .156 * i, 1.133), (.017, .153, 2.102), "Timber", .003, root)
        for uv in board.data.uv_layers.active.uv:
            uv.vector += Vector((i * .193, i * .271))
    for z in (.153, 1.055, 2.027):
        box("Door bar", (2.021, -.383, z), (.082, 1.08, .057), "Walnut", .008, root)
        for y in (-.842, -.381, .081):
            ellipsoid("Peg end", (1.981, y, z), (.005, .011, .011), "Cedar joinery", root, 10, 6)
    box("Seal backing", (1.999, -.382, 1.622), (.049, .116, .251), "Walnut", .004, root)
    box("Pull plate", (2.013, -.734, 1.268), (.022, .077, .145), "Ink", .006, root)
    rod("Pull keeper", (1.974, -.734, 1.291), (2.018, -.734, 1.291), .013, "Bronze", root)
    arc = [(1.986, -.734 + .041 * math.cos(a), 1.237 + .041 * math.sin(a)) for a in (i * math.tau / 40 for i in range(41))]
    tube("Bronze pull", arc, .006, "Bronze", root, 10)
    seal(root, "DoorSeal", (1.973, -.382, 1.622), (0, .057, -1.571))
    for height in (.37, 1.83):
        rod("Hinge pin", (HINGE[0], HINGE[1], height - .098), (HINGE[0], HINGE[1], height + .098), .014, "Bronze", wall)
        box("Strap", (2.012, .046, height), (.015, .252, .046), "Ink", .004, root)
    box("Outer iron", (2.111, -.733, 1.13), (.021, .068, .185), "Ink", .005, root)
    rod("Outer grip", (2.143, -.733, 1.066), (2.143, -.733, 1.194), .012, "Bronze", root)
    for height in (1.066, 1.194):
        rod("Grip peg", (2.116, -.733, height), (2.143, -.733, height), .009, "Bronze", root)
    bar(wall, root)
    root.location = HINGE
    for fitting in root.children:
        fitting.location -= Vector(HINGE)


def bar(wall, leaf):
    """A sliding oak bar rests on two keepers and seats inside the jamb at each end."""
    # The existing door rail is 1.055 m above the sill. The latch moves on its inner face.
    for y, root in ((-.986, wall), (-.676, leaf), (-.098, leaf), (.229, wall)):
        for z in (.997, 1.112):
            box("Bolt guide", (1.952, y, z), (.121, .054, .026), "Ink", .003, root)
        box("Keeper", (1.899, y, 1.055), (.023, .056, .133), "Bronze", .003, root)
        for z in (1.008, 1.101):
            ellipsoid("Peened rivet", (1.885, y, z), (.005, .0087, .0087), "Ink", root, 10, 5)
    bolt = empty("DoorLatch", (1.942, -.381, 1.055), wall)
    box("Oak bolt", (0, 0, 0), (.059, 1.386, .079), "Timber", .004, bolt)
    for y in (-.655, -.176, .176, .655):
        box("Bolt band", (0, y, 0), (.065, .023, .085), "Ink", .002, bolt)
    for y in (-.118, .118):
        box("Pull foot", (-.031, y, 0), (.014, .049, .054), "Bronze", .003, bolt)
    grip = [(-.032 - .044 * math.sin(t * math.pi)**.5, .118 * math.cos(t * math.pi), 0)
            for t in (i / 20 for i in range(21))]
    tube("Bronze grip", grip, .008, "Bronze", bolt, 10, guide=(0, 0, 1))
