"""Narrow phase for moving, close-fitting props, in Blender world metres.

Use the actual exported tracks and include each half tick. This catches two
ends of a tight fit moving correctly at 24 Hz but crossing during playback.
"""

from mathutils.bvhtree import BVHTree
import numpy as np

from book import BASIS
from clearance import frames
from movement import controller, rig


class MotionSurface:
    def __init__(self, mesh, matrices):
        self.name = mesh.name
        points = np.array([v.co for v in mesh.data.vertices])
        transform = np.asarray(mesh.matrix_world)
        self.rest = (points @ transform[:3, :3].T + transform[:3, 3]) @ BASIS.T
        self.faces = [list(f.vertices) for f in mesh.data.polygons]
        parent = controller(mesh)
        self.motion = matrices[parent] if parent else None
        self.targets = None
        self.step(0)

    def bind_pair(self, mesh, weights, names):
        """Use the same two joint-local shape keys and half-frame weights
        as the real-time garment or face. Preserve the reference mesh."""
        if mesh.name != self.name or self.motion is None or not mesh.data.shape_keys:
            raise ValueError(f"Missing shape rig on {self.name}")
        basis, first, second = mesh.data.shape_keys.key_blocks
        if (first.name, second.name) != names:
            raise ValueError(f"Expected {names} on {self.name}")
        if weights.shape != (len(self.motion[0]), 2):
            raise ValueError("Weight and joint sample counts differ")
        linear = np.array(mesh.matrix_world)[:3, :3]
        rest = np.array([v.co for v in basis.data])
        def delta(target):
            return (np.array([v.co for v in target.data]) - rest) @ linear.T @ BASIS.T
        self.targets = (weights, delta(first), delta(second))
        self.step(0)

    def step(self, i):
        if self.motion is None and hasattr(self, "bound"):
            return
        p = self.rest
        if self.targets is not None:
            weights, a, b = self.targets
            p = p + a * weights[i, 0] + b * weights[i, 1]
        if self.motion is not None:
            r, t = self.motion
            p = p @ r[i].T + t[i]
        self.points = p @ BASIS
        self.bound = (self.points.min(axis=0), self.points.max(axis=0))
        self._surface = None

    @property
    def geometry(self):
        if self._surface is None:
            self._surface = BVHTree.FromPolygons(self.points, self.faces)
        return self._surface

    def crosses(self, other):
        a, b = self.bound
        c, d = other.bound
        if np.any(a > d) or np.any(c > b):
            return False
        return bool(self.geometry.overlap(other.geometry))


def bind_exported_pair(scene, mesh, entry, count, names):
    """Replay a previously verified pair on every film tick and midpoint."""
    sampled = np.asarray(entry["weights"])
    if sampled.shape != ((count + 1) // 2, 2) or count % 2 == 0:
        raise ValueError(f"{mesh.name}: wrong morph sampling interval")
    weights = np.empty((count, 2))
    weights[::2] = sampled
    weights[1::2] = 0.5 * (sampled[1:] + sampled[:-1])
    mesh.bind_pair(scene.objects[mesh.name], weights, names)


def cloth_poses(scene, mesh, count):
    return shape_poses(scene, mesh, count, ("Gather", "Settle"))


def shape_poses(scene, mesh, count, names):
    """Use the runtime's linear interpolation between authored poses."""
    obj = scene.objects[mesh.name]
    blocks = obj.data.shape_keys.key_blocks
    weights = []
    try:
        for tick in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(tick)
            weights.append([blocks[k].value for k in names])
    finally:
        scene.frame_set(scene["chapter_still"])
    w = np.array(weights)
    dense = np.empty((count, 2))
    dense[::2] = w
    dense[1::2] = 0.5 * (w[:-1] + w[1:])
    mesh.bind_pair(obj, dense, names)
    return dense


def moving_meshes(scene, match, *, motion=None):
    if motion is None:
        motion = rig(scene)
    poses = {track["name"]: frames(track) for track in motion["tracks"]}
    meshes = {o.name: MotionSurface(o, poses) for o in scene.objects if o.type == "MESH" and match(o.name)}
    return meshes, (scene.frame_end - scene.frame_start) * 2 + 1


def seat(sole,surface,role):
    bottom=sole[sole[:,2].argmin()]
    hit=surface.geometry.ray_cast(bottom+[0,0,.073],(0,0,-1),.08)[0]
    if hit is None or not .00002 < bottom[2]-hit.z < .00241:
        raise ValueError(f"{role}: sole at {bottom} unsupported on {hit}")
    return bottom


def draw_contact(scene):
    from duelist import HEIGHT, ACTOR

    meshes, count = moving_meshes(scene, lambda name: name.startswith("Qingxuan"))
    sword = meshes["Qingxuan | sword"]
    sheath = meshes["Qingxuan | case"]
    hat = meshes["Qingxuan | cap"]
    grips = []
    for prop, role in ((sword, "sword"), (sheath, "sheath")):
        fingers = meshes[f"Qingxuan | {role} | fingers"]
        if fingers.motion is None or fingers.motion is not prop.motion:
            raise ValueError(f"{role}: hand cannot maintain its grip")
        gap = min(prop.geometry.find_nearest(v)[3] for v in fingers.points)
        if gap > 0.001:
            raise ValueError(f"{role}: missing contact")
        grips.append(gap)
    clearance = []
    draw = []
    for i in range(count):
        for item in meshes.values():
            item.step(i)
        for prop in (sword, sheath, hat):
            for item in meshes.values():
                if item is prop:
                    continue
                # A worn hat overlaps the head fitting. After release there
                # must also be a gap to the hair and the moving collar.
                if (
                    prop is hat
                    and i / 48 < 1.84
                    and item.name.startswith(("Qingxuan | crown", "Qingxuan | visage", "Qingxuan | trailing lock"))
                ):
                    continue
                if prop.crosses(item):
                    raise ValueError(f"{prop.name} crosses {item.name} at {i}/48")
        draw.append(np.linalg.norm(np.mean(sword.points, axis=0) - np.mean(sheath.points, axis=0)))
        clearance.append(hat.bound[0][2] - HEIGHT)
    at_rest = np.linalg.norm(hat.points.mean(axis=0)[:2] - np.array(ACTOR[:2]))
    # The landing time depends on the orientation of the lowest vertex.
    # Locate the first contact and measure the first two rebounds from it.
    landings = np.flatnonzero(np.array(clearance) < 0.002)
    if not len(landings):
        raise ValueError("The cap never reaches the pavement")
    first = int(landings[0])
    peaks = [h for i, h in enumerate(clearance[:-1]) if i > first and clearance[i - 1] < h >= clearance[i + 1]]
    if not (
        0.31 < at_rest < 0.97
        and max(clearance[-36:]) < 0.002
        and min(clearance) > -0.0002
        and max(clearance) > 1.851
        and len(peaks) >= 2
        and 0.035 < peaks[0] < 0.11
        and 0.013 < peaks[1] < 0.033
        and np.ptp(draw) > 0.75
    ):
        raise ValueError(
            f"Incomplete draw or hat flight: travel={np.ptp(draw)}, range={at_rest}, "
            f"clearance={min(clearance)}..{max(clearance)}, landing={first}, rebounds={peaks[:3]}"
        )
    print(
        f"Qingxuan | {count} poses, two grips within {max(grips) * 1000:.3f} mm, "
        f"cap lands at {first}/48, rebounds {1000 * peaks[0]:.2f}/{1000 * peaks[1]:.2f} mm, {at_rest:.3f} m from stance, min clearance {1000 * min(clearance):.3f} mm",
        flush=True,
    )


def sword_wheel(scene):
    """Neither a full turn with an empty hand nor a sword swung through
    the retreating disciples can pass the saved-asset check."""
    from giant import ORIGIN, SWING, FINISH, CATCH, LIFT, LAND

    meshes, count = moving_meshes(scene, lambda n: n.startswith(("Giant", "Yinyang")))
    blade = meshes["Giant | sword"]
    fingers = meshes["Giant | fingers"]
    shoes = [meshes[f"Giant | boot {side}"] for side in (-1, 1)]
    targets = [meshes[f"Yinyang {i}"] for i in range(4)]
    angle = []
    support = []
    sole = []
    retreat = []
    clearance = []
    grips = []
    for i in range(count):
        t = i / 48
        for item in meshes.values():
            item.step(i)
        for obj in meshes.values():
            if obj is not blade and blade.crosses(obj):
                raise ValueError(f"Sword passes through {obj.name} at {t:.4f}s")
        if t <= LIFT:
            for shoe in shoes:
                point = shoe.points[np.argmin(shoe.points[:, 2])]
                support.append(blade.geometry.find_nearest(point)[3])
        if t >= LAND:
            sole.append(min(shoe.bound[0][2] for shoe in shoes) - ORIGIN.z)
        if t >= CATCH:
            grips.append(min(blade.geometry.find_nearest(p)[3] for p in fingers.points))
        if SWING <= t <= FINISH:
            direction = blade.points[-14:].mean(0) - fingers.points.mean(0)
            angle.append(np.arctan2(direction[1], direction[0]))
        retreat.append([np.linalg.norm(m.points.mean(0)[:2] - np.array(ORIGIN[:2])) for m in targets])
        clearance.append(blade.bound[0][2] - ORIGIN.z)
    turn = np.ptp(np.unwrap(angle))
    withdrawn = np.subtract(retreat[-1], retreat[0])
    if not (
        min(clearance) > 0.08
        and max(support) < 0.008
        and max(grips) < 0.0015
        and 6.13 < turn < 6.73
        and min(withdrawn) > 1.17
        and np.allclose(sole, 0.006, atol=0.001)
    ):
        raise ValueError(
            f"Blade {min(clearance)} shoe {max(support)} palm {max(grips)} turn {turn} retreat {withdrawn}, ground {min(sole)}..{max(sole)}"
        )
    print(
        f"Giant | {count} poses, {np.degrees(turn):.1f} degrees, palm gap {max(grips) * 1000:.2f} mm, "
        f"retreat {min(withdrawn):.2f} to {max(withdrawn):.2f} m",
        flush=True,
    )


def wake_contact(scene):
    """Check both touches on the loaded model at playback rate and on half ticks."""
    meshes, count = moving_meshes(scene, lambda n: n == "Yun" or n.startswith("Yun |"))
    body = [meshes["Yun"], meshes["Yun | hem and shoes"], meshes["Yun | visage"]]
    body.extend(
        part for name, part in meshes.items() if any(key in name for key in ("Hazel eye", "eyelid", "Eyebrows"))
    )
    holds = (("pressure", 2.702, 3.886, body[2]), ("search", 5.511, 6.68, body[1]))
    hands = [(meshes[f"Yun | {part} | palm"], meshes[f"Yun | {part} | cuff"]) for part, *_ in holds]
    gaps = [[], []]
    for i in range(count):
        for piece in body:
            piece.step(i)
        for j, (palm, cuff) in enumerate(hands):
            for part in palm, cuff:
                part.step(i)
                for neighbour in body:
                    if part.crosses(neighbour):
                        raise ValueError(f"{part.name} crosses {neighbour.name} at {i}/48")
            if palm.crosses(cuff):
                raise ValueError(f"Hand protrudes through the binding at {i}/48 on {palm.name}")
            _, begin, end, target = holds[j]
            if begin <= i / 48 <= end:
                gaps[j].append(min(target.geometry.find_nearest(v)[3] for v in palm.points))
        if hands[0][0].crosses(hands[1][0]):
            raise ValueError(f"Yun's hands meet at {i}/48")
    for (label, *_), readings in zip(holds, gaps, strict=True):
        if not readings or max(readings) > 0.003:
            raise ValueError(f"Yun: missing {label} contact")
        print(f"Yun | {label}, {count} samples, {len(readings)} touches, widest gap {max(readings) * 1000:.2f} mm")
    sleepers = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("Waiting |")]
    if len(sleepers) != 26:
        raise ValueError("Thirteen waiting guards and disciples must have both face and robe")
    for piece in sleepers:
        materials = {m.name for m in piece.data.materials}
        if materials.intersection({"jade", "gold", "bronze", "hazel"}):
            raise ValueError(f"{piece.name}: open eyes or unclaimed valuables")
        if "visage" not in piece.name:
            soles = min((piece.matrix_world @ v.co).z for v in piece.data.vertices)
            if not 6.624 <= soles <= 6.632:
                raise ValueError(f"{piece.name}: missed floor by {soles - 6.624:.4f} m")


def wrist_pigments(scene, label):
    for k in (-1, 1):
        pigments = []
        for section in ("wrist bone", "palm"):
            mesh = scene.objects[f"{label} {k:+} | {section}"].data
            pigments.append({mesh.materials[p.material_index].name for p in mesh.polygons} & {"tanned", "skin"})
        if pigments[0] != pigments[1] or len(pigments[0]) != 1:
            raise ValueError(f"{label} {k:+}: pigment break at wrist {pigments}")


def offered_packet(scene, label, supporting, others):
    """Inspect the rigid contact once, then test every other moving
    surface at keys and half keys. A common transform preserves the gap.
    """
    names={label,supporting,*others}
    meshes,ticks=moving_meshes(scene,names.__contains__)
    if meshes.keys()!=names:
        raise ValueError(f"{label}: missing meshes {names-meshes.keys()}")
    packet, hand=meshes[label],meshes[supporting]
    if hand.motion is None or hand.motion is not packet.motion:
        raise ValueError(f"{label}: independent grip")
    if hand.crosses(packet):
        raise ValueError(f"{label}: support penetrates wrapper")
    distances=np.asarray([packet.geometry.find_nearest(p)[-1] for p in hand.points])
    pads=hand.points[distances<.0013]
    if not .0001<distances.min()<.00095 or len(pads)<3:
        raise ValueError(f"{label}: missing support, {len(pads)} points, clearance {distances.min()*1000:.3f} mm")
    span=np.linalg.norm(pads[:,None,:]-pads[None,:,:],axis=-1).max()
    if span<.069:
        raise ValueError(f"{label}: balanced on one tip ({span*1000:.2f} mm)")
    heights=[]
    for i in range(ticks):
        packet.step(i)
        heights.append(packet.points[:,2].mean())
        for other in others:
            surface=meshes[other]
            surface.step(i)
            if packet.crosses(surface):
                raise ValueError(f"{label}: intersects {other} at {i}/48")
    if np.ptp(heights)<.117:
        raise ValueError(f"{label}: missing presentation")
    print(f"{label} | {ticks} poses, span {span*1000:.2f} mm, clearance {distances.min()*1000:.3f} mm; lift {np.ptp(heights):.3f} m")


def aftertaste(scene):
    """The packet follows the raised right wrist. The other hand may
    approach the moustache but neither may pass through the beard."""
    packet="Su | keepsake"
    jaw=("Su | visage","Su | moustache","Su | beard")
    offered_packet(scene,packet,"Su | arm +1 | palm",("Su | arm -1 | palm",*jaw))
    names=(*jaw,"Su | arm -1 | palm","Su | arm +1 | palm")
    meshes,count=moving_meshes(scene,names.__contains__)
    for tick in range(count):
        for m in meshes.values():
            m.step(tick)
        for a in names[-2:]:
            for b in jaw:
                if meshes[a].crosses(meshes[b]):
                    raise ValueError(f"{a} enters {b} at {tick}/48")
