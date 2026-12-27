"""Reopen the serialized court. Check the seams, planted boots, the chin
surface under the animated beard and the neighbouring rows' response.
"""

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from action_contact import playback
from garment import draped_local
from prop_contact import moving_meshes


def attached(ms, tick):
    coat = ms["Su"]
    hem = ms["Su | hem and shoes"]
    beard = ms["Su | beard"]
    for key in ("Su | arm -1", "Su | arm +1"):
        cuff, arm, palm, bone = [ms[key + " | " + role] for role in ("cuff", "shoulder", "palm", "wrist bone")]
        for a, b in ((cuff, arm), (arm, coat), (palm, bone)):
            if not a.crosses(b):
                raise ValueError(f"{a.name} lost {b.name} at {tick}/48")
        for a, b in ((palm, cuff), (palm, beard), (palm, coat), (cuff, coat), (cuff, hem)):
            if a.crosses(b):
                raise ValueError(f"{a.name} crossed {b.name} at {tick}/48")


def jaw(scene):
    """Check the roots against the displaced, not just the rest, chin.
    Witness each sculpted mouth extreme and a return to the closed pose.
    """
    face = scene.objects["Su | visage"]
    beard = scene.objects["Su | beard"]
    points = np.array([v.co for v in beard.data.vertices])
    roots = points.reshape(-1, 10, 2, 3)[:, 0].mean(axis=1)
    if len(roots) != 349:
        raise ValueError("Missing beard guides")
    faces = [p.vertices[:] for p in face.data.polygons]
    distances = []
    shapes = face.data.shape_keys.key_blocks
    if list(shapes.keys()) != ["Basis", "Speak", "Resolve"]:
        raise ValueError("Missing speaking shapes")
    motion = []
    with playback(scene):
        for frame in range(1, scene.frame_end + 1):
            scene.frame_set(frame)
            motion.append([shapes["Speak"].value, shapes["Resolve"].value])
            if frame % 4 and not max(motion[-1]) > 0.97:
                continue
            local = face.matrix_world.inverted() @ beard.matrix_world
            surface = BVHTree.FromPolygons(draped_local(face)[:, :3], faces)
            for start in roots:
                spot = local @ Vector(start)
                point, normal, _, _ = surface.find_nearest(spot)
                distances.append((spot - point).dot(normal))
    if (np.max(motion, axis=0) < 0.97).any() or max(distances) > 0.0001 or min(distances) < -0.006:
        raise ValueError(f"Detached or buried beard roots: {min(distances)} .. {max(distances)}")
    print(
        f"Su | {len(distances):,} sampled roots {min(distances) * 1000:.2f}..{max(distances) * 1000:.2f} mm inside chin"
    )


def counsel(scene):
    from departure import TOP

    tailoring(scene)

    ms, count = moving_meshes(
        scene,
        lambda name: (
            name == "Su"
            or name.startswith(("Su | arm ", "Su | beard", "Su | hem", "Su | boot", "Elder ", "Disciple "))
        ),
    )
    audience = [k for k in ms if k.startswith("Disciple ") and " | " not in k]
    leaders = [k for k in ms if k.startswith("Elder ") and " | " not in k]
    if len(audience) != 12 or len(leaders) != 4:
        raise ValueError("The nearer files and the elders must be separately dressed")
    # Measure the performance, not a joint name or a number of objects.
    reactions = []
    for name in audience:
        r, _ = ms[name].motion
        # With the waist as the hinge, compare the vertical in local space.
        angle = np.arccos(np.clip(r[:, 1, 1], -1.0, 1.0))
        if np.max(angle) < 0.204 or np.argmax(angle) < 9.4 * 48:
            raise ValueError(f"{name} did not respond to the closing words")
        reactions.append(int(np.argmax(angle)))
    if max(reactions) - min(reactions) < 17:
        raise ValueError("All the rows move as a single rigid group")
    bound = [m for k, m in ms.items() if k.startswith("Su")]
    feet = [ms[f"Su | boot {s}"] for s in (-1, 1)]
    for i in range(count):
        for part in bound:
            part.step(i)
        attached(ms, i)
        for boot in feet:
            if not 0 <= boot.bound[0][2] - TOP < 0.008:
                raise ValueError(f"{boot.name} lost ground at {i}/48")
    print(
        f"Su | {count} connected poses, {len(audience)} individual bows across {max(reactions) - min(reactions)} half frames"
    )
    jaw(scene)


def tailoring(scene):
    """The closed lapel must cover the blue chest from throat to the sash.
    Verify the actual face assignments on both loose wrists as well.
    """
    from prop_contact import wrist_pigments

    wrist_pigments(scene, "Su | arm")
    seams(scene)
    for k in (-1, 1):
        shoulder = scene.objects[f"Su | arm {k:+} | shoulder"].data
        shades = {shoulder.materials[p.material_index].name for p in shoulder.polygons}
        if not {"deepBand", "seaThread", "silver"} <= shades:
            raise ValueError("Missing the facing inside the oversleeve")
    cloth = scene.objects["Su"].data
    vertices = [v.co[:] for v in cloth.vertices]

    def section(*materials):
        faces = [p.vertices[:] for p in cloth.polygons if cloth.materials[p.material_index].name in materials]
        if not faces:
            raise ValueError(f"Missing collar section: {materials}")
        return BVHTree.FromPolygons(vertices, faces)

    if section("sectSilk").overlap(section("silkHem", "moonFlax")):
        raise ValueError("Fluted chest pokes through Su's lapel")


def defence(scene):
    """Land in the open space between the opposed ranks. Use the boot
    surfaces and the actual composed neck frame to test the order of events.
    """
    from standoff import H, LAND, APPROACH

    tailoring(scene)
    names = ["Su", *(f"Elder {k}" for k in range(4))]
    ms, count = moving_meshes(
        scene,
        lambda key: (
            key == "Su"
            or key.startswith(
                (
                    "Su | arm",
                    "Su | beard",
                    "Su | hem",
                    "Su | boot",
                    "Su | visage",
                    "Elder ",
                    "Accuser ",
                    "Encircled ",
                )
            )
        ),
    )
    arms = [m for key, m in ms.items() if key == "Su" or key.startswith(("Su | arm", "Su | beard", "Su | hem"))]
    elders = [m for key, m in ms.items() if key.startswith("Elder 0")]
    focus = scene.objects["Su | neck"]
    rest = np.array(focus.matrix_world.to_3x3() @ Vector((0, -1, 0)))
    rotation, _ = ms["Su | visage"].motion
    from book import BASIS

    facing = (rotation @ (BASIS @ rest)) @ BASIS
    start = int(LAND * 48)
    pupils = [ms[f"Encircled {j}"] for j in range(5)]
    rivals = [ms[f"Accuser {j}"] for j in range(5)]
    leader = ms["Su | boot 1"]
    leader.step(0)
    origin = leader.points.mean(axis=0)
    landings = []
    for who in names:
        contacts = []
        for side in (-1, 1):
            shoe = ms[f"{who} | boot {side}"]
            heights = []
            centres = []
            for i in range(count):
                shoe.step(i)
                heights.append(shoe.bound[0][2] - H)
                centres.append(shoe.points.mean(axis=0))
            landed = np.flatnonzero(np.array(heights) < 0.0081)
            if not len(landed):
                raise ValueError(f"{who} never touches the terrace")
            at = int(landed[0])
            if (
                min(heights) < 0
                or heights[0] < 6
                or max(heights) < 9
                or at < start - 4
                or at > start + 29
                or max(heights[at:]) >= 0.0081
                or np.ptp(centres[at:], axis=0)[:2].max() > 0.001
            ):
                raise ValueError(f"{who}: unsteady landing {at}/48, {min(heights)}..{max(heights)}")
            contacts.append(at)
        if abs(contacts[0] - contacts[1]) > 1:
            raise ValueError(f"{who} lands on one foot")
        landings.append(max(contacts))
    if landings != sorted(set(landings)):
        raise ValueError(f"Missing separation between arrivals {landings}")
    for m in (*pupils, *rivals):
        m.step(count - 1)
    last = leader.points.mean(axis=0)
    if not (
        last[1] - origin[1] > 60
        and max(m.bound[1][1] for m in rivals) < last[1] - 3
        and min(m.bound[0][1] for m in pupils) > last[1] + 2
    ):
        raise ValueError("Not standing between the disciples and their accusers")
    if not (
        facing[start, 1] < -0.77
        and facing[round((5.39 + APPROACH) * 48), 1] > 0.74
        and facing[round((7 + APPROACH) * 48), 1] < -0.81
    ):
        raise ValueError("Su does not turn back after landing")
    for i in range(count):
        for m in (*arms, *elders):
            m.step(i)
        attached(ms, i)
        for left in arms:
            for right in elders:
                if left.crosses(right):
                    raise ValueError(f"{left.name} crossed {right.name} at {i}/48")
    print(f"Su | {count} poses, five landings at {landings}/48, glance and return")
    jaw(scene)


def seams(scene):
    """Silver piping is stitched over a shared edge. Exclude that trim
    and exact neighbours at a seam, never the lining or the wrist itself.
    """
    for sign in (-1, 1):
        for piece in ("wrist bone", "cuff", "shoulder"):
            obj = scene.objects[f"Su | arm {sign:+} | {piece}"]
            mesh = obj.data
            points = [v.co[:] for v in mesh.vertices]
            faces = [p.vertices[:] for p in mesh.polygons if mesh.materials[p.material_index].name != "silver"]
            tree = BVHTree.FromPolygons(points, faces)
            for i, j in tree.overlap(tree):
                if i >= j:
                    continue
                adjacent = any(points[a] == points[b] for a in faces[i] for b in faces[j])
                if not adjacent:
                    raise ValueError(f"Self-intersection in {obj.name}, faces {i} / {j}")
