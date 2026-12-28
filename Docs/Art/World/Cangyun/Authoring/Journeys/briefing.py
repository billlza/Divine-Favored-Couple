"""One uninterrupted walk through the agency and the briefing."""

from agency_hall import buildings
from brief_audience import audience
from brief_chart import END
from inspections import examine
from lin_briefing import presenter
from movement import clip
from replay_camera import dolly, moves


def visuals():
    examine("seats", (-0.841, -5.637, 7.613), (-6.171, -5.561, 6.037), 41.147)
    examine("delegate", (2.537, 2.911, 6.651), (3.893, 1.461, 6.227), 31.53)
    examine("chart", (5.774, 8.887, 6.871), (4.49, 10.863, 6.697), 38.711)
    dolly(
        "chart",
        moves(
            (0, (0.661, 5.187, 6.861), (4.137, 10.921, 6.526), 30.71),
            (1.639, (1.621, 7.593, 6.934), (4.17, 10.913, 6.603), 31.117),
            (3.357, (3.113, 9.841, 7.056), (3.771, 10.993, 6.847), 26.731),
            (3.987, (3.313, 9.741, 7.041), (3.767, 10.99, 6.828), 28.61),
            (5.831, (5.571, 9.171, 6.881), (4.137, 10.741, 6.742), 33.14),
            (7.319, (5.417, 9.373, 6.697), (4.411, 10.971, 6.713), 33.791),
            (8.973, (4.86, 9.796, 6.677), (4.574, 11.073, 6.593), 30.141),
            (10.641, (5.597, 9.071, 6.699), (4.551, 10.991, 6.631), 29.31),
            (12.617, (5.327, 9.774, 6.793), (4.031, 10.654, 6.801), 30.34),
            (13.214, (5.719, 9.476, 6.854), (4.11, 10.743, 6.847), 28.31),
            (END, (6.917, 7.31, 7.117), (4.337, 10.913, 6.579), 39.81),
            turn=True,
        ),
    )


def hunt_briefing(p, rng):
    clip(END, (4.377, 10.87, 6.73), 35, still=7.25)
    buildings(p, rng)
    presenter(rng)
    audience(rng)
    visuals()
