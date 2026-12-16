"""Geometric contracts for the original desk position, not just the two raised grips."""

from functools import cache

import bpy
import numpy as np
from lib.paths import require
from wanqing.contacts import evaluated_surface
from wanqing_room import LEVEL, PANE, PANES
from wanqing_window import BOTTOM, RUNNERS, TOP


def placement(stage):
    graph = bpy.context.evaluated_depsgraph_get()

    @cache
    def world(name):
        return evaluated_surface(stage.objects[name], graph)

    def separated(left, right):
        require(not world(left).tree.overlap(world(right).tree), f"{left} intersects {right}")

    desk = [obj.name for obj in stage.objects["WritingDesk"].children if obj.name.startswith("Bookmatched plank ")]
    require(len(desk) == 5 and all(abs(world(name).points[:, 2].max() - LEVEL) < 1e-6 for name in desk),
            "Split or missing writing surface")
    for name in desk:
        for part in ("TV mains", "Braided mains", "Heart leaves"):
            separated(part, name)
    for obj in stage.objects["TV stand"].children:
        if obj.name.startswith(("Accessory drawer", "Small cabinet", "Hanging brass bail")):
            separated("Eyelet lace", obj.name)
            separated("Crocheted runner", obj.name)
    separated("Outpatient sheet", "Folded report")
    separated("SignalGlass", "Case veneer")
    separated("White foot", "Small cabinet")
    feet = ("White foot", "Felt ring", "Small cabinet", "Drip saucer", "Outpatient sheet", "Pressed strip backing", "Remote base")
    for name in feet:
        gap = min(world(name).points[:, 2]) - LEVEL
        require(-1e-6 < gap < .00003, f"Support for {name} is {gap} m above the desk")
    names = ("Printed heading", "Notification", "Patient name", "Record heading", "Unfilled signature", "Patient copy")
    rules = [o.name for o in stage.objects if o.name.startswith("Stationery rule")]
    for name in (*names, *rules):
        source = "Outpatient sheet" if name in ("Record heading", "Stationery rule") else "Folded report"
        ink = world(name)
        separated(name, source)
        for point in ink.points:
            hit = world(source).tree.find_nearest(point)
            require(hit[0] and hit[3] < .00049, f"Detached ink on {name}")
    require(abs(stage.objects["LampAim"].matrix_world.translation.z - LEVEL) < 1e-6, "Lamp misses the desktop")

    # Use the rest transform even in the review file where the device is raised.
    phone = stage.objects["Handset"]
    rest = stage.objects["PhoneRest"].matrix_world @ phone.matrix_world.inverted()
    parts = {obj.name: evaluated_surface(obj, graph, rest) for obj in phone.children if obj.type == "MESH"}
    low_points = {name: mesh.points[mesh.points[:, 2].argmin()] for name, mesh in parts.items()}
    cover = low_points["Back cover"]
    optics = min((xyz for name, xyz in low_points.items() if name.startswith("Optical ring")), key=lambda p: p[2])
    require(min(p[2] for p in low_points.values()) > LEVEL - 1e-6, "A phone part cuts into the desk")
    for x, y, z in (cover, optics):
        require(abs(z - LEVEL) < .000004, "Back and camera must both carry weight")
        hits = [world(name).tree.ray_cast((x, y, z + .01), (0, 0, -1), .011)[0] for name in desk]
        require(any(hit and abs(hit.z - z) < .00006 for hit in hits), "Point of support is over a gap")
    require(optics[0] - cover[0] > .091, "Unstable picture-side-up rest")
    print(f"Desk supports both phone contacts {1000 * (optics[0] - cover[0]):.3f} mm apart, {len(feet)} static objects grounded")

    pane_root = stage.objects["RainOnGlass"]
    beads = [node for node in pane_root.children if node.name.startswith("Runoff")]
    require(len(beads) == RUNNERS, "Missing mobile raindrops")
    for obj in [*beads, stage.objects["Condensation"], stage.objects["Beaded trails"]]:
        x, y, z = world(obj.name).points.T
        in_pane = np.logical_or.reduce([(x >= a - 1e-6) & (x <= b + 1e-6) for a, b in PANES])
        require(in_pane.all() and z.min() >= BOTTOM - .00001 and z.max() <= TOP + .00001, f"{obj.name} beyond the window")
        require(y.min() >= PANE - 1e-6 and y.max() < PANE + .004, f"Detached rain on {obj.name}")
    print(f"Both panes retain {len(beads)} moving drops. No cabinet, cable or print crossings.")
