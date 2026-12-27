"""Export the eight Blender sets for the atlas. Geometry and surface passes run separately."""

import argparse
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector
from pxr import Usd, UsdGeom


def coordinates(point):
    from atlas_mesh import BASIS

    return (BASIS @ np.array(point)).tolist()


def shot_info(scene, cam, arm, fog, stop):
    eye = cam.matrix_world.translation
    direction = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    suns = sorted(
        (o for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN"),
        key=lambda o: -o.data.energy,
    )
    direction_to_sun = (
        (suns[0].matrix_world.to_quaternion() @ Vector((0, 0, 1)))
        if suns
        else Vector((-0.5, -0.6, 0.8)).normalized()
    )
    # Local lanterns are most important on the dusk river. Limit by irradiance at the camera.
    local = sorted(
        (o for o in scene.objects if o.type == "LIGHT" and o.data.type == "POINT"),
        key=lambda o: -o.data.energy / max(1, (o.matrix_world.translation - eye).length_squared),
    )
    lamps = [
        {
            "position": coordinates(o.matrix_world.translation),
            "color": list(o.data.color),
            "power": o.data.energy,
        }
        for o in local[:5]
    ]
    return {
        "eye": coordinates(eye),
        "aim": coordinates(eye + arm * direction),
        "lens": math.degrees(cam.data.angle_x),
        "far": cam.data.clip_end,
        "fog": fog,
        "sun": coordinates(direction_to_sun),
        "sunColor": list(suns[0].data.color) if suns else [0.70, 0.76, 1],
        "sunPower": suns[0].data.energy if suns else 0.72,
        "lamps": lamps,
        "sky": stop + ".sky.png",
        "horizon": horizon_color(stop),
    }


def horizon_color(stop):
    colors = {
        "cangbo": (0.65, 0.72, 0.77),
        "north_gate": (0.73, 0.79, 0.84),
        "wanqing": (0.77, 0.79, 0.74),
        "youdu": (0.50, 0.53, 0.63),
        "yueying": (0.36, 0.43, 0.55),
    }
    return colors.get(stop, (0.75, 0.80, 0.81))


def sky_only(source, target, stop):
    from atlas_surfaces import pixels, write_rgb

    scene = bpy.data.scenes.new("Atlas sky capture")
    scene.world = source.world
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 2
    scene.cycles.use_denoising = False
    data = bpy.data.cameras.new("Sky lens")
    data.type = "PANO"
    data.panorama_type = "EQUIRECTANGULAR"
    camera = bpy.data.objects.new("Sky only", data)
    scene.collection.objects.link(camera)
    camera.rotation_euler.x = math.pi / 2
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = 1024, 512
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 89
    scene.view_settings.view_transform = source.view_settings.view_transform
    scene.view_settings.exposure = source.view_settings.exposure
    with TemporaryDirectory() as scratch:
        render = Path(scratch) / "world.jpg"
        scene.render.filepath = str(render)
        bpy.ops.render.render(scene=scene.name, write_still=True)
        world = bpy.data.images.load(str(render))
        rgb = pixels(world)[:, :, :3]
    # The lighting HDRs may include their photographer's ground. Take only their upper
    # sky, fading into the site's air colour at the horizon and throughout the lower dome.
    h = rgb.shape[0]
    elevation = np.maximum(0, np.linspace(-1, 1, h))
    rows = np.rint((0.71 + 0.29 * elevation) * (h - 1)).astype(int)
    linear = np.maximum(rgb[rows], 0)
    clouds = np.where(linear < 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055)
    weight = np.clip(elevation / 0.24, 0, 1)
    weight = (weight * weight * (3 - 2 * weight))[:, None, None]
    sky = np.array(horizon_color(stop)) * (1 - weight) + clouds * weight
    write_rgb(target, sky)


def run(args):
    from atlas_locations import CANDIDATES, ORBIT_RADII, SHOTS
    from atlas_mesh import BASIS, build_geometry, visible_instances

    label, camera_name, arm, fog = SHOTS[args.stop]
    (blend,) = CANDIDATES.glob(f"*/Cangyun_{label}.blend")
    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    camera = scene.objects[camera_name] if camera_name else scene.camera
    args.output.mkdir(parents=True, exist_ok=True)
    geometry = args.output / (args.stop + ".geometry.usdc")
    digest = hashlib.sha256(blend.read_bytes()).hexdigest()
    with TemporaryDirectory(dir=args.output) as temporary:
        scratch = Path(temporary)
        model = scratch / (args.stop + ".usdc")
        if args.pass_name == "geometry":
            stage = Usd.Stage.CreateNew(str(model))
            root = UsdGeom.Xform.Define(stage, "/Landmarks")
            stage.SetDefaultPrim(root.GetPrim())
            UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
            UsdGeom.SetStageMetersPerUnit(stage, 1)
            build_geometry(stage, camera, arm, args.stop)
            stage.GetRootLayer().customLayerData = {"sourceSHA256": digest}
            stage.GetRootLayer().Save()
            model.replace(geometry)
            return

        from atlas_surfaces import bind_surfaces

        shutil.copyfile(geometry, model)
        stage = Usd.Stage.Open(str(model))
        if stage.GetRootLayer().customLayerData["sourceSHA256"] != digest:
            raise ValueError("Rebuild geometry after editing the Blender source")
        if args.stop == "pingxi":
            from elm_boughs import verify_roots

            verify_roots(stage, visible_instances(camera, arm), BASIS)
        tiles = bind_surfaces(stage, args.output, args.stop)
        stage.GetRootLayer().Save()
        shot = shot_info(scene, camera, ORBIT_RADII.get(args.stop, arm), fog, args.stop)
        shot["tiles"] = tiles
        sky = scratch / shot["sky"]
        sky_only(scene, sky, args.stop)
        metadata = scratch / (args.stop + ".json")
        metadata.write_text(json.dumps(shot, indent=2) + "\n")
        for file in (model, sky, metadata):
            file.replace(args.output / file.name)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from atlas_locations import CANDIDATES, SHOTS

    sys.path.insert(0, str(CANDIDATES / "pingxi-woodland-road"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pass_name", choices=("geometry", "surfaces"))
    parser.add_argument("stop", choices=SHOTS)
    parser.add_argument("output", type=lambda x: Path(x).resolve())
    run(parser.parse_args(sys.argv[sys.argv.index("--") + 1:]))
