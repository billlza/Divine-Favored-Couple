"""Move the fitted H portrait, the two globes and their lid motion together into the live rig."""

import numpy as np
from lib import facehair, head, ict, measure, scene, skinatlas, subject
from lib.paths import PARAMS, require

from . import (
    auricle,
    brows,
    geometry,
    hair_frames,
    hands,
    lid_arc,
    lid_contact,
    likeness,
    lips,
    planes,
)
from .binding import converted, positions
from .iris import EYE_SPAN
from .loom import smooth


def expression(sitter, key):
    return sitter.posed(subject.read_pose(PARAMS / "poses" / (key + ".json"), sitter.base.model))[0]


def averaged_normals(mesh, points):
    tri = mesh.corners[mesh.triangles]
    a, b, c = points[tri].transpose(1, 0, 2)
    n = np.cross(b - a, c - a)
    total = np.zeros_like(points)
    for index in tri.T:
        np.add.at(total, index, n)
    return geometry.unit(total)


def face(source, collection, binding, materials, neutral, poses):
    mesh = source.bake
    # The source sculpt stays continuous. Exclude skin hidden by both the shift and the skirt.
    # Split off the forearms at a covered seam so the folded arms of the arrival can replace them.
    x, _, z = mesh.points.T
    visible = (z > -.302) | ((np.abs(x) > .192) & (z > -.81))
    corners = mesh.triangles[visible[mesh.corners[mesh.triangles]].any(axis=1)]
    centre = mesh.points[mesh.corners[corners]].mean(axis=1)
    head_vertex = source.figure.head_vertex
    mask = head_vertex >= 0
    # The neck bridge extends out onto the clavicles. A spatial cutoff alone would
    # remove 17 triangles that share head vertices, breaking the morph domain.
    upper_arm = (np.abs(centre[:, 0]) > .112) & (centre[:, 2] < -.132)
    arms = ((centre[:, 2] < -.310) | upper_arm) & ~mask[mesh.corners[corners]].any(axis=1)

    def moved(posed):
        changed = mesh.points.copy()
        changed[mask] += (posed - neutral)[head_vertex[mask]]
        return changed

    rest = hands.relaxed(moved(poses["Soften"]), source.rig, source.weights["figure"], mesh.corners[mesh.triangles])
    # Expression channels are added, not interpolated between one another. A blink must
    # neither move the lips nor open a speaking mouth when the two channels overlap.
    upper = smooth(-.006, .014, z)[:, None]
    targets = {"Blink": rest + upper * (moved(poses["Blink"]) - rest),
               "Speak": rest + (1 - upper) * (moved(poses["Speak"]) - rest),
               "Embouchure": rest + (1 - upper) * (moved(poses["Embouchure"]) - rest),
               "Pain": rest + smooth(.037, .055, z)[:, None] * (moved(poses["Pain"]) - rest),
               "Composed": rest + (1 - upper) * (mesh.points - rest)}
    mouth = []
    for landmark in ict.LANDMARKS_68[60:68]:
        index, = np.flatnonzero(head_vertex == landmark)
        mouth.append(index)
    mouth = np.asarray(mouth)
    seated = lips.fit(rest, targets, mouth)
    relief = planes.profile(seated)
    relief += planes.polish(seated + relief, mesh.corners[mesh.triangles])
    relief += planes.jaw_to_neck(seated + relief)
    relief += planes.alar_curve(seated + relief)
    relief += auricle.relief(mesh.points)
    # Transfer one fitted contour to the rest shape and every morph.
    # Recompute the normals below after all offsets have been applied.
    relief += likeness.contour(seated + relief)
    relief += planes.roll_alar_margin(seated + relief)
    # Measure the common sculpt before opening the smile. Otherwise a change in
    # the bow of the upper lip would alter the fit against the flute as well.
    smiled = lips.smile(seated, targets["Speak"], mouth) + lips.corner_lift(seated, mouth)
    # Speech is additive over the composed and flute poses as well.
    # Keep the new smile's translation out of that jaw-motion delta.
    repose = lips.repose(seated, mouth)
    smiled += repose
    targets["Speak"] += repose
    # These additive channels must still have exactly zero offset at the lips.
    for key in ("Blink", "Pain"):
        targets[key] += smiled - rest
    rest = smiled
    rest += relief + planes.eyelid(rest)
    for shape in targets.values():
        shape += relief + planes.eyelid(shape)
    for points in (rest, *targets.values()):
        points[:] = planes.fit_orbit(points)
    targets["Blink"] = lid_arc.fit_closure(rest, targets["Blink"])
    for points in (rest, *targets.values()):
        points[:] = planes.medial_turn(points)
    # Keep the rest of every expression relative to the same lid pose.
    # Only Blink retains its absolute, fully closed target.
    gaze = lid_arc.relaxed(rest, targets["Blink"]) - rest
    rest += gaze
    for name, points in targets.items():
        if name != "Blink":
            points += gaze
    for points in (rest, *targets.values()):
        points[:] = planes.lacrimal_fold(points)
    # Transport the split normals to the final lid surface. The inner
    # pad and the wet groove have opposite slopes after the last roll.
    change = averaged_normals(mesh, rest) - averaged_normals(mesh, mesh.points)

    # The closed travelling sleeves cover the underarm fold and upper arm.
    # End the skin inside the tube, 66 mm above the elbows in the source pose.
    elbows = [source.rig.heads[source.rig.index(f"forearm_{side}"), 2] for side in ("L", "R")]
    distal = arms & (centre[:, 2] < np.mean(elbows) + .066)
    for name, subset in (("Qingran complexion", corners[~arms]), ("Forearms", corners[distal])):
        used, loop_vertices = np.unique(mesh.corners[subset.ravel()], return_inverse=True)
        face_of = np.searchsorted(mesh.starts[1:], subset[:, 0], side="right")
        require(np.all(subset < mesh.starts[face_of + 1, None]) and np.all(subset >= mesh.starts[face_of, None]),
                "Baked triangle crosses a material boundary")
        obj = scene.mesh_object(name, rest[used], loop_vertices, np.arange(0, len(loop_vertices), 3),
                                collection, uv=mesh.uv[subset.ravel()])
        if name == "Forearms":
            require(np.all(mesh.texture_set[face_of] == 1) and not mask[used].any(), "The arm cut reached the head")
            scene.assign(obj, materials["Complexion body"])
        else:
            for slot in ("Complexion", "Complexion body", "Oral mucosa"):
                obj.data.materials.append(materials[slot])
            slots = np.where(mesh.slot[face_of] == skinatlas.MOUTH, 2, mesh.texture_set[face_of])
            obj.data.polygons.foreach_set("material_index", slots.astype(np.int32))
            for target, points in targets.items():
                geometry.shape(obj, target, points[used])
                if target == "Blink":
                    geometry.shape(obj, "LidArc", lid_arc.sculpt(rest[used], points[used]))
            # The inner lining joins the eye socket inside the globe. Only test the
            # exposed rings, from the lid margin to the first fold above the lashes.
            for side in "LR":
                rings = measure.lid_rings(source.sitter.base.model, side, 5)
                outer = np.unique(np.concatenate([row for ring in rings for row in ring]))
                indices = np.flatnonzero(np.isin(head_vertex[used], outer))
                require(len(indices) == len(outer), f"Lost lid landmarks on {side}")
                obj[f"lid_skin_{side}"] = indices.tolist()
            # Lower vermilion and inner lip landmarks in this compacted point domain.
            inner = np.searchsorted(used, mouth)
            require(np.array_equal(used[inner], mouth), "Lost the inner lip contour")
            obj["lip_contour"] = inner.tolist()
            obj["lip_edge"] = int(inner[6])
            lower, = np.flatnonzero(head_vertex[used] == ict.LANDMARKS_68[57])
            obj["lip_lower"] = int(lower)
        weights = geometry.subset(source.weights["figure"], used)
        packed = converted(mesh.points[used], weights, source.rig, binding.names, hands=name == "Forearms")
        binding.attach(obj, "body", packed)
        if name == "Qingran complexion":
            lid_contact.seat(obj)
        normal = mesh.normal[subset.ravel()] + change[used][loop_vertices]
        obj.data.normals_split_custom_set(geometry.unit(normal).tolist())

    # Return the final bind surface in ICT point order. The follicle
    # projection must include the orbital sculpt and relaxed upper lid.
    fitted = poses["Soften"].copy()
    fitted[head_vertex[mask]] = rest[mask]
    return fitted


def eye(obj, collection, binding, material):
    """The outer optical surface is opaque in game. The recessed disc remains in the sculpt only."""
    mesh = obj.data
    indices = np.array([f.material_index for f in mesh.polygons])
    loops = np.asarray([loop.vertex_index for loop in mesh.loops])
    count = np.asarray([f.loop_total for f in mesh.polygons])
    selected = np.repeat(indices == 0, count)
    used, corners = np.unique(loops[selected], return_inverse=True)
    local = positions(obj)[used]
    # A little binocular convergence, keeping both pupils away from the outer corners in a close shot.
    direction = np.array([-.018 * np.sign(obj.location.x), -1, 0])
    horizontal = geometry.unit(np.array([-direction[1], direction[0], 0]))
    basis = np.column_stack((horizontal, -geometry.unit(direction), (0, 0, 1)))
    world = local @ basis.T + np.array(obj.location)
    world[:, 1] += lid_arc.SETBACK
    world = lid_arc.sclera(world)
    world = planes.nasal_sclera(planes.medial_turn(planes.fit_orbit(world)))
    uv = .5 + local[corners][:, (0, 2)] / EYE_SPAN
    # The optical axis sits just above the anatomical centre. Offset the
    # iris without displacing the sclera at the canthus or the tear film.
    radius = np.linalg.norm(local[corners][:, (0, 2)], axis=1)
    uv[:, 1] -= (.00012 / EYE_SPAN) * smooth(.013, .008, radius)
    starts = np.cumsum(count[indices == 0])
    globe = scene.mesh_object("Living " + obj.name, world, corners, np.r_[0, starts[:-1]], collection, uv=uv)
    scene.assign(globe, material)
    binding.attach(globe, "face", "head")


def features(source, objects, collection, binding, palette):
    materials = palette.materials
    sitter = source.sitter
    model = sitter.base.model
    neutral = sitter.posed()[0]
    poses = {target: expression(sitter, key) for target, key in
             (("Blink", "blink"), ("Speak", "speak"), ("Soften", "soft_smile"), ("Pain", "frown"))}
    poses["Embouchure"] = sitter.posed({"mouthPucker": .29, "mouthFunnel": .05, "jawOpen": .008})[0]
    fitted = face(source, collection, binding, materials, neutral, poses)
    for side in ("L", "R"):
        eye(objects["Eye_" + side], collection, binding, materials["Fitted eyes and tear film"])
    for name, material in (("GumsTongue", "Oral mucosa"), ("Teeth", "Enamel")):
        obj = objects[name]
        scene.assign(obj, materials[material])
        used = ict.part_arrays(model, ict.PARTS[name])[0]
        seated = lips.seat(positions(obj))
        obj.data.vertices.foreach_set("co", seated.astype(np.float32).ravel())
        obj.data.update()
        geometry.shape(obj, "Speak", seated + (poses["Speak"] - neutral)[used])
        binding.attach(obj, "face", "head")

    # Regenerate the lash roots from the *closed* eyelid with the same seed. This preserves their fan
    # whilst the lid sweeps over the cornea. Sparse, tapered real geometry avoids a billboard lash line.
    seed = np.random.SeedSequence(head.SEED).spawn(2)[1]
    blink = facehair.lashes(model, poses["Blink"], sitter.sizes["eyes"], np.random.default_rng(seed))
    base = facehair.lashes(model, poses["Soften"], sitter.sizes["eyes"], np.random.default_rng(seed))
    for row in ("upper", "lower"):
        radius = base[row][1]
        strands = slice(None, None, 3 if row == "upper" else 2)
        across = (1, 0, .25)
        guide = base[row][0][strands]
        radii = np.broadcast_to(radius, guide.shape[:2])
        rest, closed, widths = hair_frames.lashes(guide, blink[row][0][strands], radii, upper=row == "upper")
        rest += planes.eyelid(rest)
        closed += planes.eyelid(closed)
        rest = planes.fit_orbit(rest)
        closed = planes.fit_orbit(closed)
        closed = planes.medial_turn(lid_arc.fit_closure(rest, closed))
        rest = planes.medial_turn(rest)
        rest = planes.lacrimal_fold(lid_arc.relaxed(rest, closed))
        closed = planes.lacrimal_fold(closed)
        lashes = geometry.fibres("Live lashes " + row, collection, rest, widths, materials["Lashes and roots"], across)
        shut = geometry.ribbons(closed, geometry.padded_width(widths), across)
        geometry.shape(lashes, "Blink", shut)
        geometry.shape(lashes, "LidArc", lid_arc.sculpt(positions(lashes), shut))
        binding.attach(lashes, "hair", "head")
        lid_contact.seat(lashes, lash_samples=rest.shape[1])
    strands, radius = geometry.strand_data(objects["Brows"])
    surface = facehair.SkinSurface(sitter.base.model, fitted)
    brows.dress(collection, binding, palette, surface, strands, radius)
