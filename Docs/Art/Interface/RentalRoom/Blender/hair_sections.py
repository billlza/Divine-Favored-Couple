"""Combed, solid hair sections with real fibre tips and a continuous UV along each lock."""

import bpy
import numpy as np

from illustration_strands import Shells, surface


def section_material(out):
    size = 512
    v, u = (np.mgrid[:size, :size] + 0.5) / size
    tau = 2 * np.pi
    phase = u + 0.014 * np.sin(tau * v) + 0.005 * np.sin(tau * (2 * v + u))
    fine = (
        0.43 * np.sin(tau * (57 * phase))
        + 0.31 * np.sin(tau * (83 * phase + v))
        + 0.26 * np.sin(tau * (39 * phase - 2 * v))
    )
    group = 0.52 * np.sin(tau * (9 * phase)) + 0.48 * np.cos(tau * (16 * phase + v))
    albedo = np.array([0.136, 0.101, 0.081]) + (0.022 * fine + 0.024 * group)[:, :, None] * [1, 0.86, 0.73]
    # The microrelief and the roughness follow the fibres. The wide bands of
    # reflected sky are calculated by the renderer and do not live in the colour map.
    nx = 0.050 * np.cos(tau * 57 * phase) + 0.026 * np.cos(tau * 83 * phase)
    detail = np.dstack((0.5 + 0.5 * nx, 0.5 + 0.007 * np.sin(tau * (2 * v + u)), 0.46 + 0.034 * fine))
    # Fractional coverage separates groups of fine hairs where a lock tapers.
    # The retained three-dimensional individual strands extend past these sections.
    strand = phase * 71
    idx = np.floor(strand)
    length = 0.75 + 0.24 * (0.5 + 0.5 * np.sin(idx * 11.2 + 1.86 * np.sin(idx * 2.6)))
    end = 1 - np.clip((v - length + 0.034) / 0.069, 0, 1)
    filament = np.clip((0.54 - abs(strand - idx - 0.5)) / 0.16, 0, 1)
    base = np.clip((0.82 - v) / 0.22, 0, 1)
    coverage = np.maximum(base, end * filament)

    def atlas(name, values, data, alpha=None):
        im = bpy.data.images.new(name, size, size, alpha=alpha is not None, is_data=data)
        if alpha is not None:
            im.alpha_mode = "CHANNEL_PACKED"
        im.pixels.foreach_set(
            np.dstack((np.clip(values, 0, 1), np.ones_like(u) if alpha is None else alpha))
            .astype("f")
            .ravel()
        )
        im.filepath_raw = str(out / name)
        im.file_format = "PNG"
        im.save()
        im.pack()
        return im

    color = atlas("QingranHair.png", albedo, False, coverage)
    relief = atlas("QingranHairDetail.png", detail, True)
    mat = surface("Combed black hair", (1, 1, 1), 0.46, "hair")
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Specular IOR Level"].default_value = 0.30
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = color
    mapped = mat.node_tree.nodes.new("ShaderNodeUVMap")
    mapped.uv_map = "RuntimeUV"
    mat.node_tree.links.new(mapped.outputs["UV"], tex.inputs["Vector"])
    mat.node_tree.links.new(tex.outputs["Color"], bs.inputs["Base Color"])
    mat.node_tree.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"])
    from skin_surface import connect

    connect(mat, relief)
    return mat


class Sections:
    def __init__(self):
        self.shell = Shells()
        self.uv = []

    def add(self, paths, index, part, back):
        center = np.median(paths, axis=0)
        flow = np.gradient(center, axis=0)
        flow /= np.maximum(np.linalg.norm(flow, axis=1, keepdims=True), 1e-9)
        count = len(center)
        stop = min(count, round(count * (0.955 + 0.030 * np.sin(index * 1.33 + part))))
        previous = None
        start = len(self.shell.v)
        sides = 8
        for j in range(stop):
            offsets = paths[:, j] - center[j]
            offsets -= np.outer(offsets @ flow[j], flow[j])
            axis = np.linalg.svd(offsets, full_matrices=False)[2][0]
            if previous is not None and np.dot(previous, axis) < 0:
                axis = -axis
            previous = axis
            normal = np.cross(flow[j], axis)
            width = max(0.00004, np.quantile(abs(offsets @ axis), 0.96))
            thickness = max(0.00034, min(0.0032, np.quantile(abs(offsets @ normal), 0.81) + 0.00028))
            t = j / (stop - 1)
            taper = 0.15 + 0.85 * np.clip((1 - t) / 0.18, 0.0, 1) ** 0.8
            origin = center[j] - (0.00034 + 0.0016 * max(0, 1 - t / 0.67) ** 1.3) * back
            for k in range(sides):
                angle = k * 2 * np.pi / sides
                point = origin + (np.cos(angle) * width * axis + np.sin(angle) * thickness * normal) * taper
                self.shell.v.append(point)
                self.shell.tangents.append(flow[j])
                self.shell.closed.append((0, 0, 0))
                if j:
                    a = start + (j - 1) * sides + k
                    b = start + (j - 1) * sides + (k + 1) % sides
                    self.shell.f.append((a, b, b + sides, a + sides))
                    self.shell.indices.append(0)
                    self.uv.extend(
                        (
                            (k / sides, (j - 1) / (stop - 1)),
                            ((k + 1) / sides, (j - 1) / (stop - 1)),
                            ((k + 1) / sides, t),
                            (k / sides, t),
                        )
                    )
        for ring, reverse in [(0, True), (stop - 1, False)]:
            face = tuple(start + ring * sides + i for i in range(sides))
            order = face[::-1] if reverse else face
            for k in range(1, len(order) - 1):
                self.shell.f.append((order[0], order[k], order[k + 1]))
                self.shell.indices.append(0)
                self.uv.extend([(0.5, ring / (stop - 1))] * 3)

    def build(self, collection, rig, material):
        obj = self.shell.build(collection, rig, "Portrait lock sections", [material], "hair")
        uv = obj.data.uv_layers.new(name="RuntimeUV")
        uv.data.foreach_set("uv", np.asarray(self.uv, dtype="f").ravel())
        return obj
