"""Measure the packaged native costume against posed guides and the ground.
All positions stay in rest metres until the world transform is requested."""

import json
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

from book import BASIS
from native_performance import FOLDER, METRES, bones, matrix


def transforms(take, records):
    """Local sample and quaternion midpoint, matching the 48 Hz rig sweep."""
    keys = [[matrix(entry) for entry in row] for row in take["clip"]["frames"]]
    parents = [row["parent"] for row in records]
    result = []
    for i in range(2 * len(keys) - 1):
        state = keys[i // 2]
        if i % 2:
            state = [a.lerp(b, 0.5) for a, b in zip(state, keys[i // 2 + 1], strict=True)]
        absolute = []
        for local, index in zip(state, parents, strict=True):
            absolute.append(local if index is None else absolute[index] @ local)
        result.append(np.asarray(absolute))
    return np.asarray(result)


class NativeSurface:
    def __init__(self, native, name):
        parts = [p for p in native.package["parts"] if name in p["id"]]
        ids = np.concatenate([native.indices[p["indexStart"] : p["indexStart"] + p["indexCount"]] for p in parts])
        used, lookup = np.unique(ids, return_inverse=True)
        self.indices = used
        self.faces = lookup.reshape(-1, 3)
        self.rest = native.points[used]
        self.bones = native.joints[used]
        self.weighted = np.column_stack((self.rest, np.ones(len(used))))[:, None, :] * native.weights[used, :, None]

    def skin(self, pose):
        return np.einsum("nic,nijc->nj", self.weighted, pose[self.bones, :3, :])

    def geometry(self, points):
        return BVHTree.FromPolygons(points, self.faces, all_triangles=True, epsilon=0.0001)


class NativeSkin:
    def __init__(self, take):
        self.package = json.loads((FOLDER / "liqingran.native.json").read_bytes())
        if self.package["vertexStride"] != 96:
            raise ValueError("Update the chapter contact layout")
        raw = (FOLDER / self.package["vertices"]["path"]).read_bytes()
        floats = np.frombuffer(raw, dtype="<f4").reshape(-1, 24)
        self.points = floats[:, :3]
        self.joints = np.frombuffer(raw, dtype="<u4").reshape(-1, 24)[:, 16:20]
        self.weights = floats[:, 20:24]
        self.indices = np.fromfile(FOLDER / self.package["indices"]["path"], dtype="<u4")
        records = bones()
        self.index = {b["name"]: i for i, b in enumerate(records)}
        bind = np.stack([np.array(b["inverseBind"]).reshape(4, 4).T for b in records])
        self.world = transforms(take, records)
        self.skin = self.world @ bind
        self.facing = take["facing"]
        self.origin = np.asarray(take["origin"]) @ BASIS
        self.axes = np.asarray(Matrix.Rotation(-take["facing"], 3, "Y")).T @ BASIS * METRES

    def surface(self, name):
        return NativeSurface(self, name)

    def place(self, xyz):
        return xyz @ self.axes + self.origin

    def eye_centres(self):
        """Skinned centres of both eyes in the game's Y-up coordinates."""
        eyes = self.surface("Living Eye_")
        centres = np.stack([eyes.skin(pose).mean(axis=0) for pose in self.skin])
        return self.place(centres) @ BASIS.T

    def level_footing(self):
        """TravelFooting.fit on a level chapter mark, after CharacterPlacement.
        Only use this for unrolled soles, not a bent knee, hand, or blade.
        """
        floor = self.package["bounds"][0][1]
        samples = self.points[:,1] < floor + .0001
        feet = (self.index["foot_L"],self.index["foot_R"])
        joints = self.joints[samples,0]
        if set(joints)!=set(feet) or not np.all(self.weights[samples,0]==1):
            raise ValueError("Unbound sole sample")
        points = self.points[samples]
        up = self.skin[:,joints,1,:]
        lowest = (np.einsum("ijk,jk->ij",up[:,:,:3],points)+up[:,:,3]).min(1)
        return .002 - METRES*lowest

    def gather(self, indices, points, tick):
        """Match gatherSkirt() and ChapterDrape.skirt(in:)."""
        w = self.world[tick]
        hip = w[self.index["root"], :3, 3]
        front = max(0, hip[2] - min(w[self.index[f"calf_{side}"], 2, 3] for side in "LR") - 0.024)
        back = max(0, max(w[self.index[f"foot_{side}"], 2, 3] for side in "LR") - hip[2] - 0.088)

        def ease(u):
            v = np.clip(u, 0, 1)
            return v * v * (3 - 2 * v)

        influence = ease((len(self.world) - 1 - tick) / 32)
        drop = max(0, 1.03 - hip[1]) * influence
        front *= influence
        back *= influence
        x, y, z = indices.rest.T
        k = min(1, front / 0.11)
        hem = ease((1.062 - y) / 0.294)
        face = ease((0.081 - z) / 0.138)
        out = points.copy()
        out[:, 1] += drop * np.clip((0.93 - y) / 0.89, 0.0, 1.0)
        out[:, 2] += hem * (back - (back + front) * face - 0.009 * k * np.sin(21 * x + 3 * y))
        out[:, 0] += k * hem * (0.054 * np.sin(6.3 * x) + 0.01 * np.cos(23 * y + 13 * x))
        return out


def recovery(native):
    shoes = [native.surface(f"shoe_{s}") for s in "LR"]
    layers = [native.surface(n) for n in ("skirt_0", "sheer_0", "tails_0")]
    clearance = []
    knees = []
    for tick, pose in enumerate(native.skin):
        feet = [s.skin(pose) for s in shoes]
        clearance.append(min(p[:, 1].min() for p in feet))
        knees.append(native.world[tick, native.index["calf_L"], 1, 3])
        legs = [s.geometry(q) for s, q in zip(shoes, feet, strict=True)]
        for section in layers:
            points = native.gather(section, section.skin(pose), tick)
            if points[:, 1].min() < 0.007:
                raise ValueError(f"Skirt through floor at {tick / 48:.4f}s")
            drape = section.geometry(points)
            if any(drape.overlap(leg) for leg in legs):
                raise ValueError(f"Shin or shoe through fabric at {tick / 48:.4f}s")
    if not (0.006 < min(clearance) <= max(clearance) < 0.011 and 0.044 < min(knees) < 0.071 and knees[-1] > 0.485):
        raise ValueError(f"Soles {min(clearance)}..{max(clearance)} knee {min(knees)}")
    print(
        f"Gate | {len(clearance)} steps and half steps, knee {min(knees):.4f} m, "
        f"lowest sole {min(clearance) * 1000:.2f} to {max(clearance) * 1000:.2f} mm",
        flush=True,
    )


def supports(scene, native):
    """Compare the two hand sweeps with the skinned native sleeves.
    After the catch the right attendant brushes out the wrinkled sleeve.
    """
    from prop_contact import moving_meshes

    hands, _ = moving_meshes(scene, lambda n: n.startswith("Lingxi ") and "| catch |" in n)
    for side in "RL":
        fabric = native.surface("sleeve_" + side)
        palm, cuff, upper = (hands[f"Lingxi {side} | catch | {part}"] for part in ("palm", "cuff", "shoulder"))
        gaps = []
        path = []
        end = 217 if side == "R" else 168
        for i in range(271):
            # Turning starts only when the first foot leaves the pair.
            points = native.place(fabric.skin(native.skin[i]))
            sleeve = fabric.geometry(points)
            for piece in (palm, cuff, upper):
                piece.step(i)
                if sleeve.overlap(piece.geometry):
                    raise ValueError(f"{piece.name} through sleeve at {i / 48:.4f}s")
            path.append(palm.points.mean(0))
            if 61 <= i <= end:
                gaps.append(min(sleeve.find_nearest(p)[3] for p in palm.points[::7]))
        step = np.linalg.norm(np.diff(path, axis=0), axis=1).max()
        if step > 0.04 or max(gaps) > 0.007 or min(gaps) < 0.0001:
            raise ValueError(f"Loose hand {side}, travel {step}, clearance {min(gaps)}..{max(gaps)}")
        print(f"Gate | {side} {len(gaps)} contact poses, widest palm gap {1000 * max(gaps):.2f} mm", flush=True)
