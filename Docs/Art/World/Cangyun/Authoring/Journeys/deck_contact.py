"""Single non-musical shoe impacts for the barge, in 48 kHz stereo.

The sole meets a plank twice, heel then ball. The resonances decay before
the next footfall. The two boards have different stiffness and reflections.
"""

import sys
import wave
from array import array
from math import exp, pi, sin
from pathlib import Path
from random import Random

RATE = 48_000


def contact(left):
    rng = Random("Barge deck | " + ("inboard" if left else "rail"))
    dry = [0.] * round(.417 * RATE)
    load = 1.071 if left else .963
    for start, strength in ((.0003, 1.), (.048 if left else .057, .39)):
        delay = round(start * RATE)
        grit = 0.
        for i in range(len(dry) - delay):
            t = i / RATE
            # Inharmonic plank modes under a short leather impact.
            vibration = sum(
                gain * exp(-decay * t) * sin(2*pi * hz * t * load * (1 + .013 * exp(-163*t)))
                for hz, gain, decay in ((87, .61, 21), (203, .37, 33), (487, .31, 77), (1169, .13, 131))
            )
            grit += .173 * (rng.uniform(-1, 1) - grit)
            edge = rng.uniform(-1, 1) * exp(-361 * t) + .89 * grit * exp(-33 * t)
            dry[i + delay] += strength * (vibration + .47 * edge) * (1 - exp(-1351*t))
    values = []
    for i, value in enumerate(dry):
        for delay, gain in ((441, 1.), (637, .91)):
            deck = .13 * dry[i - delay] if i >= delay else 0.
            rail = .073 * dry[i - 3*delay] if i >= 3*delay else 0.
            values.append((value * gain + deck + rail) * min(1., (len(dry) - 1 - i) / 961.))
    scale = .371 * 32767 / max(map(abs, values))
    pcm = array("h", (round(n * scale) for n in values))
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm.tobytes()


def write_pair(directory):
    for side in ("left", "right"):
        path = directory / f"deck_{side}.wav"
        with path.open("xb") as target, wave.open(target, "wb") as out:
            out.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            out.writeframes(contact(side == "left"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected a directory for the two new WAVs")
    write_pair(Path(sys.argv[1]))
