"""Reopen a saved landmark and check the authored openings and walking surfaces."""

import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from landscape import ground_at, require, terrain_tree
from surface_scans import BARK, CLIFF, EARTH, LEDGE, MASONRY, SLATE, STONE, TIMBER
from vegetation import PINE_ROOT_SINK

MOUNTAIN_SCANS = (CLIFF, STONE, TIMBER, BARK, EARTH, LEDGE, MASONRY)


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()


def solid(collection):
    return [obj for obj in collection.objects if obj.type=="MESH"]


def floor_z(tree,x,y,start=60):
    hit,_,_,_=tree.ray_cast(Vector((x,y,start)),Vector((0,0,-1)),3700)
    require(hit is not None,f"Missing walking surface at {x:.2f},{y:.2f}")
    return hit.z


def clear(tree,start,end):
    a,b=Vector(start),Vector(end)
    p,_,_,_=tree.ray_cast(a,(b-a).normalized(),(b-a).length)
    require(p is None,f"Route meets solid geometry at {p}")


def woodland_contacts(terrain_name, fin_prefix):
    rocks = [obj for obj in bpy.context.scene.objects if obj.name.startswith(fin_prefix)]
    require(bool(rocks), "Missing rock support meshes for the ridge forest")
    ground = terrain_tree([bpy.data.objects[terrain_name], *rocks]).tree
    counts = {}
    maximum_error = 0.0
    for name in ("Near pines", "Distant pine stands"):
        planting = bpy.data.objects[name]
        counts[name] = len(planting.data.vertices)
        require(counts[name] > 0, f"Missing {name} instances")
        for vertex in planting.data.vertices:
            x, y, z = planting.matrix_world @ vertex.co
            maximum_error = max(maximum_error, abs(ground_at(ground, x, y) - z - PINE_ROOT_SINK))
    require(sum(counts.values()) == bpy.context.scene["tree_instances"], "Pine instance count changed")
    require(maximum_error < .018, f"Pine roots detached from the terrain by {maximum_error:.3f} m")
    return {"near_pines": counts["Near pines"], "ridge_pines": counts["Distant pine stands"],
            "max_root_height_error_m": maximum_error}


def ridge_depth(terrain, camera_name, screen_x, screen_y):
    """Measure visible terrain in the mountain portion of the primary frame."""
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    camera = bpy.data.objects[camera_name]
    corners = np.array(camera.data.view_frame(scene=scene))
    low, high = corners.min(axis=0), corners.max(axis=0)
    origin = camera.matrix_world.translation
    basis = camera.matrix_world.to_3x3()
    ranges = []
    for y in np.linspace(*screen_y, 15):
        for x in np.linspace(*screen_x, 30):
            frame = Vector((low[0] + x * (high[0] - low[0]), high[1] - y * (high[1] - low[1]), low[2]))
            direction = (basis @ frame).normalized()
            hit, point, _, _, obj, _ = scene.ray_cast(graph, origin, direction, distance=camera.data.clip_end)
            if hit and obj == terrain:
                ranges.append((point - origin).length)
    bands = np.histogram(ranges, bins=(100, 475, 975, np.inf))[0]
    outer_rays = sum(distance >= 1500 for distance in ranges)
    require(min(bands) >= 5 and outer_rays >= 12,
            f"{camera_name} lacks visible mountain depth: {bands.tolist()}, {outer_rays} rays beyond 1500 m")
    return {"camera": camera_name, "band_edges_m": [100, 475, 975],
            "ridge_rays_by_band": bands.tolist(), "rays_beyond_1500_m": outer_rays,
            "furthest_terrain_hit_m": round(max(ranges), 1)}


def terrace_surface(name, route, exterior, surroundings=()):
    bed = bpy.data.objects[f"Rock shelf beneath {name.lower()}"]
    steps = [obj for obj in exterior if obj.name.startswith((f"{name} stair ", f"{name} paving"))]
    tree = terrain_tree([*steps, bed]).tree
    rock = terrain_tree([bed]).tree
    errors, overlap = [], []
    for x, y, z, _ in route:
        errors.append(abs(floor_z(tree, x, y, start=z + .32) - z))
        overlap.append(floor_z(rock, x, y, start=z + .04) - (z - .345))
    require(max(errors) < .04 and min(overlap) > .03, f"{name} is uneven or detached from the rock")
    result = {"verified_treads": len(errors), "maximum_height_error_m": max(errors)}
    if surroundings:
        routed = terrain_tree([*steps, bed, *surroundings]).tree
        for x, y, z, _ in route:
            for inset in (-.47, 0, .47):
                hit = floor_z(routed, x + inset, y)
                require(abs(hit - z) < .067,
                        f"{name} is obstructed by adjacent terrain at {x + inset:.2f},{y:.2f} ({hit - z:+.2f} m)")
        result["unobstructed_width_probes"] = len(route) * 3
    return result


def upstream_images(socket):
    nodes = [link.from_node for link in socket.links]
    visited, images = set(), set()
    while nodes:
        node = nodes.pop()
        if node in visited:
            continue
        visited.add(node)
        if node.type == "TEX_IMAGE" and node.image:
            images.add(node.image.name)
        nodes.extend(link.from_node for port in node.inputs for link in port.links)
    return images


def scan_materials(location):
    return verify_scan_materials((*MOUNTAIN_SCANS, SLATE) if location == "jiange" else MOUNTAIN_SCANS)


def verify_scan_materials(scans):
    catalog = {}
    for root in {scan.root for scan in scans}:
        manifest = json.loads((root / "manifest.json").read_text())
        for item in manifest["textures"]:
            catalog[root, item["id"]] = {Path(entry["path"]).name: entry for entry in item["maps"]}
    material_sources = {m.name: m["scan_sources"].split() for m in bpy.data.materials if m.get("scan_sources")}
    used = {source for sources in material_sources.values() for source in sources}
    require(used == {scan.name for scan in scans}, "Missing or unexpected material scans")
    verified = {}
    for scan in scans:
        files = list(scan.files())
        for name, size, space in files:
            image = bpy.data.images.get(name)
            entry = catalog[scan.root, scan.name][name]
            require(image and image.packed_file and tuple(image.size) == (size, size)
                    and image.colorspace_settings.name == space, f"Wrong image data or color space: {name}")
            require(entry["size"] == [size, size] and entry["color_space"] == space
                    and hashlib.sha256(image.packed_file.data).hexdigest() == entry["sha256"],
                    f"Packed image does not match the catalog: {name}")
        verified[scan.name] = [name for name, _, _ in files]
    for name, sources in material_sources.items():
        material = bpy.data.materials[name]
        shader = material.node_tree.nodes["Principled BSDF"]
        for channel, port in enumerate(("Base Color", "Roughness", "Normal")):
            connected = upstream_images(shader.inputs[port])
            wanted = {verified[source][channel] for source in sources}
            require(wanted <= connected, f"Images {wanted - connected} do not drive {name} {port}")
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            for material in obj.data.materials:
                uv = material.get("scan_uv") if material else None
                require(not uv or (uv in obj.data.uv_layers), f"{obj.name} lacks {uv} coordinates")
    return {"sets": verified, "materials": sorted(material_sources), "verified_packed": True}


def qingyun(module):
    objects=solid(bpy.data.collections["Stair, gate and forecourt"])
    foothold = [obj for obj in objects if obj.name.startswith(("Flight ", "Stair landing", "Landing granite",
               "Gate and courtyard terrace", "Courtyard paving", "Hall porch stair"))]
    terrain = bpy.data.objects["Qingyun ridges and temple shelf"]
    walked = terrain_tree([*foothold, terrain]).tree
    errors=[]
    for j,start in enumerate(module.STARTS):
        for k in range(15):
            y=start+(k+.5)*module.TREAD
            target=module.BASE+(15*j+k+1)*module.RISE
            for x in (-2.37,0,2.37):
                errors.append(abs(floor_z(walked,x,y)-target))
    require(len(errors)==135 and max(errors)<.04,f"Stair tread off grade: {max(errors):.3f} m")
    stone = terrain_tree(foothold).tree
    ground = terrain_tree([terrain]).tree
    landings = 0
    for a, b in zip(module.STARTS, (*module.STARTS[1:], module.TERRACE_EDGE), strict=True):
        for y in np.linspace(a + 15 * module.TREAD + .19, b - .19, 8):
            for x in (-2.37, 0, 2.37):
                target = float(module.grade(y))
                level = floor_z(stone, x, y)
                require(abs(level - target) < .065 and level > floor_z(ground, x, y) + .010,
                        f"Stair landing has exposed terrain at {x:.2f},{y:.2f}")
                landings += 1
    for y in np.linspace(-5.3,23.6,90):
        require(abs(floor_z(walked,0,y)-module.COURT)<.08,"Courtyard path changes level abruptly")
    building=terrain_tree(objects).tree
    for x in (-1.2,0,1.2):
        for h in (.35,1.15,1.8,2.4):
            clear(building,(x,-6.04,module.COURT+h),(x,12,module.COURT+h))
    require(bpy.data.objects.get("青云宗牌匾") is not None,"Missing Qingyun plaque")
    woodland = woodland_contacts("Qingyun ridges and temple shelf", "Limestone fin ")
    depth = ridge_depth(terrain, "Qingyun_approach", (.02, .98), (.03, .34))
    return {"stair_treads":45,"stair_surface_probes":len(errors),"maximum_tread_height_error_m":max(errors),
            "exposed_stone_landing_probes":landings,
            "passage_rays_clear":12,"gate_to_courtyard_checked":True,"woodland":woodland,"ridge_depth":depth}


def jiange(module):
    cliff=bpy.data.objects["Fractured cliff with excavated rooms"]
    bm=bmesh.new()
    try:
        bm.from_mesh(cliff.data)
        require(all(e.is_manifold for e in bm.edges),"Excavated cliff is not a closed solid")
    finally:
        bm.free()
    shell=terrain_tree([cliff]).tree
    exterior=solid(bpy.data.collections["Dwellings and cliff path"])
    landscape=bpy.data.objects["Jiange ledge and mountain drop"]
    walkable=[o for o in exterior if o.name.startswith(("Path flagstone", "Cave side path slab",
              "Upper gallery stair ", "Upper gallery paving", "Rock shelf beneath upper gallery"))
              or "threshold to interior" in o.name]
    floor=terrain_tree([landscape,*walkable]).tree
    ground=terrain_tree([landscape]).tree
    buttresses = [obj for obj in solid(bpy.data.collections["Cliff face and drop"])
                  if obj.name.startswith("Broken cliff buttress")]
    shoulders = [obj for obj in solid(bpy.data.collections["Cliff face and drop"])
                 if obj.name.startswith("Fractured shoulder of the ledge")]
    require(bool(shoulders), "Missing the layered outer brink")
    require(len(buttresses) == 4, "Missing authored cliff buttresses")
    structure=terrain_tree([*exterior, *buttresses]).tree
    rooms=[]
    upper = module.upper_steps()
    for i, cave in enumerate(module.CAVES, 1):
        y, r, h, back = cave.y, cave.radius, cave.height, cave.back
        level = cave.floor(module.shelf)
        for offset in (-.55,0,.55):
            for dz in (.37,1.1,1.73):
                p,_,_,_=shell.ray_cast(Vector((1.4,y+offset,level+dz)),Vector((1,0,0)),60)
                require(p is not None and abs(p.x-back)<.025,f"Cave {i} lacks the planned cavity at {p}")
                clear(structure,(1.4,y+offset,level+dz),(back-.45,y+offset,level+dz))
        for check_y,check_z in ((y+r+1.0,level+1.3),(y,level+h+.85)):
            p,_,_,_=shell.ray_cast(Vector((1.4,check_y,check_z)),Vector((1,0,0)),50)
            require(p is not None and p.x<back-2,"Cave side or top has no surrounding rock")
        marker=bpy.data.objects[f"jiange.cave_{i}.threshold"]
        start_x = min(upper, key=lambda step: abs(step[1] - y))[0] if cave.rise else float(module.approach_x(y))
        samples = [floor_z(floor, float(x), y, start=level + 1.04)
                   for x in np.linspace(start_x, marker.location.x, 22)]
        require(max(abs(a-b) for a,b in zip(samples,samples[1:]))<.25,"Abrupt step on cave approach")
        floor_inside=floor_z(floor,back-1.2,y,start=level+.90)
        require(abs(floor_inside-level)<.13,"Missing interior floor")
        rooms.append({"id":marker.name,"opening_width_m":2*r,"opening_height_m":h,"rise_above_main_trail_m":cave.rise,
                      "depth_from_threshold_marker_m":back-marker.location.x,"clear_passage_rays":9})
    for y in np.linspace(-42,57,100):
        x=float(module.approach_x(y))
        require(abs(floor_z(ground,x,y)-module.shelf(y))<.18,"Main trail leaves the ledge")
    for name in ("Raised flowers soil", "Raised cacti soil", "Chrysanthemum heads",
                 "Stone house open door lintel", "Cliff storehouse open door lintel"):
        require(bpy.data.objects.get(name) is not None,f"Missing authored prop {name}")
    pine = bpy.data.objects["Pine leaning from the high cliff"]
    root_ledge = terrain_tree([bpy.data.objects["Pine rooting ledge"]]).tree
    x, y, z = pine.location
    root_depth = floor_z(root_ledge, x, y, start=z + 1) - z
    require(.035 < root_depth < .145, f"High cliff pine is detached from its rooting ledge: {root_depth:.3f} m")
    woodland = woodland_contacts("Jiange ledge and mountain drop", "Distant cliff fin ")
    depth = ridge_depth(landscape, "Jiange_cliff_path", (.015, .365), (.06, .63))
    return {"cavities":rooms,"cliff_closed_solid":True,"ledge_probes":100,
            "cliff_pine_root_depth_m":root_depth,
            "gardens_checked":["chrysanthemums","cacti"],"woodland":woodland,"ridge_depth":depth,
            "lower_terrace": terrace_surface("Lower terrace", module.lower_steps(), exterior, [landscape, *shoulders]),
            "upper_gallery": terrace_surface("Upper gallery", upper, exterior)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("location",choices=("qingyun","jiange"))
    parser.add_argument("blend",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    path=args.blend.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    require(bpy.context.scene.unit_settings.system=="METRIC","Scene units are not metres")
    require(not bpy.data.libraries,"Linked scene asset")
    require(not any(i.users and i.source=="FILE" and not i.packed_file for i in bpy.data.images),
            "External texture dependency")
    module=importlib.import_module(args.location)
    checks=(qingyun if args.location=="qingyun" else jiange)(module)
    textures = scan_materials(args.location)
    renders={}
    for name,info in module.VIEWS.items():
        png=path.parent/"Preview"/f"{name}.png"
        img=bpy.data.images.load(str(png),check_existing=False)
        pixels=np.empty(len(img.pixels),dtype=np.float32)
        img.pixels.foreach_get(pixels)
        require(tuple(img.size)==info[3] and np.isfinite(pixels).all() and pixels.std()>.07,f"Invalid render {name}")
        renders[name]={"size":list(img.size),"sha256":sha(png)}
        bpy.data.images.remove(img)
    args.output.write_text(json.dumps({"blender":bpy.app.version_string,"location":args.location,
        "blend_sha256":sha(path),"geometry":checks,"textures":textures,"renders":renders},
        indent=2,ensure_ascii=False)+"\n")
    print(f"REOPEN_CHECKED {args.location}: {len(textures['sets'])} packed texture sets; {checks}",flush=True)


if __name__=="__main__":
    main()
