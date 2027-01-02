"""Render the short non-musical finger-joint and sleeve contact at tick 270."""

import sys
import wave
from array import array
from math import exp, pi, sin
from pathlib import Path
from random import Random

RATE = 48_000


def contact():
    rng = Random("Fist closing in the side room")
    dry = [0.0] * int(0.74 * RATE)
    # Displaced air at the finger joints, followed by a much quieter
    # recoil. Keep the thumb and the little finger off the same sample.
    for event, gain, scale in ((.001, 1.0, 1.0), (.051, .53, 1.17), (.139, .31, .87)):
        start = round(event * RATE)
        for i in range(round(.117 * RATE)):
            t = i / RATE
            air = rng.uniform(-1, 1) * exp(-710*t)
            knock = sum(
                amplitude * exp(-decay*t) * sin(2*pi*hz*t*(1 + .13*exp(-217*t))*scale)
                for hz, amplitude, decay in ((581, .37, 177), (1447, .27, 351), (311, .43, 136))
            )
            dry[start+i] += gain * (.57*air + knock) * (1 - exp(-4407*t))
    # The sleeve gathers against the wrist. A filtered, aperiodic tail
    # keeps the onset much sharper than the room reflections.
    hiss = 0.
    for i in range(len(dry)):
        t = i / RATE
        hiss += .12 * (rng.uniform(-1, 1) - hiss)
        dry[i] += .17 * hiss * (1 - exp(-157*t)) * exp(-13.7*t)
    values = []
    for i, sample in enumerate(dry):
        for delay, gain in ((673, 1.), (839, .87)):
            bounce = .13*dry[i-delay] if i >= delay else 0.
            return_path = .07*dry[i-3*delay] if i >= 3*delay else 0.
            values.append(gain * sample + bounce + return_path)
    scale = 0.49 * 32767 / max(map(abs, values))
    pcm = array("h", (round(x * scale) for x in values))
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm.tobytes()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected a new WAV path")
    with Path(sys.argv[1]).open("xb") as target, wave.open(target, "wb") as out:
        out.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        out.writeframes(contact())
