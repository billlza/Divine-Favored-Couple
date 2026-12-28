"""Physical tests for both parts of the east ward. Keep the shoulder
cut, fracture and fixed finger contact on the packed half-frame clock.
"""

import numpy as np
from mathutils import Vector

from book import PathProfile
from lens_checks import near_field
from mirage import COUNT, IMPACT
from movement import FPS
from procession_checks import grip_index, paving, touch
from prop_contact import moving_meshes
from recalled_guard import FLOOR, HOLD, NAME
from storm_checks import held_blade
from tomb_checks import expect


def wall(scene, manifest):
    p = PathProfile(scene["district"])
    source = "East | stone and elm"
    obstacle = paving(scene, source)
    for lens in manifest["replays"]:
        near_field(scene, source, lens)
    # Before rounding the corner, every eye on both shoulders of the
    # first court must meet the wall before reaching the second cast.
    rays = 0
    for y in np.linspace(-21, -8, 53):
        for x in np.linspace(p.edge(y, -1), p.edge(y, 1), 9):
            for h in (1.37, 1.71):
                eye = Vector((x, y, FLOOR + h))
                for point in (
                    (4.131, 18.49, 5.937),
                    (4.971, 20.717, 5.711),
                    (4.843, 20.411, 4.66),
                    (6.741, 19.813, 4.571),
                ):
                    axis = Vector(point) - eye
                    hit = obstacle.ray_cast(eye, axis, axis.length)[0]
                    if hit is None or abs(hit.y - 3.07) > 0.87:
                        raise ValueError(f"Second court visible from {eye} towards {point}")
                    rays += 1
    print(f"East | {rays} blocked sight lines across the screen")


def break_seal(ms):
    n = HOLD * 2 * FPS + 1
    tip = held_blade(ms, n, NAME, FLOOR)
    blade = ms[NAME + " | sword"]
    fragments = [ms[f"Mirage | tracery {j}"] for j in range(COUNT)]
    collisions = []
    for i in range(n):
        blade.step(i)
        for shard in fragments:
            shard.step(i)
            if blade.crosses(shard):
                collisions.append((i, shard.name))
    hit = 2 * IMPACT
    speed = np.linalg.norm(np.diff(tip, axis=0), axis=1) * 2 * FPS
    if (
        collisions != [(hit, fragments[0].name)]
        or np.argmax(speed) != hit
        or np.ptp(np.flatnonzero(speed > 11)) >= 22
    ):
        raise ValueError(f"Expected one live contact at {hit}/48, got {collisions[:6]}")
    print(f"Mirage | contact at {hit}/48, maximum tip speed {speed.max():.2f} m/s")


def buckle(ms, n):
    token = ms["East | buckle"]
    wrist = ms["Chen | cuff -1 | fingers"]
    body = ms["East | Ling"]
    expect(token, body, 0)
    if min(body.geometry.find_nearest(p)[3] for p in token.points) > 0.001:
        raise ValueError("Detached belt ornament")
    wrist.step(710)
    pad = grip_index(wrist, token)
    actor = [m for k, m in ms.items() if k.startswith("Chen | ")]
    limbs = [m for m in actor if "leg " in m.name]
    arms = [m for m in actor if "cuff " in m.name]
    dist = []
    for i in range(2 * FPS * HOLD, n):
        for mesh in actor:
            mesh.step(i)
            for obstacle in (body, token, ms["East | Quan"]):
                expect(mesh, obstacle, i)
        for m in arms:
            for leg in limbs:
                expect(m, leg, i)
            expect(m, ms["Chen | visage"], i)
        if 681 <= i <= 731:
            dist.append(touch(wrist, token, pad))
        if (i < 546 or i > 845) and touch(wrist, token, pad) < 0.071:
            raise ValueError(f"Finger not released at {i}/48")
    if len(dist) != 51 or min(dist) < 0.00017 or max(dist) > 0.00087 or np.ptp(dist) > 0.000037:
        raise ValueError(f"The fingertip slid over the clasp at {min(dist)} to {max(dist)} m")
    print(f"East | {len(dist)} buckle contacts, gap {min(dist) * 1000:.3f}-{max(dist) * 1000:.3f} mm")


def verify(scene, manifest, clip):
    wall(scene, manifest)
    ms, n = moving_meshes(
        scene,
        lambda name: name.startswith(
            ("Chen | ", NAME, "Mirage |", "East | Ling", "East | Quan", "East | buckle")
        ),
        motion=clip,
    )
    break_seal(ms)
    buckle(ms, n)
