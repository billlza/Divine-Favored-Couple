"""Sculpt the approaching moraine, separate alpine crests, and two glacier tongues."""

import math
import random

import numpy as np

from glacial_surfaces import TARN_LEVEL, ice_teeth, tarn_distance
from landscape import axis, grid, ground_at, mix, noise, rock_mass, smooth
from north_ranges import rock_shelves, slope_snow
from north_ruins import COURT, RISE, STAIR_BASE, STAIR_END, STAIR_START, TREAD
from north_surfaces import ROCK_ATTR, SNOW_ATTR, point_weights

TRAIL_STATIONS = (-62, -46, -36, -25, -16, -5, STAIR_START, STAIR_END, 30, 57, 73)
TRAIL_GRADE = (.74, 1.43, 1.55, 1.98, 2.73, 3.18, STAIR_BASE, COURT - .075, COURT - .12, 3.42, -5.2)
ICE_STATIONS = (
    ((-24, 38, 8.5, 3.4), (-31, 47, 13.8, 4.9), (-36, 57, 17.2, 7.3), (-44, 69, 23.5, 8.8),
     (-52, 83, 28.8, 10.4), (-62, 99, 35.0, 10.7), (-78, 125, 44.8, 11.4), (-91, 151, 52.9, 12.0)),
    ((34, 74, 12.1, 2.9), (42, 83, 16.9, 3.6), (51, 95, 20.1, 4.8), (59, 109, 24.6, 6.3),
     (69, 123, 30.1, 7.6), (84, 143, 38.8, 8.2), (97, 163, 48.3, 9.7)),
)


def route_x(y):
    return (1.86 * (1 - smooth(-23, 8, y)) + .46 * np.sin((y + 7) * .207)) * (1 - smooth(1, 8.7, y))


def path_mask(x, y):
    width = abs(x - route_x(y)) + .38 * noise(x + y * .25, y, 2.8, 118)
    return (1 - smooth(1.12, 2.91, width)) * (1 - smooth(29, 35, y))


def drift_pattern(x, y):
    along = x + .31 * y
    cross = y - .41 * x
    bands = noise(along * .61, cross * 1.68, 3.21, 112)
    grain = noise(along, cross * 2.44, .88, 177)
    return .74 * bands + .26 * grain


def moraine_snow(x, y):
    blanket = .64 + .42 * drift_pattern(x, y) + .164 * noise(x, y, 3.1, 917)
    windward = .095 * smooth(6.7, 14.3, x) * (1 - smooth(-11, 8, y))
    return np.clip(blanket + windward - .22 * path_mask(x, y), .04, 1)


def ice_channel(x, y, ground):
    for stations in ICE_STATIONS:
        middle, along, level, reach = np.asarray(stations).T
        center = np.interp(y, along, middle)
        width = np.interp(y, along, reach)
        offset = (x - center) / width
        broken_edge = .12 * noise(x, y, 3.48, 603)
        edge = (1 - smooth(.66, 1.68, abs(offset) + broken_edge)) * smooth(along[0] - 9, along[0] + 2, y)
        edge *= 1 - smooth(along[-1] - 5, along[-1] + 38, y)
        bench = np.interp(y, along, level) - 1.61 * offset ** 2
        bench += .84 * noise(x + .28 * y, y, 3.94, 713) + .48 * np.sin(.66 * y + 4.31 * offset)
        ground = mix(ground, bench, edge)
    return ground


def field(x, y):
    wild = rock_shelves(x, y)
    trail = np.interp(y, TRAIL_STATIONS, TRAIL_GRADE)
    drift = .51 * noise(x * .65 + y * .18, y * 1.44, 5.1, 921) + .39 * drift_pattern(x, y)
    wave = np.sin(x * 1.08 - .54 * y + 2.8 * noise(x, y, 3.7, 331))
    snow_lips = (.12 + .27 * smooth(5, 13, x)) * (.28 + .72 * smooth(-.33, .82, wave))
    moraine = trail + drift + snow_lips
    moraine += .51 * smooth(0, 5, abs(x - route_x(y))) * (1 - smooth(6, 19, abs(x)))
    dust = .042 * smooth(.51, .77, moraine_snow(x, y))
    walked = trail + dust + .081 * drift_pattern(x, y) + .024 * noise(x - .21 * y, y, .59, 971)
    moraine = mix(moraine, walked, path_mask(x, y))
    lake = 1 - smooth(.84, 1.08, tarn_distance(x, y))
    moraine = mix(moraine, TARN_LEVEL - .72 + .19 * noise(x, y, 4.1, 507), lake)
    pads = (1 - smooth(28, 42, abs(x))) * smooth(-108, -70, y) * (1 - smooth(37, 79, y))
    grade = mix(wild, moraine, pads)
    under_steps = (1 - smooth(8.18, 9.35, abs(x))) * smooth(STAIR_START - 1.28, STAIR_START, y)
    under_steps *= 1 - smooth(STAIR_END, STAIR_END + .88, y)
    tread_bed = STAIR_BASE + RISE * np.maximum(0, y - STAIR_START) / TREAD - .161
    grade = mix(grade, np.minimum(grade, tread_bed), under_steps)
    under_court = (1 - smooth(16.95, 17.84, abs(x))) * smooth(STAIR_END - .42, STAIR_END + .06, y)
    under_court *= 1 - smooth(30.13, 31.2, y)
    grade = mix(grade, np.minimum(grade, COURT - .22), under_court)
    return ice_channel(x, y, grade)


def basin(collection, material):
    xs = axis(((-356, 4.4), (-173, 1.9), (-94, .71), (-41, .42), (-26, .26),
               (24, .23), (49, .45), (114, .77), (194, 2.36), (374, 5.4)))
    ys = axis(((-112, 3.2), (-53, .64), (-43, .23), (14, .29), (50, .51), (124, .70),
               (210, 1.33), (411, 3.18)))
    x, y = np.meshgrid(xs, ys)
    z = field(x, y)
    slope = np.hypot(np.gradient(z, xs, axis=1), np.gradient(z, ys, axis=0))
    cut = .59 * noise(x + .43 * y, y * .68, 4.68, 703) + .41 * noise(x + .16 * y, y, 1.61, 517)
    alpine = smooth(22, 48, y) * smooth(-8, 12, z + .11 * abs(x))
    east_gully = smooth(31, 59, x) * smooth(74, 131, y) * smooth(12, 27, z)
    lee = 1 - smooth(2.0, 4.6, slope)
    drifted = np.clip(slope_snow(slope, cut, z) + .37 * east_gully * lee * (.68 + .57 * cut), 0, 1)
    snow = mix(moraine_snow(x, y) * (1 - .38 * smooth(.46, 1.48, slope)), drifted, alpine)
    terrain = grid("Far-north shelves and snow basin", x, y, z, collection, material, "snow_basin")
    point_weights(terrain, ROCK_ATTR, alpine)
    point_weights(terrain, SNOW_ATTR, snow)
    return terrain


def icefall(ground, collection, m):
    rng = random.Random(13571)
    for number, stations in enumerate(ICE_STATIONS, 1):
        center, along, _, widths = np.asarray(stations).T
        y, u = np.meshgrid(np.linspace(along[0], along[-1], 146), np.linspace(-1, 1, 81), indexing="ij")
        phase = y + 2.72 * np.sin(2.32 * u) + 2.1 * noise(u * 15, y, 4.5, 868)
        reach = np.interp(y, along, widths) * (.94 + .13 * noise(u * 4, y, 5.14, 454))
        x = np.interp(y, along, center) + u * reach
        split = 1 - smooth(.046, .33, abs(noise(u * 19.7 + .13 * y, y * .31, 2.14, 704 + number)))
        ledges = .50 * np.tanh(2.41 * np.sin(phase * .49)) + .37 * np.sin(phase * 1.1)
        ribbed = .88 * noise(x + y * .31, y * .63, 2.36, 183)
        bend = (1 - u * u) ** .79 * smooth(along[0] - 1, along[0] + 8.8, y)
        bed = np.array([ground_at(ground, xx, yy) for xx, yy in zip(x.ravel(), y.ravel())]).reshape(x.shape)
        thickness = 1.32 + ledges - 2.51 * split + ribbed
        z = bed + np.maximum(-.24, thickness) * bend - .19
        glacier = grid(f"Fissured glacier tongue {number}", x, y, z, collection, m["glacier"], "glacier_tongue")
        accumulated = .64 * smooth(.55, .98, abs(u)) + .35 * split
        accumulated += .22 * smooth(along[-1] - 26, along[-1] - 4, y) + .23 * noise(x, y, 3.74, 157)
        point_weights(glacier, SNOW_ATTR, np.clip(accumulated, 0, 1))
        crust = glacier.modifiers.new("Solid ice beneath the rifts", "SOLIDIFY")
        crust.thickness = .97
        fingers = []
        for row in (13, 31, 57, 76, 98, 119, 132):
            for j in range(7, u.shape[1] - 7):
                i = row + rng.randrange(-3, 4)
                if rng.random() < .56 or z[i, j] - bed[i, j] < .40:
                    continue
                cx, cy, cz = (float(a[i, j]) for a in (x, y, z))
                fingers.append((cx, cy - rng.uniform(.12, .51), cz + .07,
                                rng.uniform(.091, .32), rng.uniform(.21, 1.34)))
        ice_teeth(f"Icefall seracs and hanging edges {number}", fingers, collection, m["glacier"], rng)


def cliff_shoulders(ground, collection, m):
    rng = random.Random(441)
    shelves = (
        ((-35, 32, 5.4, 5.8, 13.1), (-43, 43, 6.18, 7.48, 17.8), (-50, 56, 5.3, 7.8, 18.4),
         (-55, 64, 7.3, 6.2, 21.5), (-68, 81, 6.5, 6.8, 17.5), (-74, 91, 6.5, 8.5, 18.1),
         (-28, 56, 3.2, 5.4, 7.7), (-32, 70, 4.4, 6.4, 9.4), (-38, 84, 5.8, 8.1, 13.4)),
        ((36, 52, 5.6, 6.3, 8.2), (46, 66, 6.8, 7.8, 15.7), (53, 77, 5.7, 7.8, 16.9),
         (60, 91, 6.6, 7.7, 16.7), (71, 104, 7.2, 8.0, 20.5), (85, 124, 7.8, 8.9, 25.7),
         (35, 109, 5.2, 8.6, 12.2), (48, 131, 5.8, 8.5, 15.4), (63, 156, 7.6, 9.2, 21.3)),
    )
    for side, sites in zip(("West", "East"), shelves, strict=True):
        for index, (x, y, w, d, h) in enumerate(sites, 1):
            z = ground_at(ground, x, y)
            rock = rock_mass(f"{side} cleaved escarpment ledge {index}", collection, m["cliff"],
                             (x, y, z - h * .46), (w, d, h), rng.uniform(-2.3, 3.12), rng,
                             layers=44, sides=42, ground=ground)
            points = np.array([tuple(v.co) for v in rock.data.vertices])
            up = np.array([v.normal.z for v in rock.data.vertices])
            stripes = noise(points[:, 0] + .47 * points[:, 2], points[:, 1] * .44, 1.93, 503)
            snow = np.clip(.14 + .64 * smooth(.22, .74, up) + .27 * stripes, .04, 1)
            point_weights(rock, SNOW_ATTR, snow)
