"""The verbs of ``invariant ask`` (ADR-045 D18, I8).

An agent files a question, waits for its answer, replies to what is asked
back, hands in what its user typed in the window, or takes the question back.
None of them answers one: ``answered`` hands in words that count only where
the window's own record says that a person typed them.

**Printing an answer is what makes it read,** so it is printed first, the
output is flushed, and then it is marked: an answer lost on the way to the
agent stays unread, and the next wait brings it again.

Each verb is an entry of :data:`VERBS`. What they need is handed in as
:class:`Ports` (``patterns.rst#enterprise.dependency-injection``), so this
module imports no host code; a refusal is the use case's own error, which the
composition root prints with its exit status.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from . import words
from .sources import FolderSources

EXIT_NOT_YET = 1
EXIT_USAGE = 2

#: How long a wait lasts, in minutes: a host ends a command that runs longer
#: than it allows, so an agent waits in turns.
WAIT_MINUTES = 10.0
MOST_MINUTES = 120.0


@dataclass(frozen=True)
class Ports:
    """What the composition root hands the group."""

    #: The use case of a question.
    steps: Any
    #: Who asks: this project, session and window.
    asker: Callable[[], Any]
    get: Callable[[str], Any]
    #: Every question on this machine.
    every: Callable[[], Sequence[Any]]
    #: The questions in a file's content, or a refusal.
    entries: Callable[[Any], Sequence[Mapping[str, Any]]]
    #: A question as its window shows it: in short, or whole with no page.
    form: Callable[[Any], str]
    whole: Callable[[Any], str]
    #: The calls of the host's own question tool that ask some questions, with its name,
    #: the ids they ask, and whether the window shows the whole text first.
    dialogs: Callable[[Sequence[Any]], Any]
    #: What was filed with a question and is still open: those a dialog may ask again,
    #: and those the user asked back about, which wait for a reply first.
    again: Callable[[Any], tuple[Sequence[Any], Sequence[Any]]]
    #: The text of a page of the project's documents.
    page: Callable[[str, str | None], bytes]
    #: Where a file of a question is.
    path_of: Callable[[str, str], str]
    #: Where an answer was given, in words, by its channel.
    where: Mapping[str, str]
    #: Prints a payload or its text, as every command does.
    emit: Callable[[Any, Any, str], int]


class _Unreadable(Exception):
    """The file named on the command line cannot be read as YAML."""


def ask_command(args: Any, ports: Ports) -> int:
    """Run the verb ``args.verb`` names."""
    try:
        return VERBS[args.verb].run(args, ports)
    except _Unreadable as exc:
        ports.emit(args, {"error": str(exc)}, str(exc))
        return EXIT_USAGE


def _yaml(path: str) -> Any:
    try:
        return yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise _Unreadable(f"{path} cannot be read: {exc}") from exc


def _sources(path: str, ports: Ports) -> FolderSources:
    return FolderSources(Path(path).absolute().parent, ports.page)


# -- the verbs -------------------------------------------------------------------------


def _file(args: Any, ports: Ports) -> int:
    done = ports.steps.file(ports.entries(_yaml(args.file)), ports.asker(),
                            _sources(args.file, ports))
    shown = [ports.form(one) for one in done.questions]
    dialogs = ports.dialogs(done.questions)
    payload = {"questions": [
        {"id": one.id, "place": one.place, "shown": form, "lacks": list(one.lacks)}
        for one, form in zip(done.questions, shown, strict=True)], "notes": list(done.notes),
        "dialogs": [dict(call) for call in dialogs.calls]}
    return ports.emit(args, payload,
                      words.filed_lines(done.questions, shown, done.notes, dialogs))


def _wait(args: Any, ports: Ports) -> int:
    news = ports.steps.wait(args.questions, seconds=args.minutes * 60)
    if not news:
        ports.emit(args, {"news": [], "says": words.NOT_YET}, words.NOT_YET)
        return EXIT_NOT_YET
    _tell(args, ports, news)
    return 0


def _tell(args: Any, ports: Ports, news: Sequence[Any], lead: str = "") -> None:
    """Print ``news`` and, once it is out, say that it was read."""
    payload = {"news": [_payload(one, ports) for one in news], "says": lead}
    ports.emit(args, payload, "\n\n".join(
        [*([lead] if lead else []), *(
            words.news_lines(one, ports.path_of, ports.where) for one in news)]))
    sys.stdout.flush()
    ports.steps.read(news)


def _payload(news: Any, ports: Ports) -> dict[str, Any]:
    one = news.question
    return {
        "id": one.id, "question": one.question, "state": one.state, "reason": one.reason,
        "answer": one.answer.to_dict() if news.answered else None,
        "files": {sha: ports.path_of(one.id, sha) for sha in one.answer.files}
        if news.answered else {},
        "asked": [said.words for said in news.asked]}


def _reply(args: Any, ports: Ports) -> int:
    more = _yaml(args.file)
    if not isinstance(more, Mapping):
        raise _Unreadable(f"{args.file} holds no reply: write words, and where you add some, "
                          "choices and attached, as in the question's file.")
    one = ports.steps.reply(args.question, more, _sources(args.file, ports),
                            session=ports.asker().session)
    again, owed = ports.again(one)
    dialogs = ports.dialogs(again) if again and not owed else None
    return ports.emit(args, {"id": one.id}, words.replied_lines(one, again, owed, dialogs))


def _answered(args: Any, ports: Ports) -> int:
    done = ports.steps.answer(args.question, choices=args.choice or (), words=args.words,
                              channel="window")
    # The words are in this window, but what counts is what was kept, so it
    # is told as a wait would tell it.
    news = ports.steps.wait([args.question], seconds=0)
    lead = "" if done.counted else ("It was answered already, so these words changed nothing. "
                                    "This is the answer that counts:")
    _tell(args, ports, news, lead)
    return 0 if done.counted else EXIT_NOT_YET


def _withdraw(args: Any, ports: Ports) -> int:
    one = ports.steps.withdraw(args.question, args.reason, session=ports.asker().session)
    return ports.emit(args, {"id": one.id, "state": one.state},
                      "The question is taken back, and your user is shown why.")


def _list(args: Any, ports: Ports) -> int:
    held = [one for one in ports.every() if one.state in ("open", "put_off", "answered")]
    payload = {"questions": [
        {"id": one.id, "state": one.state, "project": one.project_name,
         "session": one.session, "question": one.question} for one in held]}
    return ports.emit(args, payload, words.list_lines(held))


def _show(args: Any, ports: Ports) -> int:
    one = ports.get(args.question)
    payload = one.to_dict()
    if one.state == "answered":
        payload.pop("answers")
    lines = [words.show_lines(one, ports.whole(one), ports.path_of, ports.where)]
    if one.state == "open":
        lines += words.dialog_lines([one], ports.dialogs([one]))
    return ports.emit(args, payload, "\n".join(lines))


# -- the parser ------------------------------------------------------------------------


def _minutes(text: str) -> float:
    try:
        minutes = float(text)
    except ValueError:
        minutes = 0.0
    if not 0 < minutes <= MOST_MINUTES:
        raise argparse.ArgumentTypeError(f"give a number of minutes up to {MOST_MINUTES:g}")
    return minutes


def _one(parser: Any) -> None:
    parser.add_argument("question", metavar="id")


def _file_arguments(parser: Any) -> None:
    parser.add_argument("file", metavar="questions.yaml")


def _wait_arguments(parser: Any) -> None:
    parser.add_argument("questions", metavar="id", nargs="+")
    parser.add_argument("--minutes", type=_minutes, default=WAIT_MINUTES,
                        help=f"how long to wait (default {WAIT_MINUTES:g}, at most "
                        f"{MOST_MINUTES:g})")


def _reply_arguments(parser: Any) -> None:
    _one(parser)
    parser.add_argument("--file", required=True, metavar="reply.yaml")


def _answered_arguments(parser: Any) -> None:
    _one(parser)
    parser.add_argument("--choice", type=int, action="append", metavar="n",
                        help="the choice you read in their words, by its number")
    parser.add_argument("--words", required=True, help="exactly what they typed")


def _withdraw_arguments(parser: Any) -> None:
    _one(parser)
    parser.add_argument("--reason", required=True, help="why it is no longer needed")


@dataclass(frozen=True)
class Verb:
    """One verb of the group: its help, its arguments and what it does."""

    help: str
    arguments: Callable[[Any], None]
    run: Callable[[Any, Ports], int]


VERBS: Mapping[str, Verb] = {
    "file": Verb("ask your user: check the questions in a file and file them, or name what is "
                 "missing", _file_arguments, _file),
    "wait": Verb("wait for the answer, or for what your user asks back", _wait_arguments, _wait),
    "reply": Verb("answer what your user asked back; the question stays open", _reply_arguments,
                  _reply),
    "answered": Verb("hand in what your user typed in this window", _answered_arguments,
                     _answered),
    "withdraw": Verb("take a question back, with a reason your user is shown",
                     _withdraw_arguments, _withdraw),
    "list": Verb("every question that is open, or answered and not read", lambda _parser: None,
                 _list),
    "show": Verb("one question, whole", _one, _show),
}


def add_arguments(parser: Any, run: Callable[[Any], int] | None = None,
                  parents: Sequence[Any] = ()) -> None:
    """Give ``parser``, the group's, its verbs, each run by ``run``. ``parents``
    are the options every command that asks for a session has."""
    group = parser.add_subparsers(dest="verb", required=True)
    for name, verb in VERBS.items():
        made = group.add_parser(name, help=verb.help, parents=list(parents))
        verb.arguments(made)
        if run is not None:
            made.set_defaults(func=run)
