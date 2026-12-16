"""The two travelling sleeves. Fit the cap over the moving robe and let the bag swing clear of the skirt."""

import numpy as np
from lib import fit, garments, scene, skinning
from lib.paths import require

from . import folds, geometry
from .binding import converted
from .loom import FABRICS, smooth

COLUMNS = garments.SLEEVE_AROUND
CAP_ROWS = 25
TURN = "Turned seam "


def yoke(source, names):
    """Only the upper part of the robe underlies the shoulder. The waist gathers lie below it."""
    robe = source.outfit.pieces["robe"]
    weights = converted(robe.points, source.weights["robe"], source.rig, names)
    return skinning.Surface.of(robe.points, robe.triangles(), weights.dense(len(names)))


def round_cap(cap, row):
    """Ease the pinched fold in the armpit without changing the lower sleeve."""
    height = cap[0, :, 2]
    crown = smooth(-.015, .061, height - height.mean())
    pull = (.72 + .28 * crown[None, :, None]) * smooth(CAP_ROWS - 1, 14, row)[:, None, None]
    softened = cap.copy()
    for _ in range(4):
        softened = .5 * softened + .25 * (np.roll(softened, 1, axis=1) + np.roll(softened, -1, axis=1))
        softened[1:-1] = .5 * softened[1:-1] + .25 * (softened[:-2] + softened[2:])
    cap += pull * (softened - cap)
    # The first harmonic is an ellipse in the ring's own plane. Blend out the
    # sharp fold over the moving biceps, retaining the real skew and most of the fullness.
    phase = np.arange(COLUMNS) * (2 * np.pi / COLUMNS)
    basis = np.stack((np.cos(phase), np.sin(phase)))
    ring = cap.mean(axis=1, keepdims=True) + (2 / COLUMNS) * (basis.T @ basis) @ cap
    ease = .45 * smooth(4, 14, row) * smooth(CAP_ROWS - 1, 17, row)
    cap += ease[:, None, None] * (ring - cap)


def sew(points, weights, robe, floor_offset):
    """Adjust the sleeve points in the fitted pose. Return the new weights and the seam's outward normals."""
    require(len(points) == COLUMNS * garments.SLEEVE_RINGS and garments.SLEEVE_RINGS > CAP_ROWS,
            "Unexpected travelling sleeve grid")
    size = COLUMNS * CAP_ROWS
    row = np.arange(CAP_ROWS)
    round_cap(points[:size].reshape(CAP_ROWS, COLUMNS, 3), row)
    common, gap, indices, shares = skinning.transferred(points[:size], robe.points, robe.triangles, robe.weights)
    found = np.einsum("ij,ijk->ik", shares, robe.points[indices])
    normal = fit.vertex_normals(robe.points, robe.triangles)
    normals = geometry.unit(np.einsum("ij,ijk->ik", shares, normal[indices]))
    measured = np.einsum("ij,ij->i", points[:size] - found, normals)
    # Set the lip at 1.22 mm. Leave a little more room where the fabric lifts off the seam.
    want = np.repeat(.00122 + .00075 * smooth(0, 3, row), COLUMNS)
    offset = np.maximum(want - measured, 0) * smooth(.005, .002, gap)
    offset[:COLUMNS] = want[:COLUMNS] - measured[:COLUMNS]
    points[:size] += normals * offset[:, None]
    # Follow the cloth under the entire overlap. Picking up the arm from the first
    # row onwards pulls the sleeve through the robe on the forward part of the step.
    influences = weights.dense(robe.weights.shape[1])
    share = smooth(.037, .007, gap) * np.repeat(smooth(23, 11, row), COLUMNS)
    influences[:size] += (common - influences[:size]) * share[:, None]
    # In the recorded walking cycle the inside of the right sleeve swept up to
    # 44 mm through the pleats. Feed fabric outwards below and behind the wrist.
    x, y, z = points.T
    swing = smooth(.965, .756, z + floor_offset) * smooth(-.145, -.048, y)
    x += .056 * np.sign(x) * swing * smooth(.361, .202, np.abs(x))
    return skinning.Influences.strongest(influences), normals[:COLUMNS]


def ease_underarm(rings):
    """Ease the fold beneath the arm after the waist takes up the sleeve.

    There is very little space between courses here. The inward pull of the
    bodice can send a corner through its own diagonal. Move the back of the bag
    out before the arm swings. Ease the front over adjacent stitches, clear
    of the turned edge at the shoulder.
    """
    row = np.arange(len(rings))[:, None]
    x, y, z = np.moveaxis(rings, -1, 0)
    back = smooth(.001, .036, y) * smooth(-.251, -.316, z)
    lift = back * smooth(6, 13, row) * smooth(20, 14, row)
    slack = smooth(-.034, -.063, y) * smooth(2, 9, row) * smooth(19, 12, row)
    x += np.sign(x) * (.003 * slack + .005 * lift)
    for _ in range(2):
        neighbours = sum(np.roll(rings, step, axis=axis) for step in (-1, 1) for axis in (0, 1))
        rings += .16 * slack[:, :, None] * (neighbours - 4. * rings)


def drape(points):
    """Pull diagonal folds down the forearm while leaving the cap and wrist opening sewn."""
    rings = points.reshape(-1, COLUMNS, 3)
    row = np.arange(len(rings))[:, None]
    phase = np.arange(COLUMNS)[None, :] * (2 * np.pi / COLUMNS)
    bias = np.sin(phase + .35) * np.cos(.095 * row)
    fold = np.cos(7 * phase + .074 * row + bias) + .43 * np.cos(11 * phase - .14 * row)
    compression = np.sin(.63 * row + 3 * phase + 2 * bias)
    # The inside corner of the bag folds back on itself at the underarm line.
    # Ease there earlier than on the uninterrupted outer panel of the sleeve.
    release = len(rings) - 2 - 9 * smooth(.57, .97, np.cos(phase))
    amplitude = smooth(CAP_ROWS - 1, 34, row) * smooth(release, release - 9, row)
    # The fitted inside surface already clears the forearm by less than a
    # millimetre in places. Form the ridges from that surface outwards.
    lengthwise = .0041 + .0035 * fold + .0029 * compression * smooth(43, 33, row)
    lengthwise = .5 * (lengthwise + np.hypot(lengthwise, .00055))
    radial = rings - rings.mean(axis=1, keepdims=True)
    rings += geometry.unit(radial) * (amplitude * lengthwise)[:, :, None]
    # Leave the upper arc over the hand fitted. Open the lower half of the bell,
    # where there is room for the loose silk to settle below the wrist.
    # The rows double back in this part of the pattern. Apply one smooth
    # spatial shear to the whole fold, including both sides of the return.
    x, y, z = points.T
    bell = smooth(-.548, -.807, z) * smooth(-.143, .036, y)
    x += .064 * np.sign(x) * bell
    z -= .117 * bell


def press_hem(points):
    """Relax sharp folds in the bag where the bias-cut binding rolls over its lower edge."""
    rings = points.reshape(-1, COLUMNS, 3)
    end = rings[-8:]
    share = smooth(0, len(end) - 1, np.arange(len(end)))[:, None, None]
    for _ in range(2):
        end += .085 * share * (np.roll(end, 1, axis=1) - 2 * end + np.roll(end, -1, axis=1))
    ease_underarm(rings[:CAP_ROWS])
    folds.open_bell(rings, CAP_ROWS)
    folds.pull_seams(rings)
    folds.check_panels(rings, "travelling sleeve")


def turnback(name, points, normals, weights, collection, binding, material):
    """Turn the selvage underneath. All four rows follow the seam, including the row tucked into the robe."""
    first = points[:COLUMNS]
    across = geometry.unit(np.roll(first, -1, axis=0) - np.roll(first, 1, axis=0))
    leave = geometry.unit(np.cross(across, normals))
    direction = np.sum(leave * (first - points[COLUMNS:COLUMNS * 2]), axis=1)
    forward = np.median(direction)
    require(abs(forward) > .0001, f"Unclear direction of the seam on {name}")
    leave *= np.sign(forward)
    edge = np.stack((first, first + .00064 * leave - .00021 * normals,
                     first + .00093 * leave - .00084 * normals, first + .00097 * leave - .00224 * normals))
    strip = garments.grid(TURN + name, edge, garments.MATERIALS.index("Robe"))
    if name.endswith("_R"):
        strip = garments.flipped(strip)
    obj = scene.mesh_object(strip.name, strip.points, strip.corners, strip.starts[:-1], collection,
                            uv=strip.uv / FABRICS["Moon"].scale)
    scene.assign(obj, material)
    binding.attach(obj, "outerRobe", geometry.subset(weights, np.tile(np.arange(COLUMNS), len(edge))))
