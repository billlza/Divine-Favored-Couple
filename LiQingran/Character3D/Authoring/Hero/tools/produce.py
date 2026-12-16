"""Make a product (``lib/paths.py``, ``lib/products.py``): run its stage in Blender, and put what it made in place whole.

    /Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 -I -B \\
        LiQingran/Character3D/Authoring/Hero/tools/produce.py STAGE [-- ARGUMENTS...]

Blender is started as tools/gate.sh starts it for a render, with the gate's options and, for a product that fixes them,
the threads it runs (``lib/paths.py``), and not while the environment sets
what it, or a library it renders with, takes a setting from, or while lib/ or stages/ hold compiled modules: the gate's
own checks, run from its file (``lib/gate.py``). A stage that runs the body generator is given the four BLENDER_USER_*
settings that point Blender at the generator's isolated profile, and those alone. The stage makes its files in a folder
of its own beside the product's, which it is given as ``--output`` before the ARGUMENTS, and which holds what Blender
prints, as ``log.txt``.

That folder takes the product's place, the earlier product being removed, only once Blender has ended without a failure
within the time the product allows, its log reports no warning or error by the gate's rules, the manifest the stage
wrote names just what it made, from what the product is made from as it was when the run began, and that has not changed
since. Otherwise the earlier product stays as it was, the log is kept beside it as ``<stage>.failed.log``, and the run
ends with the reason. A hang-up, interrupt or termination stops Blender and the run, but for one that comes while the
folders are being exchanged, which is acted on once they are. Only one run at a time makes a product: a second is
refused while the first holds ``<stage>.lock`` beside the product, which the system gives back however the first ends.
"""
import atexit
import contextlib
import fcntl
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

# Bytecode is neither written nor read, as in the stage scripts, however the tool is run (tools/anatomy_report.py says
# why). Under a cache prefix Python looks for bytecode only there; this one stays empty and is removed at exit.
sys.dont_write_bytecode = True
sys.pycache_prefix = tempfile.mkdtemp(prefix="hero-no-bytecode-")
atexit.register(os.rmdir, sys.pycache_prefix)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib import products  # noqa: E402
from lib.gate import Gate  # noqa: E402
from lib.paths import BLENDER, LOG, MPFB_PROFILE, PRODUCTS, REPO, require  # noqa: E402

SIGNALS = {signal.SIGHUP, signal.SIGINT, signal.SIGTERM}
# What the end of a failed run's log shows of it.
TAIL = 4000


def _arguments(argv):
    """The stage named first in ``argv``, and the arguments after ``--`` for it."""
    require(len(argv) >= 1 and (len(argv) == 1 or argv[1] == "--"), __doc__)
    require(argv[0] in PRODUCTS, f"No stage makes a product called {argv[0]}: the products are {sorted(PRODUCTS)}")
    return PRODUCTS[argv[0]], argv[2:]


def profile(product):
    """The settings that point Blender at the body generator's isolated profile, for a stage that runs the generator."""
    if not product.generator:
        return {}
    return {f"BLENDER_USER_{kind}": str(MPFB_PROFILE / kind.lower()) for kind in ("CONFIG", "SCRIPTS", "DATAFILES", "EXTENSIONS")}


@contextlib.contextmanager
def held(product):
    """Holds the lock of ``product`` while the block runs, or stops at once while another run holds it."""
    path = product.folder.with_name(f"{product.stage}.lock")
    with path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError(f"Another run is making {product.stage}: it holds {path}") from None
        yield


def _end_of(log):
    return log.read_bytes()[-TAIL:].decode("utf-8", "replace")


def run_blender(product, options, folder, arguments, environment):
    """How Blender ends the stage of ``product``, run with ``options``, its output folder ``folder`` and ``arguments``,
    in ``environment``, what it prints going into the folder's log: its status. One that has not ended within the time
    the product allows, or whose run is stopped, is stopped with all it started. A product that fixes its threads has
    Blender started with them among its options, before the ``--`` after which it hands everything to the stage."""
    threads = ["--threads", str(product.threads)] if product.threads else []
    command = [str(BLENDER), *options, *threads, "--python", str(product.script), "--", "--output", str(folder), *arguments]
    with (folder / LOG).open("wb") as log, subprocess.Popen(
            command, cwd=REPO, env=environment, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            process_group=0) as blender:
        try:
            return blender.wait(timeout=product.limit)
        except BaseException as stopped:
            # The group may have ended between the timeout and the kill.
            with contextlib.suppress(ProcessLookupError):
                os.killpg(blender.pid, signal.SIGKILL)
            blender.wait()
            if isinstance(stopped, subprocess.TimeoutExpired):
                raise RuntimeError(f"{product.stage} had not ended after {product.limit} s, and was stopped") from stopped
            raise


def accept(product, folder, status, crash, gate, began):
    """Stops unless what the stage of ``product`` made in ``folder`` may take the product's place: Blender ended with
    ``status`` 0, its log reports no warning or error, the folder holds just what the manifest names, made from what has
    the digest ``began``, and what the product is made from still has it. ``crash`` is the crash report Blender left, if
    any, which a failure shows after the end of the log."""
    log = folder / LOG
    require(status == 0, f"{product.stage} stopped (exit {status}); the end of its log:\n{_end_of(log)}"
                         + (f"\nblender.crash.txt:\n{crash}" if crash else ""))
    reports = gate.reports(log)
    if reports:
        line, first = reports[0].split(":", 1)
        raise RuntimeError(f"Blender ended without a failure, but the log of {product.stage} reports a warning or an error "
                           f"(lines that do: {len(reports)}; the first, line {line}: {first})")
    products.verify(product, folder, began)
    now = products.made_from(product)
    require(now == began, f"What {product.stage} is made from changed during the run (digest {began} as it began, {now} now)")


def publish(product, folder):
    """Puts ``folder`` in the place of the product's folder, and removes the earlier one. Hang-ups, interrupts and
    terminations wait until the two folders are exchanged."""
    target = product.folder
    aside = target.with_name(f".{target.name}.replaced.{os.getpid()}")
    held_back = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
    try:
        replacing = target.exists() or target.is_symlink()
        if replacing:
            os.rename(target, aside)
        try:
            os.rename(folder, target)
        except OSError as error:
            if replacing:
                os.rename(aside, target)
            raise RuntimeError(f"cannot put {folder} in the place of {target}, which is as it was: {error}") from error
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, held_back)
    if replacing:
        shutil.rmtree(aside)


def produce(product, arguments, gate):
    """Makes ``product``, its stage run with ``arguments``, through ``gate``'s checks and options."""
    environment = dict(os.environ)
    refusal = f"{product.stage} is not made"
    gate.check_environment(environment, refusal)
    gate.check_bytecode(refusal)
    options = gate.blender_options(environment)
    began = products.made_from(product)
    product.folder.parent.mkdir(parents=True, exist_ok=True)
    failed_log = product.folder.with_name(f"{product.stage}.failed.log")
    with held(product):
        folder = Path(tempfile.mkdtemp(prefix=f"{product.stage}.staging.", dir=product.folder.parent))
        try:
            with tempfile.TemporaryDirectory(prefix=f"hero-{product.stage}-") as scratch:
                status = run_blender(product, options, folder, arguments, {**environment, **profile(product), "TMPDIR": scratch})
                report = Path(scratch) / "blender.crash.txt"
                crash = report.read_text(encoding="utf-8", errors="replace") if report.is_file() else ""
            accept(product, folder, status, crash, gate, began)
            publish(product, folder)
            failed_log.unlink(missing_ok=True)
        except BaseException:
            if (folder / LOG).is_file():
                shutil.copyfile(folder / LOG, failed_log)
            raise
        finally:
            if folder.exists():
                shutil.rmtree(folder)
    return began


def _stop(number, frame):
    """A hang-up or termination ends the run as an interrupt does, through every clearing up on the way, with the usual
    status (129, 143)."""
    raise SystemExit(128 + number)


def main(argv):
    """Makes the product ``argv`` names, and prints its stage and the digest of what it was made from; a run that is
    refused ends with status 1 and the reason on the error stream."""
    for number in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(number, _stop)
    try:
        product, arguments = _arguments(argv)
        began = produce(product, arguments, Gate(caller=Path(__file__).name))
    except RuntimeError as refused:
        print(f"{Path(__file__).name} STOPPED: {refused}", file=sys.stderr)
        raise SystemExit(1) from refused
    print(f"PRODUCED {product.stage} {began}")


if __name__ == "__main__":
    main(sys.argv[1:])
