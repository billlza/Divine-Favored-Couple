"""Measured, continuous silk panels. The blue edging and the inner cuffs keep their own bindings."""

import math

import numpy as np

from .loom import FABRICS, Needle, smooth

SIZE = 2048
MARGIN = .012
NAME = "Silk brocade"

# Lines of tension in the unwrapped upper arm, elbow and cuff. The y value
# runs along the arm, using half the image height for each sleeve. Each
# entry describes two ends, the bow of the centreline and a half-width.
CREASES = (
    # Sloping away from the raised shoulder and gathering at the elbow.
    (.227, .046, .141, .201, -.012, .010),
    (.281, .059, .219, .181, -.019, .014),
    (.325, .082, .269, .185, -.022, .011),
    (.371, .127, .254, .114, -.014, .010),
    (.389, .146, .295, .152, .007, .006),
    (.251, .150, .376, .179, .017, .009),
    (.245, .137, .134, .121, -.009, .006),
    (.183, .208, .099, .132, -.019, .008),
    # The short crests converge under the flexure. The hanging pleats
    # grow longer, shallower and further apart toward the trailing point.
    (.410, .196, .325, .193, .007, .009),
    (.357, .210, .183, .165, .017, .013),
    (.390, .239, .249, .195, -.008, .007),
    (.395, .275, .342, .196, -.012, .008),
    (.442, .236, .307, .223, -.015, .011),
    (.413, .279, .304, .249, -.027, .013),
    (.395, .311, .300, .299, -.018, .010),
    (.309, .251, .098, .183, -.018, .011),
    (.274, .250, .020, .145, -.013, .006),
    (.345, .278, .135, .220, .010, .014),
    (.290, .276, .042, .214, -.012, .010),
    (.223, .297, .068, .269, -.018, .017),
    (.275, .332, .170, .245, .022, .013),
    (.351, .348, .312, .232, -.015, .008),
    # Short bias folds dividing at the elbow. End each pair early
    # enough to leave a broad area of undisturbed silk between fans.
    (.331, .168, .386, .220, .008, .0048),
    (.202, .149, .135, .189, -.006, .005),
    (.167, .280, .071, .248, .009, .006),
    (.394, .287, .273, .329, .012, .009),
    (.455, .323, .509, .279, -.005, .006),
    (.084, .459, .192, .307, .015, .011),
    (.161, .448, .219, .346, -.007, .006),
    (.228, .460, .341, .363, .021, .019),
    (.311, .419, .383, .313, -.008, .009),
    (.365, .451, .504, .364, .013, .013),
    (.431, .429, .565, .314, -.009, .022),
    (.531, .331, .727, .224, -.032, .019),
    (.595, .270, .684, .090, .042, .016),
    (.686, .323, .848, .129, -.022, .026),
    (.673, .399, .778, .260, .015, .013),
    (.775, .460, .940, .274, .024, .022),
    (.809, .264, .953, .083, -.017, .019),
)


def creases(size):
    """Sub-mesh folds, with a tapered crest and a more tightly pressed return.

    Heights are in texels. Vary only the troughs' local occlusion. Highlights
    are computed by the renderer from the normals and the moving light.
    """
    if size < 64 or size % 2:
        raise ValueError("Expected two equal brocade charts")
    axis = (np.arange(size, dtype=np.float32) + .5) / size
    relief = np.zeros((size, size), dtype=np.float32)
    shade = np.zeros_like(relief)
    for half in (0, 1):
        for x0, y0, x1, y1, arc, radius in CREASES:
            if half:
                # The more extended arm opens the elbow and moves the high folds
                # toward the cuff. Keep both patterns off their respective hems.
                y0, y1 = .05 + .88 * y0, .034 + .907 * y1
                arc *= .57
            y0 += half * .5
            y1 += half * .5
            dx, dy = x1 - x0, y1 - y0
            length = math.hypot(dx, dy)
            margin = abs(arc) + 4 * radius
            left, right = np.searchsorted(axis, [min(x0, x1) - margin, max(x0, x1) + margin])
            top, bottom = np.searchsorted(axis, [min(y0, y1) - margin, max(y0, y1) + margin])
            x = axis[None, left:right] - x0
            y = axis[top:bottom, None] - y0
            t = np.clip((dx * x + dy * y) / length**2, 0., 1.)
            bow = 4 * t * (1 - t)
            v = ((dx * y - dy * x) / length - arc * bow) / (radius * (.42 + .58 * bow))
            # A broad return below a crisper lip. The inner crease narrows as it
            # opens out on the bias, so the two ends fade at different rates.
            # A sharper pressure ridge gives way to a broad return. Let
            # the face flatten towards the free end of the pleat.
            ridge = np.exp(-np.square(v / (.39 + .35 * t)))
            trough = np.exp(-np.square((v + .96) / .563))
            return_line = np.exp(-np.square((v + .715 + .163 * t) / (.137 + .152 * t)))
            shoulder = np.exp(-np.square((v - 1.07) / 1.21))
            weight = bow**1.15 * (.66 if half else 1.)
            shape = .63 * ridge + .32 * shoulder - .31 * trough - .23 * return_line
            relief[top:bottom, left:right] += size * radius * .574 * weight * shape
            shade[top:bottom, left:right] += weight * (.53 * trough + .728 * return_line)
    seam = np.minimum(np.minimum(axis, 1. - axis)[None, :], (.25 - abs(axis[:, None] % .5 - .25)))
    free = smooth(MARGIN, .039, seam)
    return relief * free, np.tanh(shade) * free


def lengths(edges):
    """Measure consecutive courses, rejecting collapsed sections before unwrapping."""
    distance = np.linalg.norm(edges, axis=-1)
    if not np.isfinite(distance).all() or np.any(distance < 1.e-7):
        raise ValueError("Pinched or missing course in the sleeve")
    return distance


def coordinates(points, half):
    """Use measured widths at every course without allowing the warp to turn back on itself."""
    if half not in (0, 1) or points.ndim != 3 or points.shape[2] != 3 or min(points.shape[:2]) < 3:
        raise ValueError("Invalid sleeve pattern")
    courses = lengths(np.diff(points, axis=1))
    width = np.pad(np.cumsum(courses, axis=1), ((0, 0), (1, 0)))
    width /= width[:, -1:]
    # Keep half the common pattern to avoid an abrupt bias where the underarm narrows.
    x = .53 * width + .47 * width.mean(axis=0)
    steps = lengths(np.diff(points, axis=0)).mean(axis=1)
    y = np.r_[0., steps.cumsum()]
    y /= y[-1]
    y = .79 * y + .21 * np.linspace(0., 1., len(y))
    return MARGIN + np.stack(np.broadcast_arrays((1 - 2 * MARGIN) * x, half * .5 + (.5 - 2 * MARGIN) * y[:, None]), axis=2)


def _cuff_course(u, y):
    """Both cuffs share a biased opening, one per half of the chart."""
    return y % .5 - .0046 * np.sin(3 * u + .3 * np.sin(6 * u))


def cuff_return(u, y):
    """Shadow, outward roll and intermittent silk stitches of the ivory facing."""
    seam = _cuff_course(u, y)
    edge = seam - .379 + .0024 * np.sin(8 * u + .32 * np.sin(4 * u))
    # The lip folds over the recessed seam on the wrist side. The
    # underlying silk remains visible between individual stitches.
    shadow = np.exp(-((edge + .0039) / .0031)**2)
    lip = np.exp(-((edge - .0017) / .0023)**2)
    phase = np.cos(97 * u + 1.6 * np.sin(6 * u))
    # The back stitch returns on a parallel course, filling the first
    # row's gaps without turning either row into a solid painted line.
    front = np.exp(-((edge - .0067) / .00125)**2) * smooth(-.68, .21, phase)
    back = np.exp(-((edge - .0101) / .00125)**2) * smooth(-.68, .21, -phase)
    thread = np.maximum(front, back)
    free = smooth(.34, .355, seam) * smooth(.405, .393, seam)
    return shadow * free, lip * free, thread * free


def cuff(u, y):
    """A strip of pale blue damask inside the turned white edge on both sleeves.

    U is the angle around a cut sleeve. Each half of the atlas runs from
    shoulder to wrist. The double piping follows the bias of the opening.
    """
    seam = _cuff_course(u, y)
    panel = smooth(.389, .395, seam) * smooth(.478, .472, seam)
    edge = np.minimum(seam - .395, .472 - seam)
    piping = np.exp(-((edge - .0022) / .0016)**2)
    couching = np.exp(-((edge - .0072) / .00094)**2) * (.79 + .21 * np.sin(94 * u))
    # Two interlaced rows, with small lozenges in the spaces between.
    row = 16 * u + .38 * np.sin(2 * u)
    centre = (seam - .4335) / .020
    plait = np.exp(-((np.abs(centre) - .855 * np.abs(np.cos(row))) * 9.1)**2)
    pearl = np.exp(-((np.hypot(centre, np.sin(row)) - .236) * 9.8)**2)
    return panel, piping, couching + (.61 * plait + .58 * pearl) * panel


def pattern(shadow):
    """Twisted silk, pale bamboo sprigs and double lines of contrasting weft above the piping."""
    if shadow.shape != (SIZE, SIZE) or not np.isfinite(shadow).all() or np.min(shadow) < 0 or np.max(shadow) > 1:
        raise ValueError("Invalid occlusion map")
    line = (np.arange(SIZE, dtype=np.float32) + .5) / SIZE
    x, y = line[None, :], line[:, None]
    u, v = math.tau * x, math.tau * y
    twist = np.sin(143 * u - 187 * v + .41 * np.sin(7 * u - 13 * v))
    silk = np.sin(493 * u + .58 * np.cos(11 * v) + .08 * twist) + .84 * np.cos(518 * v - .44 * np.sin(18 * u))
    fibre = .48 * silk + .32 * twist + .22 * np.sin(31 * u + 6 * v + .47 * np.cos(49 * u - 11 * v))
    stitch = Needle(SIZE)
    for start in (0, 500):
        stitch.spray(58, start + 377, .562)
        stitch.spray(88, start + 358, .31)
        stitch.spray(934, start + 394, .611, -1)
        stitch.scroll(314, start + 147, .386)
        stitch.scroll(821, start + 93, .483)
    embroidery = stitch.relief[::-1].copy()
    edge = np.minimum(x, 1 - x) - MARGIN
    bank = .024 + .006 * np.sin(4 * v + .76 * np.cos(8 * v))
    ripples = np.exp(-((edge - bank) / .00175)**2) + .79 * np.exp(-((edge - bank - .006) / .0013)**2)
    thread = np.maximum(embroidery, ripples * smooth(.002, .025, edge))
    # Keep the broad cloth light and make the troughs cooler. Occlusion is
    # local to the worn sleeve and averaged over several points in the gust.
    depth = np.minimum(.83, shadow**.85)
    tint = smooth(.24, .018, edge) + .33 * smooth(.89, 1., np.mod(y * 2, 1))
    raised, pressed = creases(SIZE)
    base = (.819, .807, .789) - tint[..., None] * (.139, .093, .078)
    base *= (1 + .051 * fibre)[..., None]
    base += ((.199, .436, .463) - base) * (.276 * thread)[..., None]
    panel, piping, threadwork = cuff(u, y)
    base *= 1. - panel[..., None] * (.58, .29, .193)
    base *= 1. - piping[..., None] * (.732, .494, .417)
    base += ((.783, .891, .882) - base) * (.72 * threadwork)[..., None]
    base *= 1. - pressed[..., None] * (.282, .302, .275)
    shadow, lip, stitch = cuff_return(u, y)
    base *= 1. - shadow[..., None] * (.47, .37, .298)
    base += ((.89, .92, .88) - base) * (.61 * lip + .80 * stitch)[..., None]
    # At the join the folded edging carries its own dye, so ease out the
    # contact bake within a few threads of that seam.
    at_seam = np.minimum(edge, np.minimum(y % .5, .5 - y % .5) - MARGIN)
    depth *= smooth(0., .019, at_seam)
    base *= 1. - depth[..., None] * (.741, .744, .686)
    base += ((.744, .782, .742) - base) * smooth(.011, 0., at_seam)[..., None]
    relief = 1.067 * raised + .115 * fibre + (1.19 + .174 * twist) * thread
    relief += 2.61 * lip + .94 * stitch - 1.68 * shadow
    relief += .94 * piping + .76 * threadwork - .42 * panel
    # The float changes direction on the double weave. Break the long
    # highlight across the warp without baking lighting into the dye.
    float_yarn = np.sin(26 * u + 4 * v + .9 * np.sin(8 * u - 12 * v))
    crest = np.tanh(np.maximum(raised, 0.) * .15)
    rough = .472 + .032 * fibre + .023 * float_yarn - .111 * thread + .107 * pressed - .076 * threadwork
    rough -= .072 * crest
    rough += .113 * shadow - .061 * lip - .097 * stitch
    return base, relief, rough


def selvedge(points):
    """Lay a single strip of Reed along the dropped seam, measured in the playing pose.

    Both sides share the same length coordinate. The weave crosses the fold
    exactly once. Mirroring V at the seam would flip the relief on one half.
    """
    if points.ndim != 3 or points.shape[2] != 3 or min(points.shape[:2]) < 2:
        raise ValueError("Invalid sleeve edging")
    steps = lengths(np.diff(points, axis=0)).mean(axis=1)
    along = np.r_[0., steps.cumsum()] / FABRICS["Reed"].scale
    width = np.pad(lengths(np.diff(points, axis=1)).cumsum(axis=1), ((0, 0), (1, 0)))
    # The two fine waves, parallel lines and rolled edge occupy the last
    # quarter of Reed. Keep the same winding as the main sleeve chart.
    across = .986 - .242 * width / width[:, -1:]
    return np.stack(np.broadcast_arrays(along[:, None], across), axis=-1)


def spreads(obj, posed, columns, half):
    """Cut the exposed face of the bag at the two bound edges, following its original winding."""
    from lib.paths import require

    mesh = obj.data
    material = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("material_index", material)
    panels = material.reshape(-1, columns)
    height = int((panels[:, 0] == 0).sum())
    require(0 < height < len(panels) and np.all(panels[:height] == 0) and np.all(panels[height:] != 0),
            f"Non-rectangular main panel on {obj.name}")
    require(columns % 4 == 0 and columns >= 16 and mesh.materials[1].name == "Silk Reed", "Incorrect sleeve edge")

    # The lowest point of a vertical section is three quarters of a turn
    # from the outer ridge. Two panels on either side follow this narrow hem.
    bottom = 3 * columns // 4
    start, stop = bottom - 2, bottom + 2
    panels[:height, start:stop] = 1
    mask = material == 0
    mesh.polygons.foreach_set("material_index", material)
    grid = posed.reshape(-1, columns, 3)[:height + 1]
    order = np.arange(stop, columns + start + 1) % columns
    vertices = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", vertices)
    vertices = vertices.reshape(-1, 4)
    charts = np.empty((len(mesh.loops), 2), dtype=np.float32)
    uv = mesh.uv_layers["Sleeve"].uv
    uv.foreach_get("vector", charts.ravel())
    charts = charts.reshape(-1, 4, 2)
    brocade = coordinates(grid[:, order], half)
    main = vertices[mask]
    charts[mask] = brocade[main // columns, (main - stop) % columns]
    # Store the cut on corners so the brocade can end at its own gutter.
    edge = np.zeros_like(panels, dtype=bool)
    edge[:height, start:stop] = True
    trim = selvedge(grid[:, start:stop + 1])
    loops = vertices[edge.ravel()]
    charts[edge.ravel()] = trim[loops // columns, loops % columns - start]
    uv.foreach_set("vector", charts.ravel())
    return vertices[mask], charts[mask]


def lining():
    """Dress the musician in the pale blue facing and the inner shirt from the river study."""
    import bpy
    from lib import texture
    from lib.paths import require
    from surface_image import tile

    from .loom import RIVER_SILK, yardage

    for name, dyes in RIVER_SILK.items():
        material = bpy.data.materials["Silk " + name]
        bsdf = material.node_tree.nodes["Principled BSDF"]
        link, = bsdf.inputs["Base Color"].links
        node = link.from_node
        require(node.image.name == name + ".png", f"Missing {name} cloth on the river")
        width, height = node.image.size
        require(width == height == 1024, f"Unexpected size of the {name} repeat")
        base, _, _ = yardage(name, width, dyes=dyes)
        node.image = tile("Bank" + name + ".png", texture.srgb(base[::-1]))
        material["albedoMap"] = node.image.name


def finish(sleeves, columns):
    import bpy
    from lib import texture
    from lib.paths import require
    from surface_image import glaze
    from uv_fields import raster
    from workshop import MAT

    from . import occlusion
    from .binding import positions

    scene = bpy.context.scene
    original = scene.frame_current
    require(len(sleeves) == 2 and [o.name for o in sleeves] == ["Falling outer sleeve R", "Falling outer sleeve L"] and
            len(sleeves[0].data.vertices) == len(sleeves[1].data.vertices), "Missing or swapped brocade panels")
    graph = bpy.context.evaluated_depsgraph_get()
    charts = [spreads(obj, positions(obj.evaluated_get(graph)), columns, half) for half, obj in enumerate(sleeves)]
    blockers = [scene.objects[name] for name in ("Silk wrist inset R", "Silk wrist inset L", "Tailored robe")]
    count = len(sleeves[0].data.vertices)
    samples = []
    try:
        for frame in (1, 118, 327):
            scene.frame_set(frame)
            samples.append(occlusion.sample(sleeves, blockers=blockers))
    finally:
        scene.frame_set(original)
    indices = np.vstack([corners + i * count for i, (corners, _) in enumerate(charts)])
    uv = np.vstack([panel for _, panel in charts])
    shade = np.mean(samples, axis=0)
    values = raster(shade[:, None], indices, uv, SIZE)[:, :, 0]
    occupied = np.isfinite(values)
    require(occupied.mean() > .92, "Incomplete sleeve chart")
    print(f"Silk relief {len(indices)} quads, {occupied.mean():.2%} atlas, "
          f"local occlusion {shade.min():.4f} to {shade.max():.4f}", flush=True)
    # The two islands fill rectangles. Extrude the boundary value exactly through each gutter.
    for half, mask in zip(np.split(values, 2), np.split(occupied, 2), strict=True):
        top, bottom = np.flatnonzero(mask.any(axis=1))[[0, -1]]
        left, right = np.flatnonzero(mask.any(axis=0))[[0, -1]]
        require(mask[top:bottom + 1, left:right + 1].all(), "Gap inside the silk panel")
        half[:top] = half[top]
        half[bottom + 1:] = half[bottom]
        half[:, :left] = half[:, left:left + 1]
        half[:, right + 1:] = half[:, right:right + 1]
    base, height, roughness = pattern(values)
    glaze(NAME, texture.srgb(base), roughness, height=height, repeat=False)
    MAT[NAME].node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = .11
    for obj in sleeves:
        obj.data.materials[0] = MAT[NAME]
