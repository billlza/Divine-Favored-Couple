"""Synthesize the stereo foley cues in the timing of their authored releases."""

from array import array
import math
from pathlib import Path
import random
import sys
import wave

RATE = 32000
DEST = Path(__file__).resolve().parents[4] / "Sources/DivineFavoredCoupleApp/Resources/SwordAudio"
CUES = {
    "startled_bough": (0.64, 0.10, 1010, 0),
    "driving_rain": (1.37, 0.80, 682, 1),
    "dappled_canopy": (1.20, 0.30, 782, 6),
    "breaking_waves": (1.43, 0.30, 372, 2),
    "over_cangzhou": (1.46, 13 / 30, 572, 3),
    "cloud_without_form": (1.12, 0, 445, 4),
    "white_stag": (1.62, 19 / 30, 760, 7),
    "dao_one": (2.27, 11 / 30, 210, 5),
}


def sound(name, seconds, impact, tone, kind):
    rng = random.Random(684 + kind)
    output = array("h")
    filt = [0.0, 0.0]
    slow = [0.0, 0.0]
    phases = [0.0, 0.0]
    for i in range(round(RATE * seconds)):
        t = i / RATE
        stereo = []
        for ch in range(2):
            white = rng.uniform(-1, 1)
            filt[ch] += 0.22 * (white - filt[ch])
            slow[ch] += 0.018 * (white - slow[ch])
            dt = t - impact
            hit = max(0, dt)
            a = math.exp(-3.3 * t) * min(1, t * 23)
            clang = math.exp(-5.4 * hit) * min(1, hit * 160)
            phases[ch] += math.tau / RATE * tone * (1.1 - 0.25 * t / seconds) * (1 + 0.0018 * ch)
            ring = (
                math.sin(phases[ch])
                + 0.37 * math.sin(phases[ch] * 2.71)
                + 0.20 * math.sin(phases[ch] * 4.13)
            ) * 0.22
            if kind == 0:
                v = 0.88 * filt[ch] * a + 0.30 * ring * clang
            elif kind == 1:
                beats = (0.5 + 0.5 * math.cos(math.tau * (8 * t + 14 * t * t) + 0.8 * ch)) ** 4
                v = (
                    0.98 * filt[ch] * (0.10 + 0.82 * beats) * min(1, t * 18) * math.exp(-1.5 * t)
                    + ring * clang
                )
            elif kind == 6:
                leaves = (0.5 + 0.5 * math.cos(math.tau * (6 * t + 5 * t * t) + ch * 0.24)) ** 3
                v = ring * (0.18 + 0.72 * leaves) * a + 0.63 * filt[ch] * clang
            elif kind == 7:
                flute = (
                    math.sin(phases[ch] + 0.19 * math.sin(11 * t))
                    * math.sin(math.pi * min(1, t / 0.79)) ** 2
                )
                v = (
                    0.17 * flute
                    + 0.48 * ring * clang
                    + 0.46 * slow[ch] * a
                    + 0.21 * math.sin(2 * math.pi * 76 * hit) * clang
                )
            elif kind == 2:
                v = (1.7 * slow[ch] + 0.55 * filt[ch]) * a + 0.66 * clang * (
                    0.36 * math.sin(math.tau * (72 * hit - 14 * hit * hit)) + 0.39 * filt[ch]
                )
            elif kind == 3:
                v = (
                    0.58 * filt[ch] * a
                    + 0.55 * ring * clang
                    + 0.22 * math.sin(2.05 * phases[ch]) * math.sin(math.pi * min(1, t / 0.9)) ** 2
                )
            elif kind == 4:
                v = (
                    (0.20 * ring + 1.55 * slow[ch])
                    * (math.sin(math.pi * t / seconds) ** 1.2)
                    * (0.78 + 0.18 * math.sin(7 * t + ch))
                )
            else:
                # A narrow silver onset leaves room for the late, low thunder.
                v = 0.12 * ring * a + clang * (
                    1.65 * slow[ch] + 0.39 * math.sin(math.tau * (62 * hit - 12 * hit * hit))
                )
                v += 0.17 * math.sin(phases[ch] * 3.87) * math.exp(-1.8 * hit) * min(1, hit * 12)
            pan = 0.83 + 0.13 * math.sin(3.4 * t + math.pi * ch)
            fade = min(1, (seconds - t) * 10)
            stereo.append(round(32767 * math.tanh(1.24 * v) * pan * fade))
        output.extend(stereo)
    if sys.byteorder != "little":
        output.byteswap()
    with wave.open(str(DEST / (name + ".wav")), "wb") as wav:
        wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(output)


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    for name, params in CUES.items():
        sound(name, *params)
