"""The head as hair meets it, in plain numpy: how far it reaches from the cranium centre in every direction - the skin,
and over the ears and the eyes a little outside them - laid in a table, read between the table's directions and checked
round each eye; and the move that puts back the few points of a strand set that something small carried into the head.

``lib/groom.py`` measures the skin by casting rays, which it can only in Blender, and lays the strands on the table;
what can be checked without the head lives here, as the style does in ``lib/hairstyle.py``.
"""
import math

import numpy as np

from . import globe
from .paths import require

# Hair passing over an ear stays this far off its outer surface (metres at life size), and the ear's table
# of radii is spread over this many neighbouring directions, wider than the gaps between its vertices.
EAR_CLEARANCE = 0.002
EAR_SPREAD = 1
# Hair keeps this far off the surface of either eye (metres at life size). The eyes' cover is laid from this many
# points of the shell that far outside each eye, and spread over this many neighbouring directions, as the ears' is.
EYE_CLEARANCE = 0.001
EYE_SAMPLES = 20000
EYE_SPREAD = 1
# Read between the directions it is measured in, the head may come nearer an eye than EYE_CLEARANCE by this share of
# it, and hair laid on it is moved off the eyes by no more than that (``globe.clear``). The head is read round each eye
# every EYE_CHECK_STEP degrees to check it: on the heads of styles G and H, in every pose and with every gaze the fifth
# gate renders them in, it comes nearer by 0.15% at most, and without the spread by 0.6 to 2.1% (journal, 2026-11-21).
EYE_SHORTFALL = 0.01
EYE_CHECK_STEP = 0.1
# The eyeball vertices the lids rest on lie within this of the eye given with the head (metres at life size): 0.8 mm on
# these heads, whose eyeballs are not quite spheres, and 9 mm for eyes found on the head before it was held level.
EYE_BOUND = 0.002


def layout(scale):
    """Where a head ``scale`` times life size is measured from and in which directions: the cranium centre, a point
    inside the skull in the head base's frame (metres), and the elevations and the azimuths of the table (radians)."""
    return np.array([0.0, -0.012, 0.046]) * scale, np.radians(np.arange(-90.0, 90.5, 1.5)), np.radians(np.arange(-180.0, 180.5, 1.5))


def unit(vectors):
    """``vectors``, each at length one."""
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def direction(azimuth, elevation):
    """Unit vector for an azimuth measured from the face (-Y) towards the subject's left (+X)."""
    return np.stack([np.cos(elevation) * np.sin(azimuth), -np.cos(elevation) * np.cos(azimuth), np.sin(elevation)], axis=-1)


def angles(directions):
    """The azimuths and the elevations of unit vectors, in radians: what ``direction`` makes them from."""
    return np.arctan2(directions[..., 0], -directions[..., 1]), np.arcsin(np.clip(directions[..., 2], -1.0, 1.0))


def _grid(values, axis):
    """Where ``values`` fall on ``axis``, an evenly spaced row of angles, counted in its own steps from its start."""
    return (values - axis[0]) / (axis[1] - axis[0])


class HeadTable:
    """Distance from the cranium centre to the head in every direction: the skin, and over the ears and the eyes a
    little outside them."""

    def __init__(self, scale, skin, points, ears, eyes, eyeballs):
        """The table of a head ``scale`` times life size. ``skin`` holds the distance from the cranium centre to the
        skin in every direction of ``layout``, one row for each elevation, NaN where a ray meets none; ``points`` holds
        the head's vertices and ``ears`` the ear region's weight at each; ``eyes`` holds the eyes posed with the head, a
        ``globe.Eye`` for each side, and ``eyeballs`` for each side the eyeball vertices its lids rest on: hair lies
        over the ears, not through them, and keeps off the eyes.

        The eyes are kept off as the renderer builds them for this pose of the head and this gaze: hair laid on this
        table may come nearer an eye that turns another way.
        """
        self.scale = scale
        self.centre, self.elevations, self.azimuths = layout(scale)
        self.eyes = self._bound(eyes, eyeballs)
        self.table = np.maximum(np.maximum(self._filled(skin), self._over_ears(points, ears)), self._over_eyes())
        for side in self.eyes:
            self._keeps_off(side)

    def _bound(self, eyes, eyeballs):
        """``eyes``, once it is clear that they are the eyes of the head: the globe of each lies on the eyeball
        vertices its lids rest on (``measure.globe_band``), which ``eyeballs`` holds for each side, and the cranium
        centre, along whose rays the head is read round each eye, lies outside the eye and the clearance hair keeps."""
        require(set(eyes) == {"L", "R"}, f"The hair needs both eyes to keep off, not {sorted(eyes)}")
        for side, eye in eyes.items():
            off = float(np.abs(np.linalg.norm(eyeballs[side] - eye.centre, axis=1) - eye.radius).max())
            require(off <= EYE_BOUND * self.scale, f"The {side} eyeball of the head lies {1000.0 * off:.2f} mm off the {side} eye given "
                                                   f"with it, more than {1000.0 * EYE_BOUND * self.scale:.2f} mm: they are not posed alike")
            require(float(np.linalg.norm(eye.centre - self.centre)) > self._reach(eye),
                    f"The cranium centre lies within {1000.0 * EYE_CLEARANCE * self.scale:.2f} mm of the {side} eye")
        return dict(eyes)

    def _reach(self, eye):
        """How far from the centre of ``eye``'s globe its surface, and the clearance hair keeps off it, reach at most."""
        return float(globe.outer_profile(eye.radius, eye.spec)[1].max()) + EYE_CLEARANCE * self.scale

    def _filled(self, skin):
        """``skin`` with a distance in every direction of the table."""
        table = np.array(skin, dtype=np.float64)
        require(table.shape == (len(self.elevations), len(self.azimuths)),
                f"The skin must be measured in every direction of the table, {len(self.elevations)} elevations by "
                f"{len(self.azimuths)} azimuths, not in an array of shape {table.shape}")
        missing = np.isnan(table)
        require(missing.mean() < 0.12, "The cranium centre is not inside the head")
        require(bool((~missing).any(axis=0).all()), "No ray along one of the head's meridians meets skin: the cranium centre is not "
                                                    "inside the head")
        # Open directions take their value from their own meridian: past its last hit (under the head, where the neck
        # is open) the nearest one measured, and between two hits (across an eye opening) a straight line between them.
        for j in range(table.shape[1]):
            column = table[:, j]
            known = np.nonzero(~np.isnan(column))[0]
            column[np.isnan(column)] = np.interp(np.nonzero(np.isnan(column))[0], known, column[known])
        return table

    def _laid(self, points, lift, spread, name):
        """How far the furthest of ``points`` lies from the cranium centre, plus ``lift``, in every direction of the table
        one of them lies in, and 0 in the rest.

        Each point counts in the direction of the table nearest its own; then, ``spread`` times over, every direction
        takes the furthest of its neighbours all round, so that the table, read between its directions, still reaches
        past the points that lie between them. The table neither wraps round behind the head, where its azimuths stop
        half a turn round either way, nor joins across its top and its bottom: points that lie within ``spread`` and one
        more of its steps of either end would not be covered all round, and are refused. ``name`` says what they are.
        """
        offset = points - self.centre
        distance = np.linalg.norm(offset, axis=1)
        azimuth, elevation = angles(offset / distance[:, None])
        seam, pole = math.pi - float(np.abs(azimuth).max()), 0.5 * math.pi - float(np.abs(elevation).max())
        steps = spread + 1
        apart = steps * float(self.azimuths[1] - self.azimuths[0]), steps * float(self.elevations[1] - self.elevations[0])
        require(seam >= apart[0] and pole >= apart[1],
                f"Points of {name} lie as near as {math.degrees(seam):.1f} degrees to the back of the head and {math.degrees(pole):.1f} "
                "to the top or the bottom of the table, which neither wraps round behind the head nor joins across its top and "
                f"bottom: a cover is spread all round only what lies {steps} of its steps or more from each")
        rows = np.rint(_grid(elevation, self.elevations)).astype(int)
        columns = np.rint(_grid(azimuth, self.azimuths)).astype(int)
        cover = np.zeros((len(self.elevations), len(self.azimuths)))
        np.maximum.at(cover, (rows, columns), distance + lift)
        for _ in range(spread):
            padded = np.pad(cover, 1, mode="edge")
            tall, wide = cover.shape
            cover = np.max([padded[1 + a:1 + a + tall, 1 + b:1 + b + wide] for a in (-1, 0, 1) for b in (-1, 0, 1)], axis=0)
        return cover

    def _over_ears(self, points, ears):
        """Distance to the outside of the ears in every direction that meets one, and 0 elsewhere.

        A ray from the cranium centre meets the side of the head before the ear standing off it, so the skin
        alone would let strands pass through the ears.
        """
        require(ears.shape == (len(points),), "Ear weights must cover every vertex")
        rim = points[ears > 0.5]
        require(len(rim) > 50, "The ears are missing from the head correspondence")
        return self._laid(rim, EAR_CLEARANCE * self.scale, EAR_SPREAD, "the ears")

    def _over_eyes(self):
        """Distance to the shell EYE_CLEARANCE outside the eyes in every direction that meets it, and 0 elsewhere.

        Across the opening of the lids a ray from the cranium centre meets no skin, and takes a straight line between
        the lids above and below that passes through the eye; or it meets skin that lies inside the eye, the lining of
        the lids. On the skin alone, the fringe's tips lay inside the eyes (journal, 2026-11-21).
        """
        return np.max([self._laid(eye.shell(EYE_CLEARANCE * self.scale, EYE_SAMPLES), 0.0, EYE_SPREAD, f"the shell round the {side} eye")
                       for side, eye in self.eyes.items()], axis=0)

    def _round_eye(self, side):
        """The directions from the cranium centre the head is read in round the ``side`` eye, every EYE_CHECK_STEP
        degrees of azimuth and of elevation: all those whose rays pass within EYE_CLEARANCE of the eye. Every point of a
        ray that does not lies further than that from the eye. The cranium centre lies outside the eye and that clearance
        (``_bound``)."""
        eye = self.eyes[side]
        towards = eye.centre - self.centre
        distance = float(np.linalg.norm(towards))
        # Those rays lie within ``half`` of the eye's direction: within ``half`` of its elevation, and within ``wide`` of
        # its azimuth, which is ``half`` as it widens across at the steepest of those elevations and more than they span
        # (journal, 2026-11-21), but not past half a turn either way, which is all round the head: azimuths a turn apart
        # are one (``direction``). Near the top or the bottom of the table, or with the eye near the cranium centre, it
        # would go round the head many times over, and as the steepest elevation reaches either end it widens without
        # end: past it the rays are no band (journal, 2026-11-22). On the heads of styles G and H that elevation is 23.1
        # degrees below level (journal, 2026-11-22).
        half = math.asin(self._reach(eye) / distance)
        azimuth, elevation = angles(towards / distance)
        steepest = abs(float(elevation)) + half
        require(steepest < 0.5 * math.pi, f"The rays round the {side} eye reach {math.degrees(steepest):.1f} degrees from level, past the "
                                          "top or the bottom of the table")
        wide = min(half / math.cos(steepest), math.pi)
        step = math.radians(EYE_CHECK_STEP)
        across, up = np.meshgrid(azimuth + np.arange(-wide, wide + step, step), elevation + np.arange(-half, half + step, step))
        return direction(across.ravel(), up.ravel())

    def _keeps_off(self, side):
        """Refuses a table that comes nearer the ``side`` eye than EYE_CLEARANCE allows, read as ``radius`` reads it
        round the eye (``_round_eye``): between the directions of the table, where it is interpolated, as well as at
        them."""
        eye, clearance = self.eyes[side], EYE_CLEARANCE * self.scale
        least = float(eye.clearance(self.on_head(self._round_eye(side), 0.0)).min())
        where = f"come {1000.0 * least:.3f} mm from" if least >= 0.0 else f"pass {-1000.0 * least:.3f} mm into"
        require(least >= (1.0 - EYE_SHORTFALL) * clearance,
                f"Hair laid on the head would {where} the {side} eye, where it must keep {1000.0 * clearance:.2f} mm off it, "
                f"{100.0 * EYE_SHORTFALL:.0f}% less between the directions the head is measured in")

    def radius(self, directions):
        azimuth, elevation = angles(directions)
        i = _grid(elevation, self.elevations)
        j = _grid(azimuth, self.azimuths)
        i0 = np.clip(np.floor(i).astype(int), 0, len(self.elevations) - 2)
        j0 = np.clip(np.floor(j).astype(int), 0, len(self.azimuths) - 2)
        fi, fj = i - i0, j - j0
        t = self.table
        return ((1 - fi) * (1 - fj) * t[i0, j0] + (1 - fi) * fj * t[i0, j0 + 1]
                + fi * (1 - fj) * t[i0 + 1, j0] + fi * fj * t[i0 + 1, j0 + 1])

    def on_head(self, directions, lift):
        directions = unit(directions)
        return self.centre + (self.radius(directions) + lift)[..., None] * directions

    def outside(self, positions):
        """How far each of ``positions`` lies outside the head, along the ray from the cranium centre; negative inside.

        Over the head only: below the jaw each direction holds the nearest value its meridian measured, not the neck.
        """
        positions = np.asarray(positions, dtype=np.float64)
        require(positions.shape[-1:] == (3,) and bool(np.all(np.isfinite(positions))),
                "Points measured against the head must be finite and in three dimensions")
        offset = positions - self.centre
        distance = np.linalg.norm(offset, axis=-1)
        require(bool(np.all(distance > 0.0)), "A point at the cranium centre lies in no direction from it")
        return distance - self.radius(offset / distance[..., None])

    def clear_head(self, positions, margin, share, furthest, name):
        """``positions`` with every point that lies less than ``margin`` outside the head (``outside``) moved out along the
        ray from the cranium centre until it lies ``margin`` outside, and how far each one moved.

        The move puts back the few points of a strand set that were laid on the head and that something small, as a
        strand's frizz is, then carried into it. Where more than ``share`` of the points would have to move, or one of
        them further than ``furthest``, the set was not laid on the head, and it is refused rather than moved: moved, it
        would look as if it had been. ``name`` says what the points are, for the refusal.
        """
        for label, amount in (("margin", margin), ("share", share), ("furthest move", furthest)):
            require(math.isfinite(amount) and amount >= 0.0,
                    f"Points are moved back out of the head with a {label} that is finite and not negative, not {amount!r}")
        positions = np.asarray(positions, dtype=np.float64)
        need = np.maximum(margin - self.outside(positions), 0.0)
        moved = int(np.count_nonzero(need))
        require(moved <= share * need.size,
                f"{moved} of the {need.size} points of {name} lie less than {1000.0 * margin:.2f} mm outside the head, "
                f"{100.0 * moved / max(need.size, 1):.2f}% of them, where no more than {100.0 * share:.2f}% are moved back out of "
                "it: they were not laid on it")
        deepest = float(need.max(initial=0.0))
        where = f"{1000.0 * (margin - deepest):.2f} mm outside" if deepest <= margin else f"{1000.0 * (deepest - margin):.2f} mm inside"
        require(deepest <= furthest,
                f"A point of {name} lies {where} the head, {1000.0 * margin:.2f} mm being kept outside it: it would have to move "
                f"{1000.0 * deepest:.2f} mm, and no more than {1000.0 * furthest:.2f} mm is made up")
        offset = positions - self.centre
        return positions + (need / np.linalg.norm(offset, axis=-1))[..., None] * offset, need
