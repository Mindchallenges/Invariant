"""What ``invariant ask`` says to the agent that ran it (ADR-045 I8).

These lines are read by an agent, so they name ids, files and the command to
run next. What the user is shown is the question's own form
(``core/questions``), printed among them as it is.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

NOT_YET = "not answered yet: run it again"

#: A file of a question, by its SHA-256, as a path the agent can read.
PathOf = Callable[[str, str], str]
#: Where an answer was given, in words, by its channel.
Where = Mapping[str, str]


def filed_lines(questions: Sequence[Any], shown: Sequence[str], notes: Sequence[str]) -> str:
    """What stands after filing: each question as the window shows it, and
    what to do next."""
    lines = []
    for one, form in zip(questions, shown, strict=True):
        lines += [f"Filed as {one.id}. Show your user this:", "", form, ""]
        if one.lacks:
            lines += ["It is shown as not complete: " + "; ".join(
                f"{lack['part']} {lack['says']}" for lack in one.lacks), ""]
    lines += [f"note: {note}" for note in notes]
    ids = " ".join(one.id for one in questions)
    lines.append("Go on with everything the answer cannot change, then run: "
                 f"invariant ask wait {ids}")
    return "\n".join(lines)


def news_lines(news: Any, path_of: PathOf, where: Where) -> str:
    """What a wait brought for one question."""
    one = news.question
    lines = [f"{one.id}: {one.question}"]
    if news.answered:
        lines += answer_lines(one, path_of, where)
    elif not news.asked:
        lines.append(f"  It was taken back: {one.reason}")
    if news.asked:
        lines.append("  Your user asks back:")
        lines += [f"    {said.words}" for said in news.asked]
        if not news.answered:
            lines.append("  The question stays open. Answer what was asked, then wait again: "
                         f"invariant ask reply {one.id} --file <reply.yaml>")
    return "\n".join(lines)


def answer_lines(one: Any, path_of: PathOf, where: Where) -> list[str]:
    """The answer that counts, whole: what was picked, said and sent."""
    given = one.answer
    lines = [f"  {where.get(given.channel, 'Answered')}:"]
    for number in given.choices:
        choice = one.choices[number - 1]
        lines.append(f"    {number}. {choice.title}")
        if choice.signature:
            lines.append("       This answer is no signature. It needs your user's signature: "
                         "file that request now.")
    if given.words:
        lines.append(f"    In their words: {given.words}")
    captions = {shown.file: shown.caption for shown in one.attached}
    for sent in one.uploads:
        if sent.file in given.files:
            what = f"a drawing on “{captions.get(sent.over, '')}”" if sent.over else "a photo"
            lines.append(f"    {what}: {path_of(one.id, sent.file)}")
    if len(one.answers) > 1:
        lines.append("    They changed it: this is the one that counts.")
    return lines


def list_lines(questions: Sequence[Any]) -> str:
    if not questions:
        return "No question is open."
    states = {"put_off": "put off", "answered": "answered, not read"}
    return "\n".join(
        f"{one.id}  {states.get(one.state, one.state)}  {one.project_name}: {one.question}"
        for one in questions)


def show_lines(one: Any, whole: str, path_of: PathOf, where: Where) -> str:
    """One question whole, with the talk. An answer nobody has read is not
    said here: only a wait reads one."""
    lines = [whole]
    if one.talk:
        lines += ["", "Talk:"]
        lines += [f"  {'Your user' if said.by == 'you' else 'You'}: {said.words}"
                  for said in one.talk]
    lines.append("")
    if one.state == "answered":
        lines.append(f"It is answered. Read it with: invariant ask wait {one.id}")
    elif one.state == "read":
        lines += answer_lines(one, path_of, where)
    elif one.state == "taken_back":
        lines.append(f"It was taken back: {one.reason}")
    else:
        lines.append("It is not answered yet.")
    return "\n".join(lines)
