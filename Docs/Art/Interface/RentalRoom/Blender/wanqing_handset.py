"""Prepare both first-person holds using the same rental set as the original desk shot."""

import bpy
import numpy as np
from lib.paths import require
from wanqing import contacts, studio
from wanqing_flat_check import placement
from wanqing_layout import camera_travel, organize
from workshop import MAT, RES

GRIPS = (("Grip", "Landscape grip", ""), ("PortraitGrip", "Portrait grip", "Upright"))
DESK = "Rain at the window"


def check_holds(stage):
    graph = bpy.context.evaluated_depsgraph_get()
    phone = stage.objects["Handset"]
    inverse = phone.matrix_world.inverted()
    body = {item.name: contacts.evaluated_surface(item, graph, inverse) for item in phone.children if item.type == "MESH"}
    require({"S26 aluminium frame", "Cover glass", "Optical ring", "Rear camera island"} <= body.keys(),
            "Missing body or lens in the handset")
    for mount, _, suffix in GRIPS:
        palms = []
        for side in ("Left", "Right"):
            name = side + "Grip" + suffix
            hand = stage.objects[name]
            require(hand.parent.parent == stage.objects[mount], f"Wrong parent for {name}")
            contacts.hand(stage, graph, name)
            palm = contacts.evaluated_surface(hand, graph, inverse)
            plates = [contacts.evaluated_surface(stage.objects[f"{name} nail {index}"], graph, inverse) for index in range(5)]
            cuff = stage.objects[name + " cuff"]
            require(cuff.parent == hand.parent and cuff.active_material.name == "Chen cuff", f"Detached sleeve at {name}")
            wool = contacts.evaluated_surface(cuff, graph, inverse)
            require(not wool.tree.overlap(palm.tree), f"Wrist through cuff at {name}")
            palms.append([palm, *plates, wool])
            for label, surface in body.items():
                require(not any(surface.tree.overlap(part.tree) for part in [palm, *plates, wool]), f"{name} intersects {label}")
            for label in ("DisplayPixels", "Back cover"):
                gap = body[label].gap(palm.points)
                require(.0001 < gap < .0004, f"{name} does not support the {label}, clearance {gap}")
                print(f"{name} to {label} {1000 * gap:.3f} mm")
        require(not any(left.tree.overlap(right.tree) for left in palms[0] for right in palms[1]),
                f"Overlapping hands in {mount}")


def broadcast():
    """Use the supplied programme for Cycles only. The game can switch it off on the same glass."""
    tree = MAT["TVGlass"].node_tree
    image = tree.nodes.new("ShaderNodeTexImage")
    image.location = (-640, -108)
    image.image = bpy.data.images.load(str(RES / "RentalRoom/rental_telecast.jpg"), check_existing=True)
    tube = tree.nodes["Principled BSDF"]
    tree.links.new(image.outputs["Color"], tube.inputs["Emission Color"])
    tube.inputs["Emission Strength"].default_value = .962


def desk_scene(stage):
    """Share the furniture and the actual phone meshes. Only their placement differs between scenes."""
    phone = stage.objects["Handset"]
    body = [child for child in phone.children if child.type == "MESH"]
    grip = bpy.data.collections["Landscape grip"]
    preview = stage.copy()
    preview.name = DESK
    # Only the raised shot owns a window at save time. Keep this second scene in the file.
    preview.use_fake_user = True
    preview.camera = stage.objects["Desk"]
    preview.camera.data.dof.use_dof = True
    preview.camera.data.dof.focus_distance = 2.36
    preview.camera.data.dof.aperture_fstop = 1.73
    preview.camera.data.dof.aperture_blades = 7
    preview.view_layers[0].layer_collection.children[grip.name].exclude = True
    for item in [*body, phone]:
        preview.collection.objects.unlink(item)
    rest = phone.copy()
    rest.name = "Resting phone"
    preview.collection.objects.link(rest)
    rest.matrix_world = stage.objects["PhoneRest"].matrix_world
    for obj in body:
        part = obj.copy()
        part.name = "Desk " + obj.name
        part.parent = rest
        preview.collection.objects.link(part)


def handheld(output):
    from actor import export_usdz
    from rental import rental_set
    from wanqing_window import transmission

    desk = rental_set()
    stage = bpy.context.scene
    stage.camera = desk
    stage.frame_set(1)
    check_holds(stage)
    placement(stage)
    camera_travel(stage)
    # Supply the same tessellation to rendering and CPU picking. A polygon
    # import can draw the television but miss it on a macOS 15 segment query.
    export_usdz("Rental", output=output, triangulate=True)
    transmission()
    broadcast()
    # Handset placement in the exported set is the honest starting position on the desk.
    # Only the review file opens with the phone lifted and a single pair of hands visible.
    stage.name = "Handheld"
    stage.world = bpy.data.worlds.new("Rain and practicals")
    stage.world.color = (.031, .048, .067)
    stage.render.engine = "CYCLES"
    stage.cycles.samples = 64
    stage.cycles.use_denoising = True
    stage.cycles.transparent_max_bounces = 64
    stage.render.resolution_x, stage.render.resolution_y = 1600, 960
    stage.render.resolution_percentage = 100
    stage.view_settings.view_transform = "AgX"
    stage.view_settings.look = "AgX - Medium High Contrast"
    stage.render.fps = 24
    stage.frame_start, stage.frame_end = 1, 250
    stage.camera = stage.objects["Held"]
    stage.objects["Handset"].matrix_world = stage.objects["PhoneRaised"].matrix_world
    contacts_root = stage.objects["DeskContacts"]
    organize("Desk contact planes", [contacts_root, *contacts_root.children_recursive], visible=False)
    for mount, title, suffix in GRIPS:
        node = stage.objects[mount]
        organize(title, [node, *node.children_recursive], visible=not suffix)
    for key, title in (("Receiver", "Receiver and veneer"), ("Remote", "Remote control"),
                       ("ReadingLamp", "Desk lamp"), ("WritingDesk", "Furniture"), ("PothosPot", "Vine"),
                       ("RainOnGlass", "Window rain"), ("EnamelMug", "Enamel and tea"), ("WetlandPark", "Wetland park"),
                       ("ClinicSlip", "Medical papers"), ("Tablets beside the clinic slip", "Foil and tablets")):
        root = stage.objects[key]
        organize(title, [root, *root.children_recursive])
    stage.frame_set(1)
    desk_scene(stage)
    studio.save(output.parent / "blender/Handheld.blend")


def reopen(stage):
    require(np.allclose(stage.objects["Handset"].matrix_world, stage.objects["PhoneRaised"].matrix_world),
            "Handset did not retain its hold")
    preview = bpy.data.scenes[DESK]
    # Background reopen evaluates only the active scene. Request world transforms for the other camera too.
    preview.view_layers[0].update()
    require(preview.camera.name == "Desk" and "Handset" not in preview.objects, "Desk review contains a raised phone")
    require(preview.view_layers[0].layer_collection.children["Landscape grip"].exclude, "Hands left at the desk")
    rest = preview.objects["Resting phone"]
    require(np.allclose(rest.matrix_world, stage.objects["PhoneRest"].matrix_world), "Desk review did not use the actual mount")
    body = [child for child in stage.objects["Handset"].children if child.type == "MESH"]
    require(len(rest.children) == len(body) and all(preview.objects["Desk " + item.name].data is item.data for item in body),
            "Desk phone does not share its meshes with the held phone")
    for mount, title, suffix in GRIPS:
        group = bpy.data.collections[title]
        require(mount in group.objects and group.hide_render == group.hide_viewport == bool(suffix),
                f"Wrong grip visibility for {mount}")
    portraits = bpy.data.collections["Portrait grip"]
    portraits.hide_viewport = False
    try:
        bpy.context.view_layer.update()
        check_holds(stage)
        placement(stage)
    finally:
        portraits.hide_viewport = True
        bpy.context.view_layer.update()
