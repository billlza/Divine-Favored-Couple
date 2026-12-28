"""Check rigid surfaces at the keys and at the runtime's half-frame poses."""

from itertools import combinations

from prop_contact import moving_meshes


def check_cabinet(scene, clip):
    geometry, _ = moving_meshes(scene, lambda name: name.startswith("Order | "), motion=clip)
    tablet = geometry["Order | framed jade and carved script"]
    groups = [tablet, geometry["Order | folding leaf -1"], geometry["Order | folding leaf 1"]]
    tassels = [geometry[f"Order | knotted pendant {s}"] for s in (-1, 1)]
    origin = tablet.points.mean(axis=0)
    n = 7 * 2 * clip["fps"] + 1
    for i in range(n):
        for m in groups + tassels:
            m.step(i)
        for a, b in combinations(groups, 2):
            if a.crosses(b):
                raise ValueError(f"{a.name} clips {b.name} at tick {i}")
        for p in tassels:
            if any(p.crosses(g) for g in groups[1:]):
                raise ValueError(f"{p.name} passes through a door at tick {i}")
    travel = origin[0] - tablet.points.mean(axis=0)[0]
    if travel < 0.5:
        raise ValueError("The tablet never emerges")
    print(f"Order: {n} door poses, {travel:.3f} m of travel")


def check_table(scene, clip):
    """Half-frame contact against the actual mat, case and all moving pieces.
    Separate the large window and archive meshes from the narrow phase."""
    from disc_witness import TABLE
    from token_shards import COUNT

    desk = "Records | table, mat and case"
    ward = "Ward | carving "
    actor = "Tokugawa | sleeve "
    geometry, ticks = moving_meshes(
        scene, lambda key: key == desk or key.startswith((ward, actor)), motion=clip
    )
    fingers = [geometry[f"{actor}{s:+} | fingers"] for s in (-1, 1)]
    arms = [v for key, v in geometry.items() if key.startswith(actor)]
    disks = [v for key, v in geometry.items() if key.startswith(ward)]
    if len(arms) != 8 or len(disks) != COUNT:
        raise ValueError("Cannot verify hand clearance without both sleeves and the complete disc")
    best = float("inf")
    for tick in range(ticks):
        for part in (*arms, *disks):
            part.step(tick)
        for part in arms:
            for obstacle in (geometry[desk], *disks):
                if part.crosses(obstacle):
                    raise ValueError(f"{part.name} meets {obstacle.name} at {tick}/48")
        for finger in fingers:
            best = min(best, finger.bound[0][2] - TABLE.z)
    print(f"Ward: {ticks} poses, lowest finger {best * 1000:.2f} mm above mat")


def check_shards(scene, clip):
    import numpy as np

    from disc_witness import TABLE
    from token_shards import COUNT, SHOCK

    parts, _ = moving_meshes(scene, lambda name: name.startswith("Ward | carving "), motion=clip)
    if len(parts) != COUNT:
        raise ValueError("A piece of the ward is missing")
    base = 2 * round(SHOCK * clip["fps"])
    table = TABLE.z
    rises = []
    for i in range(base - 1, base + 49):
        heights = []
        for piece in parts.values():
            piece.step(i)
            heights.append(piece.bound[0][2] - table)
        for a, b in combinations(parts.values(), 2):
            if a.crosses(b):
                raise ValueError(f"{a.name} intersects {b.name} at {i}")
        rises.append(heights)
    rises = np.asarray(rises)
    print(f"Ward: {len(parts)} fragments, {len(rises)} poses, minimum clearance {rises.min() * 1000:.3f} mm")
    if rises.min() < 0.00008 or rises.max(0).min() < 0.029 or max(rises[-1]) > 0.0004:
        raise ValueError("Fragments must clear the desk and come to rest on its surface")


def check_train(scene, clip, actor):
    """All three pieces share the knee joint. One rest-space test covers
    every angle, provided no piece can move independently of that joint."""
    import numpy as np

    from movement import controller

    names = [f"{actor} | hem and shoes"] + [f"{actor} | boot {s}" for s in (-1, 1)]
    pieces, _ = moving_meshes(scene, names.__contains__, motion=clip)
    if len(pieces) != 3:
        raise ValueError(f"{actor}: incomplete kneeling costume")
    hem, left, right = (pieces[name] for name in names)
    for obj in names:
        mesh = scene.objects[obj]
        if controller(mesh) != actor + " | knees" or mesh.data.shape_keys:
            raise ValueError(f"{actor}: the train has left the planted knees")
    for boot in (left, right):
        if hem.crosses(boot):
            raise ValueError(f"{actor}: folded shin outside train on {boot.name}")
        # A shorter skirt ending above the entire boot must also fail.
        probes = boot.points[::13]
        from mathutils import Vector

        missed = sum(hem.geometry.ray_cast(Vector(p), (0, 0, 1), 1.07)[0] is None for p in probes)
        if missed or np.ptp(boot.points[:, 2]) < 0.13:
            raise ValueError(f"{actor}: {missed} probes missing the train on {boot.name}")
    print(f"{actor}: both shins covered by the planted train")


def check_blade(scene, clip):
    geometry, _ = moving_meshes(scene, lambda name: name.startswith("Abyss | "), motion=clip)
    steel = geometry["Abyss | dark steel and plaited hilt"]
    base = geometry["Abyss | obsidian shard"]
    n = 9 * 2 * clip["fps"] + 1
    gaps = []
    for i in range(n):
        steel.step(i)
        gaps.append(steel.bound[0][2] - base.bound[1][2])
    if min(gaps) < 0.07 or max(gaps) - min(gaps) < 0.19:
        raise ValueError("Blade stand clearance or recoil changed")
    print(f"Abyss: {n} blade poses, minimum clearance {min(gaps):.3f} m")


def eye_line(scene, clip, replay):
    """Test the near pupil from the moving game camera, at 48 Hz.
    The pupil is a narrow ellipse, smaller than the orange iris. Probe
    its central line and two flanking lines up to the actual eye surface.
    """
    import numpy as np
    from mathutils import Vector

    from book import BASIS
    from breath_dragon import local

    group, _ = moving_meshes(
        scene, lambda name: name.startswith("Golden dragon | ") and "dorsal" not in name, motion=clip
    )
    head = group["Golden dragon | antlers and muzzle"]
    jaw = group["Golden dragon | open jaw"]
    beards = [group[f"Golden dragon | whiskers {s}"] for s in (-1, 1)]
    matrix = scene.objects[head.name].matrix_world
    r, offset = head.motion
    if replay["note"] != "dragon_breath.spirit":
        raise ValueError("Missing dragon replay")
    cameras = np.array(replay["samples"])[:, :3] @ BASIS
    eyes = np.empty((2 * len(cameras) - 1, 3))
    eyes[::2] = cameras
    eyes[1::2] = 0.5 * (cameras[:-1] + cameras[1:])
    start = 2 * 7 * clip["fps"]
    if len(eyes) != len(offset) - start:
        raise ValueError("Dragon eye and camera clocks disagree")
    probes = (
        np.array(
            [
                [
                    matrix @ local(-0.202 + x, 0.189 * side, 0.031 + z)
                    for x in (-0.007, 0, 0.007)
                    for z in (-0.021, 0, 0.021)
                ]
                for side in (-1, 1)
            ]
        )
        @ BASIS.T
    )
    hidden = []
    count = 0
    clearance = []
    for j, camera in enumerate(eyes):
        i = start + j
        # At the hinge the jaw must stay inside the cheek all the way
        # through opening, including the interpolated poses.
        hinge = matrix @ local(-0.123, 0, -0.107)
        rest = np.array(hinge) @ BASIS.T
        joint = rest @ r[i].T + offset[i]
        jaw_r, jaw_offset = jaw.motion
        joint_other = rest @ jaw_r[i].T + jaw_offset[i]
        clearance.append(np.linalg.norm(joint - joint_other))
        p = (probes @ r[i].T + offset[i]) @ BASIS
        front = p[np.linalg.norm(p[:, 4] - camera, axis=1).argmin()]
        if np.linalg.norm(front[4] - camera) > 2.41:
            continue
        count += 1
        for whisker in beards:
            whisker.step(i)
            for ray in front - camera:
                if (
                    whisker.geometry.ray_cast(
                        Vector(camera), Vector(ray).normalized(), float(np.linalg.norm(ray))
                    )[0]
                    is not None
                ):
                    hidden.append(i)
                    break
    print(
        f"Dragon: {count} close poses, {len(set(hidden))} obscured; maximum hinge drift {max(clearance) * 1000:.3f} mm"
    )
    if not count or max(clearance) > 0.001 or hidden:
        raise ValueError(f"Dragon muzzle or view of the pupil failed at {sorted(set(hidden))[:14]}")
