"""Low-frequency contact and fold relief on the fitted cuts of the old blue-green robe.

The first UV layer follows the weave. A second one carries local surface
measurements. Its values follow the skinned vertex even over a fabric seam.
"""
import numpy as np

from . import occlusion, rain_folds
from .loom import smooth

LAYER = "st1"
MATERIALS = ("Washed hemp", "Faded hemp")
POSES = ("Storm", "Bed", "Await", "Taking", "Rinse")


def field(points, normals, edges, samples):
    """Occlusion and crest height at each vertex, shared across the corners of that vertex."""
    if (points.shape != normals.shape or points.ndim != 2 or points.shape[1] != 3 or not len(points)
            or not np.isfinite(points).all() or not np.allclose(np.linalg.norm(normals, axis=1), 1., atol=.0001)
            or edges.ndim != 2 or edges.shape[1] != 2 or not np.issubdtype(edges.dtype, np.integer)
            or not len(edges) or edges.min() < 0 or edges.max() >= len(points)):
        raise ValueError("Invalid cloth surface")
    if (samples.ndim != 2 or samples.shape[1] != len(points) or not len(samples)
            or not np.all((0 <= samples) & (samples <= 1))):
        raise ValueError("Invalid cloth occlusion samples")

    # Keep only the part of a cast shadow common to the moving arm and
    # the shared bodice, with a slight return from the other sampled poses.
    shade = .83 * samples.min(axis=0) + .17 * samples.mean(axis=0)
    shade = occlusion.soften(points, edges, shade)

    # Signed change of normal along each edge. A ridge faces away from
    # its neighbours, a valley faces in. Reversing an edge preserves its sign.
    a, b = edges.T
    delta = points[b] - points[a]
    length = np.linalg.norm(delta, axis=1)
    if length.min() < 1.e-6:
        raise ValueError("Collapsed cloth edge")
    bend = np.sum((delta / length[:, None]) * (normals[a] - normals[b]), axis=1)
    total = np.bincount(edges.ravel(), weights=np.repeat(bend, 2))
    curvature = total / np.bincount(edges.ravel())
    crest = .5 - .49 * np.tanh(4.5 * curvature)
    return np.column_stack((shade, crest)).astype(np.float32)


def surfaces(stage):
    return [obj for obj in stage.objects if obj.type == "MESH" and any(m.name in MATERIALS for m in obj.data.materials)]


def check_seams(uv, corners, count, name):
    """A seam can split the weave, never the light on a single skinned point."""
    if (not count or uv.shape != (len(corners), 2) or not np.all((uv >= 0.) & (uv <= 1.))
            or corners.ndim != 1 or corners.dtype.kind not in "iu" or not len(corners)
            or corners.min() < 0 or corners.max() >= count or np.bincount(corners, minlength=count).min() == 0):
        raise ValueError(f"Invalid cloth lighting on {name}")
    per_point = np.empty((count, 2), uv.dtype)
    per_point[corners] = uv
    if not np.array_equal(per_point[corners], uv):
        raise ValueError(f"Split contact shade on {name}")
    if np.any(np.ptp(per_point, axis=0) <= .1):
        raise ValueError(f"Missing contact or crease detail on {name}")


def soaked_edge(grid):
    """Absorption rises an uneven few centimetres along the warp from the wet straw."""
    if grid.ndim != 3 or grid.shape[2] != 3 or min(grid.shape[:2]) < 2 or not np.isfinite(grid).all():
        raise ValueError("Invalid cloth along the hem")
    distances = np.linalg.norm(np.diff(grid, axis=0), axis=2)
    height = np.vstack((distances[::-1].cumsum(axis=0)[::-1], np.zeros(grid.shape[1])))
    angle = np.arange(grid.shape[1]) * (2. * np.pi / grid.shape[1])
    reach = .023 + .0049 * np.sin(7. * angle + .19) + .0039 * np.cos(13. * angle)
    reach += .0027 * np.sin(22. * angle + .89)
    return smooth(reach + .011, reach - .009, height) * (.25 + .08 * np.cos(11. * angle + 1.2))


def write(obj, samples):
    from lib.paths import require

    from . import flight_rig
    from .binding import positions

    mesh = obj.data
    edges = np.empty((len(mesh.edges), 2), dtype=np.int32)
    normals = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    corners = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.edges.foreach_get("vertices", edges.ravel())
    mesh.vertices.foreach_get("normal", normals.ravel())
    mesh.loops.foreach_get("vertex_index", corners)
    points = positions(obj)
    values = field(points, normals, edges, np.stack(samples))
    if obj.name in ("Storm gathered skirt", "Bed gathered skirt"):
        grid = points[:-1].reshape(-1, rain_folds.SKIRT_COLUMNS, 3)
        wet = soaked_edge(grid)
        # The gusset over the knees is outside the damp edge.
        shade = values[:-1, 0].reshape(wet.shape)
        shade += (1. - shade) * wet
    elif obj.name in (flight_rig.SKIRT, flight_rig.KNEEL):
        # Carry the soaked lower edge out of the seated pose. The open
        # hem has no gusset. Measure uptake along the new, unfolded warp.
        wet = soaked_edge(points.reshape(-1, flight_rig.COLUMNS, 3))
        shade = values[:, 0].reshape(wet.shape)
        shade += (1. - shade) * wet
    require(len(mesh.uv_layers) == 1 and mesh.uv_layers.active.name == "UVMap", f"Lost loom coordinates on {obj.name}")
    uv = mesh.uv_layers.new(name=LAYER, do_init=False)
    require(uv.name == LAYER, f"Duplicate light chart on {obj.name}")
    uv.uv.foreach_set("vector", values[corners].ravel())
    mesh.uv_layers.active_index = 0
    mesh.update()


def bake(stage):
    """Sample each pose with just the hands, cloth and face visible in that arrangement."""
    from lib.paths import require

    cloth = surfaces(stage)
    require(cloth, "No hemp in the shelter")
    samples = {obj.name: [] for obj in cloth}
    original = stage.frame_current
    try:
        # The flight skirt unfolds only after she leaves the basin. Its
        # occlusion must not contain the impression of the folded knee.
        for name in ("Flight overskirt", "Kneeling folds"):
            samples[name].append(occlusion.sample([stage.objects[name]], blockers=[stage.objects["Tailored robe"]]))
        for pose in POSES:
            # The torso is shared. The two gestures at the table also share a lap and belt.
            prefixes = ("Tailored ", pose + " ")
            if pose in ("Await", "Taking"):
                prefixes += ("Supper ",)
            elif pose == "Rinse":
                prefixes += ("Storm gathered skirt",)
            group = [obj for obj in cloth if obj.name.startswith(prefixes)]
            names = ("Qingran complexion", "Lapel robe", "Lapel shirt", pose + " hand L", pose + " hand R")
            blockers = [stage.objects[name] for name in names]
            for frame in (stage.frame_start, (stage.frame_start + stage.frame_end) // 2):
                stage.frame_set(frame)
                shade = occlusion.sample(group, blockers=blockers)
                start = 0
                for obj in group:
                    end = start + len(obj.data.vertices)
                    samples[obj.name].append(shade[start:end])
                    start = end
                require(start == len(shade), f"Mismatched occlusion in {pose}")
    finally:
        stage.frame_set(original)

    for obj in cloth:
        require(samples[obj.name], f"Unlit garment {obj.name}")
        write(obj, samples[obj.name])
    print(f"Baked fold lighting on {len(cloth)} hemp meshes", flush=True)
