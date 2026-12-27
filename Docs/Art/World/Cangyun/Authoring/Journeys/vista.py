"""Carry the edited walking geometry into the game's orbitable USD atlas."""

import json
import shutil

import numpy as np
from pxr import Sdf, Usd, UsdGeom, UsdShade, Vt

from atlas_surfaces import channel
from book import ATLAS, BASIS
from projection import PLATES, plate
from export_pingxi import digest

# Matches are by the *meaning* of the scan, not the order of tiles on disk.
# Each donor contains the grain, bump strength and metre-scale UV reader.
SWATCH = {
    "snowStone": ("north_gate", "Undulating_snow_on_steps_and_rock_cuts"),
    "frostStone": ("north_gate", "Cold_split_faces_of_the_half_buried_flagstones"),
    "limestone": ("qingyun", "Dressed_limestone"),
    **{f"flagstone{i}": ("qingyun", f"Weathered_flagstone_{i}") for i in range(1, 5)},
    "emberwood": ("qingyun", "Weathered_red_timber"),
    "cedar": ("qingyun", "Weathered_untreated_timber"),
    "elm": ("youdu", "Old_cypress_frame_and_dark_joinery"),
    "ebony": ("youdu", "Blackened_timber_under_the_eaves"),
    "lacquer": ("qingyun", "Weathered_red_timber"),
    "bark": ("qingyun", "Fissured_pine_bark"),
    "tile": ("youdu", "Blue_black_fired_roof_pantiles"),
    "celadon": ("qingyun", "Blue_grey_celadon_tiles"),
    "ridge": ("qingyun", "Fractured_mountain_stone"),
    "alpine": ("qingyun", "Fractured_mountain_stone"),
    "basalt": ("youdu", "Rain_dark_jointed_quay_paving"),
    "stone": ("qingyun", "Dressed_limestone"),
    "pale": ("qingyun", "Weathered_flagstone_4"),
    "shingle": ("qingyun", "Weathered_flagstone_2"),
    "quartz": ("qingyun", "Weathered_flagstone_1"),
    "white": ("qingyun", "Weathered_flagstone_4"),
    "old": ("qingyun", "Weathered_flagstone_1"),
    "grey": ("pingxi", "Worn_flagstones_inside_the_gate"),
    "sand": ("qingyun", "Weathered_flagstone_3"),
    "shale": ("qingyun", "Fractured_mountain_stone"),
    "rock": ("youdu", "Hewn_grey_pier_stone"),
    "brick": ("qingyun", "Mortared_mountain_stone"),
    "moss": ("jiange", "Mossy_exposed_rock"),
    "coal": ("youdu", "Rain_dark_jointed_quay_paving"),
    "jet": ("youdu", "Damp_coursed_quay_granite"),
    "earth": ("jiange", "Damp_cultivated_soil"),
    "fern": ("qingyun", "Leaf_litter_and_mountain_soil"),
    "putty": ("pingxi", "Weathered_limewash_with_exposed_mud"),
    "hemp": ("pingxi", "Homespun_flax"),
}


def shading(stage, item, mesh, library, tiles, folder):
    data = item.material
    key = data["name"].removeprefix("Detail_")
    destination = Sdf.Path("/Surfaces/" + mesh.GetPrim().GetName())
    uv = None
    if key in SWATCH:
        album, title = SWATCH[key]
        if album not in library:
            library[album] = Sdf.Layer.FindOrOpen(str(ATLAS / (album + ".usdc")))
        src = Sdf.Path("/Surfaces/" + title)
        layer = library[album]
        if not layer.GetPrimAtPath(src) or not Sdf.CopySpec(layer, src, stage.GetRootLayer(), destination):
            raise ValueError(f"Missing material {src} in {album}")
        surface = UsdShade.Material.Get(stage, destination)
        for child in surface.GetPrim().GetChildren():
            file = child.GetAttribute("inputs:file")
            if file:
                tiles.add(file.Get().path.removeprefix("Surfaces/"))
        uv = item.points[:, 4:6].copy()
        uv[:, 1] = 1.0 - uv[:, 1]
    else:
        surface = UsdShade.Material.Define(stage, destination)
        shader = UsdShade.Shader.Define(stage, destination.AppendChild("Surface"))
        shader.CreateIdAttr("UsdPreviewSurface")
        surface.CreateSurfaceOutput().ConnectToSource(shader.CreateOutput("surface", Sdf.ValueTypeNames.Token))
        colour = np.array(data["color"][:3]) * (0.24 if "texture" in data else 1.0)
        glow = np.array(data["emission"])
        if key in PLATES:
            colour *= 0.11
            name, uv = plate(folder, key, item.points)
            tiles.add(name)
            st = UsdShade.Shader.Define(stage, destination.AppendChild("UV"))
            st.CreateIdAttr("UsdPrimvarReader_float2")
            st.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("st")
            channel(
                shader,
                "TransmittedLight",
                "emissiveColor",
                name,
                "sRGB",
                st.CreateOutput("result", Sdf.ValueTypeNames.Float2),
            )
        else:
            if glow.max() > 0:
                colour *= 0.37
                glow = glow / (1.0 + 0.94 * glow.max())
            shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(tuple(glow.tolist()))
        shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(tuple(colour.tolist()))
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(data["roughness"])
        metal = 0.83 if key in ("gold", "bronze", "iron", "silver") else 0.0
        shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metal)
    if uv is not None:
        reader = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar(
            "st", Sdf.ValueTypeNames.TexCoord2fArray, UsdGeom.Tokens.vertex
        )
        reader.Set(Vt.Vec2fArray.FromNumpy(uv))
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(surface)


def write_atlas(profile, source, layers, illumination, regions, motion):
    site = profile.site
    if not site.sky_from:
        # The existing eight stages remain the authoritative survey.
        return
    name = profile.name
    output = regions / (name + ".usdc")
    stage = Usd.Stage.CreateNew(str(output))
    root = UsdGeom.Xform.Define(stage, "/Landmarks")
    stage.SetDefaultPrim(root.GetPrim())
    UsdGeom.Scope.Define(stage, "/Surfaces")
    UsdGeom.SetStageUpAxis(stage, "Y")
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    tiles, library = set(), {}
    for item in layers:
        leaf = item.material["name"]
        if item.track is not None:
            leaf = f"Sequence_{item.track:02d}_{leaf}"
        elif item.anchor:
            leaf = item.anchor + "_" + leaf
        mesh = UsdGeom.Mesh.Define(stage, "/Landmarks/" + leaf)
        mesh.CreateSubdivisionSchemeAttr("none")
        mesh.CreateDoubleSidedAttr(True)
        if item.track is not None:
            limits = motion["tracks"][item.track].get("appearance")
            if limits and not limits[0] <= motion["still"] / motion["fps"] <= limits[-1]:
                mesh.CreateVisibilityAttr(UsdGeom.Tokens.invisible)
        if (
            item.material["journeySurface"] == "worldRing"
            and motion["still"] / motion["fps"] < item.points[:, 4].min()
        ):
            mesh.CreateVisibilityAttr(UsdGeom.Tokens.invisible)
        values = item.points
        position = values[:, :3].copy()
        if item.anchor == "speaker":
            position += (-3.79, 2.16, -4.36)
        elif item.anchor == "escort":
            position += (0.0, profile.elevation(-14.0), 14.0)
        mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(position))
        mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(values[:, 6:9].copy()))
        mesh.SetNormalsInterpolation("vertex")
        mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(item.indices), 3, dtype="i")))
        mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(item.indices.ravel().astype("i")))
        shading(stage, item, mesh, library, tiles, regions / "Surfaces")
    stage.GetRootLayer().customLayerData = {"sourceSHA256": digest(source)}
    stage.GetRootLayer().Save()

    sky = name + ".sky.png"
    shutil.copyfile(ATLAS / (site.sky_from + ".sky.png"), regions / sky)
    eye = BASIS @ np.asarray(site.eye)

    def importance(lamp):
        return lamp[3] / (6.0 + np.linalg.norm(eye - lamp[:3]))

    scheme = site.light
    peak = max(scheme.key)
    positions = illumination["lamps"]
    colours = illumination.get("lampColors", [scheme.lamps] * len(positions))
    ranked = sorted(zip(positions, colours, strict=True), key=lambda pair: importance(pair[0]), reverse=True)
    lamps = [dict(position=p[:3], color=tint, power=p[3] * 32) for p, tint in ranked[:6]]
    shot = dict(
        eye=eye.tolist(),
        aim=(BASIS @ np.asarray(site.aim)).tolist(),
        lens=site.lens,
        far=1900,
        fog=0.94 / scheme.extinction,
        sun=illumination["sun"],
        sunColor=[v / peak for v in scheme.key],
        sunPower=peak * 1.43,
        lamps=lamps,
        horizon=scheme.air,
        sky=sky,
        tiles=sorted(tiles),
    )
    (regions / (name + ".json")).write_text(json.dumps(shot, indent=2, allow_nan=False) + "\n")
