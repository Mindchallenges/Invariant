"""``invariant oracle chain parallel``'s handler (ADR-046 D10, D21).

It reads the options together, shows the plan, has the user asked where a yes is needed and runs the
switch it is handed. The composition root injects the switches, the confirmation, the reading of the
machine and the function that prints (``patterns.rst#enterprise.dependency-injection``), so this module
imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

#: The command as a signed plan names it, and the page's card for it.
COMMAND = "oracle chain parallel"
#: How many run at once where nobody says otherwise (ruling 10).
DEFAULT_LIMIT = 4

#: What is said of an entry of the plan, by how it begins.
_BEGINS = {
    "runs": "runs already",
    "starts": "starts first",
    "looks": "says first which files it changes, then goes on",
    "alone": "runs by itself first",
}


@dataclass(frozen=True)
class Hands:
    """What the composition root hands the command (``patterns.rst#domain.value-object``).

    ``switches`` is ``oracle/batchswitch.Switches``; ``files`` what the running tasks of
    the project would share; ``machine`` the reading of this machine as ``{"per_core", "memory", "why"}``;
    ``offers`` the entries that could be one session. ``confirm(shown, payload, question)`` asks the
    user, at the terminal or by signature: who said yes, as ``{"how", ...}``, or ``None``, the
    refusal printed. ``emit`` prints the answer; ``refuse`` is what a wrong call is refused with.
    """

    switches: Any
    files: Any
    machine: Callable[[], Mapping[str, Any]]
    offers: Callable[[], Sequence[Mapping[str, Any]]]
    confirm: Callable[[list[str], dict[str, Any], str], Mapping[str, Any] | None]
    emit: Callable[[Any, dict[str, Any], str], int]
    refuse: Callable[[str], Exception]
    now: Callable[[], float]
    project: Mapping[str, Any]


def parallel_command(args: Any, hands: Hands) -> int:
    """Run the one verb the options name."""
    if args.off:
        _alone(args, hands, "off", ("add", "entries", "limit", "to", "dry_run"))
        return _off(args, hands)
    if args.add:
        _alone(args, hands, "add", ("entries", "limit", "dry_run"))
        return _add(args, hands)
    on = hands.switches.batch()
    if on is not None and args.limit is not None and not (args.entries or args.dry_run):
        return _limit(args, hands, on)
    return _switch_on(args, hands)


def _alone(args: Any, hands: Hands, name: str, others: Sequence[str]) -> None:
    given = [f"--{o.replace('_', '-')}" for o in others if getattr(args, o) not in (None, False, [])]
    if given:
        raise hands.refuse(f"--{name} goes without {', '.join(given)}; nothing was written")


def _done(args: Any, hands: Hands, document: dict[str, Any], by: Mapping[str, Any] | None,
          text: str) -> int:
    return hands.emit(args, {"project": hands.project, **document, "written": True,
                             "signed": (by or {}).get("record")}, text)


def _switch_on(args: Any, hands: Hands) -> int:
    limit = DEFAULT_LIMIT if args.limit is None else args.limit
    plan = hands.switches.plan(args.entries, limit, hands.files, hands.now())
    machine, offers = hands.machine(), list(hands.offers())
    document = {"plan": {**plan.to_dict(), "machine": dict(machine), "offers": offers}}
    name = hands.project["name"]
    lines = plan_lines(name, plan.to_dict(), machine, offers)
    if args.dry_run:
        return hands.emit(args, {"project": hands.project, **document, "written": False,
                                 "signed": None},
                          "\n".join([*lines, "nothing was switched on (--dry-run)"]))
    if not getattr(args, "json", False):
        print("\n".join(lines))
    entries = plan.to_dict()["entries"]
    by = hands.confirm(
        _signed_words(name, entries, plan.to_dict(), limit),
        {"project": name, "entries": [e["entry"] for e in entries], "limit": limit},
        f"Run these {len(entries)} tasks of {name} side by side?")
    if by is None:
        return 1
    hands.switches.switch_on(plan, args.entries, by, hands.now())
    then = (f"The chain is paused: nothing starts until invariant oracle chain resume {name}"
            if hands.switches.paused() else
            f"The oracle starts the first as soon as nothing holds it; invariant oracle chain status "
            f"{name} says how it goes")
    return _done(args, hands, document, by,
                 f"{name} runs side by side now, at most {limit} at a time. {then}")


def _add(args: Any, hands: Hands) -> int:
    found, name = hands.switches.added(args.add), hands.project["name"]
    by = hands.confirm(
        [f"{COMMAND}: take {_count(len(found.entries))} more into the batch of {name}",
         *(f"  {e}" for e in found.entries)],
        {"project": name, "add": list(found.entries)},
        f"Take {', '.join(found.entries)} into the batch of {name}?")
    if by is None:
        return 1
    batch = hands.switches.add(found, by, hands.now())
    return _done(args, hands, {"batch": batch}, by,
                 f"{', '.join(found.entries)} joined the batch of {name}")


def _limit(args: Any, hands: Hands, on: Mapping[str, Any]) -> int:
    name, by = hands.project["name"], None
    if args.limit > on["limit"]:
        by = hands.confirm(
            [f"{COMMAND}: let up to {args.limit} tasks of {name} run at once, not {on['limit']}"],
            {"project": name, "limit": args.limit},
            f"Let up to {args.limit} tasks of {name} run at once?")
        if by is None:
            return 1
    batch = hands.switches.set_limit(args.limit, by)
    return _done(args, hands, {"batch": batch}, by,
                 f"at most {args.limit} tasks of {name} run at once now; what runs goes on")


def _off(args: Any, hands: Hands) -> int:
    batch, name = hands.switches.switch_off(hands.now()), hands.project["name"]
    if batch and hands.switches.runs():
        text = (f"nothing new starts in the batch of {name}. What runs goes on, and when it has "
                f"landed {name} runs one task at a time again")
    elif batch:
        text = (f"nothing new starts in the batch of {name}, and nothing runs in it. It cannot be "
                f"closed just now; the oracle does it at its next look, and {name} runs one task at a "
                f"time again")
    else:
        text = f"the batch of {name} is over: nothing ran. {name} runs one task at a time again"
    return _done(args, hands, {"batch": batch}, None, text)


# -- the plan in words -------------------------------------------------------------------------------


def plan_lines(name: str, plan: Mapping[str, Any], machine: Mapping[str, Any],
               offers: Sequence[Mapping[str, Any]]) -> list[str]:
    """The plan as it is shown before the question."""
    lines = [f"{name}: these run side by side, at most {plan['limit']} at a time:"]
    lines += [f"  {e['entry']} {e['ref']}: {_BEGINS.get(e['how']) or e['why']}"
              for e in plan["entries"]]
    if plan["joined"]:
        lines.append(f"among them because another one waits for it: {', '.join(plan['joined'])}")
    lines += [f"left out: {out['entry']} {out['ref']} ({out['why']})" for out in plan["left_out"]]
    if plan["backlog"]:
        lines.append(f"a place none of them can take may go to one of {_count(plan['backlog'])} from "
                     f"the backlog")
    lines += [f"by hand, beside them: {hand['name']}, which holds {_files(hand['files'])}. You can "
              f"close it first" for hand in plan["by_hand"]]
    lines.append(f"this machine now: {_machine_words(machine)}")
    for offer in offers:
        named = ", ".join(f"{e} {r}" for e, r in zip(offer["entries"], offer["refs"], strict=True))
        lines.append(f"these share most of what they change and could be one session: {named} "
                     f"({', '.join(offer['shared'])}). To join them: invariant queue join "
                     f"{' '.join(offer['entries'])}")
    return [*lines, f"when the last one has landed, {name} runs one task at a time again"]


def _signed_words(name: str, entries: Sequence[Mapping[str, Any]], plan: Mapping[str, Any],
                  limit: int) -> list[str]:
    """What is asked and signed: what stays the same when the command is run again."""
    return [(f"{COMMAND}: run {_count(len(entries))} of {name} side by side, at most {limit} at a "
             f"time, until the last one has landed"),
            *(f"  {e['entry']} {e['ref']}" for e in entries),
            *(f"  left out: {out['entry']} {out['ref']} ({out['why']})" for out in plan["left_out"])]


def _machine_words(machine: Mapping[str, Any]) -> str:
    if machine["per_core"] is None or machine["memory"] is None:
        return "how busy it is cannot be measured, so one task runs at a time"
    said = f"{machine['per_core']:.1f} waiting for each core, memory {machine['memory']}"
    return f"{said}; the first start {machine['why']}" if machine["why"] else said


def _count(n: int) -> str:
    return f"{n} task{'' if n == 1 else 's'}"


def _files(n: int) -> str:
    return "no file yet" if not n else f"{n} file{'' if n == 1 else 's'}"
