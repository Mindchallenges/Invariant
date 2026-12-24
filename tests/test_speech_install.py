"""ADR-045 increment 11: speaking is installed by hand, asked for first, and
only what the code expects is kept.

``cli/speech_install`` with a network, a compiler and a Homebrew of the test's
own (DEC_ADR_045_I11, ruling 33). Nothing is fetched and nothing is built.
"""

from __future__ import annotations

import hashlib
import io
import stat
import subprocess
import tarfile
from dataclasses import replace
from pathlib import Path

import pytest

from invariant.cli import speech_install
from invariant.cli.speech_install import (
    MODELS,
    SOURCE,
    BrewedProgram,
    BuiltProgram,
    Fetched,
    NotInstalled,
    Speech,
    model_for,
    program_for,
)

BIG, LITTLE = b"large model" * 50, b"small model" * 20


def _tar(**files) -> bytes:
    held = io.BytesIO()
    with tarfile.open(fileobj=held, mode="w:gz") as tar:
        for name, data in (files or {"whisper.cpp-1/CMakeLists.txt": b"project(x)"}).items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return held.getvalue()


def fetched(what: Fetched, data: bytes) -> Fetched:
    return replace(what, size=len(data), sha256=hashlib.sha256(data).hexdigest())


class Net:
    """The network: what lies at each address, and what was asked of it."""

    def __init__(self) -> None:
        self.held, self.asked, self.moved = {}, [], None

    def __call__(self, url, timeout):
        self.asked.append(url)
        if isinstance(self.held[url], Exception):
            raise self.held[url]
        answer = io.BytesIO(self.held[url])
        answer.geturl = lambda: self.moved or url
        return answer


class Prompter:
    def __init__(self, answer="yes") -> None:
        self.answer, self.said, self.asked = answer, [], []

    def say(self, text):
        self.said.append(text)

    def choose(self, question, options, default):
        self.asked.append((question, default))
        return self.answer


class Tools:
    """The compiler: ``subprocess.run`` for cmake and the built program."""

    def __init__(self, folder: Path) -> None:
        self.folder, self.calls, self.fails = folder, [], None

    def __call__(self, argv, **_how):
        self.calls.append([str(one) for one in argv])
        if self.fails and self.fails in self.calls[-1]:
            return subprocess.CompletedProcess(argv, 1, stdout=b"", stderr=b"it broke")
        if "--build" in self.calls[-1]:
            made = Path(argv[argv.index("--build") + 1]) / "bin" / "whisper-cli"
            made.parent.mkdir(parents=True)
            made.write_bytes(b"program")
        return subprocess.CompletedProcess(argv, 0, stdout=b"", stderr=b"")


class World:
    def __init__(self, tmp_path, monkeypatch) -> None:
        self.folder = tmp_path / "home" / "speech"
        self.net, self.tools = Net(), Tools(self.folder)
        self.models = {"turbo": fetched(MODELS["turbo"], BIG),
                       "small": fetched(MODELS["small"], LITTLE)}
        self.source = fetched(SOURCE, _tar())
        self.net.held = {self.models["turbo"].url: BIG, self.models["small"].url: LITTLE,
                         self.source.url: _tar()}
        monkeypatch.setattr(speech_install, "MODELS", self.models)
        self.programs = {"cmake": "/bin/cmake", "c++": "/bin/c++"}
        self.free = 10 ** 12
        self.seconds = 4.0

    def program(self):
        return BuiltProgram(self.folder, source=self.source, run=self.tools,
                            which=self.programs.get, open_url=self.net)

    def speech(self, **more) -> Speech:
        return Speech(self.folder, **{
            "program": self.program(), "open_url": self.net,
            "free": lambda _folder: self.free, "trial": lambda: self.seconds, **more})


@pytest.fixture
def world(tmp_path, monkeypatch):
    return World(tmp_path, monkeypatch)


# -- what is in the code ---------------------------------------------------------------------


def test_what_is_fetched_is_fixed_in_the_code_with_its_size_and_its_hash():
    assert (MODELS["turbo"].size, MODELS["small"].size) == (574_041_195, 190_085_487)
    for one in (*MODELS.values(), SOURCE):
        assert one.url.startswith("https://") and "/main/" not in one.url
        assert len(one.sha256) == 64 and one.size > 1_000_000
        assert one.host in one.url


# -- installing ----------------------------------------------------------------------------


def test_it_says_what_it_fetches_from_where_and_how_large_and_asks_first(world):
    prompter = Prompter("no")
    assert world.speech().install("turbo", prompter) == "Nothing was fetched or installed."
    said = "\n".join(prompter.said)
    for words in ("huggingface.co", "github.com", "MIT", str(world.folder)):
        assert words in said
    assert prompter.asked[0][1] == "no"
    assert world.net.asked == [] and world.tools.calls == [] and not world.folder.exists()


def test_the_sizes_are_said_as_people_read_them():
    assert "574 MB" in speech_install.fetch_line(MODELS["turbo"])
    assert "190 MB" in speech_install.fetch_line(MODELS["small"])


def test_after_a_yes_it_is_there_and_its_owners_alone(world):
    speech = world.speech()
    said = speech.install("turbo", Prompter())
    assert speech.model_path().read_bytes() == BIG
    assert speech.program_path() == world.folder / "whisper-cli"
    assert stat.S_IMODE(speech.model_path().stat().st_mode) == 0o600
    assert stat.S_IMODE(speech.program_path().stat().st_mode) == 0o700
    assert stat.S_IMODE(world.folder.stat().st_mode) == 0o700
    assert sorted(p.name for p in world.folder.iterdir()) == [
        world.models["turbo"].name, "whisper-cli"]
    assert "installed" in said and "4 seconds" in said


def test_nobody_to_ask_is_no_yes(world):
    with pytest.raises(NotInstalled, match="terminal"):
        world.speech().install("turbo", None)
    assert world.net.asked == []


def test_what_is_there_is_not_fetched_again(world):
    world.speech().install("turbo", Prompter())
    world.net.asked.clear()
    prompter = Prompter()
    assert "already" in world.speech().install("turbo", prompter)
    assert world.net.asked == [] and prompter.asked == []


def test_a_program_that_is_on_the_mac_is_used(world):
    world.programs["whisper-cli"] = "/opt/bin/whisper-cli"
    speech = world.speech()
    speech.install("turbo", Prompter())
    assert speech.program_path() == Path("/opt/bin/whisper-cli")
    assert world.net.asked == [world.models["turbo"].url]


def test_the_small_model_takes_the_place_of_the_large_one(world):
    speech = world.speech()
    speech.install("turbo", Prompter())
    prompter = Prompter()
    speech.install("small", prompter)
    assert speech.model_path().read_bytes() == LITTLE
    assert not (world.folder / world.models["turbo"].name).exists()
    assert any("takes the place" in one for one in prompter.said)


def test_the_large_one_stays_while_the_small_one_cannot_be_fetched(world):
    speech = world.speech()
    speech.install("turbo", Prompter())
    world.net.held[world.models["small"].url] = OSError("no network")
    with pytest.raises(NotInstalled, match="no network"):
        speech.install("small", Prompter())
    assert speech.model_path().read_bytes() == BIG


def test_a_slow_mac_is_told_of_the_small_model_and_only_with_the_large(world):
    world.seconds = 31.0
    said = world.speech().install("turbo", Prompter())
    assert "31 seconds" in said and "--model small" in said
    said = world.speech().install("small", Prompter())
    assert "--model small" not in said and "much else to do" in said


@pytest.mark.parametrize("data", [BIG[:-1], BIG + b"x", b"x" * len(BIG), b""])
def test_only_the_file_the_code_expects_is_kept(world, data):
    world.net.held[world.models["turbo"].url] = data
    with pytest.raises(NotInstalled, match="not the file"):
        world.speech().install("turbo", Prompter())
    assert not world.folder.exists() or [p.name for p in world.folder.iterdir()] == ["whisper-cli"]


def test_a_file_that_does_not_end_is_not_read_to_its_end(world):
    class Endless(io.RawIOBase):
        read_so_far = 0

        def read(self, size=-1):
            Endless.read_so_far += size
            return b"x" * size

        def geturl(self):
            return "https://example.org/x"

    with pytest.raises(NotInstalled):
        world.speech(open_url=lambda _url, timeout: Endless()).install("turbo", Prompter())
    assert Endless.read_so_far < 10_000_000


def test_it_follows_nobody_to_an_open_address(world):
    world.net.moved = "http://example.org/model"
    with pytest.raises(NotInstalled, match="https"):
        world.speech().install("turbo", Prompter())


def test_it_needs_the_room_before_it_begins(world):
    world.free = 100
    with pytest.raises(NotInstalled, match="free"):
        world.speech().install("turbo", Prompter())
    assert world.net.asked == []


def test_another_model_is_no_model(world):
    with pytest.raises(NotInstalled, match="turbo, small"):
        world.speech().install("huge", Prompter())


# -- the program -----------------------------------------------------------------------------


def test_it_is_built_beside_the_model_and_the_build_goes(world):
    world.speech().install("turbo", Prompter())
    setup, build, version = world.tools.calls
    assert setup[0] == "/bin/cmake" and "-DBUILD_SHARED_LIBS=OFF" in setup
    assert build[1] == "--build" and "whisper-cli" in build
    assert version[-1] == "--version"
    assert not any("install" in one for one in (*setup, *build))
    assert not list(world.folder.glob(".*"))


@pytest.mark.parametrize("fails", ["-S", "--build", "--version"])
def test_a_build_that_fails_leaves_nothing_and_is_said(world, fails):
    world.tools.fails = fails
    with pytest.raises(NotInstalled, match="it broke"):
        world.speech().install("turbo", Prompter())
    assert world.speech().program_path() is None
    assert world.net.asked == [world.source.url]
    assert not world.folder.exists() or not list(world.folder.iterdir())


def test_what_a_build_needs_is_said_before_anything_is_fetched(world):
    del world.programs["cmake"]
    with pytest.raises(NotInstalled, match="brew install cmake"):
        world.speech().install("turbo", Prompter())
    world.programs["cmake"] = "/bin/cmake"
    del world.programs["c++"]
    with pytest.raises(NotInstalled, match="xcode-select"):
        world.speech().install("turbo", Prompter())
    assert world.net.asked == []


@pytest.mark.parametrize("name", ["../outside", "/outside", "whisper.cpp-1/../../outside"])
def test_an_archive_writes_nowhere_else(world, name):
    data = _tar(**{name: b"x"})
    world.source = fetched(world.source, data)
    world.net.held[world.source.url] = data
    with pytest.raises(NotInstalled):
        world.speech().install("turbo", Prompter())
    assert not list(world.folder.parent.rglob("outside"))


def test_homebrew_installs_it_where_it_has_it_ready(world):
    asked = []

    def install(formula):
        asked.append(formula)
        world.programs["whisper-cli"] = "/opt/homebrew/bin/whisper-cli"
        return 0

    brewed = BrewedProgram(install, which=world.programs.get)
    speech = world.speech(program=brewed)
    prompter = Prompter()
    speech.install("turbo", prompter)
    assert asked == ["whisper.cpp"] and any("Homebrew" in one for one in prompter.said)
    assert speech.program_path() == Path("/opt/homebrew/bin/whisper-cli")
    del world.programs["whisper-cli"]
    failing = world.speech(program=BrewedProgram(lambda _f: 1, which=world.programs.get))
    with pytest.raises(NotInstalled, match="Homebrew"):
        failing.install("small", Prompter())


def test_an_intel_mac_builds_it_since_homebrew_has_none_ready_for_it(tmp_path):
    assert isinstance(program_for("x86_64", tmp_path, brew=lambda _f: 0), BuiltProgram)
    assert isinstance(program_for("arm64", tmp_path, brew=lambda _f: 0), BrewedProgram)


def test_the_model_nobody_named_is_the_one_the_mac_is_fast_enough_for():
    assert (model_for("x86_64"), model_for("arm64")) == ("small", "turbo")
    assert model_for("anything else") in MODELS


# -- what is there, and removing it ------------------------------------------------------------


def test_status_says_what_is_there(world):
    speech = world.speech()
    assert speech.status() == {"program": None, "model": None, "path": None, "ready": False}
    assert "not installed" in speech.status_text()
    speech.install("small", Prompter())
    held = speech.status()
    assert held["model"] == "small" and held["ready"] is True
    assert "190 MB" not in speech.status_text() and "small" in speech.status_text()


def test_half_a_model_is_none(world):
    speech = world.speech()
    speech.install("turbo", Prompter())
    speech.model_path().write_bytes(BIG[:10])
    assert speech.model_path() is None and speech.status()["ready"] is False


def test_removing_asks_and_takes_only_its_own(world):
    speech = world.speech()
    assert "not installed" in speech.remove(Prompter())
    speech.install("turbo", Prompter())
    (world.folder / "mine.txt").write_text("x", encoding="utf-8")
    assert speech.remove(Prompter("no")) == "Nothing was removed."
    assert speech.model_path() is not None
    with pytest.raises(NotInstalled):
        speech.remove(None)
    assert "removed" in speech.remove(Prompter())
    assert [p.name for p in world.folder.iterdir()] == ["mine.txt"]
    (world.folder / "mine.txt").unlink()
    speech.install("small", Prompter())
    speech.remove(Prompter())
    assert not world.folder.exists()


def test_a_program_of_the_macs_own_stays_when_it_is_removed(world):
    world.programs["whisper-cli"] = "/opt/bin/whisper-cli"
    speech = world.speech()
    speech.install("small", Prompter())
    assert "/opt/bin/whisper-cli" in speech.remove(Prompter())


def test_one_sentence_is_timed_with_a_sound_of_its_own():
    now, heard = [0.0], []

    def write_down(sound, languages):
        heard.append((sound[:4], languages))
        now[0] += 7.5
        raise speech_install.NotHeard("No words were heard.")

    assert speech_install.timed(write_down, clock=lambda: now[0]) == 7.5
    assert heard == [(b"RIFF", ("de", "en"))]
