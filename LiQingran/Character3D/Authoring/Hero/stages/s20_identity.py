"""Solve one identity from a brief.

    /Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 -I -B \
        LiQingran/Character3D/Authoring/Hero/stages/s20_identity.py \
        --brief LiQingran/Character3D/Authoring/Hero/params/briefs/e.json \
        --output LiQingran/Character3D/Authoring/Hero/params/identities/e.json

A brief names a starting blend of the labelled anchors, the head scale, and a
set of facial measurements to reach. Measurements the brief does not mention
are held near their starting values, so a change stays local; one that starts
outside the sourced anatomy range is drawn just inside that range instead.
Every head segment has its own coefficients, all starting from the same blend.
Its prior keeps the head near the start (``stay``) and near the scan
population's mean (``mean``), and charges more (``spread``) for a segment that
departs from the others than for a change the whole head makes together: a
narrower face is then a narrower head, as it is between people, rather than a
jaw reshaped under unchanged cheeks. Every field of a brief must be given.

The solve finds the coefficients within +/-2 that minimise

    sum over measurements of ((result - goal) / tolerance) ** 2  +  the prior

by projected Gauss-Newton. Each round linearises the measurements, takes the
best step of the linearised problem that stays within the bounds, and halves
that step until the objective, measured again, falls by a fair share of what
the linearisation promised. The solve has settled when its step would move no
vertex by as much as SETTLED_MM; one that has not settled within ROUNDS rounds
stops the stage.

The result is refused, and nothing is written, when a measurement the brief
names ends more than TARGET_REACH tolerances from its goal (the measurements,
the prior or the bounds holding it there are named), when any measurement lies
further from the population mean than ``params/anatomy_priors.json`` allows, or
when the face as a whole is more unusual than its total limit.
"""
import argparse
import atexit
import json
import math
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

# Bytecode is neither written nor read. Blender's Python ignores PYTHONDONTWRITEBYTECODE and has no -B, and a cache
# beside the sources can outlive an edit made within the same second (journal, 2026-11-20, sixth round); under a cache
# prefix Python looks for bytecode only there, and this one stays empty and is removed at exit.
sys.dont_write_bytecode = True
sys.pycache_prefix = tempfile.mkdtemp(prefix="hero-no-bytecode-")
atexit.register(os.rmdir, sys.pycache_prefix)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib import halt  # noqa: E402

# Run as a stage, every warning stops it, as it fails a test; lib/halt.py says what is caught and what is not. Imported by
# a test, the stage leaves warnings as the test run has them, which is with -W error.
if __name__ == "__main__":
    halt.on_warnings()

import numpy as np  # noqa: E402

from lib import document, fit, ict, identity, measure, priors, segments  # noqa: E402
from lib.paths import ICT_PACK, require  # noqa: E402

BOUND = identity.BOUND
BASE_ANCHOR = identity.BASE_ANCHOR      # the start blends the other anchors in relative to it; its weight is always one
# Finite-difference step of one coefficient. Every measurement is smooth at this scale (measure.SMOOTHING).
STEP = 1e-5
ROUNDS = 100
# The solve has settled when its next step would move no vertex by this much, in millimetres.
SETTLED_MM = 1e-3
# A step is taken when the objective falls by at least this share of the fall the linearisation promises.
SUFFICIENT_DECREASE = 1e-4
HALVINGS = 40
# A measurement the brief names may end at most this many of its tolerances from its goal.
TARGET_REACH = 2.0
# Held measurements that start outside the anatomy range aim this far inside it, in standard deviations.
EDGE_MARGIN = 0.2
EDGE_TOLERANCE = 0.15
BRIEF_FIELDS = ("head_scale", "start", "targets", "hold_tolerance", "stay", "spread", "mean")


@dataclass(frozen=True)
class Target:
    """What a brief asks of one measurement: a value to reach, or (``value`` None) its starting value to keep."""
    value: float | None           # None holds the start
    tolerance: float | None       # None: a hold at the brief's hold tolerance


@dataclass(frozen=True)
class Brief:
    label: str
    head_scale: float
    start: dict                   # anchor name -> weight of its difference from BASE_ANCHOR
    targets: dict                 # measurement name -> Target
    hold_tolerance: float
    stay: float
    spread: float
    mean: float


def _target(path, name, target):
    """One entry of a brief's targets: ``{"value": v, "tolerance": t}``, or ``{"hold": true}`` with an optional tolerance."""
    keys = set(target) if isinstance(target, dict) else set()
    if keys == {"value", "tolerance"}:
        return Target(document.finite(path, f"target {name}", target["value"]),
                      document.positive(path, f"the tolerance of target {name}", target["tolerance"]))
    if keys in ({"hold"}, {"hold", "tolerance"}) and target["hold"] is True:
        tolerance = target.get("tolerance")
        return Target(None, None if tolerance is None else document.positive(path, f"the tolerance of target {name}", tolerance))
    raise RuntimeError(f"Target {name} needs either a value or hold: a value with its tolerance, or hold set to true with an "
                       f"optional tolerance, not {target!r} ({path})")


def read_brief(path, space):
    """The identity brief at ``path``, every field checked."""
    loaded = document.load(path, "hero.identity_brief", 1, required=BRIEF_FIELDS, optional=("label", "notes"))
    label = loaded.get("label", "")
    require(isinstance(label, str), f"{path}: label must be text")
    require(isinstance(loaded["start"], dict), f"{path}: start must map anchors to weights")
    require(isinstance(loaded["targets"], dict), f"{path}: targets must map measurements to what is asked of them")
    for name in loaded["start"]:
        require(name in space.anchors, f"Unknown anchor in brief: {name}")
        require(name != BASE_ANCHOR, f"{path}: the start is a blend away from {BASE_ANCHOR}, whose weight is always one")
    stay = document.positive(path, "stay", loaded["stay"])
    spread = document.positive(path, "spread", loaded["spread"])
    require(spread >= stay, f"{path}: a brief's spread cannot be smaller than its stay")
    return Brief(
        label=label,
        head_scale=document.number(path, "head_scale", loaded["head_scale"], *identity.HEAD_SCALE),
        start={name: document.finite(path, f"start weight of {name}", weight) for name, weight in loaded["start"].items()},
        targets={name: _target(path, name, target) for name, target in loaded["targets"].items()},
        hold_tolerance=document.positive(path, "hold_tolerance", loaded["hold_tolerance"]),
        stay=stay,
        spread=spread,
        mean=document.number(path, "mean", loaded["mean"], 0.0, math.inf),
    )


def start_coefficients(brief, space):
    """Blend of anchors. Weights are relative to BASE_ANCHOR, which always has weight one."""
    require(BASE_ANCHOR in space.anchors, f"The identity space has no {BASE_ANCHOR} anchor to start from")
    base = space.anchors[BASE_ANCHOR]
    result = base.copy()
    for name, weight in brief.start.items():
        result += weight * (space.anchors[name] - base)
    beyond = np.abs(result) > BOUND
    require(not beyond.any(), f"The start blend puts {int(beyond.sum())} coefficients beyond +/-{BOUND} "
                              f"(largest {float(np.abs(result).max()):.3f}); choose weights that keep it within the bounds")
    return result


def goals(brief, limits, initial):
    """Goal and tolerance of every measurement, in the order of ``initial``.

    A measurement the brief does not name is held at its start, or drawn just inside the anatomy range when it starts
    outside it. A hold the brief asks for keeps the start wherever that lies.
    """
    for name, target in brief.targets.items():
        require(name in initial, f"Unknown measurement in brief: {name}")
        if target.value is not None and name in limits.measurements:
            low, high = limits.bounds(name)
            require(low <= target.value <= high, f"Target {name} = {target.value} is outside the anatomy range {low:.1f} to {high:.1f}")
    goal, tolerance = [], []
    for name, start in initial.items():
        target = brief.targets.get(name)
        if target is not None:
            goal.append(start if target.value is None else target.value)
            tolerance.append(brief.hold_tolerance if target.tolerance is None else target.tolerance)
            continue
        kept, slack = start, brief.hold_tolerance
        if name in limits.measurements:
            low, high = limits.bounds(name)
            if not low <= start <= high:
                inner_low, inner_high = limits.bounds(name, margin=EDGE_MARGIN)
                kept = min(max(start, inner_low), inner_high)
                slack = min(slack, EDGE_TOLERANCE * limits.measurements[name].sd)
        goal.append(kept)
        tolerance.append(slack)
    return np.array(goal), np.array(tolerance)


@dataclass(frozen=True)
class Problem:
    """The objective of one solve, over the flattened coefficients: misses of the measurements in tolerances, and the prior."""
    names: tuple
    goal: np.ndarray
    tolerance: np.ndarray
    origin: np.ndarray            # the start, flattened
    prior: np.ndarray             # stay and spread, per pair of coefficients
    mean: float

    def misses(self, values):
        return (values - self.goal) / self.tolerance

    def objective(self, values, flat):
        miss, away = self.misses(values), flat - self.origin
        return float(miss @ miss + away @ self.prior @ away + self.mean * flat @ flat)

    def held_back(self, flat):
        """Half the slope of the prior: what the prior pulls the coefficients back with."""
        return self.prior @ (flat - self.origin) + self.mean * flat


def prior_matrix(brief, count, modes):
    """Per mode, the segments' departures from the start are charged ``stay`` for their common part and ``spread`` for the rest."""
    together = np.full((count, count), 1.0 / count)
    return np.kron(brief.stay * together + brief.spread * (np.eye(count) - together), np.eye(modes))


@dataclass(frozen=True)
class Solution:
    problem: Problem
    coefficients: np.ndarray      # (S, K)
    scale: float
    start: np.ndarray             # (S, K)
    initial: dict                 # measurement -> value at the start
    final: dict                   # measurement -> value at the result
    rates: np.ndarray             # change of each measurement per unit of each coefficient, at the result
    objective: float
    rounds: int                   # Gauss-Newton rounds taken
    settling: float               # how far, in millimetres, the step that found the solve settled would move a vertex

    @property
    def goal(self):
        return dict(zip(self.problem.names, self.problem.goal.tolist()))

    @property
    def tolerance(self):
        return dict(zip(self.problem.names, self.problem.tolerance.tolist()))

    def misses(self):
        """How far each measurement ends from its goal, in its tolerances (positive is above it)."""
        values = np.array([self.final[name] for name in self.problem.names])
        return dict(zip(self.problem.names, self.problem.misses(values).tolist()))


def solve(model, space, gauge, limits, brief):
    """The coefficients within the bounds that minimise the brief's objective, with what the solve took to get there."""
    count, modes = len(space.masks), len(space.basis)
    start = space.uniform(start_coefficients(brief, space))
    scale = brief.head_scale
    initial = gauge.measure(space.shape(model, start) * scale)
    names = tuple(initial)
    goal, tolerance = goals(brief, limits, initial)
    problem = Problem(names, goal, tolerance, start.reshape(-1).copy(), prior_matrix(brief, count, modes), brief.mean)

    def values(points):
        measured = gauge.measure(points)
        return np.array([measured[name] for name in names])

    def points(flat):
        return space.shape(model, flat.reshape(count, modes)) * scale

    flat = start.reshape(-1).copy()
    now = np.array([initial[name] for name in names])
    cost = problem.objective(now, flat)
    for rounds in range(1, ROUNDS + 1):
        rates = slopes(model, space, scale, flat, now, values)
        weighted = rates / tolerance[:, None]
        gradient = weighted.T @ problem.misses(now) + problem.held_back(flat)
        hessian = weighted.T @ weighted + problem.prior + problem.mean * np.eye(flat.size)
        aim = fit.bounded_minimum(hessian, gradient, flat, BOUND)
        settling = float(np.abs(space.offsets((aim - flat).reshape(count, modes))).max() * scale * measure.MM)
        if settling < SETTLED_MM:
            return Solution(problem=problem, coefficients=flat.reshape(count, modes), scale=scale, start=start, initial=initial,
                            final=dict(zip(names, now.tolist())), rates=rates, objective=cost, rounds=rounds, settling=settling)
        flat, now, cost = descend(problem, flat, aim, cost, gradient, lambda trial: values(points(trial)))
    raise RuntimeError(f"The solve did not settle in {ROUNDS} rounds: its last step still moved the surface by {settling:.4f} mm")


def slopes(model, space, scale, flat, now, values):
    """Forward-difference slope of every measurement along every coefficient at ``flat``; ``now`` are the measurements there."""
    count, modes = len(space.masks), len(space.basis)
    base = space.shape(model, flat.reshape(count, modes)) * scale
    rates = np.empty((len(now), flat.size))
    for segment, mask in enumerate(space.masks):
        reach = mask[:, None] * (STEP * scale)
        for mode, direction in enumerate(space.basis):
            rates[:, segment * modes + mode] = (values(base + reach * direction) - now) / STEP
    return rates


def descend(problem, flat, aim, cost, gradient, measure_at):
    """The first of the step to ``aim`` and its halves along which the measured objective falls far enough.

    ``gradient`` is half the slope of the objective at ``flat``; ``measure_at(coefficients)`` measures a head.
    """
    step = aim - flat
    promised = 2.0 * float(gradient @ step)
    share = 1.0
    for _ in range(HALVINGS):
        # The full step lands exactly on the bounds it reaches; part of it lies between two points within them.
        trial = aim if share == 1.0 else flat + share * step
        measured = measure_at(trial)
        trial_cost = problem.objective(measured, trial)
        if trial_cost <= cost + SUFFICIENT_DECREASE * share * promised:
            return trial, measured, trial_cost
        share *= 0.5
    raise RuntimeError(f"The objective did not fall along the solve's step after {HALVINGS} halvings (it stands at {cost:.6f}); "
                       "the measurements are not smooth enough for their slopes to be trusted")


def opponents(solution, name):
    """What holds measurement ``name`` away from its goal, largest first: ``(what, share)`` pairs.

    Moving the coefficients the way that brings ``name`` closer to its goal, each other part of the objective - another
    measurement, the prior, a coefficient held on its bound - gets worse at some rate. ``share`` is that rate over the
    rate at which ``name`` itself gets better; at the optimum the shares of everything sum to one.
    """
    problem = solution.problem
    values = np.array([solution.final[row] for row in problem.names])
    flat = solution.coefficients.reshape(-1)
    pulls = (solution.rates / problem.tolerance[:, None]) * problem.misses(values)[:, None]
    row = problem.names.index(name)
    toward = -pulls[row]
    own = float(toward @ toward)
    if own == 0.0:
        return []
    on_bound = np.abs(flat) >= BOUND
    terms = {other: float(pulls[index] @ toward) / own for index, other in enumerate(problem.names) if index != row}
    terms["the prior"] = float(problem.held_back(flat) @ toward) / own
    gradient = pulls.sum(axis=0) + problem.held_back(flat)
    terms["the bounds"] = float(-gradient[on_bound] @ toward[on_bound]) / own
    return sorted(((what, share) for what, share in terms.items() if share > 0.0), key=lambda item: -item[1])


def unreached(brief, solution):
    """Measurements the brief names that end more than TARGET_REACH tolerances from their goals, with their misses."""
    misses = solution.misses()
    return {name: misses[name] for name in brief.targets if abs(misses[name]) > TARGET_REACH}


def describe_unreached(solution, far):
    lines = [f"Measurements the brief names end more than {TARGET_REACH} tolerances from their goals:"]
    misses = solution.misses()
    for name, miss in far.items():
        # Only what holds at least a hundredth of the pull is named, at most five of them.
        held = ", ".join(f"{what} {share:.0%}" + (f" (it ends {misses[what]:+.2f} tolerances out)" if what in misses else "")
                         for what, share in opponents(solution, name)[:5] if share >= 0.01) or "nothing in the identity space moves it"
        lines.append(f"  {name} ends at {solution.final[name]:.2f} for a goal of {solution.goal[name]:.2f} "
                     f"+/- {solution.tolerance[name]:.2f} ({miss:+.2f} tolerances). Holding it there, as shares of its own pull: {held}")
    return "\n".join(lines)


def print_table(brief, solution, scores):
    print(f"{'measurement':22s}{'start':>9s}{'goal':>9s}{'result':>9s}{'miss':>8s}{'z':>7s}")
    misses = solution.misses()
    for name, final in solution.final.items():
        start, goal = solution.initial[name], solution.goal[name]
        aimed = f"{goal:9.1f}" if name in brief.targets or abs(goal - start) > 1e-9 else "        -"
        z = f"{scores[name]:7.2f}" if name in scores else ""
        print(f"{name:22s}{start:9.1f}{aimed}{final:9.1f}{misses[name]:8.2f}{z}")


def summarise(brief, solution, total, beyond):
    coefficients = solution.coefficients
    return {
        "largest_coefficient": round(float(np.abs(coefficients).max()), 3),
        "coefficients_at_bound": int((np.abs(coefficients) >= BOUND).sum()),
        "segment_norm": {name: round(float(np.linalg.norm(row)), 2) for name, row in zip(segments.NAMES, coefficients)},
        "segment_distance_from_start": {
            name: round(float(np.linalg.norm(row - first)), 2) for name, row, first in zip(segments.NAMES, coefficients, solution.start)
        },
        "solve_rounds": solution.rounds,
        "solve_objective": round(solution.objective, 4),
        # How far the step that found the solve settled would have moved a vertex, in millimetres.
        "solve_settling_mm": round(solution.settling, 5),
        "target_misses": {name: round(miss, 2) for name, miss in solution.misses().items() if name in brief.targets},
        "anatomy_rms_sd": round(total, 3),
        "beyond_anatomy_limit": beyond,
    }


def run(model, space, gauge, limits, brief_path, output_path, before_writing):
    """Solve the brief and write the identity. A refused face stops here and writes nothing; ``before_writing`` is called
    once the face is accepted, before anything is written."""
    brief = read_brief(brief_path, space)
    solution = solve(model, space, gauge, limits, brief)
    scores, beyond, total = limits.verdict(solution.final)
    print_table(brief, solution, scores)
    summary = summarise(brief, solution, total, beyond)
    print("IDENTITY", json.dumps(summary))
    far = unreached(brief, solution)
    require(not far, describe_unreached(solution, far))
    require(not beyond, f"Measurements beyond {limits.item_limit} SD of the population: {beyond}")
    require(total <= limits.total_limit, f"The face is {total:.2f} SD from the population overall; the limit is {limits.total_limit}")
    notes = {
        "brief": brief_path.name,
        "label": brief.label,
        **summary,
        "measurements_mm": {name: round(value, 2) for name, value in solution.final.items()},
        "anatomy_sd": {name: round(z, 2) for name, z in scores.items()},
    }
    before_writing()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    identity.write(output_path, space, solution.coefficients, solution.scale, notes)


def main(before_writing):
    """The stage. ``before_writing`` is called once the face is accepted, before the identity is written."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--brief", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    model = ict.IctModel.load(ICT_PACK)
    gauge = measure.Gauge(model, identity.region("ears", len(model.neutral)))
    run(model, identity.Space.load(model), gauge, priors.load(), arguments.brief, arguments.output, before_writing)


if __name__ == "__main__":
    # A warning the stage went on past stops it before it writes the identity, and once its work is done.
    main(halt.if_warned)
    halt.if_warned()
