"""Check staged contacts against the saved scene, independently of the exporter."""

from contextlib import contextmanager

import numpy as np
from mathutils.bvhtree import BVHTree


@contextmanager
def playback(scene):
    try:
        yield
    finally:
        scene.frame_set(scene["chapter_still"])


def local(obj):
    return np.asarray([(*v.co, 1.0) for v in obj.data.vertices])


def at(obj, points):
    return (points @ np.asarray(obj.matrix_world).T)[:, :3]


def surface(obj, points):
    return BVHTree.FromPolygons(points, [list(p.vertices) for p in obj.data.polygons])


def gate(scene):
    arm = scene.objects["Lin | arm -1"]
    coat = scene.objects["Zhao Ying"]
    prop = scene.objects["Lin | dropped sidearm"]
    bed = scene.objects["Nine skies | gate steps"]
    recipient = surface(coat, at(coat, local(coat)))
    sill = surface(bed, at(bed, local(bed)))
    reach = local(arm)
    model = local(prop)
    gaps = []
    heights = []
    with playback(scene):
        for tick in range(51):
            scene.frame_set(1 + tick)
            positions = at(prop, model)
            point = positions[np.argmin(positions[:, 2])]
            floor = sill.ray_cast((point[0], point[1], 13.2), (0, 0, -1), 3.0)[0]
            if floor is None:
                raise ValueError("The prop is not over a step")
            heights.append(point[2] - floor.z)
        for tick in range(63, 133):
            scene.frame_set(1 + tick)
            points = at(arm, reach)
            if recipient.overlap(surface(arm, points)):
                raise ValueError(f"Lin crosses Zhao's sleeve at {tick / 24:.4f}s")
            if tick in (87, 99):
                gaps.append(min(recipient.find_nearest(p)[3] for p in points))
    if (
        min(heights) < -0.0001
        or heights[0] < 0.5
        or max(heights[35:40]) < 0.03
        or max(heights[i] for i in (34, 40, 50)) > 0.00085
    ):
        raise ValueError(f"Lost the step, first impact or rebound: {heights[33:42]}")
    if len(gaps) != 2 or max(gaps) > 0.00075:
        raise ValueError(f"Lin misses Zhao's sleeve: {gaps}")
    print(f"Gate | held, impact, rebound and rest checked. Touches in mm: {np.asarray(gaps) * 1000}")


def qinling(scene):
    planted = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Planted javelin")]
    shaft = scene.objects.get("Javelin | eighteenth")
    if len(planted) != 17 or not shaft or not shaft.parent or shaft.parent.name != "Javelin | release":
        raise ValueError("Qinling requires seventeen planted spears and a separate thrown shaft")
    halves = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Cloud barge | broken stem")]
    if len(halves) != 2 or {o.parent.name for o in halves} != {
        "Cloud barge | severed side -1",
        "Cloud barge | severed side +1",
    }:
        raise ValueError("Missing separate broken halves of the bow")
    tip = local(shaft)
    index = np.argmax(tip[:, 2])
    with playback(scene):
        scene.frame_set(137)
        target = at(shaft, tip)[index]
        pivots = [np.asarray(obj.parent.matrix_world.translation) for obj in halves]
        if max(np.linalg.norm(p - target) for p in pivots) > 0.011:
            raise ValueError(f"Javelin missed the break point: {target}, {pivots}")
        scene.frame_set(157)
        a, b = [np.asarray(obj.parent.matrix_world.translation) for obj in halves]
        if np.linalg.norm(a - b) < 6.0:
            raise ValueError("The bow failed to separate after the hit")


def kitchen(scene):
    from board_contact import vertices

    eggs = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Last egg ")]
    if len(eggs) != 2:
        raise ValueError("The last two eggs must both be present")
    for egg in eggs:
        z = at(egg, local(egg))[:, 2]
        if abs(z.min() - 1.808) > 0.001 or abs(np.ptp(z) - 0.057) > 0.001:
            raise ValueError(f"{egg.name} is out of the tray")
    hand = scene.objects["Liu | cuff 1"]
    ladle = scene.objects["Liu | carved ladle"]
    palm = vertices(hand, "skin")
    tool = local(ladle)
    gaps = []
    heights = []
    with playback(scene):
        for frame in range(1, scene.frame_end + 1):
            scene.frame_set(frame)
            p = at(hand, palm)
            q = at(ladle, tool)
            spoon = surface(ladle, q)
            gap = min(spoon.find_nearest(v)[-1] for v in p)
            heights.append(q[:, 2].min() - 0.931)
            gaps.append(gap)
            lip = q[q[:, 2] < q[:, 2].min() + 0.048]
            if np.linalg.norm(lip[:, :2] - [0.718, 16.769], axis=1).max() > 0.31:
                raise ValueError(f"Ladle crosses pan at frame {frame}")
    if max(gaps) > 0.0009 or min(heights) < 0.808 or not min(heights) < 0.875 < max(heights):
        raise ValueError("The grip separated or the ladle missed the broth")
    print(f"Liu | {len(gaps)} frames, furthest grip gap {max(gaps) * 1000:.4f} mm, two eggs on tray", flush=True)


def support_contact(scene):
    from board_contact import vertices

    person = scene.objects["Longteng | bearded man"]
    blade = scene.objects["Longteng | checked machete"]
    grip = vertices(person)
    # The right palm is distinct from the other hand, which rests on the leg.
    grip = grip[grip[:, 0] > 0.22]
    steel = at(blade, local(blade))
    weapon = surface(blade, steel)
    body = surface(person, at(person, local(person)))
    if body.overlap(weapon):
        raise ValueError("The machete crosses the fingers or the bent knee")
    if not len(grip) or abs(steel[:, 2].min() - 4.41) > 0.003:
        raise ValueError("The support is missing the right hand or the floor")
    gap = min(weapon.find_nearest(point)[3] for point in at(person, grip))
    if gap > 0.001:
        raise ValueError(f"The fingers are {gap * 1000:.4f} mm from the hilt")
    print(f"Longteng | grip gap {gap * 1000:.4f} mm, body clear of the blade", flush=True)


def natural_salute(scene, names=("Mu Congyu", "Lin Dong"), floor=1.436):
    """Both palms are rigidly coupled for the clasp; check the actual surfaces."""
    from board_contact import vertices

    for name in names:
        pair = [scene.objects[f"{name} | cuff {sign}"] for sign in (-1, 1)]
        if not pair[0].parent or pair[0].parent != pair[1].parent:
            raise ValueError(f"{name}: wrists no longer form one clasp")
        points = []
        palms = []
        for o in pair:
            points.append(at(o, vertices(o)))
            polys = [
                list(f.vertices) for f in o.data.polygons if o.data.materials[f.material_index].name == "tanned"
            ]
            palms.append(BVHTree.FromPolygons(at(o, local(o)), polys))
        gap = min(
            target.find_nearest(v)[3] for target, cloud in zip(palms[::-1], points, strict=True) for v in cloud
        )
        if palms[0].overlap(palms[1]) or gap > 0.001:
            raise ValueError(f"{name}: the palms penetrate or separate")
        base = scene.objects[name + " | hem and shoes"]
        if base.parent or abs(at(base, local(base))[:, 2].min() - floor) > 0.008:
            raise ValueError(f"{name}: the bow moved the supporting feet")
        print(f"{name} | palms clear, {1000 * gap:.4f} mm gap, fixed feet", flush=True)


def verify_sword(scene, name, *, raised):
    """The hilt is a rigid child of the elbow like the fitted fist.
    Check the shared transform at each frame and the rest of the moving
    sword against the standalone body, even when it swings past the belt.
    """
    from board_contact import vertices

    cuff = scene.objects[name + " | cuff 1"]
    sword = scene.objects[name + " | sword"]
    actor = scene.objects[name]
    if cuff.parent is None or cuff.parent != sword.parent:
        raise ValueError(f"{name}: the sword must follow the gripping hand")
    handle = local(sword)
    weapon = surface(sword, at(sword, handle))
    if weapon.overlap(surface(cuff, at(cuff, local(cuff)))):
        raise ValueError(f"{name}: the grip or sleeve intersects the sword")
    gap = min(weapon.find_nearest(p)[3] for p in at(cuff, vertices(cuff)))
    if gap > 0.001:
        raise ValueError(f"{name}: sword is {gap * 1000:.4f} mm from the palm")
    shirt = surface(actor, at(actor, local(actor)))
    top = handle[:, 2].argmax()
    start = np.asarray(cuff.matrix_world.inverted() @ sword.matrix_world)
    base = np.asarray(actor.matrix_world).copy()
    height = []
    with playback(scene):
        for tick in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(tick)
            rel = np.asarray(cuff.matrix_world.inverted() @ sword.matrix_world)
            if not np.allclose(start, rel, rtol=0, atol=0.00002) or not np.allclose(
                np.asarray(actor.matrix_world), base
            ):
                raise ValueError(f"{name}: grip or root drift at {tick}")
            steel = at(sword, handle)
            if shirt.overlap(surface(sword, steel)):
                raise ValueError(f"{name}: sword crosses the standing figure at {tick}")
            height.append(steel[top, 2])
    if raised:
        platform = scene.objects["Nine heavens | execution platform"]
        previous = None
        reaction = []
        with playback(scene):
            for tick in range(scene.frame_start, scene.frame_end + 1):
                scene.frame_set(tick)
                pos = np.asarray(platform.matrix_world.translation)
                if previous is None:
                    previous = pos.copy()
                reaction.append(np.linalg.norm(pos - previous))
        start_lift = next((i for i, h in enumerate(height) if h - height[0] > 0.25), None)
        first = next((i for i, u in enumerate(reaction) if u > 0.04), None)
        if (
            start_lift is None
            or first is None
            or not start_lift < first <= start_lift + 14
            or max(height) - height[0] < 1.0
            or max(reaction) < 0.49
            or max(reaction[-40:]) > 0.001
        ):
            raise ValueError(f"{name}: the platform must react to the lift, then settle")
    print(
        f"{name} | {len(height)} frames, grip gap {gap * 1000:.4f} mm, tip rise {max(height) - height[0]:.3f} m",
        flush=True,
    )


def final_bout(scene):
    """Door clearance, a planted opponent and the brief pause in the booth."""
    from garment import draped_local

    bars = [scene.objects[f"Final | grille {s:+}"] for s in (-1, 1)]
    gates = [(obj, local(obj)) for obj in bars]
    tang = [(obj, local(obj)) for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("Tang Er")]
    if len(tang) < 6 or len({g.parent for g in bars}) != 2:
        raise ValueError("Missing articulated opponent or moving grille")
    host = scene.objects["Host | calls the result"]
    lowest = []
    highest = []
    gaps = []
    pause = []
    supports = {"", " | crown", " | hem and shoes", " | boot -1", " | boot 1", " | cuff 1", " | cuff -1"}
    contacts = []
    with playback(scene):
        for tick in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(tick)
            time = (tick - 1) / 24
            heights = [at(o, p)[:, 2].min() for o, p in gates]
            if abs(heights[0] - heights[1]) > 1e-4:
                raise ValueError("One portcullis lags behind")
            gaps.append(heights[0])
            bodies = {
                o.name.removeprefix("Tang Er"): at(o, draped_local(o) if o.data.shape_keys else p)
                for o, p in tang
            }
            pts = np.concatenate(list(bodies.values()))
            if tick > scene.frame_end - 60:
                contacts.extend(bodies[part][:, 2].min() for part in supports)
                if np.ptp(bodies[" | hem and shoes"][:, 1]) < 0.84:
                    raise ValueError(f"Tang's hem has not spread at tick {tick}")
            lowest.append(pts[:, 2].min())
            highest.append(pts[:, 2].max())
            if abs(pts[:, 0].mean() - 18.917) < 0.64 and heights[0] < highest[-1] + 0.2:
                raise ValueError("The eastern gate is still closed")
            if 15.75 < time < 17.6:
                pause.append(np.array(host.matrix_world))
    if gaps[0] > 1.2 or min(gaps[84:]) < 6.6 or max(gaps) - gaps[0] < 5.2:
        raise ValueError("Both fighters need a clear exit from the dark")
    if not np.allclose(lowest, 1.17, atol=0.009) or min(highest[:369]) < 2.94 or max(highest[-63:]) > 1.98:
        raise ValueError(
            f"Tang left the ground or fell early: {min(lowest)}..{max(lowest)}, {min(highest[:369])}..{max(highest[-63:])}"
        )
    if len(contacts) != 60 * len(supports) or min(contacts) < 1.17 or max(contacts) > 1.182:
        raise ValueError(f"Incomplete contact after the fall: {min(contacts)}..{max(contacts)}")
    if len(pause) < 40 or not np.allclose(pause, pause[0], atol=0.0001):
        raise ValueError("The announcer must stop mid-gesture")
    print(
        f"Final | {len(gaps)} paired gate and floor samples, host held for {len(pause)} ticks, "
        f"{len(contacts)} contacts, largest gap {(max(contacts) - 1.17) * 1000:.1f} mm", flush=True
    )


def camp(scene):
    """Walkway clearance alone misses a sentry sitting inside a gate post.
    Sweep the watch and the messenger separately from the visitor.
    """
    set_piece = scene.objects["Camp | midnight watch"]
    solid = {
        "midnight",
        "cedar",
        "verdigris",
        "gold",
        "silver",
        "jet",
        "iron",
        "tornBlue",
        "sandFlax",
        "moonFlax",
        "elm",
        "bark",
    }
    slots = {i for i, m in enumerate(set_piece.data.materials) if m.name in solid}
    hull = BVHTree.FromPolygons(
        at(set_piece, local(set_piece)),
        [list(f.vertices) for f in set_piece.data.polygons if f.material_index in slots],
    )
    guards = []
    for i in range(4):
        name = f"Guard {i}"
        skirt = scene.objects[name + " | hem and shoes"]
        chest = scene.objects[name]
        guards.append((chest, local(chest), skirt, local(skirt)))
    shoes = []
    for side in ("1", "-1"):
        shoe = scene.objects["Messenger | boot " + side]
        shoes.append((shoe, local(shoe)))
    messenger = scene.objects["Messenger"]
    torso = local(messenger)
    hips = scene.objects["Report | stride"]
    start = highest = 0
    clearances = []
    height = []
    with playback(scene):
        for tick in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(tick)

            def check_envelope(obj, xyz):
                middle = xyz.mean(axis=0)
                gap = hull.find_nearest(middle)[3]
                if gap < 0.57:
                    raise ValueError(f"{obj.name} at {tick} has only {gap:.3f} m to the nearest fixture")
                clearances.append(gap)

            for body, top, skirt, hem in guards:
                chest = at(body, top)
                lower = at(skirt, hem)
                check_envelope(body, chest)
                check_envelope(skirt, lower)
                if lower[:, 2].min() < 2.174 or chest[:, 2].min() >= lower[:, 2].max():
                    raise ValueError(f"The clothes separate from {body.name} or penetrate the mat at {tick}")
            check_envelope(messenger, at(messenger, torso))
            shoes_z = [at(obj, pts)[:, 2].min() for obj, pts in shoes]
            if abs(min(shoes_z) - 2.117) > 0.011:
                raise ValueError(f"Report | unsupported stride at {tick}: {shoes_z}")
            highest = max(highest, max(shoes_z) - 2.117)
            if tick == scene.frame_start:
                start = hips.matrix_world.translation.copy()
            height.append([o[0].matrix_world.translation.z for o in guards])
        distance = (hips.matrix_world.translation - start).length
    if not (distance > 22 and highest > 0.214 and np.all(np.ptp(np.asarray(height), axis=0) > 0.64)):
        raise ValueError("The sentries must rise and the messenger must reach the tent")
    print(
        f"Night | {distance:.2f} m run, {len(clearances)} fixture probes, least centre clearance {min(clearances):.3f} m",
        flush=True,
    )


def bloom(scene):
    """An independent measurement of the retreat, staggered opening and invocation.

    Check the figure against the evaluated petals. A distant bounding box
    can be discarded, but a shared box alone is not a collision.
    """
    layers = [[scene.objects[f"Lotus | petal {row}.{i:02d}"] for i in range(12)] for row in range(3)]
    petals = sum(layers, [])
    hinges = {p.parent for p in petals}
    if None in hinges or len(hinges) != 36:
        raise ValueError("Every lamina must have its own insertion")
    local_petals = {o: local(o) for o in petals}
    bounds = {o: np.column_stack((np.asarray(o.bound_box), np.ones(8))) for o in petals}
    body, palm = scene.objects["Minghe"], scene.objects["Minghe | cuff -1"]
    pieces = {o: local(o) for o in (body, palm, scene.objects["Minghe | visage"])}
    centre = []
    crowns = []
    reach = []
    overlaps = 0
    with playback(scene):
        for tick in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(tick)
            actors = {o: at(o, pts) for o, pts in pieces.items()}
            point = np.asarray(body.matrix_world.translation)
            centre.append(point)
            reach.append((actors[palm] - point).mean(axis=0))
            extent = np.vstack(list(actors.values()))
            low, high = extent.min(0), extent.max(0)
            cache = {}
            peaks = []
            for p in petals:
                box = at(p, bounds[p])
                if tick in (1, 58, 85, 98, scene.frame_end):
                    peaks.append(at(p, local_petals[p])[:, 2].max())
                if np.any((box.min(0) > high) | (box.max(0) < low)):
                    continue
                pts = at(p, local_petals[p])
                if np.any((pts.min(0) > high) | (pts.max(0) < low)):
                    continue
                tree = surface(p, pts)
                for o in actors:
                    if o not in cache:
                        cache[o] = surface(o, actors[o])
                    if tree.overlap(cache[o]):
                        raise ValueError(f"{p.name} crosses {o.name} at frame {tick}")
                overlaps += 1
            if peaks:
                crowns.append(np.asarray(peaks).reshape(3, 12).mean(axis=1))
    initial, pause, early, late, end = crowns
    if not (
        centre[57][1] - centre[0][1] > 22
        and centre[57][2] - centre[-1][2] > 11
        and np.max(np.abs(pause - initial)) < 0.003
        and initial[0] - early[0] > 1.2
        and early[2] - late[2] > 0.64
        and np.all(initial - end > 1.9)
    ):
        raise ValueError(f"Retreat must precede an outside-in bloom: {crowns}")
    if not (reach[-1][1] < -0.761 and reach[-1][2] - reach[0][2] > 1.1):
        raise ValueError("Invocation must extend up and towards the bridge")
    print(
        f"Lotus | {len(centre)} frames, {len(petals)} petals, {overlaps} narrow-phase checks, retreat {centre[57][1] - centre[0][1]:.3f} m",
        flush=True,
    )


def registry(scene):
    """Verify the strike, the stationary lap and the clear channel between
    the silk, desk and moving glass in every frame of the saved timeline."""
    from board_contact import vertices

    desk = scene.objects["Registry | long desk"]
    shell = scene.objects["Report | cast shell"]
    clapper = scene.objects["Report | clapper"]
    desk_surface = surface(desk, at(desk, local(desk)))
    bell = surface(shell, local(shell)[:, :3])
    striker = vertices(clapper, "gold")
    actor, head, lhand, hand, glass, disk, lap = [
        scene.objects[n]
        for n in (
            "Yu Ci",
            "Yu Ci | visage",
            "Yu Ci | cuff -1",
            "Yu Ci | cuff 1",
            "Yu Ci | jade glass",
            "Yu Ci | portrait",
            "Yu Ci | hem and shoes",
        )
    ]
    if not (
        hand.parent == glass.parent == disk.parent
        and hand.parent.name == "Yu Ci | wrist"
        and clapper.parent.parent == shell.parent
        and lap.parent is None
    ):
        raise ValueError("Invalid wrist, desk or clapper parent")
    grip = surface(glass, at(glass, local(glass)))
    if grip.overlap(surface(hand, at(hand, local(hand)))):
        raise ValueError("Hand intersects jade handle")
    gap = min(grip.find_nearest(v)[3] for v in at(hand, vertices(hand, "skin")))
    if gap > 0.001:
        raise ValueError(f"Glass slipping from the open hand, gap {1000 * gap:.3f} mm")
    held = [actor, head, lhand, hand, glass, disk, lap]
    points = {o: local(o) for o in held}
    frozen = at(lap, points[lap])
    rings = []
    cheek = []
    heights = []
    with playback(scene):
        for tick in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(tick)
            # Probe only the striking ball, separate from the suspension.
            if tick <= 40:
                inv = np.asarray(shell.matrix_world.inverted() @ clapper.matrix_world)
                q = (striker @ inv.T)[:, :3]
                rings.append(min(bell.find_nearest(v)[3] for v in q))
            pose = {o: at(o, pts) for o, pts in points.items()}
            if np.max(np.abs(pose[lap] - frozen)) > 0.00001:
                raise ValueError(f"Yu Ci slides across the seat at {tick}")
            # Broad phase against the underside and top. The actual edge
            # includes two narrow recesses, not a solid bounding slab.
            tiles = {}
            for o, pts in pose.items():
                tiles[o] = surface(o, pts)
                if tiles[o].overlap(desk_surface):
                    raise ValueError(f"{o.name} crosses the desk at frame {tick}")
            for obj in (lhand, glass, disk):
                if tiles[obj].overlap(tiles[head]):
                    raise ValueError(f"{obj.name} crosses the face at frame {tick}")
            heights.append(pose[disk][:, 2].mean())
            cheek.append(pose[head][:, 2].mean())
    contact = int(np.argmin(rings))
    if contact != 9 or rings[contact] > 0.00078 or sum(v < 0.001 for v in rings) != 1:
        raise ValueError(
            f"Expected exactly one stroke nine frames after entry, closest at {contact}: {min(rings):.5f}"
        )
    if not (cheek[25] - cheek[0] > 0.23 and heights[47] < 6.81 and heights[120] - heights[47] > 0.47):
        raise ValueError("The sleeper must wake before taking the mirror")
    print(
        f"Yu Ci | {len(heights)} frames, {len(held) * len(heights)} desk tests, "
        f"grip gap {gap * 1000:.3f} mm, clapper closest at {contact / 24:.3f} s ({1000 * rings[contact]:.3f} mm)",
        flush=True,
    )


def shopfront_clearance(scene):
    """Keep sleeves as well as feet on the shop side of the walkable boundary."""
    from book import PathProfile

    route = PathProfile(scene["district"])
    gaps = []
    for index in range(3):
        key = f"Neighbour {index}"
        pieces = (scene.objects[key], scene.objects[key + " | visage"])
        points = np.vstack([at(part, local(part)) for part in pieces])
        if not len(points) or not np.isfinite(points).all():
            raise ValueError(f"{key}: invalid shopfront mesh")
        # The left boundary is piecewise linear. Test both ends of the
        # occupant's extent and every station between them, even if no
        # vertex happens to coincide with a corner of the lane.
        x, y = points[:, :2].T
        inside = (route.d > y.min()) & (route.d < y.max())
        span = np.r_[y.min(), route.d[inside], y.max()]
        space = np.interp(span, route.d, route.left).min() - x.max()
        if space < 0.08:
            raise ValueError(f"{key}: {space:.3f} m clearance along the left of the lane")
        gaps.append(space)
    print(f"Danzong | shopfront clearance {min(gaps):.3f} m")


def verify_action(scene, name):
    if name == "sect_sendoff":
        from sect_checks import counsel

        counsel(scene)
    elif name == "lingxi_storm":
        from storm_checks import verify_storm

        verify_storm(scene)
    elif name == "yaochi_elixir":
        from procession_checks import offering

        offering(scene)
    elif name == "yaochi_garden":
        from procession_checks import visit

        visit(scene)
    elif name == "council":
        from council_checks import verify_council

        verify_council(scene)
    elif name == "dan_ruins":
        from bow_study import verify_thanks
        verify_thanks(scene)
    elif name == "sword_tomb":
        from tomb_checks import encounter

        encounter(scene)
    elif name == "hidden_errand":
        shopfront_clearance(scene)
    elif name == "jiange_assembly":
        from assembly_checks import verify_assembly

        verify_assembly(scene)
    elif name == "pepper_memory":
        from prop_contact import aftertaste

        aftertaste(scene)
    elif name == "phoenix_litter":
        from phoenix_checks import verify_exit

        verify_exit(scene)
    elif name == "sky_trace":
        from sky_watch import verify_trace

        verify_trace(scene)
    elif name == "muted_jade":
        from jade_checks import verify_call

        verify_call(scene)
    elif name == "parting_bank":
        from trial_checks import withdrawal

        withdrawal(scene)
    elif name == "soul_lamp":
        from trial_checks import arrival

        arrival(scene)
    elif name == "roving_healers":
        from herb_gatherers import departure

        departure(scene)
    elif name == "summit_post":
        from summit_checks import landing

        landing(scene)
    elif name == "hunt_briefing":
        from brief_checks import hanging_map

        hanging_map(scene)
    elif name == "soul_bloom":
        import orchid_checks

        orchid_checks.bloom(scene)
    elif name == "dragon_lake":
        from lake_checks import lake

        lake(scene)
    elif name == "soul_visit":
        from shelter_checks import delivery

        delivery(scene)
    elif name == "strange_ingredient":
        from yaochi_checks import ingredient

        ingredient(scene)
    elif name == "yaochi_furnace":
        from yaochi_checks import trial

        trial(scene)
    elif name == "yaochi_cell":
        from yaochi_checks import prison

        prison(scene)
    elif name == "rosy_cliff":
        from pupil_checks import cliff

        cliff(scene)
    elif name == "ruins":
        from pupil_checks import liberation

        liberation(scene)
    elif name == "sect_standoff":
        from sect_checks import defence

        defence(scene)
    elif name == "blood_kiln":
        from broadcast_checks import monitor

        monitor(scene)
    elif name == "linchuan":
        from strike_checks import deflection

        deflection(scene)
    elif name == "dead_site":
        from search_checks import search
        search(scene)
    elif name == "ascendant_lodge":
        from prop_contact import wake_contact
        wake_contact(scene)
    elif name == "tianquan":
        from prop_contact import sword_wheel

        sword_wheel(scene)
    elif name == "qingyun_duel":
        from prop_contact import draw_contact
        draw_contact(scene)
    elif name == "century_avenue":
        from traffic_checks import traffic
        traffic(scene)
    elif name == "ascension_desk":
        registry(scene)
    elif name == "lotus_sea":
        bloom(scene)
        verify_sword(scene, "Lotus | Chen", raised=False)
    elif name == "night_camp":
        camp(scene)
    elif name == "arena_final":
        final_bout(scene)
    elif name == "execution_dais":
        verify_sword(scene, "Execution | Chen", raised=True)
    elif name == "clear_pool":
        natural_salute(scene)
    elif name == "longteng":
        support_contact(scene)
        seats = [o for o in scene.objects if o.name.startswith("Terminal ")]
        lit = [item for item in seats if any(m.name == "blueglass" for m in item.data.materials)]
        if len(seats) != 30 or len(lit) != 15 or any(not t.name.endswith(" | active") for t in lit):
            raise ValueError("Unexpected number of working screens in the cafe")
        legs = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Spider | leg ")]
        if len(legs) != 8 or len({leg.parent for leg in legs}) != 8 or any(not leg.parent for leg in legs):
            raise ValueError("Eight independent legs required")
        with playback(scene):
            feet = [local(leg) for leg in legs]
            planted = [np.mean(cloud[cloud[:, 2] < 4.415, :3], axis=0) for cloud in feet]
            if not np.isfinite(planted).all():
                raise ValueError("No contact patch for a spider foot")
            for tick in range(1, scene.frame_end + 1):
                scene.frame_set(tick)
                for obj, cloud, toe in zip(legs, feet, planted, strict=True):
                    world = at(obj, cloud)
                    patch = world[cloud[:, 2] < 4.415]
                    if np.linalg.norm(patch.mean(axis=0) - toe) > 0.001:
                        raise ValueError(f"{obj.name} slides at {tick}")
                    if abs(np.min(world[:, 2]) - 4.41) > 0.007:
                        raise ValueError(f"{obj.name} breaks contact at {tick}")
    elif name == "hunter_house":
        kitchen(scene)
    elif name == "heaven_gate":
        gate(scene)
    elif name == "tiger_spire":
        qinling(scene)
    elif name == "thunder_prison":
        guards = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Thunder guard ")]
        reactions = {o.parent.name for o in guards if o.parent}
        if len(guards) != 36 or reactions != {f"Recoil {i:02d}" for i in range(36)}:
            raise ValueError("The thirty-six generals must each react")
    elif name == "demon_tower":
        phase = []
        for obj in scene.objects:
            if obj.type == "MESH" and obj.name.startswith("Yun | hound"):
                layer = obj.data.uv_layers.active
                uv = np.asarray([corner.uv[:] for corner in layer.data])
                if np.any(np.ptp(uv, axis=0) > 0.0001):
                    raise ValueError("The pull tears a hunter apart")
                phase.append(uv[0, 0])
        count = sum(t < 3.0 for t in phase)
        survivors = sum(t > 7.25 for t in phase)
        if count < 20 or survivors < 20 or count + survivors != len(phase):
            raise ValueError("The first rush must leave an encircling pack")
