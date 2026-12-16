"""Reopen the supper setting in world metres. The rig and bowl lift checks are in wanqing.dining."""

import bpy
import numpy as np
from lib.paths import require
from mathutils.bvhtree import BVHTree
from wanqing.contacts import evaluated_surface, skin
from wanqing_chopsticks import LENGTH
from wanqing_kernels import COUNT
from wanqing_layout import TABLE_LEVEL
from wanqing_mesh import components
from wanqing_mesh_check import children, closed


def sticks(stage, graph, planks):
    cradle = evaluated_surface(stage.objects["Chopstick rest"], graph)
    gap = min(board.gap(cradle.points) for board in planks)
    require(gap < .00001, "Chopstick rest does not touch the wood")
    table = children(stage.objects["MealChopsticks"], "Chopstick", 2)
    washed = children(stage.objects["WashBasin"], "Rinsed chopstick", 2)
    for obj in (*table, *washed):
        stick = evaluated_surface(obj, graph)
        a, mid, b = stick.points.reshape(3, 16, 3).mean(axis=1)
        require(abs(np.linalg.norm(a - b) - LENGTH) < 1.e-6, f"Changed length of {obj.name}")
        require(np.linalg.norm(mid - (.83 * a + .17 * b)) < 1.e-6, f"Changed taper of {obj.name}")
        for ring in children(obj, "Gilt ferrule" if obj in table else "Rinsed ferrule", 2):
            require(stick.tree.overlap(evaluated_surface(ring, graph).tree), f"Loose band on {obj.name}")
        if obj in table:
            require(not any(stick.tree.overlap(p.tree) for p in (cradle, *planks)), "Resting sticks cut through the setting")
            wood = min(board.gap(stick.points) for board in planks)
            porcelain = stick.gap(cradle.points)
            require(0 < wood < .00018 and 0 < porcelain < .00018, f"Unsupported {obj.name}: {wood}, {porcelain}")
            print(f"{obj.name} to board {wood * 1000:.3f} mm, to cradle {porcelain * 1000:.3f} mm")


def chart(obj, finish):
    data = obj.data
    require(len(data.materials) == 1 and data.materials[0].name == finish, f"Wrong material on {obj.name}")
    layer = data.uv_layers.active
    require(layer is not None, f"Missing UVs on {obj.name}")
    uv = np.empty((len(data.loops), 2), dtype=np.float32)
    layer.uv.foreach_get("vector", uv.ravel())
    require(np.isfinite(uv).all() and 0 <= uv.min() and uv.max() <= 1., f"UV outside chart on {obj.name}")
    data.calc_loop_triangles()
    indices = np.empty((len(data.loop_triangles), 3), dtype=np.int32)
    data.loop_triangles.foreach_get("loops", indices.ravel())
    a, b, c = uv[indices].transpose(1, 0, 2)
    ab, ac = b - a, c - a
    area = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
    require(len(area) and np.all(abs(area) > 1.e-13), f"Collapsed UV triangle on {obj.name}")


def rice(bowl, graph):
    grains, = children(bowl, "Steamed grains", 1)
    bed, = children(bowl, "Rice mound", 1)
    for obj in (grains, bed):
        closed(obj)
        skin(obj, graph)
        chart(obj, "Pearl rice")
    boundaries = components(grains.data)
    require(len(boundaries) == COUNT + 1, "Lost or joined rice grains")
    top = evaluated_surface(grains, graph)
    floor = evaluated_surface(bed, graph)
    triangles = grains.evaluated_get(graph).data.loop_triangles
    contacts = top.tree.overlap(floor.tree)
    touching = np.array([triangles[i].vertices[0] for i, _ in contacts])
    reached = np.searchsorted(boundaries, touching, side="right") - 1
    require(np.array_equal(np.unique(reached), np.arange(COUNT)), "A rice grain left the supporting layer")
    # An embedded grain must also have an exposed crown.
    peaks = [p[np.argmax(p[:, 2])] for p in np.split(top.points, boundaries[1:-1])]
    heights = []
    for peak in peaks:
        under = floor.tree.ray_cast((peak[0], peak[1], TABLE_LEVEL + .19), (0., 0., -1.))[0]
        require(under is not None, "Grain outside the mound")
        heights.append(peak[2] - under.z)
    require(min(heights) > .00018 and max(heights) < .004, "Buried or implausibly tall rice grain")
    print(f"{COUNT} supported grains, exposed height {min(heights) * 1000:.3f}–{max(heights) * 1000:.3f} mm")


def fins(plate, body, graph):
    surfaces = []
    for name in ("Forked tail", "Dorsal fin", "Pelvic fin", "Pectoral fin"):
        part, = children(plate, name, 1)
        closed(part)
        skin(part, graph)
        chart(part, "Fin")
        surface = evaluated_surface(part, graph)
        require(surface.tree.overlap(body.tree), f"Detached {name}")
        require(not any(surface.tree.overlap(other) for other in surfaces), f"Fins cross at {name}")
        surfaces.append(surface.tree)
    return surfaces


def trimmings(plate, fish, graph):
    """Independently lower each strip a fraction of a millimetre on the actual triangles."""
    require(fish.parent == plate, "Bream left its platter")
    closed(fish)
    skin(fish, graph)
    chart(fish, "Fish skin")
    body = evaluated_surface(fish, graph)
    membranes = fins(plate, body, graph)
    support = [body.tree]
    highest = 0.
    for strip in children(plate, "Slivered aromatics", 31):
        closed(strip)
        skin(strip, graph)
        chart(strip, "Aromatics")
        piece = evaluated_surface(strip, graph)
        require(not any(piece.tree.overlap(other) for other in membranes), f"{strip.name} cuts through a fin")
        require(not any(piece.tree.overlap(other) for other in support), f"{strip.name} cuts into a lower slice")
        below = piece.points - (0, 0, .000155)
        lowered = BVHTree.FromPolygons(below.tolist(), [t.vertices[:] for t in strip.evaluated_get(graph).data.loop_triangles],
                                       all_triangles=True)
        require(any(lowered.overlap(other) for other in support), f"Floating slice: {strip.name}")
        for x, y, z in piece.points:
            hit = body.tree.ray_cast((x, y, TABLE_LEVEL + .27), (0., 0., -1.))[0]
            require(hit is not None, "Slice beyond the flank")
            highest = max(highest, z - hit.z)
        support.append(piece.tree)
    require(highest < .02, f"Too much height above the bream: {highest}")
    print(f"All 31 slivers supported, top {highest * 1000:.2f} mm above the fish")


def lacquer(plate, graph):
    breast, = children(plate, "Caramelised roast", 1)
    skin_mesh = evaluated_surface(breast, graph)
    for lane in range(2):
        track, = children(plate, f"GlazeTrack{lane}", 1)
        points = {obj.name: obj.matrix_world.translation for obj in children(track, f"Amber{lane}_", 17)}
        marks = np.array([points[f"Amber{lane}_{i}"] for i in range(17)])
        drop, = children(track, f"GlazeDrop{lane}", 1)
        require(np.linalg.norm(np.asarray(drop.matrix_world.translation) - marks[11]) < 1.e-6, f"Detached oil bead {lane}")
        require(np.max(np.diff(marks[:, 2])) < 0 and np.ptp(marks[:, 2]) > .016, f"Oil must flow downhill on track {lane}")
        positions = np.linspace(marks[:-1], marks[1:], 9).reshape(-1, 3)
        gap = max(skin_mesh.tree.find_nearest(p)[3] for p in positions)
        require(gap < .00025, f"Run {lane} detached from the roast by {gap} m")
        print(f"Oil track {lane}, drop {np.ptp(marks[:, 2]) * 1000:.2f} mm, deviation {gap * 1000:.3f} mm")


def verify(stage):
    graph = bpy.context.evaluated_depsgraph_get()
    dinner = stage.objects["HotMeal"]
    planks = [evaluated_surface(o, graph) for o in children(dinner.parent, "Plank", 5)]
    sticks(stage, graph, planks)
    napkin, = children(dinner, "Square napkin", 1)
    closed(napkin)
    skin(napkin, graph)
    cloth = evaluated_surface(napkin, graph)
    require(not any(cloth.tree.overlap(p.tree) for p in planks), "Napkin crosses table")
    require(0 < min(p.gap(cloth.points) for p in planks) < .0002, "Suspended napkin")
    for name in ("Rice bowl", "Small bowl", "Duck plate", "Chicken plate", "Fish platter", "Rinsed bowl", "Washed platter"):
        dish = stage.objects[name]
        vessel, = children(dish, "Wheel thrown bowl", 1)
        closed(vessel)
        skin(vessel, graph)
        wall = evaluated_surface(vessel, graph)
        for band in children(dish, "Cobalt slip", 3):
            closed(band)
            require(wall.tree.overlap(evaluated_surface(band, graph).tree), f"Detached slip on {name}")
        if dish.parent == dinner:
            require(abs(wall.points[:, 2].min() - TABLE_LEVEL) < 1.e-6, f"{name} off the table")
            for part in dish.children_recursive:
                if part.type == "MESH" and part != vessel and not part.name.startswith("Cobalt slip"):
                    require(not evaluated_surface(part, graph).tree.overlap(wall.tree), f"{part.name} penetrates {name}")
    rice(stage.objects["Rice bowl"], graph)
    trimmings(stage.objects["Fish platter"], stage.objects["Bream"], graph)
    lacquer(stage.objects["Duck plate"], graph)
    print("Seven closed vessels, three inlays each and a single twice-folded napkin")
