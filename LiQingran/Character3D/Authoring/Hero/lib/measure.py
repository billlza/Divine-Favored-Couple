"""Facial measurements on the head-base topology, in millimetres and degrees.

Each measurement follows the definition of the anthropometric source it is
compared with in ``params/anatomy_priors.json``. A caliper dimension is the
straight-line distance between its two landmarks, however the head is held.
Whatever is defined by a direction - the height and length of the head, the
slant of the eyes, the profile - is read on a
level head: the base's frame is tipped back by ``posture.LEVEL_PITCH``, so the
points are turned forward by that angle first. Menton, the lower end of the
face heights, is the chin landmark: it lies on the midline under the chin, 9 to
19 mm behind its front on the heads seen so far, where the lowest point of the
jawbone is felt and marked before a caliper is put to it. The lowest vertex is
no substitute: the skin under the chin is level to a millimetre over 20 mm, so
it wanders with the shape. The eye opening is the one exception. The base's lids are shaped for eyes that look straight ahead in its
own frame, and on a level head they follow the gaze up (``lids.follow``), so
the opening a photograph of the level head shows is the one read in the base's
frame. "Right" and "left" are the subject's. Landmark numbers are positions in
the Multi-PIE 68 list of ``ict.LANDMARKS_68``.

The vertex sets are chosen once on the neutral mesh, so every value is a
function of the vertex positions alone and the solve can differentiate it.
Where a definition takes the largest or the smallest of something over a set
(the widest span, the foremost point, the narrowest neck, the lip furthest
ahead of the profile line), that extreme is taken smoothly over ``SMOOTHING``:
a plain maximum jumps from one vertex to another as the shape changes, and the
solve's slopes taken across such a jump point the wrong way. The extreme itself
is read, never a quantity at the vertex that happens to be extreme, so nothing
jumps when two vertices or two neck heights trade places.
"""
import math

import numpy as np

from . import fit, ict, posture
from .paths import require

L = ict.LANDMARKS_68
MM = 1000.0
SKIN_STOP = ict.REGIONS["head_neck"][1]
FACE_STOP = ict.REGIONS["face"][1]
GLOBE_ROUNDS = 20
# Width over which an extreme is smoothed, in metres. It moves a measurement by a few thousandths of a millimetre
# on the heads seen so far, and keeps every measurement smooth at the steps the solve takes its slopes over.
SMOOTHING = 1e-5
# How far from the centre of its eye, seen from the front, every vertex of a ring of lid skin must lie for its bearing
# round the eye to be read (``lid_rings``), in metres. On the base the nearest lies 3.8 mm from it.
RING_CLEARANCE = 0.001


def smooth_max(values, width=SMOOTHING):
    """Smooth stand-in for the largest of ``values``: never below it, and above it by at most ``width`` times the log of their count."""
    values = np.asarray(values, dtype=np.float64)
    top = float(values.max())
    return top + width * float(np.log(np.exp((values - top) / width).sum()))


def smooth_min(values, width=SMOOTHING):
    """Smooth stand-in for the smallest of ``values``: never above it, and below it by at most ``width`` times the log of their count."""
    return -smooth_max(-np.asarray(values, dtype=np.float64), width)


def sphere(points):
    """Least-squares sphere through points: centre and radius."""
    system = np.c_[2.0 * points, np.ones(len(points))]
    solution, *_ = np.linalg.lstsq(system, (points ** 2).sum(axis=1), rcond=None)
    centre = solution[:3]
    return centre, float(np.sqrt(solution[3] + centre @ centre))


def globe_band(neutral, side):
    """The eyeball vertices the eyelids rest on, for ``side`` in "L"/"R": those 24 to 60 degrees off the forward axis of their own globe.

    The band is found once, on the neutral head. The globe of any other shape is the sphere through the same
    vertices, so it is a smooth function of their positions and does not depend on how the head is held.
    """
    start, stop = ict.SUBREGIONS[f"sclera_{side}"]
    sclera = neutral[start:stop]
    chosen = np.ones(len(sclera), dtype=bool)
    for _ in range(GLOBE_ROUNDS):
        centre, _ = sphere(sclera[chosen])
        offset = sclera - centre
        angle = np.degrees(np.arccos(np.clip(-offset[:, 1] / np.linalg.norm(offset, axis=1), -1.0, 1.0)))
        band = (angle > 24.0) & (angle < 60.0)
        require(band.sum() > 80, f"Too few eyeball vertices under the lids to fit the globe of the {side} eye")
        if (band == chosen).all():
            return start + np.nonzero(band)[0]
        chosen = band
    raise RuntimeError(f"The part of the {side} eyeball under the lids did not settle in {GLOBE_ROUNDS} rounds")


def _hull_perimeter(points):
    """Perimeter of the convex hull of 2D points."""
    ordered = points[np.lexsort((points[:, 1], points[:, 0]))]

    def chain(sequence):
        hull = []
        for point in sequence:
            while len(hull) >= 2:
                a, b = hull[-1] - hull[-2], point - hull[-2]
                if a[0] * b[1] - a[1] * b[0] > 0.0:
                    break
                hull.pop()
            hull.append(point)
        return hull[:-1]

    ring = np.array(chain(ordered) + chain(ordered[::-1]))
    return float(np.linalg.norm(np.roll(ring, -1, axis=0) - ring, axis=1).sum())


def lid_lining(model, side):
    """The vertices of the face where it meets the eye socket of one eye ("L" or "R").

    The skin wraps over the lid margin and turns in behind it to meet the socket: this seam lines the lids, and
    lies inside the globe by design, hidden by the eye.
    """
    start, stop = ict.REGIONS[f"eye_socket_{side}"]
    corners, offsets = model.poly_verts, model.poly_offsets
    polygon = np.repeat(np.arange(len(offsets) - 1), np.diff(offsets))
    touches = np.zeros(len(offsets) - 1, dtype=bool)
    touches[polygon[(corners >= start) & (corners < stop)]] = True
    return np.unique(corners[touches[polygon] & (corners < FACE_STOP)])


def lid_rings(model, side, count):
    """Rings of eyelid skin around one eye, innermost first, as vertex indices.

    The first ring is the one just outside the lining (``lid_lining``): the edge of the lids, where the skin turns in to
    meet the lining; seen from in front, the margin outside it stands a little above it. Each ring is
    returned as its upper and lower halves, ordered from the inner to the outer corner and sharing the two
    corner vertices: the ring's innermost and outermost.

    The rest of a ring goes round the eye in the order of each vertex's bearing from the centre of the globe
    (``globe_band``), on the face seen from the front: the upper half is every vertex that lies on the way from the
    inner corner over the top of the eye to the outer one, the lower half every vertex on the way under it. Where a
    ring bends down beside a corner, or is two vertices wide, an order by distance from the nose runs back and forth
    and a split by the line between the corners puts vertices on the wrong lid; the bearing does neither. Rings whose
    corners do not lie either side of the top of the eye, that pass over its centre, or that hold two vertices on
    one bearing are refused: they cannot be ordered round it.
    """
    corners, offsets = model.poly_verts, model.poly_offsets
    a, b = corners, corners[fit.following(offsets)]
    skin = (a < FACE_STOP) & (b < FACE_STOP)
    a, b = a[skin], b[skin]
    reached = np.zeros(len(model.neutral), dtype=bool)
    reached[lid_lining(model, side)] = True
    centre, _ = sphere(model.neutral[globe_band(model.neutral, side)])
    outward = (model.neutral[:, 0] - centre[0]) * (1.0 if side == "L" else -1.0)
    height = model.neutral[:, 2] - centre[2]
    # Degrees round the eye from straight up, positive towards its outer side.
    bearing = np.degrees(np.arctan2(outward, height))
    rings = []
    for index in range(count):
        ring = np.unique(np.concatenate([b[reached[a] & ~reached[b]], a[reached[b] & ~reached[a]]]))
        require(len(ring) >= 24, f"The eyelid rings of the {side} eye were not found on the head base")
        reached[ring] = True
        nearest = float(np.hypot(outward[ring], height[ring]).min())
        require(nearest >= RING_CLEARANCE, f"Ring {index} of the {side} eye passes {MM * nearest:.2f} mm from the centre of its "
                                           "globe, seen from the front, so it cannot be ordered round the eye")
        inner, outer = ring[np.argmin(outward[ring])], ring[np.argmax(outward[ring])]
        require(bearing[inner] < 0.0 < bearing[outer],
                f"The corners of ring {index} of the {side} eye do not lie either side of the top of its globe: "
                f"{bearing[inner]:.1f} and {bearing[outer]:.1f} degrees from straight up")
        rest = ring[(ring != inner) & (ring != outer)]
        over = (bearing[rest] > bearing[inner]) & (bearing[rest] < bearing[outer])
        halves = []
        # Over the top the bearing rises from the inner corner's to the outer one's; under the eye it falls from the inner
        # corner's, through straight down, to the outer one's.
        for members, ahead in ((rest[over], bearing[rest[over]]), (rest[~over], np.mod(bearing[inner] - bearing[rest[~over]], 360.0))):
            order = np.argsort(ahead, kind="stable")
            require(bool(np.all(np.diff(ahead[order]) > 0.0)),
                    f"Two vertices of ring {index} of the {side} eye lie on the same bearing from the centre of its globe")
            halves.append(np.concatenate([[inner], members[order], [outer]]))
        require(min(len(half) for half in halves) >= 10, f"A {side} eyelid ring does not split into an upper and a lower lid")
        rings.append((halves[0], halves[1]))
    return rings


def along(points, path):
    """How far along ``path``, a run of vertex indices, each of its vertices lies on ``points``: a share of the path's
    length, from 0 at its first vertex to 1 at its last, so that it does not depend on how closely they are spaced."""
    run = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points[path], axis=0), axis=1))])
    return run / run[-1]


def lid_edge(model, side):
    """The edge of one eye's lids: upper and lower halves, inner corner first."""
    return lid_rings(model, side, 1)[0]


class Gauge:
    """Measures head shapes on the base topology. Build one per model."""

    def __init__(self, model, ears):
        """``ears`` is the per-vertex ear weight carried over by the head correspondence."""
        neutral = model.neutral
        require(ears.shape == (len(neutral),), "Ear weights must cover every vertex")
        x, y, z = neutral[:, 0], neutral[:, 1], neutral[:, 2]
        skin = np.arange(SKIN_STOP)
        narrow = np.arange(*ict.SUBREGIONS["narrow_face"])
        outer = skin[ears[skin] <= 0.5]
        midline = skin[np.abs(x[skin]) < 0.0005]
        self.bands = {side: globe_band(neutral, side) for side in ("L", "R")}
        eye = 0.5 * (self.globe(neutral, "L")[0] + self.globe(neutral, "R")[0])
        stomion = 0.5 * (neutral[L[62]] + neutral[L[66]])
        # Landmark 0 is where the outline of the face starts, in front of the ear at the height of the eyes.
        sellion, gnathion, outline = neutral[L[27]], neutral[L[8]], neutral[L[0]]
        self.lids = {side: lid_edge(model, side) for side in ("L", "R")}
        self.linings = {side: lid_lining(model, side) for side in ("L", "R")}
        self.sets = {
            "ears": np.nonzero(ears > 0.5)[0],
            "pogonion": midline[(midline < ict.SUBREGIONS["narrow_face"][1])
                                & (z[midline] < neutral[L[57]][2]) & (z[midline] > gnathion[2])],
            "glabella": midline[(y[midline] < -0.06) & (z[midline] > sellion[2] + 0.006) & (z[midline] < sellion[2] + 0.034)],
            # The lips in profile: the midline from the nose base to the mouth, and from the mouth to the chin fold.
            "upper_lip": midline[(midline < FACE_STOP) & (z[midline] > stomion[2]) & (z[midline] < neutral[L[33]][2])],
            "lower_lip": midline[(midline < FACE_STOP) & (z[midline] < stomion[2]) & (z[midline] > stomion[2] - 0.014)],
            "cranium": skin[z[skin] > eye[2] + 0.009],
            "occiput": skin[(y[skin] > 0.03) & (z[skin] > eye[2] - 0.05)],
            "zygomatic": narrow[(z[narrow] > eye[2] - 0.024) & (z[narrow] < eye[2] + 0.002)],
            "mouth_level": narrow[np.abs(z[narrow] - stomion[2]) < 0.004],
            "gonial": outer[(z[outer] > stomion[2] - 0.017) & (z[outer] < stomion[2] - 0.007)
                            & (y[outer] > outline[1] - 0.004) & (y[outer] < outline[1] + 0.034)],
        }
        self.neck = [skin[np.abs(z[skin] - (gnathion[2] - drop)) < 0.003] for drop in (0.016, 0.022, 0.028, 0.034)]
        for name, members in list(self.sets.items()) + [(f"neck {index}", band) for index, band in enumerate(self.neck)]:
            require(len(members) >= 4, f"The head base has no vertices for the {name} measurement")

    def globe(self, points, side):
        """Centre and radius of the sphere the eyelids of one eye rest on."""
        return sphere(points[self.bands[side]])

    @staticmethod
    def at_pupil(points, centre, edge, values):
        """``values``, one for each vertex of ``edge``, an edge of one eye's lids, read where that edge passes above or
        below the pupil: interpolated by where across the face each vertex lies (X).

        ``centre`` is the centre of that eye's globe, in the frame ``points`` are given in.
        """
        across = points[edge, 0]
        order = np.argsort(across)
        return float(np.interp(centre[0], across[order], np.asarray(values)[order]))

    def lid_show(self, points, side, centre):
        """How far the upper lid edge stands above the pupil and the lower one below it, in the frame ``points`` are given in.

        ``centre`` is the centre of that eye's globe in the same frame.
        """
        upper, lower = self.lids[side]
        above, below = (self.at_pupil(points, centre, edge, points[edge, 2]) for edge in (upper, lower))
        return above - float(centre[2]), float(centre[2]) - below

    def _eye(self, points, level, side, centre):
        """Opening, corners and brow of one eye, in metres and degrees. ``level`` is ``points`` on a level head."""
        sign = 1.0 if side == "L" else -1.0
        # The corners are the landmark vertices: the lid edge stops short of the canthal folds.
        inner, outer = (L[42], L[45]) if side == "L" else (L[39], L[36])
        brow = [L[i] for i in (range(22, 27) if side == "L" else range(21, 16, -1))]
        brow_top = float(np.interp(centre[0] * sign, level[brow, 0] * sign, level[brow, 2]))
        upper_show, lower_show = self.lid_show(points, side, centre)
        return {
            "inner": points[inner], "outer": points[outer],
            "width": float(np.linalg.norm(points[outer] - points[inner])),
            "opening": upper_show + lower_show,
            "upper_show": upper_show,
            "lower_show": lower_show,
            "tilt": math.degrees(math.atan2(level[outer, 2] - level[inner, 2], abs(level[outer, 0] - level[inner, 0]))),
            # On the level head the lid edge stands as far above the pupil as it does here along the gaze.
            "brow": brow_top - float(posture.pitched(centre, posture.LEVEL_PITCH)[2]) - upper_show,
        }

    def measure(self, points):
        """Named measurements of one head shape; ``points`` are in metres, in the base's frame."""
        sets = self.sets
        level = posture.pitched(points, posture.LEVEL_PITCH)
        globe = {side: self.globe(points, side) for side in ("L", "R")}
        eye = {side: self._eye(points, level, side, globe[side][0]) for side in ("L", "R")}
        eyes = posture.pitched(0.5 * (globe["L"][0] + globe["R"][0]), posture.LEVEL_PITCH)
        sellion, tip, subnasale, menton = points[L[27]], points[L[30]], points[L[33]], points[L[8]]
        stomion = 0.5 * (points[L[62]] + points[L[66]])
        upper_lip, lower_lip = points[L[51]], points[L[57]]
        girth = np.array([_hull_perimeter(level[band, :2]) for band in self.neck])

        def spread(rows):
            across = points[rows, 0]
            return smooth_max(across) - smooth_min(across)

        def breadth(name):
            return spread(sets[name]) * MM

        def distance(a, b):
            return float(np.linalg.norm(a - b) * MM)

        def both(key):
            return 0.5 * (eye["L"][key] + eye["R"][key])

        def front(name):
            return smooth_min(level[sets[name], 1])

        # Ricketts' aesthetic line, in profile on the level head: the line from the tip of the nose that touches the
        # front of the chin. Its slant back from straight down is the smallest at which a chin vertex lies; the chin is
        # about ``reach`` below the nose tip, so smoothing the angle over SMOOTHING / reach smooths it over SMOOTHING there.
        nose = level[L[30]]
        chin = level[sets["pogonion"]]
        reach = float(np.linalg.norm(level[L[8], 1:] - nose[1:]))
        slant = smooth_min(np.arctan2(chin[:, 1] - nose[1], nose[2] - chin[:, 2]), SMOOTHING / reach)
        # The line's unit normal in the (y, z) profile, pointing forward.
        forward = np.array([-np.cos(slant), -np.sin(slant)])

        def ahead_of_line(name):
            """How far the vertex of the set that stands furthest forward of the line stands in front of it."""
            return smooth_max((level[sets[name], 1:] - nose[1:]) @ forward) * MM

        return {
            # Head, level: vertex to menton, glabella to opisthocranion, euryon to euryon.
            "head_height": (smooth_max(level[:SKIN_STOP, 2]) - float(level[L[8], 2])) * MM,
            "head_length": (smooth_max(level[sets["occiput"], 1]) - front("glabella")) * MM,
            "head_breadth": breadth("cranium"),
            # Face heights, sliding caliper: sellion to menton, subnasale to menton.
            "face_height": distance(sellion, menton),
            "lower_face_height": distance(subnasale, menton),
            # Face breadths: zygion to zygion, gonion to gonion, and the outline at the mouth.
            "bizygomatic": breadth("zygomatic"),
            "bigonial": breadth("gonial"),
            "mouth_level_breadth": breadth("mouth_level"),
            "chin_width": distance(points[L[7]], points[L[9]]),
            # Eyes: pupil to pupil, endocanthion and exocanthion distances, the opening along the gaze, the slant on a level head.
            "interpupillary": distance(globe["L"][0], globe["R"][0]),
            "intercanthal": distance(eye["L"]["inner"], eye["R"]["inner"]),
            "biocular": distance(eye["L"]["outer"], eye["R"]["outer"]),
            "fissure_width": both("width") * MM,
            "fissure_height": both("opening") * MM,
            "upper_lid_show": both("upper_show") * MM,
            "lower_lid_show": both("lower_show") * MM,
            "canthal_tilt": both("tilt"),
            "brow_height": both("brow") * MM,
            "globe_radius": 0.5 * (globe["L"][1] + globe["R"][1]) * MM,
            # Nose: alare to alare, sellion to subnasale, subnasale to pronasale.
            "nose_width": distance(points[ict.ALARE_LEFT], points[ict.ALARE_RIGHT]),
            "nose_base_width": distance(points[L[31]], points[L[35]]),
            "nose_height": distance(sellion, subnasale),
            "nose_protrusion": distance(subnasale, tip),
            # Mouth: cheilion to cheilion, labiale superius to stomion to labiale inferius, subnasale to labiale superius.
            "mouth_width": distance(points[L[48]], points[L[54]]),
            "upper_lip_height": distance(upper_lip, stomion),
            "lower_lip_height": distance(stomion, lower_lip),
            "philtrum_length": distance(subnasale, upper_lip),
            # Neck at its narrowest, and the span of the ears.
            "neck_circumference": smooth_min(girth) * MM,
            "neck_breadth": smooth_min([spread(band) for band in self.neck]) * MM,
            "ear_breadth": breadth("ears"),
            # Profile of the level head, measured forward of the eye centres (larger is further forward).
            "glabella_forward": (float(eyes[1]) - front("glabella")) * MM,
            "sellion_forward": float((eyes[1] - level[L[27], 1]) * MM),
            "nose_tip_forward": float((eyes[1] - nose[1]) * MM),
            "lip_forward": float((eyes[1] - level[L[51], 1]) * MM),
            "chin_forward": (float(eyes[1]) - front("pogonion")) * MM,
            # How far each lip stands in front of the nose-to-chin line (negative is behind it).
            "upper_lip_to_line": ahead_of_line("upper_lip"),
            "lower_lip_to_line": ahead_of_line("lower_lip"),
        }
