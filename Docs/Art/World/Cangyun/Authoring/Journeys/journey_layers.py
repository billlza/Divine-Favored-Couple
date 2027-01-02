"""Keep large groups of static geometry in a separate OpenUSD sublayer.

A prim is defined once on the stage, with material bindings relative to the
root. Move only dense array properties. Leave all instances and face order
as authored; the walking scene and the orbital view share triangle counts.
"""

from pxr import Sdf

DECK_ISLANDS = ("ridge", "pineNeedle", "bark", "cloudSea")
FACADES = {
    "grey_omen": DECK_ISLANDS,
    "sky_barge": DECK_ISLANDS,
    "stitched_turtle": ("reed", "bark", "pine", "spruce", "willow", "pollen"),
    "rain_stag": ("shellBlack", "blackSteel", "chitin", "avenueGlass", "cement", "concrete"),
    "elder_warning": ("tile", "pine", "bark", "spruce", "elm", "willow"),
    "zhenwu_array": ("celadon", "lacquer", "ebony", "bronze", "pine", "spruce", "bark", "ridge", "elm", "cedar"),
    "crystal_crossing": ("tile", "cedar", "elm", "bronze", "walnut", "ebony", "ridge", "concrete", "vinyl"),
    "four_patients": ("tile", "cedar", "elm", "bronze", "walnut", "ebony", "ridge"),
    "two_lamps": ("ridge", "shale", "bark", "pine", "spruce", "elm", "reed", "willow"),
    "broken_illusion": ("ridge", "tile", "bronze", "elm", "cedar", "walnut", "ebony"),
    "closed_city": ("ridge", "tile", "bronze", "elm", "cedar", "walnut", "ebony"),
    "silent_news": ("ridge", "shale", "bark", "pine", "spruce", "elm", "reed", "willow"),
    "ghost_disc": ("ink", "slateGlass", "blueglass", "concrete", "windowBay"),
    "jade_report": ("ridge", "shale", "bark", "pine", "spruce", "elm", "tile", "willow"),
    "soul_edge": ("ridge", "shale", "bark", "pine", "spruce"),
    "ember_arm": ("ridge", "pine", "spruce", "bark", "shale", "reed", "iron", "concrete", "shingle"),
    "osaka_height": ("iron", "windowBay", "concrete", "slateGlass", "cement"),
    "reversed_rite": ("ridge", "pine", "spruce", "bark", "shale", "reed"),
    "spirit_sight": ("pine", "spruce", "ridge", "moss"),
    "auction": ("pine", "ridge", "shale", "bark", "spruce", "pineNeedle", "iron", "tyre", "concrete"),
    "star_chart": ("pine", "ridge", "shale", "bark", "spruce", "pineNeedle"),
    "returned_gift": ("ridge", "pine", "bark", "spruce", "avenueGlass", "slateGlass"),
    "intercept": ("ink", "concrete", "avenueGlass", "slateGlass", "blueglass", "cement", "iron", "tyre"),
    "silent_peak": ("pine", "spruce", "ridge", "bark", "shale", "moss", "pineNeedle"),
    "array_edge": ("pine", "spruce", "ridge", "bark", "shale", "moss"),
    "quiet_reply": ("culm", "culmNode", "bark", "willow", "spruce", "pine", "reed", "ridge"),
    "dragon_lake": ("shale", "bark", "ridge", "pine", "spruce", "sunLink", "drownedSilver"),
    "tianquan": (
        "skin", "tanned", "hair", "deepBand", "linen", "moonFlax", "sandFlax", "teal", "peacockCloth", "indigo",
    ),
    "jiange_assembly": ("tile", "ebony", "lacquer", "bronze", "elm", "celadon", "cedar", "gold"),
    "hidden_errand": ("tile", "pine", "bark", "willow", "spruce", "ridge"),
    "yaochi_elixir":("ridge","bark","pine","spruce","reed","shale","tile","willow"),
    "yaochi_garden": ("ridge", "bark", "pine", "spruce", "reed", "willow", "milkBell", "celadonLeaf", "jadeTip"),
    "council": ("ridge", "tile", "cedar", "spruce", "reed", "bark", "pine", "willow"),
    "lingxi_storm": ("ridge", "shale", "bark", "pine", "spruce", "tile", "reed", "willow"),
    "dan_ruins": ("ridge", "shale", "bark", "pine", "spruce", "tile", "cedar"),
    "sect_standoff": ("ebony", "bronze", "elm", "celadon", "cedar", "gold"),
    "sect_sendoff": ("tile", "ebony", "lacquer", "bronze", "elm", "celadon", "cedar", "gold"),
    "rosy_cliff": ("bark", "pine", "spruce", "ridge"),
    "blood_kiln": ("bark", "pine", "spruce", "willow", "reed"),
    "century_avenue": (
        "tile",
        "celadon",
        "lacquer",
        "bronze",
        "slateGlass",
        "avenueGlass",
        "blueglass",
        "concrete",
    ),
}


def layer_file(name):
    return "Layers/" + name + ".usdc"


def separate(stage, name, output, digest):
    if name not in FACADES:
        if not stage.GetRootLayer().Save():
            raise OSError(output)
        return
    root = Sdf.Layer.CreateAnonymous("root.usdc")
    root.TransferContent(stage.GetRootLayer())
    section = Sdf.Layer.CreateAnonymous("architecture.usdc")
    for key in FACADES[name]:
        path = Sdf.Path("/Landmarks/Detail_" + key)
        mesh = root.GetPrimAtPath(path)
        if not mesh:
            raise ValueError(f"Missing architectural mesh {path}")
        Sdf.CreatePrimInLayer(section, path)
        for field in ("points", "normals", "faceVertexCounts", "faceVertexIndices", "primvars:st"):
            attribute = path.AppendProperty(field)
            prop = root.GetPropertyAtPath(attribute)
            if field == "primvars:st" and not prop:
                continue
            if not prop or not Sdf.CopySpec(root, attribute, section, attribute):
                raise ValueError(f"Could not move {attribute}")
            mesh.RemoveProperty(prop)
    path = layer_file(name)
    part = output.parent / path
    part.parent.mkdir(exist_ok=True)
    if not section.Export(str(part)):
        raise OSError(part)
    # The default composition order otherwise visits the weaker geometry
    # layer first. Preserve the scene graph order, including opaque overlays.
    group = root.GetPrimAtPath("/Landmarks")
    group.nameChildrenOrder = list(group.nameChildren.keys())
    root.subLayerPaths = [path]
    root.customLayerData = {**root.customLayerData, "architectureSHA256": digest(part)}
    if not root.Export(str(output)):
        raise OSError(output)
