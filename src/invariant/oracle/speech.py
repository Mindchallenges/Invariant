"""A spoken answer becomes text on this Mac (ADR-045 rulings 21 to 23, D23,
I11).

The page records what somebody says and sends it as plain sound.
:func:`recording` says whether it is one this Mac takes, and
:class:`Listener` has it written down through the port :class:`Transcriber`,
which a host fills (``hosts/whisper_cpp``) and the CLI hands in. What the text
means is ``core/spoken``'s.

**One form alone.** WAV, one channel, 16 bits, 16000 a second, two minutes at
most: the page decodes whatever its browser recorded, so nothing here needs a
converter and the standard library reads it all. It is written anew from its
samples, so what a program put beside or behind them goes no further.

**Silence is told first,** by how loud the sound is. A speech model writes
whole sentences over silence, and one of them could be a yes.

**No sound is kept.** It is held in memory for the call and written to no
file, here or by the port, which is asked to do the same. When the call is
over there is the text, or the reason there is none, and :class:`Hearings`
keeps that for the few minutes until it is answered with.
"""

from __future__ import annotations

import array
import io
import re
import secrets
import sys
import threading
import wave
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from operator import mul
from typing import Protocol

from ..core.errors import InvariantError
from ..core.spoken import NotHeard, Written
from .exchange import log_failure

#: The one form a recording has.
CHANNELS = 1
SAMPLE_BYTES = 2
RATE = 16_000
#: The most of it. Two minutes in this form are 3.84 MB.
MOST_SECONDS = 120
MOST_BYTES = 4_000_000

#: Loudness is looked at in pieces of this many samples, 20 milliseconds.
_PIECE = RATE // 50
#: A piece with a voice in it is at least this loud, as the root of the mean
#: square of its samples: some 44 decibels below the loudest. A quiet room is
#: below 55, somebody who speaks low into a phone above 40.
_VOICE = 200
#: So many of them are a word: "ja" has some ten, a knock one or two.
_WORD = 5


class SoundRefused(InvariantError):
    """A recording that is not taken; ``why`` is ``kind``, ``broken`` or
    ``long``, and the message a sentence for whoever spoke."""

    def __init__(self, why: str, message: str) -> None:
        super().__init__(message)
        self.why = why


class Busy(InvariantError):
    """Another recording is being written down."""


class Transcriber(Protocol):
    """Writes down what was said, on this Mac (an Adapter's port,
    ``patterns.rst#gof.adapter``)."""

    def ready(self) -> str | None:
        """Why it cannot, in words for the user, or ``None`` when it can."""

    def write_down(self, sound: bytes, languages: Sequence[str]) -> Written:
        """``sound``, a :attr:`Recording.sound`, as text, in one of
        ``languages``, the likeliest first; :class:`NotHeard` where nothing
        was. The sound is not kept."""


@dataclass(frozen=True)
class Recording:
    """A sound this Mac takes (``patterns.rst#domain.value-object``)."""

    sound: bytes = field(repr=False)
    seconds: float
    #: Nothing in it is loud enough, for long enough, to be a word.
    silent: bool


def recording(sound: bytes) -> Recording:
    """``sound`` written anew from its samples, or :class:`SoundRefused`."""
    if len(sound) > MOST_BYTES:
        raise _too_long()
    if sound[:4] != b"RIFF" or sound[8:12] != b"WAVE":
        raise _other_kind()
    try:
        with wave.open(io.BytesIO(sound)) as held:
            form = (held.getnchannels(), held.getsampwidth(), held.getframerate())
            told = held.getnframes()
            frames = held.readframes(told)
    except (wave.Error, EOFError):
        raise _broken() from None
    if form != (CHANNELS, SAMPLE_BYTES, RATE):
        raise _other_kind()
    if not told or len(frames) != told * SAMPLE_BYTES:
        raise _broken()
    if told > MOST_SECONDS * RATE:
        raise _too_long()
    return Recording(_plain(frames), told / RATE, _silent(frames))


def _other_kind() -> SoundRefused:
    return SoundRefused("kind", "This is not a recording this Mac can take.")


def _broken() -> SoundRefused:
    return SoundRefused("broken", "The recording did not arrive whole. Say it again.")


def _too_long() -> SoundRefused:
    return SoundRefused("long", f"The recording is too long: {MOST_SECONDS // 60} minutes at most.")


def _plain(frames: bytes) -> bytes:
    held = io.BytesIO()
    with wave.open(held, "wb") as out:
        out.setnchannels(CHANNELS)
        out.setsampwidth(SAMPLE_BYTES)
        out.setframerate(RATE)
        out.writeframes(frames)
    return held.getvalue()


def _silent(frames: bytes) -> bool:
    samples = array.array("h", frames)
    if sys.byteorder == "big":
        samples.byteswap()
    least, loud = _VOICE * _VOICE * _PIECE, 0
    for begin in range(0, len(samples), _PIECE):
        piece = samples[begin:begin + _PIECE]
        loud += sum(map(mul, piece, piece)) >= least
        if loud >= _WORD:
            return False
    return True


def _busy() -> Busy:
    return Busy("Another recording is still being written down. Try again in a moment.")


class Listener:
    """Has a recording written down, one at a time: the model takes the whole
    Mac for some seconds, and two at once would both be late."""

    def __init__(self, transcriber: Transcriber) -> None:
        self.transcriber = transcriber
        self._turn = threading.Lock()

    def why_not(self) -> str | None:
        """Why nobody can speak here, in words, or ``None``."""
        return self.transcriber.ready()

    def listen(self, sound: bytes, languages: Sequence[str]) -> Written:
        """What was said, or :class:`NotHeard`, :class:`SoundRefused` or
        :class:`Busy`, each a sentence for whoever spoke."""
        return self.write_down(recording(sound), languages)

    def write_down(self, taken: Recording, languages: Sequence[str]) -> Written:
        """The same of a recording that is known to be one."""
        if taken.silent:
            raise NotHeard("Nothing was heard. Say it again, closer to the phone.")
        why = self.why_not()
        if why is not None:
            raise NotHeard(why)
        if not self._turn.acquire(blocking=False):
            raise _busy()
        try:
            written = self.transcriber.write_down(taken.sound, tuple(languages))
        finally:
            self._turn.release()
        if not re.search(r"\w", written.text):
            raise NotHeard("No words were heard. Say it again.")
        return written


WORKING = "working"
DONE = "done"
NOTHING = "nothing"

#: How long what was heard may still be answered with, and asked for.
KEPT_SECONDS = 600.0


@dataclass(frozen=True)
class Hearing:
    """What became of one recording (``patterns.rst#domain.value-object``).
    ``owner`` is who spoke and to what, ``use`` what for."""

    id: str
    owner: tuple[str, ...]
    use: str
    at: float
    state: str = WORKING
    written: Written | None = None
    #: Why nothing was heard, in words.
    why: str | None = None


def beside(work: Callable[[], None]) -> None:
    """Run ``work`` beside the request that asked for it."""
    threading.Thread(target=work, name="speech", daemon=True).start()


class Hearings:
    """The recordings being written down and, for ten minutes, their texts.

    A busy Mac needs longer than a phone waits, so :meth:`begin` answers at
    once and :meth:`find` is asked until the text is there. In memory alone:
    the sound is given up with the work, and the text with this process.
    """

    def __init__(self, listener: Listener, *, start: Callable[[Callable[[], None]], None] = beside,
                 new_id: Callable[[], str] = lambda: secrets.token_hex(6)) -> None:
        self.listener = listener
        self._start = start
        self._new_id = new_id
        self._held: dict[str, Hearing] = {}
        self._lock = threading.Lock()

    def begin(self, sound: bytes, languages: Sequence[str], *, owner: tuple[str, ...], use: str,
              now: float) -> Hearing:
        """Have ``sound`` written down. :class:`SoundRefused`, :class:`Busy`,
        or :class:`NotHeard` where nothing can be written down here at all."""
        taken = recording(sound)
        why = self.listener.why_not()
        if why is not None:
            raise NotHeard(why)
        hearing = Hearing(self._new_id(), owner, use, now)
        with self._lock:
            self._forget(now)
            if any(one.state == WORKING for one in self._held.values()):
                raise _busy()
            self._held[hearing.id] = hearing
        self._start(lambda: self._work(hearing, taken, tuple(languages)))
        return self.find(hearing.id, owner, now) or hearing

    def _work(self, hearing: Hearing, taken: Recording, languages: tuple[str, ...]) -> None:
        try:
            done = replace(hearing, state=DONE,
                           written=self.listener.write_down(taken, languages))
        except InvariantError as exc:
            done = replace(hearing, state=NOTHING, why=str(exc))
        except Exception as exc:  # noqa: BLE001 - whoever waits for it must be told
            log_failure(exc)
            done = replace(hearing, state=NOTHING, why="It could not be written down on this "
                                                       "Mac. You can type your answer.")
        with self._lock:
            self._held[hearing.id] = done

    def find(self, hearing_id: str, owner: tuple[str, ...], now: float) -> Hearing | None:
        """The hearing, for whoever spoke it alone."""
        with self._lock:
            self._forget(now)
            found = self._held.get(hearing_id)
        return found if found is not None and found.owner == owner else None

    def drop(self, hearing_id: str) -> None:
        """It was answered with, which is done once."""
        with self._lock:
            self._held.pop(hearing_id, None)

    def _forget(self, now: float) -> None:
        # One still being worked on is ended by its own limit of time.
        self._held = {key: one for key, one in self._held.items()
                      if one.state == WORKING or now - one.at <= KEPT_SECONDS}
