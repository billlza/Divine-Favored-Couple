"""Two editable shape targets in the coordinate system of a moving joint.

The mesh morphs before the character joint is applied. The reference still
remains the rest shape, so the static USD and the real-time mesh agree there.
"""

from math import exp, sin, cos
import numpy as np
from drape_checks import COMPANION_DRAPES, DRAPES, GRIPS, RESPONDENTS, RESPONSES, SPEAKERS


def sculpt(mesh, deform, weight, last_frame, *, names=("Gather", "Settle")):
    """Author a pair of surfaces, sampled at the film rate."""
    mesh.shape_key_add(name="Basis", from_mix=False)
    keys = [mesh.shape_key_add(name=n, from_mix=False) for n in names]
    for src, a, b in zip(mesh.data.vertices, keys[0].data, keys[1].data, strict=True):
        a.co, b.co = deform(*src.co)
    for tick in range(last_frame):
        g, s = weight(tick)
        if not (0.0 <= g and 0.0 <= s and g + s < 1.000001):
            raise ValueError(mesh.name)
        for shape, value in zip(keys, (g, s), strict=True):
            shape.value = value
            shape.keyframe_insert("value", frame=tick + 1)


def smooth(a, b, t):
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def seated_fold(x, y, h):
    """Cloth hangs over the raised knees. On impact the pleats spread over
    the stone, retaining a raised seam and two small ridges over the shins."""
    locked = 1.0 - smooth(0.386, 0.835, h)
    crease = exp(-(((h - 0.396) / 0.177) ** 2))
    ripple = 0.011 * sin(28.0 * x + 1.41) * cos(39.0 * h + 0.761)
    gather = (
        x * (1 + 0.067 * locked),
        y - 0.174 * crease + 0.74 * ripple * locked,
        h + 0.126 * locked + 0.017 * crease * cos(33.0 * x),
    )
    # +Y is the back of the garment, hence the weight-bearing underside.
    # The waist stays sewn into the sash when the bottom opens sideways.
    free = 1.0 - smooth(0.393, 0.86, h)
    contour = exp(-(((abs(x) - 0.114) / 0.067) ** 2))
    apron = 0.709 + 0.141 * cos(15.0 * x + h * 3.0)
    flat = y * (0.674 if y > 0 else 0.41 + 0.227 * contour)
    flat += 0.013 * sin(27 * x - 0.31) * apron + 0.009 * sin(23 * h + 12 * x)
    skirt = (
        x + free * (0.192 * x + 0.026 * sin(8 * h + 0.09) + 0.036 * crease),
        y + free * (flat - y) - 0.064 * crease,
        h + free * (0.034 * cos(16 * x + 7 * y) + ripple - 0.031) + 0.014 * crease,
    )
    return gather, skirt


def collapse_weight(t):
    knees = smooth(15.417, 15.765, t)
    floor = smooth(15.756, 16.275, t)
    release = 0.081 * smooth(16.275, 16.396, t) * (1.0 - smooth(16.396, 16.79, t))
    return knees * (1.0 - floor), floor - release


def draped_local(obj):
    """Read shape weights at the current frame without re-tessellating."""
    from action_contact import local

    if not obj.data.shape_keys:
        return local(obj)
    n = len(obj.data.vertices)
    coords = np.empty((n, 3), dtype="f")
    obj.data.vertices.foreach_get("co", coords.ravel())
    rest = coords.astype(float)
    posed = np.ones((n, 4))
    posed[:, :3] = rest
    for shape in obj.data.shape_keys.key_blocks[1:]:
        if shape.value:
            shape.data.foreach_get("co", coords.ravel())
            posed[:, :3] += shape.value * (coords - rest)
    return posed


def is_drape(obj):
    """A portrait lid retains its closure reference in Blender. Its actual
    animation belongs to the authored hinge, never to the hem buffer."""
    keys = obj.data.shape_keys
    if not keys:
        return False
    if "blink_pivot" in obj:
        if (
            list(keys.key_blocks.keys()) != ["Basis", "Closed lids"]
            or keys.key_blocks[1].value != 0
            or "Eyelid sweep" not in obj.data.attributes
        ):
            raise ValueError(f"Unrecognised eyelid target on {obj.name}")
        return False
    return True


def fold_corners(obj, material, block, linear):
    """Keep UV and normal seams, including ones visible only in a target.
    Blender's loop order is checked against the same rest corners that will
    become indexed vertices. The two poses use four Metal float4s per point.
    """
    from book import BASIS
    from export_pingxi import read_array

    data = obj.data
    keys = data.shape_keys.key_blocks
    if (
        list(keys.keys())
        not in (["Basis", "Curl", "Clench"], ["Basis", "Gather", "Settle"], ["Basis", "Speak", "Smile"], ["Basis", "Speak", "Resolve"])
        or not data.shape_keys.use_relative
        or obj.modifiers
        or any(k.value != 0 or k.mute or k.relative_key != keys[0] or k.vertex_group for k in keys[1:])
    ):
        raise ValueError(f"{obj.name} needs two relative poses at rest without modifiers or masks")
    data.calc_loop_triangles()
    tris = data.loop_triangles
    slot = data.materials.find(material)
    mask = read_array(tris, "material_index", 1, np.int32).ravel() == slot
    vi = read_array(tris, "vertices", 3, np.int32)[mask].ravel()
    li = read_array(tris, "loops", 3, np.int32)[mask].ravel()
    basis = read_array(keys[0].data, "co", 3)
    if not np.array_equal(basis[vi] @ BASIS.T, block[:, :3]):
        raise ValueError(f"Changed tessellation for {obj.name}/{material}")
    dst = np.zeros((len(vi), 16), dtype="<f4")
    for start, key in zip((0, 8), keys[1:], strict=True):
        delta = read_array(key.data, "co", 3) - basis
        normals = np.asarray(key.normals_split_get(), dtype="f").reshape(-1, 3)
        if "carpal_centre" in obj:
            from hand_join import join_normals
            # Normals on both folded targets must agree at the same pivot
            # as the custom split normals stored on the rest mesh.
            corners = read_array(data.loops, "vertex_index", 1, np.int32).ravel()
            normals = join_normals((basis + delta)[corners], normals, np.asarray(obj["carpal_centre"]))
        dst[:, start : start + 3] = (delta[vi] @ BASIS.T) @ linear.T
        posed = (normals[li] @ BASIS.T) @ np.linalg.inv(linear)
        lengths = np.linalg.norm(posed, axis=1)
        if not np.all(lengths > 1e-6):
            raise ValueError(f"Collapsed fold on {obj.name} in {key.name}")
        dst[:, start + 4 : start + 7] = posed / lengths[:, None]
    return np.column_stack((block, dst))


def packet(scene, sections, tracks):
    """One dedicated track per active shape pair. A face and a hem may
    share a clock, never an index, triangle range or weight curve.
    """
    from movement import controller

    route = scene["district"]
    required = {}
    if route in GRIPS:
        if route in RESPONDENTS or route in COMPANION_DRAPES or route in RESPONSES:
            raise ValueError("No free morph slot for a grip")
        required[GRIPS[route][0]] = ("grip", ("Curl", "Clench"))
    if route in DRAPES:
        required[DRAPES[route][0]] = ("cloth", ("Gather", "Settle"))
    if route in COMPANION_DRAPES:
        if route not in DRAPES or route in SPEAKERS:
            raise ValueError("Paired garments require two walkers without a dialogue")
        required[COMPANION_DRAPES[route][0]] = ("companionCloth", ("Gather", "Settle"))
    if route in SPEAKERS:
        joint, second = SPEAKERS[route]
        required[joint] = ("expression", ("Speak", second))
    if route in RESPONDENTS:
        joint, second = RESPONDENTS[route]
        if route not in SPEAKERS or joint in required:
            raise ValueError("A dialogue requires two distinct facial tracks")
        required[joint] = ("companionExpression", ("Speak",second))
    for joint in RESPONSES.get(route, ()):
        required[joint] = ("responses", ("Speak", "Resolve"))
    shapes = {}
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render or not is_drape(obj):
            continue
        name = controller(obj)
        if name in shapes or name not in required or name not in tracks:
            raise ValueError(f"Unexpected or shared morph track on {obj.name}")
        field, keys = required[name]
        if list(obj.data.shape_keys.key_blocks.keys()) != ["Basis", *keys]:
            raise ValueError(f"Unexpected {field} shape keys on {obj.name}")
        shapes[name] = obj
    if shapes.keys() != required.keys():
        raise ValueError(f"Missing shapes on {required.keys() - shapes.keys()}")
    bound = {tracks[name] for name in shapes}
    if any((section.track in bound) != (section.targets is not None) for section in sections):
        raise ValueError("A separate track is required for each shape pair")
    # Sampling a Blender frame evaluates every dependency, including the
    # other actors. Read every pair before advancing the shared clock.
    curves = sample_curves(scene, shapes)
    result = {}
    for name, (field, _) in required.items():
        binding = shape_range(sections, tracks[name], curves[name])
        if field == "responses":
            result.setdefault(field, []).append(binding)
        else:
            result[field] = binding
    return result


def sample_curves(scene, shapes):
    if not shapes:
        return {}
    curves = {name: [] for name in shapes}
    try:
        for frame in range(1, scene.frame_end + 1):
            scene.frame_set(frame)
            for name, mesh in shapes.items():
                curves[name].append([round(k.value, 7) for k in mesh.data.shape_keys.key_blocks[1:]])
    finally:
        scene.frame_set(scene["chapter_still"])
    return curves


def shape_range(sections, bone, weights):
    """Keep the order used by the Metal geometry buffer, across all materials."""
    from base64 import b64encode

    offset = 0
    first = None
    blocks = []
    for section in sections:
        if section.track == bone:
            if first is None:
                first = offset
            if offset != first + sum(map(len, blocks)) or len(section.targets) != len(section.points):
                raise ValueError("Non-contiguous shape span")
            blocks.append(section.targets)
        offset += len(section.points)
    if not blocks:
        raise ValueError("Missing morph")
    targets = np.concatenate(blocks).astype("<f4", copy=False)
    return dict(
        track=bone,
        firstVertex=first,
        vertexCount=len(targets),
        targets=b64encode(targets.tobytes()).decode("ascii"),
        weights=weights,
    )
