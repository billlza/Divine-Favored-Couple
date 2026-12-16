"""How the head base corresponds to the generator's heads. Pure numpy.

The head base is registered once to the generator's average head. That gives a fixed correspondence, a point
on the generator surface for every selected head-base vertex, through which each labelled generator head
becomes a head-base coefficient vector. The closest-point query on the generator surface is passed in as
``closest(queries) -> (locations, normals, triangle indices)``, so that all of this runs and is tested
outside Blender; ``stages/s15_anchors.py`` supplies it.
"""
from dataclasses import dataclass

import numpy as np

from . import fit, ict, measure
from .paths import require

ROUNDS = 60
FINAL_PRIOR = 0.02      # squared millimetres per unit coefficient
FIRST_REACH = 0.020     # how far off the surface a vertex may lie and still count, in the first round (metres at the base's size)
FINAL_REACH = 0.008     # the same in the last round and for the result
FACING = 0.3            # least cosine between a vertex normal and the surface normal at its closest point
ON_SURFACE = 0.6        # share of the selected vertices that must count
# Solving the similarity and the coefficients in turn trades the scale slowly against the identity's size modes:
# on the generator's heads it settles in 350 to 620 rounds, each one cheap. Four rounds, as once used, left the
# scale up to 5% short of where it settles.
TRANSFER_ROUNDS = 3000
SETTLED = 1e-6          # a transfer round that moves no vertex further than this (metres at the base's size) ends it
NARROW_FACE_STOP = ict.SUBREGIONS["narrow_face"][1]     # head-base vertices before this are the face, brow to chin
SAME_HEAD = 1e-5        # two labelled heads whose corresponding points all lie this close (metres) are one head


def head_base_landmarks(points):
    """Eye centres, lip centre, nose tip and crown of the head base, in the order of ``generator_landmarks``."""
    skin_stop = ict.REGIONS["head_neck"][1]
    lips = points[list(ict.LANDMARKS_68[48:60])]
    return np.array([
        measure.sphere(points[slice(*ict.SUBREGIONS["sclera_L"])])[0],
        measure.sphere(points[slice(*ict.SUBREGIONS["sclera_R"])])[0],
        lips.mean(axis=0),
        points[ict.LANDMARKS_68[30]],
        points[np.argmax(points[:skin_stop, 2])],
    ])


def generator_landmarks(points, groups):
    """The same five landmarks on a generator head, from its vertex groups."""
    body = groups["body"]
    eye_left = points[groups["helper-l-eye"]].mean(axis=0)
    eye_right = points[groups["helper-r-eye"]].mean(axis=0)
    lips = points[groups["lips"]].mean(axis=0)
    width = np.linalg.norm(eye_left - eye_right)
    middle = body[(np.abs(points[body, 0]) < 0.08 * width) & (points[body, 2] > lips[2]) & (points[body, 2] < eye_left[2])]
    require(len(middle) > 0, "No generator vertex lies on the midline between the lips and the eyes to find the nose tip by")
    nose = points[middle[np.argmin(points[middle, 1])]]
    top = points[body[np.argmax(points[body, 2])]]
    return np.array([eye_left, eye_right, lips, nose, top])


def generator_head(points, groups, loop_vertices, loop_starts):
    """Triangles of the generator's body surface from the lower neck up."""
    body = np.zeros(len(points), dtype=bool)
    body[groups["body"]] = True
    eyes = 0.5 * (points[groups["helper-l-eye"]].mean(axis=0) + points[groups["helper-r-eye"]].mean(axis=0))
    lips = points[groups["lips"]].mean(axis=0)
    floor = lips[2] - 2.6 * (eyes[2] - lips[2])
    triangles = fit.triangulate(loop_vertices, loop_starts)
    keep = body[triangles].all(axis=1) & (points[triangles, 2] > floor).all(axis=1)
    return triangles[keep]


@dataclass(frozen=True)
class Registration:
    """The head base laid on a surface, and how well: everything here describes ``coefficients`` and ``transform``."""
    coefficients: np.ndarray
    transform: tuple
    valid: np.ndarray       # which selected vertices lie on the surface and face the way it does
    locations: np.ndarray   # each selected vertex's closest point on the surface
    faces: np.ndarray       # the surface triangle that point lies in
    history: list           # weighted RMS distance of the valid vertices in millimetres: each round as it starts, then the result


def _placement(neutral, basis, selection, skin_triangles, coefficients, transform, closest):
    shape = neutral + np.tensordot(coefficients, basis, axes=1)
    placed = fit.apply_similarity(transform, shape[selection])
    normals = fit.vertex_normals(shape, skin_triangles)[selection] @ transform[1].T
    locations, surface_normals, faces = closest(placed)
    distance = np.linalg.norm(locations - placed, axis=1)
    return shape, locations, faces, distance, (normals * surface_normals).sum(axis=1)


def _rms_mm(distance, weights, scale):
    """Weighted RMS of distances measured on the surface, in millimetres at the head base's own size."""
    return float(np.sqrt((weights * distance ** 2).sum() / weights.sum()) / scale * 1000.0)


def register(neutral, basis, selection, weights, skin_triangles, closest, landmarks_from, landmarks_to, rounds=ROUNDS):
    """Coefficients and a similarity that lay the head base's ``selection`` on the surface ``closest`` searches.

    It starts from the similarity between the landmarks. Each round reads the closest points, keeps the vertices
    near the surface that face the way it does, refits the similarity on them and solves the coefficients under
    a ridge that relaxes from 2 to ``FINAL_PRIOR`` squared millimetres per unit coefficient.
    """
    require(rounds >= 2, "A registration needs at least two rounds")
    transform = fit.similarity(landmarks_from, landmarks_to)
    coefficients = np.zeros(len(basis))
    history = []
    for round_index in range(rounds):
        progress = round_index / (rounds - 1)
        shape, locations, _, distance, facing = _placement(neutral, basis, selection, skin_triangles, coefficients, transform, closest)
        scale = transform[0]
        valid = (distance < scale * (FIRST_REACH + (FINAL_REACH - FIRST_REACH) * progress)) & (facing > FACING)
        require(valid.mean() > ON_SURFACE, f"Registration lost the surface in round {round_index}: {valid.mean():.2f} valid")
        history.append(_rms_mm(distance[valid], weights[valid], scale))
        transform = fit.similarity(shape[selection][valid], locations[valid], weights[valid])
        scale, rotation, translation = transform
        back = (locations - translation) @ rotation / scale
        prior = 2.0 * (FINAL_PRIOR / 2.0) ** progress
        coefficients = fit.solve_coefficients(
            basis[:, selection[valid], :], back[valid] - neutral[selection[valid]], weights[valid], prior)
    # The fit as it ends, read again: the last round changed both the coefficients and the similarity.
    _, locations, faces, distance, facing = _placement(neutral, basis, selection, skin_triangles, coefficients, transform, closest)
    valid = (distance < transform[0] * FINAL_REACH) & (facing > FACING)
    require(valid.mean() > ON_SURFACE, f"Registration ends off the surface: {valid.mean():.2f} valid")
    history.append(_rms_mm(distance[valid], weights[valid], transform[0]))
    return Registration(coefficients, transform, valid, locations, faces, history)


@dataclass(frozen=True)
class Transfer:
    """One labelled head in the head base's terms."""
    coefficients: np.ndarray
    transform: tuple
    rms_mm: float           # weighted RMS misfit of the coefficients and the similarity together, at the base's size
    rounds: int             # the rounds it took to settle


def transfer(neutral, basis, selection, weights, valid, targets, start, name):
    """Coefficients and a similarity for the labelled head ``name``, given each valid selected vertex's point on it.

    The similarity and the coefficients are solved in turn until a round moves no vertex by ``SETTLED``; a transfer
    that has not settled after ``TRANSFER_ROUNDS`` is refused.
    """
    rows = selection[valid]
    coefficients = start.copy()
    rounds = None
    for round_index in range(TRANSFER_ROUNDS):
        shape = neutral[rows] + np.tensordot(coefficients, basis[:, rows, :], axes=1)
        transform = fit.similarity(shape, targets[valid], weights[valid])
        scale, rotation, translation = transform
        back = (targets[valid] - translation) @ rotation / scale
        solved = fit.solve_coefficients(basis[:, rows, :], back - neutral[rows], weights[valid], FINAL_PRIOR)
        moved = float(np.linalg.norm(np.tensordot(solved - coefficients, basis[:, rows, :], axes=1), axis=1).max())
        coefficients = solved
        if moved < SETTLED:
            rounds = round_index + 1
            break
    require(rounds is not None, f"The transfer of {name} did not settle in {TRANSFER_ROUNDS} rounds")
    shape = neutral[rows] + np.tensordot(coefficients, basis[:, rows, :], axes=1)
    error = np.linalg.norm(fit.apply_similarity(transform, shape) - targets[valid], axis=1)
    return Transfer(coefficients, transform, _rms_mm(error, weights[valid], transform[0]), rounds)


def face_similarity(neutral, selection, valid, targets):
    """The similarity that lays the head base's own face on a labelled head's face, through the correspondence.

    Only the face counts and the identity modes take no part. The similarity of a transfer is not the turn of the
    face: the modes that fit a head turn the base's face as well (back by 1.3 degrees on the young East Asian head),
    and the similarity makes up for them. Like the registration, this needs more than ``ON_SURFACE`` of the selected
    face vertices to lie on the surface.
    """
    face = selection < NARROW_FACE_STOP
    require(bool(face.any()), "The selection holds none of the face")
    rows = valid & face
    share = float(rows.sum() / face.sum())
    require(share > ON_SURFACE, f"The correspondence reaches {share:.2f} of the face, too little to place it")
    return fit.similarity(neutral[selection[rows]], targets[rows])


def repeated_heads(targets, valid):
    """The labelled heads that repeat an earlier one: ``{name: the earlier name}``.

    ``targets`` maps each name, in order, to its points through the correspondence; only the valid ones are compared.
    A generator setting that does not reach the head gives the earlier head again, and an anchor of its own would
    name a direction that the identity space does not have.
    """
    repeats = {}
    names = list(targets)
    for index, name in enumerate(names):
        for earlier in names[:index]:
            if earlier not in repeats and float(np.abs(targets[name][valid] - targets[earlier][valid]).max()) < SAME_HEAD:
                repeats[name] = earlier
                break
    return repeats


def distinct_heads(targets, valid, start):
    """The labelled heads that get an anchor, in order, and the repeats (``repeated_heads``) that do not.

    ``start`` is the head every identity starts from, so it must be one of those that get an anchor.
    """
    repeats = repeated_heads(targets, valid)
    kept = [name for name in targets if name not in repeats]
    require(start in kept, f"Every identity starts from {start}, but the distinct heads are {kept} (repeats: {repeats}); "
                           f"sample {start} before any head that repeats it")
    return kept, repeats


def membership(member, corners, barycentric, valid):
    """How much each selected vertex belongs to a group of generator vertices.

    ``member`` is 1 on the group's vertices and 0 elsewhere; ``corners`` and ``barycentric`` place each selected
    vertex on a generator triangle. A vertex that does not lie on the surface belongs to no group.
    """
    return (member[corners] * barycentric).sum(axis=1) * valid
