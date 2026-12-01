"""Weave a narrow cloud-scroll trim and a hem aligned to the sewn skirt panels."""
import bpy
import numpy as np


def atlas(name, rgb, output):
    size = rgb.shape[0]
    pixels = np.ones((size, size, 4), dtype=np.float32)
    pixels[:, :, :3] = np.clip(rgb, 0, 1)
    image = bpy.data.images.new(name, width=size, height=size, alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.filepath_raw = str(output / name)
    image.file_format = 'PNG'
    image.save()
    image.pack()
    return image


def line(distance, width):
    return np.exp(-np.square(distance / width))


def colour(a, b, mask):
    t = np.clip(mask, 0, 1)[:, :, None]
    return a * (1 - t) + b * t


def patterns(output):
    size = 1024
    y, x = (np.mgrid[:size, :size] + .5) / size
    grain = np.random.default_rng(730).normal(0, .009, x.shape)
    weave = grain + .011 * np.sin(x * np.pi * size / 2) + .009 * np.cos(y * np.pi * size / 3)
    tau = np.pi * 2
    # Paired, recurved leaf stitches grow from a continuous stem.
    stem = .5 + .145 * np.sin(tau * y)
    leaf = np.zeros_like(x)
    for start, side in ((.20, -1), (.70, 1)):
        phase = ((y - start + .5) % 1) - .5
        t = np.clip(phase / .34, 0, 1)
        axis = stem + side * (.19 * t + .06 * np.sin(np.pi * t))
        envelope = .056 * np.sin(np.pi * t)
        leaf = np.maximum(leaf, line(np.abs(x - axis) - envelope, .014) * ((phase > 0) & (phase < .34)))
    border = np.minimum(x, 1 - x)
    trim = colour(np.array([.93, .928, .885]), np.array([.53, .665, .627]),
                  .85 * line(border - .082, .038) + .86 * line(x - stem, .020) + .92 * leaf)
    trim = colour(trim, np.array([.78, .67, .45]), line(border - .026, .011) + .62 * line(border - .145, .010))
    skirt = colour(np.array([.096, .119, .133]), np.array([.166, .218, .222]),
                   .17 + .13 * np.cos(tau * (x * 3 + .12 * np.sin(tau * y))))
    height = .095 + .033 * np.cos(tau * x) + .020 * np.cos(2 * tau * x)
    hem = line(y - height, .006) + .72 * line(y - height - .016, .004)
    hem += .65 * line(y - .030, .004) + .65 * line(y - .041, .003)
    skirt = colour(skirt, np.array([.32, .40, .397]), hem)
    return (atlas('liqingran_cloud_brocade.png', trim + weave[:, :, None], output),
            atlas('liqingran_skirt_hem.png', skirt + .53 * weave[:, :, None], output))


def coordinates(mesh, columns, rows, cuff=False):
    """Invert the front/reverse/seam charts from the garment pattern builder."""
    original = np.array([loop.uv[:] for loop in mesh.uv_layers.active.data])
    local_x = ((original[:, 0] % .5 - .02) / .46 * columns) % 1
    local_y = ((original[:, 1] - .07) / .90 * rows) % 1
    u, v = (local_x - .04) / .92, (local_y - .04) / .92
    # Skirt charts each span one whole pleat panel. A cuff wraps around the wrist.
    if rows == 2: coords = np.column_stack((u, v))
    elif cuff: coords = np.column_stack((v, u * 10))
    else: coords = np.column_stack((u, v * 7))
    # The narrow perimeter strips carry a single consistent selvage.
    coords[original[:, 1] < .055] = (.05, .5)
    uv = mesh.uv_layers.new(name='RuntimeUV')
    uv.data.foreach_set('uv', np.ascontiguousarray(coords, dtype=np.float32).ravel())
    mesh.uv_layers.active = uv
    uv.active_render = True


def apply(objects, output):
    trim, hem = patterns(output)
    for obj in objects:
        is_skirt = obj.name.startswith('BlackSkirt_EightPanel')
        if not is_skirt and not obj.name.startswith(('WhiteCollar_', 'WhiteCuff_')):
            continue
        coordinates(obj.data, 4 if is_skirt else 1, 2 if is_skirt else 1,
                    cuff=obj.name.startswith(('WhiteCuff_', 'WhiteCollar_BackNeck')))
        for mat in obj.data.materials:
            if mat.get('woven_pattern'):
                continue
            mat['woven_pattern'] = True
            tree = mat.node_tree
            shader = tree.nodes['Principled BSDF']
            tex = tree.nodes.new('ShaderNodeTexImage')
            tex.image = hem if is_skirt else trim
            shader.inputs['Base Color'].default_value = (1, 1, 1, 1)
            tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
