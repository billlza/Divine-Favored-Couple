"""Local materials. The atlas and the walks reuse scans already in the game."""

from dataclasses import dataclass, replace
from os.path import relpath

from book import MODELS, WALK

import bpy

# Albedo, packed tangent slope + roughness, repeat distance in metres
SCANS = {
    "portrait": ("pingxi_portraits_diff_1k.jpg", "pingxi_portraits_1mm_surface.png", 1.0),
    "wood": ("rough_wood_diff_2k.jpg", "rough_wood_35mm_surface.png", 2.6),
    "bark": ("chinese_cedar_bark_diff_2k.jpg", "chinese_cedar_bark_150mm_surface.png", 1.84),
    "stone": ("rock_01_diff_2k.jpg", "rock_01_27mm_surface.png", 2.4),
    "rock": ("rock_01_diff_2k.jpg", "rock_01_217mm_surface.png", 4.2),
    "mortar": ("granite_wall_diff_2k.jpg", "granite_wall_74mm_surface.png", 3.1),
    "plaster": ("worn_plaster_wall_diff_2k.jpg", "worn_plaster_wall_54mm_surface.png", 2.5),
    "iron": ("pingxi_iron_glaze_diff_1k.jpg", "pingxi_iron_glaze_1mm_surface.png", 0.65),
    "paving": ("pingxi_paving_diff_2k.jpg", "pingxi_paving_24mm_surface.png", 1.47),
    "soil": ("brown_mud_leaves_01_diff_2k.jpg", "brown_mud_leaves_01_38mm_surface.png", 2.8),
    "fabric": ("hessian_380_diff_1k.jpg", "hessian_380_1mm_surface.png", 0.42),
}


@dataclass(frozen=True)
class Surface:
    pigment: tuple[float, float, float]
    scan: str = ""
    roughness: float = 0.76
    finish: str = "matter"
    emission: tuple[float, float, float] = (0, 0, 0)
    saturation: float = 1.0


PALETTE = {
    "limestone": Surface((1.0, 1.0, 1.0), roughness=0.78),
    "flagstone1": Surface((1.0, 1.0, 1.0), roughness=0.68),
    "flagstone2": Surface((1.0, 1.0, 1.0), roughness=0.68),
    "flagstone3": Surface((1.0, 1.0, 1.0), roughness=0.68),
    "flagstone4": Surface((1.0, 1.0, 1.0), roughness=0.68),
    "crushed": Surface((0.27, 0.26, 0.22), roughness=0.79, finish="burst"),
    "avenueGlass": Surface((.043,.113,.17),roughness=.153, finish="movingGlass"),
    "asphalt": Surface((.201,.194,.187),"stone",.94),
    "tyre": Surface((.013,.014,.019),roughness=.817),
    "cobalt": Surface((.01,.076,.171),roughness=.216, finish="polished"),
    "wine": Surface((.416,.047,.028),roughness=.267, finish="polished"),
    "oyster": Surface((.67,.711,.741),roughness=.219, finish="polished"),
    "spruceCar": Surface((.017,.179,.146),roughness=.217, finish="polished"),
    "questBlade": Surface((.389,.61,.739),roughness=.211,finish="cloudSteel",emission=(.672,1.37,1.69)),
    "returningCloud": Surface((.276,.33,.377),roughness=.934,finish="riverMist"),
    "plum": Surface((0.313, 0.067, 0.073), roughness=0.48),
    "tanned": Surface((0.442, 0.222, 0.138), roughness=0.63),
    "hazel": Surface((0.048, 0.022, 0.014), roughness=0.2),
    "brocade": Surface((0.34, 0.373, 0.417), roughness=0.51),
    "plasterwork": Surface((0.711, 0.674, 0.584), roughness=0.71),
    "wet": Surface((0.39, 0.419, 0.513), "stone", 0.294, "polished"),
    "redFelt": Surface((0.53, 0.037, 0.048), "fabric", 0.811),
    "walnut": Surface((0.371, 0.179, 0.117), "wood", 0.41),
    "paperLight": Surface((0.587, 0.471, 0.316), "fabric", 0.86, emission=(0.531, 0.367, 0.174)),
    "aether": Surface((0.144, 0.898, 0.739), roughness=0.213, emission=(0.136, 1.921, 1.511)),
    "waxed": Surface((0.66, 0.53, 0.61), "wood", 0.24, "polished"),
    "shell": Surface((0.774, 0.496, 0.289), roughness=0.367),
    "chestnut": Surface((0.386, 0.158, 0.062), roughness=0.43),
    "creamShell": Surface((0.928, 0.746, 0.539), roughness=0.328),
    "broth": Surface((0.274, 0.117, 0.023), roughness=0.161, finish="polished"),
    "ceramic": Surface((0.729, 0.748, 0.771), "stone", 0.381),
    "neon": Surface((0.931, 0.093, 0.312), roughness=0.221, emission=(2.948, 0.031, 0.329)),
    "laserBlue": Surface((0.093, 0.574, 0.891), roughness=0.31, emission=(0.071, 0.718, 2.114)),
    "cement": Surface((0.198, 0.221, 0.243), roughness=0.81),
    "wornWall": Surface((0.471, 0.527, 0.582), "plaster", 0.76),
    "floorPaint": Surface((0.63, 0.31, 0.056), roughness=0.817),
    "wornFloor": Surface((0.41, 0.433, 0.457), "stone", 0.543, "polished"),
    "carpetTile": Surface((0.253, 0.314, 0.36), "fabric", 0.82),
    "concrete": Surface((0.377, 0.394, 0.412), roughness=0.66),
    "chitin": Surface((0.074, 0.067, 0.083), roughness=0.216, finish="polished"),
    "shellBlack": Surface((0.013, 0.019, 0.042), roughness=0.337),
    "panel": Surface((0.628, 0.611, 0.512), roughness=0.69),
    "nightWool": Surface((.081, .089, .112), "fabric", .792, saturation=.034),
    "tailoredWool": Surface((0.143,0.158,0.239), "fabric",0.827,saturation=.116),
    "vinyl": Surface((0.074, 0.081, 0.097), roughness=0.41),
    "carton": Surface((0.411, 0.251, 0.124), roughness=0.92),
    "fibre": Surface((0.269, 0.332, 0.339), "fabric", 0.74),
    "slateGlass": Surface((0.029, 0.053, 0.079), roughness=0.137),
    "studio": Surface((0.778, 0.692, 0.523), roughness=0.24, emission=(1.47, 0.941, 0.541)),
    "office": Surface((0.533, 0.698, 0.93), roughness=0.23, emission=(0.594, 0.824, 1.287)),
    "lapis": Surface((0.021, 0.114, 0.319), roughness=0.41),
    "velvet": Surface((0.314, 0.006, 0.014), roughness=0.73),
    "vermillion": Surface((0.70, 0.018, 0.008), roughness=0.49),
    "warmred": Surface((0.572, 0.049, 0.036), roughness=0.63),
    "karmaBed": Surface((0.354, 0.011, 0.025), roughness=0.195, finish="karmaSea"),
    "scarletBud": Surface(
        (0.683, 0.024, 0.034), roughness=0.34, finish="carminePetal", emission=(0.521, 0.019, 0.009)
    ),
    "karmaSpire": Surface((0.731, 0.117, 0.028), finish="karmaFlame", emission=(1.584, 0.183, 0.026)),
    "obsidian": Surface((0.124, 0.162, 0.219), "stone", 0.271),
    "midnight": Surface((0.144, 0.135, 0.159), "mortar", 0.38),
    "enamel": Surface((0.698, 0.811, 0.872), roughness=0.169, finish="alloy"),
    "luminous": Surface((0.468, 0.483, 0.603), roughness=0.31, finish="rune", emission=(0.469, 0.743, 1.106)),
    "dragon": Surface((0.128, 0.368, 0.359), "rock", 0.461, "claw"),
    "scale": Surface((0.087, 0.192, 0.236), roughness=0.31, finish="claw"),
    "talon": Surface((0.741, 0.636, 0.458), roughness=0.21, finish="claw"),
    "ward": Surface((0.168, 0.339, 0.423), finish="canopy", emission=(0.654, 1.671, 2.78)),
    "masonry": Surface((0.277, 0.379, 0.392), roughness=0.43, finish="collapse"),
    "warningWire": Surface((0.021, 0.207, 0.413), finish="watchWard", emission=(0.31, 1.67, 2.97)),
    # Bleaching removes the strong amber dye from the hessian scan.
    # Preserve the local relief and the measured variation in luminance.
    "riverFlax": Surface((.62,1.467,1.891), "fabric", .71, saturation=.034),
    "iceSilk": Surface((2.13,2.334,2.393), "fabric", .56, saturation=.041),
    "sectSilk": Surface((.259,.502,.781),"fabric",.614,saturation=.118),
    "seaThread": Surface((.091,.29,.427), "fabric", .63, saturation=.067),
    "keeperSilk": Surface((.181,.298,.463),"fabric",.502,saturation=.073),
    "hornNail": Surface((.623,.346,.211), roughness=.316),
    "throat": Surface((.034,.006,.004), roughness=.932),
    "tongue": Surface((.194,.037,.033), roughness=.681),
    "incisor": Surface((.442,.389,.361), roughness=.473),
    "rosePellet": Surface((.973,.179,.307), roughness=.322, emission=(.091,.007,.011)),
    "pearlGlaze": Surface((.709,.826,.869), roughness=.163, finish="polished"),
    "porcelain": Surface((.021,.072,.091), roughness=.191, finish="polished"),
    "powder": Surface((.54,.617,.641), roughness=.387, finish="polished"),
    "oldLinen": Surface((.794,.738,.671),"fabric",.889,saturation=.17),
    "fadedIndigo": Surface((.17,.259,.306),"fabric",.87,saturation=.058),
    "moonFlax": Surface((0.471, 0.619, 0.783), "fabric", 0.81),
    "sandFlax": Surface((0.793, 0.587, 0.351), "fabric", 0.81),
    "cheer": Surface((0.26, 0.117, 0.071), finish="cheer"),
    "fingerLight": Surface((0.37, 0.817, 0.763), finish="fingerLight", emission=(1.147, 2.39, 2.216)),
    "cinnabar": Surface((0.399, 0.037, 0.036), "rock", 0.713, "cinnabar"),
    "oath": Surface((0.819, 0.041, 0.021), roughness=0.32, finish="oath", emission=(2.39, 0.077, 0.013)),
    "cinder": Surface((0.298, 0.148, 0.124), "rock", 0.67),
    "bone": Surface((0.389, 0.264, 0.148), roughness=0.469),
    "membrane": Surface((0.179, 0.014, 0.017), roughness=0.631),
    "thunder": Surface((0.476, 0.169, 0.002), finish="iris", emission=(2.765, 1.171, 0.126)),
    "foam": Surface((0.691, 0.812, 0.879), roughness=0.361),
    "testStone": Surface((0.071, 0.218, 0.199), roughness=0.136, finish="assay", emission=(0.096, 0.871, 0.947)),
    "ink": Surface((0.019, 0.024, 0.027), roughness=0.47),
    "coal": Surface((0.245, 0.277, 0.316), "rock"),
    "panacea": Surface((.517,.067,.024),roughness=.211,finish="polished"),
    "pillVein": Surface((.911,.591,.164),roughness=.334,finish="polished"),
    "jade": Surface((0.022, 0.236, 0.191), roughness=0.22),
    "bronze": Surface((0.36, 0.186, 0.044), roughness=0.31, finish="alloy"),
    "gold": Surface((0.72, 0.452, 0.114), roughness=0.19, finish="alloy"),
    "silver": Surface((0.48, 0.565, 0.60), roughness=0.18, finish="alloy"),
    "verdigris": Surface((0.037, 0.151, 0.134), roughness=0.57, finish="alloy"),
    "iron": Surface((0.65, 0.68, 0.72), "iron", 0.36),
    "emberwood": Surface((0.771, 0.261, 0.124), "wood", 0.49),
    "cedar": Surface((0.94, 0.71, 0.52), "wood"),
    "elm": Surface((0.53, 0.42, 0.356), "wood"),
    "ebony": Surface((0.26, 0.209, 0.214), "wood"),
    "culm": Surface((.157, .291, .059), "wood", .419),
    "culmNode": Surface((.283, .316, .119), roughness=.573),
    "bark": Surface((0.64, 0.52, 0.453), "bark"),
    "lacquer": Surface((1.1, 0.106, 0.063), "wood", 0.32),
    "tile": Surface((0.17, 0.233, 0.27), "stone", 0.46),
    "celadon": Surface((0.12, 0.38, 0.318), "stone", 0.33),
    "ochre": Surface((0.882, 0.267, 0.074), "stone"),
    "putty": Surface((0.82, 0.77, 0.656), "plaster"),
    "kilnBrick": Surface((.891,.371,.211), "stone",.87),
    "kilnLoess": Surface((1.149,.761,.492),"stone",.927),
    "kilnMarl": Surface((.863,.716,.437),"rock",.869),
    "kilnClay": Surface((.821,.524,.357),"rock",.819),
    "kilnSmoke": Surface((.094,.067,.056),"stone",.866),
    "kilnBank": Surface((1.181,.793,.493),"rock",.874),
    "kilnDust": Surface((1.873,1.651,1.573),"soil",.91),
    "brick": Surface((0.91, 0.997, 1.11), "mortar"),
    "jet": Surface((0.46, 0.52, 0.61), "mortar"),
    "shale": Surface((0.57, 0.692, 0.751), "rock"),
    "rock": Surface((0.82, 0.856, 0.811), "rock"),
    "moss": Surface((0.46, 0.62, 0.31), "rock"),
    "featherInk": Surface((.016,.021,.039),roughness=.317),
    "wingBlue": Surface((.048,.078,.144),roughness=.326),
    "night": Surface((.033,.047,.089), roughness=.469),
    "bloodIris": Surface((.691,.098,.061),roughness=.211,emission=(1.983,.119,.052)),
    "ghostHem": Surface((.046, .016, .038), roughness=.67, finish="ghostHem", emission=(.097, .013, .051)),
    "swordTrace": Surface((.569, .833, .994), roughness=.194, finish="swordTrace", emission=(2.041, 5.217, 8.33)),
    "strikeCold": Surface((.479, .768, .959), roughness=.127, finish="lantern", emission=(4.87, 8.49, 12.38)),
    "strikeGold": Surface((1,.612,.146),roughness=.186,finish="lantern",emission=(12.6,4.65,.51)),
    "sealBlue": Surface((.27,.496,.71),roughness=.41,finish="rune",emission=(.23,.789,1.393)),
    "afterglow": Surface((.247,.373,.49),roughness=.312,emission=(.29,.543,.713)),
    "blackSteel": Surface((.024,.033,.049),roughness=.123,finish="alloy"),
    "blade": Surface((0.208, 0.289, 0.361), roughness=0.197, finish="alloy"),
    "edge": Surface((0.232, 0.498, 0.654), roughness=0.147, finish="rune", emission=(0.12, 0.42, 0.559)),
    "shingle": Surface((0.817, 0.83, 0.796), "stone", 0.721),
    "pale": Surface((0.94, 0.956, 0.915), "stone", 0.668),
    "quartz": Surface((0.897, 0.926, 0.931), "stone", 0.69),
    "ridge": Surface((0.636, 0.703, 0.722), "rock", 0.834, "mountain"),
    "alpine": Surface((0.771, 0.848, 0.865), "rock", 0.867, "alpine"),
    "basalt": Surface((0.313, 0.338, 0.364), "rock", 0.656, "basalt"),
    "stone": Surface((1.11, 1.048, 0.887), "stone"),
    "grey": Surface((0.79, 0.826, 0.847), "paving"),
    "old": Surface((0.68, 0.648, 0.609), "paving"),
    "white": Surface((1.396, 1.41, 1.41), "paving"),
    "sand": Surface((1.06, 0.91, 0.67), "paving"),
    "snowStone": Surface((1.0, 1.0, 1.0), roughness=0.838, finish="snow"),
    "frostStone": Surface((0.891, 0.939, 1.0), roughness=0.65),
    "keystone": Surface((0.784, 0.77, 0.668), "stone", 0.691, "rebuild"),
    "glyph": Surface((0.569, 0.296, 0.085), roughness=0.354, finish="seal", emission=(2.48, 1.07, 0.119)),
    "aureole": Surface((0.671, 0.313, 0.065), roughness=0.225, finish="trace", emission=(3.27, 1.57, 0.326)),
    "snow": Surface((0.83, 1.064, 1.27), "plaster", 0.93, "snow"),
    "cornSnow": Surface((0.787, 0.907, 0.977), roughness=0.711, finish="drift"),
    "handsetGlass": Surface((.117,.129,.143),roughness=.178,finish="handsetGlass"),
    "portraitGlass": Surface((0.327, 0.416, 0.571), roughness=0.16, finish="portraitGlass"),
    "celadonLeaf": Surface((.081,.391,.286),roughness=.473,finish="foliage"),
    "jadeTip": Surface((.117,.521,.467),roughness=.386,finish="foliage"),
    "jadeLine": Surface((.391,.831,.496),roughness=.529),
    "dew": Surface((.187,.584,.694),roughness=.127,finish="polished"),
    "milkBell": Surface((.814,.961,.951), roughness=.427,emission=(.007,.033,.057)),
    "paperWall": Surface((.841,.793,.661), "plaster", .75, saturation=.073),
    "tideWeave": Surface((.361,.687,.643),"fabric",.473,finish="fittedSilk",saturation=.061),
    "mistSilk": Surface((.361,.687,.643), roughness=.414,finish="silk"),
    "brassThread": Surface((.637,.479,.258), roughness=.394,finish="alloy"),
    "inlaidWood": Surface((.193,.431,.391), "wood", .539, saturation=.164),
    "rug": Surface((.137,.417,.433), "fabric", .79, saturation=.137),
    "inlaidCloth": Surface((.237,.564,.554), "fabric", .538, saturation=.191),
    "letterPaper": Surface((.976,.899,.77), roughness=.822),
    "oracleGlass": Surface((.104,.149,.163),roughness=.151,finish="oracleGlass"),
    "bronzeGlass": Surface((.487,.332,.136), roughness=.187, finish="bronzeGlass"),
    "livingGlass": Surface((0.117, 0.37, 0.591), roughness=0.16, finish="livingGlass"),
    "ice": Surface((0.256, 0.56, 0.71), roughness=0.176),
    "earth": Surface((1.04, 0.97, 0.889), "soil"),
    "fern": Surface((0.501, 0.88, 0.339), "soil"),
    "hemp": Surface((1.18, 1.06, 0.98), "fabric"),
    "rigSail": Surface((1.05, 1.02, 0.971), "fabric", 0.693, "windSail"),
    "reefSail": Surface((0.277, 0.61, 0.71), "fabric", 0.781, "windSail"),
    "cloudSea": Surface((0.726, 0.801, 0.868), roughness=0.76, finish="cloudDeck"),
    "ochreFur": Surface((0.437, 0.167, 0.041), roughness=0.784, finish="pelt"),
    "ivoryFur": Surface((0.869, 0.733, 0.541), roughness=0.854, finish="pelt"),
    "blushFur": Surface((0.473, 0.134, 0.124), roughness=0.534),
    "prey": Surface((0.314, 0.103, 0.071), roughness=0.631, finish="swallowed"),
    "spine": Surface((0.516, 0.433, 0.329), roughness=0.261, finish="swallowed"),
    "cellLight": Surface((0.131, 0.059, 0.034), roughness=0.53, emission=(0.276, 0.066, 0.034)),
    "nightEye": Surface((0.769, 0.137, 0.076), roughness=0.213, finish="swallowed", emission=(1.617, 0.091, 0.032)),
    "wraith": Surface((0.019, 0.011, 0.027), roughness=0.51),
    "sable": Surface((0.016, 0.021, 0.034), roughness=0.583, finish="pelt"),
    "slateFur": Surface((0.049, 0.067, 0.087), roughness=0.617, finish="pelt"),
    "stripe": Surface((0.024, 0.018, 0.011), roughness=0.712, finish="pelt"),
    "irisAmber": Surface((0.813, 0.452, 0.036), roughness=0.19, emission=(0.139, 0.063, 0.001)),
    "whaleback": Surface((0.046, 0.098, 0.139), roughness=0.193),
    "ventral": Surface((0.371, 0.46, 0.493), roughness=0.313),
    "sucker": Surface((0.56, 0.364, 0.343), roughness=0.274),
    "tentacle": Surface((0.289, 0.059, 0.048), roughness=0.203),
    "cascade": Surface((0.433, 0.571, 0.686), roughness=0.276, finish="cascade", emission=(0.449, 0.717, 0.876)),
    "thirdRing": Surface((0.156, 0.414, 0.331), roughness=0.39, finish="worldRing", emission=(0.319, 2.41, 1.551)),
    "cloudTrace": Surface(
        (0.591, 0.668, 0.811), roughness=0.496, finish="cloudTrace", emission=(0.636, 1.49, 1.963)
    ),
    "flightQuill": Surface((0.948, 0.924, 0.862), roughness=0.69, finish="glider"),
    "flightTail": Surface((0.033, 0.037, 0.046), roughness=0.589, finish="glider"),
    "flightBeak": Surface((0.439, 0.243, 0.089), roughness=0.317, finish="glider"),
    "flightCap": Surface((0.619, 0.017, 0.014), finish="glider"),
    "craneWing": Surface((0.966, 0.96, 0.941), roughness=0.691),
    "wave": Surface((0.031, 0.131, 0.173), roughness=0.186, finish="stormSea"),
    "poolSpray": Surface((0.76, 0.88, 0.84), roughness=0.42, finish="spindrift"),
    "whitecap": Surface((0.714, 0.798, 0.837), roughness=0.303, finish="sprayFoam"),
    "downpour": Surface((0.57, 0.671, 0.74), finish="squall"),
    "aegis": Surface((0.177, 0.491, 0.764), finish="bulwark", emission=(0.137, 1.321, 1.877)),
    "ocean": Surface((0.026, 0.10, 0.136), roughness=0.1, finish="water"),
    "pond": Surface((0.026, 0.133, 0.109), roughness=0.126, finish="water"),
    "pine": Surface((0.034, 0.086, 0.052), finish="foliage"),
    "snowNeedles": Surface((0.457, 0.552, 0.716), roughness=0.88, finish="foliage"),
    "spruce": Surface((0.034, 0.108, 0.084), finish="foliage"),
    "willowSprig": Surface((0.083, 0.15, 0.043), finish="foliage"),
    "mapleSprig": Surface((0.37, 0.13, 0.041), finish="foliage"),
    "reed": Surface((0.178, 0.224, 0.061), finish="foliage"),
    "willow": Surface((0.089, 0.206, 0.068), finish="foliage"),
    "autumn": Surface((0.558, 0.119, 0.029), finish="foliage"),
    "wheat": Surface((0.68, 0.4, 0.079), finish="foliage"),
    "pinkSilk": Surface((0.92, 0.442, 0.519), roughness=0.58, finish="foliage"),
    "pinkSnow": Surface((0.987, 0.721, 0.697), roughness=0.64, finish="foliage"),
    "pollen": Surface((0.817, 0.433, 0.071), roughness=0.472, finish="foliage"),
    "bud": Surface((0.78, 0.269, 0.188), finish="foliage"),
    "blush": Surface((0.95, 0.541, 0.501), finish="foliage"),
    "lotus": Surface((0.84, 0.33, 0.46), finish="foliage"),
    "linen": Surface((0.63, 0.614, 0.517), roughness=0.54),
    "pearl": Surface((0.85, 0.8, 0.71), roughness=0.26),
    "reader": Surface((1.127, 1.119, 1.14), "portrait", 0.617),
    "irisGlaze": Surface((.37,.241,.173),roughness=.097,finish="irisGlaze"),
    "eyeStone": Surface((0.441, 0.336, 0.271), roughness=0.172, finish="polished"),
    "silkHem": Surface((1.539, 1.353, 1.126), "fabric", 0.511),
    "turquoise": Surface((0.163, 0.614, 0.591), "fabric", 0.439),
    "skin": Surface((0.647, 0.38, 0.236), roughness=0.57),
    "inkHair": Surface((.021,.016,.015),roughness=.453,finish="fineHair"),
    "tawnyHair": Surface((.067,.043,.028),roughness=.497,finish="fineHair"),
    "ashHair": Surface((.059,.039,.031), roughness=.594),
    "hair": Surface((0.023, 0.017, 0.014), roughness=0.41),
    "mulberry": Surface((0.151, 0.042, 0.068), roughness=0.63),
    "tornBlue": Surface((0.039, 0.061, 0.119), roughness=0.78, finish="flags"),
    "indigo": Surface((0.05, 0.068, 0.141), roughness=0.59),
    "cerise": Surface((0.48, 0.014, 0.014), roughness=0.48),
    "peacockCloth": Surface((0.039, 0.421, 0.853), "fabric", 0.573),
    "deepBand": Surface((0.016, 0.109, 0.209), "fabric", 0.617),
    "teal": Surface((0.023, 0.123, 0.143), roughness=0.49),
    "sienna": Surface((0.29, 0.095, 0.034)),
    "banner": Surface((0.049, 0.184, 0.198), finish="flags"),
    "silkBraid": Surface((0.547, 0.113, 0.022), roughness=0.42, finish="silk"),
    "satin": Surface((0.662, 0.022, 0.021), roughness=0.42, finish="silk"),
    "sash": Surface((0.551, 0.017, 0.019), roughness=0.34, finish="ribbons"),
    "scroll": Surface((0.88, 0.69, 0.398), finish="flags"),
    "saffron": Surface((0.761, 0.412, 0.073), finish="flags"),
    "lamp": Surface((0.89, 0.41, 0.092), finish="lantern", emission=(2.9, 1.026, 0.209)),
    "redlamp": Surface((0.58, 0.024, 0.016), finish="lantern", emission=(1.96, 0.086, 0.027)),
    "searchLens": Surface((.619,.817,.991),roughness=.12,finish="lantern",emission=(6.441,9.127,11.769)),
    "blueglass": Surface((0.098, 0.267, 0.35), roughness=0.22, emission=(0.07, 0.18, 0.28)),
    "amberglass": Surface((0.54, 0.25, 0.089), roughness=0.25, emission=(0.9, 0.423, 0.114)),
    "soul": Surface((0.055, 0.363, 0.419), finish="rune", emission=(0.097, 1.66, 2.451)),
    "gilt": Surface((0.519, 0.237, 0.04), finish="rune", emission=(2.007, 1.081, 0.263)),
    "sulphur": Surface((0.485, 0.038, 0.018), finish="rune", emission=(1.884, 0.114, 0.046)),
    "silverline": Surface((0.415, 0.625, 0.798), finish="rune", emission=(1.392, 2.116, 2.671)),
    "arc": Surface((0.587, 0.274, 0.055), finish="lightning", emission=(5.0, 2.564, 0.43)),
    "flow": Surface((0.087, 0.036, 0.14), finish="vortex", emission=(1.28, 0.322, 2.89)),
    "halo": Surface((0.323, 0.174, 0.044), finish="vortex", emission=(3.27, 1.287, 0.164)),
    "flame": Surface((0.591, 0.137, 0.018), finish="flame", emission=(3.081, 1.024, 0.073)),
    "spray": Surface((0.331, 0.037, 0.014), finish="spray", emission=(2.671, 0.094, 0.104)),
    "eruption": Surface((0.311, 0.009, 0.029), finish="eruption", emission=(3.8, 0.109, 0.26)),
    "magma": Surface((0.122, 0.008, 0.042), finish="lava", emission=(2.66, 0.052, 0.18)),
    "embers": Surface((0.564, 0.201, 0.036), finish="sparks", emission=(3.0, 1.418, 0.185)),
    "flakes": Surface((0.81, 0.87, 0.947), finish="flakes", emission=(0.252, 0.309, 0.43)),
    "charcoal": Surface((0.048, 0.051, 0.061), "rock", 0.854),
    "vitreous": Surface((0.076, 0.124, 0.161), roughness=0.103, finish="alloy"),
    "slag": Surface((0.072, 0.086, 0.123), "stone", 0.156, "polished"),
    "whiteCloth": Surface((0.854, 0.838, 0.793), roughness=0.667),
    "votive": Surface((0.946, 0.233, 0.297), roughness=0.567, finish="condense", emission=(0.447, 0.178, 0.156)),
    "prisonArc": Surface((0.177, 0.539, 0.814), finish="discharge", emission=(0.791, 2.117, 3.017)),
    "divination": Surface((0.376, 0.514, 0.737), finish="divination", emission=(0.61, 1.364, 2.094)),
    "petals": Surface((0.89, 0.35, 0.46), finish="petals"),
    "stars": Surface((0.53, 0.71, 0.99), finish="stars", emission=(2.04, 2.39, 3.05)),
    "debris": Surface((0.38, 0.297, 0.211), "stone", 0.87, "shard"),
    "rift": Surface((0.041, 0.203, 0.24), finish="ring", emission=(0.076, 1.493, 1.85)),
}


# Hinged close-ups keep the same pigments and roughness as the surrounding
# foliage. Their branch animation owns the complete displacement.
for _twig in ("reed", "spruce", "willow", "pollen", "blush", "lotus", "pinkSilk", "pinkSnow"):
    PALETTE["twig_" + _twig] = replace(PALETTE[_twig], finish="matter")


def shader(key):
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    value = PALETTE[key]
    material = bpy.data.materials.new(key)
    material.use_nodes = True
    surface = material.node_tree.nodes["Principled BSDF"]
    material.diffuse_color = (*[min(1, c) for c in value.pigment], 1)
    surface.inputs["Base Color"].default_value = material.diffuse_color
    surface.inputs["Roughness"].default_value = value.roughness
    if value.scan:
        # Store the relative path in the *shipped* Models directory. Authoring
        # may take place under a temporary build root on a different volume.
        name = SCANS[value.scan][0]
        scan = bpy.data.images.get(name)
        if scan is None:
            scan = bpy.data.images.load(str(WALK / name))
            scan.filepath = "//" + relpath(WALK / name, MODELS)
        node = material.node_tree.nodes.new("ShaderNodeTexImage")
        node.location = (-832, 310)
        node.image = scan
        tint = material.node_tree.nodes.new("ShaderNodeMixRGB")
        tint.location = (-422, 310)
        tint.blend_type = "MULTIPLY"
        tint.inputs[0].default_value = 1
        tint.inputs[2].default_value = (*value.pigment, 1.0)
        link = material.node_tree.links.new
        grain = node.outputs["Color"]
        if value.saturation != 1.0:
            node.location = (-1361, 310)
            luminance = material.node_tree.nodes.new("ShaderNodeRGBToBW")
            luminance.location = (-1086, 562)
            bleach = material.node_tree.nodes.new("ShaderNodeMixRGB")
            bleach.location = (-804, 391)
            bleach.inputs[0].default_value = value.saturation
            link(grain, luminance.inputs[0])
            link(luminance.outputs[0], bleach.inputs[1])
            link(grain, bleach.inputs[2])
            grain = bleach.outputs[0]
        link(grain, tint.inputs[1])
        link(tint.outputs[0], surface.inputs["Base Color"])
    if value.finish == "alloy":
        surface.inputs["Metallic"].default_value = 0.83
    if max(value.emission):
        surface.inputs["Emission Strength"].default_value = max(value.emission)
        surface.inputs["Emission Color"].default_value = (*[c / max(value.emission) for c in value.emission], 1)
    material["finish"] = value.finish
    material["scan"] = value.scan
    return material
