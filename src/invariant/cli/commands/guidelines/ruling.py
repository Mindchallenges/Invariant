"""``invariant guidelines except``, ``loosen``, ``tighten``, ``retire``, ``amend`` and
``add``: the user's word on a house rule (ADR-032 D7, ADR-043 D3, ADR-045 I1, I19B).

Each is an entry of :data:`VERBS`: how its change is planned, what is asked, and which way
past a block it is. What they share is here once: the plan as it is shown, ``--dry-run``,
``--if-plan``, the second plan that names the signed record, and ``--commit``, which
writes the record, the rules and every page made from them as one commit in the project's
main checkout, or nothing at all.

A person at a terminal types their yes; anybody else asks a signer on the oracle page. Who
may rule, how that is asked and what a commit is are handed in as :class:`Ports`
(``patterns.rst#enterprise.dependency-injection``), so this module imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: What a plan is called with: who rules, and the signed record's id or ``None``.
Plan = Callable[[str, str | None], Any]
#: Which way past a block a command's arguments ask for: the rule or the plug-in, the way's
#: id, and what a pass is for.
Way = Callable[[Any], tuple[str, str | None, Mapping[str, str | None]]]

CHANGED = "Something changed since this was shown."
#: Why nothing can be committed there, by the key ``blocked`` has.
BLOCKED: Mapping[str, str] = {
    "worktree": ("this is a task's own checkout, and --commit writes into the project's main "
                 "one. Name the project with --project, or leave --commit out: then it lands "
                 "with the task"),
    "unsaved": ("the rules, or a page made from them, have changes nobody has kept yet. Commit "
                "those first"),
    "under-way": ("a merge, a rebase or another git command is under way there. Try again once "
                  "it is over"),
    "unanswered": "git gives no answer about that checkout. Look at it first",
    "held": "a task holds the project's documents. Try again once it is done",
    "pages": ("a page made from the rules was changed by hand. Put it right first: 'invariant "
              "guidelines render --dry-run' names it"),
    "unmade": ("the pages made from the rules cannot be made with this change in them. Make it "
               "smaller or word it another way, or write it by hand and let 'invariant guidelines "
               "render' say why"),
    "private": ("there is something private in the text, such as an address or a key, and the "
                "rules are shared with the project. Take it out"),
}


@dataclass(frozen=True)
class Ports:
    """What the composition root hands the commands."""

    #: Plans and writes the rules of the project the arguments name
    #: (``domains/guidelines.GuidelinesDomain``).
    rules: Any
    today: Callable[[], Any]
    #: Whether anybody can be asked, else the refusal is printed, and who rules.
    ruler: Callable[[Any], tuple[bool, str | None]]
    #: The exact lines a ruling is asked with.
    shown: Callable[[Any], Sequence[str]]
    #: The user's yes to an edit: at a terminal, or signed on the oracle page. ``None``
    #: with why printed. With ``ready`` its record is only handed back, not kept.
    confirm: Callable[..., Any]
    #: What a request carries beside its plan: the ways past what stops the work.
    ways: Callable[..., Any]
    #: The task the ruling is asked in, or ``None``.
    task: Callable[[], str | None]
    #: Why an edit could not be committed now, one of :data:`BLOCKED`, or ``None``.
    blocked: Callable[[Any], str | None]
    #: Writes and commits an edit with its record: why it was refused, or ``None``.
    commit: Callable[[Any, Any], str | None]
    emit: Callable[[Any, Any, str], int]
    #: A refusal with what to do about it, which a plan raises too, and one of what the
    #: arguments say together.
    refuse: type[Exception]
    usage: Callable[[str], Exception]


@dataclass(frozen=True)
class Verb:
    """One command: what it asks, how its change is planned, and which of the ways past what
    stops the work it is, if it is one."""

    question: str
    help: str
    arguments: Callable[[Any], None]
    plan: Callable[[Any, Ports], Plan]
    way: Way | None = None
    #: Whether its change is always the user's to rule on.
    always_asks: bool = True


def ruling_command(args: Any, ports: Callable[[Any], Ports]) -> int:
    """Run the command ``args.sub`` names."""
    verb, given = VERBS[args.sub], ports(args)
    plan = verb.plan(args, given)
    if args.dry_run:
        return _planned(args, given, plan(_named(args), None))
    if not verb.always_asks and not (edit := plan(_named(args), None)).asks:
        return _at_once(args, given, edit)
    return record(args, given, plan, question=verb.question, command=f"guidelines {args.sub}",
                  way=verb.way, if_plan=args.if_plan, commit=args.commit)


def record(args: Any, ports: Ports, plan: Plan, *, question: str, command: str,
           way: Way | None = None,
           if_plan: str | None = None, commit: bool = False) -> int:
    """Ask for the user's yes to what ``plan`` plans, and write it.

    It is planned with the name of who rules, which is shown and signed, and once more
    with the signed record's id, and written only over the rules the first plan read.
    With ``commit`` whatever would keep it from being written is found before anybody is
    asked, and again once the signature is there and before that is spent.
    """
    go, by = ports.ruler(args)
    if not go:
        return 1
    edit = plan(by, None)
    payload = _payload(args, ports, edit)
    why = _no_plan(edit, if_plan) or (_no_commit(ports, edit) if commit else None)
    if why is not None:
        return _refused(args, ports, payload, why)

    def ready() -> Mapping[str, str] | None:
        try:
            now = plan(by, None)
        except ports.refuse:
            return {"refused": CHANGED}
        return _no_plan(now, edit.digest()) or _no_commit(ports, now)

    confirmed = ports.confirm(
        args, edit, ports.shown(edit), payload, question, command=command, by=by,
        choices=ports.ways(*way(args)) if way is not None else None,
        ready=ready if commit else None)
    if confirmed is None:
        return 1
    if edit.after is None:
        print(f"not written: {edit.why}. Add the entry to {edit.relpath} by hand:\n{edit.entry}")
        return 1
    if confirmed.signed is not None:
        signed = plan(confirmed.who or by, confirmed.signed)
        if signed.before != edit.before or signed.after is None:
            raise ports.refuse(
                f"{edit.relpath} changed since the plan was signed, so it was not written",
                "run the command again, and sign the new plan")
        edit = signed
    elif commit and (why := ready()) is not None:
        return _refused(args, ports, payload, why)
    return _write(args, ports, edit, payload, confirmed, commit)


def _write(args: Any, ports: Ports, edit: Any, payload: Mapping[str, Any], confirmed: Any,
           commit: bool) -> int:
    signed = confirmed.signed if confirmed is not None else None
    if not commit:
        ports.rules.write_edit(edit)
        return ports.emit(args, {**payload, "written": True, "signed": signed}, (
            f"written: {edit.relpath}. Run 'invariant guidelines render', review and commit "
            f"it."))
    why = ports.commit(edit, confirmed.record if confirmed is not None else None)
    if why is not None:
        return _refused(args, ports, payload, {"refused": why})
    return ports.emit(args, {**payload, "written": True, "committed": True, "signed": signed}, (
        f"written and committed: {edit.relpath}, with every page made from it."))


def _at_once(args: Any, ports: Ports, edit: Any) -> int:
    """An edit that is nobody's to rule on: it only adds places to look at."""
    payload = {"file": edit.relpath, "entry": edit.entry}
    why = _no_plan(edit, args.if_plan) or (_no_commit(ports, edit) if args.commit else None)
    if why is not None:
        return _refused(args, ports, payload, why)
    if args.commit:
        return _write(args, ports, edit, payload, None, True)
    ports.rules.write_edit(edit)
    return ports.emit(args, {**payload, "written": True, "signed": None}, "\n".join([
        *ports.shown(edit), (
            f"written: {edit.relpath}. No words change, so no ruling was asked. Run 'invariant "
            f"guidelines render', review and commit it.")]))


def _payload(args: Any, ports: Ports, edit: Any) -> dict[str, Any]:
    return {"file": edit.relpath, "entry": edit.entry, "reason": args.reason,
            "about": dict(edit.about), "session": ports.task(),
            **({"warning": edit.warning} if edit.warning else {})}


def _planned(args: Any, ports: Ports, edit: Any) -> int:
    """What ``--dry-run`` prints: the plan as it would be shown to the signer."""
    return ports.emit(args, {
        "file": edit.relpath, "entry": edit.entry, "about": dict(edit.about),
        "digest": edit.digest(), "written": False, "dry_run": True, "signed": None,
    }, "\n".join([*ports.shown(edit), f"  digest: {edit.digest()}",
                  "dry run: nothing was written, and no signature was asked"]))


def _no_plan(edit: Any, wanted: str | None) -> Mapping[str, str] | None:
    return None if wanted in (None, edit.digest()) else {"refused": CHANGED}


def _no_commit(ports: Ports, edit: Any) -> Mapping[str, str] | None:
    """Why an edit cannot be written and committed now, as it is answered."""
    if edit.after is None:
        return {"refused": f"it cannot be written in place: {edit.why}. Add the entry to "
                           f"{edit.relpath} by hand"}
    why = ports.blocked(edit)
    return None if why is None else {"refused": BLOCKED[why], "blocked": why}


def _refused(args: Any, ports: Ports, payload: Mapping[str, Any],
             why: Mapping[str, str]) -> int:
    said = why["refused"].rstrip(".")
    ports.emit(args, {**payload, "written": False, **why, "signed": None},
               f"refused: {said}. Nothing was written.")
    return 1


def _named(args: Any) -> str:
    """Who a plan that is only shown would be ruled by, as far as it is said."""
    return (args.by or args.signer or "").strip() or "<who>"


# -- the commands -------------------------------------------------------------------------


def _said(args: Any, ports: Ports, by: str, signed: str | None) -> dict[str, Any]:
    return {"by": by, "reason": args.reason, "today": ports.today(), "signed": signed}


def _except(args: Any, ports: Ports) -> Plan:
    return lambda by, signed: ports.rules.plan_except(
        args.rule, args.path, fingerprint=args.fingerprint, **_said(args, ports, by, signed))


def _loosen(args: Any, ports: Ports) -> Plan:
    level = _level(args, ports)
    return lambda by, signed: ports.rules.plan_loosen(
        args.target, level=level, **_said(args, ports, by, signed))


def _level(args: Any, ports: Ports) -> str:
    """``--level`` (ADR-040 ruling 12). ``--to`` names the signer asked, as on every ruling
    command; the old ``--to warn|off`` has no alias and is refused naming ``--level``."""
    if args.level is not None:
        return args.level
    signer = (args.signer or "").strip()
    if signer in ("warn", "off"):
        raise ports.usage(
            f"the severity loosen lowers to is --level {signer}; --to names the signer asked "
            f"on the signing route")
    raise ports.usage("--level is required: warn, or off to pause the rule")


def _tighten(args: Any, ports: Ports) -> Plan:
    return lambda by, signed: ports.rules.plan_tighten(
        args.target, level=args.level, **_said(args, ports, by, signed))


def _retire(args: Any, ports: Ports) -> Plan:
    return lambda by, signed: ports.rules.plan_retire(
        args.rule, **_said(args, ports, by, signed))


def _amend(args: Any, ports: Ports) -> Plan:
    changes = _text_of(args.file, ports, "the decision and the rules to change")
    return lambda by, signed: ports.rules.plan_amend(changes, **_said(args, ports, by, signed))


def _add(args: Any, ports: Ports) -> Plan:
    additions = _text_of(args.file, ports, "the rules (and sections) to add")
    return lambda by, signed: ports.rules.plan_add(additions, **_said(args, ports, by, signed))


def _text_of(path: str, ports: Ports, holds: str) -> str:
    """The text of the file a command was given; ``holds`` says what such a file holds. The
    path is in no part of the plan."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ports.refuse(f"cannot read {path}: {exc}",
                           f"name a YAML file holding {holds}") from exc


# -- the parser ----------------------------------------------------------------------------


def _rule_and_path(parser: Any) -> None:
    parser.add_argument("rule",
                        help="the guideline's id, a rule derived from the layer map included")
    parser.add_argument("path",
                        help="the project-relative path or glob the exception sets aside")
    parser.add_argument("--fingerprint",
                        help="excuse one finding (twelve hex) rather than the file")


def _target(levels: Sequence[str], says: str, required: bool) -> Callable[[Any], None]:
    def add(parser: Any) -> None:
        parser.add_argument("target", metavar="rule-id",
                            help="the guideline's id, or 'layers' for the map")
        parser.add_argument("--level", choices=levels, required=required, help=says)

    return add


def _file(says: str) -> Callable[[Any], None]:
    return lambda parser: parser.add_argument("file", help=says)


#: Each command of the user's word on a rule, by its name.
VERBS: Mapping[str, Verb] = {
    "except": Verb(
        "Record this exception?",
        "record the user's exception to a guideline, confirmed at a terminal or signed "
        "(ADR-032 D7); an agent proposes this line, the user runs it",
        _rule_and_path, _except,
        lambda args: (args.rule, "file" if args.fingerprint is None else "line",
                      {"path": args.path, "fingerprint": args.fingerprint})),
    "loosen": Verb(
        "Record this ruling?",
        "lower a guideline to warn or off and record the user's ruling, confirmed at a "
        "terminal or signed (ADR-032 D7)",
        _target(("warn", "off"),
                "the severity it is lowered to, required; off pauses it (ADR-032 ruling 13, "
                "ADR-040 ruling 12)", False),
        _loosen,
        # Switched off, the rule no longer warns: that is no way of its own.
        lambda args: (args.target, "warn" if args.level == "warn" else None, {})),
    "tighten": Verb(
        "Record this ruling?",
        "make a guideline hold again, or harder, and record the user's ruling (ADR-045 "
        "increment 19)",
        _target(("warn", "blocker"),
                "the severity it is raised to: warn, or blocker to stop the work", True),
        _tighten),
    "retire": Verb(
        "Retire this rule?",
        "take a guideline out for good into the ruleset's retired list, confirmed at a "
        "terminal or signed (ADR-032 ruling 13)",
        lambda parser: parser.add_argument("rule", help="the declared guideline's id"),
        _retire, lambda args: (args.rule, "retire", {})),
    "amend": Verb(
        "Change these rules as shown?",
        "change rules' words and where they look, from a file, in one request; new words and "
        "a whole new list of places are confirmed at a terminal or signed (ADR-045 D4)",
        _file("a YAML file: decision or own_words: true, and rules, each an id with the whole "
              "new statement, its whole list of places, or the applies_to and links it gains"),
        _amend, always_asks=False),
    "add": Verb(
        "Add these rules?",
        "add rules of the project's own from a file with the user's ruling, confirmed at a "
        "terminal or signed (ADR-043 D3)",
        _file("a YAML file holding the rules, and any new sections, to add"), _add),
}


def add_arguments(group: Any, parents: Sequence[Any], run: Callable[[Any], int]) -> None:
    """The six commands' parsers, each with what all of them take."""
    for name, verb in VERBS.items():
        parser = group.add_parser(name, help=verb.help, parents=list(parents))
        verb.arguments(parser)
        parser.add_argument("--by", help="at a terminal, your own name as the one giving the "
                            "ruling; refused on the signing route (ADR-040 D4)")
        parser.add_argument("--to", dest="signer", metavar="SIGNER",
                            help="on the signing route, the registered signer asked to sign "
                            "(default: the only one); refused at a terminal (ADR-040 D4)")
        parser.add_argument("--reason", required=True, help="why")
        parser.add_argument("--project", metavar="NAME",
                            help="a registered project by name or folder (default: the one this "
                            "is run in)")
        parser.add_argument("--dry-run", action="store_true",
                            help="print the plan and write nothing; no signature is asked")
        parser.add_argument("--if-plan", metavar="DIGEST",
                            help="refuse unless the plan is still the one this digest names")
        parser.add_argument("--commit", action="store_true",
                            help="write the rules and every page made from them as one commit in "
                            "the project's main checkout")
        parser.set_defaults(func=run)
