"""Measure the two performances on the saved object graph and packed half ticks."""

import numpy as np
from mathutils import Vector
from action_contact import playback
from council_cast import FOCUS, INTERVAL, BURST
from jade_bottle import NAME
from movement import FPS, controller
from prop_contact import moving_meshes
from sect_checks import attached
from tomb_checks import expect, gap


def sample_vertices(obj, material):
    slot = obj.data.materials.find(material)
    if slot < 0:
        raise ValueError(f"{obj.name} has no {material}")
    ids = sorted({i for face in obj.data.polygons if face.material_index == slot for i in face.vertices})
    if len(ids) < 80:
        raise ValueError(f"Insufficient samples of {material}")
    return ids


def bottle(scene, ms, count):
    vessel = ms[NAME]
    name = "Dan Bai | arm +1"
    hand = ms[name + " | palm"]
    if not controller(scene.objects[NAME]) or controller(scene.objects[NAME]) != controller(
        scene.objects[hand.name]
    ):
        raise ValueError("Vessel is not bound to the displayed hand")
    # No relative degrees of freedom. Check their fit once, then verify
    # the attitude and the neighbouring meshes again at every half tick.
    expect(vessel, hand, 0)
    clearance = gap(vessel, hand)
    if not 0 < clearance < 0.0013:
        raise ValueError(f"Bottle stands {clearance} m off the hand")
    pellet = sample_vertices(scene.objects[NAME], "rosePellet")
    glaze = sample_vertices(scene.objects[NAME], "pearlGlaze")
    parts = [
        ms[n]
        for n in (
            name + " | cuff",
            name + " | wrist bone",
            "Dan Bai | arm -1 | palm",
            "Dan Bai",
            "Dan Bai | visage",
        )
    ]
    level = []
    for i in range(count):
        for obj in (vessel, hand, *parts):
            obj.step(i)
        for obj in parts:
            expect(vessel, obj, i)
        expect(hand, parts[0], i)
        expect(hand, parts[1], i, touching=True)
        mouth = vessel.points[glaze]
        medicine = vessel.points[pellet]
        c = medicine.mean(axis=0)
        axis = c - mouth.mean(axis=0)
        if axis[2] / np.linalg.norm(axis) < 0.991:
            raise ValueError(f"Flask tilts at {i}/48")
        depth = mouth[:, 2].max() - medicine[:, 2].max()
        if not 0.003 < depth < 0.011:
            raise ValueError(f"Rim fails to cover the pellet at {i}/48 by {depth}")
        level.append(c[2])
    if min(level[6 * 48 : 11 * 48]) - max(level[: 3 * 48] + level[15 * 48 :]) < 0.196:
        raise ValueError("Missing lift or return")
    # Cast from the actual near lens. The first triangle along the ray
    # must be the medicine, never the lip of the vessel or a false lid.
    vessel.step(round(INTERVAL * 48))
    eye = scene.objects["Study | council.bottle"].matrix_world.translation
    aim = Vector(vessel.points[pellet].mean(axis=0))
    hit = vessel.geometry.ray_cast(eye, (aim - eye).normalized())
    if hit[0] is None or not set(vessel.faces[hit[2]]).issubset(pellet):
        raise ValueError("Cannot see inside the bottle")
    print(f"Dan Bai | {count} holds, {clearance * 1000:.3f} mm over the palm. Pellet through the neck.")


def timing(scene):
    if (scene["chapter_still"] - 1) != INTERVAL * FPS or (Vector(scene["chapter_focus"]) - FOCUS).length > 0.0001:
        raise ValueError("Wrong courtyard mark or intermission")
    face = scene.objects["Zhang | visage"]
    jaw = face.data.shape_keys.key_blocks["Speak"]
    with playback(scene):

        def at(seconds):
            scene.frame_set(1 + round(seconds * FPS))

        at(INTERVAL)
        if jaw.value > 0.001:
            raise ValueError("Unsettled lips during the pause")
        at(BURST + 0.917)
        if jaw.value < 0.893:
            raise ValueError("Missing reaction to the breakthrough")
        for label, t in (
            ("Zhang | neck", 14.316),
            ("Chen | looking", 13.774),
            ("Su | neck", 13.77),
            ("Dan Bai | neck", 14.617),
        ):
            at(t)
            matrix = scene.objects[label].matrix_world
            view = matrix.to_3x3() @ Vector((0, -1, 0))
            target = FOCUS + Vector((0, 0, 0.56)) - matrix.translation
            if view.normalized().dot(target.normalized()) < 0.971:
                raise ValueError(f"{label} failed to turn to Qingran")
        for i in range(4):
            suspension = scene.objects[f"Bell | suspension {i}"]
            at(BURST)
            if abs(suspension.rotation_euler.to_quaternion().angle) > 0.06:
                raise ValueError("Bells moved ahead of the breakthrough")
            at(BURST + 0.286 + (suspension.location - FOCUS).length / 13.8)
            if suspension.rotation_euler.to_quaternion().angle < 0.153:
                raise ValueError("Bells failed to move")
        hand = scene.objects["Chen | arm -1 | fingers"]

        def centre(t):
            at(t)
            return hand.matrix_world @ (sum((v.co for v in hand.data.vertices), Vector()) / len(hand.data.vertices))

        raised = [centre(t) for t in (14.596, 15.046, 15.571, 15.997)]
        if min(p.z for p in raised) - max(centre(13).z, centre(17.5).z) < 0.36:
            raise ValueError("No lifted hand in Chen's wave")
        delta = np.diff([p.y for p in raised])
        if not (delta[0] < -0.19 and delta[1] > 0.19 and delta[2] < -0.16):
            raise ValueError("Waving hand misses its change of direction")


def fitted_faces(scene):
    """The two central inner lip rolls are less than a millimetre apart at
    rest. Opening only the coarser chin surface used to leave them sealed.
    """
    face = scene.objects["Zhang | visage"]
    rest, opened, _ = face.data.shape_keys.key_blocks
    mid = [
        i
        for i, v in enumerate(rest.data)
        if abs(v.co.x) < 0.0001 and -0.12801 < v.co.y < -0.1277 and 1.4944 < v.co.z < 1.4948
    ]
    if len(mid) != 2:
        raise ValueError("Lost the two inner lip rolls")
    lower, upper = sorted(mid, key=lambda i: rest.data[i].co.z)
    opening = opened.data[upper].co.z - opened.data[lower].co.z
    if not 0.010 < opening < 0.018:
        raise ValueError(f"Zhang's astonished mouth opened by {opening} m")

    shirt = scene.objects["Chen | chest"]
    head = scene.objects["Chen | visage"]
    if shirt.data.materials.find("skin") >= 0:
        raise ValueError("A second throat would protrude when Chen looks up")
    ends = [v.co.copy() for v in head.data.vertices if v.co.z < 1.413]
    if not ends:
        raise ValueError("Missing lower neck")
    with playback(scene):
        for i in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(i)
            local = shirt.matrix_world.inverted() @ head.matrix_world
            for end in ends:
                x, y, z = local @ end
                if (x / 0.084) ** 2 + ((y + 0.007) / 0.078) ** 2 > 1 or z > 1.447:
                    raise ValueError(f"Nape outside the standing collar at {i}: {(x, y, z)}")
    print(f"Council | lip aperture {1000 * opening:.2f} mm, collar covers both poses")


def verify_council(scene):
    fitted_faces(scene)
    timing(scene)
    parts, count = moving_meshes(scene, lambda name: name.startswith(("Su", "Dan Bai", "Zhang")))
    bottle(scene, parts, count)
    upper = [
        m for m in parts.values() if m.name == "Su" or m.name.startswith(("Su | arm", "Su | beard", "Su | hem"))
    ]
    for i in range(count):
        for m in upper:
            m.step(i)
        attached(parts, i)
