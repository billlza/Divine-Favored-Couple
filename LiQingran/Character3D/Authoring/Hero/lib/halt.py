"""Every warning stops the stage that raised it; none is printed into a log and passed over.

A stage asks for that itself, with ``on_warnings`` before it imports what it works with and ``if_warned`` once its work
is done, and before it writes what a later stage or a gate reads: Blender's Python takes ``-W error`` neither from its
command line nor from the environment.

From ``on_warnings`` on, every warning is written down and raised as an error, whatever filter was in force. Raised by
Python code, or by C code that hands the error back to Python as numpy does, it stops the stage at the statement that
warned. Blender 5.2 raises a warning of its own, for a property it means to remove, and goes on without looking at what
came of it. The error is then left for the next call into C to fail on (a ``SystemError`` with the warning as its
cause), for Blender to print and clear, or for a call that expects a failure to clear without a word, after which
nothing shows that there was a warning (journal, 2026-11-21). One raised where Python has nowhere to raise it, in a
finaliser, is printed and dropped likewise. ``if_warned`` stops a stage that went on past any of these, and names them.

Not stopped: a warning that a filter put in front of this module's turns away, as numpy, when it is imported, ignores
three messages about the build of its own binaries; a warning raised before ``on_warnings`` or after the stage's last
``if_warned``, as Blender starts and as it ends; and what Blender reports otherwise than through Python's warnings, in
its own log or as an operator's report. For the last two, ``tools/gate.sh`` reads the log of every render before it
records it.
"""
import warnings

from .paths import require

# Every warning raised since ``on_warnings``, as its category, its message and where it was raised. A dictionary for
# its order: a warning raised again and again in one place is written down once.
_raised = {}


def _raise(message, category, filename, lineno, file=None, line=None):
    """Stands in for ``warnings.showwarning``, which Python calls with every warning it is to show, whether Python code
    or C code raised it: writes the warning down and raises it."""
    _raised[f"{category.__name__}: {message} ({filename}:{lineno})"] = None
    raise message


def on_warnings():
    """From here on every warning is written down and raised as an error, in place of whatever the filters in force
    would have done with it."""
    warnings.simplefilter("always")
    warnings.showwarning = _raise


def if_warned():
    """Stops the stage if it went on past a warning raised since ``on_warnings``, naming each with where it was raised.

    It also stops a stage whose warnings are not raised as ``on_warnings`` left them to be, so that none passes for
    having had no warning because none could reach it."""
    require(warnings.showwarning is _raise,
            f"Warnings do not stop this stage: halt.on_warnings() was not called, or {warnings.showwarning!r} has taken its place since")
    require(not _raised, f"Every warning stops the stage, and it went on past: {'; '.join(_raised)}")
