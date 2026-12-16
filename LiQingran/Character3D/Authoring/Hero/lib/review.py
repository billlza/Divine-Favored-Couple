"""The command line and the output folder of a stage that renders pictures for review, one folder for each thing it shows.

Such a stage removes the pictures an earlier run left in the folders of what it shows now, and the files it names in
its folder, before it renders, or a picture of a view since renamed or dropped would be reviewed as this run's. It
removes nothing it did not leave there itself, and nothing at all once it finds one thing it did not leave: what it is
told to clear is checked whole before the first picture goes. The stage runs in Blender; these run in plain Python,
where the tests run them on folders of their own. So do the pictures such a stage reads and writes through ffmpeg
(``pixels``, ``write_picture``) and the films it makes of its frames (``film``); what ffmpeg made before it failed is
removed, so that nothing half made is left to pass for a picture or a film.
"""
import argparse
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from .paths import require

# How a picture's pixels are laid out when it is decoded or encoded, by their number of bytes: ffmpeg's pixel format
# and the PAM tuple type it names it by, red, green and blue, and those and alpha, straight, as Blender saves a picture
# on a transparent film.
LAYOUTS = {3: ("rgb24", b"RGB"), 4: ("rgba", b"RGB_ALPHA")}
# The header ffmpeg writes a picture of a byte a channel under in the PAM format: its width, height, depth and tuple type.
PAM = re.compile(rb"P7\nWIDTH (\d+)\nHEIGHT (\d+)\nDEPTH (\d+)\nMAXVAL 255\nTUPLTYPE ([A-Z_]+)\nENDHDR\n")
# The quality the review's films are made at, as x264's constant rate factor: 18, as Gate 5's turntable (its pack.sh).
FILM_QUALITY = 18
# How a film's frames are named: by one number, as printf writes it, padded with noughts to a width; no other % may be in
# the name, which ffmpeg would read as part of the pattern.
FRAME_PATTERN = re.compile(r"[^%]*%0[1-9]d[^%]*")
# What a PNG begins with: its signature, and the length and the name of its header chunk, whose ninth byte is how many
# bits a channel holds (the PNG specification, 11.2.2).
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR"
PNG_DEPTH = 24


def folder(name):
    """The folder ``--output`` names, as argparse's type for it. An empty or blank name, as an unset or mistyped shell
    variable gives, names none: as a path it would be the folder the stage is run from, whose folders the stage would
    clear of pictures. argparse reports the refusal as a mistake on the command line."""
    if name.strip() == "":
        raise argparse.ArgumentTypeError("names no folder")
    return Path(name)


def chosen(text, names):
    """The names the stage shows, in the order ``--props`` gives them, its ``text`` the names separated by commas;
    every one of ``names`` if it was not given. A name given twice would be rendered twice and cleared twice."""
    if text is None:
        return list(names)
    picked = text.split(",")
    for index, name in enumerate(picked):
        require(name in names, f"--props names {name!r}, which is none of the props: {', '.join(names)}")
        require(name not in picked[:index], f"--props names {name} more than once")
    return picked


def clear(output, folders, files=()):
    """Removes the pictures, ``*.png``, that an earlier run left in ``folders`` under ``output``, which the stage is
    about to render into, and the ``files``, each named directly in ``output``, that it left there. A folder or a file
    not there yet holds nothing to remove. The stage writes its pictures as files into folders it makes, and its files
    as files: a folder or a file named twice, a folder that is a link or not a folder, or a picture or a file that is a
    link or not a file, it did not leave there, and nothing is removed."""
    for index, name in enumerate(folders):
        require(name not in folders[:index], f"The folder {name} is named more than once")
    for index, name in enumerate(files):
        require(name not in files[:index], f"The file {name} is named more than once")
        require(name not in ("", ".", "..") and "/" not in name, f"{name} is not a name of a file directly in the folder")
    stale = []
    for name in folders:
        pictures = output / name
        if pictures.exists(follow_symlinks=False):
            require(pictures.is_dir(follow_symlinks=False), f"{pictures} is not a folder of pictures this stage made")
            stale += sorted(pictures.glob("*.png"))
    for picture in stale:
        require(picture.is_file(follow_symlinks=False), f"{picture} is not a picture this stage left")
    left = [output / name for name in files if (output / name).exists(follow_symlinks=False)]
    for made in left:
        require(made.is_file(follow_symlinks=False), f"{made} is not a file this stage left")
    for made in stale + left:
        made.unlink()


def ffmpeg(program, arguments, made):
    """Runs ``program`` with ``arguments``, making the picture ``made`` afresh, one picture written over the file, and
    never reading the terminal; anything it reports, a warning included, stops the stage (as ``tools/gate.sh`` runs it)."""
    _made(program, [*arguments, "-update", "1"], made)


def film(program, frames, count, seconds, made):
    """Makes ``made``, an H.264 film for review, with ``program`` (ffmpeg) of the ``count`` pictures ``frames`` names
    (a pattern such as ``turn/%04d.png``, numbered from 1, FRAME_PATTERN), played once in ``seconds``, as ``ffmpeg`` runs
    it: in the colours a player shows them in, each frame whole, the film's index at its front so that it starts playing
    at once. Every one of the frames must be there: ffmpeg would make a shorter film of those it found."""
    require(count >= 1 and seconds > 0, f"A film of {count} frames in {seconds} seconds shows nothing")
    require(FRAME_PATTERN.fullmatch(str(frames)) is not None,
            f"{frames} does not number a film's frames: one %0<width>d and no other %")
    missing = [str(frames) % index for index in range(1, count + 1) if not Path(str(frames) % index).is_file()]
    require(not missing, f"A film of {count} frames lacks {', '.join(missing)}")
    _made(program, ["-framerate", f"{count}/{seconds}", "-start_number", "1", "-i", str(frames), "-frames:v", str(count),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(FILM_QUALITY), "-movflags", "+faststart"], made)


def _made(program, arguments, made):
    """Runs ``program`` with ``arguments``, making ``made`` afresh; anything it reports stops the stage."""
    made.unlink(missing_ok=True)
    ran = subprocess.run([str(program), "-nostdin", "-y", "-loglevel", "warning", *arguments, str(made)],
                         stdin=subprocess.DEVNULL, capture_output=True, check=False)
    said = (ran.stdout + ran.stderr).decode("utf-8", "replace").strip()
    if ran.returncode != 0 or said:
        made.unlink(missing_ok=True)
    require(ran.returncode == 0 and not said, f"ffmpeg did not make {made} cleanly (exit {ran.returncode}): {said}")
    require(made.is_file(), f"ffmpeg made no {made}")


def pixels(program, data, channels):
    """The picture whose file's bytes are ``data``, a PNG, as ``program`` (ffmpeg) decodes it: an array of its rows from
    the top, each pixel ``channels`` bytes (LAYOUTS), at the size the decoded picture says it is. The bytes are decoded
    from a copy of them in a folder of their own, so that bytes a caller has checked are the bytes decoded. A picture of
    more than a byte a channel is refused: ffmpeg would decode it into a byte a channel without a word."""
    require(channels in LAYOUTS, f"A picture is decoded into 3 or 4 channels, not {channels!r}")
    require(len(data) > PNG_DEPTH and data.startswith(PNG_SIGNATURE), "The picture's bytes do not begin as a PNG's do")
    require(data[PNG_DEPTH] == 8, f"The picture is {data[PNG_DEPTH]} bits a channel, not a byte")
    layout, kind = LAYOUTS[channels]
    with tempfile.TemporaryDirectory(prefix="hero-picture-") as folder:
        source, made = Path(folder) / "picture.png", Path(folder) / "picture.pam"
        source.write_bytes(data)
        ffmpeg(program, ["-f", "png_pipe", "-i", str(source), "-f", "image2", "-c:v", "pam", "-pix_fmt", layout], made)
        decoded = made.read_bytes()
    header = PAM.match(decoded)
    require(header is not None, "ffmpeg did not decode the picture into a PAM of a byte a channel")
    width, height, depth = (int(header[index]) for index in (1, 2, 3))
    require(depth == channels and header[4] == kind,
            f"ffmpeg decoded the picture into {depth} channels of {header[4].decode()}, not {channels} of {kind.decode()}")
    body = decoded[header.end():]
    require(len(body) == width * height * depth,
            f"ffmpeg decoded the picture into {len(body)} bytes, not the {width * height * depth} of {width} by {height} pixels")
    return np.frombuffer(body, dtype=np.uint8).reshape(height, width, depth)


def write_picture(program, rows, made):
    """Writes ``rows``, a picture's rows from the top with each pixel 3 or 4 bytes (LAYOUTS), as the PNG ``made``, by
    ``program`` (ffmpeg), which keeps every byte."""
    require(isinstance(rows, np.ndarray) and rows.dtype == np.uint8 and rows.ndim == 3 and rows.shape[2] in LAYOUTS
            and rows.shape[0] > 0 and rows.shape[1] > 0, "A picture is rows of pixels of 3 or 4 bytes, at least one of each")
    height, width, channels = rows.shape
    header = f"P7\nWIDTH {width}\nHEIGHT {height}\nDEPTH {channels}\nMAXVAL 255\nTUPLTYPE {LAYOUTS[channels][1].decode()}\nENDHDR\n"
    with tempfile.TemporaryDirectory(prefix="hero-picture-") as folder:
        # Raw pixels in a PAM, whose header gives their layout and size: ffmpeg reads bare raw video with a warning that it
        # guesses the film's length.
        source = Path(folder) / "picture.pam"
        source.write_bytes(header.encode("ascii") + np.ascontiguousarray(rows).tobytes())
        ffmpeg(program, ["-f", "pam_pipe", "-i", str(source), "-frames:v", "1"], made)
