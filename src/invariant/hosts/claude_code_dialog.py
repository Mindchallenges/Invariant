"""Claude Code's question dialog, translated both ways (DEC_ADR_045_B236C).

An Adapter (``patterns.rst#gof.adapter``) between ``AskUserQuestion`` and what
a filed question is in any host's dialog (``core/dialogs``). It knows how a
call, its result and a hook's answer are spelled, and nothing of who waits,
which question was filed, or whether a dialog may open.

**Measured,** not documented: every shape is one that Claude Code
:data:`SEEN_ON` handed its hooks, or took from them, on 2026-12-25.

* A call holds one to four questions, each with two to four choices, and draws
  a row for own words by itself.
* Its ``answers`` are by the question's whole text: one label, or own words. A
  multi-select joins what was taken with ", ", a label with a comma in it in
  quotes; versions before wrote it without. A question the user skipped has no
  entry, and a declined dialog has no result with answers at all.
* The hook ``PermissionRequest`` runs beside the open dialog and closes it with
  its answer: ``allow`` with the ``answers`` filled in, which ``PostToolUse``
  then carries as if they were tapped, or ``deny`` with words for the agent.
* ``PostToolUse`` may show the user a line (``systemMessage``) and tell the
  agent another (``additionalContext``).

A call or a result of another shape asks and answers nothing: a dialog this
module cannot read is left to the user.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

from ..core.dialogs import Asked, Tapped
from ..core.questions import Question

SEEN_ON = "2.1.358"

#: What one call holds, and one question of it.
MOST_QUESTIONS = 4
LEAST_CHOICES, MOST_CHOICES = 2, 4

#: What this module adds to a question whose whole is elsewhere, and takes off again.
REMARK = " (In short. What it is about and what is attached is in Oracle.)"

#: What stands in the tab of a question that was filed alone.
HEADER = "Question"

_JOIN = ", "


class ClaudeCodeDialog:
    """``AskUserQuestion`` and its hooks."""

    name = "AskUserQuestion"

    # -- the call

    def asks(self, given: Any) -> tuple[Asked, ...]:
        """The questions of a call as they were filed, without the remark; none where
        one of them cannot be read, or two have the same words."""
        return tuple(one for _text, one in self._parts(given))

    def _parts(self, given: Any) -> tuple[tuple[str, Asked], ...]:
        """Each question of a call, with the text its answer is found by."""
        found: list[tuple[str, Asked]] = []
        for item in _questions(given):
            text, options = item.get("question"), item.get("options")
            labels = [one.get("label") if isinstance(one, Mapping) else None
                      for one in options] if isinstance(options, list) else [None]
            if not isinstance(text, str) or not all(isinstance(one, str) for one in labels):
                return ()
            found.append((text, Asked(text.removesuffix(REMARK), tuple(labels),
                                      item.get("multiSelect") is True)))
        return tuple(found) if len({text for text, _one in found}) == len(found) else ()

    def dialogs(self, questions: Sequence[Question], *, in_short: bool) -> tuple[dict, ...]:
        """The calls that ask ``questions``, without those a dialog cannot hold, and
        never two with the same words in one, since the answers are told apart by
        them. ``in_short`` says that the whole of each is in Oracle."""
        calls: list[list[dict]] = []
        for one in filter(holds, questions):
            item = _item(one, in_short)
            if (not calls or len(calls[-1]) == MOST_QUESTIONS
                    or item["question"] in [other["question"] for other in calls[-1]]):
                calls.append([])
            calls[-1].append(item)
        return tuple({"questions": items} for items in calls)

    def again(self, given: Mapping[str, Any], parts: Sequence[int]) -> dict:
        """The call that asks some of the questions of ``given``, by their places."""
        return {"questions": [given["questions"][part] for part in parts]}

    # -- what came back

    def tapped(self, payload: Mapping[str, Any]) -> tuple[Tapped | None, ...]:
        """What the user picked and wrote for each question of a call, from the
        payload of its ``PostToolUse``; ``None`` for one that was skipped."""
        given, response = payload.get("tool_input"), payload.get("tool_response")
        answers = response.get("answers") if isinstance(response, Mapping) else None
        if not isinstance(answers, Mapping):
            answers = {}
        found: list[Tapped | None] = []
        for asked, one in self._parts(given):
            text = answers.get(asked)
            found.append(replace(_picked(text.strip(), one), text=text.strip())
                         if isinstance(text, str) and text.strip() else None)
        return tuple(found)

    # -- the hooks' answers

    def answered(self, given: Mapping[str, Any], lines: Sequence[str]) -> dict:
        """Close the open dialog of a call with an answer to each of its questions."""
        answers = {asked: line
                   for (asked, _one), line in zip(self._parts(given), lines, strict=True)}
        return _decision({"behavior": "allow", "updatedInput": {**given, "answers": answers}})

    def closed(self, words: str) -> dict:
        """Close it without one; the agent reads ``words`` and goes on."""
        return _decision({"behavior": "deny", "message": words})

    def told(self, response: Mapping[str, Any], *, agent: str, user: str) -> dict:
        """``response`` of a ``PostToolUse`` with a line for each of the two."""
        before = (response.get("hookSpecificOutput") or {}).get("additionalContext", "")
        said = "\n".join(part for part in (before, agent) if part)
        return {**response, **({"systemMessage": user} if user else {}),
                "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": said}}


#: The one there is.
QUESTION_DIALOG = ClaudeCodeDialog()


def holds(question: Question) -> bool:
    """Whether a dialog can ask it: choices, not too many, each with its own name."""
    names = {one.title.strip() for one in question.choices}
    return (LEAST_CHOICES <= len(question.choices) <= MOST_CHOICES
            and len(names) == len(question.choices))


def _questions(given: Any) -> list[Mapping[str, Any]]:
    items = given.get("questions") if isinstance(given, Mapping) else None
    return items if isinstance(items, list) and all(
        isinstance(one, Mapping) for one in items) else []


def _item(question: Question, in_short: bool) -> dict:
    best = question.recommends.choice if question.recommends is not None else None
    return {
        "question": question.question + (REMARK if in_short else ""),
        "header": question.place or HEADER, "multiSelect": question.many,
        "options": [{"label": one.title, "description": " ".join(part for part in (
            "Recommended." if number == best else "", one.leads_to,
            "It will ask for your sign-off." if one.signature else "") if part)}
            for number, one in enumerate(question.choices, start=1)]}


def _picked(text: str, asked: Asked) -> Tapped:
    """``text`` as the choices it names and the words after them."""
    if not asked.many:
        return (Tapped((asked.choices.index(text) + 1,)) if text in asked.choices
                else Tapped((), text))
    # The longest first, so that a label never hides one it begins.
    spelled = sorted(((form, number) for number, label in enumerate(asked.choices, start=1)
                      for form in (label, json.dumps(label, ensure_ascii=False))),
                     key=lambda one: len(one[0]), reverse=True)
    taken: list[int] = []
    while text:
        found = next(((form, number) for form, number in spelled if number not in taken
                      and (text == form or text.startswith(form + _JOIN))), None)
        if found is None:
            break
        taken.append(found[1])
        text = text[len(found[0]) + len(_JOIN):]
    return Tapped(tuple(sorted(taken)), _unquoted(text))


def _unquoted(text: str) -> str:
    try:
        plain = json.loads(text) if text.startswith('"') else text
    except ValueError:
        return text
    return plain if isinstance(plain, str) else text


def _decision(decision: dict) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": decision}}
