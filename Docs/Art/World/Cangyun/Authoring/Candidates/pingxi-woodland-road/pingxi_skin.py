"""Weathered complexions for the street. Each column is measured from the eyes in head space."""

import sys
from pathlib import Path

import numpy as np

NAME = "pingxi_portraits"
UV = "Portrait in metres"
ROLES = ("mender", "porter", "dyer")
WIDTH = .22
LOW = -.18
SPAN = (WIDTH * len(ROLES), .306, .3)


def mouth_lining(person):
    """The closed lip ring separates the cheek from the oral cavity in the MPFB topology."""
    lip = person.parts["lips"]
    quads = person.parts["quads"]
    outside = np.zeros_like(lip)
    outside[np.argmin(person.parts["head"][:, 2])] = True
    while True:
        count = outside.sum()
        outside[quads[outside[quads].any(axis=1)]] = True
        outside[lip] = False
        if count == outside.sum():
            break
    inside = ~outside & ~lip
    if inside.sum() != 304:
        raise ValueError("Unexpected mouth topology or open vermilion")
    return inside


def brow(role, side, u):
    """A common centre and breadth for the underlying pigment and the modelled strokes."""
    arch = .014 + .0054 * np.sin(2.76 * u) - .0042 * u**3 + .00056 * side * np.sin(u * np.pi)
    if role == "porter":
        arch += .004 * u - .002
    width = (.00305 if role == "porter" else .00214) * np.sin(u * np.pi) ** .54
    return arch, width


def place(obj, person, points, roots):
    """Map the face before the head pitches or turns. Fade into vertex colour at the ears and neck."""
    from landscape import smooth

    x, y, z = points.T
    offset = (ROLES.index(person.pattern.role) + .5) * WIDTH
    coords = np.column_stack((x + offset, z - LOW))
    if np.any(np.abs(x) >= .5 * WIDTH - .008) or not (.008 < coords[:, 1].min() < coords[:, 1].max() < SPAN[1] - .008):
        raise ValueError("Portrait outside the skin atlas gutter")
    mesh = obj.data
    indices = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", indices)
    mesh.uv_layers.new(name=UV).uv.foreach_set("vector", coords[indices].astype(np.float32).ravel())
    exposure = smooth(.049, .006, y) * smooth(-.115, -.079, z) * smooth(.067, .042, z)
    # Preserve the modelled lip boundary, nostrils and the narrow moving seams of the lids.
    lips = person.parts["lips"]
    exposure[lips] *= .14
    exposure *= 1 - .67 * np.exp(-((np.abs(x) - .028) / .017)**4 - (z / .0055)**2)
    pigment = mesh.color_attributes.active_color
    rgba = np.empty((len(x), 4), np.float32)
    pigment.data.foreach_get("color", rgba.ravel())
    rgba[:, :3] *= 1 - .754 * (lips * smooth(-.019, -.008, y))[:, None]
    inside = mouth_lining(person)
    rgba[inside, :3] = (.061, .009, .012) * (1 - .71 * smooth(-.017, .024, y[inside, None]))
    exposure[inside] = 0.
    # Soften the root of the comb. The ear and the neck stay outside this mask.
    mask = roots * smooth(.033, -.004, y) * smooth(.071, .053, np.abs(x))
    rgba[:, :3] += (.68 * mask[:, None]) * (np.asarray(person.pattern.hair) - rgba[:, :3])
    exposure *= 1 - mask
    rgba[:, 3] = exposure
    pigment.data.foreach_set("color", rgba.ravel())


def folds(x, z, grain, age):
    """Fine lines radiating from the eye corners and the arc of the cheek below the nose."""
    cheek = np.exp(-((x - 17 + .39 * (z + 43) + .55 * grain) / 1.47)**2 - ((z + 53) / 17)**2)
    hollow = np.exp(-((x - 30) / 14)**4 - ((z + 10 - .017 * (x - 27)**2 + .3 * grain) / 1.5)**2)
    temple = np.zeros_like(x)
    for i, slope in enumerate((.23, -.008, -.196, -.364)):
        run = z + 1 + 1.3 * i - (x - 42) * slope + .24 * grain
        temple += np.exp(-((x - 49) / 8.3)**4 - (run / .64)**2)
    brow = np.zeros_like(x)
    for h in (22, 27, 33):
        brow += np.exp(-((z - h - .0023 * x**2 - .42 * grain) / .79)**2 - (x / 33)**4)
    return age * (.66 * cheek + .48 * hollow + .34 * temple + .25 * brow)


def panel(pattern, x, z):
    from landscape import noise, smooth

    index = ROLES.index(pattern.role)
    age = (.98, .58, .18)[index]
    seed = 1043 + index * 7
    rng = np.random.default_rng(seed)
    pore = rng.uniform(-1, 1, x.shape)
    small = noise(x, z, .94, seed)
    grain = noise(x, z, 2.7, seed + 1) + .59 * small
    cloud = noise(x, z, 8.6, seed + 2) + .6 * grain
    side = np.abs(x)
    under_eye = np.exp(-((side - 29) / 17)**2 - ((z + 2) / 10)**2)
    cheek = np.exp(-((side - 38) / 20)**2 - ((z + 26) / 17)**2)
    nose = np.exp(-(x / 13)**2 - ((z + 35) / 12)**2)
    spots = smooth(.486, 1.08, small + .162 * grain) * smooth(-.13, .65, cloud + .16 * pore)
    flecks = spots * (cheek + .52 * nose) * (.51 + age)
    lines = folds(side, z, grain, age)
    # Upper lip and beard roots continue the colour beneath the individual fibres.
    growth = np.zeros_like(x)
    if pattern.role == "porter":
        patch = np.exp(-((z + 58 + .24 * side) / 6)**2) + np.exp(-((z + 96) / 15)**2)
        growth = patch * smooth(31, 17, side) * (.53 + .178 * grain + .18 * pore)
    oil = np.exp(-(x / 14)**2 - ((z + 14) / 31)**2) + .6 * np.exp(-(x / 41)**2 - ((z - 24) / 15)**2)
    redness = .86 * cheek + .65 * nose + .22 * cloud
    intensity = .966 + .071 * cloud + .058 * grain + .042 * pore - .282 * flecks - .251 * lines - growth
    skin = intensity[..., None] * pattern.skin + redness[..., None] * (.069, -.019, -.015)
    skin -= under_eye[..., None] * (.105, .088, .053)
    phase = np.clip((side - 9.2) / 41, 0., 1.)
    arch, width = brow(pattern.role, np.sign(x), phase)
    edge = np.abs(z - 1000 * arch + .27 * small)
    brush = smooth(width * 1440 + .36, width * 415, edge) * smooth(0., .09, np.minimum(phase, 1 - phase))
    ink = np.asarray(pattern.hair) * (.93 + .32 * grain)[..., None]
    skin += brush[..., None] * (ink - skin)
    # Soft alar shadows follow the nostril crease under the tip of the nose.
    nostril = np.exp(-((side - 7.6) / 3.4)**2 - ((z + (46 if pattern.role == "porter" else 42) - .19 * side) / 1.63)**2)
    skin *= 1 - (.46 * nostril)[..., None]
    rough = .478 - .191 * oil + .082 * grain + .081 * pore + .207 * growth + .14 * lines
    height = .52 + .052 * small + .014 * grain - .061 * pore - .242 * lines - .054 * spots + .14 * brush
    # The back of the head is covered in hair. Keep the margins quiet to avoid
    # repeating a cheek's relief on the neck, and a dark rim in the smaller mips.
    active = smooth(79, 54, side) * smooth(-117, -97, z) * smooth(61, 46, z)
    skin = pattern.skin + (skin - pattern.skin) * active[..., None]
    rough = .48 + (rough - .48) * active
    height = .52 + (height - .52) * active
    return np.clip(np.dstack((skin, rough, height)), .008, .97)


def portraits():
    from pingxi_tiles import SIZE
    from townsfolk.forms import PEOPLE

    grid = (np.arange(SIZE) + .5) / SIZE
    atlas = np.empty((SIZE, SIZE, 5), np.float32)
    cast = {p.role: p for p in PEOPLE}
    for slot, role in enumerate(ROLES):
        mask = np.floor(grid * len(ROLES)) == slot
        across = grid[mask] * SPAN[0] - (slot + .5) * WIDTH
        x, z = np.meshgrid(across * 1000, (grid * SPAN[1] + LOW) * 1000)
        atlas[:, mask] = panel(cast[role], x, z)
    return atlas


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_pingxi import configure_paths

    configure_paths()
    from pingxi_tiles import bake

    bake(Path(sys.argv[sys.argv.index("--") + 1]).resolve(), NAME, portraits(), Path(__file__).name)
