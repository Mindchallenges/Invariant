"""ADR-045 increment 11: what a recording may be, and how it becomes text.

``oracle/speech`` with sounds the test makes itself and a transcriber of its
own (DEC_ADR_045_D23, DEC_ADR_045_I11). No model runs here.
"""

from __future__ import annotations

import array
import io
import math
import struct
import threading
import wave

import pytest

from invariant.core.spoken import NotHeard, Written
from invariant.oracle import speech
from invariant.oracle.speech import Listener, SoundRefused, recording


def tone(seconds=1.0, loud=6000, rate=16000) -> array.array:
    return array.array("h", (int(loud * math.sin(i / 5)) for i in range(int(seconds * rate))))


def wav(samples=None, *, channels=1, width=2, rate=16000) -> bytes:
    held = io.BytesIO()
    with wave.open(held, "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(width)
        out.setframerate(rate)
        out.writeframes((tone() if samples is None else samples).tobytes())
    return held.getvalue()


class Model:
    def __init__(self, why=None, answer=("Yes.", "en")) -> None:
        self.why, self.answer, self.heard = why, answer, []

    def ready(self):
        return self.why

    def write_down(self, sound, languages):
        self.heard.append((sound, tuple(languages)))
        if isinstance(self.answer, Exception):
            raise self.answer
        return Written(*self.answer)


# -- what a recording may be ----------------------------------------------------------------


def test_plain_sound_is_taken_and_written_anew():
    plain = wav()
    # A block a program put beside the sound, and something behind it.
    beside = b"LIST" + struct.pack("<I", 12) + b"INFOby Anna "
    packed = plain[:12] + beside + plain[12:] + b"behind it"
    packed = packed[:4] + struct.pack("<I", len(packed) - 8 - 9) + packed[8:]
    taken = recording(packed)
    assert taken.sound == plain and taken.seconds == pytest.approx(1.0)
    assert not taken.silent


@pytest.mark.parametrize(("sound", "why"), [
    (b"", "kind"), (b"RIFF", "kind"), (b"OggS" + bytes(40), "kind"),
    (b"\0\0\0\x20ftypM4A " + bytes(40), "kind"),
    (wav(channels=2), "kind"), (wav(rate=44100), "kind"), (wav(width=1), "kind"),
    (wav()[:-10], "broken"), (wav()[:30], "broken"), (wav(array.array("h")), "broken"),
    (wav(tone(120.1)), "long"),
])
def test_anything_else_is_refused_in_words(sound, why):
    with pytest.raises(SoundRefused) as refused:
        recording(sound)
    assert refused.value.why == why
    assert str(refused.value)[0].isupper() and str(refused.value).endswith(".")


def test_the_bytes_are_counted_before_they_are_read(monkeypatch):
    monkeypatch.setattr(speech, "MOST_BYTES", 1000)
    with pytest.raises(SoundRefused) as refused:
        recording(wav())
    assert refused.value.why == "long"


def test_two_minutes_fit_into_the_most_bytes():
    assert recording(wav(tone(120.0))).seconds == pytest.approx(120.0)


@pytest.mark.parametrize("samples", [
    array.array("h", bytes(32000)), tone(1.0, loud=60),
    # A knock is no word.
    array.array("h", bytes(16000)) + tone(0.03, loud=20000) + array.array("h", bytes(16000))])
def test_silence_is_told_by_how_loud_it_is(samples):
    assert recording(wav(samples)).silent


def test_a_short_word_in_a_long_silence_is_no_silence():
    quiet = array.array("h", bytes(64000))
    assert not recording(wav(quiet + tone(0.2, loud=1500) + quiet)).silent


# -- a recording becomes text -----------------------------------------------------------------


def test_it_is_written_down_once_in_the_languages_asked_for():
    model = Model()
    assert Listener(model).listen(wav(), ("de", "en")) == Written("Yes.", "en")
    assert model.heard == [(wav(), ("de", "en"))]


def test_silence_never_reaches_the_model_which_would_write_whole_sentences_over_it():
    model = Model()
    with pytest.raises(NotHeard, match="Nothing was heard"):
        Listener(model).listen(wav(array.array("h", bytes(32000))), ("en",))
    assert model.heard == []


def test_without_a_model_the_reason_is_said_and_nothing_is_asked_of_it():
    model = Model(why="Speaking is not installed on this Mac.")
    assert Listener(model).why_not() == "Speaking is not installed on this Mac."
    with pytest.raises(NotHeard, match="not installed"):
        Listener(model).listen(wav(), ("en",))
    assert model.heard == [] and Listener(Model()).why_not() is None


def test_a_text_without_a_word_is_nothing_heard():
    with pytest.raises(NotHeard):
        Listener(Model(answer=(" ... ", "en"))).listen(wav(), ("en",))


def test_one_at_a_time_on_the_mac():
    inside, go = threading.Event(), threading.Event()

    class Slow(Model):
        def write_down(self, sound, languages):
            inside.set()
            assert go.wait(30)
            return Written("Yes.", "en")

    listener, heard = Listener(Slow()), []
    first = threading.Thread(target=lambda: heard.append(listener.listen(wav(), ("en",))))
    first.start()
    try:
        assert inside.wait(30)
        with pytest.raises(speech.Busy, match="still"):
            listener.listen(wav(), ("en",))
    finally:
        go.set()
        first.join(30)
    assert heard == [Written("Yes.", "en")]
    assert listener.listen(wav(), ("en",)).text == "Yes."


def test_a_model_that_fails_leaves_the_next_one_free():
    model = Model(answer=NotHeard("It took too long."))
    listener = Listener(model)
    for _again in range(2):
        with pytest.raises(NotHeard, match="too long"):
            listener.listen(wav(), ("en",))


def test_no_sound_is_left_in_what_it_answers():
    listener = Listener(Model())
    listener.listen(wav(), ("en",))
    assert not any(isinstance(value, (bytes, bytearray)) for value in vars(listener).values())
    assert "sound" not in repr(recording(wav())) or "RIFF" not in repr(recording(wav()))
