"""Compare final USD skeleton samples to evaluated Blender meshes, in world metres."""

import bpy
import numpy as np
from pxr import Tf, Usd, UsdGeom, UsdSkel

from . import cloth_light, ravel, silver
from .binding import positions
from .validation import (
    check,
    check_coil,
    check_enamel,
    check_forelocks,
    check_hair_faces,
    check_medallion,
    check_tip_weights,
    hair_triangles,
)


def check_sections(prim, original, frame):
    """Check the order and complete face membership of each material slot after USD export."""
    label = prim.GetName()
    names = [Tf.MakeValidIdentifier(material.name) for material in original.materials]
    bound, = prim.GetRelationship("material:binding").GetTargets()
    check(bound.name == names[0], f"Missing outer finish on {label}")
    slots = np.empty(len(original.polygons), np.int32)
    original.polygons.foreach_get("material_index", slots)
    strips = [child for child in prim.GetChildren() if child.IsA(UsdGeom.Subset)]
    check(len(strips) == len(names) and {s.GetName() for s in strips} == set(names), f"Missing USD surfaces on {label}")
    for strip in strips:
        finish, = strip.GetRelationship("material:binding").GetTargets()
        indices = UsdGeom.Subset(strip).GetIndicesAttr().Get(frame)
        selected = np.flatnonzero(slots == names.index(strip.GetName()))
        check(len(selected) and finish.name == strip.GetName() and np.array_equal(np.sort(indices), selected),
              f"Misplaced {finish.name} faces on {label}")


class Performance:
    def __init__(self, path, scene):
        self.stage = Usd.Stage.Open(str(path))
        check(self.stage and self.stage.GetStartTimeCode() == scene.frame_start and self.stage.GetEndTimeCode() == scene.frame_end
              and self.stage.GetTimeCodesPerSecond() == scene.render.fps, f"Unexpected duration in {path.name}")
        root, = (UsdSkel.Root(p) for p in self.stage.Traverse() if p.IsA(UsdSkel.Root))
        self.skeleton, = (UsdSkel.Skeleton(p) for p in self.stage.Traverse() if p.IsA(UsdSkel.Skeleton))
        self.cache = UsdSkel.Cache()
        check(self.cache.Populate(root, Usd.PrimDefaultPredicate), "Missing USD skeleton hierarchy")
        self.joints = self.cache.GetSkelQuery(self.skeleton)
        check(self.joints, f"Missing joint palette in {path.name}")
        self.meshes = {}
        for prim in self.stage.Traverse():
            if prim.IsA(UsdGeom.Mesh):
                self.meshes.setdefault(prim.GetName(), []).append(prim)

    def binding(self, name):
        candidates = self.meshes.get(name.replace(" ", "_"), [])
        check(len(candidates) == 1, f"Expected one skinned {name}, found {len(candidates)}")
        prim = candidates[0]
        query = self.cache.GetSkinningQuery(prim)
        targets = UsdSkel.BindingAPI(prim).GetSkeletonRel().GetTargets()
        check(query and targets == [self.skeleton.GetPath()], f"Detached {name} in USD")
        return UsdGeom.Mesh(prim).GetPointsAttr(), query

    def pose(self, frame):
        time = Usd.TimeCode(frame)
        matrix = UsdGeom.XformCache(time).GetLocalToWorldTransform(self.skeleton.GetPrim())
        return time, self.joints.ComputeSkinningTransforms(time), np.asarray(matrix)

    @staticmethod
    def compare(name, binding, pose, original):
        attribute, skin = binding
        time, transforms, matrix = pose
        points = attribute.Get(time)
        check(points is not None and len(points) == len(original), f"{name} lost its subdivided surface in USD at {time}")
        check(skin.ComputeSkinnedPoints(transforms, points, time), f"USD skinning failed on {name} at {time}")
        world = np.asarray(points) @ matrix[:3, :3] + matrix[3, :3]
        delta = np.linalg.norm(world[:, [0, 2, 1]] * (1, -1, 1) - original, axis=1)
        check(delta.max() < .00001, f"{name} changed in USD at {time}: {delta.max()} m")
        return delta.max()

    def silk(self, played):
        """Both sleeves and the four free ends must follow the same closed wind loop in USD."""
        expected = {"Falling outer sleeve L", "Falling outer sleeve R", "Tailored tails"}
        check(played.keys() == expected, "Incomplete set of river textiles")
        for name, series in played.items():
            binding = self.binding(name)
            check(self.stage.GetEndTimeCode() == len(series), f"Incomplete silk cycle on {name}")
            errors = [self.compare(name, binding, self.pose(frame), xyz) for frame, xyz in enumerate(series, 1)]
            print(f"Matched {len(series)} USD poses of {name}, {series.shape[1]} points, max error {max(errors) * 1.e6:.2f} µm")

    def hands(self, scene, poses, frames):
        """The original USD export discarded subdivision on the hands but kept the fitted nails."""
        hands = [f"{pose} hand {side}" for pose in poses for side in "LR"]
        parts = hands + [f"{hand} nail {index}" for hand in hands for index in range(5)]
        error = self.motion(scene, parts, frames)
        print(f"Matched {len(hands)} hands and {len(parts) - len(hands)} nails in {len(frames)} USD poses, "
              f"max error {error * 1.e6:.2f} µm")

    def motion(self, scene, parts, frames):
        """Evaluate the saved mesh and the imported skin independently at each authored pose."""
        targets = [(scene.objects[name], self.binding(name)) for name in parts]
        original = scene.frame_current
        errors = []
        try:
            for frame in frames:
                scene.frame_set(frame)
                graph = bpy.context.evaluated_depsgraph_get()
                pose = self.pose(frame)
                for obj, binding in targets:
                    live = obj.evaluated_get(graph)
                    matrix = np.asarray(live.matrix_world)
                    world = positions(live) @ matrix[:3, :3].T + matrix[:3, 3]
                    errors.append(self.compare(obj.name, binding, pose, world))
        finally:
            scene.frame_set(original)
        return max(errors)

    def hemp_charts(self, scene):
        """Check the independent weave and contact data after USD indexing and skinning."""
        required = {"Tailored shirt", "Tailored robe", "Supper Tailored band", "Supper lap",
                    "Storm gathered skirt", "Bed gathered skirt", "Flight overskirt", "Kneeling folds"}
        required.update(f"{pose} {part} {side}" for pose in cloth_light.POSES for side in "LR"
                        for part in ("hanging sleeve", "turned cuff"))
        cloth = cloth_light.surfaces(scene)
        check({obj.name for obj in cloth} == required, "Missing or unexpected hemp surface")
        charts = {}
        for obj in cloth:
            mesh = obj.data
            layer = cloth_light.LAYER
            check(list(mesh.uv_layers.keys()) == ["UVMap", layer] and mesh.uv_layers.active_index == 0,
                  f"Misplaced weave on {obj.name}")
            _, skin = self.binding(obj.name)
            prim = skin.GetPrim()
            charts[obj.name] = self.chart(prim, mesh, "UVMap", scene.frame_start)
            light = self.chart(prim, mesh, layer, scene.frame_start, primvar=layer)
            corners = np.empty(len(mesh.loops), np.int32)
            mesh.loops.foreach_get("vertex_index", corners)
            cloth_light.check_seams(light, corners, len(mesh.vertices), obj.name)
        print(f"Matched both weave and crease charts on {len(cloth)} hemp meshes")
        return charts

    def worn_clothes(self, scene):
        """The seam, binding and repairs must follow the same arm after USD skinning."""
        from wanqing_hemp import REPEAT

        from .shelter_sleeve import COLUMNS

        charts = self.hemp_charts(scene)
        parts = ["Supper lap", "Kneeling folds", "Flight overskirt", "Flight shoe_L", "Flight shoe_R",
                 "Flight stocking_L", "Flight stocking_R"]
        for label in ("Storm", "Bed"):
            name = label + " knee"
            parts.extend((name, label + " gathered skirt", label + " patched hem"))
            _, skin = self.binding(name)
            prim = skin.GetPrim()
            material, = prim.GetRelationship("material:binding").GetTargets()
            check(material.name == Tf.MakeValidIdentifier(ravel.KNEE), f"Wrong finish on {name}")
            self.chart(prim, scene.objects[name].data, "UVMap", scene.frame_start)
        for label in cloth_light.POSES:
            for side in "LR":
                parts.append(f"{label} mended sleeve {side}")
                for section in ("hanging sleeve", "turned cuff"):
                    name = f"{label} {section} {side}"
                    parts.append(name)
                    obj = scene.objects[name]
                    uv = charts[name].reshape(-1, COLUMNS, 4, 2)
                    width = uv[:, :, 1, 0] - uv[:, :, 0, 0]
                    step = uv[:, :, 3, 1] - uv[:, :, 0, 1]
                    check(width.min() > 0 and step.min() > 0, f"Folded texture chart on {name}")
                    # Measure the bind mesh, before posing redistributes the tension.
                    rings = positions(obj).reshape(-1, COLUMNS, 3)
                    span = np.median(np.linalg.norm(np.diff(rings, axis=0), axis=2), axis=1)
                    check(np.allclose(step * REPEAT, span[:, None], atol=1.e-6, rtol=0), f"Stretched yarn on {name}")
        frames = range(scene.frame_start, scene.frame_end + 1, 4)
        error = self.motion(scene, parts, frames)
        print(f"Matched {len(parts)} clothing meshes in {len(frames)} USD poses, max error {error * 1.e6:.2f} µm")

    def chart(self, prim, mesh, layer, frame, *, primvar="st"):
        """Compare actual USD face corners, including indexing authored at the start time."""
        point_ids = np.empty(len(mesh.loops), np.int32)
        mesh.loops.foreach_get("vertex_index", point_ids)
        exported = UsdGeom.Mesh(prim).GetFaceVertexIndicesAttr().Get(Usd.TimeCode(frame))
        check(np.array_equal(point_ids, exported), f"Changed vertex order in {mesh.name}")
        source = np.empty((len(mesh.loops), 2), np.float32)
        mesh.uv_layers[layer].uv.foreach_get("vector", source.ravel())
        uv = UsdGeom.PrimvarsAPI(prim).GetPrimvar(primvar)
        check(uv and uv.HasValue(), f"Missing {primvar} on {mesh.name}")
        texels = np.asarray(uv.ComputeFlattened(Usd.TimeCode(frame)))
        check(uv.GetInterpolation() == UsdGeom.Tokens.faceVarying and np.array_equal(texels, source),
              f"Changed {primvar} UVs on {mesh.name}")
        return texels

    def medallion(self, scene):
        """Only the front face and rim carry the chased metal, on both sides of export."""
        obj = scene.objects["Pendant"]
        mesh = obj.data
        frame = scene.frame_start
        _, skin = self.binding(obj.name)
        prim = skin.GetPrim()
        check([item.name for item in mesh.materials] == ["Burnished silver", silver.MATERIAL], "Unexpected silver slots")
        check_sections(prim, mesh, frame)
        uv = self.chart(prim, mesh, "UVMap", frame)
        mesh.calc_loop_triangles()
        chased = [triangle.loops[:] for triangle in mesh.loop_triangles if triangle.material_index == 1]
        check_medallion(uv[np.asarray(chased, dtype=np.int32)])
        print(f"Matched {len(chased)} chased triangles, both silver surfaces and their chart")

    def instrument(self, scene):
        """The pipe and trim move as one. Preserve their exact local surfaces, UVs and bore lining."""
        from wanqing_bamboo import turned

        pipe, bands, windings = turned(scene.objects["FlutePerformance"])
        frame = scene.frame_start
        for obj in (pipe, *bands, *windings):
            label = Tf.MakeValidIdentifier(obj.name)
            prim, = self.meshes[label]
            geometry = UsdGeom.Mesh(prim)
            points = geometry.GetPointsAttr()
            check(not points.ValueMightBeTimeVarying() and np.array_equal(points.Get(frame), positions(obj)),
                  f"Changed rigid surface of {label}")
            counts = np.asarray(geometry.GetFaceVertexCountsAttr().Get(frame))
            check(len(counts) == len(obj.data.polygons) and np.all(counts == 4), f"Broken quad strip on {label}")
            self.chart(prim, obj.data, "Grain", frame)
            if obj is pipe:
                check_sections(prim, obj.data, frame)
            else:
                bound, = prim.GetRelationship("material:binding").GetTargets()
                check(bound.name == Tf.MakeValidIdentifier(obj.data.materials[0].name), f"Missing outer finish on {label}")
        print(f"Matched {len(pipe.data.polygons):,} bamboo quads, both material regions and {len(bands) + len(windings)} trim meshes")

    def oral_surfaces(self, scene, package):
        """The cheek-side teeth must receive less light than the visible front edges."""
        from .actor_layers import material_folder

        lip = scene.objects["Qingran complexion"]
        origin = positions(lip, shape="Basis")[list(lip["lip_contour"])].mean(axis=0)
        for name, surface in (("Teeth", "Enamel"), ("GumsTongue", "Gums and tongue")):
            node = scene.objects[name]
            points, query = self.binding(name)
            prim = query.GetPrim()
            bound, = prim.GetRelationship("material:binding").GetTargets()
            check(bound.name == surface.replace(" ", "_") and node.active_material.name == surface,
                  f"Inactive oral surface on {name}")
            uv = self.chart(prim, node.data, "UVMap", scene.frame_start)
            check(uv.min() > 0. and uv.max() < 1., f"Wrong UV tile on {name}")
            vertices = np.asarray(points.Get())
            indices = np.asarray(UsdGeom.Mesh(prim).GetFaceVertexIndicesAttr().Get())
            original = np.empty(len(node.data.loops), np.int32)
            node.data.loops.foreach_get("vertex_index", original)
            check(np.array_equal(vertices, positions(node, shape="Basis")) and np.array_equal(indices, original),
                  f"Oral bind geometry changed in USD on {name}")
            corners = vertices[indices] - origin
            with material_folder(package) as maps:
                for channel in ("Albedo", "Roughness"):
                    key = surface.replace(" ", "") + channel + ".png"
                    image = bpy.data.images[key]
                    check(tuple(image.size) == (512, 512) and image.packed_file.data == (maps / key).read_bytes(),
                          f"Missing or changed {key}")
                    pixels = np.empty((512, 512, 4), np.float32)
                    image.pixels.foreach_get(pixels.ravel())
                    x, y = (uv * 512).astype(np.int32).T
                    red = pixels[y, x, 0]
                    check(np.isfinite(red).all() and np.ptp(red) > .13, f"Flat or invalid {key}")
                    if name == "Teeth":
                        check_enamel(corners, red, channel)
            print(f"Matched {name} pigment, roughness and {len(uv):,} UV corners")

    def brocade(self, scene):
        """Read both halves of the sleeve atlas back from the skinned USD face sets."""
        for half, side in enumerate("RL"):
            name = "Falling outer sleeve " + side
            original = scene.objects[name].data
            _, skin = self.binding(name)
            prim = skin.GetPrim()
            sleeve = UsdGeom.Mesh(prim)
            check(np.all(np.asarray(sleeve.GetFaceVertexCountsAttr().Get()) == 4), f"Changed sleeve cut on {side}")
            fabric = prim.GetChild("Silk_brocade")
            check(fabric and fabric.IsA(UsdGeom.Subset), f"Missing brocade on {side}")
            bound, = fabric.GetRelationship("material:binding").GetTargets()
            check(bound.name == "Silk_brocade", f"Broken brocade binding on {side}")
            faces = np.asarray(UsdGeom.Subset(fabric).GetIndicesAttr().Get())
            materials = np.empty(len(original.polygons), np.int32)
            original.polygons.foreach_get("material_index", materials)
            # Sixty columns of brocade and four of bound edging per course.
            # Verify the actual face assignment on both sides of the fold.
            courses = np.arange(55 * 64).reshape(55, 64)
            trim = courses[:, 46:50].ravel()
            expected = np.setdiff1d(courses, trim)
            check(original.materials[0].name == "Silk brocade" and np.array_equal(np.sort(faces), expected) and
                  np.array_equal(expected, np.flatnonzero(materials == 0)), f"Wrong brocade faces on {side}")
            edging = prim.GetChild("Silk_Reed")
            check(edging and edging.IsA(UsdGeom.Subset), f"Missing sleeve edging on {side}")
            reed = np.asarray(UsdGeom.Subset(edging).GetIndicesAttr().Get())
            check(len(reed) == 796 and np.all(np.isin(trim, reed)) and
                  np.array_equal(np.sort(reed), np.flatnonzero(materials == 1)), f"Wrong woven edge on {side}")
            texels = self.chart(prim, original, "Sleeve", scene.frame_start)
            panels = texels.reshape(-1, 4, 2)[:courses.size]
            flat = panels[faces].reshape(-1, 2)
            tape = panels[trim].reshape(-1, 2)
            check(np.ptp(tape[:, 0]) > 3. and np.allclose([tape[:, 1].min(), tape[:, 1].max()], [.744, .986]),
                  f"Stretched or misplaced double wave on {side}")
            edges = np.roll(panels, -1, axis=1) - panels
            cross = edges[..., 0] * np.roll(edges[..., 1], -1, 1) - edges[..., 1] * np.roll(edges[..., 0], -1, 1)
            check(np.all(cross * (-1 if side == "R" else 1) > 0), f"Inverted or pinched sleeve UVs on {side}")
            check(np.ptp(flat, axis=0).min() > .47 and .01 < flat[:, 0].min() and flat[:, 0].max() < .99 and
                  half * .5 + .01 < flat[:, 1].min() and flat[:, 1].max() < half * .5 + .49,
                  f"Missing gutter between the two sleeves on {side}")
            print(f"Matched {len(faces)} brocade quads and the UVs of {len(texels)} corners on {side}")

    def corner_field(self, name):
        """Decode the packed corner normals and the exact joints the player interpolates."""
        points, skin = self.binding(name)
        mesh = UsdGeom.Mesh(skin.GetPrim())
        count = len(points.Get())
        check(skin.GetJointMapper() is None and np.allclose(skin.GetGeomBindTransform(), np.eye(4)),
              f"Unexpected binding frame on {name}")
        check(mesh.GetNormalsInterpolation() == UsdGeom.Tokens.faceVarying, f"Missing corner normals on {name}")
        vertices = np.asarray(mesh.GetFaceVertexIndicesAttr().Get())
        normals = np.asarray(mesh.GetNormalsAttr().Get())
        check(normals.shape == (len(vertices), 3) and np.array_equal(np.unique(vertices), np.arange(count)),
              f"Missing normal at a vertex of {name}")
        indices, weights = skin.ComputeVaryingJointInfluences(count)
        joint = np.asarray(indices).reshape(count, -1)
        weight = np.asarray(weights).reshape(count, -1)
        check(joint.shape == weight.shape and 1 <= weight.shape[1] <= 4 and (weight >= 0).all()
              and np.allclose(weight.sum(axis=1), 1., atol=2.e-6), f"Invalid skin weights on {name}")
        return mesh, vertices, normals, joint, weight

    def normal_field(self, name):
        _, vertices, normals, joint, weight = self.corner_field(name)
        count = len(joint)
        shared = np.empty((count, 3), np.float32)
        shared[vertices] = normals
        check(np.array_equal(normals, shared[vertices]) and np.allclose(np.linalg.norm(shared, axis=1), 1., atol=2.e-6),
              f"Broken smooth shading across a seam on {name}")
        return shared, joint, weight

    def groom(self, scene, lengths, frames):
        """Check the animated hair on both sides of the USD boundary, including folded-back ends."""
        from wanqing_mesh import components

        from . import forelocks, fringe, hair_frames, knot
        from .feather import check_folds

        names = ("HairCards_LOD0_crown", "Silhouette Crown", "Combed crown", "Swept forelocks",
                 "Temple sweep", "Temple wisps", "Loose bangs", "Falling sidelocks", *lengths)
        if knot.NAME in scene.objects:
            names += (knot.NAME,)
        error = self.motion(scene, names, frames)
        # A regular subsample can repeatedly hit the same phase of the six gusts.
        # Inspect every integer sample of the free lengths, including the closing pose.
        sequence = range(scene.frame_start, scene.frame_end + 1)
        samples = {frame: self.pose(frame) for frame in sequence}
        for name in names:
            mesh, indices, normals, joint, weight = self.corner_field(name)
            original = scene.objects[name].data
            bounds = components(original)
            if name == "Loose bangs":
                # The short and long ribbons use independent guides in one mesh.
                centre = len(forelocks.BROW_COMB) * fringe.GUARDS_PER_LOCK
                sides = sum(len(arcs) for _, arcs in forelocks.CHEEKS) * forelocks.HAIRS_PER_ARC
                rows = [len(hair_frames.fringe_samples(fringe.ROWS))] * centre + [fringe.ROWS] * sides
                check(np.array_equal(np.diff(bounds), 2 * np.asarray(rows)), "Joined or incomplete fringe guards")
            if name in ("HairCards_LOD0_back", "HairCards_LOD0_flyaways"):
                check_tip_weights(bounds, joint, weight, name)
            loops = np.empty(len(original.loops), np.int32)
            original.loops.foreach_get("vertex_index", loops)
            counts = np.asarray(mesh.GetFaceVertexCountsAttr().Get())
            check(np.array_equal(indices, loops) and np.array_equal(counts, [len(p.vertices) for p in original.polygons]),
                  f"USD changes the face order on {name}")
            corners = hair_triangles(counts)
            triangles = indices[corners]
            if name == "Falling sidelocks":
                check([m.name for m in original.materials] == ["Satin forelocks", "Tapered sidelocks"], "Missing roots or tips")
                check_sections(mesh.GetPrim(), original, scene.frame_start)
            if scene.objects[name].active_material.name in ("Satin forelocks", "Tapered sidelocks"):
                uv = self.chart(mesh.GetPrim(), original, original.uv_layers.active.name, scene.frame_start)
                check_forelocks(uv[corners])
            elif name == knot.NAME:
                uv = self.chart(mesh.GetPrim(), original, original.uv_layers.active.name, scene.frame_start)
                check_coil(uv[corners])
            elif name.endswith(" Damp wisps"):
                from .damp_hair import ROWS, STRANDS

                # The second coordinate encodes coverage across each padded
                # ribbon. Both upright and lying poses retain a thin root.
                uv = self.chart(mesh.GetPrim(), original, original.uv_layers.active.name, scene.frame_start)
                width = uv.reshape(STRANDS, ROWS - 1, 4, 2)[:, :, :, 1]
                check(width[:, 0, :2].max() < .02 and np.all(width.max(axis=(1, 2)) > .026)
                      and width[:, -1, 2:].max() < .04, f"Lost wet strand taper on {name}")
            check_hair_faces(np.asarray(mesh.GetPointsAttr().Get())[triangles], normals[corners], name)
            points, skin = self.binding(name)
            for frame in sequence if name in lengths else frames:
                time, pose, _ = samples[frame]
                live = points.Get(time)
                check(skin.ComputeSkinnedPoints(pose, live, time), f"Cannot pose {name} at {frame}")
                positions_now = np.asarray(live)
                rotations = np.asarray(pose)[:, :3, :3]
                check(joint.min() >= 0 and joint.max() < len(rotations), f"Unknown joint on {name}")
                blend = np.einsum("nk,nkij->nij", weight, rotations[joint])
                field = np.einsum("ni,nij->nj", normals, blend[indices])
                label = f"{name} at {frame}"
                check_hair_faces(positions_now[triangles], field[corners], label)
                if frame in frames:
                    check_folds(positions_now, triangles, bounds, label)
        print(f"Matched {len(names)} hair layers in {len(frames)} USD poses, max error {error * 1.e6:.2f} µm, "
              f"checked normals on {len(lengths)} moving layers through {len(samples)} frames")

    def shading(self, scene, frames):
        """Check against fresh geometric normals in Blender. A position match alone misses dark zigzags."""
        from .geometry import unit
        from .skin_shading import FITTED

        fields = {name: self.normal_field(name) for name in FITTED}
        check(len(frames) > 0, "Missing normal samples")
        peak = -1.
        location = ""
        worst_p99 = 0.
        original = scene.frame_current
        try:
            for frame in frames:
                scene.frame_set(frame)
                graph = bpy.context.evaluated_depsgraph_get()
                _, transforms, _ = self.pose(frame)
                rotations = np.asarray(transforms)[:, :3, :3]
                for name, (normals, joint, weight) in fields.items():
                    check(joint.min() >= 0 and joint.max() < len(rotations), f"Unknown joint on {name}")
                    mesh = scene.objects[name].evaluated_get(graph).data
                    expected = np.empty((len(mesh.vertices), 3), np.float32)
                    mesh.vertices.foreach_get("normal", expected.ravel())
                    actual = unit(np.einsum("ni,nk,nkij->nj", normals, weight, rotations[joint]))
                    angle = np.rad2deg(np.arccos(np.clip(np.sum(actual * expected, axis=1), -1., 1.)))
                    index = int(angle.argmax())
                    maximum = float(angle[index])
                    p99 = float(np.percentile(angle, 99))
                    # Cap individual errors as well as the percentile. A crease between
                    # two fingers affects very few points on a subdivided hand.
                    check(maximum < 15. and p99 < 10.,
                          f"Shading twists on {name} at frame {frame}, vertex {index}: max {maximum:.3f}, p99 {p99:.3f} degrees")
                    if maximum > peak:
                        peak = maximum
                        location = f"{name}, frame {frame}, vertex {index}"
                    worst_p99 = max(worst_p99, p99)
        finally:
            scene.frame_set(original)
        print(f"Verified USD normals on {len(fields)} surfaces in {len(frames)} poses, maximum deviation {peak:.2f} degrees "
              f"({location}), highest per-surface p99 {worst_p99:.2f} degrees")


def closeup(scene, name, subjects, width):
    """Use the actual camera and posed vertices. The object named Hairpin is the pin itself."""
    lens = scene.objects.get(name)
    check(lens and lens.type == "CAMERA", f"Missing detail camera {name}")
    graph = bpy.context.evaluated_depsgraph_get()
    r = scene.render
    projection = lens.calc_matrix_camera(graph, x=r.resolution_x, y=r.resolution_y, scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y)
    bounds = []
    for subject in subjects:
        live = scene.objects[subject].evaluated_get(graph)
        matrix = np.asarray(projection @ lens.matrix_world.inverted() @ live.matrix_world)
        clip = positions(live) @ matrix[:, :3].T + matrix[:, 3]
        check((clip[:, 3] > 0).all(), f"{subject} behind {name}")
        image = clip[:, :3] / clip[:, 3, None]
        check(np.max(np.abs(image)) < 1 and np.max(np.abs(image[:, :2])) < .96, f"{subject} cropped in {name}")
        bounds.append(image[:, 0])
    check(np.ptp(np.concatenate(bounds)) >= width * 2, f"Subject too small in {name}")
