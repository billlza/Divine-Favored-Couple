"""Shared coordinates for the two seated poses and the game camera marks. Blender uses Z up, metres."""

import bpy

FIGURE = "LiQingran full body"
SEAT = .79
INCLINE = .173
# The folded actor is lying on her right side between shots, under a high plank bed.
# The pivot is between the knees and the shoulders. Kept in actor space for clearance tests.
BED_PIVOT = (0, 0, 1.203)
BED_ROTATION = (0, -1.74, -.057)
BED_HIDE = (.574, 1.133, .276)
BED_CLEARANCE = .638
SITTING_DROP = .268
FLOOR = .019
ACTOR_MARK = (.04, .24, .021 - SITTING_DROP)
TABLE_LEVEL = .914 - SITTING_DROP
STOOL_LEVEL = .428

# Opposite corners of the usable lens volume, in the same Z-up metres as Eye and Aim.
# These constrain the camera, never the subject or the focal point.
TRAVEL = {
    "Desk": ((-1.72, -2.36, 1.105), (1.73, -.52, 2.66)),
    "Held": ((.058, -.672, 1.265), (.322, -.474, 1.505)),
    "Portrait": ((.006, -.827, 1.284), (.374, -.566, 1.57)),
    "Paper": ((-.687, -.55, .947), (.27, .123, 1.54)),
    "Leak": ((-1.64, -1.99, .218), (1.82, .365, 2.248)),
    # Between the stool and the right leg. Stay below the bedstead and above the planks.
    "Renewal": ((.384, -.426, .142), (.628, .298, .374)),
    # Leave room above the dishes and below the rafters.
    "Meal": ((-1.57, -2.13, .862), (1.75, -.46, 2.235)),
    "Reply": ((-1.54, -1.91, .862), (1.74, -.26, 2.235)),
    "Fingers": ((-.978, -1.52, .86), (1.18, -.338, 1.87)),
    "Shelter": ((.184, -2.13, .731), (1.51, -1.153, 1.626)),
    "Rinse": ((2.579, -2.32, .595), (4.05, -.687, 1.92)),
    # Stay out of the door jamb and behind the first rank of wolves.
    "Wolves": ((2.49, -3.02, .668), (5.82, -1.27, 2.67)),
    "Flute": ((-3.54, -3.68, .532), (2.74, -.263, 3.16)),
    "Door": ((-.12, -.706, .142), (.55, .038, .84)),
    "Charm": ((-.034, -.117, .091), (.244, .119, .404)),
}


def camera_travel(stage):
    """Export two editable markers alongside each camera, including the inherited river shot."""
    from workshop import empty

    for camera in list(stage.objects):
        if camera.type != "CAMERA":
            continue
        name = camera.name
        low, high = TRAVEL[name]
        eye = stage.objects[name + "Eye"].location
        aim = stage.objects[name + "Aim"].location
        if not all(a < x < b for a, x, b in zip(low, eye, high, strict=True)):
            raise ValueError(f"{name} starts outside its camera volume")
        if all(a <= x <= b for a, x, b in zip(low, aim, high, strict=True)):
            raise ValueError(f"{name} can cross its focal point")
        for suffix, point in (("TravelMin", low), ("TravelMax", high)):
            guide = empty(name + suffix, point)
            guide.empty_display_type = "CUBE"
            guide.empty_display_size = .018


def organize(name, objects, *, parent=None, visible=True):
    """Move a complete set into one toggleable collection, after exporting all its states to USD."""
    items = list(objects)
    if not items:
        raise ValueError(f"No objects in {name}")
    group = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(group)
    for obj in items:
        previous = list(obj.users_collection)
        group.objects.link(obj)
        for collection in previous:
            collection.objects.unlink(obj)
    group.hide_viewport = group.hide_render = not visible
    return group


def on_set(library, *, name="Qingran at the table", location=ACTOR_MARK):
    """Instance the review figure for the authored camera. The game supplies this transform independently."""
    with bpy.data.libraries.load(str(library), link=True) as (source, linked):
        if FIGURE not in source.collections:
            raise ValueError(f"Missing character collection in {library}")
        linked.collections = [FIGURE]
    figure = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(figure)
    figure.instance_type = "COLLECTION"
    figure.instance_collection, = linked.collections
    figure.location = location
    figure.instance_collection.library.filepath = "//" + library.name
