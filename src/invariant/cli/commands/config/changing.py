"""``invariant config set``: one setting, in one project or in all (ADR-045 I17).

Shows what changes, asks where it gets looser, writes and commits. A person at
a terminal types their yes and a name; anybody else names a signer, and the
passkey is asked on the oracle page. What can go wrong with a dangerous change
stands directly above the question.

What it needs is handed in as :class:`Ports`
(``patterns.rst#enterprise.dependency-injection``), so this module imports no
host code: a plan, a place and a yes are the use case's own values.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

QUESTION = "Change it?"
NOBODY_TO_ASK = ("This needs your word, and there is no terminal here to give it at. Name who "
                 "signs it with --to, or run it at a terminal of your own")
WHO_AND_WHY = "At a terminal, say who allows it with --by and why with --reason"
FROM_NEXT = "It holds from the next task on."
FOR_EVERY = "It holds for every project without a value of its own."


@dataclass(frozen=True)
class Ports:
    """What the composition root hands the command."""

    #: The places a change is made in, by the arguments, and the projects that
    #: could not be read, each with why.
    places: Callable[[Any, bool], tuple[Sequence[Any], Sequence[tuple[str, str]]]]
    #: The use case (``domains/settings.Settings``).
    use: Any
    #: The setting a key is, a typed value of it, and the change wanted.
    find: Callable[[str], Any]
    read: Callable[[Any, str], Any]
    wanted: Callable[..., Any]
    #: A person's yes: who and why.
    granted: Callable[[str, str], Any]
    #: Nobody allowed it; and what the arguments say together is refused.
    refused: type[Exception]
    usage: Callable[[str], Exception]
    #: Is a person at this terminal, who may be asked?
    terminal: Callable[[Any], bool]
    ask: Callable[[str], str]
    #: The passkey's way, for the signer named.
    signed: Callable[[str, str | None], Any]
    emit: Callable[[Any, Any, str], int]
    #: Does the terminal show colours?
    colours: Callable[[], bool] = lambda: False


def add_set_arguments(parser: Any) -> None:
    parser.add_argument("key", help="the setting's key, as 'invariant config show' names it")
    parser.add_argument("value", nargs="?", help=(
        "a choice's own word, a number, hours as 8-20, entries with commas, a mapping as YAML, "
        "else the text as it is"))
    parser.add_argument("--unset", action="store_true",
                        help="take the value out, so the one below it shows again")
    parser.add_argument("--project", action="append", default=[], metavar="NAME",
                        help="a registered project by name or path; may be repeated")
    parser.add_argument("--all-projects", action="store_true",
                        help="every registered project, each at its own level")
    parser.add_argument("--level", help=(
        "where it is written: the project's own level unless given; 'user' writes your default "
        "for every project"))
    parser.add_argument("--by", help="who allows it, at a terminal")
    parser.add_argument("--reason", help="why it is allowed")
    parser.add_argument("--to", metavar="SIGNER", help="ask this signer's passkey on the oracle page")
    parser.add_argument("--files-moved", action="store_true",
                        help="the files this setting names lie in the new place already")
    parser.add_argument("--dry-run", action="store_true", help="say what it would do")
    parser.add_argument("--if-plan", metavar="DIGEST",
                        help="refuse unless the change is still the one this digest names")


def set_command(args: Any, ports: Ports) -> int:
    wanted = _wanted(args, ports)
    mac = ports.find(args.key).entry.on == "mac"
    if mac and (args.project or args.all_projects):
        raise ports.usage(f"{args.key} belongs to this Mac, not to a project")
    places, unread = ports.places(args, mac)
    plan = ports.use.plan(wanted, places)
    if args.if_plan is not None and args.if_plan != plan.digest:
        raise ports.usage("the change is not the one that was shown any more; nothing was written")
    if args.dry_run or plan.refused is not None:
        return _not_written(args, ports, plan, unread)
    try:
        done = ports.use.apply(plan, places, _approval(args, ports, plan))
    except ports.refused as exc:
        return ports.emit(args, {**_document(plan, unread), "written": False,
                                 "refused": exc.said, "kind": exc.kind, "request": exc.request},
                          f"{_said(exc)} Nothing was written.") or 1
    return _written(args, ports, done, unread)


def _said(exc: Any) -> str:
    if exc.kind == "waiting":
        return (f"Not signed yet: request {exc.request} still waits on the oracle page. Sign it "
                f"there, then run the same command again.")
    if exc.kind == "held":
        return f"{exc.said} The signature is not used up: run the same command again."
    return exc.said if exc.said.endswith(".") else f"{exc.said}."


def _wanted(args: Any, ports: Ports) -> Any:
    if args.unset == (args.value is not None):
        raise ports.usage("give a value, or --unset")
    if args.files_moved and not ports.terminal(args):
        raise ports.usage("--files-moved is for a person at a terminal, who moved them")
    found = ports.find(args.key)
    value = None if args.unset else ports.read(found, args.value)
    return ports.wanted(args.key, value, unset=args.unset, files_moved=args.files_moved)


def _approval(args: Any, ports: Ports, plan: Any) -> Any:
    if not plan.locked:
        return Typed(ports, "", "")  # nobody is asked
    if args.to is not None:
        return ports.signed(args.to, args.reason)
    if not ports.terminal(args):
        raise ports.refused(NOBODY_TO_ASK)
    if not (args.by or "").strip() or not (args.reason or "").strip():
        raise ports.refused(WHO_AND_WHY)
    return Typed(ports, args.by.strip(), args.reason.strip())


@dataclass(frozen=True)
class Typed:
    """A person's yes at the Mac's keyboard."""

    ports: Ports
    by: str
    reason: str

    def ask(self, plan: Any, ready: Callable[[], str | None]) -> Any:
        print("\n".join(shown(plan, self.ports.colours())))
        try:
            answer = self.ports.ask(f"{QUESTION} [y/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("y", "yes"):
            raise self.ports.refused("You said no.", "declined")
        why = ready()
        if why is not None:
            raise self.ports.refused(why, "refused")
        return self.ports.granted(self.by, self.reason)


def shown(plan: Any, colours: bool = False) -> list[str]:
    """What changes in each place, and last what can go wrong with it."""
    lines = [_line(plan, step) for step in plan.steps]
    if plan.warning is not None:
        warning = f"!! WARNING: {plan.warning}"
        lines.append(f"\033[1;31m{warning}\033[0m" if colours else warning)
    return lines


def _line(plan: Any, step: Any) -> str:
    where = f"{plan.found.name}, {step.where}"
    if step.left_out is not None:
        return f"{where}: {step.was_says}. {step.left_out}"
    return f"{where}: {step.was_says} -> {step.becomes_says}"


def _document(plan: Any, unread: Sequence[tuple[str, str]]) -> dict[str, Any]:
    return {
        "key": plan.wanted.key, "name": plan.found.name, "plan": plan.digest,
        "was": plan.was_says, "becomes": plan.becomes_says, "locked": plan.locked,
        "warning": plan.warning, "refused": plan.refused,
        "steps": [{"name": s.name, "was": s.was_says, "becomes": s.becomes_says,
                   "locked": s.locked, "refused": s.left_out} for s in plan.steps],
        "unread": [{"name": name, "why": why} for name, why in unread],
    }


def _unread(unread: Sequence[tuple[str, str]]) -> list[str]:
    return [f"{name} could not be read: {why}" for name, why in unread]


def _not_written(args: Any, ports: Ports, plan: Any, unread: Sequence[tuple[str, str]]) -> int:
    lines = [*shown(plan), *_unread(unread)]
    if plan.locked and plan.refused is None:
        lines.append("It needs your word before it is written.")
    lines.append("Nothing was written.")
    status = ports.emit(args, {**_document(plan, unread), "written": False}, "\n".join(lines))
    return status or (1 if plan.refused is not None else 0)


def _written(args: Any, ports: Ports, done: Any, unread: Sequence[tuple[str, str]]) -> int:
    lines = []
    for step, planned in zip(done.steps, done.plan.steps, strict=True):
        lines.append(_line(done.plan, planned) if step.ok else
                     f"{done.plan.found.name}, {planned.where}: not changed. {step.why}")
    if done.ok:
        lines.append(FOR_EVERY if args.level == "user" else FROM_NEXT)
    granted = done.granted
    payload = {
        **_document(done.plan, unread), "written": done.ok,
        "signed": granted.record.id if granted is not None and granted.record else None,
        "steps": [{"name": s.name, "ok": s.ok, "why": s.why} for s in done.steps]}
    return ports.emit(args, payload, "\n".join([*lines, *_unread(unread)])) or (
        0 if done.ok else 1)
