"""``invariant oracle speech``: installing what writes down a spoken answer
(ADR-045 rulings 21 and 33, I11).

Speaking is an extra. Without it the page says so and the user types. With it
two things lie on this Mac: the program ``whisper-cli`` and one model, both
under ``<invariant home>/speech/``. :class:`Speech` installs them, says what is
there and removes them. This is the only code of invariant's that fetches
either, and it runs when somebody at the Mac asks for it.

**Asked first.** Every file is named with where it comes from, how large it is
and its licence before anything is fetched, and the answer is no unless it is
yes. A run that can ask nobody fetches nothing.

**Only the file that is expected.** :data:`MODELS` and :data:`SOURCE` hold the
address, the size and the SHA-256 of each. What arrives is written beside its
place, counted and hashed, and takes its place only if both are right.

**Where the program comes from** differs (:class:`Program`): one that is on
the Mac is used; for a Mac with Apple's chip Homebrew has it ready
(:class:`BrewedProgram`); for one with an Intel chip it has none, and would
compile it with two libraries more, so there it is built from its source in
invariant's own folder and installs nothing on the Mac (:class:`BuiltProgram`).

**One model at a time.** The small one takes the place of the large one where
that is too slow: after an install one sentence is timed, and a Mac that needs
longer than :data:`SLOW_SECONDS` is told so (ruling 33).

The network, the compiler, Homebrew and the prompter are handed in
(``patterns.rst#enterprise.dependency-injection``).
"""

from __future__ import annotations

import array
import hashlib
import io
import math
import os
import shutil
import subprocess
import tarfile
import tempfile
import time
import urllib.request
import wave
from collections.abc import Callable, Sequence
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Protocol
from urllib.parse import urlsplit

from ..core.errors import InvariantError
from ..core.home import invariant_home
from ..core.spoken import NotHeard
from .prompts import Prompter

#: The folder under the invariant home.
SPEECH_DIR = "speech"
PROGRAM = "whisper-cli"
#: What Homebrew calls it. Its old name, ``whisper-cpp``, still leads there.
FORMULA = "whisper.cpp"
#: A sentence that takes longer than this is too slow to wait for (ruling 33).
SLOW_SECONDS = 15.0
#: The languages the timed sound is heard in: two, as the page asks for.
TIMED_LANGUAGES = ("de", "en")

#: Room for a build beside what is fetched.
_BUILD_ROOM = 500_000_000
_STEP = 1 << 20
_TIMEOUT = 60.0


class NotInstalled(InvariantError):
    """It was not installed or removed, and why, for whoever sits at the Mac."""


@dataclass(frozen=True)
class Fetched:
    """A file that is fetched, as it must be (``patterns.rst#domain.value-object``)."""

    name: str
    what: str
    url: str
    size: int
    sha256: str
    licence: str = "MIT"

    @property
    def host(self) -> str:
        return urlsplit(self.url).netloc


_MODELS_AT = "https://huggingface.co/ggerganov/whisper.cpp/resolve"

#: The models, by the name they are asked for with. Sizes and hashes as their
#: publisher gives them, each at the revision that brought the file.
MODELS: dict[str, Fetched] = {
    "turbo": Fetched(
        "ggml-large-v3-turbo-q5_0.bin", "the large speech model",
        f"{_MODELS_AT}/98aa99a0a9db05ae2342309f5096248665f7cba3/ggml-large-v3-turbo-q5_0.bin",
        574_041_195, "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2"),
    "small": Fetched(
        "ggml-small-q5_1.bin", "the small speech model",
        f"{_MODELS_AT}/f281eb45af861ab5e5297d23694b7d46e090c02c/ggml-small-q5_1.bin",
        190_085_487, "ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb"),
}

#: The program's source, version 1.9.6. Homebrew builds from the same file and
#: expects the same hash.
SOURCE = Fetched(
    "whisper.cpp-1.9.6.tar.gz", "the program's source, built here",
    "https://github.com/ggml-org/whisper.cpp/archive/refs/tags/v1.9.6.tar.gz",
    10_064_959, "7ab15dc88022d2425ad94dcffd8abbf1b6d7018089b4e48d6b40780738e0b445")

OpenUrl = Callable[..., Any]


def fetch_line(one: Fetched) -> str:
    """``one`` as it is said before it is fetched."""
    return f"  {one.what}: {one.size // 1_000_000} MB from {one.host} (licence {one.licence})"


def fetch(one: Fetched, folder: Path, open_url: OpenUrl) -> Path:
    """``one`` in ``folder``, whole and as expected, or :class:`NotInstalled`
    and nothing of it."""
    place, part = folder / one.name, folder / f".{one.name}.part"
    seen, count = hashlib.sha256(), 0
    try:
        fd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as out, open_url(one.url, timeout=_TIMEOUT) as answer:
            if urlsplit(answer.geturl()).scheme != "https":
                raise NotInstalled(f"{one.host} led to an address without https.")
            while count <= one.size and (piece := answer.read(_STEP)):
                count += len(piece)
                seen.update(piece)
                out.write(piece)
            out.flush()
            os.fsync(out.fileno())
        if count != one.size or seen.hexdigest() != one.sha256:
            raise NotInstalled(f"What {one.host} sent is not the file that is expected, so it "
                               "was not kept. Nothing of it was used.")
        os.replace(part, place)
    except OSError as exc:
        raise NotInstalled(f"{one.what} could not be fetched: {exc}") from exc
    finally:
        with suppress(OSError):
            part.unlink(missing_ok=True)
    return place


# -- the program -------------------------------------------------------------------------


class Program(Protocol):
    """A way to come by ``whisper-cli`` (``patterns.rst#gof.strategy``)."""

    def path(self) -> Path | None:
        """Where it is, or ``None``."""

    def missing(self) -> str | None:
        """What must be on the Mac first, with how to get it, or ``None``."""

    def lines(self) -> Sequence[str]:
        """What :meth:`install` fetches, as it is said before."""

    def size(self) -> int:
        """The room it needs, in bytes."""

    def install(self) -> None: ...


class BrewedProgram:
    """Homebrew has it ready."""

    def __init__(self, brew: Callable[[str], int],
                 which: Callable[[str], str | None] = shutil.which) -> None:
        self.brew = brew
        self.which = which

    def path(self) -> Path | None:
        found = self.which(PROGRAM)
        return Path(found) if found else None

    def missing(self) -> str | None:
        return None

    def lines(self) -> Sequence[str]:
        return [
            (f"  the program {PROGRAM}: installed on this Mac by Homebrew, as {FORMULA}, with "
             "the libraries it needs (licence MIT)")]

    def size(self) -> int:
        return _BUILD_ROOM

    def install(self) -> None:
        if self.brew(FORMULA) != 0 or self.path() is None:
            raise NotInstalled(f"Homebrew did not install {FORMULA}. Its own words are above.")


class BuiltProgram:
    """Built from its source in invariant's own folder. It needs what a Mac
    that builds software has, and leaves one file."""

    def __init__(self, folder: Path, *, source: Fetched = SOURCE,
                 run: Callable[..., Any] = subprocess.run,
                 which: Callable[[str], str | None] = shutil.which,
                 open_url: OpenUrl = urllib.request.urlopen) -> None:
        self.folder = Path(folder)
        self.source = source
        self.run = run
        self.which = which
        self.open_url = open_url

    def path(self) -> Path | None:
        found = self.which(PROGRAM)
        if found:
            return Path(found)
        own = self.folder / PROGRAM
        return own if own.is_file() else None

    def missing(self) -> str | None:
        if self.which("cmake") is None:
            return "The program is built here, and that needs cmake: brew install cmake"
        if self.which("c++") is None:
            return ("The program is built here, and that needs Apple's command line tools: "
                    "xcode-select --install")
        return None

    def lines(self) -> Sequence[str]:
        return [
            fetch_line(self.source),
            ("    It is compiled in the folder below, which takes some minutes. Homebrew has it "
             "ready for Apple's chips alone.")]

    def size(self) -> int:
        return self.source.size + _BUILD_ROOM

    def install(self) -> None:
        with tempfile.TemporaryDirectory(prefix=".build-", dir=self.folder) as held:
            work = Path(held)
            packed = fetch(self.source, work, self.open_url)
            source, build = _unpacked(packed, work / "source"), work / "build"
            cmake = self.which("cmake") or "cmake"
            self._run([cmake, "-S", source, "-B", build, "-DCMAKE_BUILD_TYPE=Release",
                       # One file that needs no other, and no part it is not asked for.
                       "-DBUILD_SHARED_LIBS=OFF", "-DWHISPER_BUILD_TESTS=OFF",
                       "-DWHISPER_BUILD_SERVER=OFF", "-DWHISPER_SDL2=OFF", "-DGGML_METAL=OFF",
                       "-DGGML_OPENMP=OFF", "-DGGML_CCACHE=OFF"])
            self._run([cmake, "--build", build, "--target", PROGRAM, "--parallel",
                       max(1, (os.cpu_count() or 1) // 2)])
            made = build / "bin" / PROGRAM
            self._run([made, "--version"])
            try:
                os.chmod(made, 0o700)
                os.replace(made, self.folder / PROGRAM)
            except OSError as exc:
                raise NotInstalled(f"The program was not kept: {exc}") from exc

    def _run(self, argv: Sequence[Any]) -> None:
        try:
            done = self.run([str(one) for one in argv], capture_output=True, check=False)
        except OSError as exc:
            raise NotInstalled(f"The program could not be built: {exc}") from exc
        if done.returncode != 0:
            said = (done.stderr or done.stdout).decode("utf-8", "replace").strip()
            raise NotInstalled("The program could not be built. The end of what was said:\n"
                               + "\n".join(said.splitlines()[-10:]))


def _unpacked(packed: Path, into: Path) -> Path:
    """The one folder in the archive, unpacked. Its hash is known by now; a
    name that leads out of ``into`` is refused all the same."""
    try:
        with tarfile.open(packed) as tar:
            if any(one.name.startswith("/") or ".." in PurePosixPath(one.name).parts
                   for one in tar.getmembers()):
                raise NotInstalled("The program's source holds a file that belongs elsewhere.")
            kept = {"filter": "data"} if hasattr(tarfile, "data_filter") else {}
            tar.extractall(into, **kept)
        return next(one for one in into.iterdir() if one.is_dir())
    except (tarfile.TarError, OSError, StopIteration) as exc:
        raise NotInstalled(f"The program's source could not be unpacked: {exc}") from exc


def program_for(machine: str, folder: Path, *, brew: Callable[[str], int]) -> Program:
    """How this kind of Mac comes by the program (``platform.machine()``)."""
    return BrewedProgram(brew) if machine == "arm64" else BuiltProgram(folder)


def model_for(machine: str) -> str:
    """The model that is installed where none is named: the large one takes
    twice as long as a person waits on an Intel Mac (measured, ruling 33)."""
    return "turbo" if machine == "arm64" else "small"


# -- installing, telling, removing ---------------------------------------------------------


class Speech:
    """What of speaking is on this Mac, and what may be done about it."""

    def __init__(self, folder: Path, *, program: Program,
                 open_url: OpenUrl = urllib.request.urlopen,
                 free: Callable[[Path], int] | None = None,
                 trial: Callable[[], float] | None = None) -> None:
        self.folder = Path(folder)
        self.program = program
        self.open_url = open_url
        self.free = free or _free
        #: Times one sentence once both are there; ``None`` times nothing.
        self.trial = trial

    # -- what is there

    def program_path(self) -> Path | None:
        return self.program.path()

    def model(self) -> str | None:
        """The name of the model that is there, whole."""
        return next((name for name, one in MODELS.items() if self._has(one)), None)

    def model_path(self) -> Path | None:
        name = self.model()
        return None if name is None else self.folder / MODELS[name].name

    def _has(self, one: Fetched) -> bool:
        # Its hash was right when it was kept; its size tells a spoiled one
        # without reading half a gigabyte at every question.
        try:
            return (self.folder / one.name).stat().st_size == one.size
        except OSError:
            return False

    def status(self) -> dict[str, Any]:
        program, model = self.program_path(), self.model()
        return {"program": str(program) if program else None, "model": model,
                "path": str(self.model_path()) if model else None,
                "ready": bool(program and model)}

    def status_text(self) -> str:
        held = self.status()
        if held["ready"]:
            return (f"Speaking is installed: the {held['model']} model, {held['path']}, and the "
                    f"program {held['program']}.")
        lacks = [what for what, key in (("the program", "program"), ("a model", "model"))
                 if held[key] is None]
        return (f"Speaking is not installed: {' and '.join(lacks)} missing. "
                "Install it with: invariant oracle speech install")

    # -- changing it

    def install(self, name: str, prompter: Prompter | None) -> str:
        """Fetch and keep what is missing for the model ``name``, after a yes."""
        if name not in MODELS:
            raise NotInstalled(f"There is no model {name!r}. There are: {', '.join(MODELS)}")
        model, before = MODELS[name], self.model()
        needs_program, needs_model = self.program_path() is None, not self._has(model)
        if not needs_program and not needs_model:
            return f"The {name} model and the program are already installed."
        why = self.program.missing() if needs_program else None
        if why is not None:
            raise NotInstalled(why)
        room = (self.program.size() if needs_program else 0) + (model.size if needs_model else 0)
        if self.free(self.folder) < room:
            raise NotInstalled(f"This needs {room // 1_000_000} MB, and the disk has less free.")
        lines = ["To write down a spoken answer on this Mac, this is fetched and kept:"]
        lines += self.program.lines() if needs_program else []
        lines += [fetch_line(model)] if needs_model else []
        lines.append(f"  kept in {self.folder}")
        if before not in (None, name):
            lines.append(f"It takes the place of the {before} model, which is deleted then.")
        lines.append("What you say stays on this Mac; nothing else uses the network.")
        if not _yes(prompter, "\n".join(lines), "Fetch and install this?", "fetch nothing"):
            return "Nothing was fetched or installed."
        self._private_folder()
        if needs_program:
            self.program.install()
        if needs_model:
            fetch(model, self.folder, self.open_url)
        for other, one in MODELS.items():
            if other != name:
                self._delete(self.folder / one.name)
        return f"Speaking is installed, with the {name} model." + self._timed(name)

    def _timed(self, name: str) -> str:
        if self.trial is None:
            return ""
        seconds = self.trial()
        said = f" A short sentence took {seconds:.0f} seconds just now."
        if seconds > SLOW_SECONDS:
            said += " That is long to wait for." + (
                " This Mac is slow or has much else to do." if name == "small" else
                " The small model is faster and hears a little less well: "
                "invariant oracle speech install --model small")
        return said

    def remove(self, prompter: Prompter | None) -> str:
        """Delete what was installed here, after a yes, and nothing else."""
        own = [path for path in (self.folder / PROGRAM,
                                 *(self.folder / one.name for one in MODELS.values()))
               if path.exists()]
        if not own:
            return "Speaking is not installed here, so there is nothing to remove."
        text = "\n".join(["This is deleted:", *(f"  {path}" for path in own)])
        if not _yes(prompter, text, "Delete this?", "delete nothing"):
            return "Nothing was removed."
        for path in own:
            self._delete(path)
        with suppress(OSError):
            self.folder.rmdir()                       # only an empty one goes
        left = self.program_path()
        return "Speaking is removed." + (
            f" The program {left} is the Mac's own and stays." if left else "")

    def _private_folder(self) -> None:
        try:
            self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            os.chmod(self.folder, 0o700)
        except OSError as exc:
            raise NotInstalled(f"{self.folder} could not be made: {exc}") from exc

    @staticmethod
    def _delete(path: Path) -> None:
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            raise NotInstalled(f"{path} could not be deleted: {exc}") from exc


def speech_folder(env=None) -> Path:
    return invariant_home(env) / SPEECH_DIR


def timed(write_down: Callable[[bytes, Sequence[str]], Any],
          clock: Callable[[], float] = time.monotonic) -> float:
    """How many seconds one short recording takes to be written down. The
    sound is a tone: the model works as long on it as on a sentence, and that
    nothing is heard in it is no failure."""
    held = io.BytesIO()
    with wave.open(held, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16_000)
        out.writeframes(array.array("h", (
            int(6000 * math.sin(i / 5)) for i in range(16_000))).tobytes())
    begun = clock()
    with suppress(NotHeard):
        write_down(held.getvalue(), TIMED_LANGUAGES)
    return clock() - begun


def _yes(prompter: Prompter | None, text: str, question: str, no: str) -> bool:
    if prompter is None:
        raise NotInstalled("This asks first, so run it in a terminal on the Mac.")
    prompter.say(text)
    return prompter.choose(question, [("no", no), ("yes", "go on")], "no") == "yes"


def _free(folder: Path) -> int:
    """The free room where ``folder`` is, or will be."""
    there = next(one for one in (folder, *folder.parents) if one.exists())
    return shutil.disk_usage(there).free
