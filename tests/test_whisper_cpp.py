"""ADR-045 increment 11: whisper.cpp behind the oracle's Transcriber port.

``hosts/whisper_cpp`` with a program of the test's own in place of
``whisper-cli``: what it is told, what is read of its answer, and what happens
where it is slow, fails or writes nonsense. No model runs here.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from invariant.core.spoken import NotHeard, Written
from invariant.hosts.whisper_cpp import MOST_SECONDS, WhisperCpp

PROGRAM, MODEL = Path("/kept/whisper-cli"), Path("/kept/model.bin")


def said(*texts, language="de") -> bytes:
    return json.dumps({"result": {"language": language},
                       "transcription": [{"text": one} for one in texts]}).encode()


class Program:
    """``subprocess.run``, answering each call with the next of ``answers``."""

    def __init__(self, *answers) -> None:
        self.answers, self.calls, self.now, self.takes = list(answers), [], 0.0, 0.0

    def __call__(self, argv, **how):
        self.calls.append((argv, how))
        self.now += self.takes
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        code, out = answer if isinstance(answer, tuple) else (0, answer)
        return subprocess.CompletedProcess(argv, code, stdout=out, stderr=b"")


def whisper(program, **more) -> WhisperCpp:
    return WhisperCpp(program=lambda: PROGRAM, model=lambda: MODEL, run=program,
                      clock=lambda: program.now, **more)


def _language(argv) -> str:
    return argv[argv.index("-l") + 1]


def test_it_hands_the_sound_over_without_a_file_and_reads_the_answer():
    program = Program(said(" Die zweite, aber", " kleiner."))
    assert whisper(program, threads=6).write_down(b"RIFF", ("de", "en")) == Written(
        "Die zweite, aber kleiner.", "de")
    ((argv, how),) = program.calls
    assert how["input"] == b"RIFF" and how["timeout"] == MOST_SECONDS
    assert argv[:3] == ["/usr/bin/nice", "-n", "10"] and argv[3] == str(PROGRAM)
    assert argv[argv.index("-m") + 1] == str(MODEL) and argv[argv.index("-t") + 1] == "6"
    assert _language(argv) == "auto" and argv[-2:] == ["-f", "-"]
    # No times, no noise words, the answer as JSON on the way it was asked.
    assert {"-nt", "-sns", "-np", "-oj"} <= set(argv) and "-of" not in argv


def test_one_language_alone_is_not_searched_for():
    program = Program(said(" Yes.", language="en"))
    whisper(program).write_down(b"RIFF", ("en",))
    assert _language(program.calls[0][0]) == "en"


def test_a_language_nobody_speaks_here_is_heard_again_in_the_likeliest():
    program = Program(said(" Ja.", language="nn"), said(" Ja.", language="de"))
    program.takes = 10.0
    assert whisper(program).write_down(b"RIFF", ("de", "en")) == Written("Ja.", "de")
    assert [_language(argv) for argv, _how in program.calls] == ["auto", "de"]
    assert program.calls[1][1]["timeout"] == MOST_SECONDS - 10


def test_the_two_together_keep_to_the_time():
    program = Program(said(" Ja.", language="nn"))
    program.takes = MOST_SECONDS
    with pytest.raises(NotHeard, match="too long"):
        whisper(program).write_down(b"RIFF", ("de", "en"))
    assert len(program.calls) == 1


@pytest.mark.parametrize(("answer", "says"), [
    (subprocess.TimeoutExpired("x", 60), "too long"), (OSError("gone"), "could not"),
    ((3, b""), "could not"), (b"", "could not"), (b"[]", "could not"),
    (b'{"result": {}, "transcription": [1]}', "could not"), ((1, said(" Ja.")), "could not")])
def test_a_program_that_fails_is_said_in_words(answer, says):
    with pytest.raises(NotHeard, match=says) as refused:
        whisper(Program(answer)).write_down(b"RIFF", ("de",))
    assert "/kept" not in str(refused.value)


@pytest.mark.parametrize(("texts", "text"), [
    ((" [Musik]", " Ja."), "Ja."), ((" (lacht) Die zweite. *hustet*",), "Die zweite."),
    ((" ♪ Ja. ♪",), "Ja.")])
def test_what_it_writes_of_noises_is_left_out(texts, text):
    assert whisper(Program(said(*texts))).write_down(b"RIFF", ("de",)).text == text


@pytest.mark.parametrize("text", [
    "", " [Musik]", " Untertitel der Amara.org-Community", " Thanks for watching!",
    " Vielen Dank fürs Zuschauen."])
def test_what_it_makes_up_over_noise_is_nothing_heard(text):
    with pytest.raises(NotHeard, match="No words"):
        whisper(Program(said(text))).write_down(b"RIFF", ("de",))


def test_it_says_what_is_missing_in_words():
    ready = WhisperCpp(program=lambda: PROGRAM, model=lambda: MODEL)
    assert ready.ready() is None
    for program, model in ((None, MODEL), (PROGRAM, None)):
        without = WhisperCpp(program=lambda p=program: p, model=lambda m=model: m,
                             run=Program())
        assert "not installed on this Mac" in without.ready()
        with pytest.raises(NotHeard, match="not installed"):
            without.write_down(b"RIFF", ("de",))


def test_it_takes_half_the_processors_and_never_more_than_four(monkeypatch):
    for count, threads in ((16, "4"), (8, "4"), (6, "3"), (1, "1"), (None, "1")):
        monkeypatch.setattr("invariant.hosts.whisper_cpp.os.cpu_count", lambda c=count: c)
        program = Program(said(" Ja."))
        whisper(program).write_down(b"RIFF", ("de",))
        argv = program.calls[0][0]
        assert argv[argv.index("-t") + 1] == threads
