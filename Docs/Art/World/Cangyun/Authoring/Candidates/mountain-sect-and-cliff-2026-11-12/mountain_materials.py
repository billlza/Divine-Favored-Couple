"""Materials shared by Qingyun and Jiange."""

from landscape import surface
from surface_scans import BARK, CLIFF, EARTH, LEDGE, MASONRY, ROOF_UV, SLATE, STONE, TIMBER, TIMBER_UV, photograph_material


def material_set():
    result = {
        "ground": photograph_material(surface("Leaf litter and mountain soil", (.12, .15, .10), .87),
                                      EARTH, (2.5, 2.5, 2.5), (.77, .84, .70), .66, .066, (.63, .96),
                                      vertex_color="TerrainTint"),
        "cliff": photograph_material(surface("Fractured mountain stone", (.16, .17, .17), .82),
                                     CLIFF, (10.2, 10.2, 12.4), (.207, .251, .298), .28, .24, (.57, .93),
                                     warp=2.15, vertex_color="RockTint", moss_scale=.47),
        "ledge": photograph_material(surface("Mossy exposed rock", (.12, .13, .11), .86),
                                     LEDGE, (3.5, 3.5, 4.7), (.73, .87, 1.06), .41, .18, (.62, .96),
                                     moss_scale=.69),
        "masonry": photograph_material(surface("Mortared mountain stone", (.16, .15, .13), .85),
                                       MASONRY, (1.9, 1.9, 2.40), (.64, .72, .79), .45, .058, (.60, .93),
                                       moss_scale=1.17),
        "stone": photograph_material(surface("Dressed limestone", (.20, .22, .22), .82),
                                     STONE, (1.28, 1.28, 1.28), (.90, 1.01, 1.17), .42, .030, (.51, .94),
                                     moss_scale=3.1),
        "wood": photograph_material(surface("Weathered red timber", (.17, .06, .04), .63),
                                    TIMBER, (.53, 1.28, 1), (.81, .39, .27), .66, .013, (.46, .81),
                                    uv_name=TIMBER_UV),
        "oldwood": photograph_material(surface("Weathered untreated timber", (.12, .078, .048), .75),
                                       TIMBER, (.52, 1.35, 1), (.70, .61, .51), .82, .020, (.56, .90),
                                       uv_name=TIMBER_UV),
        "eave": photograph_material(surface("Blue grey celadon tiles", (.061, .085, .108), .46),
                                    STONE, (.64, .64, .81), (.30, .39, .58), .23, .014, (.35, .70)),
        "roof": photograph_material(surface("Hand split slate roof", (.088, .095, .095), .72),
                                    SLATE, (2.83, 2.55, 1), (.87, .95, 1.01), .37, .078, (.56, .86),
                                    uv_name=ROOF_UV),
        "paper":surface("Oiled lantern paper",(.71,.34,.10),.47),
        "earth": photograph_material(surface("Damp cultivated soil", (.090, .058, .031), .91),
                                     EARTH, (1.28, 1.28, 1.28), (.64, .58, .50), .75, .053, (.59, .94)),
        "bark": photograph_material(surface("Fissured pine bark", (.11, .089, .071), .82),
                                    BARK, (1.08, 1.08, 1.64), (.88, .94, .97), .69, .14, (.54, .93)),
    }
    ink = result["paper"].node_tree.nodes["Principled BSDF"]
    ink.inputs["Emission Color"].default_value = (1,.39,.12,1)
    ink.inputs["Emission Strength"].default_value = 2.6
    for i, c in enumerate(((.026,.065,.039),(.052,.113,.060),(.100,.164,.077))):
        result[f"pine{i}"] = surface(f"Pine needles {i+1}",c,.82)
    result["flagstones"] = [
        photograph_material(surface(f"Weathered flagstone {i + 1}", (.18, .20, .22), .81),
                            STONE, (1.12, 1.12, 1.12), gain, .42, .032, (.49, .95), moss_scale=3.0)
        for i, gain in enumerate(((.83, .94, 1.12), (1.09, 1.16, 1.32), (.74, .85, 1.02), (.95, 1.00, 1.12)))
    ]
    photograph_material(result["ground"], LEDGE, (4.2, 4.2, 6.9), (.82, .90, .94), .78, .28, (.61, .96),
                        warp=1.7, vertex_color="TerrainTint", layer="Exposed rock")
    return result
