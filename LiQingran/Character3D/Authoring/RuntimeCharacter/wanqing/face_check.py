"""Check contacts on the moving face, including the frames between authored samples."""

from itertools import pairwise

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pxr import UsdGeom, UsdSkel

from . import dermis, expression, eyelids, stage_face
from .binding import positions
from .validation import check, lid_offsets, read_mesh


def lid_patch(face, side):
    """Select the skin on the outside, stopping above the interior lining of the socket."""
    ids = np.asarray(face[f"lid_skin_{side}"])
    check(len(ids) >= 190 and np.array_equal(ids, np.unique(ids)), f"Missing eyelid rings on {side}")
    selected = np.zeros(len(face.data.vertices), dtype=bool)
    selected[ids] = True
    tri = np.asarray([p.vertices[:] for p in face.data.polygons])
    triangles = tri[selected[tri].all(axis=1)]
    check(len(triangles) > 270, f"Incomplete lid margin on {side}")
    return ids, np.searchsorted(ids, triangles)


def check_canthus(face, skin, eye, centre, side):
    """Scan the open outer corner at 0.1 mm horizontally and 0.19 mm vertically.

    A globe can clear the whole lid during a blink and still stop short of
    the corner, leaving the socket lining visible from the front. The eyelid
    carries the complexion map and the lining uses the body chart.
    """
    sign = 1 if side == "L" else -1
    forward = Vector((0., 1., 0.))
    exposed = 0
    for z in np.linspace(-.0016, .0022, 21):
        for x in np.linspace(.012, .0167, 48):
            start = Vector(centre + (sign * x, -.032, z))
            _, _, index, cover = skin.ray_cast(start, forward)
            _, _, _, depth = eye.ray_cast(start, forward)
            if depth is not None and (cover is None or depth < cover):
                exposed += 1
            else:
                check(index is not None, f"Opening through the socket on {side}")
                slot = face.data.polygons[index].material_index
                check(face.data.materials[slot].name == "Complexion", f"Exposed socket at {side} outer corner")
    check(exposed > 300, f"Outer corner covered by the lid on {side}")


def measure(positions, triangles, tree, centre):
    forward = centre[1] - positions[:, 1]
    # Follow the entire temporal margin around the globe. On the nasal side
    # the inner canthus turns into the back of the socket beyond 70 degrees.
    front = forward > np.cos(np.deg2rad(70.)) * np.linalg.norm(positions - centre, axis=1)
    front |= np.abs(positions[:, 0]) > abs(centre[0])
    outer = triangles[front[triangles].all(axis=1)]
    check(len(outer) > 165, "Missing the exposed lid surface")
    lid = BVHTree.FromPolygons(positions.tolist(), outer.tolist(), all_triangles=True)
    check(not lid.overlap(tree), "The cornea passes through the moving eyelid")

    def clearance(point):
        hit, normal, _, length = tree.find_nearest(point)
        return length if (Vector(point) - hit).dot(normal) > 0 else -length

    return min(clearance(point) for point in positions[front])


def check_fold(face, side, neutral, delta, metal, cases, samples):
    """Test the whole lid, including the return behind the outer margin.

    Subtract the socket datum before building a single-precision BVH. A
    mere check against the cornea missed collisions between the two banks
    of the eyelid, especially in the last tenth of the movement.
    """
    x, depth, z = neutral.T
    side_x = x if side == "L" else -x
    region = ((side_x > .009) & (side_x < .061) & (depth < -.073)
              & (z > 1.541) & (z < 1.574))
    polygons = np.asarray([p.vertices[:] for p in face.data.polygons])
    patch = polygons[region[polygons].any(axis=1)]
    ids, inverse = np.unique(patch, return_inverse=True)
    triangles = inverse.reshape(-1, 3)
    check(np.isin(face["lid_skin_" + side], ids).all(), f"Incomplete socket on {side}")
    adjacent = [set(tri) for tri in triangles]

    def inspect(label, start, travel, lift, times):
        for t in times:
            p = start + travel * t + lift * (4 * t * (1 - t))
            surface = BVHTree.FromPolygons(p * 1000 - (0, 0, 1550), triangles, all_triangles=True)
            for i, j in surface.overlap(surface):
                if i < j and adjacent[i].isdisjoint(adjacent[j]):
                    raise ValueError(f"Lid fold crosses on {side}, {label} at {t}: {i} and {j}")

    dense = np.linspace(0, 1, 161)
    for i, offset in enumerate(cases):
        inspect(f"expression {i}", offset[ids], delta["Blink"][ids], delta["LidArc"][ids],
                dense if i == 0 else samples)
    lift = np.zeros_like(neutral[ids])
    lift[:, 1] = metal[ids, 3]
    inspect("Metal", neutral[ids], metal[ids, :3], lift, dense)


def check_shut(face, eye, centre, side, closed, label):
    """A closed eye must occlude the globe, from either three-quarter view too."""
    skin = BVHTree.FromPolygons(closed, [p.vertices[:] for p in face.data.polygons], all_triangles=True)
    count = 0
    frontal = ((0, 0), (0, -20), (0, 20), (0, 26))
    turns = (
        (30, 0), (45, 10), (21, -25), (51, -26), (27, 17), (30, 23),
        (31, 32), (33, 26), (39, 27), (39, 31), (41, 24), (45, 19),
        (45, 25), (48, 17), (51, 26), (55, 26),
    )
    oblique = tuple((sign * yaw, pitch) for yaw, pitch in turns for sign in (-1, 1))
    for yaw, pitch in frontal + oblique:
        a, b = np.deg2rad([yaw, pitch])
        ray = np.array((np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)))
        right = np.array((np.cos(a), -np.sin(a), 0))
        up = np.cross(right, ray)
        for x in np.arange(-.018, .0181, .00025):
            start = centre - .14 * ray + x * right
            for y in np.arange(-.008, .0081, .00025):
                origin = start + y * up
                _, _, _, depth = eye.ray_cast(origin, ray)
                if depth is None:
                    continue
                count += 1
                check(skin.ray_cast(origin, ray, depth)[0] is not None,
                      f"Globe visible through closed {side} lid in {label} at {yaw}, {pitch}, {x}, {y}")
    check(count > 6_000 * (len(frontal) + len(oblique)), f"Missing closed lid samples on {side}")
    print(f"Checked {count} rays on the shut {side} lid in {label}")


def check_skin_charts(native, rest, charts):
    """Compare both sides of the visible skin cuts after filtering the exported Metal maps."""
    from .surfaces import data_pixels, read_data

    # One sculpt vertex can have more than one UV even on a single tile.
    # Accumulate the extremes so a good corner cannot conceal a bad one.
    low = np.full(len(rest), np.inf)
    high = np.full(len(rest), -np.inf)
    shared = np.ones(len(rest), dtype=bool)
    for label, (indices, uv) in zip(("Porcelain", "Nape"), charts, strict=True):
        seen = np.zeros(len(rest), dtype=bool)
        seen[indices] = True
        shared &= seen
        roughness = read_data(native / f"{label}Detail.png")[:, :, 2]
        image = bpy.data.images[label + "Roughness.png"]
        check(image.packed_file and not image.is_dirty, f"Unpacked or modified {label} roughness")
        scalar = data_pixels(image)[:, :, 0]
        check(roughness.shape == scalar.shape == (2048, 2048), f"Incorrect roughness dimensions on {label}")
        deviation = 255. * np.abs(scalar - dermis.exposed_roughness(roughness))
        check(deviation.max() <= .5001, f"Roughness differs by more than half a sample on {label}")
        sampled = dermis.filtered(roughness, uv)
        np.minimum.at(low, indices, sampled)
        np.maximum.at(high, indices, sampled)
    x, _, height = rest.T
    # In this rig the neck ends just below the chin and the ear cuts
    # run up to the eye line. Exclude the dark scalp under the crown.
    neck = shared & (height < 1.456)
    ears = shared & (height < 1.54) & (np.abs(x) > .055)
    check(neck.any() and np.any(ears & (x < 0)) and np.any(ears & (x > 0)), "Missing neck or ear chart cut")
    jumps = (high - low)[neck | ears]
    # The two islands have different texel densities. Allow four codes
    # after filtering the pores at their common edge.
    check(jumps.max() <= 4. / 255., f"Visible step in skin roughness: {jumps.max()}")
    print(f"Checked {len(jumps)} skin joins, largest roughness step {jumps.max():.5f}")


def check_lid_normals(face, rest, source, normals):
    """The fitted lids should shade along the final fold, not across it."""
    from .stage_face import field

    triangles = np.array([t.vertices[:] for t in face.data.loop_triangles])
    fitted = field(rest, triangles)
    for side in "LR":
        ids, _ = lid_patch(face, side)
        edge = np.isin(source, ids)
        check(len(np.unique(source[edge])) == len(ids), f"Missing lid normals on {side}")
        dot = np.sum(fitted[source[edge]] * normals[edge], axis=1)
        # Keep the component along the area normal larger than the
        # tangential error even at the shared upper and lower margins.
        check(np.all(dot > np.sqrt(.5)), f"Sideways lid normal on {side}: minimum cosine {dot.min():.4f}")


def native_portrait(scene, native, manifest):
    """Recover each split UV and blink vector independently of the writer's vertex cache."""
    vertices, indices = read_mesh(native, manifest)
    motion = lid_offsets(vertices)
    parts = {part["id"]: part for part in manifest["parts"]}
    fields = {}
    for name in eyelids.SURFACES:
        obj = scene.objects[name]
        mesh = obj.data
        mesh.calc_loop_triangles()
        rest = positions(obj, shape="Basis")
        travel = positions(obj, shape="Blink") - rest
        lift = positions(obj, shape="LidArc") - rest
        packed = np.zeros((len(rest), 4))
        seen = np.zeros(len(rest), dtype=bool)
        charts = []
        for slot in range(len(mesh.materials)):
            part = parts[f"{name}_{slot}"]
            start = part["indexStart"]
            source = np.array([tuple(t.vertices) for t in mesh.loop_triangles if t.material_index == slot]).ravel()
            stream = indices[start:start + part["indexCount"]]
            # Game coordinates map to Blender's (-x, z, y).
            check(np.array_equal(vertices[stream][:, [0, 2, 1]] * (-1, 1, 1), rest[source]), f"Moved Metal vertices on {name}")
            offsets = motion[stream][:, [0, 2, 1, 3]] * (-1, 1, 1, 1)
            check(np.max(abs(offsets[:, :3] - travel[source])) <= 5.1e-7, f"Metal lost the blink on {name}")
            check(np.max(abs(offsets[:, 3] - lift[source, 1])) <= 5.1e-7 and np.max(abs(lift[source][:, [0, 2]])) < 5.e-7,
                  f"Metal lost the lid arc on {name}")
            if name == eyelids.FACE and slot == 0:
                check_lid_normals(obj, rest, source, vertices[stream][:, [4, 6, 5]] * (-1, 1, 1))
            if name == eyelids.FACE and slot in (0, 1):
                charts.append((source, vertices[stream, 12:14]))
            packed[source] = offsets
            seen[source] = True
        check(seen.all(), f"Incomplete Metal motion on {name}")
        if name == eyelids.FACE:
            check_skin_charts(native, rest, charts)
        fields[name] = packed
    return fields[eyelids.FACE]


def geometry(scene, native, manifest):
    face = scene.objects[eyelids.FACE]
    neutral = positions(face, shape="Basis")
    channels = ("Speak", "Composed", "Embouchure", "Pain", "Blink", "LidArc")
    delta = {name: positions(face, shape=name) - neutral for name in channels}
    cases = (neutral, neutral + delta["Embouchure"], neutral + delta["Speak"] + .16 * delta["Composed"],
             neutral + delta["Pain"] + delta["Composed"], neutral + delta["Speak"] + delta["Pain"] + delta["Composed"])
    samples = np.linspace(0., 1., 41)
    minimum = np.inf
    metal = native_portrait(scene, native, manifest)
    check(stage_face.pack(list(scene.objects), native, manifest) == manifest["stageFace"],
          "Metal facial frames differ from the reopened shapes or the contact bake")
    live_minimum = np.inf
    skin = BVHTree.FromPolygons(neutral.tolist(), [p.vertices[:] for p in face.data.polygons], all_triangles=True)
    for side in "LR":
        eye = scene.objects["Living Eye_" + side]
        globe = positions(eye)
        fit = np.column_stack((2 * globe, np.ones(len(globe))))
        centre = np.linalg.lstsq(fit, np.sum(globe**2, axis=1), rcond=None)[0][:3]
        tree = BVHTree.FromPolygons(globe.tolist(), [tuple(p.vertices) for p in eye.data.polygons])
        check_canthus(face, skin, tree, centre, side)
        check_fold(face, side, neutral, delta, metal, cases, samples)
        check_shut(face, tree, centre, side, neutral + delta["Blink"], "Blender")
        check_shut(face, tree, centre, side, neutral + metal[:, :3], "Metal")
        ids, triangles = lid_patch(face, side)
        for t in samples:
            posed = neutral[ids] + t * metal[ids, :3]
            posed[:, 1] += 4. * t * (1. - t) * metal[ids, 3]
            gap = measure(posed, triangles, tree, centre)
            check(.00005 < gap < .001, f"Incorrect Metal tear film on {side} at {t}: {gap} m")
            live_minimum = min(live_minimum, gap)
        for offset in cases:
            for t in samples:
                arc = 1 - (2 * t - 1)**2
                posed = offset[ids] + t * delta["Blink"][ids] + arc * delta["LidArc"][ids]
                gap = measure(posed, triangles, tree, centre)
                check(.00005 < gap < .001, f"Incorrect tear film on {side} at {t}: {gap} m")
                minimum = min(minimum, gap)
    print(f"Checked both lid margins at {len(samples)} closures in {len(cases)} expressions, minimum gap {minimum * 1000:.3f} mm")
    print(f"Verified both Metal lids at {len(samples)} closures, minimum gap {live_minimum * 1000:.3f} mm")
    mouth(scene, face, neutral, delta)


def _oral_meshes(scene):
    """Each jaw pose is shared by all expressions at the same speech weight."""
    for name in ("Teeth", "GumsTongue"):
        obj = scene.objects[name]
        rest = positions(obj, shape="Basis")
        delta = positions(obj, shape="Speak") - rest
        obj.data.calc_loop_triangles()
        faces = [tri.vertices[:] for tri in obj.data.loop_triangles]
        check(len(faces) > 0, f"Missing oral geometry on {name}")
        yield name, rest, delta, faces


def check_margins(scene, face, triangles, cases, speech, samples):
    """Teeth and gums may meet the oral lining, never the outer lip, even on a closed smile."""
    outer = np.array([m.name != "Oral mucosa" for m in face.data.materials])
    visible = outer[[p.material_index for p in face.data.polygons]]
    check(visible.any() and not visible.all(), "Missing outer skin or oral lining")
    used, faces = np.unique(triangles[visible], return_inverse=True)
    surface = faces.reshape(-1, 3).tolist()
    parts = tuple(_oral_meshes(scene))
    for weight in samples:
        jaw = [(name, BVHTree.FromPolygons((rest + weight * delta).tolist(), mesh, all_triangles=True))
               for name, rest, delta, mesh in parts]
        for i, case in enumerate(cases):
            points = case[used] + weight * speech[used]
            skin = BVHTree.FromPolygons(points.tolist(), surface, all_triangles=True)
            for name, tree in jaw:
                check(not skin.overlap(tree), f"Outer lip intersects {name} at pose {i}, speech {weight}")


def mouth(scene, face, rest, delta):
    """Test the actual inner lips and the free edges, including speech over the resting expressions."""
    marks = np.asarray(face["lip_contour"])
    check(marks.shape == (8,) and marks[6] == face["lip_edge"], "Incomplete inner lip contour")
    centre = rest[marks[2]]
    region = np.linalg.norm(rest - centre, axis=1) < .026
    triangles = np.asarray([p.vertices[:] for p in face.data.polygons])
    inside = triangles[region[triangles].all(axis=1)]
    used, faces = np.unique(inside, return_inverse=True)
    faces = faces.reshape(-1, 3)
    check(len(used) > 1800, "Truncated mouth")
    cases = [rest + mix * delta["Composed"] for mix in (0., .16, .52, .84, 1.)]
    cases.append(rest + delta["Embouchure"])
    samples = np.linspace(0., 1., 21)
    check_margins(scene, face, triangles, cases, delta["Speak"], samples)
    for n, base in enumerate(cases):
        for power in samples:
            vertices = base[used] + power * delta["Speak"][used]
            patch = BVHTree.FromPolygons(vertices.tolist(), faces.tolist(), all_triangles=True)
            for a, b in patch.overlap(patch):
                if a < b:
                    check(set(faces[a]) & set(faces[b]), f"Fold inside the lip at pose {n}, speech {power}")
    edge = cases[-1][marks]
    gap = edge[2, 2] - edge[6, 2]
    check(.001 < gap < .002 and 0 < edge[1, 2] - edge[7, 2] < gap and 0 < edge[3, 2] - edge[5, 2] < gap,
          "Wide or blocked embouchure")
    print(f"Checked {len(samples) * len(cases)} mouth poses, inner lip gap {1000 * gap:.3f} mm")


def frown(scene, stage, slots, weights):
    """The face drives all three brow surfaces. Verify each local target in the shared USD clip."""
    names = (expression.FACE, *expression.BROWS)
    meshes = {name.replace(" ", "_"): name for name in names}
    indices = set()
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh) or prim.GetName() not in meshes:
            continue
        name = meshes.pop(prim.GetName())
        local = UsdSkel.BindingAPI(prim)
        targets = local.GetBlendShapeTargetsRel().GetTargets()
        tokens = local.GetBlendShapesAttr().Get()
        matches = [(key, target) for key, target in zip(tokens, targets, strict=True) if target.name == "Pain"]
        check(len(matches) == 1, f"Missing or duplicate frown on {name}")
        key, path = matches[0]
        indices.add(slots.index(key))
        target = UsdSkel.BlendShape(stage.GetPrimAtPath(path))
        raw = target.GetPointIndicesAttr().Get()
        base = positions(scene.objects[name], shape="Basis")
        expected = positions(scene.objects[name], shape="Pain") - base
        moved = np.zeros_like(expected)
        ids = np.arange(len(base)) if raw is None else np.asarray(raw)
        moved[ids] = np.asarray(target.GetOffsetsAttr().Get())
        check(np.array_equal(base, np.asarray(UsdGeom.Mesh(prim).GetPointsAttr().Get()))
              and np.max(np.linalg.norm(expected, axis=1)) > .001 and np.max(np.abs(expected - moved)) < 1.e-7,
              f"Missing or misplaced frown on {name}")
    check(not meshes and len(indices) == len(names) and not weights[:, sorted(indices)].any(),
          "Frown channels detached or animated over the story pose")
    print(f"Checked frown offsets on {len(indices)} surfaces")


def motion(scene, stage):
    """Read back the USD expression vector, including the semantically significant first column."""
    clip, (blinks, arcs) = eyelids.tracks(stage)
    values = clip.GetBlendShapeWeightsAttr()
    slots = list(clip.GetBlendShapesAttr().Get())
    face, = (node for node in stage.Traverse() if node.IsA(UsdGeom.Mesh) and node.GetName() == "Qingran_complexion")
    local = UsdSkel.BindingAPI(face)
    targets = local.GetBlendShapeTargetsRel().GetTargets()
    embouchure, = (slots.index(k) for k, t in zip(local.GetBlendShapesAttr().Get(), targets, strict=True) if t.name == "Embouchure")
    mouth = scene.objects[eyelids.FACE].data.shape_keys.key_blocks["Embouchure"].value
    times = values.GetTimeSamples()
    check(set(range(scene.frame_start, scene.frame_end + 1)) <= set(times), "Missing blink samples")
    probes = np.asarray(times + [.5 * (a + b) for a, b in pairwise(times)])
    weights = np.asarray([values.Get(float(t)) for t in probes])
    frown(scene, stage, slots, weights)
    blink = weights[:, blinks[:1]]
    check(np.isfinite(weights).all() and not weights[:, 0].any() and np.allclose(weights[:, embouchure], mouth),
          "Lost an expression in the USD clip")
    check(np.ptp(blink) > .5 and np.allclose(weights[:, blinks], blink, atol=1.e-6) and
          np.allclose(weights[:, arcs], 1 - (2 * blink - 1)**2, atol=.004), "Lid margin and lashes out of step in USD")
    frames = np.arange(scene.frame_start, scene.frame_end + 1)
    for name in eyelids.SURFACES:
        obj = scene.objects[name]
        lid, arc = (eyelids.channel(obj, key) for key in ("Blink", "LidArc"))
        sampled = np.array([lid.evaluate(f) for f in frames.tolist()])
        check(np.allclose(sampled, blink[np.searchsorted(times, frames), 0], atol=.00001), f"Unexpected USD lid timing on {name}")
        for t in np.linspace(scene.frame_start, scene.frame_end, 32 * (scene.frame_end - scene.frame_start) + 1):
            check(abs(arc.evaluate(t) - (1 - (2 * lid.evaluate(t) - 1)**2)) < .004, f"Flat blink on {name} at {t}")
    print(f"Checked lid closure, curved sweep and embouchure at {len(probes)} USD times")
