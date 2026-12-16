"""Sourced anthropometry: where a face sits in the population it is meant to belong to.

``params/anatomy_priors.json`` holds published means and standard deviations
with their sources. A measurement that cites several studies is pooled with
equal weights: the mean of the means, and the variance of that mixture.
"""
import math
from dataclasses import dataclass

from . import document
from .paths import PARAMS, require

PATH = PARAMS / "anatomy_priors.json"
# The loosest per-item limit a prior file may set, in standard deviations. A face beyond it is no longer one of
# the population, whatever the file says.
LIMIT_CAP = 2.0


@dataclass(frozen=True)
class Prior:
    mean: float
    sd: float
    sources: tuple

    def score(self, value):
        return (value - self.mean) / self.sd


@dataclass(frozen=True)
class Priors:
    measurements: dict       # measurement name -> Prior
    appearance: dict         # look-development quantity -> Prior
    item_limit: float        # largest |z| any one quantity may take
    total_limit: float       # largest root-mean-square z over the measurements

    def bounds(self, name, margin=0.0):
        """Allowed range of a measurement, pulled in by ``margin`` standard deviations."""
        prior = self.measurements[name]
        reach = (self.item_limit - margin) * prior.sd
        return prior.mean - reach, prior.mean + reach

    def scores(self, values):
        """z of every measured value that has a prior."""
        for name in self.measurements:
            require(name in values, f"Anatomy prior names an unknown measurement: {name}")
        return {name: prior.score(values[name]) for name, prior in self.measurements.items()}

    def verdict(self, values):
        """Scores, the ones beyond the per-item limit, and the root-mean-square score."""
        scores = self.scores(values)
        require(len(scores) >= 1, "There are no anatomy priors to judge the face by")
        unknown = sorted(name for name, z in scores.items() if not math.isfinite(z))
        require(not unknown, f"Measurements that are not numbers cannot be judged: {unknown}")
        beyond = {name: round(z, 2) for name, z in scores.items() if abs(z) > self.item_limit}
        total = math.sqrt(sum(z * z for z in scores.values()) / len(scores))
        return scores, beyond, total


def _pool(path, name, entry, sources):
    """The studies cited for one quantity, pooled into one prior."""
    require(isinstance(entry, dict), f"{path}: anatomy prior {name} must be an object")
    unknown = sorted(set(entry) - {"values", "definition", "note"})
    require("values" in entry and not unknown,
            f"{path}: anatomy prior {name} needs values and may only add a definition and a note, not {unknown}")
    values = entry["values"]
    require(isinstance(values, list) and len(values) >= 1, f"Anatomy prior {name} cites no study")
    for value in values:
        document.fields(path, f"a study cited for {name}", value, ("source", "mean", "sd"))
        require(value["source"] in sources, f"Anatomy prior {name} cites an unlisted source: {value['source']}")
        document.finite(path, f"the mean {value['source']} gives for {name}", value["mean"])
        document.positive(path, f"the standard deviation {value['source']} gives for {name}", value["sd"])
    mean = sum(value["mean"] for value in values) / len(values)
    variance = sum(value["sd"] ** 2 + (value["mean"] - mean) ** 2 for value in values) / len(values)
    return Prior(mean=mean, sd=math.sqrt(variance), sources=tuple(value["source"] for value in values))


def _section(path, loaded, name):
    section = loaded[name]
    require(isinstance(section, dict), f"{path}: {name} must be an object")
    return {quantity: _pool(path, quantity, entry, loaded["sources"]) for quantity, entry in section.items()}


def load(path=PATH):
    """The anatomy limits stored at ``path``, with the studies cited for each quantity pooled into one prior."""
    loaded = document.load(path, "hero.anatomy_priors", 1,
                           required=("item_limit_sd", "total_limit_rms_sd", "sources", "measurements", "appearance"),
                           optional=("population",))
    require(isinstance(loaded["sources"], dict), f"{path}: sources must be an object")
    require(isinstance(loaded["measurements"], dict) and len(loaded["measurements"]) >= 1, f"{path} lists no measurements")
    item_limit = document.finite(path, "item_limit_sd", loaded["item_limit_sd"])
    total_limit = document.finite(path, "total_limit_rms_sd", loaded["total_limit_rms_sd"])
    require(0.0 < item_limit <= LIMIT_CAP and 0.0 < total_limit <= item_limit,
            f"Anatomy prior limits are out of range: item {item_limit!r}, total {total_limit!r}. The item limit lies above 0 and at most "
            f"{LIMIT_CAP}, the total above 0 and at most the item limit")
    return Priors(
        measurements=_section(path, loaded, "measurements"),
        appearance=_section(path, loaded, "appearance"),
        item_limit=item_limit,
        total_limit=total_limit,
    )
