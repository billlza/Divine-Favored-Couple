"""Physical support on both sides of the water."""

from book import PathProfile
from procession_checks import cast, paving, travel
from summer_bank import SHORE
from trial_cast import ARRIVAL


def withdrawal(scene):
    from parting_bank import LATE, LEAD

    profile = PathProfile(scene["district"])
    actors, count, weights = cast(scene, "Pilgrim", ("Pilgrim", "Fellow"))
    wood = paving(scene, SHORE)
    if not LEAD.start < LATE.start < LEAD.finish < LATE.finish:
        raise ValueError("The two walkers have lost their separate starts")
    for label, path in (("Pilgrim", LEAD), ("Fellow", LATE)):
        travel(profile, actors, count, label, path, wood)
    if weights[: 2 * LEAD.start].any() or weights[2 * LEAD.finish + 3 :].any():
        raise ValueError("The first walker has no settled pose")


def arrival(scene):
    p = PathProfile(scene["district"])
    actors, count, weights = cast(scene, "Ziping", ("Ziping",))
    travel(p, actors, count, "Ziping", ARRIVAL, paving(scene, SHORE))
    if weights[: 2 * ARRIVAL.start].any() or weights[2 * ARRIVAL.finish + 3 :].any():
        raise ValueError("Ziping's hem is still swinging while he listens")
