"""Assemble the Metal test's 30 fps game frames with each skill's release-timed foley."""

import argparse
from pathlib import Path
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
AUDIO = ROOT / "Sources/DivineFavoredCoupleApp/Resources/SwordAudio"
# Clips are in story order. Release is a frame index in the game action.
FORMS = (
    ("startled_bough", "惊枝头", "小无相剑 · 第一式", "剑光忽至，枝影随后摇落。", 9, 13),
    ("driving_rain", "雨淋漓", "小无相剑 · 第六式", "由疏至密的四十九道剑影，收作一线。", 10, 32),
    ("dappled_canopy", "树影婆娑", "小无相剑 · 第九式", "衣袖回转，细碎剑光像日色穿过叶隙。", 13, 23),
    ("breaking_waves", "长风破浪", "青莲剑典 · 第一式", "一剑横出，水雾沿两侧浪脊翻起。", 14, 25),
    ("over_cangzhou", "剑凌沧洲", "青莲剑典 · 第二式", "提剑引出银蓝长弧，越过层层水纹。", 19, 31),
    ("white_stag", "白鹿青崖", "青莲剑典 · 第三式", "白虹坠下化作白鹿，剑鸣在蹄影之后。", 19, 32),
    (
        "cloud_without_form",
        "云霓无相",
        "青莲剑典 · 第四式",
        "人剑化云，余雾未散，已在另一处现身。",
        14,
        16,
    ),
    ("dao_one", "道生一剑", "李清然渡劫", "一线素光迎上劫雷，金色雷眼随之裂开。", 34, 47),
)
FPS, RATE, LEAD, TAIL = 30, 32000, 15, 21
W, H, BAR = 1920, 1080, 172
INK, IVORY, MUTED, JADE = (20, 32, 34), (244, 238, 220), (180, 196, 186), (107, 169, 151)
SONG = "/System/Library/Fonts/Supplemental/Songti.ttc"
HEI = "/System/Library/Fonts/STHeiti Medium.ttc"


def font(size, serif=False):
    return ImageFont.truetype(SONG if serif else HEI, size)


def bar(name, school, detail):
    strip = Image.new("RGB", (W, BAR), INK)
    d = ImageDraw.Draw(strip)
    d.line((0, 0, W, 0), fill=JADE)
    d.text((60, 72), name, font=font(78, True), fill=IVORY, anchor="lm")
    d.line((448, 34, 448, 136), fill=(71, 94, 88))
    d.text((498, 48), school, font=font(36), fill=JADE, anchor="lm")
    d.text((496, 110), detail, font=font(44, True), fill=IVORY, anchor="lm")
    return strip


def make(frames, dest):
    dest.mkdir(parents=True, exist_ok=True)
    segments = []
    total = 0
    sheet = Image.new("RGB", (1152, 816), INK)
    pen = ImageDraw.Draw(sheet)
    chapter = [";FFMETADATA1", "title=李清然 · 演武场八式"]
    for i, (key, name, school, note, release, chosen) in enumerate(FORMS):
        images = sorted(frames.glob(key + "-*.jpg"))
        if not images or [p.name for p in images] != [f"{key}-{n:03}.jpg" for n in range(len(images))]:
            raise ValueError(f"Missing or out-of-order frames for {key}")
        with wave.open(str(AUDIO / (key + ".wav")), "rb") as cue:
            if (cue.getnchannels(), cue.getsampwidth(), cue.getframerate()) != (2, 2, RATE):
                raise ValueError(f"Unexpected foley format for {key}")
            sound = cue.readframes(cue.getnframes())
        duration = LEAD + max(len(images) + TAIL, release + round(len(sound) / 4 / RATE * FPS) + 3)
        segments.append((total, duration, images, bar(name, school, note), release, sound))
        chapter.extend(
            ("[CHAPTER]", "TIMEBASE=1/30", f"START={total}", f"END={total + duration}", f"title={name}")
        )
        total += duration
        x = 12 + (i % 4) * 285
        y = 12 + (i // 4) * 397
        # In each tile show a detail of the performer/effect and a wide view of the following beat.
        for n, f in enumerate((max(1, release - 2), chosen)):
            with Image.open(images[f]) as frame:
                im = frame.convert("RGB").resize((278, 156), Image.Resampling.LANCZOS)
                sheet.paste(im, (x, y + n * 158))
        pen.text((x + 2, y + 320), name, font=font(28, True), fill=IVORY)
        pen.text((x + 2, y + 359), school, font=font(16), fill=JADE)
    sheet.save(dest / "SwordForms.jpg", quality=92, subsampling=0)
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        samples = bytearray(round(total * RATE / FPS) * 4)
        for start, _, _, _, release, sound in segments:
            offset = round((start + LEAD + release) * RATE / FPS) * 4
            samples[offset : offset + len(sound)] = sound
        with wave.open(str(temp / "sound.wav"), "wb") as mix:
            mix.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            mix.writeframes(samples)
        (temp / "chapters").write_text("\n".join(chapter) + "\n")
        movie = dest / "SwordFormsInGame.mp4"
        encoder = subprocess.Popen(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pixel_format",
                "rgb24",
                "-video_size",
                f"{W}x{H + BAR}",
                "-framerate",
                str(FPS),
                "-i",
                "pipe:0",
                "-i",
                str(temp / "sound.wav"),
                "-f",
                "ffmetadata",
                "-i",
                str(temp / "chapters"),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-map_metadata",
                "2",
                "-map_chapters",
                "2",
                "-filter:v",
                "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "19",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-movflags",
                "+faststart",
                str(movie),
            ],
            stdin=subprocess.PIPE,
        )
        try:
            panel = Image.new("RGB", (W, H + BAR))
            for _, duration, paths, strip, _, _ in segments:
                panel.paste(strip, (0, H))
                for i, path in enumerate(paths):
                    with Image.open(path) as frame:
                        if frame.size != (W, H):
                            raise ValueError(path)
                        panel.paste(frame, (0, 0))
                    data = panel.tobytes()
                    repeats = (
                        1
                        + (LEAD if i == 0 else 0)
                        + (duration - LEAD - len(paths) if i == len(paths) - 1 else 0)
                    )
                    for _ in range(repeats):
                        encoder.stdin.write(data)
        finally:
            encoder.stdin.close()
            status = encoder.wait()
        if status:
            raise subprocess.CalledProcessError(status, encoder.args)
    print(f"{len(segments)} performances, {total} video frames, {total / FPS:.2f} seconds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "Preview")
    args = parser.parse_args()
    make(args.frames, args.output)
