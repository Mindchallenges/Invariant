"""What ``invariant ask`` says to the agent that ran it (ADR-045 I8).

These lines are read by an agent, so they name ids, files and the command to
run next. What the user is shown is the question's own form
(``core/questions``), printed among them as it is.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from typing import Any

NOT_YET = "not answered yet: run it again"

#: A file of a question, by its SHA-256, as a path the agent can read.
PathOf = Callable[[str, str], str]
#: Where an answer was given, in words, by its channel.
Where = Mapping[str, str]


def filed_lines(questions: Sequence[Any], shown: Sequence[str], notes: Sequence[str],
                dialogs: Any) -> str:
    """What stands after filing: the dialog to open, each question as the window
    shows it, and what to do next."""
    ids = " ".join(one.id for one in questions)
    lines = [*(f"Filed as {one.id}." for one in questions), *(
        f"{one.id} is shown as not complete: " + "; ".join(
            f"{lack['part']} {lack['says']}" for lack in one.lacks)
        for one in questions if one.lacks), *(f"note: {note}" for note in notes)]
    forms = [part for form in shown for part in ("", form)]
    asks = dialog_lines(questions, dialogs)
    go_on = f"Go on with everything the answer cannot change, then run: invariant ask wait {ids}"
    if not asks:
        return "\n".join([*lines, "Show your user this:", *forms, "", go_on])
    if dialogs.after_the_form:
        return "\n".join([*lines, "Show your user this first:", *forms, "", *asks,
                          f"Without that tool: {go_on[0].lower()}{go_on[1:]}"])
    return "\n".join([*lines, *asks, "Without that tool, show your user this instead:", *forms,
                      "", go_on])


def dialog_lines(questions: Sequence[Any], dialogs: Any) -> list[str]:
    """How the host's own dialog asks the questions, beside Oracle; none where it cannot."""
    if not dialogs.calls:
        return []
    left = [one.id for one in questions if one.id not in dialogs.asks]
    calls = "this" if len(dialogs.calls) == 1 else "these, one after the other"
    return [
        f"Ask it now with your tool {dialogs.tool}, with exactly {calls}, and change no word:",
        "", *(json.dumps(call, ensure_ascii=False) for call in dialogs.calls), "",
        ("The question then stands in this dialog and in Oracle. The first answer counts and "
         "closes the other place, and you are told what to do."),
        *([(f"Show your user the text of the rest, since no dialog holds {', '.join(left)}, and "
            f"wait for it: invariant ask wait {' '.join(left)}")] if left else [])]


def replied_lines(one: Any, again: Sequence[Any], owed: Sequence[Any], dialogs: Any) -> str:
    """What stands after a reply: another one that is owed first, else the dialog that
    asks again what was filed together and is still open."""
    ids = " ".join(each.id for each in again) or one.id
    if owed:
        asked = "; ".join(f"“{each.question}”" for each in owed)
        return "\n".join([
            ("Your user has the reply. They ask back about another one filed with it, and wait "
             f"for that: {asked}"), f"invariant ask wait {' '.join(each.id for each in owed)}"])
    return "\n".join(["Your user has the reply.",
                      *(dialog_lines(again, dialogs) if dialogs is not None else ()),
                      f"Without that, wait again: invariant ask wait {ids}"])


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
