"""A small builder for Cycles node graphs. Import only inside Blender.

Sockets are looked up by name and a missing name stops the build, so a change
in Blender's node interface is reported where it happens.
"""
from collections import namedtuple

import bpy
import numpy as np

from .paths import require

# The attributes in which a mesh holds, per corner, the frame its normal maps are baked in (``corner_frame``), for
# ``emitted_normal`` to read: the tangent, the normal and the sign of the bitangent.
Frame = namedtuple("Frame", "tangent normal sign")
FRAME = Frame("frame_tangent", "frame_normal", "frame_sign")


class Graph:
    def __init__(self, name, material=None):
        """A builder over a new material ``name`` that holds nothing but its output; or, given ``material``, over a copy
        of it named ``name``, as it is, its one material output the output."""
        if material is None:
            # A new material holds a node tree, which is emptied; Blender 5 deprecates ``use_nodes``.
            self.material = bpy.data.materials.new(name)
            self.tree = self.material.node_tree
            self.tree.nodes.clear()
            self.output = self.tree.nodes.new("ShaderNodeOutputMaterial")
            return
        self.material = material.copy()
        self.material.name = name
        self.tree = self.material.node_tree
        outputs = [node for node in self.tree.nodes if node.bl_idname == "ShaderNodeOutputMaterial"]
        require(len(outputs) == 1, f"{material.name} has no one material output")
        self.output = outputs[0]

    def principled_surface(self):
        """The Principled BSDF that the material's surface is; any other surface, or none, is refused."""
        surface = self.output.inputs["Surface"]
        require(surface.is_linked, f"{self.material.name} has no surface")
        node = surface.links[0].from_node
        require(node.bl_idname == "ShaderNodeBsdfPrincipled", f"The surface of {self.material.name} is no Principled BSDF")
        return node

    def node(self, kind, inputs=None, **properties):
        """Create a node, set its properties, then its inputs (values or sockets)."""
        result = self.tree.nodes.new(kind)
        for key, value in properties.items():
            require(hasattr(result, key), f"{kind} has no property {key}")
            setattr(result, key, value)
        for key, value in (inputs or {}).items():
            self.set(result, key, value)
        return result

    def set(self, node, key, value):
        require(isinstance(key, int) or key in node.inputs, f"{node.bl_idname} has no input {key}")
        socket = node.inputs[key]
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def out(self, node, key=0):
        require(isinstance(key, int) or key in node.outputs, f"{node.bl_idname} has no output {key}")
        return node.outputs[key]

    def math(self, operation, a, b=None, c=None, clamp=False):
        node = self.node("ShaderNodeMath", operation=operation, use_clamp=clamp)
        for index, value in enumerate((a, b, c)):
            if value is not None:
                self.set(node, index, value)
        return node.outputs[0]

    def vector_math(self, operation, a, b=None, scale=None):
        node = self.node("ShaderNodeVectorMath", operation=operation)
        self.set(node, 0, a)
        if b is not None:
            self.set(node, 1, b)
        if scale is not None:
            self.set(node, "Scale", scale)
        return node.outputs["Value"] if operation in ("LENGTH", "DISTANCE", "DOT_PRODUCT") else node.outputs["Vector"]

    def mix(self, factor, a, b, kind="RGBA", blend="MIX"):
        node = self.node("ShaderNodeMix", data_type=kind, blend_type=blend, clamp_factor=True)
        self.set(node, "Factor", factor)
        index = {"RGBA": ("A", "B"), "FLOAT": ("A", "B"), "VECTOR": ("A", "B")}[kind]
        # The mix node exposes one A/B pair per data type; pick the enabled pair.
        a_socket = next(s for s in node.inputs if s.name == index[0] and s.enabled)
        b_socket = next(s for s in node.inputs if s.name == index[1] and s.enabled)
        for socket, value in ((a_socket, a), (b_socket, b)):
            if isinstance(value, bpy.types.NodeSocket):
                self.tree.links.new(value, socket)
            else:
                socket.default_value = value
        return next(s for s in node.outputs if s.enabled)

    def ramp(self, factor, stops, interpolation="LINEAR"):
        """Colour ramp from ``[(position, (r, g, b)), ...]``."""
        node = self.node("ShaderNodeValToRGB")
        ramp = node.color_ramp
        ramp.interpolation = interpolation
        while len(ramp.elements) < len(stops):
            ramp.elements.new(0.5)
        for element, (position, color) in zip(ramp.elements, stops):
            element.position = position
            element.color = (*color, 1.0)
        self.set(node, "Fac", factor)
        return node.outputs["Color"]

    def smoothstep(self, value, low, high):
        node = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        self.set(node, "Value", value)
        self.set(node, "From Min", low)
        self.set(node, "From Max", high)
        return node.outputs["Result"]

    def attribute(self, name, output="Fac"):
        return self.node("ShaderNodeAttribute", attribute_name=name).outputs[output]

    def object_coordinates(self):
        return self.node("ShaderNodeTexCoord").outputs["Object"]

    def separate(self, vector):
        """Separate XYZ node; read components with ``out(node, "X")``."""
        node = self.node("ShaderNodeSeparateXYZ")
        self.set(node, 0, vector)
        return node

    def combine(self, x, y, z):
        node = self.node("ShaderNodeCombineXYZ")
        for index, value in enumerate((x, y, z)):
            self.set(node, index, value)
        return node.outputs[0]

    def noise(self, vector, scale, detail=2.0, roughness=0.5, dimensions="3D"):
        node = self.node("ShaderNodeTexNoise", noise_dimensions=dimensions)
        self.set(node, "Vector", vector)
        self.set(node, "Scale", scale)
        self.set(node, "Detail", detail)
        self.set(node, "Roughness", roughness)
        return node.outputs["Fac"]

    def principled(self, **inputs):
        node = self.node("ShaderNodeBsdfPrincipled")
        for key, value in inputs.items():
            self.set(node, key.replace("_", " "), value)
        return node

    def surface(self, shader):
        self.tree.links.new(shader, self.output.inputs["Surface"])
        return self.material

    def mix_shader(self, factor, a, b):
        node = self.node("ShaderNodeMixShader")
        self.set(node, 0, factor)
        self.tree.links.new(a, node.inputs[1])
        self.tree.links.new(b, node.inputs[2])
        return node.outputs[0]

    def bump(self, height, strength, distance=0.001, normal=None):
        node = self.node("ShaderNodeBump")
        self.set(node, "Height", height)
        self.set(node, "Strength", strength)
        self.set(node, "Distance", distance)
        if normal is not None:
            self.set(node, "Normal", normal)
        return node.outputs["Normal"]

    def emission(self, color):
        """``color`` given as light, at strength 1: what a bake of light (EMIT) takes."""
        return self.node("ShaderNodeEmission", {"Color": color, "Strength": 1.0}).outputs[0]

    def image(self, image, vector, extension="EXTEND"):
        """The image ``image`` read at ``vector``, linearly between its pixels."""
        return self.node("ShaderNodeTexImage", {"Vector": vector}, image=image, interpolation="Linear", extension=extension)

    def unpacked(self, color):
        """A normal stored as a colour, each component taken from [0, 1] back to [-1, 1]."""
        return self.vector_math("SUBTRACT", self.vector_math("SCALE", color, scale=2.0), (1.0, 1.0, 1.0))

    def packed(self, vector):
        """A normal as a colour, each component taken from [-1, 1] to [0, 1], as a Normal Map node reads it."""
        return self.vector_math("ADD", self.vector_math("SCALE", vector, scale=0.5), (0.5, 0.5, 0.5))


def emitted(material, name):
    """A copy of ``material`` that gives as light what reaches the input ``name`` of the Principled BSDF its surface is,
    for a bake of light (EMIT) to take it: a colour as it is, a number as a grey. A material whose surface is not one
    Principled BSDF is refused."""
    g = Graph(f"{material.name}_{name}", material)
    surface = g.principled_surface()
    require(name in surface.inputs, f"A Principled BSDF has no input {name}")
    source = surface.inputs[name]
    given = _linked(source)
    if given is None and source.type == "RGBA":
        given = tuple(source.default_value)
    elif given is None:
        require(source.type == "VALUE", f"The input {name} is neither a colour nor a number")
        given = (source.default_value,) * 3 + (1.0,)
    return g.surface(g.emission(given))


def _linked(socket):
    """The output linked into the input ``socket``, or None where nothing is. A muted link, which Cycles takes for none,
    is refused rather than followed or passed over."""
    if not socket.is_linked:
        return None
    link = socket.links[0]
    require(not link.is_muted, f"The link into {socket.node.name}'s {socket.name} is muted")
    return link.from_socket


def emitted_normal(material):
    """A copy of ``material`` that gives as light, for a bake of light (EMIT) to take it, the normal its surface has in
    the frame its mesh holds per corner (``corner_frame``), packed as a normal map stores it, each component from -1 to 1
    as from 0 to 1.

    The normal is what reaches the Normal input of the Principled BSDF its surface is, or the surface's own where nothing
    does, taken from the world into the object's space, where the frame is. Its components are those that give it back
    laid along the tangent, the bitangent and the normal, each as its triangle interpolates it and not made unit, the
    bitangent the sign times the normal across the tangent, as MikkTSpace has a map decoded and Cycles' Normal Map node
    decodes one: the inverse of those three, their cross products over their triple product, times the normal, made
    unit. Each of the bake's samples is so taken at its own point. A material whose surface is not one Principled BSDF is
    refused."""
    g = Graph(f"{material.name}_Normal", material)
    shaded = _linked(g.principled_surface().inputs["Normal"])
    if shaded is None:
        shaded = g.out(g.node("ShaderNodeNewGeometry"), "Normal")
    local = g.out(g.node("ShaderNodeVectorTransform", {"Vector": shaded}, vector_type="NORMAL", convert_from="WORLD",
                         convert_to="OBJECT"), "Vector")
    tangent, normal = g.attribute(FRAME.tangent, "Vector"), g.attribute(FRAME.normal, "Vector")
    across = g.vector_math("CROSS_PRODUCT", normal, tangent)
    bitangent = g.vector_math("SCALE", across, scale=g.math("SIGN", g.attribute(FRAME.sign)))
    rows = (g.vector_math("CROSS_PRODUCT", bitangent, normal), across, g.vector_math("CROSS_PRODUCT", tangent, bitangent))
    volume = g.vector_math("DOT_PRODUCT", tangent, rows[0])
    components = g.combine(*(g.math("DIVIDE", g.vector_math("DOT_PRODUCT", row, local), volume) for row in rows))
    return g.surface(g.emission(g.packed(g.vector_math("NORMALIZE", components))))


def corner_frame(mesh, tangent, normal, sign):
    """Stores, in the attributes FRAME of the corners of ``mesh``, the frame its normal maps are baked in
    (``emitted_normal``): each corner's ``tangent`` and ``normal``, three numbers each, and the ``sign`` of its
    bitangent, in single precision, as Blender holds them. A mesh that holds a frame already, and numbers that are not one
    of each for each corner, are refused before anything is stored."""
    count = len(mesh.loops)
    given = Frame(*(np.asarray(values, dtype=np.float32) for values in (tangent, normal, sign)))
    require(not any(name in mesh.attributes for name in FRAME), f"{mesh.name} holds a frame already")
    require(given.tangent.shape == (count, 3) and given.normal.shape == (count, 3) and given.sign.shape == (count,),
            f"A tangent, a normal and a sign for each of the {count} corners of {mesh.name}, not "
            f"{given.tangent.shape}, {given.normal.shape} and {given.sign.shape}")
    for name, values in zip(FRAME, given):
        vector = values.ndim == 2
        attribute = mesh.attributes.new(name, "FLOAT_VECTOR" if vector else "FLOAT", "CORNER")
        attribute.data.foreach_set("vector" if vector else "value", values.ravel())


def float_attribute(mesh, name, values):
    """Store one float per vertex for use by an Attribute node."""
    attribute = mesh.attributes.new(name, "FLOAT", "POINT")
    require(len(attribute.data) == len(values), f"Attribute {name} needs {len(attribute.data)} values")
    attribute.data.foreach_set("value", values)
    return attribute
