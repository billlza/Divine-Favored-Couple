"""Cut repeat lengths from the original metre UVs. Re-hem both cuffs and the outer skirt in geometry."""

from dataclasses import replace
from functools import partial

import numpy as np
from lib import garments, scene, skinning
from lib.paths import require
from wanqing_mesh import components

from . import (
    band,
    feather,
    footwear,
    fringe,
    geometry,
    grain,
    hair_frames,
    knot,
    neckline,
    side_ribbon,
    sidelocks,
    sleeve_fit,
    tassels,
    temple,
    temple_fall,
    waist,
)
from .binding import converted, hair_weights, positions
from .comb import CRANIUM
from .loom import FABRICS, smooth

CLOTH = {
    "Shirt": "Mist", "ShirtBand": "Reed", "Robe": "Moon", "RobeBand": "Moon", "Skirt": "Ink",
    "Sheer": "River", "WaistBand": "Ink", "Ribbon": "Peacock", "Shoe": "Moon", "ShoeSole": "Shoe sole",
}


def hem_uv(piece, around, repeats, depth):
    """Unwrap by ring. Vertices across the closing edge sample consecutive repeats, not the width of the skirt."""
    require(len(piece.points) % around == 0, f"{piece.name}: incomplete hem")
    vertices = piece.corners.reshape(-1, 4)
    column = vertices % around
    ends = column.max(axis=1) == around - 1
    column[ends] = np.where(column[ends] == 0, around, column[ends])
    u = column.ravel() * (repeats / around)
    grid = piece.points.reshape(-1, around, 3)
    to_hem = np.linalg.norm(np.diff(grid, axis=0), axis=2)
    distance = np.concatenate((np.cumsum(to_hem[::-1], axis=0)[::-1], np.zeros((1, around))))
    v = 1 - distance.ravel()[piece.corners] / depth
    return np.column_stack((u, v))


def cloth_coordinates(piece):
    """Return the cloth of each face and its UVs. Only the terminal sleeve panels take a border."""
    slots = np.array([CLOTH[garments.MATERIALS[i]] for i in piece.material], dtype="<U16")
    if piece.name in ("bow", "ribbon", "tails"):
        return slots, waist.ribbon_uv(piece, garments)
    if piece.name == "band":
        uv = grain.courses(piece.points, piece.corners, garments.DRAWN.band_columns, 3, loop=True)
        uv[:, 1] *= 2 / uv[:, 1].max()
        return slots, uv
    if piece.name == "robe":
        return slots, neckline.grain(piece.points, piece.corners, "Moon")
    if piece.name.startswith("sleeve_"):
        around = garments.SLEEVE_AROUND
        edge = hem_uv(piece, around, 6, .183)
        # One ring all the way round the wrist, even where the sleeve's lower arc is longer.
        trim = (piece.corners.reshape(-1, 4).min(axis=1) // around) >= garments.SLEEVE_RINGS - 12
        slots[trim] = "Reed"
        uv = grain.courses(piece.points, piece.corners, around, 4)
        uv[:, 1] /= FABRICS["Moon"].scale
        border = np.repeat(trim, 4)
        uv[border] = edge[border]
        return slots, uv
    elif piece.name == "sheer":
        around = garments.SHEER.count * garments.DRAWN.pleat_columns
        edge = hem_uv(piece, around, 4, 1.135)
        # The border runs up the last third, leaving the hip in uninterrupted ink satin.
        # Avoid magnifying a single weft row over the entire upper pleat.
        warp = np.clip(edge[:, 1], 0, 1)
        edge[:, 1] = .018 + .979 * (.79 * warp + .21 * warp ** 2)
        return slots, edge
    uv = piece.uv.copy()
    per_corner = np.repeat(slots, np.diff(piece.starts))
    for name in np.unique(slots):
        where = per_corner == name
        if name == "Shoe sole":
            continue
        if piece.name == "shirt" and name == "Mist":
            uv[where] = neckline.grain(piece.points, piece.corners[where])
        else:
            uv[where] /= FABRICS[name].scale
    if piece.name == "shirt":
        # Only the first courses circle the neck. The separate horizontal
        # facing has its own measured selvage and keeps that chart.
        columns, rows = garments.DRAWN.shirt[0], garments.SHIRT_COLLAR.rows
        end = 4 * columns * rows
        require(np.all(per_corner[:end] == "Reed"), "Broken shirt collar")
        strip = grain.courses(piece.points[:columns * (rows + 1)], piece.corners[:end], columns, 5)
        # The neck has its own rolled cord. Use the ivory field, clear of
        # the double wave and piping reserved for the ends of the sleeves.
        strip[:, 1] = .50 + strip[:, 1] / FABRICS["Reed"].scale
        uv[:end] = strip
    if piece.name.startswith("shoe_"):
        footwear.upper_uv(piece, uv)
    return slots, uv


def tailoring(piece):
    """Tension above the sash and a gathered waist. Displacements vanish at the armhole, collar and fastenings."""
    points = piece.points.copy()
    x, y, z = points.T
    if piece.name == "robe":
        edge = smooth(-.024, -.049, y) * smooth(.081, .057, np.abs(x))
        hollow = .00445 * np.exp(-((z + .161) / .012) ** 2) - .0016 * np.exp(-((z + .142) / .012) ** 2)
        x -= edge * hollow * np.tanh(x / .021)
        front = smooth(-.047, -.111, y) * smooth(.128, .079, np.abs(x))
        gathered = smooth(-.337, -.305, z) * smooth(-.167, -.301, z)
        fan = x - .29 * (z + .307) * np.tanh(x / .049) + .006 * np.sin(27 * z + 16 * x)
        crease = np.cos(197 * fan + .49 * np.sin(74 * x)) + .41 * np.cos(326 * fan + 15 * z)
        tension = .00442 + .00375 * crease + .00091 * np.cos(117 * z + 55 * x)
        y -= front * gathered * tension
        waist.tuck(points)
    if piece.name in ("robe", "shirt"):
        waist.pleat(points)
    if piece.name == "bow":
        strips = points.reshape(3, garments.BOW_ACROSS, garments.LOOP_GRID, 3)
        waist.draw_loops(strips, garments.KNOT_SIZE, tuple(sign for sign, _ in garments.LOOPS))
    if piece.name in ("band", "ribbon"):
        waist.gather(points, piece.name == "ribbon")
    if piece.name in ("skirt", "sheer", "tails"):
        waist.sweep(points)
    if piece.name == "tails":
        # Fold three ends one over another beneath the knot. Their first rows
        # coincide in the dress pattern. They separate as they fan out.
        ends = points.reshape(len(garments.TAILS), garments.TAIL_ROWS, garments.TAIL_ACROSS, 3)
        waist.loose_ends(ends)
        for layer, strip in enumerate(ends):
            below = strip[0, :, 2] - strip[:, :, 2]
            strip[:, :, 1] -= layer * .0014 * smooth(.133, .062, below)
    if piece.name in ("bow", "tails"):
        waist.bias_knot(points)
    if piece.name in ("robe", "shirt", "bow", "band", "ribbon", "skirt", "sheer", "tails"):
        waist.fit_sash(points)
    return points


def silk_lengths(piece, points, weights, source, binding, fitted):
    """Cut the three front lengths and the loose side end within the same panel budget."""
    around, across = garments.DRAWN.band_columns, garments.TAIL_ACROSS
    belt = fitted["ribbon"]
    lower = belt[-around:]
    anchor = side_ribbon.mounting(lower, across) + len(belt) - around
    columns = garments.SHEER.count * garments.DRAWN.pleat_columns
    skirt = fitted["sheer"].reshape(-1, columns, 3)
    panels = side_ribbon.PANELS
    side = side_ribbon.drape(belt[anchor], skirt, panels + 1)

    # Follow the actual belt weights at the seam. Release into the same
    # motion field as both skirt layers before the first swing of the hip.
    n = len(binding.names)
    top = converted(source.outfit.pieces["ribbon"].points, source.weights["ribbon"], source.rig, binding.names)
    root = binding.rigid("root", side.size // 3)
    fall = footwear.panels(side.reshape(-1, 3), binding, root)
    release = smooth(.0, .089, side[0, :, 2] - side[:, :, 2])
    fixed = top.dense(n)[anchor]
    sway = fixed + release[:, :, None] * (fall.dense(n).reshape(panels + 1, across, n) - fixed)

    runs = len(garments.TAILS)
    rows = side_ribbon.retain_rows(garments.TAIL_ROWS, runs, panels)
    index = np.arange(len(points)).reshape(runs, garments.TAIL_ROWS, across)[:, rows]
    front = points[index]
    waist.drape_front(front, garments.TAIL_WIDTH)
    pieces = [garments.grid("front", strip, piece.material[0], closed_columns=False) for strip in front]
    pieces.append(garments.grid("side", side, piece.material[0], closed_columns=False))
    cut = garments.joined(piece.name, pieces)
    require(len(cut.material) == len(piece.material), "Lost silk panels")
    dense = np.concatenate((weights.dense(n)[index.ravel()], sway.reshape(-1, n)))
    return cut, skinning.Influences.strongest(dense)


def dress(source, collection, binding, materials):
    yoke = sleeve_fit.yoke(source, binding.names)
    # Cut the hanging silk against the dressed lower belt and outer skirt.
    fitted = {name: tailoring(source.outfit.pieces[name]) for name in ("ribbon", "sheer")}
    for name, piece in source.outfit.pieces.items():
        if name.startswith("shoe_"):
            piece, weights = footwear.cut(piece, binding)
            footwear.backstitch(piece, collection, binding, materials["Shoe sole"])
        else:
            weights = converted(piece.points, source.weights[name], source.rig, binding.names)
            if name == "shirt":
                piece, weights = neckline.finish(piece, weights, binding)
            if name in ("skirt", "sheer", "tails"):
                weights = footwear.panels(piece.points, binding, weights)
        points = fitted[name] if name in fitted else tailoring(piece)
        if name == "band":
            points, dense = band.turn(points, weights.dense(len(binding.names)), garments.DRAWN.band_columns)
            weights = skinning.Influences.strongest(dense)
            piece = replace(piece, points=points)
        if name == "tails":
            piece, weights = silk_lengths(piece, points, weights, source, binding, fitted)
            points = piece.points
        if name in garments.SLEEVES:
            weights, normals = sleeve_fit.sew(points, weights, yoke, binding.origin[2])
            # Move the stitched circle with the underarm, then ease it back
            # to the original width over the upper sleeve.
            rows = np.arange(sleeve_fit.CAP_ROWS)
            share = np.repeat(smooth(19, 3, rows), sleeve_fit.COLUMNS)
            waist.fit_sash(points[:len(share)], share)
            sleeve_fit.drape(points)
            sleeve_fit.press_hem(points)
            sleeve_fit.turnback(name, points, normals, weights, collection, binding, materials["Silk Moon"])
            # The open hem is cut on the dressed shape. Both charts must
            # measure the final drape, including its longer outside edge.
            piece = replace(piece, points=points)
        slots, uv = cloth_coordinates(piece)
        obj = scene.mesh_object("Tailored " + name, points, piece.corners, piece.starts[:-1], collection, uv=uv)
        names, mat_index = np.unique(slots, return_inverse=True)
        for slot in names:
            obj.data.materials.append(materials[slot if slot == "Shoe sole" else "Silk " + slot])
        obj.data.polygons.foreach_set("material_index", mat_index.astype(np.int32))
        group = "outerRobe" if name in ("robe", "sheer", *garments.SLEEVES) else "innerRobe"

        if name in ("robe", "shirt"):
            # The first row is the uncut upper edge. Sew a narrow, round cord directly
            # into it with the same skin weights, including the point of the crossing.
            count = getattr(garments.DRAWN, name)[0]
            first = piece.corners.reshape(-1, 4)[:count]
            require(np.array_equal(first[:, 0], np.arange(count)) and np.array_equal(first[:, 1], np.arange(count) + count),
                    f"{name} has no continuous collar edge")
            cord = geometry.piping("Lapel " + name, collection, points[first[:, 0]],
                                   points[first[:, 0]] - points[first[:, 1]],
                                   .00125 if name == "robe" else .00091, materials["Corded rim"])
            binding.attach(cord, group, geometry.subset(weights, np.repeat(first[:, 0], 6)))
        if name in garments.SLEEVES or name == "sheer":
            cuff = name in garments.SLEEVES
            count = garments.SLEEVE_AROUND if cuff else garments.SHEER.count * garments.DRAWN.pleat_columns
            ring = np.arange(len(points) - count, len(points))
            tube = geometry.piping("Rolled edge " + name, collection, points[ring], points[ring] - points[ring - count],
                                   .00145 if cuff else .0011, materials["Corded rim" if cuff else "Ink binding"])
            binding.attach(tube, group, geometry.subset(weights, np.repeat(ring, 6)))
        if name == "band":
            # Press just the folded hem. Keep the side seam and both
            # rolled edges continuous around the back of the waist.
            edges = np.empty((len(obj.data.edges), 2), dtype=np.int32)
            obj.data.edges.foreach_get("vertices", edges.ravel())
            pressed = band.pressed_edges(points, garments.DRAWN.band_columns, edges)
            require(pressed.any(), "Missing fold over the pendant")
            obj.data.edges.foreach_set("use_edge_sharp", pressed)
        binding.attach(obj, group, weights)


def hair(fitting, collection, binding, materials):
    objects = fitting.objects
    bun = knot.coil(collection, fitting.groomed.knot, materials[knot.NAME])
    binding.attach(bun, "hair", "head")
    for name, obj in objects["cards"].items():
        if name.endswith(("_cap", "_hairline", "_knot", "_shell", "_locks")):
            # The scalp already carries the portrait's soft hairline. An extra opaque
            # cap exposes its cut edge. The knot and sidelocks use fitted surfaces below.
            continue
        crown = name.endswith("_crown")
        if crown:
            fringe.feather(obj.data, positions(obj))
        scene.assign(obj, materials["Satin forelocks" if crown else "Combed black hair"])
        for attribute in ("layer", "card"):
            obj.data.attributes.remove(obj.data.attributes[attribute])
        weight = hair_weights(positions(obj), binding.names, -.062)
        binding.attach(obj, "hair", weight)
        if name.endswith(("_back", "_flyaways")):
            feather.fall(obj)
    guides, _ = geometry.strand_data(objects["strands"]["Hair_Crown"])
    cap = fringe.crown_base(collection, guides, materials["Satin forelocks"])
    binding.attach(cap, "hair", "head")
    feather.polish(objects["cards"]["HairCards_LOD0_crown"], cap)
    scalp = temple.scalp(collection, binding)
    temple.swept(collection, binding, materials["Satin forelocks"], materials["Guard hairs"], guides, scalp)
    locks, _ = geometry.strand_data(objects["strands"]["Hair_Locks"])
    sidelocks.locks(collection, binding, materials["Satin forelocks"], materials["Tapered sidelocks"], locks, scalp)
    back, _ = geometry.strand_data(objects["strands"]["Hair_Back"])
    for layer in (fringe.lining, fringe.cascade):
        underlayer = layer(collection, back, materials["Satin forelocks"])
        binding.attach(underlayer, "hair", hair_weights(positions(underlayer), binding.names, -.062))
    fringe_hair, _ = geometry.strand_data(objects["strands"]["Hair_Fringe"])
    fringe.locks(collection, binding, materials["Satin forelocks"], materials["Guard hairs"], fringe_hair, scalp)
    # Twenty-four short crown wisps share their face budget with
    # thirteen longer strokes in front of the dressed collar.
    temple_fall.attach(collection, binding, materials["Guard hairs"])
    for region, count in (("Locks", 80), ("Crown", 131), ("Knot", 46), ("Tail", 34)):
        strands, radii = geometry.strand_data(objects["strands"]["Hair_" + region])
        chosen = np.linspace(0, len(strands) - 1, count, dtype=int)
        if region == "Locks":
            curves, widths = hair_frames.loose_sides(strands[chosen], radii[chosen])
            axis = geometry.cheek_axis(curves)
        else:
            sample = np.linspace(0, strands.shape[1] - 1, min(14, strands.shape[1]), dtype=int)
            curves = strands[chosen][:, sample]
            widths = radii[chosen][:, sample] * 2.2
            axis = (1., 0., 0.)
            if region == "Crown":
                curves = hair_frames.crown_wisps(curves, CRANIUM)
                axis = geometry.unit(np.cross(curves - CRANIUM, np.gradient(curves, axis=1)))
            elif region == "Knot":
                curves = fringe.rolled_knot(curves)
        guard = geometry.fibres("Silhouette " + region, collection, curves, widths, materials["Guard hairs"], across=axis)
        binding.attach(guard, "hair", hair_weights(positions(guard), binding.names, -.062))
        if region == "Knot":
            knot.bind_strays(guard, bun)


def hang_pendant(points, origin):
    """Tilt the whole drop at its hook on the sash, carrying the tassel clear of the pleats."""
    hinge = np.array((.056, -.134, 1.114)) - origin
    c, s = np.cos(.089), np.sin(.089)
    turn = np.array(((1, 0, 0), (0, c, s), (0, -s, c)))
    # Translate the hook with the ribbon without squeezing the silverwork.
    fitted = hinge.copy()
    waist.fit_sash(fitted[None])
    # Only the hook catches the teal ribbon. Lower the first free link
    # past the selvedge and bring it clear of the black sash underneath.
    fitted += (0., -.00155, -.00165)
    return (points - hinge) @ turn.T + fitted


def thread_drop(name, original, collection, material, fit):
    """Dress the true curves first. The optical support must not widen with the earring flare."""
    strands, radius, axis = tassels.arrange(*geometry.strand_data(original))
    world = np.asarray(original.matrix_world)
    posed = strands @ world[:3, :3].T + world[:3, 3]
    centre = fit(posed.reshape(-1, 3)).reshape(posed.shape)
    return geometry.fibres(name + " silk", collection, centre, radius, material, across=axis @ world[:3, :3].T)


def jewellery(objects, collection, binding, materials):
    # Sample both hooks before any of the source objects enter bind space.
    # Each drop has three meshes, with no required iteration order.
    earrings = {}
    for side in ("L", "R"):
        stem = "Earring_" + side
        frame = objects["ornaments"][stem]
        world = np.asarray(frame.matrix_world)
        axis = tassels.hook(positions(frame) @ world[:3, :3].T + world[:3, 3])
        for suffix in ("", "_Bead", "_Tassel"):
            earrings[stem + suffix] = axis
    for kind in ("ornaments", "pendant"):
        bone = "spine" if kind == "pendant" else "head"
        for name, original in objects[kind].items():
            if kind == "pendant":
                place = partial(hang_pendant, origin=binding.origin)
            elif name in earrings:
                place = partial(tassels.drop, axis=earrings[name])
            else:
                bounds = components(original.data) if name == "Hairpin" else None
                place = partial(tassels.pin_height, name=name, breaks=bounds)
            if original.type == "CURVES":
                mat = materials["Silver tassel" if kind == "pendant" else "Blue tassel"]
                obj = thread_drop(name, original, collection, mat, place)
            else:
                obj = original
                scene.assign(obj, materials["Glazed jade" if name.endswith("_Bead") else "Burnished silver"])
                obj.data.transform(original.matrix_world)
                obj.matrix_world.identity()
                points = place(positions(obj))
                obj.data.vertices.foreach_set("co", points.astype(np.float32).ravel())
                obj.data.update()
            binding.attach(obj, "ornaments", bone)
            if name == "Crown":
                knot.arch(obj)
            elif name == "Hairpin":
                knot.scrolls(obj)
