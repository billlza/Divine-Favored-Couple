"""Skin, lip furrows and the transition from lid to tear film in the H head's rest frame.

No camera coordinates. The edge of an eyelid crosses two texture sets. Transfer the
same distance and upper/lower labels onto both, then shade in millimetres on the skin.
"""

import numpy as np

from . import auricle, hairline
from .loom import smooth
from .planes import falloff

LID_RINGS = 10


def lid_field(model, head_vertex):
    """Two attributes per point, ring number from the waterline and upper lid weight."""
    from lib import measure

    ids = head_vertex >= 0
    index = head_vertex[ids]
    if len(np.unique(index)) != len(index) or not len(index) or index.max() >= len(model.neutral):
        raise ValueError("Invalid portrait correspondence")
    slot = np.full(len(model.neutral), -1, dtype=int)
    slot[index] = np.flatnonzero(ids)
    result = np.empty((len(head_vertex), 2), dtype=np.float32)
    result[:] = (LID_RINGS, .5)
    for side in ("L", "R"):
        for i, (top, bottom) in enumerate(measure.lid_rings(model, side, LID_RINGS)):
            if not np.array_equal(top[[0, -1]], bottom[[0, -1]]) or np.any(slot[np.r_[top, bottom]] < 0):
                raise ValueError("Incomplete lid correspondence")
            result[slot[top[1:-1]]] = i, 1.
            result[slot[bottom[1:-1]]] = i, 0.
            result[slot[top[[0, -1]]]] = i, .5
    return result


def tear_film(samples):
    """Coverage along the lid rings. Reflections are evaluated on the moving surface."""
    if samples.ndim != 2 or samples.shape[1] != 5 or not np.isfinite(samples).all():
        raise ValueError("Invalid tear film samples")
    x, _, _, ring, upper = samples.T
    if np.any((ring < 0) | (ring > LID_RINGS) | (upper < 0) | (upper > 1)):
        raise ValueError("Invalid tear film coordinates")
    # The meniscus is deepest at the medial pool, then thins out between
    # lash roots. Its two edges track the upper and lower banks separately.
    span = np.abs(x)
    duct = falloff(span - 19.76, 2.97)
    rim = 1.79 + .28 * smooth(20., 27., span)
    roll = falloff(ring - rim, .67 + .35 * duct)
    lake = duct * falloff(ring - 1.41, 1.2)
    film = np.maximum(roll * (.93 - .58 * upper), lake)
    width = smooth(12., 17., span) * smooth(49., 43., span)
    return film * width * smooth(3.96, 2.98, ring)


def _waterline(pigment, x, ring, upper, swirl):
    """Tint both lids and return the roughness and height of the rim."""
    lateral = np.abs(x)
    # The very narrow wet margin meets a warmer, darker strip at the base of
    # the lashes. A subdued fold lies above that strip, following its curvature.
    # LID_RINGS is the neutral value on every vertex outside the eyelids.
    lid = smooth(float(LID_RINGS), LID_RINGS - 2., ring)
    line = smooth(3.44 + 1.46 * upper, 2., ring)
    rim = lid * falloff(ring - 1.6, 1.06)
    curl = smooth(14., 25., lateral)
    crease = lid * falloff(ring - 5.86, .68) * upper * curl
    lower = lid * falloff(ring - 4.6, 2.67) * (1. - upper)
    pigment -= line[:, None] * (.253, .324, .357)
    # Skin darkens under the roots. Fade across the wet inner wall where
    # the lash line turns toward the globe. Keep the tear duct warm.
    root = line * upper * curl * smooth(.13, 2.46, ring)
    root *= .913 + .087 * np.sin(x * 4.1 + .8 * swirl)
    pigment -= root[:, None] * (.523, .486, .441)
    lid_edge = upper * smooth(3., .31, ring)
    pigment -= lid_edge[:, None] * (.168, .289, .296)
    pigment -= crease[:, None] * (.241, .282, .271)
    # The plane beneath the waterline turns away from the light. Follow
    # the measured orbital rings, especially under the outer canthus.
    shade = lid * falloff(ring - 5.01, 2.08) * (1. - upper) * smooth(12., 27., lateral)
    # Below the wet edge the colour should recover before the cheek.
    # A broad painted trough here duplicates geometric occlusion.
    pigment -= lower[:, None] * (.054, .061, .071)
    pigment -= shade[:, None] * (.018, .016, .019)
    # The first visible band runs along the inner wall of the lower lid.
    # Wet skin darkens underneath the globe. The meniscus turns out into air.
    trough = (1. - upper) * smooth(2.78, .72, ring)
    wet = lid * (1. - upper) * falloff(ring - 2.19, .67)
    wet *= (.82 + .18 * swirl) * (.5 + .5 * smooth(16., 25., lateral))
    # The narrow pink conjunctiva gives way to the broken row of lower
    # lash roots. Do not carry this pigment into the infraorbital fold.
    roots = (1. - upper) * falloff(ring - 2.91, .83) * smooth(15., 24., lateral)
    roots *= .86 + .14 * np.sin(3.26 * x + 1.1 * swirl)
    # The meniscus breaks into small patches close to the lash roots.
    # Give those patches a smoother surface and retain the darker
    # contact where the lower lid turns in under the cornea.
    film = wet * (.5 + .5 * np.sin(1.87 * x + 2.1 * swirl))
    pigment *= 1. - (trough * smooth(1.97, .59, ring))[:, None] * (.18, .21, .23)
    # The dark line cools approaching the outer canthus. Keep the
    # residual warmth on the root itself, clear of the dry cheek.
    pigment -= roots[:, None] * (.189, .231, .253)
    pigment -= trough[:, None] * (.435, .521, .547)
    # The inner return receives only reflected light. Darken the
    # return itself without extending the trough onto the whole lid.
    return_edge = (1. - upper) * falloff(ring - 1.66, .64)
    pigment *= 1. - return_edge[:, None] * (.24, .215, .19)
    pigment += wet[:, None] * (.021, .042, .009)
    # Shade the recess below the wet edge and the upper fold. Both
    # follow their respective lid rings through the closing pose.
    # Stop before the cheek. Compounding the crease, shadow and
    # recess across the full orbit painted a second dark lower lid.
    recess = (1. - upper) * lid * falloff(ring - 2.42, .89)
    socket = lid * falloff(ring - 5.12, 2.1) * upper * curl
    pigment *= 1. - recess[:, None] * (.242, .268, .270)
    pigment *= 1. - socket[:, None] * (.208, .251, .233)
    # The inner wall sits in the shadow of both lids. Keep the warm
    # glint on the narrow wet surface, inside the darker folded rim.
    fold = lid * falloff(lateral - 19.5, 3.5) * falloff(ring - 2.75, 1.78)
    pigment *= 1. - fold[:, None] * (.245, .281, .302)
    tear_duct = lid * falloff(lateral - 19.3, 1.91) * falloff(ring - 1.54, .87)
    # The pad is warm, with a darker contact line where the inner
    # lining turns away. Taper along the eyelid, not around the pupil.
    wall = lid * falloff(lateral - 20.7, 3.05) * falloff(ring - 1.8, 2.05)
    pigment *= 1. - wall[:, None] * (.308, .427, .429)
    pigment += tear_duct[:, None] * (.11, .021, .012)
    roughness = .083 * shade + .102 * crease - (.175 + .102 * upper) * rim
    roughness -= .062 * wet + .108 * film + .105 * lid_edge + .155 * tear_duct
    relief = .072 * rim - .055 * crease + .156 * wet + .092 * film - .166 * trough + .062 * lid_edge
    relief += .14 * tear_duct - .083 * wall
    return roughness, relief


def _vermilion(pigment, x, depth, z, swirl, grain):
    """Carry the colour, roughness and height of the folds to the lip seam."""
    lateral = np.abs(x)
    # The lips are modelled open on this chart. Recesses in the vermilion run
    # towards the seam and vary in depth as they cross the central tubercle.
    core = smooth(22., 12., lateral) * smooth(-99., -106., depth)
    delta = z + 36.9 - .006 * x**2
    lip = core * smooth(9.4, 5.1, np.abs(delta))
    fold = np.cos(4.57 * x + .038 * x * delta + .54 * np.sin(1.71 * x) + .39 * swirl)
    furrow = lip * np.maximum(0., fold) ** 5 * (.58 + .34 * grain)
    # Pigment gives way to skin at the two peaks of the upper lip. The
    # inner roll retains its red even as the broader plane catches light.
    bow = smooth(1., 7.1, delta) * lip * falloff(x, 13.)
    pigment += lip[:, None] * (.364, .089, -.176)
    pigment += bow[:, None] * (.249, .537, .503)
    # The sharpest turn is along the inner roll, especially where the
    # two edges meet at the corners. Let the lower plane keep its light.
    seam = lip * falloff(delta, 1.72) * smooth(-109., -105., depth)
    return_edge = lip * falloff(delta + 2.1, 1.68)
    pigment -= return_edge[:, None] * (.289, .344, .269)
    corners = falloff(lateral - 18.1, 5.7) * falloff(delta, 2.46) * smooth(-87., -97., depth)
    pigment -= corners[:, None] * (.565, .629, .599)
    pigment -= furrow[:, None] * (.284, .36, .309)
    upper = lip * falloff(delta - 4.7, 2.2)
    pigment += upper[:, None] * (.078, .118, .129)
    plane = falloff(delta + 6.48, 2.71) * falloff(lateral - 12., 4.95) * core
    pigment += plane[:, None] * (.217, .439, .460)
    # The lip rolls back into the mouth. The upper plane stays close
    # to the colour of the skin. Most of the warmth sits at the wet edge.
    fold_in = falloff(delta - 3.26, 1.38) * core * smooth(16., 10., lateral)
    pigment += fold_in[:, None] * (-.097, .216, .192)
    margin = falloff(delta + .475, 1.47) * core * smooth(14., 9., lateral)
    colour = pigment - seam[:, None] * (.762, .711, .645)
    colour *= 1. - margin[:, None] * (.073, .414, .294)
    return colour, lip, bow, furrow


def response(samples):
    """Return linear RGB gain, roughness change and relief in texels at 2K."""
    if samples.ndim != 2 or samples.shape[1] != 5 or not np.isfinite(samples).all():
        raise ValueError("Invalid portrait samples")
    x, depth, z, ring, upper = samples.T
    if np.any((ring < 0) | (ring > LID_RINGS) | (upper < 0) | (upper > 1)):
        raise ValueError("Invalid lid coordinates")
    lateral = np.abs(x)
    area = smooth(-43., -89., depth) * smooth(-83., -59., z) * smooth(82., 55., z)
    # Resolve slightly warmer capillary clusters at the cheek and a cooler plane
    # under the arch. Phase variation only breaks up the lashes and lip folds.
    swirl = np.sin(.83 * x + 1.24 * z) * np.cos(.62 * depth - 1.73 * x)
    grain = np.sin(4.63 * x + 7.71 * z + 2.2 * swirl) * np.cos(10.5 * x - 3.55 * z + .87 * depth)
    temple = falloff(lateral - 48., 15.) * falloff(z - 22., 18.)
    apple = falloff(lateral - 38., 24.) * falloff(z + 3., 17.)
    nose = falloff(lateral, 8.7) * falloff(z + 7., 5.7)
    bridge = falloff(lateral, 12.6) * smooth(-2.8, 5.1, z) * smooth(37., 21., z)
    pigment = np.ones((len(x), 3), dtype=np.float32)
    # Keep the warm lining of the lids and lip folds. Only exposed
    # facial skin takes the lower reflectance measured on the cheeks.
    pigment += area[:, None] * (.193, .224, .304)
    # Carry the cheek tone up to the narrow lower rim. Fading this
    # layer across the entire orbit leaves a second, bright shelf.
    boundary = smooth(4., 10., ring)
    boundary += (1. - boundary) * (1. - upper) * smooth(1.8, 3.75, ring)
    skin = boundary * smooth(6., 15., abs(z + 36.9))
    pigment -= (skin * area)[:, None] * (.087, .101, .137)
    pigment += (apple * area)[:, None] * (.239, .177, .153)
    pigment -= (temple * area)[:, None] * (.096, .142, .157)
    bounce = area * falloff(z - 12., 8.8) * falloff(lateral - 31., 14.)
    pigment += bounce[:, None] * (.086, .114, .074)
    # Roll the diffuse colour under the lash roots into the cheek plane.
    # Keep the warm medial duct and the narrow reflective film separate.
    plate = area * falloff(z - 19.96, 3.69) * falloff(lateral - 32., 16.)
    plate *= smooth(15., 24., lateral) * smooth(1.6, 3.74, ring)
    # The source complexion already carries a flush below the lashes.
    # Take down the reflected red on the dry roll, fading before the cheek.
    pigment *= 1. - plate[:, None] * (.329, .255, .227)
    # The alar crease turns into the plane below the tip. Keep pigment off
    # the bridge and let the specular response describe that change of plane.
    nostril = falloff(lateral - 12.3, 5.12) * falloff(z + 9.6, 6.26)
    pigment -= (nostril * area)[:, None] * (.122, .188, .209)
    # Warm the rim of the nostril where the side plane rolls into the
    # recess. The columella and the plane above the tip stay lighter.
    ala = falloff(lateral - 7.84, 4.54) * falloff(z + 13.52, 3.77)
    under = ala * smooth(-98., -107.5, depth)
    pigment -= under[:, None] * (.032, .166, .208)
    pigment -= (bridge * area)[:, None] * (.379, .429, .389)
    edge = falloff(lateral - 53., 11.) * falloff(z + 15., 27.) * smooth(-26., -54., depth)
    pigment += edge[:, None] * (.091, .106, .111)
    chin = smooth(-41., -63., z) * smooth(-91., -73., z) * smooth(-70., -93., depth)
    pigment += chin[:, None] * (.24, .165, .226)
    # Let the narrow hollow directly below the lip fall away into the
    # broader chin plane. Keep the oral lining and the neck chart clear.
    fold = falloff(lateral, 12.8) * falloff(z + 49.2, 3.7) * smooth(-89., -98., depth)
    pigment -= fold[:, None] * (.189, .241, .226)

    # The short, rounded plane over the ala picks up a narrower reflection
    # than the cartilage underneath. Let the nostril turn away into shadow.
    sidewall = falloff(lateral - 10.7, 6.42) * falloff(z + 5., 9.8) * area
    bulb = falloff(lateral, 6.55) * falloff(z + 6.1, 6.64) * area
    philtrum = falloff(lateral, 7.3) * falloff(z + 19., 4.9) * area
    pigment -= sidewall[:, None] * (.196, .234, .231)
    pigment -= bulb[:, None] * (.248, .307, .317)
    pigment -= philtrum[:, None] * (.278, .263, .196)
    # The brow ridge turns under the overlapping fringe. Distinguish the
    # thinner skin there from the warmer, more exposed forehead above it.
    brow = smooth(28., 45., z) * smooth(86., 58., z) * smooth(-46., -88., depth)
    brow *= .61 + .39 * falloff(lateral - 30., 19.)
    pigment -= brow[:, None] * (.255, .295, .284)

    lid_roughness, lid_relief = _waterline(pigment, x, ring, upper, swirl)
    colour, lip, bow, furrow = _vermilion(pigment, x, depth, z, swirl, grain)
    roughness = area * (.047 - .037 * nose + .119 * bridge - .019 * apple - .114 * lip)
    # The lower roll catches a softer broken reflection between
    # the vertical folds. The upper bow turns away from that light.
    cushion = lip * falloff(lateral, 10.1) * falloff(z + 41.8, 2.68)
    roughness += .158 * brow - .055 * bow - .113 * cushion + .057 * fold
    roughness += lid_roughness + .059 * furrow + .072 * plate
    # The rim turns into shadow at the lower edge of the nose.
    roughness += .256 * under + .062 * sidewall - .044 * bulb + .097 * philtrum
    # Follow the roll of cartilage down from the tip. A wider lobe
    # over the dome blends into a narrow reflection on each wing. Keep
    # the opening matte so a moving light cannot outline the nostril.
    height = z + 6.15 + .26 * (lateral - 6.4)
    crest = falloff(lateral - 6.85, 3.78) * falloff(height, 2.66)
    crest *= smooth(-100., -109., depth) * (1. - under)
    roughness -= .132 * crest
    # The top of the cartilage can hold a narrow wet reflection. Fade
    # it before the dry return into the bow, following the rest chart so
    # the highlight remains mobile and independent of the lip pose.
    roll = falloff(lateral - 5.2, 3.7) * falloff(z + 2.9, 2.36)
    roughness -= .048 * roll * smooth(-109., -115., depth)
    dry = falloff(lateral, 8.9) * falloff(z + 26., 3.19)
    dry *= smooth(-101., -108., depth) * smooth(-31., -28., z)
    roughness += .157 * dry
    colour *= 1. - under[:, None] * (.062, .137, .16)
    # The sheltered inner return is warmer and darker than the wing.
    return_wall = falloff(lateral - 7.3, 3.2) * falloff(z + 13.76, 1.62)
    colour *= 1. - (return_wall * smooth(-91., -105., depth))[:, None] * (.041, .061, .073)
    # The cavity beneath the wing sees the cheek. The low contrast
    # lining occludes reflected light without a hard black contour.
    neck = falloff(lateral - 7.6, 3.31) * falloff(z + 12.5, 2.54)
    occluded = neck * smooth(-112., -104., depth) * smooth(-94., -101., depth)
    colour *= 1. - occluded[:, None] * (.25, .24, .211)
    # Keep the few visible pigment flecks separate from pore height.
    # Their centres are intrinsic to the cheek, away from both lid rims.
    cheek = smooth(-77., -94., depth) * smooth(14., 3., z)
    freckles = ((-28., -16., .57, .264), (-39., -7., .34, .203),
                (-23., -13., .24, .146), (36., -4., .27, .124))
    for u, v, size, dye in freckles:
        spot = cheek * falloff(x - u, size) * falloff(z - v, size * .85)
        colour *= 1. - (dye * spot)[:, None] * (.78, 1.18, 1.23)
    # Mute the red lacquer at the lower roll while leaving the narrow
    # wet inner seam and the corners distinct from the surrounding skin.
    colour *= 1. - lip[:, None] * (.064, .028, .067)
    # Vascular warmth is concentrated around the cartilage rather than
    # running in a long grey stripe from the brow to the nasal crest.
    colour += (sidewall + bulb + .37 * bridge * area)[:, None] * (.108, .079, .086)
    roughness += .056 * lip
    relief = lid_relief - .229 * furrow
    return np.column_stack((colour, roughness, relief)).astype(np.float32)


def tint(pigment, delta):
    """Darker tints absorb light. Lighter ones use only the remaining reflectance."""
    if (pigment.shape != delta.shape or not np.isfinite(delta).all() or np.max(np.abs(delta)) > 1
            or not np.all((0 <= pigment) & (pigment <= 1))):
        raise ValueError("Invalid skin tint")
    return pigment * (1 + delta * (1 - np.where(delta > 0, pigment, 0)))


def emboss(normal, height):
    """Add non-periodic relief to the tangent slopes. Top rows have increasing V."""
    if (height.ndim != 2 or min(height.shape) < 2 or normal.shape != (*height.shape, 3)
            or not np.isfinite(height).all() or not np.isfinite(normal).all()):
        raise ValueError("Invalid skin relief")
    down, right = np.gradient(height)
    result = normal.copy()
    result[:, :, 0] -= right * normal[:, :, 2]
    result[:, :, 1] += down * normal[:, :, 2]
    length = np.linalg.norm(result, axis=2, keepdims=True)
    if np.any(length < 1.e-8):
        raise ValueError("Degenerate skin normal")
    return result / length


def skin_detail(samples, base, neutral):
    """Apply one surface treatment across the chart cuts at the ear and neck.

    The body has no source roughness bake. Fade both sides to the shared skin
    value at the cut, keeping the variation in millimetres on the sculpture.
    The returned roughness channel is the adjustment to each chart's base.
    """
    detail = response(samples)
    if base.shape != (len(samples),) or not np.all((0 <= base) & (base <= 1)) or not 0 < neutral < 1:
        raise ValueError("Invalid skin roughness")
    x, depth, z = samples[:, :3].T
    width = np.abs(x)
    neck = smooth(-51., -77., z) * smooth(-232., -180., z) * smooth(89., 61., width)
    neck *= smooth(-65., -45., depth) * smooth(82., 53., depth)
    ear = smooth(43., 56., width) * smooth(105., 85., width) * smooth(-63., -37., z) * smooth(49., 26., z)
    ear *= smooth(-42., -22., depth) * smooth(51., 21., depth)
    join = np.maximum(neck, ear)
    # A little warmth on the pinna, strongest at the edge of the helix.
    detail[:, :3] += (ear * smooth(58., 69., width))[:, None] * (.039, -.038, -.054)
    # At the temple the same millimetre occupies several face texels
    # but less than one nape texel. Keep the common lobe at a lower
    # frequency there. The two normal maps still carry the fine pores.
    # Cartilage takes a slightly narrower highlight. The shaded neck
    # becomes more diffuse as it enters the collar.
    detail[:, 3] += join * (neutral - base)
    detail[:, 3] += .013 * neck * smooth(-98., -151., z) - .012 * ear * smooth(53., 75., width)
    auricle.shade(samples[:, :3], detail)
    hairline.shade_roots(samples, detail)
    return detail


def microrelief(samples, detail, variation):
    """Vary skin in millimetres, independently of chart, texel pitch and camera.

    The same coarse field carries the warmth across the neck and the ear.
    Keep pore-scale relief on the higher-density face chart. Nape and hands
    already have a full tangent-space pore bake.
    """
    p = samples[:, :3]
    x, depth, z = p.T
    face = smooth(-43., -89., depth) * smooth(-83., -59., z) * smooth(82., 55., z)
    blend = smooth(-204., -173., z) * smooth(107., 89., abs(x)) * smooth(81., 49., depth)
    coarse = variation(p, 4.82)
    cells = variation(p, .73)
    pores = variation(p, .243)
    mottling = smooth(6., 19., abs(x))
    # Only low-frequency vascular changes and a light scatter of
    # freckles belong in the dye. The pores catch light through their
    # normal and roughness channels under the moving key.
    tint = (.47 * coarse + .22 * cells) * blend + .85 * cells * face
    tint *= .57 + .43 * mottling
    # Pigment varies much less in a dark lash root or a bright lip
    # fold. Use the available contrast on both sides of the local mean.
    contrast = 1. - np.abs(detail[:, :3] - 1.)
    # A separate capillary field changes hue over small patches. It
    # shares no frequencies with the normal-map pore highlights.
    vascular = variation(p, 1.83) * face * mottling
    pigment = tint[:, None] * (.118, .152, .149) + vascular[:, None] * (.052, -.066, -.079)
    detail[:, :3] += pigment * smooth(0., .54, contrast)
    # Vary the pore diameter and slope over the high cheek, nose and
    # forehead. Avoid the lip and the narrow, moist edge of the eye.
    dry = smooth(2.5, 6., samples[:, 3]) * smooth(7., 14., abs(z + 37.))
    relief = face * dry * (.67 + .33 * mottling)
    detail[:, 3] += .015 * coarse * blend + (.056 * cells + .063 * pores) * face
    detail[:, 3] += relief * (.033 * coarse + .048 * cells)
    detail[:, 4] += (.057 * cells + .108 * pores) * face
    detail[:, 4] += relief * (.122 * cells + .161 * pores)


def exposed_roughness(field):
    """The same dielectric broadening as the Metal skin pass, for scalar USD maps."""
    if not np.all((0 <= field) & (field <= 1)):
        raise ValueError("Invalid baked skin roughness")
    base = np.clip(field, .27, .82)
    return np.minimum(.92, base + .063 + .042 * smooth(.30, .52, base))


def filtered(field, uv):
    """Sample a scalar image in Blender UVs, checking that the footprint fits the chart gutter."""
    if (field.ndim != 2 or min(field.shape) < 2 or uv.ndim != 2 or uv.shape[1] != 2
            or not uv.size or not np.isfinite(uv).all()):
        raise ValueError("Invalid skin map or texture coordinates")
    rows, cols = field.shape
    x = uv[:, 0] * cols - .5
    y = (rows - .5) - uv[:, 1] * rows
    if np.any((x < 0) | (y < 0) | (x > cols - 1) | (y > rows - 1)):
        raise ValueError("Skin texel outside chart gutter")
    i = np.minimum(x.astype(int), cols - 2)
    j = np.minimum(y.astype(int), rows - 2)
    u, v = x - i, y - j
    top = field[j, i] * (1. - u) + field[j, i + 1] * u
    bottom = field[j + 1, i] * (1. - u) + field[j + 1, i + 1] * u
    return top * (1. - v) + bottom * v


def atlas(source, texture_set, roughness):
    """Read the bake's actual triangulation. Fill the unused margin for filtered sampling."""
    from hand_surface import variation
    from lib import bake, skin, skinatlas
    from uv_fields import bleed, raster

    size = len(roughness)
    if roughness.shape != (size, size) or not size:
        raise ValueError("Expected a square roughness atlas")
    mesh = source.bake
    faces = np.searchsorted(mesh.starts[1:], mesh.triangles[:, 0], side="right")
    xyz = mesh.points * 1000.
    centre = xyz[mesh.corners[mesh.triangles]].mean(axis=1)
    x, y, z = centre.T
    region = (np.abs(x) < 115) & (y < 88) & (z < 113) & (z > -250)
    surface = np.isin(mesh.slot[faces], (skinatlas.SKIN, skinatlas.BODY))
    corners = mesh.triangles[(mesh.texture_set[faces] == texture_set) & surface & region]
    lids = lid_field(source.sitter.base.model, source.figure.head_vertex)
    chart = raster(np.column_stack((xyz, lids)), mesh.corners[corners], mesh.uv[corners], size)[::-1]
    covered = np.isfinite(chart[:, :, 0])
    if not np.any(covered):
        raise ValueError("Empty portrait chart")
    # Colour, roughness and relief travel with the original skin chart.
    # Use a separate channel for the water film so it never enters the
    # baked pigment or the pore normal.
    channels = np.zeros((size, size, 6), dtype=chart.dtype)
    result, film = channels[:, :, :5], channels[:, :, 5]
    # Store deviations from the unchanged complexion outside the selected islands.
    for start in range(0, size, 96):
        mask = covered[start:start + 96]
        if not mask.any():
            continue
        base = roughness[start:start + 96][mask]
        samples = chart[start:start + 96][mask]
        detail = skin_detail(samples, base, skin.BODY_ROUGHNESS)
        microrelief(samples, detail, variation)
        detail[:, :3] -= 1.
        result[start:start + 96][mask] = detail
        if texture_set == skinatlas.HEAD_SET:
            film[start:start + 96][mask] = tear_film(samples)
    if texture_set == skinatlas.BODY_SET:
        from . import travel_hands

        travel_hands.apply(source, texture_set, result, covered)
    bleed(channels, covered, bake.MARGIN)
    return result, film
