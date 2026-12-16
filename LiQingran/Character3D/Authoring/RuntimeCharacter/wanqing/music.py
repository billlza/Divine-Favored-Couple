"""Fit the existing riverbank performance to the same face, hands and woven silk as the live model."""
import bpy
import numpy as np
import wanqing_bamboo
from flute_costume import musician_hand, sleeve
from flute_performance import play
from hand_material import skin
from hand_topology import hand_source
from lib import garments
from lib.paths import require
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from workshop import MAT

from . import (
    back_hair,
    bandeau,
    breeze,
    contacts,
    damask,
    feather,
    fingertips,
    folds,
    hair_frames,
    knot,
    passage,
    raised_sleeve,
    temple_fall,
    yoke,
)
from .binding import positions
from .fringe import BACK, LINING_COLUMNS
from .geometry import unit
from .iris import EYE_SPAN
from .loom import smooth


def wind(obj):
    """A wind from the water lifts the curtain free of the flute. Retain the attachment at the jaw."""
    original = positions(obj)
    xyz = original.copy()
    # Use the whole drop: clamping the last few centimetres to a common
    # height produces a hard kink instead of a continuous windblown tip.
    t = np.maximum((1.501 - xyz[:, 2]) / .637, 0.)
    wave = .86 + .071 * np.sin(11 * xyz[:, 0] + 5 * xyz[:, 1] + 2.4 * t)
    # The head turns across the shoulders. Comb past the nape immediately, before the
    # long wave: otherwise the back hair comes through the far sleeve when she plays.
    sweep = t * smooth(0, .12, t)
    xyz[:, 0] -= .073 * smooth(0, .251, t) + .369 * sweep * wave
    nape = smooth(.0, .209, t) * smooth(.0, .089, original[:, 0])
    xyz[:, 1] += .213 * sweep * wave + .052 * nape
    xyz[:, 2] += .016 * sweep + .029 * t * t * (.58 + .42 * np.sin(12 * xyz[:, 0]))
    air = sweep ** 1.34
    stream = np.sin(8 * xyz[:, 1] + 11.6 * t)
    xyz[:, 0] -= air * (.123 + .029 * stream)
    xyz[:, 2] += air * (-.011 + .032 * stream)
    if obj.name == "Layered black silk":
        breeze.sprays(original, xyz)
    elif obj.name in ("HairCards_LOD0_back", "HairCards_LOD0_flyaways"):
        if obj.name == "HairCards_LOD0_flyaways":
            breeze.rising_locks(original, xyz)
        feather.ease_ends(obj, original, xyz)
    elif obj.name == back_hair.FIBRES:
        xyz = back_hair.fibres(obj.data, original, xyz, riverside=True)
    elif obj.name == "Inner cascade":
        xyz = hair_frames.gather_lining(original, LINING_COLUMNS, wind=xyz)
    else:
        raise ValueError(f"Unknown windblown layer {obj.name}")
    back_hair.place(obj, xyz)
    back_hair.check_lengths(obj, original, positions(obj))


def lay_silk(obj, columns):
    """UVs run around the rows of the performance sleeve. Their final three rings turn under at the cuff."""
    mesh = obj.data
    count, remainder = divmod(len(mesh.vertices), columns)
    require(not remainder and count > 3 and len(mesh.polygons) == columns * (count - 1), f"Unexpected sleeve layout on {obj.name}")
    vertices = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", vertices)
    u = (vertices % columns).reshape(-1, 4)
    closes = u.max(axis=1) == columns - 1
    u[closes] = np.where(u[closes] == 0, columns, u[closes])
    v = (vertices // columns) / (count - 4)
    uv = np.column_stack((3 * u.ravel() / columns, v * 2))
    mesh.uv_layers.new(name="Sleeve").uv.foreach_set("vector", uv.astype(np.float32).ravel())


def glance(eye, listener):
    """Project the iris towards the player without displacing the globe through either eyelid."""
    points = positions(eye)
    fit = np.column_stack((2 * points, np.ones(len(points))))
    centre = np.linalg.lstsq(fit, np.sum(points * points, axis=1), rcond=None)[0][:3]
    radius = np.linalg.norm(points - centre, axis=1)
    require(.013 < radius.mean() < .016 and radius.std() < .0006, f"Expected a fitted eye on {eye.name}")
    direction = unit(np.asarray(listener) - centre)
    across = unit(np.cross([0., 0., 1.], direction))
    upward = unit(np.cross(direction, across))
    uv = .5 + (points - centre) @ np.stack((across, upward)).T / EYE_SPAN
    corners = np.empty(len(eye.data.loops), np.int32)
    eye.data.loops.foreach_get("vertex_index", corners)
    eye.data.uv_layers.active.uv.foreach_set("vector", uv[corners].astype(np.float32).ravel())
    eye.data.update()


def playing(collection, rig):
    yoke.tie(collection, rig)
    damask.lining()
    armholes = {}
    for obj in list(collection.objects):
        if obj.name.startswith("Tailored sleeve_"):
            armholes[obj.name[-1]] = positions(obj).reshape(-1, yoke.COLUMNS, 3)[:yoke.CAP_ROWS]
        if obj.name == "Forearms" or obj.name.startswith(("Tailored sleeve_", "Rolled edge sleeve_")):
            bpy.data.objects.remove(obj, do_unlink=True)
        elif obj.name in BACK:
            wind(obj)

    head = collection.objects["Qingran complexion"]
    mouth = head.data.shape_keys.key_blocks["Embouchure"]
    edge, lower = (mouth.data[head[name]].co for name in ("lip_edge", "lip_lower"))
    # The lower lip bulges between the two landmarks. Seat the oblique
    # 10.6 mm ferrule 0.31 mm farther out, leaving about 0.21 mm at the
    # closest point on the animated lip. Both wrists follow this anchor.
    contact = Vector((edge.x + .002, min(edge.y, lower.y) - .01091, edge.z - .0033))
    listener = play(rig, contact)
    wanqing_bamboo.finish(bpy.context.scene.objects["FlutePerformance"])
    knot.move_drop(collection)
    temple_fall.bankside(collection, rig)
    bandeau.tie(collection.objects[knot.NAME], rig)
    bandeau.verify(bpy.context.scene)
    for side in ("L", "R"):
        glance(collection.objects["Living Eye_" + side], listener)
    breeze.filament_ends(collection, rig)
    breeze.sway(rig)
    breeze.hang_silk(rig)
    breeze.streamers(collection.objects["Tailored tails"], rig)
    source = hand_source()
    skin(source, "QingranHand")
    flute = bpy.data.objects["FlutePerformance"]
    origin = np.asarray(flute.location)
    press = fingertips.support(np.asarray(flute.matrix_world), wanqing_bamboo.STOPS)
    for label, finish in (("Flute ivory", "Silk Moon"), ("Glacier silk", "Silk Reed"), ("Midnight piping", "Silk Peacock")):
        MAT[label] = bpy.data.materials[finish]
    hands = {}
    sleeves = []
    for side in ("R", "L"):
        wrist, hands[side] = musician_hand(rig, side, source, origin, back_to_listener=side == "R", press=press)
        outer = raised_sleeve.outer(rig, side, armholes[side])
        lay_silk(outer, raised_sleeve.COLUMNS)
        sleeves.append(outer)
        inset = sleeve(rig, side, wrist, inner=True)
        raised_sleeve.fit_inset(rig, inset, side)
        lay_silk(inset, raised_sleeve.INSET_COLUMNS)
    bpy.context.view_layer.update()
    passage.animate(rig, hands)
    breeze.flutter(rig)
    damask.finish(sleeves, raised_sleeve.COLUMNS)


def _check_grip(stage, graph, side, local, bore, palm):
    """Check finger pads and each separate nail in the detailed hand poses."""
    frame = stage.frame_current
    name = "Playing hand " + side
    contacts.hand(stage, graph, name)
    for i in range(5):
        nail = stage.objects[f"{name} nail {i}"]
        surface = contacts.evaluated_surface(nail, graph, local)
        require(not surface.tree.overlap(bore.tree), f"{nail.name} intersects the flute at frame {frame}")
    # The palm-to-bore intersection is checked on every frame by pressure().
    contacts.note(palm.points, side, frame)
    radial = palm.points[:, :2]
    radii = np.linalg.norm(radial, axis=1)
    for orientation in (-1, 1):
        half = radii[radial[:, 0] * orientation > 0]
        require(len(half) and .00865 < np.min(half) < .010, f"{name} lost its grip at frame {frame}")


def verify_phrase():
    """Measure the sleeves, supporting thumbs, tone holes and lip gap in the same evaluated pose."""
    stage = bpy.context.scene
    original = stage.frame_current
    sides = ("R", "L")
    shells = [stage.objects["Falling outer sleeve " + side] for side in sides]
    right = shells[0]
    frames = range(stage.frame_start, stage.frame_end + 1)
    ties = stage.objects["Tailored tails"]
    require(breeze.HEM in ties.vertex_groups, "Missing breeze on the belt")
    played = {obj.name: np.empty((len(frames), len(obj.data.vertices), 3), np.float32) for obj in (*shells, ties)}
    require(breeze.HEM in right.vertex_groups and right.parent.pose.bones.get(breeze.HEM) is not None,
            "No sleeve lift on the playing armature")
    hair = [stage.objects[name] for name in (*BACK, "Flyaway lengths")]
    require(stage.frame_start == 1 and stage.frame_end == passage.END, "Incomplete flute phrase")
    detailed = set(passage.inspection_frames())
    require(detailed and detailed.issubset(frames), "Missing inspection pose in the phrase")
    flute = stage.objects["FlutePerformance"]
    tube, _, _ = wanqing_bamboo.turned(flute)
    gaps = np.empty(len(frames))
    holes = contacts.rims(tube)
    linings = [stage.objects["Silk wrist inset " + side] for side in sides]
    vertices = [[set(face.vertices) for face in shell.data.polygons] for shell in shells]
    try:
        for index, frame in enumerate(frames):
            stage.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            sleeves = [BVHTree.FromObject(obj, graph) for obj in shells]
            for cloth in (*shells, ties):
                xyz = played[cloth.name][index]
                cloth.evaluated_get(graph).data.vertices.foreach_get("co", xyz.ravel())
                if cloth != ties:
                    # A concave panel can flip a triangle on the opposite
                    # diagonal without registering a mesh self-intersection.
                    folds.check_panels(xyz.reshape(-1, raised_sleeve.COLUMNS, 3), f"{cloth.name} at {frame}")
            # Check the collar as well as the sleeves. A strand can miss both
            # arms while the bend over the nape carries it into the back seam.
            torso = stage.objects["Tailored robe"]
            robe = BVHTree.FromObject(torso, graph)
            reach = max(max(p[1] for p in cloth.evaluated_get(graph).bound_box) for cloth in (*shells, torso))
            for lock in hair:
                if min(p[1] for p in lock.evaluated_get(graph).bound_box) <= reach:
                    lengths = BVHTree.FromObject(lock, graph)
                    require(not robe.overlap(lengths), f"{lock.name} through the robe at {frame}")
                    require(not any(tree.overlap(lengths) for tree in sleeves), f"{lock.name} through playing arm at {frame}")
            # Test all triangles in the pipe's local frame. This keeps the
            # measuring axis aligned with each finger hole as the wrists move.
            local = flute.evaluated_get(graph).matrix_world.inverted()
            bore = contacts.evaluated_surface(tube, graph, local)
            for name in (temple_fall.NAME, temple_fall.BANK):
                locks = contacts.collar_locks(stage, graph, robe, sleeves, name)
                tips = contacts.evaluated_surface(locks, graph, local)
                require(not tips.tree.overlap(bore.tree), f"{name} reaches the mouthpiece at frame {frame}")
            gaps[index] = contacts.lip_gap(stage, graph, local, tube, bore)
            if frame in detailed:
                yoke.verify(stage, graph)
            belt = contacts.skin(ties, graph)
            require(not any(tree.overlap(belt) for tree in sleeves), f"Sleeve through belt ends at {frame}")
            for name in ("Tailored band", "Tailored ribbon", "Tailored bow", "Tailored sheer", "Tailored skirt"):
                waist = BVHTree.FromObject(stage.objects[name], graph)
                require(not any(tree.overlap(waist) for tree in sleeves), f"Sleeve through {name} at frame {frame}")
                joined = belt.overlap(waist)
                if name == "Tailored ribbon":
                    # Only the first course of the innermost end is sewn through the waistband.
                    require(joined and all(i < garments.TAIL_ACROSS - 1 for i, _ in joined), f"Detached or tangled ribbon at {frame}")
                else:
                    require(not joined, f"Belt ends cut through {name} at {frame}")
            contacts.belt_end(stage, graph)
            require(not sleeves[0].overlap(sleeves[1]), f"Sleeves cross at frame {frame}")
            for arm, tree, lining, faces in zip(sides, sleeves, linings, vertices, strict=True):
                require(all(faces[i] & faces[j] for i, j in tree.overlap(tree)), f"Self-intersection on sleeve {arm} at {frame}")
                inner = contacts.skin(lining, graph)
                palm = stage.objects["Playing hand " + arm]
                hand = BVHTree.FromObject(palm, graph)
                surface = contacts.evaluated_surface(palm, graph, local)
                contacts.pressure(holes, bore, surface, arm, frame)
                if frame in detailed:
                    _check_grip(stage, graph, arm, local, bore, surface)
                require(not tree.overlap(inner), f"Exposed under-sleeve {arm} at {frame}")
                require(not tree.overlap(hand), f"Wrist through outer sleeve {arm} at {frame}")
                require(not inner.overlap(hand), f"Wrist through lining {arm} at {frame}")
                cuff = lining.evaluated_get(graph).data.vertices
                closest = min(hand.find_nearest(v.co)[3] for v in cuff[-raised_sleeve.INSET_COLUMNS:])
                require(0 < closest < .005, f"Loose wrist opening {arm} at {frame}: {closest} m")
                require(not tree.overlap(robe), f"Sleeve {arm} cuts through the robe at {frame}")
        for name, sample in played.items():
            require(np.max(abs(sample[0] - sample[-1])) < 2e-6, f"Open silk loop on {name}")
        throw = np.ptp(played[right.name][:, :, 0], axis=0).max()
        swing = np.ptp(played[ties.name][:, :, 0], axis=0).max()
        require(.012 < swing < .044, f"Unexpected excursion of the belt: {swing} m")
        print(f"Checked the four belt ends on {len(frames)} frames, lateral travel {swing * 1000:.2f} mm")
        require(.08 < throw < .20, f"Unexpected excursion of the silk edge: {throw} m")
        print(f"Checked raised sleeves on frames {stage.frame_start}–{stage.frame_end}, hem travel {throw * 1000:.2f} mm")
        print(f"Verified both thumbs and {len(holes) * len(frames)} tone-hole states")
        print(f"Checked lips in {len(gaps)} frames, gap {gaps.min() * 1000:.3f}–{gaps.max() * 1000:.3f} mm, "
              f"detailed grip and yoke in {len(detailed)} poses")
        return played
    finally:
        stage.frame_set(original)
