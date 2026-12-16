"""The heroine's props, in plain numpy: her black flute, her jian and its scabbard, and the silver pendant at her hip.

Each is built at life size, in metres, in a frame of its own, from the building blocks of ``lib/silverwork.py``;
``lib/ornaments.py`` makes the pieces into objects with their materials. In every frame +X is the wearer's left, -Y
her front and +Z up, as she would hold the prop up to show it, and what hangs, hangs straight down:

- the flute lies along X with the middle of its barrel at the origin, its holes facing -Y and its tail, with the
  tassel, towards +X, as in the approved study;
- the sword lies along X with its point towards -X and its hilt towards +X, its flats facing -Y and +Y and its edges
  up and down, as the turnaround sheet draws it; the origin is the middle of the guard's face, where the blade leaves
  the guard;
- the scabbard is made in the sword's frame: sheathed, the sword sits in it with the two frames as one;
- the pendant hangs from the origin, the middle of the wire of the hook it hangs by, its disc facing -Y.

Each prop names the frames the rig's sockets hold it by (plan, appendix B.5): ``socket_flute_L`` and
``socket_flute_waist`` on the flute, ``socket_sword_R`` on the sword and ``socket_scabbard`` on the scabbard. The
rig places a prop so that the socket's frame on the prop lies on the socket. The pendant hangs from the sash by its
hook and has none.

The flute keeps the approved study's design (``LiQingran/Character3D/Authoring/Accessories``, study 05): the size,
bore, holes and fittings of its manifest and build script, in under a fifth of its polygons. The sword, the scabbard
and the pendant follow the panel of props on the turnaround sheet (``Docs/Art/Characters/LiQingran``), the portrait
in which she holds the sword and wears the scabbard and the pendant (``li_qingran_portrait_1.jpg``), and the three
views of the turnaround. The references are only set beside the review renders; nothing is taken from their pixels.
"""
import math
from dataclasses import dataclass

import numpy as np

from .paths import require
from .silverwork import (AHEAD, FLAT, LEFT, UP, Drop, Finish, Mesh, Piece, Stroke, apart, band, budget, curl, drop, faces, finite,
                         flat, holds, lathe, loft, mirrored, oval, ring, sweep, untangled, well_formed)

SEED = 20261122
# Neighbouring faces of a prop that meet at more than this many degrees are shaded with a sharp edge between them: the
# ends of the fittings and the walls of the flute's holes meet the surfaces round them square, while the faces round
# the thinnest wire, six to a turn, meet at 60 and stay smooth, as do those round the guard's arms and strips, twelve to
# a turn, which meet at up to 57 across the top of the openwork's narrow strips, whether or not each face is cut into
# triangles along its diagonal.
CREASE = 65.0
# The blade's crease: every face of it is shaded flat, as the facets of a ground blade show (``Piece``).
FACETED = 0.0
# The budgets the plan sets (appendix B.4; journal, 2026-11-22, section 83), in triangles of the props' polygons. A
# tassel's threads are strands, which the runtime package turns into cards later, and are not counted, as the curves of
# the approved flute were not.
FLUTE_FACES = 6500
SWORD_FACES = 18000         # the sword and its scabbard together

# The heroine stands 1.665 m tall (plan, appendix B.1; journal, section 83, where her body is made to that height).
STATURE = 1.665
# A jian is cut to the one who carries it: held reversed in the hand of the hanging arm, the blade lying up the back of
# the forearm, its point reaches the ear (剑尖齐耳, the customary fitting). On a figure of the standard proportions of
# stature (Drillis and Contini, 1966, as Winter tabulates them in Biomechanics and Motor Control of Human Movement,
# fig. 4.1) the guard, resting on the top of the fist, lies at about the height of the wrist, 0.485 of stature, and the
# opening of the ear, level with the lower rims of the eyes, about 18 mm below the eyes' 0.936, at 0.925 of it. The blade,
# from the guard to the point, is the difference: 0.733 m.
BLADE_LENGTH = (0.925 - 0.485) * STATURE


@dataclass(frozen=True)
class Socket:
    """A frame the rig holds a prop by, in the prop's own frame: the point ``origin`` and the socket's axes there, the
    columns of ``axes``: x along the prop towards its far end (the flute's tail, the sword's point, the scabbard's tip),
    z up in the prop's frame, and y square to both, so that the three turn as X, Y and Z do."""
    origin: np.ndarray
    axes: np.ndarray

    @staticmethod
    def along(origin, far):
        """The socket at ``origin``, one finite point, whose x points along ``far``, a unit vector square to +Z."""
        origin, far = np.asarray(origin, dtype=np.float64), np.asarray(far, dtype=np.float64)
        require(origin.shape == (3,) and bool(np.isfinite(origin).all()), "A socket's origin must be one finite point")
        require(abs(float(far @ UP)) < 1e-12 and abs(float(np.linalg.norm(far)) - 1.0) < 1e-12,
                "A socket's x runs along its prop, level in the prop's frame")
        return Socket(origin, np.stack([far, np.cross(UP, far), UP], axis=1))

    @property
    def matrix(self):
        """The 4 x 4 transform from the socket's frame to the prop's."""
        result = np.eye(4)
        result[:3, :3], result[:3, 3] = self.axes, self.origin
        return result


@dataclass(frozen=True)
class Prop:
    """One prop: its pieces in its own frame, ``{name: Piece}``, and the frames the rig's sockets hold it by,
    ``{socket name: Socket}``."""
    pieces: dict
    sockets: dict


@dataclass(frozen=True)
class Hole:
    """A hole drilled through the flute's wall towards -Y: where it lies along the barrel, its radius across the barrel,
    and how many times longer it is along the barrel than across."""
    name: str
    along: float
    radius: float
    elongation: float = 1.0

    def __post_init__(self):
        require(isinstance(self.name, str) and self.name != ""
                and all(finite(size) for size in (self.along, self.radius, self.elongation)),
                "A hole of the flute needs a name, and a finite place, radius and elongation")


@dataclass(frozen=True)
class FluteStyle:
    """The black flute, 黑笛. Lengths are metres, along the barrel from its middle towards the tail. The sizes are the
    approved study's: those its manifest lists, and the fittings, which it does not, from ``create_black_flute_study.py``.
    The polygons are this module's own: the study spent 34,350 triangles, the budget is 6,500."""
    length: float = 0.620               # of the barrel; manifest, estimated_barrel_length_m
    radius: float = 0.010               # outside; manifest, estimated_outer_diameter_m, halved
    bore: float = 0.0065                # manifest, estimated_bore_diameter_m, halved
    # The manifest's openings: the blowing hole, longer along the barrel, the membrane hole and six finger holes.
    holes: tuple[Hole, ...] = (Hole("BlowingOpening", -0.236, 0.0034, 1.2), Hole("MembraneOpening", -0.174, 0.0032),
                               *(Hole(f"FingerOpening_{index + 1:02d}", along, 0.0030)
                                 for index, along in enumerate((-0.072, -0.030, 0.012, 0.054, 0.096, 0.138))))
    # The polygons, chosen to keep the flute inside its budget (own design choices): points round the barrel's outside
    # and its fittings, where the study had 96 and 64, and round the bore, which shows only through the holes and at the
    # ends; how far along the barrel either side of a hole its polygons are drawn round it, a little more than the largest
    # hole's reach; and the longest the polygons along the barrel's back may run.
    sides: int = 24
    bore_sides: int = 16
    patch: float = 0.006
    span: float = 0.080
    # The script's HeadFerrule and TailFerrule: silver sleeves from the inside of the bore to a little outside the
    # barrel, which reach 3 mm past its head and 4 mm past its tail; and on each, two raised rims (FerruleEdge_01 to
    # _04), 0.9 mm wide. The script's sleeves begin at 6.4 mm, inside the faces of its bore of 96 sides; here the bore has
    # sixteen, whose faces lie 6.375 mm from the axis, and the sleeves begin at 6.3 mm, inside them (own design choice).
    ferrules: tuple[tuple[float, float], ...] = ((-0.313, -0.296), (0.297, 0.314))
    ferrule_radii: tuple[float, float] = (0.0063, 0.0107)
    rims: tuple[tuple[float, float], ...] = ((-0.3115, -0.2975), (0.2985, 0.3125))
    rim_width: float = 0.0009
    rim_radius: float = 0.01095
    # The script's seven SilverBand rings, 2.5 mm wide, sunk 0.15 mm into the lacquer and standing 0.35 mm out of it.
    bands: tuple[float, ...] = (-0.252, -0.201, -0.124, -0.051, 0.033, 0.117, 0.207)
    band_width: float = 0.0025
    band_radii: tuple[float, float] = (0.00985, 0.01035)
    # The script's TasselEyelet: a ring standing in the plane of the barrel's axis and up, its centre past the tail and
    # below the axis, soldered into the tail ferrule's end.
    eyelet: tuple[float, float] = (0.318, -0.008)
    eyelet_radius: float = 0.0042
    eyelet_wire: float = 0.00075
    # The teal tassel on a bead, as the panel of props draws it beside the barrel's end, measured against the barrel's
    # width: from the eyelet a silver link and a small silver bead on a pin, about 15 mm of silver with the eyelet; a teal
    # bead 8.5 mm across; a small silver cap, and the tassel, 7 mm across just under it. Here the link goes round the
    # eyelet's wire in a wire a little thinner, and the silver bead is 3.2 mm across; the bead is 8.8 mm, the cap 6.8 mm
    # and the bundle under it 5.8 mm, inside it; and the bundle spreads to 20 mm at its ends, in 700 threads 0.2 mm thick,
    # enough to read as a full bundle (own design choices). The panel draws the flute fatter for its length than the
    # study's, so its tassel measures 96 mm against the barrel's width but 163 mm against the flute's length: it is
    # 130 mm here, between the two (own design choice). Below the bead the panel draws a silver spacer and a second teal
    # bead; this one bead stands for both.
    tassel: Drop = Drop(ring=0.0022, rings=1, wire=0.0006, gap=0.003, spacer=0.0016, bead=0.0044, cap=0.0034, tassel=0.130,
                        tassel_top=0.0029, tassel_end=0.0100, threads=700, thread=0.00010)
    wire_step: float = 0.0011           # between the points along the eyelet's and the link's wire (own design choice)
    # Where the rig's sockets hold the flute (own design choices): the left hand covers the three finger holes nearest the
    # blowing hole and is held by the middle one; tucked into the sash, it is held by the middle of the barrel.
    left_hand: float = -0.030
    waist: float = 0.0

    def __post_init__(self):
        well_formed(self, "flute")


@dataclass(frozen=True)
class SwordStyle:
    """The jian, 剑: a straight, double-edged blade, an openwork silver guard, a black grip bound in ridges and a silver
    pommel with a ring, from which a tassel hangs. Lengths are metres, along the sword from the guard's face towards the
    pommel (+X) or across it.

    The panel of props draws the blade a little wider than the grip, 16 pixels to 13, and the grip about twice the
    breadth of the hand that holds it in the portrait; the grip is sized to her hand and the rest from it.
    """
    blade: float = BLADE_LENGTH
    width: float = 0.032                # of the blade at the guard: 16/13 of the grip's 26 mm, as the panel draws them
    point_width: float = 0.025          # where the point begins: the panel's blade narrows by a fifth
    point: float = 0.048                # length of the point, a little under twice its width, as the panel draws it
    # The blade's section at the guard: half its thickness along its ridge, a jian's usual 7 mm; the width of the edge's
    # bevel, the light line along each edge in the panel; and half the blade's thickness where the bevel meets the face,
    # which grinds the edge to about 26 degrees, a sword's usual edge. Down the blade the section keeps its shape and
    # narrows with the width, so that it is 5.5 mm thick where the point begins, as a jian thins towards its point, and
    # every long face of the blade is flat.
    ridge: float = 0.0035
    bevel: float = 0.0035
    bevel_ridge: float = 0.0008
    root: float = 0.008                 # how far the blade reaches into the guard's block, past its middle (own design choice)
    # The guard, 剑格, all of silver, as the panel draws it: a block round the blade's root with a boss on either flat;
    # from either side of the block an arm that sweeps out and round towards the point, thick where it leaves the block
    # and thinning into a scroll at its end; and openwork on the blade below the block, domed over it, that comes to a
    # point on the ridge. The panel draws the arms across 3.3 times the grip's width, its cord included, 71 pixels to
    # 21.7; here they span 95.5 mm, 3.3 times the grip's 28.9 mm across its cord. Sheathed, the openwork goes into the
    # scabbard's widened mouth with the blade, and the block's face meets the throat.
    # The block: its length along the sword; and half its width and thickness, which cover the scabbard's throat with a
    # little to spare, its flats a millimetre proud of the ferrule's, which is set into its end (own design choices).
    block: tuple[float, float, float] = (0.014, 0.0235, 0.0140)
    # Half its width at five places evenly along it, as shares of ``block``'s: full at its face and narrowing towards
    # the grip, as the panel draws it; and its sides are flat but for their rounded corners, as a cast block's are (own
    # design choice).
    block_taper: tuple[float, ...] = (1.0, 0.98, 0.92, 0.82, 0.70)
    block_squareness: float = 3.0
    # The boss on either flat, where the panel draws a round knot at the middle of the guard: its radius and how far it
    # stands out; and its profile, a low dome, as radii, shares of the boss's, at shares of its height, half of which is
    # sunk into the block (own design choices).
    boss: tuple[float, float] = (0.0055, 0.0018)
    boss_profile: tuple[tuple[float, ...], tuple[float, ...]] = ((0.0, 0.45, 0.8, 1.0), (1.0, 0.9, 0.65, 0.3))
    # Each arm: where along the block it leaves its side, its length, how far it turns towards the point (degrees) and
    # how much harder it winds at its end, as the panel's arms sweep round into scrolls, drawn by eye after it, the
    # length to span the panel's 3.3 widths of the grip. The panel draws each arm as open work about half the grip's
    # width across where it leaves the guard and a third at its neck, 7 pixels to the grip's 22, before its scroll. Here
    # it is solid, and so a little narrower: its width in the plane of the edges 11 mm where it leaves the block and
    # 5.5 mm at its end, thinning evenly between; its thickness across the flats, which the panel does not show, more
    # than its width at the block, as cast work in the round is, and half the block's; its section a rounded oval; and
    # its root's corners sunk into the block's rounded side (own design choices).
    arm: tuple[float, float, float, float] = (0.006, 0.045, -220.0, 3.0)
    arm_width: tuple[float, float] = (0.011, 0.0055)
    arm_thickness: tuple[float, float] = (0.014, 0.0075)
    arm_squareness: float = 2.2
    arm_root: float = 0.0015
    # The openwork: a strip down the ridge, and on either side an outline from the block's face, over the blade near its
    # edge and in to the point on the ridge, with two scrolls inside it: one that winds in from beside the ridge below
    # the block, and one below it. The panel draws it reaching down the blade about one and a half times the grip's
    # width. Where the outline begins, and the point it is drawn towards, across the blade and along it, are drawn by eye
    # after the panel.
    langet: float = 0.044
    outline: tuple[tuple[float, float], tuple[float, float]] = ((0.0155, 0.0), (0.0170, -0.018))
    # Each scroll: where it begins, across and along, its heading, length, turn (degrees) and how much harder it winds
    # at its end, drawn by eye after the panel, which draws two on either side of the ridge: the first springs from the
    # block's face beside the strip down the ridge and winds round into an eye, the second, below it, hooks back towards
    # the ridge. Both lie inside the outline, and every strip keeps ``lace_gap`` clear of every other, its mirror image
    # included, but where the outline's two halves meet at the point: a gap that reads as open work at arm's length
    # between strips ``lace`` wide (own design choice).
    scrolls: tuple[tuple[float, float, float, float, float, float], ...] = ((0.0043, 0.0005, -100.0, 0.0188, 320.0, 1.5),
                                                                            (0.0067, -0.0196, -229.0, 0.0116, -207.0, 1.9))
    spine: float = 0.030                        # how far the strip down the ridge reaches, by eye after the panel
    spine_root: float = 0.00075                 # and how far up into the block it begins, hiding its end (own design choice)
    lace: float = 0.0022                        # width of the openwork's strips, about 2 mm in the panel
    lace_gap: float = 0.0015
    # The strips rise over the plane of the edges to a dome: half its width, half its thickness at the ridge, and its
    # squareness, no squarer than the scabbard's section, whose mouth is hollowed round the dome and refuses a squarer
    # one. Each point of a strip stands as high as the dome at the strip's outer edge, so that the openwork is thickest
    # down the ridge and thins towards the edges, as cast work laid over a blade is, and at least ``proud`` above the
    # blade's face under it. Its strips are a little flat-topped, as cast strips are. The dome reaches 0.8 mm past the
    # openwork's outer edges and stands 0.7 mm higher than the least that keeps every strip ``proud`` of the blade (own
    # design choices).
    dome: tuple[float, float, float] = (0.0175, 0.0050, 2.3)
    proud: float = 0.0008
    lace_squareness: float = 3.5
    # The grip, 剑柄: a ferrule, then black lacquered cord, then the pommel's collar. Oval, wider across the edges than
    # across the flats, a comfortable 26 by 23 mm in a woman's hand; 150 mm long, two of her hands' breadths; its core an
    # ellipse, a little fuller at its middle to fill the hand (own design choices, sized to her hand). The panel draws
    # the ferrule about a quarter of the grip's width long, 5 pixels to its 22, and the collar, where it meets the
    # pommel's crown, about a fifth.
    ferrule: float = 0.006
    grip: float = 0.150
    grip_half: tuple[float, float] = (0.0130, 0.0115)
    grip_squareness: float = 2.0
    grip_swell: float = 0.03
    # The cord is wound round the grip in nine turns, as the panel draws it, as a helix: each turn a rounded ridge that
    # stands this share of the grip's half-width and half-thickness out of the groove between it and the next, about a
    # millimetre (own design choice).
    turns: int = 9
    cord_height: float = 0.08
    collar: float = 0.005
    # The ferrule and the collar: half their width and thickness, a little broader than the grip, as the panel draws
    # them, and a little squarer than its oval, as cast fittings are (own design choice).
    collar_half: tuple[float, float] = (0.0145, 0.0130)
    collar_squareness: float = 2.5
    # Where two parts of the hilt meet end to end as separate solids, each reaches ``seam`` into the other, so that no
    # gap shows between them from any side; and where a part is set into the end of a broader one, as the ferrule into the
    # guard's block, the pommel's bulb into the collar and its knob into the bulb, its sides keep at least ``step_in`` in
    # from the broader one's, so that the joint shows as a step and no face of the one lies on a face of the other, which
    # a renderer draws as a black seam (own design choices).
    seam: float = 0.0005
    step_in: float = 0.0005
    # The pommel, 剑首: a silver bulb, a knob at its end, and through the knob the ring of the portrait.
    # The pommel flares out from the collar to a crown about one and a half times the grip's width, as the panel draws
    # it, and rounds off to the knob: its length, and its radii evenly along it. Its foot, inside the collar's end, keeps
    # ``step_in`` in from the collar's flats, and flares out past it (own design choice).
    pommel: tuple[float, tuple[float, ...]] = (0.032, (0.0123, 0.0134, 0.0142, 0.0154, 0.0168, 0.0178, 0.0182, 0.0176, 0.0155, 0.0110))
    # The knob, a short drum rounded off at its end: its length and radius, and its profile as shares of both (own
    # design choices).
    knob: tuple[float, float] = (0.008, 0.0045)
    knob_profile: tuple[tuple[float, ...], tuple[float, ...]] = ((0.0, 0.6, 1.0), (1.0, 1.0, 0.75))
    # The ring, measured in the portrait against the grip, 49 pixels across: 67 pixels across outside, as wide as the
    # pommel's crown, of wire 7 pixels thick. Its radius to the wire's middle, and the wire's.
    ring: tuple[float, float] = (0.016, 0.0018)
    # The portrait's tassel, measured against the grip as the ring is: from the ring a silver link about 11 mm long, a
    # silver pin 36 mm long, a silver knob 6 mm across, a teal bead 13 mm across, half the grip's width, and the teal
    # tassel, 5 mm across under the bead, spreading to about 20 mm, and 95 mm long. Here the link is round, 8 mm across,
    # of wire 1.6 mm thick, round the ring's wire; the pin, which ``drop`` makes thinner than the link's wire, is thinner
    # than the portrait's; and the cap under the bead, which the portrait hides, is 6.2 mm across, with the bundle inside
    # it; 800 threads 0.2 mm thick fill it (own design choices).
    tassel: Drop = Drop(ring=0.0040, rings=1, wire=0.0008, gap=0.036, spacer=0.0029, bead=0.0065, cap=0.0031, tassel=0.095,
                        tassel_top=0.0026, tassel_end=0.0095, threads=800, thread=0.00010)
    # The polygons, chosen to keep the sword with its scabbard inside their budget (own design choices): sides round the
    # hilt's sections, a multiple of four so that they touch their ovals at the middles of the flats, where the block's
    # bosses are set, and of the edges; points round the grip, the guard's arms and its strips; between the points along
    # the openwork, the arms and the link's wire; and between those round the pommel's ring. Round the openwork's narrow
    # strips, eight points would leave two faces meeting at 90 degrees along the top of each strip, past ``CREASE``, and
    # the strip would show a ridge there; twelve keep every face within 57 degrees of the next, and the arms have as many.
    # The grip has as many sections to every turn of its cord as points round it, so that every line of its polygons runs
    # over the top of each ridge of the cord and down to the bottom of each groove.
    sides: int = 16
    grip_sides: int = 12
    arm_sides: int = 12
    lace_sides: int = 12
    step: float = 0.0012
    ring_step: float = 0.002

    def __post_init__(self):
        well_formed(self, "sword")


@dataclass(frozen=True)
class ScabbardStyle:
    """The scabbard, 剑鞘: black lacquer over a hollow that follows the blade, a silver throat, below it a teal cord
    bound in diamonds, a silver locket with a ring to hang it by and a small tassel, and a silver chape over the tip, as
    the portrait shows it. Lengths are metres, along the sword's frame or out from the hollow. The portrait draws the
    scabbard 53 pixels across where its cord is wound, 40 mm here: the cord is measured against that width, and the
    fittings, too small there to measure, are judged by eye against it."""
    # A wooden core cut 1 mm clear of the blade all round, so that the blade slides in without its edges bearing on the
    # wood, and a wall of wood and lacquer 3.5 mm thick, which makes the scabbard 39 to 40 mm across and 16 mm through
    # beside the blade, where most of its cord is wound, no broader there than the portrait draws it; round the pocket for
    # the guard's openwork below the mouth it is 44 mm across and 19 mm through (own design choices). Both are kept across
    # the edges and the flats of every section square to the sword. Between them the hollow and the outside, ovals of
    # different shapes, come nearer: the wall is 3.2 mm at the flanks; and down the point, where the hollow's faces slope
    # in to it, the blade's edges come 0.98 mm from the hollow, measured square to its faces.
    clearance: float = 0.0010
    wall: float = 0.0035
    squareness: float = 2.3             # of its oval section: a little flatter at the sides than an ellipse, as drawn
    gap: float = 0.0010                 # between the guard's face and the throat, sheathed (own design choice)
    # Down the mouth the hollow is fitted round the guard's openwork: its dome, wider and thicker by ``room`` than the
    # dome, as far down as the openwork reaches; then it narrows to the blade's over ``flare``. Growing both half-axes is
    # not an even offset: the dome's flanks come within 1.006 mm of the pocket. The openwork keeps off the flanks, and
    # every point of it is checked to keep the clearance (``_Sheath``): with this room the nearest comes 1.104 mm from
    # the pocket, a tenth of a millimetre more than the blade has (own design choices).
    room: float = 0.0011
    flare: float = 0.025
    # How far the hollow runs on past the blade's point to its flat end, more than the clearance, so that the point never
    # bears on the end (own design choice).
    depth: float = 0.003
    # Below where the blade's point begins the outside narrows less than the blade: where the point ends it keeps this
    # share of its width, and past it it rounds off over ``end``, so that the scabbard ends broad and rounded, as the
    # portrait draws it. The rounded end has sections at these shares of ``end`` past the point, from its apex back,
    # closer together towards the apex, where it turns fastest (own design choice).
    tip: float = 0.65
    end: float = 0.012
    end_sections: tuple[float, ...] = (0.9, 0.7, 0.45, 0.2)
    # Sides round its sections, as round the flute's barrel, a multiple of four so that they touch their ovals at the
    # middles of the flats and the edges, where the hanger and the bail stand (own design choice).
    sides: int = 24
    throat: float = 0.022               # length of the silver throat, about half the scabbard's width, by eye
    # The fittings are of sheet silver (own design choices): how far the throat's lip stands over the lacquer's end, how
    # far the fittings stand out of the lacquer and how far into it they reach; how far the rims of the throat and the
    # locket stand out of the fittings, and the bead round the locket's middle; how far up from the throat's lower edge
    # the top of its rim runs, and where the rim's slope meets the throat; how far in from each end of the locket a rim's
    # top lies, half the length of its foot; and how far either side of the locket's middle the foot of its bead reaches.
    lip: float = 0.0006
    raise_: float = 0.0006
    sink: float = 0.0005
    rim_rise: float = 0.0007
    bead_rise: float = 0.0010
    throat_rim: tuple[float, float] = (0.002, 0.003)
    locket_rim: float = 0.0015
    locket_bead: float = 0.003
    # The portrait's cord begins just below the throat and runs about four times the scabbard's width down it, 217
    # pixels, in five diamonds on each face, each about half the scabbard's width long and across: where it begins, its
    # length, and the diamonds' number, half-length and half-width, this as a share of the face's half-round.
    wrap: tuple[float, float] = (0.004, 0.160)
    diamonds: int = 5
    diamond: tuple[float, float] = (0.010, 0.30)
    diamond_sides: int = 16             # points round each diamond, as many along each side (own design choice)
    cord: float = 0.0009                # how far the cord stands out of the lacquer: 1.4 mm thick, a third sunk (own design choice)
    locket: tuple[float, float] = (0.006, 0.030)      # where the locket begins below the cord, and its length, by eye
    hanger: tuple[float, float] = (0.0055, 0.0012)    # the ring on its upper edge it hangs by: radius, and the wire's (own design choice)
    bail: tuple[float, float] = (0.0020, 0.0005)      # the small ring on its lower edge the tassel hangs from (own design choice)
    chape: float = 0.055                # how far the silver chape reaches up from the end, a third more than the width, by eye
    # The portrait ties two short teal cords to the fitting below the cord, each knotted at its top, the longer about
    # 1.7 times the scabbard's width long, 70 mm. Here one tassel on a bead stands for them: the bead 8 mm across, a
    # little smaller than the knots; the tassel 70 mm long, 4.4 mm across under its cap and spreading to 12 mm, as the
    # portrait's longer cord does; and the link, the pin, the silver bead and the cap sized by eye beside the bail, and
    # the bundle filled with 400 threads 0.18 mm thick (own design choices).
    tassel: Drop = Drop(ring=0.0018, rings=1, wire=0.0005, gap=0.002, spacer=0.0012, bead=0.0040, cap=0.0026, tassel=0.070,
                        tassel_top=0.0022, tassel_end=0.0060, threads=400, thread=0.00009)
    step: float = 0.0012                # between the points along the rings' wire, as on the sword (own design choice)

    def __post_init__(self):
        well_formed(self, "scabbard")


@dataclass(frozen=True)
class PendantStyle:
    """The pendant at her left hip, 玉佩: a silver disc with a raised rim and a scroll relief round a boss, hung on a short
    chain from a hook over the sash, with a silver bead and a grey silk tassel below, as the three views and the portrait
    draw it. In the front view, where she stands 875 pixels tall, the disc is 18 pixels across, the chain about 50 long,
    the bead 5 and the tassel 48. Lengths are metres. Those views are too small to show the chain's links or the
    relief: their sizes are judged by eye against the portrait, beside the disc."""
    # The hook it hangs by over the sash, a link a little wider than the chain's, of thicker wire: half its width, its
    # straight sides and its wire (own design choices).
    hook: tuple[float, float, float] = (0.0035, 0.006, 0.0007)
    # Five links of 16 mm, which with the hook and the bail make the chain 90 mm from the hook's top to the disc, near
    # the front view's 50 pixels, 95 mm: each link's straight sides, the radius of its round ends and its wire; and the
    # steps round each half circle of a link or the hook, an even number, so that a point lies at its top and its bottom
    # (own design choice).
    links: int = 5
    link: tuple[float, float, float] = (0.010, 0.0030, 0.0006)
    link_steps: int = 8
    bail: tuple[float, float] = (0.0018, 0.0005)              # the rings soldered to the top and the bottom of the disc (own design choice)
    disc: tuple[float, float] = (0.0175, 0.0045)              # radius and thickness: 35 mm across, the front view's 18 pixels
    # The disc's edge is rounded: its radii, as shares of the disc's, at shares of half its thickness from its middle
    # (own design choice).
    edge: tuple[tuple[float, ...], tuple[float, ...]] = ((-1.0, -0.75, -0.35, 0.0, 0.35, 0.75, 1.0),
                                                         (0.955, 0.99, 1.0, 1.0, 1.0, 0.99, 0.955))
    # The raised rim on its face, in from the edge, its width and its height, by eye after the portrait; the bevel round
    # the rim's top edges; and how far the relief reaches into the disc's face, so no seam shows (own design choices).
    rim: tuple[float, float, float] = (0.0012, 0.0020, 0.0007)
    bevel: float = 0.0003
    sunk: float = 0.0003
    boss: tuple[float, float] = (0.0032, 0.0012)              # radius and height of the boss in the middle, by eye after the portrait
    # The boss is a low dome: its radii, as shares of the boss's, at shares of its height; with more points round it
    # than the scrolls have, as it is the brightest part of the relief (own design choices).
    boss_profile: tuple[tuple[float, ...], tuple[float, ...]] = ((0.0, 0.3, 0.6, 0.85, 1.0), (1.0, 0.97, 0.85, 0.6, 0.3))
    boss_sides: int = 24
    # Four scrolls round the boss, one on each diagonal of the disc: each springs from under the boss, its cut end hidden
    # inside it, at a distance from its middle, along a heading from the outward line (degrees), runs a length and winds
    # by an angle with the power ``tighten``; drawn by eye after the portrait's disc. They reach 12.1 mm out, and each
    # keeps ``relief_gap`` clear of every other and of the rim, whose inner edge lies 14.2 mm out at the middles of its
    # sides (own design choice).
    scroll: tuple[float, float, float, float, float] = (0.0023, 15.0, 0.022, 300.0, 1.6)
    strip: tuple[float, float] = (0.0013, 0.0010)             # width and thickness of the relief's strips, by eye after the portrait
    relief_gap: float = 0.0015
    # The front view draws the bead 5 pixels across, 9.5 mm, and the tassel 48 pixels long, 91 mm; judged beside the
    # disc, the bead here is a little smaller, 8 mm across, and the tassel with its cap 85 to 89 mm long. The link, the
    # pin, the silver bead and the cap are sized by eye beside the bail, and the bundle is 5.8 mm across under the cap,
    # spreading to 21 mm, in 900 threads 0.18 mm thick (own design choices).
    tassel: Drop = Drop(ring=0.0016, rings=1, wire=0.00045, gap=0.002, spacer=0.0014, bead=0.0040, cap=0.0034, tassel=0.085,
                        tassel_top=0.0029, tassel_end=0.0105, threads=900, thread=0.00009)
    # The polygons (own design choices): points round the disc, round the wire of the chain and the relief's strips, and
    # between the points along the scrolls and the drop's ring.
    sides: int = 32
    wire_sides: int = 6
    step: float = 0.0009

    def __post_init__(self):
        well_formed(self, "pendant")


# ------------------------------------------------------------------------------------------------- sections and strokes

def _round_oval(squareness, sides):
    """The polygon drawn round the unit oval of ``squareness`` (``oval``), whose sides touch it at ``sides`` points evenly
    spaced in angle round it, the first at the end of its first half-axis. Returns each side's line, the points ``u``,
    as shares of the oval's half-axes, where ``g @ u`` is 1 for its row ``g`` of the first array; and each corner, as such
    shares, where one side meets the next, anticlockwise from the first side. A convex oval, of a squareness past one,
    lies wholly inside the polygon."""
    require(squareness > 1.0 and sides >= 3, "A polygon drawn round an oval needs a convex oval and three sides or more")
    across, through = oval(2.0 * math.pi * np.arange(sides) / sides, squareness)
    # The line that touches the oval |u|^s + |v|^s = 1 at (u, v) is (sign(u) |u|^(s - 1), sign(v) |v|^(s - 1)) @ u = 1.
    lines = np.stack([np.sign(across) * np.abs(across) ** (squareness - 1.0),
                      np.sign(through) * np.abs(through) ** (squareness - 1.0)], axis=1)
    following = np.roll(lines, -1, axis=0)
    determinant = lines[:, 0] * following[:, 1] - lines[:, 1] * following[:, 0]
    corners = np.stack([following[:, 1] - lines[:, 1], lines[:, 0] - following[:, 0]], axis=1) / determinant[:, None]
    return lines, corners


def _section(along, half_width, half_thickness, squareness, sides):
    """A section round the sword's axis ``along`` it, of a fitting of the hilt or of the scabbard: the polygon drawn round
    an oval ``half_width`` across the edges (Z) and ``half_thickness`` across the flats (Y), flatter at its sides as
    ``squareness`` grows past 2, whose ``sides`` sides touch the oval at points evenly spaced round it from the middle of
    the front flat (-Y); anticlockwise as seen looking towards the pommel. It holds the whole oval, so that what keeps
    clear inside the oval keeps clear inside it, and its sides lie where ``_inside`` measures them. Half-sizes of
    nought or less would draw it flat or inside out, and ``_inside`` measures it the same either way."""
    require(0.0 < half_width < math.inf and 0.0 < half_thickness < math.inf,
            "A section of a fitting or of the scabbard needs a finite, positive width and thickness")
    _, corners = _round_oval(squareness, sides)
    return np.stack([np.full(sides, along), -half_thickness * corners[:, 0], half_width * corners[:, 1]], axis=1)


def _inside(points, half_width, half_thickness, squareness, sides):
    """How far inside the section ``_section`` draws round the oval of ``half_width`` and ``half_thickness``, given for
    each point or once for all, each of ``points`` (P, 2) across the flats (Y) and the edges (Z) lies: the least of its
    distances to the lines of the polygon's sides. Inside the polygon that is its distance to the polygon; outside it is
    negative, and no further from nought than the point is from the polygon."""
    lines, _ = _round_oval(squareness, sides)
    half_width = np.broadcast_to(np.asarray(half_width, dtype=np.float64), (len(points),))[:, None]
    half_thickness = np.broadcast_to(np.asarray(half_thickness, dtype=np.float64), (len(points),))[:, None]
    require(bool(np.all((0.0 < half_width) & (half_width < math.inf) & (0.0 < half_thickness) & (half_thickness < math.inf))),
            "A section of a fitting or of the scabbard needs a finite, positive width and thickness")
    # The line of each side through the points (y, z) where lines @ (-y / half_thickness, z / half_width) = 1, as the
    # (y, z) it is square to.
    square_y, square_z = -lines[None, :, 0] / half_thickness, lines[None, :, 1] / half_width
    return ((1.0 - square_y * points[:, :1] - square_z * points[:, 1:]) / np.hypot(square_y, square_z)).min(axis=1)


def _oval_reach(share, squareness):
    """How far the unit oval of ``squareness`` (``oval``) reaches along one half-axis at ``share``, from nought to one, of
    the other."""
    require(squareness > 0.0, "An oval's squareness must be positive")
    return (1.0 - np.asarray(share, dtype=np.float64) ** squareness) ** (1.0 / squareness)


def _dome(profile, what):
    """The heights and the radii of ``profile``, that of ``what``, a boss, as shares of its height and of its radius,
    refused unless it is a dome: as wide as its radius at its foot and from there to its top, where it is still round,
    its radii shrinking ever faster as it rises. The guard's flats and the pendant's scrolls rely on that
    (``guard_block``, ``_hidden_in_the_boss``)."""
    heights, radii = (np.asarray(shares, dtype=np.float64) for shares in profile)
    dome = f"{what} is a dome, as wide as its radius at its foot and shrinking ever faster as it rises"
    require(heights.ndim == 1 and heights.shape == radii.shape and len(heights) >= 2 and heights[0] == 0.0 and heights[-1] == 1.0
            and bool(np.all(np.diff(heights) > 0.0)) and radii[0] == 1.0 and radii[-1] > 0.0, dome)
    slopes = np.diff(radii) / np.diff(heights)
    require(bool(np.all(slopes < 0.0) and np.all(np.diff(slopes) <= 0.0)), dome)
    return heights, radii


# ---------------------------------------------------------------------------------------------------------------- flute

def _zip(lower, upper):
    """Triangles joining two rows of points, each a list of (position, vertex) in order of position, from the first to
    the last of both: wound as polygons are on the barrel's outside, ``lower`` at the smaller angle round it."""
    triangles, i, k = [], 0, 0
    while i < len(lower) - 1 or k < len(upper) - 1:
        if k == len(upper) - 1 or (i < len(lower) - 1 and lower[i + 1][0] <= upper[k + 1][0]):
            triangles.append((lower[i][1], lower[i + 1][1], upper[k][1]))
            i += 1
        else:
            triangles.append((lower[i][1], upper[k + 1][1], upper[k][1]))
            k += 1
    return triangles


class _Polygons:
    """Points and the polygons on them, gathered as a mesh is built."""

    def __init__(self):
        self.points, self.polygons = [], []

    def add(self, point):
        self.points.append(np.asarray(point, dtype=np.float64))
        return len(self.points) - 1

    def mesh(self):
        loops = np.array([vertex for polygon in self.polygons for vertex in polygon], dtype=np.int64)
        starts = np.cumsum([0] + [len(polygon) for polygon in self.polygons[:-1]]).astype(np.int64)
        return Mesh(np.array(self.points), loops, starts)


# The corners of the polygons round a hole, in order anticlockwise from the middle of its side towards the tail: along
# the barrel and round it, as shares of how far the polygons drawn round the hole reach either way.
_ROUND_HOLE = ((1.0, 0.0), (1.0, 0.5), (1.0, 1.0), (0.5, 1.0), (0.0, 1.0), (-0.5, 1.0), (-1.0, 1.0), (-1.0, 0.5),
               (-1.0, 0.0), (-1.0, -0.5), (-1.0, -1.0), (-0.5, -1.0), (0.0, -1.0), (0.5, -1.0), (1.0, -1.0), (1.0, -0.5))


def _wall(built, radius, sides, style, inside):
    """One face of the barrel's wall, the cylinder of ``radius`` about X, ``sides`` points round, with the holes cut out
    of it; ``inside`` is the bore's, whose polygons face the axis. Angles round the barrel are measured from -Y, the
    holes' side, towards +Z.

    Two lines round the barrel either side of the holes' side, and the lines across it at every hole, carry the points
    the polygons round the holes are drawn from; the rest of the barrel has lines across it no further than ``span``
    apart, and two strips of triangles join the two. Returns, for every hole, the points of its rim in the order of
    ``_ROUND_HOLE``, and the points round each end of the barrel, in order of angle."""
    require(sides >= 6, "The flute's barrel needs six points round it or more: five along its holes' side and one round its back")
    require(style.span > 0.0, "The polygons along the flute's back need a length")
    require(len(style.holes) >= 1, "The flute's barrel needs one opening or more")
    half = 0.5 * style.length
    step = 2.0 * math.pi / sides
    reach = 2 * step                    # how far round the barrel the polygons round a hole reach either way
    for hole in style.holes:
        require(hole.radius > 0.0 and hole.elongation > 0.0, f"The flute's {hole.name} needs a radius and an elongation")
        require(hole.radius * hole.elongation < style.patch * (1.0 - 1e-6) and hole.radius < radius * math.sin(reach) * (1.0 - 1e-6),
                f"The flute's {hole.name} is too large for the polygons drawn round it")
    centres = sorted(hole.along for hole in style.holes)
    require(all(b - a > 2.0 * style.patch for a, b in zip(centres, centres[1:])) and -half + style.patch < centres[0]
            and centres[-1] < half - style.patch, "The flute's holes lie too close to one another or to its ends")
    front = sorted({-half, half} | {hole.along + share * style.patch for hole in style.holes for share in (-1.0, -0.5, 0.0, 0.5, 1.0)})
    back = list(np.linspace(-half, half, int(math.ceil(style.length / style.span)) + 1))

    def drilled(along):
        """Whether ``along`` lies strictly inside the stretch of the barrel drawn round a hole."""
        return any(abs(along - hole.along) < style.patch * (1.0 - 1e-9) for hole in style.holes)

    def point(along, angle):
        return (along, -radius * math.cos(angle), radius * math.sin(angle))

    def offset(line):
        """Which line round from the one through the middle of the holes ``line`` is, either way."""
        return (line + 2) % sides - 2

    rows = {}
    for line in range(sides):
        if abs(offset(line)) <= 2:
            # Along the holes' side: the lines either side of the holes keep every point, those between lose the points
            # inside the stretches drawn round the holes.
            positions = [along for along in front if abs(offset(line)) == 2 or not drilled(along)]
        else:
            positions = back
        rows[line] = [(along, built.add(point(along, line * step))) for along in positions]
    polygons = []
    for line in range(sides):
        lower, upper = rows[line], rows[(line + 1) % sides]
        if abs(offset(line)) <= 2 and abs(offset((line + 1) % sides)) <= 2:
            # Between two lines along the holes' side, quadrilaterals but round the holes, which have their own.
            by_lower, by_upper = dict(lower), dict(upper)
            for start, stop in zip(front, front[1:]):
                if not drilled(0.5 * (start + stop)):
                    polygons.append((by_lower[start], by_lower[stop], by_upper[stop], by_upper[start]))
        elif abs(offset(line)) > 2 and abs(offset((line + 1) % sides)) > 2:
            polygons += [(a, b, d, c) for (_, a), (_, b), (_, c), (_, d) in zip(lower, lower[1:], upper, upper[1:])]
        else:
            polygons += _zip(lower, upper)
    rims = []
    for hole in style.holes:
        corners, rim = [], []
        for along, round_share in _ROUND_HOLE:
            line = int(round(2 * round_share)) % sides
            corners.append(dict(rows[line])[hole.along + along * style.patch])
            angle = math.atan2(round_share, along)
            across = hole.radius * math.sin(angle)
            rim.append(built.add((hole.along + hole.radius * hole.elongation * math.cos(angle), -math.sqrt(radius ** 2 - across ** 2),
                                  across)))
        polygons += [(corners[k], corners[(k + 1) % len(rim)], rim[(k + 1) % len(rim)], rim[k]) for k in range(len(rim))]
        rims.append(rim)
    built.polygons += [polygon[::-1] for polygon in polygons] if inside else polygons
    ends = [[(line * step, dict(rows[line])[side * half]) for line in range(sides)] for side in (-1.0, 1.0)]
    return rims, ends


def barrel(style=FluteStyle()):
    """The flute's lacquered barrel: a tube along X, open at both ends, its holes drilled through its wall towards -Y."""
    require(0.0 < style.bore < style.radius and style.length > 0.0, "The flute's bore must lie inside its barrel")
    built = _Polygons()
    outer_rims, outer_ends = _wall(built, style.radius, style.sides, style, inside=False)
    bore_rims, bore_ends = _wall(built, style.bore, style.bore_sides, style, inside=True)
    for outer, bore in zip(outer_rims, bore_rims):
        built.polygons += [(outer[k], outer[(k + 1) % len(outer)], bore[(k + 1) % len(bore)], bore[k]) for k in range(len(outer))]
    for side, (outer, bore) in enumerate(zip(outer_ends, bore_ends)):
        around = [outer + [(2.0 * math.pi, outer[0][1])], bore + [(2.0 * math.pi, bore[0][1])]]
        triangles = _zip(*around)
        built.polygons += triangles if side == 0 else [triangle[::-1] for triangle in triangles]
    return built.mesh()


def _fittings_on_the_barrel(style):
    """Refuses fittings that would not sit on the barrel as the study has them: each ferrule over its end of the barrel,
    lining the end of the bore and standing out of the barrel, its two rims apart and inside it and standing out of it;
    the bands sunk into the lacquer, short of the bore, and standing out of it, apart from one another between the
    ferrules; none of the silver standing further out of the lacquer, into the bore or out of the barrel, than the
    lacquer's wall is thick, as no sleeve or ring of sheet silver does; no ferrule or band over an opening; and the
    eyelet's wire set into the end of the tail ferrule.

    The bore is a polygon of ``bore_sides`` round its circle and the barrel's outside, the ferrules and the bands are
    polygons of ``sides`` at the same angles round theirs: a ferrule lines the bore where its inside lies inside the
    faces of the bore's polygon, which lie nearer the axis than its corners by the cosine of half the angle each spans,
    and a band keeps short of the bore where the faces of its inside lie outside the bore's corners."""
    half = 0.5 * style.length
    require(len(style.ferrules) == len(style.rims) == 2, "The flute has a ferrule over each end of its barrel, with its rims")
    for end, (start, stop), rims in zip((-half, half), style.ferrules, style.rims):
        require(start < end < stop, "The flute's ferrules must sit over the ends of its barrel")
        edges = [start] + [middle + share * style.rim_width for middle in rims for share in (-0.5, 0.5)] + [stop]
        require(bool(np.all(np.diff(edges) > 0.0)), "The flute's ferrule rims must lie apart inside their ferrule")
    wall = style.radius - style.bore
    inner, outer = style.ferrule_radii
    require(style.bore - wall < inner < style.bore * math.cos(math.pi / style.bore_sides)
            and style.radius < outer < style.rim_radius < style.radius + wall,
            "The flute's ferrules must line its bore and stand out of its barrel, their rims further, by less than its wall is "
            "thick")
    band_inner, band_outer = style.band_radii
    require(style.bore < band_inner * math.cos(math.pi / style.sides) and band_inner < style.radius < band_outer < style.radius + wall,
            "The flute's bands must be sunk into its lacquer, short of its bore, and stand out of it by less than its wall is thick")
    (_, head), (tail, tail_end) = style.ferrules
    middles = np.sort(np.asarray(style.bands, dtype=np.float64))
    lows, highs = middles - 0.5 * style.band_width, middles + 0.5 * style.band_width
    require(style.band_width > 0.0 and bool(np.all(lows[1:] > highs[:-1])) and (len(middles) == 0 or (head < lows[0] and highs[-1] < tail)),
            "The flute's bands need a width, and must lie apart, between its ferrules")
    sleeves = list(style.ferrules) + list(zip(lows, highs))
    for hole in style.holes:
        reach = hole.radius * hole.elongation
        require(all(high <= hole.along - reach or low >= hole.along + reach for low, high in sleeves),
                f"A silver ferrule or band of the flute would cover its {hole.name}")
    along, height = style.eyelet
    nearest = along - style.eyelet_radius
    require(nearest - style.eyelet_wire < tail_end < nearest + style.eyelet_wire and inner < abs(height) < outer,
            "The flute's eyelet must be set into the end of its tail ferrule")


def flute(rng, style=FluteStyle()):
    """The flute and its sockets, its tassel drawn from ``rng``."""
    half = 0.5 * style.length
    require(-half < style.left_hand < half and -half < style.waist < half, "The flute's sockets must lie on its barrel")
    # The barrel first, which refuses polygons it could not be drawn with, round its outside and its bore; the fittings
    # are fitted to them.
    lacquer = barrel(style)
    _fittings_on_the_barrel(style)
    holds(style.eyelet_radius, style.eyelet_wire, [style.tassel.wire], "The flute's eyelet")
    axis = LEFT
    silver = []
    for (start, stop), rims in zip(style.ferrules, style.rims):
        inner, outer = style.ferrule_radii
        # Along the outside towards the tail, with the two rims standing out of it, and back along the inside.
        offsets, radii = [start], [outer]
        for middle in rims:
            low, high = middle - 0.5 * style.rim_width, middle + 0.5 * style.rim_width
            offsets += [low, low, high, high]
            radii += [outer, style.rim_radius, style.rim_radius, outer]
        offsets += [stop, stop, start]
        radii += [outer, inner, inner]
        silver.append(band(np.zeros(3), axis, offsets, radii, sides=style.sides))
    inner, outer = style.band_radii
    for middle in style.bands:
        low, high = middle - 0.5 * style.band_width, middle + 0.5 * style.band_width
        silver.append(band(np.zeros(3), axis, [low, high, high, low], [outer, outer, inner, inner], sides=style.sides))
    along, height = style.eyelet
    eyelet = np.array([along, 0.0, height])
    silver.append(ring(eyelet, style.eyelet_radius, style.eyelet_wire, LEFT, UP, style.wire_step))
    hanging, bead, threads = drop(eyelet - style.eyelet_radius * UP, style.eyelet_wire, style.tassel, 1.0, rng, style.wire_step)
    silver.append(hanging)
    pieces = {"Flute": Piece(lacquer, Finish.LACQUER, CREASE), "Flute_Silver": Piece(Mesh.join(silver), Finish.SILVER, CREASE),
              "Flute_Bead": Piece(bead, Finish.BEAD, CREASE), "Flute_Tassel": Piece(threads, Finish.SILK, None)}
    sockets = {"socket_flute_L": Socket.along((style.left_hand, 0.0, 0.0), LEFT),
               "socket_flute_waist": Socket.along((style.waist, 0.0, 0.0), LEFT)}
    return Prop(pieces, sockets)


# ---------------------------------------------------------------------------------------------------------------- sword

def _bezier(start, control, stop, step):
    """A quadratic Bezier curve from ``start`` to ``stop`` (2,), drawn towards ``control``, with points about ``step``
    apart."""
    require(0.0 < step < math.inf, "The points along the openwork's outline need a step between them")
    start, control, stop = (np.asarray(point, dtype=np.float64) for point in (start, control, stop))
    reach = float(np.linalg.norm(control - start) + np.linalg.norm(stop - control))
    t = np.linspace(0.0, 1.0, max(3, int(math.ceil(reach / step)) + 1))[:, None]
    return (1.0 - t) ** 2 * start + 2.0 * t * (1.0 - t) * control + t ** 2 * stop


def _blade_scale(style, along):
    """The share of its section at the guard the blade's section is ``along`` metres from the guard's face towards the
    pommel (negative down the blade): all of it at the guard and inside it, narrowing evenly to where the point begins,
    and from there evenly to nothing at the point."""
    along = np.asarray(along, dtype=np.float64)
    begins = -(style.blade - style.point)
    share = np.clip(along / begins, 0.0, 1.0)
    point = np.clip((along - begins) / -style.point, 0.0, 1.0)
    return (1.0 + (style.point_width / style.width - 1.0) * share) * (1.0 - point)


def _blade_profile(style):
    """The blade's section at the guard, of which every section along it is a share (``_blade_scale``): how far across
    the blade from its ridge lie the ridge, the shoulder of the edge's bevel and the edge, and half the blade's thickness
    at each."""
    width = 0.5 * style.width
    return np.array([0.0, width - style.bevel, width]), np.array([style.ridge, style.bevel_ridge, 0.0])


def blade_size(style, along):
    """Half the blade's width and half its thickness at the ridge ``along`` the sword, as ``_blade_scale`` measures it."""
    scale = _blade_scale(style, along)
    across, thickness = _blade_profile(style)
    return across[-1] * scale, thickness[0] * scale


def _blade_ring(style, along):
    """The blade's section ``along`` the sword: its ridges, the shoulders of its edges' bevels and its edges, anticlockwise
    as seen looking towards the point."""
    scale = float(_blade_scale(style, along))
    (ridge_at, inside, width), (ridge, shoulder, edge) = (values * scale for values in _blade_profile(style))
    corners = ((ridge, ridge_at), (shoulder, inside), (edge, width), (-shoulder, inside), (-ridge, ridge_at), (-shoulder, -inside),
               (edge, -width), (shoulder, -inside))
    return np.array([(along, through, across) for through, across in corners])


def _blade_half_thickness(style, along, across):
    """Half the blade's thickness ``along`` the sword above where its point begins and ``across`` it from the ridge, both
    arrays: falling evenly from the ridge to the shoulders of the bevels and down the bevels to the edges, nought past
    them."""
    scale = _blade_scale(style, along)
    corners, thickness = _blade_profile(style)
    return scale * np.interp(np.abs(across) / scale, corners, thickness)


def _blade_fits(style):
    """Refuses a blade that would not narrow to its point, whose bevels would not fit its faces, or whose root would not
    lie inside the guard's block."""
    require(style.blade > style.point > 0.0 and 0.0 < style.point_width <= style.width, "The blade narrows towards its point")
    require(style.width > 2.0 * style.bevel > 0.0 and style.ridge > style.bevel_ridge > 0.0, "The blade's bevels must fit inside its faces")
    # The root, as wide and thick as the blade at the guard's face, ends inside the block, where it is narrowest. A
    # corner as thick as the block or thicker lies at its top or past it, where the block reaches nought across.
    length, _, thickness, _ = _block_sizes(style)
    corners = np.abs(_blade_ring(style, style.root)[:, 1:])
    require(0.0 < style.root < length
            and bool(np.all(corners[:, 1] < _block_side(style, style.root, np.minimum(corners[:, 0], thickness)))),
            "The blade's root must lie inside the guard's block")


def blade(style=SwordStyle()):
    """The blade, from inside the guard to its point: a flattened diamond in section, with a bevel along each edge. The
    section keeps its shape and narrows evenly from the guard to where the point begins, and from there to the point, so
    its long faces need only the sections at the guard and where the point begins, and each is flat: all the lines along
    the blade between those two sections meet at one point on its axis beyond its tip."""
    _blade_fits(style)
    begins = -(style.blade - style.point)
    rings = [_blade_ring(style, along) for along in (style.root, 0.0, begins)]
    return loft(rings, ends=((style.root, 0.0, 0.0), (-style.blade, 0.0, 0.0)))


def _block_sizes(style):
    """The guard's block: its length, half its width and thickness, and its taper, refused if it has no size."""
    length, half, thickness = style.block
    taper = np.asarray(style.block_taper, dtype=np.float64)
    require(min(length, half, thickness) > 0.0 and len(taper) >= 2 and bool(np.all(taper > 0.0)),
            "The guard's block needs a length, a width and a thickness, and its taper shares of its width")
    return length, half, thickness, taper


def guard_block(style=SwordStyle()):
    """The guard's block round the blade's root, with a boss on either flat. Its sections are drawn round their ovals
    (``_section``), touching them at the middle of either flat, where the bosses are set."""
    length, half, thickness, taper = _block_sizes(style)
    require(style.sides % 4 == 0, "The hilt's sections need a multiple of four sides, to touch their ovals at the middles of "
            "the flats and the edges")
    rings = [_section(along, half * share, thickness, style.block_squareness, style.sides)
             for along, share in zip(np.linspace(0.0, length, len(taper)), taper)]
    parts = [loft(rings, ends=((0.0, 0.0, 0.0), (length, 0.0, 0.0)))]
    radius, rise = style.boss
    heights, radii = _dome(style.boss_profile, "Each of the guard's bosses")
    # Each boss, a dome as wide as its radius at its foot, stands out of the middle of a flat, inside the flat side of
    # the block's polygons there, between the rounded corners of the block's sides: no wider than the block is long, nor
    # than that side reaches across, where the block is narrowest beside the boss. Its sunk foot then lies inside the
    # block too, whose polygons reach as far across at every height between its flats.
    _, corners = _round_oval(style.block_squareness, style.sides)
    stations = np.linspace(0.0, length, len(taper))
    beside = np.array([0.5 * length - radius, 0.5 * length + radius])
    beside = np.concatenate([beside, stations[(stations > beside[0]) & (stations < beside[1])]])
    flat = half * corners[0, 1] * float(np.interp(beside, stations, taper).min())
    require(rise > 0.0 and 0.0 < radius < 0.5 * length and radius <= flat,
            "The guard's bosses must stand out of the middles of its block's flats, within them")
    for side in (AHEAD, -AHEAD):
        # Each boss is set as deep into the block as it stands out of it.
        base = np.array([0.5 * length, 0.0, 0.0]) + (thickness - rise) * side
        parts.append(lathe(base, side, 2.0 * rise * heights, radius * radii, sides=style.sides))
    return Mesh.join(parts)


def _block_side(style, along, height):
    """How far across the blade the oval of the guard's block reaches ``along`` the sword, ``height`` off the plane of the
    edges; its polygons (``_section``) hold the oval, and reach as far or further."""
    length, half, thickness, taper = _block_sizes(style)
    share = np.interp(along, np.linspace(0.0, length, len(taper)), taper)
    return half * share * _oval_reach(height / thickness, style.block_squareness)


def arm_path(style=SwordStyle()):
    """The middle line of the guard's arm on the side of the blade's upper edge, drawn flat in the plane of the blade's
    edges, across the blade (+Z) and along it (+X), and the arm's half-width in that plane and half-thickness across it
    at each point: it leaves the block's side and sweeps out and round towards the point into a scroll, thinning evenly
    as it goes, nowhere bending tighter than half its width there or running back into itself. Nothing past the block
    towards the pommel keeps clear of the ferrule and the grip, so no part of the arm may reach past it."""
    along, length, turn, tighten = style.arm
    (root_width, end_width), (root_thickness, end_thickness) = style.arm_width, style.arm_thickness
    block_length, _, block_thickness, _ = _block_sizes(style)
    span = along + 0.5 * root_width * np.array([-1.0, 1.0])
    require(span[0] >= 0.0 and span[1] <= block_length and 0.5 * root_thickness < block_thickness,
            "The guard's arms must leave the sides of its block")
    require(style.arm_root > 0.0, "The guard's arms must reach into its block")
    # The arm's root is square to the block's side, its corners ``arm_root`` inside the block's rounded side.
    start = float(_block_side(style, np.linspace(span[0], span[1], 9), 0.5 * root_thickness).min()) - style.arm_root
    path = curl((start, along), 0.0, length, math.radians(turn), tighten, style.step, end_width)
    share = np.linspace(0.0, 1.0, len(path))
    half_widths = 0.5 * (root_width + (end_width - root_width) * share)
    untangled(path, half_widths, "The guard's arm")
    # Across its path the arm reaches no further along the sword than its half-width there.
    require(float((path[:, 1] + half_widths).max()) <= block_length,
            "The guard's arms must reach no further towards the pommel than its block does")
    return path, half_widths, 0.5 * (root_thickness + (end_thickness - root_thickness) * share)


def arms(style=SwordStyle()):
    """The guard's two arms, swept along ``arm_path`` and its mirror image across the ridge."""
    path, widths, thicknesses = arm_path(style)
    return Mesh.join([sweep(side * path[:, :1] * UP + path[:, 1:] * LEFT, -AHEAD, widths, thicknesses, sides=style.arm_sides,
                            squareness=style.arm_squareness) for side in (1.0, -1.0)])


def openwork_strokes(style=SwordStyle()):
    """The strips of the openwork on the blade, drawn flat in the plane of the blade's edges, across the blade (+Z) and
    along it (+X): the outline and the scrolls on the side of the blade's upper edge, their mirror images, and last the
    strip down the ridge."""
    block_length, _, _, _ = _block_sizes(style)
    require(style.spine > 0.0 and 0.0 < style.spine_root < block_length,
            "The strip down the blade's ridge must reach down it from inside the guard's block")
    start, control = style.outline
    lace = [Stroke(_bezier(start, control, (0.0, -style.langet), style.step), style.lace)]
    lace += [Stroke(curl((across, down), math.radians(heading), run, math.radians(turn), wind, style.step, style.lace), style.lace)
             for across, down, heading, run, turn, wind in style.scrolls]
    # The strip down the ridge lies on the line the rest is mirrored across, so it is drawn once.
    spine = Stroke(np.array([(0.0, style.spine_root), (0.0, -style.spine)]), style.lace)
    return mirrored(lace) + [spine]


def openwork(style=SwordStyle()):
    """The openwork on the blade below the guard's block: each strip of ``openwork_strokes`` rising over the plane of the
    blade's edges, on either side, as high as the dome at the strip's outer edge."""
    width, height, squareness = style.dome
    _blade_fits(style)
    require(0.0 < style.langet < style.blade - style.point, "The guard's openwork must end on the blade, above where its point begins")
    require(style.lace_gap > 0.0 and style.proud > 0.0, "The guard's openwork needs a gap between its strips, and to stand "
            "proud of the blade")
    strokes = openwork_strokes(style)
    for stroke in strokes:
        untangled(stroke.path, 0.5 * stroke.width, "A strip of the guard's openwork", stroke.closed)
    # The outline's two halves, the first stroke and the first of the mirror images, meet at the point.
    meeting = (0, 1 + len(style.scrolls))
    for first, second in ((i, j) for i in range(len(strokes)) for j in range(i + 1, len(strokes)) if (i, j) != meeting):
        clear = apart(strokes[first].path, strokes[second].path) - 0.5 * (strokes[first].width + strokes[second].width)
        require(clear >= style.lace_gap, "The strips of the guard's openwork must keep apart")
    strips = []
    for stroke in strokes:
        across, along = np.abs(stroke.path[:, 0]), np.minimum(stroke.path[:, 1], 0.0)
        outer = across + 0.5 * stroke.width
        require(bool(np.all(outer < width)), "The guard's openwork reaches past the sides of its dome")
        rise = height * _oval_reach(outer / width, squareness)
        under = _blade_half_thickness(style, along, np.maximum(across - 0.5 * stroke.width, 0.0))
        require(bool(np.all(rise >= under + style.proud)), "The guard's openwork must stand proud of the blade under it")
        strips.append(sweep(stroke.path[:, :1] * UP + stroke.path[:, 1:] * LEFT, -AHEAD, 0.5 * stroke.width, rise,
                            sides=style.lace_sides, closed=stroke.closed, squareness=style.lace_squareness))
    return Mesh.join(strips)


def guard(style=SwordStyle()):
    """The guard: its block with the bosses, its two arms, and the openwork on the blade."""
    return Mesh.join([guard_block(style), arms(style), openwork(style)])


def _grip(style, start, stop):
    """The black grip from ``start`` to ``stop`` along the sword: an oval core, a little fuller at its middle, bound
    with cord wound round it as a helix in ``turns`` turns, each a rounded ridge with a groove between it and the next;
    both its ends inside the ferrule and the collar, which hide them."""
    half_width, half_thickness = style.grip_half
    require(style.grip > 0.0 and min(style.grip_half) > 0.0 and style.turns >= 1,
            "The grip needs a length, a width and a thickness, and its cord a turn round it or more")
    require(style.cord_height > 0.0 and style.grip_swell >= 0.0, "The grip's cord must stand out of it, and its middle swell "
            "outwards if at all")
    require(style.grip_sides >= 3, "The grip needs three points round it or more")
    along = np.linspace(start, stop, style.grip_sides * style.turns + 1)
    angle = 2.0 * math.pi * np.arange(style.grip_sides) / style.grip_sides
    across, through = oval(angle, style.grip_squareness)
    share = (along - start) / style.grip
    # Once round the grip the cord climbs one turn's width, so that its ridges run round it as a helix. It winds so that
    # the point one section further along and one point further round lies on the same line of the helix: the diagonal
    # of every polygon from its first corner to its third, along which Blender and the exporters cut it into triangles,
    # runs along a ridge or a groove. Wound the other way, every cut would cross the cord, and each groove would show as
    # a row of pits.
    phase = style.turns * share[:, None] - angle[None, :] / (2.0 * math.pi)
    scale = ((1.0 + style.grip_swell * np.sin(math.pi * share))[:, None]
             * (1.0 + style.cord_height * np.sqrt(np.abs(np.sin(math.pi * phase)))))
    # Each section anticlockwise as seen looking towards the pommel, from the middle of the front flat, as ``_section``.
    rings = np.stack([np.broadcast_to(along[:, None], scale.shape), -half_thickness * across * scale, half_width * through * scale],
                     axis=-1)
    ends = rings[[0, -1]].reshape(-1, 3)
    require(bool(np.all(_inside(ends[:, 1:], *style.collar_half, style.collar_squareness, style.sides) > 0.0)),
            "The grip's ends must lie inside its ferrule and collar")
    return loft(rings, ends=((start, 0.0, 0.0), (stop, 0.0, 0.0)))


def hilt(style=SwordStyle()):
    """The silver of the hilt above the guard, the black grip between, and where the grip begins and ends: the ferrule,
    the grip bound with cord, the collar, the pommel's bulb, its knob and the ring through the knob."""
    length, half, thickness, taper = _block_sizes(style)
    start = length + style.ferrule
    stop = start + style.grip
    require(style.ferrule > 0.0 and style.collar > 0.0, "The hilt's ferrule and collar need a length")
    require(style.seam > 0.0 and style.step_in > 0.0, "The hilt's fittings must reach into what they meet, and step in from what they are "
            "set into")
    # The ferrule reaches ``seam`` into the end of the guard's block, whose width changes evenly between the sections of
    # its taper: at either end of that stretch, and at every section of the taper inside it, the ferrule's sides keep
    # ``step_in`` in from the block's.
    stations = np.linspace(0.0, length, len(taper))
    widths = half * np.interp(np.append(stations[stations > length - style.seam], length - style.seam), stations, taper)
    corners = _section(length, *style.collar_half, style.collar_squareness, style.sides)[:, 1:]
    require(min(float(_inside(corners, width, thickness, style.block_squareness, style.sides).min()) for width in widths) >= style.step_in,
            "The hilt's ferrule must sit inside the end of the guard's block, a step in from its sides")

    def fitting(low, high):
        """A ferrule or the collar, from ``low`` to ``high`` along the sword, its sections drawn round their ovals."""
        return loft([_section(along, *style.collar_half, style.collar_squareness, style.sides) for along in (low, high)],
                    ends=((low, 0.0, 0.0), (high, 0.0, 0.0)))

    # The ferrule and the collar each reach ``seam`` into what they meet, the guard's block, the grip and the bulb, and
    # the knob into the bulb.
    silver = [fitting(length - style.seam, start + style.seam), fitting(stop - style.seam, stop + style.collar + style.seam)]
    bulb_start = stop + style.collar
    bulb, radii = style.pommel
    offsets, radii = np.linspace(0.0, bulb, len(radii)), np.asarray(radii, dtype=np.float64)
    silver.append(lathe((bulb_start, 0.0, 0.0), LEFT, offsets, radii, sides=style.sides))
    knob_length, knob = style.knob
    knob_start = bulb_start + bulb - style.seam
    lengths, shares = (np.asarray(values, dtype=np.float64) for values in style.knob_profile)
    silver.append(lathe((knob_start, 0.0, 0.0), LEFT, lengths * knob_length, knob * shares, sides=style.sides))
    # Over the stretch the collar reaches over the bulb's foot, the bulb's polygons, inside its round, keep ``step_in``
    # in from the polygon of the collar's section, no nearer its axis there than ``_inside`` measures from the axis.
    foot = float(np.append(radii[offsets < style.seam], np.interp(style.seam, offsets, radii)).max())
    collar = float(_inside(np.zeros((1, 2)), *style.collar_half, style.collar_squareness, style.sides)[0])
    require(collar - foot >= style.step_in, "The pommel's bulb must sit inside the end of the hilt's collar, a step in from its sides")
    # And over the stretch the knob reaches into the bulb's end, the knob's polygons keep ``step_in`` in from the bulb's.
    # Both are turned round the sword's axis with as many sides, from the same side, so that each face of the knob lies
    # parallel to one of the bulb's, as far from it as their rounds are apart times the cosine of half the angle a face
    # spans.
    stem = knob * float(np.append(shares[lengths * knob_length < style.seam], np.interp(style.seam, lengths * knob_length, shares)).max())
    end = float(np.append(radii[offsets > bulb - style.seam], np.interp(bulb - style.seam, offsets, radii)).min())
    require((end - stem) * math.cos(math.pi / style.sides) >= style.step_in,
            "The pommel's knob must sit inside the end of its bulb, a step in from its sides")
    # The ring passes through the middle of the knob, its wire inside the knob there, along it and across it.
    radius, wire = style.ring
    require(wire < 0.5 * knob_length and wire < knob * float(np.interp(0.5, lengths, shares)),
            "The pommel's ring must pass through the middle of its knob")
    centre = np.array([knob_start + 0.5 * knob_length + radius, 0.0, 0.0])
    silver.append(ring(centre, radius, wire, LEFT, UP, style.ring_step))
    return Mesh.join(silver), _grip(style, start, stop), (start, stop), centre


def sword(rng, style=SwordStyle()):
    """The sword and its socket, the tassel from its ring drawn from ``rng``."""
    silver, grip, (start, stop), centre = hilt(style)
    radius, wire = style.ring
    holds(radius, wire, [style.tassel.wire], "The pommel's ring")
    # The ring's wire passes through the middle of the knob, so the knob's end lies in the ring's hole too, half the
    # knob's length past the wire's middle: the tassel's first ring, which hangs through the bottom of the hole in the
    # plane across it through the ring's centre, must keep clear of that end.
    require(radius - 0.5 * style.knob[0] >= style.tassel.wire,
            "The pommel's knob reaches too far into its ring's hole for the tassel's ring")
    hanging, bead, threads = drop(centre - radius * UP, wire, style.tassel, 1.0, rng, style.step)
    pieces = {"Sword_Blade": Piece(blade(style), Finish.STEEL, FACETED),
              "Sword_Silver": Piece(Mesh.join([guard(style), silver, hanging]), Finish.SILVER, CREASE),
              "Sword_Grip": Piece(grip, Finish.LACQUER, CREASE), "Sword_Bead": Piece(bead, Finish.BEAD, CREASE),
              "Sword_Tassel": Piece(threads, Finish.SILK, None)}
    return Prop(pieces, {"socket_sword_R": Socket.along((0.5 * (start + stop), 0.0, 0.0), -LEFT)})


# -------------------------------------------------------------------------------------------------------------- scabbard

# The blade's fit in the hollow is checked at every section of the hollow and at this many evenly between each two,
# where the blade and the hollow, each drawn straight from one section to the next, could come nearer than at either
# (own design choice).
FIT_SECTIONS = 16
# The clearance round the blade's ridges is exact by construction: the checks of it allow for the rounding of the sums
# that place the two, many orders of magnitude below a micrometre.
ROUNDING = 1e-12


class _Sheath:
    """The scabbard's shape, from the sword it holds: where its mouth is, and its hollow's and its outside's half-width
    and half-thickness anywhere along it, each section drawn round its oval (``_section``). Sheathed, the throat's top
    lies ``gap`` below the guard's face, under its block; the openwork on the blade goes down into the mouth with the
    blade, and every point of both keeps the clearance inside the hollow."""

    def __init__(self, style, sword_style):
        s = style
        require(s.sides % 4 == 0, "The scabbard's sections need a multiple of four sides, to touch their ovals at the middles "
                "of its flats and its edges, where its hanger and its bail stand")
        require(s.clearance > 0.0 and s.wall > s.sink > 0.0, "The scabbard needs room round the blade, and a wall the fittings "
                "can sink into")
        require(s.lip > 0.0 and s.raise_ > 0.0 and s.rim_rise > 0.0 and s.bead_rise > 0.0,
                "The scabbard's fittings must stand out of the lacquer, their rims and bead out of them, and the throat's lip "
                "over the lacquer's end")
        require(s.clearance <= s.depth and s.depth + s.wall <= s.end, "The scabbard's hollow must run on past the blade's "
                "point by the clearance or more, and its end on past the hollow by a wall")
        shares = np.asarray(s.end_sections, dtype=np.float64)
        require(len(shares) >= 1 and 1.0 > shares[0] and shares[-1] > 0.0 and bool(np.all(np.diff(shares) < 0.0)),
                "The sections of the scabbard's rounded end lie in order between its apex and the blade's point")
        require(0.0 < s.tip <= 1.0, "The scabbard's end keeps a share of its width where the blade's point ends")
        require(s.gap > 0.0 and s.flare > 0.0, "The scabbard's throat needs a gap below the guard, and its mouth a flare")
        self.style, self.sword = style, sword_style
        self.mouth = -s.gap - s.lip
        self.point = -sword_style.blade
        self.begins = -(sword_style.blade - sword_style.point)
        self.apex = self.point - s.end                  # of the outside's rounded end
        width, height, _ = sword_style.dome
        lace = openwork(sword_style).points
        # The hollow round the openwork's dome, as far down as the openwork reaches, and where it has narrowed to the
        # blade's.
        self.pocket = (width + s.room, height + s.room)
        self.deep = float(lace[:, 0].min())
        self.narrow = self.deep - s.flare
        # The throat lies round the widened mouth, where the openwork goes in, and ends no lower than the openwork reaches.
        require(self.deep <= self.mouth - s.throat, "The scabbard's throat must lie round the guard's openwork, ending no lower "
                "than it reaches")
        require(min(s.wrap) > 0.0 and min(s.locket) > 0.0, "The scabbard's cord and its locket need lengths, and gaps between "
                "them and the throat")
        locket_low, locket_high = self.locket()
        require(locket_high < self.narrow, "The scabbard's locket must lie below where its mouth narrows to the blade")
        require(self.begins < locket_low, "The scabbard's locket must end above where the blade's point begins")
        # Down the point the outside narrows evenly across the edges, and the hollow evenly, so the wall across the edges
        # is thinnest at one end: where the point begins, where it is ``wall``, or where it ends; across the flats the
        # outside keeps its thickness, and the wall thickens. Past the point the hollow keeps its section to its flat end
        # while the outside rounds off, so the wall thins on, and is thinnest at the hollow's end. It is measured there on
        # the outside's polygons, not on its round end: the outside's sections from the blade's point to its apex are all
        # of one shape, so that between each two, and between the first and the apex, its faces are flat, and its section
        # is the polygon whose half-width and half-thickness lie evenly between theirs.
        end = self.point - s.depth
        stations = [self.apex] + self.rounded_end() + [self.point]
        sizes = np.array([(0.0, 0.0)] + [self.outside(along) for along in stations[1:]])
        outside = [float(np.interp(end, stations, sizes[:, axis])) for axis in (0, 1)]
        require(min(made - hollow for made, hollow in zip(outside, self.hollow(end))) >= s.wall,
                "The scabbard's wall must not thin towards its end")
        self._receives(lace)
        self._covered(sword_style)
        self._clear(sword_style)

    def _room(self, points):
        """How far inside the section of the hollow drawn at each of ``points`` (P, 3) it lies (``_inside``)."""
        sizes = np.array([self.hollow(float(along)) for along in points[:, 0]]).reshape(-1, 2)
        return _inside(points[:, 1:], sizes[:, 0], sizes[:, 1], self.style.squareness, self.style.sides)

    def _receives(self, lace):
        """Refuses a sword whose openwork or blade would not go into the scabbard with the clearance all round: every point
        of the openwork below the throat's top, and every corner of the blade's section at every section of the hollow
        from the point to the throat's top and at ``FIT_SECTIONS`` evenly between each two, must lie the clearance inside
        the section of the hollow drawn there."""
        s = self.style
        require(bool(np.all(self._room(lace[lace[:, 0] < -s.gap]) >= s.clearance - ROUNDING)),
                "The scabbard's mouth is too small for the guard's openwork")
        stations = self.stations(self.point, -s.gap)
        between = np.concatenate([np.linspace(low, high, FIT_SECTIONS + 2)[:-1] for low, high in zip(stations, stations[1:])]
                                 + [stations[-1:]])
        corners = np.concatenate([_blade_ring(self.sword, float(along)) for along in between])
        require(bool(np.all(self._room(corners) >= s.clearance - ROUNDING)), "The scabbard's hollow is too small for the blade")

    def _covered(self, sword_style):
        """Refuses a guard whose block would not cover the throat's top: every corner of the throat there must lie inside
        the section of the block drawn at its face."""
        s = self.style
        _, half, thickness, taper = _block_sizes(sword_style)
        corners = self.section(self.mouth + s.lip, s.raise_)
        require(bool(np.all(_inside(corners[:, 1:], half * taper[0], thickness, sword_style.block_squareness, sword_style.sides)
                            > 0.0)), "The guard's block must cover the scabbard's throat")

    def _clear(self, sword_style):
        """Refuses a guard whose arms would come within the gap of the scabbard: every point of them below the guard's face,
        beside the scabbard, must lie more than the gap outside the section drawn round its outside grown by the throat's
        rim."""
        s = self.style
        points = arms(sword_style).points
        below = points[(points[:, 0] < 0.0) & (points[:, 0] > self.apex)]
        sizes = np.array([self.outside(float(along)) for along in below[:, 0]]).reshape(-1, 2) + s.raise_ + s.rim_rise
        require(bool(np.all(_inside(below[:, 1:], sizes[:, 0], sizes[:, 1], s.squareness, s.sides) < -s.gap)),
                "The guard's arms must keep clear of the scabbard's throat")

    def hollow(self, along):
        """Half the hollow's width and thickness ``along`` the sword: round the openwork down the mouth; narrowing evenly
        from there to the blade's, with the clearance all round; and from where the blade's point begins, that section
        scaled down evenly to the one that keeps the clearance round the ridges at the point, which runs on to the hollow's
        flat end. Down the point its sections are all of one shape, so that the faces between them are flat, and its
        edges, which narrow faster than its ridges, keep more than the clearance."""
        s = self.style
        if along > self.narrow:
            share = min((along - self.narrow) / (self.deep - self.narrow), 1.0)
            low = self.hollow(self.narrow)
            return tuple(a + (b - a) * share for a, b in zip(low, self.pocket))
        if along >= self.begins:
            width, ridge = blade_size(self.sword, along)
            return float(width) + s.clearance, float(ridge) + s.clearance
        width, thickness = self.hollow(self.begins)
        least = s.clearance / thickness
        scale = least + (1.0 - least) * max((along - self.point) / (self.begins - self.point), 0.0)
        return width * scale, thickness * scale

    def outside(self, along):
        """Half the outside's width and thickness ``along`` the sword: the hollow's and the wall down to where the blade's
        point begins; from there, across the edges, narrowing evenly to ``tip`` of that where the point ends, across the
        flats keeping its thickness; and past the point rounding off over ``end`` to its apex."""
        if along >= self.begins:
            width, thickness = self.hollow(along)
            return width + self.style.wall, thickness + self.style.wall
        width, thickness = self.outside(self.begins)
        if along >= self.point:
            share = (self.begins - along) / (self.begins - self.point)
            return width * (1.0 - (1.0 - self.style.tip) * share), thickness
        rounded = math.sqrt(1.0 - ((self.point - along) / self.style.end) ** 2)
        return self.style.tip * width * rounded, thickness * rounded

    def section(self, along, grown=0.0, reverse=False):
        """The section of the outside ``along`` the sword, grown by ``grown`` all round, run the other way round if
        ``reverse``."""
        width, thickness = self.outside(along)
        made = _section(along, width + grown, thickness + grown, self.style.squareness, self.style.sides)
        return made[::-1] if reverse else made

    def stations(self, low, high):
        """Where the outside and the hollow must have a section between ``low`` and ``high`` along the sword, both
        included, from ``low`` up: at the ends of the stretch, at the blade's point and where it begins, and where the
        hollow begins to widen round the openwork and where it has. Between them both run straight."""
        return [low] + [along for along in (self.point, self.begins, self.narrow, self.deep) if low < along < high] + [high]

    def rounded_end(self):
        """Where the outside's rounded end past the blade's point has its sections, from its apex back."""
        return [self.point - self.style.end * share for share in self.style.end_sections]

    def locket(self):
        """Where the locket ends and begins along the sword: below the throat, the cord and the gaps above and below
        the cord."""
        s = self.style
        (above, wound), (below, length) = s.wrap, s.locket
        high = self.mouth - s.throat - above - wound - below
        return high - length, high


def scabbard(rng, sword_style, style=ScabbardStyle()):
    """The scabbard made for the sword of ``sword_style``, and its socket, in the sword's frame, its tassel drawn from
    ``rng``."""
    sheath = _Sheath(style, sword_style)
    s = style
    # The lacquered body: up the outside from the rounded end to the mouth, over its lip, down the hollow past the blade's
    # point and across the hollow's flat end.
    outside = sheath.rounded_end() + sheath.stations(sheath.point, sheath.mouth)
    hollow = sheath.stations(sheath.point, sheath.mouth)[::-1] + [sheath.point - s.depth]
    rings = [sheath.section(along) for along in outside]
    rings += [_section(along, *sheath.hollow(along), s.squareness, s.sides) for along in hollow]
    body = loft(rings, ends=((sheath.apex, 0.0, 0.0), (sheath.point - s.depth, 0.0, 0.0)))
    silver = [_throat(sheath)]
    cord = _cord(sheath)
    locket, hanger, bail = _locket(sheath)
    silver += [locket, _chape(sheath)]
    radius, wire = s.hanger
    silver.append(ring(hanger, radius, wire, LEFT, UP, s.step))
    radius, wire = s.bail
    holds(radius, wire, [s.tassel.wire], "The scabbard's bail")
    silver.append(ring(bail, radius, wire, LEFT, UP, s.step))
    hanging, bead, threads = drop(bail - radius * UP, wire, s.tassel, 1.0, rng, s.step)
    silver.append(hanging)
    pieces = {"Scabbard": Piece(body, Finish.LACQUER, CREASE), "Scabbard_Silver": Piece(Mesh.join(silver), Finish.SILVER, CREASE),
              "Scabbard_Cord": Piece(cord, Finish.SILK, CREASE), "Scabbard_Bead": Piece(bead, Finish.BEAD, CREASE),
              "Scabbard_Tassel": Piece(threads, Finish.SILK, None)}
    return Prop(pieces, {"socket_scabbard": Socket.along(hanger, -LEFT)})


def _fitting(sheath, profile):
    """A silver band round the scabbard: its section is the closed polygon ``profile`` of (along, how far out of the
    lacquer's outside), along its outside towards the mouth and back along its inside."""
    return loft([sheath.section(along, grown) for along, grown in profile], closed=True)


def _throat(sheath):
    """The silver throat over the mouth: it covers the lacquer's end and the outside below it, with a raised rim round
    its lower edge, as the portrait draws it."""
    s, mouth = sheath.style, sheath.mouth
    low = mouth - s.throat
    top, foot = s.throat_rim
    require(0.0 < top < foot < s.throat, "The rim round the throat's lower edge must lie on the throat")
    rim = s.raise_ + s.rim_rise
    return _fitting(sheath, [(low, -s.sink), (low, rim), (low + top, rim), (low + foot, s.raise_), (mouth + s.lip, s.raise_),
                             (mouth + s.lip, -s.wall), (mouth, -s.wall), (mouth, -s.sink)])


def _cord(sheath):
    """The teal cord below the throat, bound so that it shows a row of diamonds down each flat, as in the portrait:
    each diamond a pad of cord standing ``cord`` out of the lacquer."""
    s = sheath.style
    above, wound = s.wrap
    top = sheath.mouth - s.throat - above
    length, wide = s.diamond
    require(s.diamonds >= 1 and s.cord > 0.0 and length > 0.0 and 0.0 < wide < 1.0, "The scabbard's cord needs diamonds "
            "standing out of it, each with a length, and a width short of its face's half-round")
    pitch = wound / s.diamonds
    require(2.0 * length <= pitch, "The scabbard's diamonds must not overlap")
    require(s.diamond_sides >= 4 and s.diamond_sides % 4 == 0, "Each of the scabbard's diamonds needs as many points along "
            "each of its four sides")
    edge = np.concatenate([np.linspace(0.0, 1.0, s.diamond_sides // 4, endpoint=False) + quarter for quarter in range(4)])
    # Round each diamond from its end towards the mouth, as shares of its half-length along the sword and of its
    # half-width round the scabbard. Angles round it grow anticlockwise as seen from the tip, so on either face the
    # outline runs anticlockwise as seen from outside, and the pad is lofted inwards, from its top to its sunk foot.
    corners = np.array([(1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0), (1.0, 0.0)])
    outline = np.array([corners[int(q)] + (q - int(q)) * (corners[int(q) + 1] - corners[int(q)]) for q in edge])
    pads = []
    for face in (0.0, math.pi):
        for index in range(s.diamonds):
            middle = top - (index + 0.5) * pitch
            along, angle = middle + length * outline[:, 0], face + wide * 0.5 * math.pi * outline[:, 1]
            layers = [_on_outside(sheath, along, angle, grown) for grown in (s.cord, -s.sink)]
            centres = [_on_outside(sheath, np.array([middle]), np.array([face]), grown)[0] for grown in (s.cord, -s.sink)]
            pads.append(loft(layers, ends=centres))
    return Mesh.join(pads)


def _on_outside(sheath, along, angle, grown):
    """Points on the oval of the scabbard's outside, grown by ``grown``, ``along`` the sword and ``angle`` round it from
    the front flat; the outside's polygons hold that oval (``_section``)."""
    across, through = oval(angle, sheath.style.squareness)
    sizes = np.array([sheath.outside(float(position)) for position in along])
    return np.stack([along, -(sizes[:, 1] + grown) * across, (sizes[:, 0] + grown) * through], axis=1)


def _locket(sheath):
    """The silver locket below the cord, with a raised rim at either end and a bead round its middle; and where the ring
    it hangs by, on its upper edge, and the bail its tassel hangs from, on its lower edge, are centred: each stands on
    the bead with its wire half sunk into it, as the solder that holds it would fill round it."""
    s = sheath.style
    low, high = sheath.locket()
    middle = 0.5 * (low + high)
    rim, bead, reach = s.locket_rim, s.locket_bead, s.raise_
    _, length = s.locket
    require(rim > 0.0 and bead > 0.0 and 2.0 * rim + bead < 0.5 * length, "The locket's rims and its bead must lie apart on "
            "it")
    profile = [(low, -s.sink), (low, reach), (low + rim, reach + s.rim_rise), (low + 2.0 * rim, reach), (middle - bead, reach),
               (middle, reach + s.bead_rise), (middle + bead, reach), (high - 2.0 * rim, reach), (high - rim, reach + s.rim_rise),
               (high, reach), (high, -s.sink)]
    width, _ = sheath.outside(middle)
    (hanger_radius, _), (bail_radius, _) = s.hanger, s.bail
    hanger = np.array([middle, 0.0, width + s.raise_ + s.bead_rise + hanger_radius])
    bail = np.array([middle, 0.0, -(width + s.raise_ + s.bead_rise + bail_radius)])
    return _fitting(sheath, profile), hanger, bail


def _chape(sheath):
    """The silver chape over the scabbard's end: a cup whose inside lies in the lacquer and whose outside stands
    ``raise_`` out of it, up to ``chape`` from the end."""
    s = sheath.style
    require(s.chape > s.end, "The scabbard's chape must reach up past its rounded end")
    top = sheath.apex + s.chape
    # Above the chape come the locket, the cord and the throat, the locket first.
    low, _ = sheath.locket()
    require(top < low, "The scabbard's chape would reach its locket")
    up = sheath.rounded_end() + sheath.stations(sheath.point, top)
    # The chape's inside is the outside's sections shrunk by ``sink``: the first, next to the apex, must be wider and
    # thicker than that, or the inside would turn out through itself there.
    require(min(sheath.outside(up[0])) > s.sink, "The first section of the scabbard's rounded end is too small for the chape "
            "sunk into it")
    rings = [sheath.section(along, -s.sink, reverse=True) for along in up]
    rings += [sheath.section(along, s.raise_, reverse=True) for along in up[::-1]]
    return loft(rings, ends=((sheath.apex + s.sink, 0.0, 0.0), (sheath.apex - s.raise_, 0.0, 0.0)))


# -------------------------------------------------------------------------------------------------------------- pendant

def _link(centre, straight, radius, wire, across, steps, sides):
    """A link of a chain hanging straight down about ``centre``, of round wire of radius ``wire``, in the plane of +Z and
    the unit vector ``across``: two half circles of ``radius``, ``straight`` apart, joined by straight wire. Each half
    circle is drawn in ``steps`` steps, an even number, so that a point lies at its top and its bottom, where the link
    hangs and what hangs from it rests."""
    require(straight > 0.0, "A link's half circles lie apart; a ring is drawn round")
    require(steps >= 2 and steps % 2 == 0, "A link's half circles need an even number of steps, for a point at their tops")
    angle = np.linspace(0.0, math.pi, steps + 1)
    top = centre + 0.5 * straight * UP
    bottom = centre - 0.5 * straight * UP
    upper = top + radius * (np.cos(angle)[:, None] * across + np.sin(angle)[:, None] * UP)
    lower = bottom - radius * (np.cos(angle)[:, None] * across + np.sin(angle)[:, None] * UP)
    return sweep(np.concatenate([upper, lower]), np.cross(across, UP), wire, wire, sides=sides, closed=True)


def _hanging(style):
    """How the pendant hangs, from the origin down: its hook's and each link's middle, straight sides, radius, wire and
    the direction its plane faces, in that order; and the middles of the bail on the disc's top, of the disc, and of the
    bail on its bottom."""
    width, straight, wire = style.hook
    _, _, link_wire = style.link
    # The hook: a link in the plane across the sash, its lowest wire through the origin, which the sash passes through.
    # The first link's wire passes through it across its width.
    holds(width, wire, [link_wire], "The pendant's hook")
    links = [((width + 0.5 * straight) * UP, straight, width, wire, LEFT)]
    bar, hold = np.zeros(3), wire
    straight, radius, wire = style.link
    bail, bail_wire = style.bail
    require(style.links >= 1 and style.links % 2 == 1, "The pendant's chain needs an odd number of links, one or more, for the "
            "last to be square to the disc")
    for index in range(style.links):
        # Each link hangs square to the wire above, its inner edge resting on it. Through its hole pass that wire and,
        # below it, the wire of what hangs from it.
        beneath = wire if index < style.links - 1 else bail_wire
        require(radius - wire >= max(hold, beneath) and straight + 2.0 * (radius - wire) >= 2.0 * (hold + beneath),
                "A link of the pendant's chain is too small for the wires that pass through it")
        top = bar + (hold - (radius - wire)) * UP
        links.append((top - 0.5 * straight * UP, straight, radius, wire, AHEAD if index % 2 == 0 else LEFT))
        bar, hold = top - straight * UP - radius * UP, wire
    # Through the bail on the disc's top passes the last link's wire, and through the one on its bottom the wire of the
    # tassel's first ring.
    holds(bail, bail_wire, [hold], "A bail on the pendant's disc")
    holds(bail, bail_wire, [style.tassel.wire], "A bail on the pendant's disc")
    disc, _ = style.disc
    above = bar + (hold - (bail - bail_wire)) * UP
    middle = above - (bail + disc) * UP
    below = middle - (disc + bail) * UP
    return links, above, middle, below


def pendant_bails(style=PendantStyle()):
    """Where the pendant's disc hangs from its chain and holds its drop, in the pendant's frame: the middles of the bails
    on the disc's top and on its bottom, about which its chain and its disc swing (``skeleton.pendant_chain``)."""
    _, above, _, below = _hanging(style)
    return above, below


def pendant(rng, style=PendantStyle()):
    """The pendant, its tassel drawn from ``rng``. It hangs from the origin, the middle of its hook's lowest wire."""
    links, above, middle, below = _hanging(style)
    silver = [_link(centre, straight, radius, wire, facing, style.link_steps, style.wire_sides)
              for centre, straight, radius, wire, facing in links]
    bail, bail_wire = style.bail
    silver += [ring(centre, bail, bail_wire, UP, LEFT, style.step) for centre in (above, below)]
    silver += _medallion(middle, style)
    hanging, bead, threads = drop(below - bail * UP, bail_wire, style.tassel, 1.0, rng, style.step)
    silver += [hanging, bead]
    return Prop({"Pendant": Piece(Mesh.join(silver), Finish.SILVER, CREASE), "Pendant_Tassel": Piece(threads, Finish.GREY_SILK, None)}, {})


def _medallion(middle, style):
    """The disc about ``middle``, facing -Y, with its relief on the front: a raised rim, a boss, and four scrolls that
    spring from under the boss and wind out towards the rim. The rim, the boss and the scrolls reach ``sunk`` into the
    disc's face."""
    disc, thickness = style.disc
    require(disc > 0.0 and thickness > 0.0, "The pendant's disc needs a radius and a thickness")
    inset, width, height = style.rim
    outer, inner, sunk, bevel = disc - inset, disc - inset - width, style.sunk, style.bevel
    require(inset > 0.0 and 0.0 < bevel < min(height, 0.5 * width), "The pendant's rim needs a width and a height, set in from "
            "the disc's edge, and a bevel smaller than its height and half its width")
    boss, rise = style.boss
    _, strip_thickness = style.strip
    require(0.0 < sunk < thickness and min(rise, strip_thickness - sunk) > 0.0, "The pendant's rim, boss and scrolls must "
            "reach into its disc, not through it, and stand out of its face")
    face = 0.5 * thickness
    heights, radii = (np.asarray(shares) for shares in style.edge)
    parts = [lathe(middle, AHEAD, face * heights, disc * radii, sides=style.sides)]
    parts.append(band(middle, AHEAD, [face - sunk, face + height - bevel, face + height, face + height, face + height - bevel, face - sunk],
                      [outer, outer, outer - bevel, inner + bevel, inner, inner], sides=style.sides))
    heights, radii = _dome(style.boss_profile, "The pendant's boss")
    parts.append(lathe(middle, AHEAD, face - sunk + (rise + sunk) * heights, boss * radii, sides=style.boss_sides))
    plane = middle + (face + 0.5 * strip_thickness - sunk) * AHEAD
    parts.append(flat(relief_strokes(style), plane, LEFT, UP, strip_thickness, sides=style.wire_sides))
    return parts


def _hidden_in_the_boss(style, stroke):
    """Refuses a scroll of the relief whose cut end would show: every corner of the first section of its strip, as
    ``flat`` draws it, that stands above the disc's face must lie inside the polygons round the boss at its height. The
    boss is a dome (``_dome``), and so the end those corners bound lies inside it too."""
    boss, rise = style.boss
    heights, radii = _dome(style.boss_profile, "The pendant's boss")
    width, thickness = style.strip
    ahead = (stroke.path[1] - stroke.path[0]) / np.linalg.norm(stroke.path[1] - stroke.path[0])
    across, through = oval(2.0 * math.pi * np.arange(style.wire_sides) / style.wire_sides, FLAT)
    corners = stroke.path[0] + 0.5 * width * across[:, None] * np.array([ahead[1], -ahead[0]])
    # How high above the disc's face each corner stands: the strips' middle lies half their thickness less ``sunk`` above it.
    height = 0.5 * thickness - style.sunk + 0.5 * thickness * through
    above = height > 0.0
    # The polygons round the boss, ``boss_sides`` to a turn, lie inside its round by the cosine of half the angle each spans.
    reach = np.interp(height[above], -style.sunk + (rise + style.sunk) * heights, boss * radii) * math.cos(math.pi / style.boss_sides)
    require(bool(np.all(height[above] < rise) and np.all(np.linalg.norm(corners[above], axis=1) < reach)),
            "The pendant's scrolls must spring from under its boss, their cut ends hidden in it")


def relief_strokes(style=PendantStyle()):
    """The four scrolls of the disc's relief, drawn flat on its face, across it (+X) and up it (+Z) from its middle: one
    on each diagonal, springing from under the boss, where its cut end is hidden, each ``relief_gap`` clear of every other
    and of the rim."""
    start, heading, length, turn, tighten = style.scroll
    width, _ = style.strip
    require(style.relief_gap > 0.0, "The pendant's scrolls need a gap between them and the rim")
    strokes = []
    for quarter in range(4):
        out = math.radians(45.0 + 90.0 * quarter)
        strokes.append(Stroke(curl((start * math.cos(out), start * math.sin(out)), out + math.radians(heading), length,
                                   math.radians(turn), tighten, style.step, width), width))
    # The four are turned copies of one another: where one begins, they all do, and if one would run into itself, they
    # all would.
    untangled(strokes[0].path, 0.5 * width, "A scroll of the pendant's relief")
    _hidden_in_the_boss(style, strokes[0])
    disc, _ = style.disc
    inset, rim_width, _ = style.rim
    reach = max(float(np.linalg.norm(stroke.path, axis=1).max()) for stroke in strokes) + 0.5 * width
    # The rim's inner edge is a polygon of ``sides`` corners on the circle of its radius, its sides nearer the middle by
    # the cosine of half the angle each spans.
    require(reach + style.relief_gap <= (disc - inset - rim_width) * math.cos(math.pi / style.sides),
            "The pendant's scrolls must keep inside its rim")
    require(min(apart(first.path, second.path) for index, first in enumerate(strokes) for second in strokes[index + 1:]) - width
            >= style.relief_gap, "The pendant's scrolls must keep apart")
    return strokes


# ---------------------------------------------------------------------------------------------------------------- props

def made(flute_style=FluteStyle(), sword_style=SwordStyle(), scabbard_style=ScabbardStyle(), pendant_style=PendantStyle()):
    """Every prop, ``{name: Prop}``. Each tassel is drawn from a stream of its own, so that changing one leaves the others
    as they were; a second tassel on one prop, drawn after the first from the same stream, would change whenever the first
    did, and would need a stream spawned for it. The flute, and the sword with its scabbard, are refused over their
    budgets."""
    streams = [np.random.default_rng(seed) for seed in np.random.SeedSequence(SEED).spawn(4)]
    result = {"Flute": flute(streams[0], flute_style), "Sword": sword(streams[1], sword_style),
              "Scabbard": scabbard(streams[2], sword_style, scabbard_style), "Pendant": pendant(streams[3], pendant_style)}
    budget(faces(result["Flute"].pieces), FLUTE_FACES, "The flute")
    budget(faces(result["Sword"].pieces) + faces(result["Scabbard"].pieces), SWORD_FACES, "The sword with its scabbard")
    return result
