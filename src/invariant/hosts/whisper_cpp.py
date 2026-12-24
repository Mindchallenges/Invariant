"""whisper.cpp behind the oracle's port for writing down speech (ADR-045 D23,
I11).

:class:`WhisperCpp` runs ``whisper-cli`` with a model that lies on this Mac.
Its shape is ``oracle/speech.Transcriber``'s, which it cannot import; the CLI
hands it in (an Adapter, ``patterns.rst#gof.adapter``).

**Nothing touches the disk.** The sound goes in on the program's standard
input and the text comes back as JSON on its standard output, so there is no
file to delete, not even after a crash.

**The language** is found by the model itself where several may be spoken,
which costs the slow half of its work a second time. A single word is easily
taken for a neighbour's language, so one that is not among those asked for is
heard once more in the likeliest of them.

**What a model writes over noise** is left out: words in brackets for what it
heard beside the voice, and the few subtitles' last lines this one is known to
make up. Everything else is what was said, as it wrote it.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from ..core.spoken import NotHeard, Written

#: The longest one recording is worked on, in seconds.
MOST_SECONDS = 60.0
#: Its threads wait for each other at every step, so on a Mac with other work
#: more of them are slower: where four took 15 seconds, eight took 30 to 70.
MOST_THREADS = 4
#: How far it steps back behind other work.
_NICE = ["/usr/bin/nice", "-n", "10"]

_NOISE = re.compile(r"\[[^\]]*\]|\([^)]*\)|\*[^*]*\*|[♪♫]")
_MADE_UP = re.compile(
    r"untertitel(?:ung)? .*|thanks? (?:you )?for watching|vielen dank fürs zuschauen",
    re.IGNORECASE)


class WhisperCpp:
    """Writes down a recording with ``whisper-cli``.

    ``program`` and ``model`` say where each is now, or ``None``: both may be
    installed or removed while the web agent runs.
    """

    def __init__(self, *, program: Callable[[], Path | None], model: Callable[[], Path | None],
                 run: Callable[..., Any] = subprocess.run,
                 clock: Callable[[], float] = time.monotonic,
                 threads: int | None = None) -> None:
        self.program = program
        self.model = model
        self.run = run
        self.clock = clock
        self.threads = threads or max(1, min(MOST_THREADS, (os.cpu_count() or 1) // 2))

    def ready(self) -> str | None:
        """Why nothing can be written down, in words, or ``None``."""
        if self.program() is None or self.model() is None:
            return "Speaking is not installed on this Mac. You can type your answer."
        return None

    def write_down(self, sound: bytes, languages: Sequence[str]) -> Written:
        """``sound`` as text; :class:`NotHeard`, in words, where there is none."""
        until = self.clock() + MOST_SECONDS
        written = self._heard(sound, languages[0] if len(languages) == 1 else "auto", until)
        if written.language not in languages:
            written = self._heard(sound, languages[0], until)
        text = " ".join(_NOISE.sub(" ", written.text).split())
        if not re.search(r"\w", text) or _MADE_UP.fullmatch(text.rstrip(".!")):
            raise NotHeard("No words were heard. Say it again, or type your answer.")
        return Written(text, written.language)

    def _heard(self, sound: bytes, language: str, until: float) -> Written:
        program, model, left = self.program(), self.model(), until - self.clock()
        if program is None or model is None:
            raise NotHeard(str(self.ready()))
        if left <= 0:
            raise _too_long()
        try:
            done = self.run(
                [*_NICE, str(program), "-m", str(model), "-t", str(self.threads), "-l", language,
                 "-nt", "-sns", "-np", "-oj", "-f", "-"],
                input=sound, capture_output=True, timeout=left, check=False)
        except subprocess.TimeoutExpired:
            raise _too_long() from None
        except OSError:
            raise _failed() from None
        if done.returncode != 0:
            raise _failed()
        return _read(done.stdout)


def _read(answer: bytes) -> Written:
    """The text and the language in ``whisper-cli``'s JSON."""
    try:
        document = json.loads(answer.decode("utf-8", "replace"))
        return Written("".join(one["text"] for one in document["transcription"]),
                       document["result"]["language"])
    except (ValueError, KeyError, TypeError):
        raise _failed() from None


def _too_long() -> NotHeard:
    return NotHeard("Writing it down took too long. Say it shorter, or type your answer.")


def _failed() -> NotHeard:
    return NotHeard("It could not be written down on this Mac. You can type your answer.")
