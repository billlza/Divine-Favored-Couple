"""Cameras, gentle fill and the edges to show in the eight Blender studies."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import bpy
from build_wanqing import ROOT, WORKSHOP
from lib import scene
from lib.paths import require
from mathutils import Matrix, Vector


@dataclass(frozen=True)
class Trace:
    obj: bpy.types.Object
    half_width_um: int
    indigo: bool = False


@dataclass(frozen=True)
class View:
    model: Path
    pixels: tuple[int, int]
    arrange: Callable[[bpy.types.Scene], list[Trace]]
    threshold: float = .02


def lens(stage, eye, target, focal_mm):
    camera = scene.camera("Study", eye, target, stage.collection, lens=focal_mm)
    camera.data.sensor_fit = "HORIZONTAL"
    camera.data.sensor_width = 36
    stage.camera = camera


def closeup(stage, eye, target, span):
    """Frame a horizontal span in metres at the distance of the feature."""
    lens(stage, eye, target, 36 * (Vector(eye) - Vector(target)).length / span)
    stage.camera.data.clip_end = 8


def portrait(stage):
    closeup(stage, (-.329, -.915, 1.592), (.002, -.057, 1.513), .278)
    return [Trace(stage.objects["Qingran complexion"], 96)]


def groom(stage):
    stage.camera = stage.objects["Temple detail"]
    stage.camera.data.lens = 80.5
    stage.camera.data.shift_y = .038
    return [Trace(stage.objects["HairCards_LOD0_crown"], 53, indigo=True),
            Trace(stage.objects["Swept forelocks"], 54),
            Trace(stage.objects["Falling sidelocks"], 68, indigo=True),
            Trace(stage.objects["Temple sweep"], 58)]


def salute(stage):
    closeup(stage, (.172, -1.21, 1.413), (-.018, -.297, 1.195), .455)
    hands = [Trace(stage.objects[f"Await hand {side}"], 106) for side in "LR"]
    sleeves = [Trace(stage.objects[f"Await {piece} {side}"], 129, indigo=True)
               for piece in ("hanging sleeve", "turned cuff") for side in "LR"]
    return hands + sleeves


def costume(stage):
    closeup(stage, (-1.05, -3.844, 1.244), (0., 0., .859), 1.151)
    dress = [Trace(stage.objects["Tailored robe"], 278, indigo=True),
             Trace(stage.objects["Lapel robe"], 234),
             Trace(stage.objects["Tailored sheer"], 290, indigo=True),
             Trace(stage.objects["Tailored band"], 155)]
    edges = [Trace(stage.objects[f"{piece}_{side}"], 340, indigo=True)
             for side in "LR" for piece in ("Tailored sleeve", "Rolled edge sleeve", "Tailored shoe")]
    return dress + edges


def bamboo(stage):
    flute = stage.objects["FlutePerformance"]
    for obj in stage.objects:
        if obj.type == "MESH" and obj.parent != flute:
            obj.hide_render = True
    basis = flute.matrix_world
    target = basis @ Vector((0, 0, .281))
    eye = basis @ Vector((.157, -.076, .525))
    closeup(stage, eye, target, .073)
    # Roll in the plane of the instrument so that three open holes cross the frame.
    back = (eye - target).normalized()
    axis = basis.to_3x3() @ Vector((0, 0, 1))
    right = (axis - back * axis.dot(back)).normalized()
    frame = Matrix((right, back.cross(right), back)).transposed()
    stage.camera.rotation_euler = (frame @ Matrix.Rotation(.227, 3, "Z")).to_euler()
    tube = stage.objects["Hollow bamboo tube"]
    require(tube.parent == flute and len(flute.children) == 17, "Expected the tube, four ferrules and twelve bindings")
    return [Trace(obj, 20 if obj == tube else 19, indigo=obj == tube) for obj in flute.children]


def shelter(stage, *, damaged):
    for name, hide in (("Rain and broken walls", not damaged), ("Room after repairs", damaged)):
        group = bpy.data.collections[name]
        group.hide_render = group.hide_viewport = hide
    stage.objects["Qingran at the table"].hide_render = damaged
    # The pack only arrives during the later washing-up scene.
    for number in range(5):
        for obj in stage.objects[f"Wolf{number}"].children_recursive:
            obj.hide_render = True
    stage.view_settings.exposure = -.84


def wall(stage):
    shelter(stage, damaged=True)
    target = (1.469, 1.59, .26)
    lens(stage, (1.061, .355, .551), target, 51)
    scene.area_light("Light inside", (1.24, .37, 1.36), target, stage.collection, 18, 1.43, (1., .878, .741))
    scene.area_light("Sky", (1.89, 2.58, 1.572), target, stage.collection, 81, 1.46, (.704, .841, 1.))
    strips = [Trace(obj, 276, indigo=True) for obj in stage.objects["Leaking"].children
              if obj.name.startswith(("Wattle upright", "Snapped lath"))]
    require(len(strips) == 22, "Expected eight uprights and fourteen snapped ends")
    return [Trace(stage.objects["Eroded daub"], 394), *strips]


def bream(stage):
    shelter(stage, damaged=False)
    target = (.082, -.559, .686)
    lens(stage, (.181, -.744, 1.165), target, 45.5)
    scene.area_light("Glaze", (.43, -.44, 1.62), target, stage.collection, 8, .84, (1., .922, .789))
    parts = []
    for obj in stage.objects["Fish platter"].children:
        if obj.type != "MESH":
            continue
        finish = obj.data.materials[0].name
        if finish in ("Fish broth", "Mineral blue", "Celadon"):
            continue
        herb = obj.name.startswith("Slivered")
        parts.append(Trace(obj, 58 if herb else 83, indigo=herb or finish == "Fin"))
    require(any(part.obj.name == "Bream" for part in parts), "Missing fish")
    require(sum(part.obj.name.startswith("Slivered") for part in parts) == 31, "Missing aromatics")
    return parts


def wicker(stage):
    house = stage.objects["Whitewashed field cottage placement"].matrix_world
    target = house @ Vector((2.495, -.253, 1.664))
    lens(stage, house @ Vector((2.056, -1.167, 2.13)), target, 85)
    scene.area_light("Sky through the branches", house @ Vector((.935, -1.547, 2.312)), target,
                     stage.collection, 112, 2.4, (1., .955, .84))
    roles = {"wattle_uprights", "wattle_strips", "sheaf"}
    parts = []
    for obj in stage.objects:
        role = obj.get("asset_role")
        if role not in roles:
            continue
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        centre = sum(corners, Vector((0., 0., 0.))) / len(corners)
        if min((p - target).length for p in [centre, *corners]) <= 1.5:
            parts.append(Trace(obj, 123 if role == "sheaf" else 170, indigo=role != "sheaf"))
    require(len(parts) == len(roles) and {p.obj["asset_role"] for p in parts} == roles, "Expected one window and its sheaf")
    return parts


MASTER = WORKSHOP / "Qingran_Wanqing.blend"
ROOM = WORKSHOP / "Wanqing.blend"
STREET = ROOT / "Docs/Art/World/Cangyun/Authoring/Candidates/pingxi-woodland-road/Cangyun_Pingxi.blend"
VIEWS = {
    "Portrait": View(MASTER, (2048, 2109), portrait),
    "Groom": View(MASTER, (1960, 2195), groom),
    "Salute": View(WORKSHOP / "Qingran_Shelter.blend", (1840, 1454), salute),
    "Costume": View(MASTER, (1600, 2720), costume),
    "Bamboo": View(WORKSHOP / "Qingran_Riverside.blend", (2640, 1447), bamboo),
    "Wall": View(ROOM, (1920, 1440), wall, .016),
    "Bream": View(ROOM, (1920, 1440), bream, .016),
    "Wicker": View(STREET, (1920, 1440), wicker, .019),
}
