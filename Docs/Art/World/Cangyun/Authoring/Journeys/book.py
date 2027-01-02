"""Art direction for the chapter walks, in metres. Blender is Z-up."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[5]
ASSETS = PROJECT / "Sources/DivineFavoredCoupleApp/Resources"
ATLAS = ASSETS / "CangyunAtlas"
WALK = ASSETS / "CangyunWalk"
CONFIG = PROJECT / "Sources/GameKernel/Config"
MODELS = HERE / "Models"

BASIS = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), dtype="f")
AMBER = (1.0, 0.437, 0.121)
BLUE = (0.162, 0.617, 1.0)


@dataclass(frozen=True)
class Atmosphere:
    sky: tuple
    key: tuple
    fill: tuple
    air: tuple
    extinction: float
    lamps: tuple = AMBER


TERRACE = Atmosphere((.93,.976,1.06), (2.83,2.29,1.613), (.624,.746,.917), (.371,.467,.54), .0064)
DAWN = Atmosphere((1.0, 0.99, 0.925), (2.64, 2.12, 1.46), (0.77, 0.79, 0.85), (0.49, 0.56, 0.61), 0.0083)
MOON = Atmosphere((0.45, 0.54, 0.69), (0.51, 0.78, 1.14), (0.32, 0.42, 0.63), (0.129, 0.181, 0.283), 0.011)
CHORUS = Atmosphere(
    (0.051, 0.073, 0.131), (0.137, 0.229, 0.391), (0.077, 0.121, 0.207),
    (0.019, 0.033, 0.071), 0.0217, (0.271, 0.631, 1.071),
)
NIGHT_CITY = Atmosphere(
    (0.157, 0.237, 0.397), (0.347, 0.571, 0.973), (0.137, 0.193, 0.317),
    (0.011, 0.027, 0.069), 0.00597,
)
LAKE = Atmosphere(
    (0.149, 0.261, 0.476), (0.394, 0.813, 1.134), (0.127, 0.199, 0.317),
    (0.013, 0.039, 0.087), 0.0067,
)
HOUR = Atmosphere((0.26, 0.29, 0.51), (0.281, 0.392, 0.59), (0.287, 0.345, 0.518), (0.071, 0.113, 0.191), 0.0091)
FOG = Atmosphere((0.76, 0.81, 0.875), (1.43, 1.64, 1.78), (0.59, 0.69, 0.746), (0.265, 0.341, 0.418), 0.0038, BLUE)
GLACIER = Atmosphere((1.1, 1.12, 1.2), (2.69, 2.42, 2.27), (0.68, 0.87, 0.98), (0.47, 0.562, 0.63), 0.0061)
SILVER = Atmosphere((0.762, 0.91, 1.19), (1.93, 2.3, 3.09), (0.59, 0.71, 0.804), (0.34, 0.419, 0.578), 0.0068, BLUE)
SULPHUR = Atmosphere(
    (0.233, 0.117, 0.235),
    (1.37, 0.68, 0.454),
    (0.54, 0.37, 0.496),
    (0.217, 0.056, 0.108),
    0.012,
    (1.0, 0.111, 0.094),
)
INFERNO = Atmosphere(
    (0.194, 0.077, 0.126), (1.53, 0.717, 0.451), (0.299, 0.239, 0.314),
    (0.161, 0.036, 0.041), 0.0056, (1.0, 0.137, 0.046),
)
SKYLINE = Atmosphere((.779,.849,.93),(2.799,2.29,1.718),(.671,.749,.886),(.289,.397,.497),.0047)
VERDANT = Atmosphere((0.926, 0.96, 0.973), (2.14, 2.42, 2.16), (0.63, 0.82, 0.83), (0.245, 0.403, 0.356), 0.009)
SPRING = Atmosphere((1.28, 1.04, 1.12), (2.89, 2.24, 1.86), (0.95, 0.856, 0.821), (0.594, 0.514, 0.566), 0.0081)


@dataclass(frozen=True)
class Site:
    light: Atmosphere
    focus: tuple
    span: tuple
    # A new district builds its own atlas mesh. Other entries keep their
    # existing atlas panorama and contribute extra pieces to its walking path.
    sky_from: str = ""
    eye: tuple = ()
    aim: tuple = ()
    lens: float = 60.0
    # Z-up vector from the ground to the centre of a visible celestial body.
    luminary: tuple = ()

    def source(self, key):
        return self.sky_from or key


ARCHIVE = Atmosphere(
    (0.42, 0.53, 0.72),
    (0.989, 1.125, 1.407),
    (0.294, 0.329, 0.4),
    (0.16, 0.197, 0.23),
    0.0098,
    (0.728, 0.832, 1.0),
)
BRASS = Atmosphere(
    (0.314, 0.281, 0.234),
    (1.74, 1.074, 0.631),
    (0.487, 0.362, 0.278),
    (0.19, 0.128, 0.08),
    0.0118,
    (1.0, 0.552, 0.141),
)
SQUALL = Atmosphere(
    (0.221, 0.287, 0.382), (0.863, 1.016, 1.374), (0.311, 0.416, 0.548), (0.112, 0.154, 0.185), 0.0152, BLUE
)
PASS = Atmosphere(
    (1.271, .73, .46), (3.747, 1.713, .641), (.617,.693,.87), (.517,.364,.263), .0047
)

DUSK = Atmosphere(
    (0.684, 0.413, 0.294), (2.137, 1.149, 0.713), (0.524, 0.504, 0.526), (0.326, 0.276, 0.219), 0.0136
)

LUOXIA = Atmosphere(
    (1.036, 0.826, 0.854), (2.831, 1.577, 0.927), (0.681, 0.823, 1.094), (0.361, 0.481, 0.651), 0.0067
)
SHRINE = Atmosphere(
    (0.241, 0.364, 0.481), (0.593, 0.731, 1.16), (0.419, 0.49, 0.67), (0.037, 0.074, 0.137), 0.0083, BLUE
)

ARENA = Atmosphere(
    (0.912, 0.732, 0.528), (3.37, 2.58, 1.73), (0.367, 0.422, 0.531), (0.192, 0.211, 0.254), 0.0067
)

# The same valley and the two walks round Yaochi keep their skylines.
BLOOD_CLOUD = Atmosphere(
    (0.359, 0.329, 0.452), (1.607, 0.941, 0.754), (0.361, 0.352, 0.486), (0.159, 0.115, 0.179), 0.0094,
    (1.0, 0.237, 0.158),
)
CINDERS = Atmosphere(
    (0.843, 0.799, 0.724), (2.936, 1.892, 1.171), (0.451, 0.509, 0.591), (0.311, 0.279, 0.273), 0.0079
)
HALO = Atmosphere(
    (0.871, 0.928, 1.097), (2.644, 2.416, 2.184), (0.663, 0.764, 0.891), (0.383, 0.509, 0.573), 0.0104
)

SITES = {
    "soul_bloom": Site(DAWN, (0, 4, 8), (65, 47, 210), "qingyun", (-0.731, -11.314, 7.041), (4.247, -8.113, 6.817), 47),
    "hunt_briefing": Site(SKYLINE, (0, 7, 8), (63, 44, 162), "north_gate", (-.37, 2.71, 6.937), (4.377, 10.914, 6.683), 48),
    "summit_post": Site(FOG, (0, 6, 34), (174, 106, 311), "qingyun", (-2.991, -10.341, 34.741), (5.193, -3.117, 34.437), 55),
    "quiet_reply": Site(TERRACE, (1, 7, 7), (93, 72, 211), "qingyun", (1.391, 2.176, 8.313), (3.817, 6.56, 7.67), 41),
    "array_edge": Site(VERDANT, (3, -2, 18), (89, 95, 238), "jiange", (-1.231, -7.717, 20.93), (4.317, -1.414, 19.79), 57),
    "silent_peak": Site(LAKE, (5, 1, 24), (91, 109, 247), "youdu", (1.187, -4.647, 26.379), (4.427, 1.017, 25.07), 54, luminary=(1., .164, .437)),
    "intercept": Site(HOUR, (1.4, 3, 11), (98, 117, 214), "youdu", (-.863, -3.473, 12.371), (3.337, 1.257, 11.571), 49, luminary=(-1., .163, .131)),
    "dragon_lake": Site(LAKE, (24, 7, 11), (192, 117, 320), "north_gate", (-5.313, -35.14, 17.31), (26.71, 1.317, 15.61), 59),
    "returned_gift": Site(GLACIER, (4, 2, 14), (136, 91, 253), "jiange", (1.667, -2.78, 15.38), (4.391, .44, 15.032), 46, luminary=(-1., .147, .577)),
    "star_chart": Site(LAKE, (5, 0, 24), (113, 91, 219), "north_gate", (1.13, -3.711, 27.713), (4.771, 1.727, 26.27), 56, luminary=(-.531, -.473, .761)),
    "auction": Site(HOUR, (4, 0, 17), (112, 127, 271), "north_gate", (-1.713, -3.713, 19.783), (4.53, .117, 18.717), 53, luminary=(-.97, .117, .611)),
    "spirit_sight": Site(LAKE, (3, 0, 19), (109, 121, 239), "north_gate", (1.317, -.73, 21.113), (4.37, .113, 20.653), 46, luminary=(-.731, -.411, .677)),
    "reversed_rite": Site(LAKE, (4, 0, 15), (103, 113, 237), "north_gate", (1.217, -1.131, 16.797), (5.213, .771, 16.063), 51, luminary=(-.71, -.317, .611)),
    "ember_arm": Site(LAKE, (4, 0, 18), (113, 129, 237), "north_gate", (1.41, -.091, 19.731), (5.57, .713, 19.661), 53, luminary=(-.71, -.317, .611)),
    "osaka_height": Site(HOUR, (4, 0, 74), (157, 151, 299), "north_gate", (1.711, -.611, 76.137), (4.713, .11, 75.871), 51, luminary=(-.417, -.611, .637)),
    "soul_visit": Site(DAWN, (0, 0, 2), (28, 32, 96), "qingyun", (1.371, 11.848, 2.471), (4.33, 15.107, 1.834), 59),
    "pepper_memory": Site(DUSK, (0, 0, 7), (58, 53, 370), "jiange", (0.158, -12.316, 8.346), (3.317, -8.441, 7.535), 67),
    "roving_healers": Site(VERDANT, (0, -3, 6), (73, 62, 384), "wanqing", (0.81, 12.653, 9.317), (3.046, 21.647, 8.49), 68),
    "hidden_errand": Site(DAWN, (0, 1, 6), (57, 51, 371), "qingyun", (0.22, 7.341, 7.83), (4.231, 13.661, 7.291), 68),
    "strange_ingredient": Site(BRASS, (0, 1, 3), (34, 34, 143), "youdu", (0.22, 18.479, 3.121), (-0.656, 22.821, 2.327), 64),
    "jiange_assembly": Site(TERRACE, (0, -2, 6), (76, 65, 412), "jiange", (0, -6.193, 10.738), (0.33, 17.226, 8.574), 72),
    "lost_disciple": Site(SILVER, (0, -3, 8), (67, 55, 356), "wanqing", (-0.61, 7.89, 11.667), (4.119, 14.43, 10.671), 66),
    "sky_trace": Site(SQUALL, (0, 0, 11), (67, 65, 384), "wanqing", (0.314, 11.19, 13.13), (3.579, 15.813, 13.041), 63),
    "phoenix_litter": Site(HALO, (0, 0, 17), (59, 61, 379), "jiange", (-0.517, 12.657, 18.571), (4.513, 16.483, 17.721), 68),
    "lingxi_storm": Site(BLOOD_CLOUD, (0, -3, 5), (64, 54, 447), "wanqing", (-1.7, -9.5, 5.6), (0.4, 21, 7.8), 77),
    "dan_ruins": Site(CINDERS, (0, 1, 8), (64, 57, 393), "qingyun", (0.6, 13.1, 13.2), (-3.2, 27, 10.7), 72),
    "council": Site(TERRACE, (0, 1, 8), (59, 51, 351), "jiange", (0.1, -4, 11.3), (1.7, 20, 9.9), 75),
    "yaochi_garden": Site(HALO, (0, -6, 8), (63, 58, 404), "jiange", (0.2, 4, 16.1), (-0.7, 22.1, 14.4), 76),
    "yaochi_elixir": Site(HALO, (0, -6, 12), (64, 61, 418), "jiange", (-0.3, -6.4, 16.8), (0.1, 13, 14.9), 74),

    "mountain_patrol": Site(VERDANT, (0, -5, 6), (67, 63, 345), "wanqing", (.3, -26.1, 10.54), (.61, -9.37, 8.62), 75),
    "qingyun_duel": Site(DAWN, (0, 0, 11), (46, 41, 226), "qingyun", (-1.47, 4.43, 11.61), (-.41, 16.17, 11.01), 67),
    "tianquan": Site(DAWN, (0, -5, 4), (59, 54, 298), "qingyun", (-1.12, -21.7, 5.71), (0, -6.5, 5.6), 76),
    "ascendant_lodge": Site(ARENA, (0, 2, 7), (52, 47, 299), "jiange", (-1.38, 10.36, 8.958), (.61, 21.66, 7.744), 78),
    "dead_site": Site(ARCHIVE, (0, -4, 4), (58, 48, 243), "youdu", (-1.14, -34, 3.452), (0, -14, 4.712), 74),
    "linchuan": Site(HOUR, (0, 0, 8), (66, 61, 341), "youdu", (-1.66, 6.271, 8.46), (.41, 21.87, 9.13), 73),
    "blood_kiln": Site(ARENA, (0, -5, 4), (49, 41, 292), "wanqing", (-1.838, 5.839, 3.76), (.19, 18.143, 3.5), 70),
    "sect_sendoff": Site(DAWN, (0, -1, 6), (69, 62, 417), "jiange", (0, -11.27, 8.177), (-.37, 14, 8.731), 73),
    "sect_standoff": Site(SILVER, (0,-4,7), (78,66,314), "qingyun", (.4,1.176,10.346), (-2.07,15.612,7.639), 71),
    "rosy_cliff": Site(LUOXIA, (0, -1, 11), (77, 63, 393), "jiange", (.641, 13.54, 13.84), (-.441, 23.01, 12.46), 73),
    "soul_edge": Site(LUOXIA, (1, 1, 10), (93, 71, 231), "jiange", (0.113, -10.67, 12.277), (4.831, -6.77, 12.074), 51),
    "dragon_breath": Site(TERRACE, (0, 7, 11), (78, 65, 193), "qingyun", (0.317, 15.7, 11.23), (5.067, 21.81, 11.06), 55),
    "jade_report": Site(HALO, (0, 7, 13), (67, 58, 214), "jiange", (.13, 9.73, 14.67), (4.87, 13.23, 14.36), 49),
    "ghost_disc": Site(SKYLINE, (0, 3, 6), (75, 57, 197), "north_gate", (-.27, -15.913, 6.83), (4.713, -11.41, 6.513), 49),
    "vacant_court": Site(TERRACE, (0, 5, 5), (73, 64, 218), "north_gate", (-.67, -7.13, 5.63), (4.037, 4.43, 4.947), 48, luminary=(-.871, -.271, .817)),
    "wall_strike": Site(SKYLINE, (0, 3, 5), (59, 56, 188), "north_gate", (.647, -1.271, 6.941), (4.43, 4.17, 6.23), 49),
    "yang_mirror": Site(TERRACE, (0, 4, 18), (69, 59, 217), "jiange", (-.131, -.517, 20.717), (4.21, 4.21, 20.017), 47, luminary=(-.617, -.37, .831)),
    "hidden_sign": Site(TERRACE, (0, 3, 15), (64, 53, 211), "jiange", (-.33, -13.71, 16.871), (4.637, -8.71, 15.93), 49, luminary=(-.71, -.37, .81)),
    "immortal_array": Site(SILVER, (0, 0, 22), (113, 77, 251), "jiange", (2.71, -6.417, 27.317), (7.141, -.37, 22.63), 53, luminary=(.437, -.697, .713)),
    "silent_news": Site(HOUR, (0, 11, 16), (79, 61, 221), "jiange", (1.013, 14.017, 18.731), (4.617, 18.037, 17.617), 47, luminary=(-.71, .27, .37)),
    "closed_city": Site(DAWN, (0, 3, 5), (81, 71, 181), "youdu", (-1.17, 8.711, 6.713), (4.717, 14.131, 6.411), 57, luminary=(-.41, .631, .81)),
    "broken_illusion": Site(DAWN, (1, 4, 5), (92, 63, 188), "youdu", (.171, -17.711, 6.631), (4.881, -13.211, 5.613), 51, luminary=(-.497,.613,.731)),
    "two_lamps": Site(HOUR, (0, 11, 16), (79, 61, 221), "jiange", (1.031, 15.973, 18.513), (4.617, 16.971, 17.511), 51, luminary=(-.697, .313, .37)),
    "jade_boxes": Site(TERRACE, (0, 7, 9), (101, 67, 197), "jiange", (1.171, 4.017, 12.137), (4.771, 6.073, 10.57), 51, luminary=(-.617,-.371,.513)),
    "one_use": Site(HOUR, (0, 6, 16), (93, 71, 235), "youdu", (1.13, 4.073, 15.411), (4.831, 6.417, 14.257), 47, luminary=(-.781, .31, .53)),
    "twin_manuals": Site(SKYLINE, (0, 3, 5), (59, 56, 188), "north_gate", (1.31, 9.937, 6.871), (4.531, 10.391, 6.251), 48),
    "four_patients": Site(TERRACE, (0, 15, 9), (101, 71, 197), "jiange", (1.073, 28.731, 11.87), (4.691, 31.357, 10.517), 52, luminary=(-.617,-.371,.513)),
    "crystal_crossing": Site(HOUR, (0, 39, 13), (127, 93, 257), "youdu", (1.31, 104.513, 20.531), (5.417, 106.137, 19.817), 48, luminary=(-.671,-.317,.54)),
    "yaochi_cell": Site(SHRINE, (0, 4, 3), (32, 32, 141), "youdu", (.47, 14.84, 3.018), (-.36, 22.7, 2.79), 74),
    "sword_tomb": Site(FOG, (0, 2, 5), (63, 49, 314), "jiange", (-1.14, 14.71, 8.61), (1, 30.34, 9.718), 75),
    "yaochi_furnace": Site(BRASS, (0, 2, 3), (32, 32, 127), "youdu", (.46, 12.319, 3.64), (-.38, 20.763, 2.873), 73),
    "lingxi": Site(VERDANT,(0,-3,5),(64,54,447),"wanqing",(-2.51,-18.3,9.66),(1,19,5.41),69),
    "longteng": Site(HOUR,(0,-2,3),(38,29,124),"youdu",(-1.31,10.25,6.74),(0.46,25,5.63),75),
    "spring_witness": Site(DAWN, (0, 4, 13), (89, 69, 244), "jiange", (-.41,9.79,15.127), (4.21,12.73,14.83), 49),
    "two_skies": Site(MOON, (0, 6, 21), (117, 83, 235), "jiange", (1.81,1.73,24.113), (1.73,24.17,32.171), 62, luminary=(.413,.217,.713)),
    "moon_rescue": Site(LAKE, (0, 5, 16), (97, 72, 241), "jiange", (1.671,18.417,18.227), (5.11,13.471,18.613), 53, luminary=(.731,-1.,.431)),
    "held_answer": Site(TERRACE, (0,4,9), (88,81,198), "jiange", (1.319,9.173,11.47), (4.71,13.171,11.091), 53, luminary=(-.697,-.331,.753)),
    "bait_plan": Site(LUOXIA, (0, 9, 17), (81, 71, 213), "jiange", (1.11,11.31,19.217), (4.97,14.37,18.771), 51, luminary=(.57,-.73,.47)),
    "bare_scroll": Site(SHRINE, (0, 5, 8), (89, 81, 159), "youdu", (0.573, 8.21,10.517), (4.81,12.713,9.853), 53, luminary=(.53, -.47, .937)),
    "clear_pool": Site(DAWN,(0,-2,4),(58,44,391),"jiange",(-1.76,11.1,3.14),(0.4,23,2.39),69),
    "spirit_mine": Site(BRASS,(0,-3,5),(64,50,280),"cangbo",(-1.15,11.64,6.51),(1,28,6.2),71),
    "pingxi_flight": Site(DAWN,(0,-7,8),(82,62,470),"wanqing",(-11.7,-45,18.77),(2,19,2.37),72),
    "hunter_house": Site(DAWN,(0,-4,2),(48,36,260),"wanqing",(-1.02,9.14,2.51),(1.97,16,2.07),71),
    "soul_room": Site(BRASS,(0,-2,4),(34,31,132),"youdu",(-1.37,8.77,5.46),(1.21,17,4.36),67),
    "gate_mirror": Site(SQUALL,(0,-1,7),(72,52,313),"north_gate",(0.38,7.51,10.29),(-0.31,18.44,10.16),61),
    "execution_dais": Site(SULPHUR,(0,4,14),(98,77,424),"cangbo",(-3.37,4.24,11.16),(0.2,45,19),73),
    "arena_final": Site(ARENA,(0,6,5),(49,43,165),"qingyun",(0,10.77,6.91),(0,24,4.26),76),
    "night_camp": Site(HOUR,(0,-4,3),(71,55,297),"youdu",(-1.16,-16,5.49),(0.37,12,3.74),71),
    "lotus_sea": Site(INFERNO,(0,4,9),(87,65,379),"cangbo",(-4.78,4.26,12.67),(3.76,36,14.88),69),
    "ascension_desk": Site(SILVER,(0,0,7),(52,41,268),"qingyun",(0.77,12.36,8.19),(-0.34,19.81,7.36),63),
    "century_avenue": Site(SKYLINE,(0,0,7),(86,75,402),"wanqing",(-1.42,-20,3.97),(2,30,11.62),74),
    "shelter": Site(ARCHIVE, (0, -4, 1.76), (25, 22, 85), "youdu", (-0.911, 6.54, 2.191), (0.34, 15.9, 1.821), 68),
    "soul_lamp": Site(DAWN, (0, 11, 3), (79, 53, 178), "jiange", (1.13, 8.417, 4.917), (5.13,13.731,2.537), 53, luminary=(-.331,-.71,.773)),
    "inverted_pool": Site(HALO, (0, 12, 6), (101, 63, 189), "jiange", (1.731, 5.713, 8.717), (4.713,13.117,7.373), 51, luminary=(-.417, .61, .673)),
    "parting_bank": Site(DAWN, (0, 11, 3), (79, 53, 178), "jiange", (8.171, 6.731, 3.971), (5.431,13.111,2.473), 51, luminary=(-.331,-.71,.773)),
    "river_pass": Site(PASS, (0, 39, 17), (133, 119, 284), "jiange", (6.731, 5.137, 13.917), (4.717, 13.17, 13.71), 48, luminary=(.117,.953,.357)),
    "returning_flame": Site(PASS, (21, 17, 17), (168, 127, 218), "jiange", (-2.713, 6.773, 15.117), (7.137, 13.31, 14.13), 43),
    "muted_jade": Site(PASS, (17, 17, 16), (161, 127, 217), "jiange", (1.931, 5.731, 14.517), (4.973, 11.371, 13.471), 39),
    "zhenwu_array": Site(DAWN, (1, 19, 16), (127, 131, 291), "qingyun", (-1.931, 2.93, 19.731), (5.317, 12.317, 16.97), 47),
    "zhenwu": Site(DAWN, (0, 0, 5), (52, 45, 288), "qingyun", (-1, -1, 7.759), (0.41, 16.2, 6.151), 72),
    "needle_light": Site(MOON, (0, 4, 3), (94, 79, 216), "jiange", (2.117, 15.813, 3.417), (4.417, 13.817, 2.617), 44, luminary=(.537,.417,.713)),
    "black_tide": Site(HOUR, (0, 3, 8), (111, 77, 211), "youdu", (-7.831, 3.713, 9.917), (1.731, 16.313, 6.571), 51, luminary=(-.417,-.681,.591)),
    "roof_watch": Site(MOON, (0, 6, 6), (112, 79, 244), "youdu", (4.91, 15.731, 8.731), (1.171, 9.713, 5.917), 54, luminary=(.631,.327,.741)),
    "black_saber": Site(MOON, (2, 4, 9), (123, 83, 227), "youdu", (5.73, 7.73, 3.1), (8.31, 12.27, 1.923), 56, luminary=(-.631, -.327, .741)),
    "scarred_gate": Site(MOON, (0, 4, -14), (142, 67, 261), "youdu", (-3.713, -57.237, 10.171), (3.713, -42.73, 6.213), 66.71, luminary=(-.513, -.67, .791)),
    "qingfeng_visit": Site(ARCHIVE, (0, 7, 0), (93, 55, 193), "youdu", (1.117, 3.73, 7.437), (4.417, 6.631, 6.313), 52.37, luminary=(-.417, -.717, .637)),
    "unfamiliar_jade": Site(SKYLINE, (0, 3, 5), (59, 56, 188), "north_gate", (1.47, 8.11, 6.93), (4.81, 10.27, 6.31), 42.917),
    "night_dispatch": Site(NIGHT_CITY, (0, 19, 0), (394, 117, 393), "youdu", (1.731, -6.913, 30.517), (7.731, -0.831, 31.917), 44.731, luminary=(.531, .829, .257)),
    "street_supper": Site(NIGHT_CITY, (0, 19, 0), (397, 151, 397), "youdu", (0.971, 3.737, 2.417), (4.237, 5.73, 1.417), 41.731, luminary=(.531, .829, .257)),
    "quiet_mirror": Site(TERRACE, (0, -3, 8), (67, 55, 356), "wanqing", (1.413, 12.71, 11.17), (4.13, 15.217, 10.671), 41.713, luminary=(-.717, -.293, .631)),
    "golden_flame": Site(TERRACE, (0, 7, 9), (101, 67, 197), "jiange", (1.171, 4.017, 12.137), (4.837, 6.113, 10.57), 51, luminary=(-.713, -.231, .451)),
    "black_smoke": Site(SKYLINE, (0, 3, 5), (59, 56, 188), "north_gate", (1.39, 8.113, 7.13), (4.37, 10.13, 6.31), 41.731),
    "chorus": Site(CHORUS, (0, 5, 4), (87, 63, 149), "cangbo", (1.371, 2.317, 3.913), (4.61, 6.11, 3.17), 53.731, luminary=(-.713, .213, .271)),
    "elder_warning": Site(TERRACE, (0, 4, 9), (88, 81, 198), "jiange", (1.371, 11.373, 11.97), (4.413, 14.337, 10.71), 47.731, luminary=(-.697,-.331,.753)),
    "closed_week": Site(ARCHIVE, (0, -4, 1.76), (25, 22, 85), "youdu", (-.911, 5.31, 2.537), (3.137, 8.513, 1.913), 44.731),
    "stitched_turtle": Site(DAWN, (0, 4, 3), (94, 79, 216), "jiange", (2.207, 14.721, 3.713), (4.397, 14.337, 3.127), 43.71, luminary=(.531,.791,.517)),
    "unraised_hand": Site(ARCHIVE, (0, -4, 1.76), (25, 22, 85), "youdu", (1.731, -1.301, 1.971), (-.591, 1.571, 1.517), 63.73),
    "rain_stag": Site(SQUALL, (0, 4, -14), (142, 67, 261), "youdu", (-2.713, -55.737, 9.731), (4.717, -45.917, 6.317), 57.31, luminary=(-.447,-.531,.813)),
    "sword_praise": Site(SQUALL, (0, 4, -14), (142, 67, 261), "youdu", (1.317, -43.571, 6.731), (3.957, -41.917, 6.391), 41.13, luminary=(-.447,-.531,.813)),
    "grey_omen": Site(SILVER, (0, 0, 5), (49, 44, 380), "qingyun", (-.437, -2.31, 5.917), (-4.137, -.71, 4.431), 49.13),
    "sky_barge": Site(SILVER, (0, 0, 5), (49, 44, 380), "qingyun", (-14, 32, 10.4), (0, 0, 5.49), 72),
    "tiger_spire": Site(VERDANT, (0, 7, 7), (56, 47, 310), "wanqing", (-1.7, -12.4, 5.64), (1, 18, 13.46), 68),
    "thunder_basin": Site(DUSK, (0, -6, 3), (69, 47, 317), "wanqing", (-8.1, -5, 9.68), (3, 13, 2.21), 71),
    "peach_isle": Site(SPRING, (0, 0, 4), (53, 45, 272), "yueying", (-2.01, 10, 6.3), (1, 27, 5.82), 73),
    "vault": Site(BRASS, (0, -4, 2), (32, 31, 132), "youdu", (1.72, -7, 3.65), (-0.87, 15, 4.27), 70),
    "nightclub": Site(HOUR, (0, -7, 2), (45, 36, 159), "youdu", (-1.4, 3, 2.91), (0.41, 16, 2.39), 68),
    "tiger_sword": Site(DAWN, (0, -11, 3), (50, 44, 247), "wanqing", (-0.71, -10, 4.11), (0.96, 14, 5.061), 69),
    "demon_tower": Site(SULPHUR, (0, 3, 4), (51, 41, 142), "cangbo", (-0.369, -7, 5.96), (2, 16.2, 4.18), 67),
    "undercourt": Site(SHRINE, (0, 4, 11), (60, 57, 167), "youdu", (-1.49, -19, 6.78), (0, 34, 17.46), 64),
    "farewell": Site(DAWN, (0, 0, 4), (58, 43, 271), "yueying", (0.37, 8, 5.51), (0, -21, 7.21), 69),
    "thunder_prison": Site(SQUALL, (0, 0, 4), (58, 48, 206), "cangbo", (-5.83, -21, 5.741), (0, 8.12, 5.381), 64),
    "cloud_kiosk": Site(SILVER, (0, 4, 7), (51, 46, 330), "qingyun", (-1.15, 1, 9.09), (0.851, 21, 10.73), 67),
    "kunlun_peak": Site(GLACIER, (0, 5, 14), (100, 72, 741), "north_gate", (-1.21, 8, 14.31), (12, 108, 39.81), 63),
    "coliseum": Site(DUSK, (0, 1, 5), (53, 46, 155), "qingyun", (1.33, -2.41, 3.69), (-1.6, 19, 7.2), 78),
    "gale": Site(SQUALL, (0, -1, 3), (53, 48, 270), "cangbo", (-0.619, -11, 8.17), (-0.43, 18, 9.747), 75),
    "heaven_gate": Site(SILVER, (0, -5, 17), (83, 60, 403), "qingyun", (-3.83, -29, 9.381), (1.59, 10, 22.16), 69),
    "sword_mist": Site(
        GLACIER, (0, -1, 4), (66, 53, 241), "north_gate", (-1.39, 20.761, 6.2), (0.561, 31, 5.58), 69
    ),
    "wanqing": Site(DAWN, (0, -13, 1.8), (39, 36, 248)),
    "qingyun": Site(DAWN, (0, -10, 9), (55, 43, 223)),
    "jiange": Site(DAWN, (-1, 0, 3), (79, 52, 322)),
    "yueying": Site(MOON, (0, -1, 3), (41, 41, 183)),
    "cangbo": Site(FOG, (0, -7, 3), (52, 39, 230)),
    "youdu": Site(HOUR, (2, 42, 2), (73, 66, 226)),
    "north_gate": Site(GLACIER, (0, -13, 5), (63, 49, 249)),
    "wetland": Site(HOUR, (0, -14, 3), (58, 46, 200), "youdu", (-4, -25, 4.6), (0, -5, 4.7), 78),
    "zhongzhou": Site(SILVER, (0, 0, 5), (78, 58, 310), "qingyun", (0, -11, 9.5), (-1, 13, 10.2), 72),
    "ruins": Site(VERDANT, (0, 5, 2), (79, 55, 262), "wanqing", (0, -10, 7.97), (4, 3, 4.15), 66),
    "wilds": Site(VERDANT, (0, -6, 3), (64, 45, 254), "wanqing", (2, -17, 6.85), (-0.54, -3, 6.6), 69),
    "wedding": Site(SPRING, (0, 0, 4), (63, 44, 219), "qingyun", (1.31, -7, 8.27), (0, 15, 4.26), 72),
    "canglan": Site(
        Atmosphere((0.93, 0.83, 0.729), (2.67, 1.713, 0.976), (0.492, 0.42, 0.394), (0.287, 0.219, 0.176), 0.01),
        (0, -1, 3),
        (43, 38, 147),
        "qingyun",
        (0, -4, 4.64),
        (3.7, 8, 3.64),
        64,
    ),
    "fire_bridge": Site(SULPHUR, (0, 0, 1), (72, 48, 284), "cangbo", (-2.0, -12, 5.0), (3.0, 12.0, 1.6), 67),
    "tower_city": Site(MOON, (0, 0, 4), (81, 61, 264), "youdu", (0, -17, 6.7), (-1.0, 14.0, 10.0), 72),
    "sea_palace": Site(SILVER, (0, 0, 4), (59, 47, 205), "yueying", (-5, -21, 4.2), (2, 9, 9.1), 66),
    "abyss": Site(SULPHUR, (0, 0, 2), (66, 47, 206), "cangbo", (-1, -27, 5.02), (0, 10, 7.14), 62),
    "daluo": Site(SPRING, (0, 0, 6), (82, 63, 314), "qingyun", (-2, -10, 7.98), (0, 3, 9.47), 78),
}


def route_file(name):
    return CONFIG / ("cangyun_walk_" + name + ".json")


def checked_stations(name, stations):
    """Use the playing character's clearance on every segment of the route."""
    if not 2 <= len(stations) <= 256:
        raise ValueError(f"{name}: expected 2 to 256 stations")
    rows = np.array([[s[k] for k in ("distance", "left", "right", "height")] for s in stations])
    d, left, right, z = rows.T
    if not np.all(np.isfinite(rows)) or np.any(np.diff(d) <= 0):
        raise ValueError(name)
    # The walk motor stops one body radius before the last station.
    # Keep chapter labels reachable and reserve lateral room on bends.
    distance = np.diff(d)
    if np.max(np.abs(np.diff(z)) / distance) > .42:
        raise ValueError(f"{name}: grade exceeds the walkable slope")
    slope = np.max(np.maximum(np.abs(np.diff(left)), np.abs(np.diff(right))) / distance)
    radius = .34  # CangyunWalkRoute.bodyRadius in metres
    if d[-1]-d[0] <= 2*radius or np.any(right-left <= 2*radius*np.hypot(1., slope)):
        raise ValueError(f"{name}: insufficient clearance in the walking corridor")
    for row in stations:
        if row.get("district") is not None and (not row["district"].strip() or row["distance"] > d[-1]-radius):
            raise ValueError(f"{name}: empty or unreachable district at {row['distance']}")
    return d, left, right, z


@dataclass(frozen=True)
class Island:
    """Collision footprint shared with the stonework and the orbit camera."""
    left: float
    right: float
    near: float
    far: float

    def contains(self, x, y, radius):
        return self.left - radius < x < self.right + radius and self.near - radius < y < self.far + radius


def courtyard_islands(doc, profile):
    """One level island per interval. Both sides must be walkable."""
    if doc["version"] == 3 and "islands" not in doc:
        return {}
    items = doc.get("islands")
    if (doc["version"] != 4 or not isinstance(items, list) or not 1 <= len(items) <= 32
            or "flight" in doc or "terrace" in doc):
        raise ValueError("Invalid courtyard layout")
    radius = .34
    steepest = max(np.max(abs(np.diff(edge) / np.diff(profile.d))) for edge in (profile.left, profile.right))
    clearance = radius * np.hypot(1., steepest)
    result = {}
    previous = -1
    for item in items:
        if (not isinstance(item, dict) or set(item) != {"left", "right", "near", "far"}
                or any(type(value) not in (float, int) or not np.isfinite(value) for value in item.values())):
            raise ValueError("Malformed courtyard island")
        q = Island(**item)
        i = int(np.searchsorted(profile.d, q.near - radius) - 1)
        if not (q.right - q.left >= radius and q.far - q.near >= radius and previous < i < len(profile.d) - 1
                and profile.z[i] == profile.z[i + 1]
                and q.near - profile.d[i] >= 3 * radius and profile.d[i + 1] - q.far >= 3 * radius
                and q.left - max(profile.left[i:i+2]) >= clearance + 3 * radius
                and min(profile.right[i:i+2]) - q.right >= clearance + 3 * radius):
            raise ValueError("Island leaves no continuous bypass")
        result[i] = q
        previous = i
    return result


class PathProfile:
    """Both the mesh and the body follow linear station spans, even in a bend."""

    def __init__(self, name):
        self.name = name
        self.site = SITES[name]
        doc = json.loads(route_file(name).read_text())
        if doc["id"] != name:
            raise ValueError(f"Route mismatch for {name}")
        self.d, self.left, self.right, self.z = checked_stations(name, doc["stations"])
        self.islands = courtyard_islands(doc, self)
        self.flight = doc.get("flight")

    def edge(self, y, side):
        return float(np.interp(y, self.d, self.left if side < 0 else self.right))

    def centre(self, y):
        return (self.edge(y, 1) + self.edge(y, -1)) * 0.5

    def elevation(self, y):
        return float(np.interp(y, self.d, self.z))

    def bands(self, start, end, spacing):
        interior = self.d[(self.d > start) & (self.d < end)]
        breaks = [start, *interior, end]
        for a, b in zip(breaks, breaks[1:]):
            stations = np.linspace(a, b, 1 + int(np.ceil((b - a) / spacing)))
            yield from zip(stations, stations[1:])
