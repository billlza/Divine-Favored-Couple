"""tools/gate.sh's own functions, run from Python in the gate scripts' shell: the options Blender is started with, the
checks made before it is started, and the rules its log is read by.

The tests that measure in Blender (``tests/blender_facts.py``) and tools/produce.py, which makes the products, start
Blender through these, and the gate's render.sh runs the same functions from the same file: Blender is started one
way, held to one set of checks, and its log read by one set of rules, whoever starts it.
"""
import contextlib
import os
import signal
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .paths import HERO, REPO

SCRIPT = HERO / "tools" / "gate.sh"
# The gate's functions that are run here end within a second; one that has not after this many has hung.
TIMEOUT = 60


@dataclass(frozen=True)
class Gate:
    """The gate's functions as ``caller`` runs them: from the file ``script``, the messages they print naming
    ``caller``, and one that has not ended after ``timeout`` seconds taken to have hung."""
    caller: str
    script: Path = SCRIPT
    timeout: float = TIMEOUT

    def run(self, function, *arguments, environment=None):
        """How ``function`` ends, run with ``arguments`` in the gate scripts' shell, in ``environment`` (this process's
        when it is None) and from the root of the repository, as the gate runs it: its status, output and error stream.
        One that has not ended in time is stopped, with all it started, and RuntimeError raised."""
        command = ["/bin/bash", "-c", '. "$1" && shift && "$@"', self.caller, str(self.script), function, *arguments]
        with subprocess.Popen(command, cwd=REPO, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, encoding="utf-8", errors="replace", process_group=0) as shell:
            try:
                stdout, stderr = shell.communicate(timeout=self.timeout)
            except BaseException as stopped:
                # The group may have ended between the timeout and the kill.
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(shell.pid, signal.SIGKILL)
                if isinstance(stopped, subprocess.TimeoutExpired):
                    raise RuntimeError(f"{function} of {self.script} had not ended after {self.timeout:g} s") from stopped
                raise
        return subprocess.CompletedProcess(command, shell.returncode, stdout, stderr)

    def _passed(self, function, refusal, environment=None):
        """Raises RuntimeError, ``refusal`` and what the gate said, unless ``function`` ends well without a word."""
        result = self.run(function, environment=environment)
        if (result.returncode, result.stdout, result.stderr) != (0, "", ""):
            raise RuntimeError(f"{refusal} (exit {result.returncode}): {result.stdout}{result.stderr}".rstrip())

    def check_environment(self, environment, refusal):
        """Stops, with ``refusal`` and the reason, while ``environment`` sets what Blender, or a library it renders with,
        takes a setting from, as the gate renders nothing then (gate_check_environment)."""
        self._passed("gate_check_environment", refusal, environment)

    def check_bytecode(self, refusal):
        """Stops, with ``refusal`` and the reason, while lib/ or stages/ hold compiled modules, which can be loaded in
        place of their sources, as the gate renders nothing then (gate_check_bytecode)."""
        self._passed("gate_check_bytecode", refusal)

    def blender_options(self, environment=None):
        """The options the gate starts Blender with for a render, before the script it runs, as its
        gate_blender_options prints them in ``environment`` (this process's when it is None)."""
        result = self.run("gate_blender_options", environment=environment)
        if result.returncode != 0 or result.stderr or not result.stdout:
            raise RuntimeError(f"cannot read the options {self.script} starts Blender with (exit {result.returncode}): "
                               f"{result.stdout}{result.stderr}".rstrip())
        return result.stdout.splitlines()

    def reports(self, log):
        """The lines of the file ``log`` that report a warning or an error, each after its number and a colon, as the gate
        finds them in a render's log (gate_reports)."""
        result = self.run("gate_reports", str(log))
        if result.stderr or result.returncode not in (0, 1) or (result.returncode == 1) != (result.stdout == ""):
            raise RuntimeError(f"cannot read {log} for reports (exit {result.returncode}): {result.stdout}{result.stderr}".rstrip())
        return result.stdout.splitlines()
