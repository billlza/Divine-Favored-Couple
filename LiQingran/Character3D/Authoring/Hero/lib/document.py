"""The pipeline's JSON documents: read through one envelope checked the same way everywhere, written in one step."""
import json
import os
import sys
from pathlib import Path

from .paths import require


def _unique(pairs):
    names = [name for name, _ in pairs]
    repeated = sorted({name for name in names if names.count(name) > 1})
    require(not repeated, f"repeated names {repeated}")
    return dict(pairs)


def _no_constant(name):
    # JSON has no NaN or Infinity; Python's reader accepts them unless told otherwise.
    raise RuntimeError(f"{name} is not a JSON number")


def parse(path):
    """The JSON value stored at ``path``. A name given twice in one object, or NaN or Infinity, is refused, and so is an
    integer written with more digits than Python reads one by (``sys.get_int_max_str_digits``)."""
    require(path.is_file(), f"{path} is missing")
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique, parse_constant=_no_constant)
    except (ValueError, RuntimeError) as error:
        # ValueError takes in the reader's own errors, those of decoding the bytes, and that of an integer too long.
        raise RuntimeError(f"{path} cannot be read: {error}") from error


def load(path, kind, version, required, optional=()):
    """The document at ``path``: a ``kind`` of this ``version`` with every ``required`` field and nothing outside ``optional``."""
    document = parse(path)
    require(isinstance(document, dict) and document.get("format") == kind, f"{path} is not a {kind} document")
    found = document.get("version")
    require(type(found) is int and found == version, f"{path} is version {found!r} of {kind}; this pipeline reads version {version}")
    names = set(document) - {"format", "version"}
    missing, unknown = sorted(set(required) - names), sorted(names - set(required) - set(optional))
    require(not missing, f"{path} lacks {missing}")
    require(not unknown, f"{path} has unknown fields {unknown}")
    return document


def fields(path, name, value, expected):
    """A nested object of a document, with exactly the ``expected`` field names."""
    require(isinstance(value, dict) and set(value) == set(expected), f"{path}: {name} needs exactly the fields {sorted(expected)}")
    return value


def _finite(value):
    """Whether ``value`` is a number, not a boolean, that a float holds as a finite number.

    JSON can hold a number too large for a float: a decimal reads as infinite, and an integer stays an integer, too
    large to turn into a float. Compared with the largest float, an integer is compared exactly, and an infinite or NaN
    float falls short."""
    return type(value) in (int, float) and abs(value) <= sys.float_info.max


def _shown(value):
    """``value`` as a message names it: an integer too large for a float by its size, which is all that matters of it."""
    return f"an integer of {value.bit_length()} bits" if type(value) is int and abs(value) > sys.float_info.max else repr(value)


def number(path, name, value, low, high):
    """A finite number within ``low`` and ``high``, as a float."""
    require(_finite(value) and low <= value <= high, f"{path}: {name} = {_shown(value)} is outside {low} to {high}")
    return float(value)


def positive(path, name, value):
    """A finite number above zero, as a float."""
    require(_finite(value) and value > 0.0, f"{path}: {name} = {_shown(value)} is not a positive number")
    return float(value)


def finite(path, name, value):
    """A finite number, as a float."""
    require(_finite(value), f"{path}: {name} = {_shown(value)} is not a finite number")
    return float(value)


def write(path, value):
    """Store ``value`` as indented JSON at ``path``. Only finite numbers can be written."""
    replace(path, (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8"))


def replace(path, data):
    """Put ``data`` at ``path`` through a file beside it, so that a reader finds the earlier file or the new one, never a part."""
    path = Path(path)
    partial = path.with_name(f".{path.name}.{os.getpid()}.partial")
    # Created like any other new file (the umask applies), and never over a file that is already there.
    descriptor = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        os.replace(partial, path)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise
