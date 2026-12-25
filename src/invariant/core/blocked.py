"""What stopped the work, as cases (ADR-044 D12).

A gate that fails is a case: of the house rules it says it stopped on
(``Verdict.stopped``), else of the gate itself, whose title, answer to what
follows and fix lines are its own (ADR-044 I2). :func:`choices` joins what the
gates of one step say about one rule into one ``core/routes.Case``, asks the code
behind each command whether that command would be taken, and lets ``core/routes``
answer which ways are open. Nothing is decided here, and no way is worded here.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field, replace

from . import guidelines, routes, rules, rulings
from .errors import InvariantError
from .home import load_user_config, signers_of
from .routes import (
    Against,
    Case,
    Checkpoint,
    Choices,
    Place,
    Plugin,
    Refusal,
    Returns,
    Step,
    Stopped,
    Stopping,
)

#: The step a gate holds, or ``None`` where it was only asked.
StepOf = Callable[[str], "Step | None"]


@dataclass
class _Said:
    """What the gates of one step said about one rule, as it is gathered."""

    stopped: Stopped
    gates: list[str] = field(default_factory=list)
    says: list[str] = field(default_factory=list)
    #: The verdict of the gate itself, where the case is about the gate.
    itself: rules.Evaluated | None = None


def _joined(one: Stopped, two: Stopped) -> Stopped:
    """One rule that two gates stopped on: a way has to clear it at both."""
    return replace(
        one, against=tuple(dict.fromkeys((*one.against, *two.against))),
        places=tuple(dict.fromkeys((*one.places, *two.places))),
        files=tuple(dict.fromkeys((*one.files, *two.files))),
        fixes=tuple(dict.fromkeys((*one.fixes, *two.fixes))),
        holds_at_warn=one.holds_at_warn or two.holds_at_warn,
    )


#: What several gates of the house rules cannot read alike: one case, once a reason.
_UNREAD = {Against.RULES_UNREAD, Against.LIST_UNREAD, Against.CHANGE_UNREAD}


def _gathered(blocking: Iterable[rules.Evaluated]) -> list[_Said]:
    found: dict[object, _Said] = {}
    for evaluated in blocking:
        verdict = evaluated.verdict
        for stopped in verdict.stopped or (Stopped((Against.UNMET,), fixes=verdict.fixes),):
            shared = stopped.rule or (
                stopped.against if _UNREAD.intersection(stopped.against) else None)
            key = shared or evaluated.rule_id
            said = found.get(key)
            if said is None:
                said = found[key] = _Said(stopped, itself=None if shared else evaluated)
            else:
                said.stopped = _joined(said.stopped, stopped)
            said.gates.append(evaluated.rule_id)
            said.says.append(evaluated.verdict.message)
    return list(found.values())


def _signers() -> tuple[str, ...]:
    """Who can sign, each name once: a person may have a key a device."""
    try:
        return tuple(dict.fromkeys(signer.name for signer in signers_of(load_user_config())))
    except InvariantError:
        return ()


_NO_TASK = Refusal("There is no task here to keep the pass with.", "no session is active here")


def _of_a_rule(ctx: rules.RuleContext, ruleset: guidelines.Ruleset, rule: guidelines.Guideline,
               known: rules.KnownList, said: _Said, common: dict) -> Case:
    """The case of one house rule: how it is checked, whose it is, and what
    the code behind each command answers."""
    approve = guidelines.approval_of(rule)
    return Case(
        gates=tuple(said.gates), says=tuple(said.says), stopped=said.stopped,
        returns=guidelines.returns_of(rule), title=rule.title,
        user_owned=rule.owner == "user", judged=rule.judged,
        lowers_map=rule.layer is not None,
        override=(rules.guideline_override_refusal(ctx, rule.id, ruleset)
                  if ctx.session is not None else _NO_TASK),
        exception=guidelines.exception_refusal(ruleset, rule),
        lowering=guidelines.lowering_refusal(ruleset, guidelines.lowered_as(rule), "warn"),
        removal=guidelines.removal_refusal(ruleset, rule),
        known_list=known.refusal(rule, said.stopped.places),
        known=tuple(Place(e.path, None, e.fingerprint)
                    for e in known.entries if e.rule == rule.id),
        plugin=Plugin(approve, approve=True) if approve is not None else None,
        **common,
    )


def at_an_action(gate: str) -> Step | None:
    """The step of a gate that holds none from here: an action a host asks it about,
    or ``None`` where no host does."""
    spec = rules.get_rule(gate)
    return routes.AN_ACTION if spec is not None and spec.events else None


def _lowered(ctx: rules.RuleContext, said: rules.Evaluated) -> Checkpoint:
    """The check itself, and why making it warn would not let this pass."""
    refusal = (
        Refusal("Work done on a forbidden model stops at every level.",
                f"{said.rule_id} fails at every level here")
        if said.verdict.floor is not None
        else rulings.check_lowering_refusal(ctx.manifest, said.rule_id))
    return Checkpoint(said.rule_id, refusal)


def _of_a_gate(ctx: rules.RuleContext, said: _Said, common: dict) -> Case:
    """The case of a gate itself: what it declares, and whether it may be passed
    once or lowered."""
    gate = rules.rule_spec(ctx.manifest, said.gates[0])
    returns = said.stopped.returns or (gate.returns if gate is not None else Returns.CHANGE)
    return Case(
        gates=tuple(said.gates), says=tuple(said.says), stopped=said.stopped, returns=returns,
        title=gate.title if gate is not None else "",
        override=(rules.check_override_refusal(said.gates[0])
                  if ctx.session is not None else _NO_TASK),
        plugin=said.stopped.plugin,
        checkpoint=(_lowered(ctx, said.itself)
                    if said.itself is not None and gate is not None else None),
        **common,
    )


def choices(ctx: rules.RuleContext, evaluated: Sequence[rules.Evaluated],
            step_of: StepOf) -> tuple[Choices, ...]:
    """The ways past what stops the work in ``evaluated``, one answer a rule,
    and one for each gate that stops on itself. ``step_of`` names the step each
    gate holds.
    """
    gathered = _gathered(one for one in evaluated if one.blocks)
    if not gathered:
        return ()
    # Read only where a house rule stops: a hook asks this of every refused call.
    ruleset = (rules.load_ruleset(ctx)[0]
               if any(said.stopped.rule is not None for said in gathered) else None)
    known = None if ruleset is None else rules.KnownList(ctx, ruleset)
    signers = _signers()

    def guideline(said: _Said) -> guidelines.Guideline | None:
        rule = said.stopped.rule
        return ruleset.by_id(rule) if ruleset is not None and rule is not None else None

    def stopping(said: _Said) -> Stopping:
        rule = guideline(said)
        if rule is not None:
            return Stopping(rule.title, guidelines.returns_of(rule).follows.permanent)
        gate = rules.rule_spec(ctx.manifest, said.gates[0])
        return Stopping("", None) if gate is None or said.stopped.rule is not None else Stopping(
            gate.title, (said.stopped.returns or gate.returns).follows.permanent)

    everything = tuple(map(stopping, gathered))
    answers = []
    for said in gathered:
        common = {
            "signers": signers,
            "step": next((s for s in map(step_of, said.gates) if s is not None), None),
            "stopping": everything,
        }
        rule = guideline(said)
        case = (
            _of_a_gate(ctx, said, common)
            if rule is None or ruleset is None or known is None
            else _of_a_rule(ctx, ruleset, rule, known, said, common)
        )
        answers.append(routes.choices(case))
    return tuple(answers)


def _as_offered(case: Case, way: str | None, path: str | None, fingerprint: str | None) -> bool:
    """Whether a command does what ``way`` offers for ``case``: a pass for one of
    its own files, or for a place it found. Any other way is the whole rule's."""
    if way not in ("file", "line") or path is None:
        return True
    marks = ({(one.path, one.fingerprint) for one in case.stopped.places} if way == "line"
             else {(one, None) for one in case.stopped.files})
    return any(path in (one, routes.as_itself(one)) and fingerprint == stamp
               for one, stamp in marks)


def asked_about(found: Iterable[Choices], target: str, way: str | None, *,
                path: str | None = None, fingerprint: str | None = None) -> dict | None:
    """What a signing request carries (ADR-044 D7): of what stops the work, the
    case a ruling on ``target`` is about (a rule, the layer map, a plug-in), with
    the id of the way asked for where that way is open and the command does what
    it offers. ``None`` where nothing stops on it. The case is what stops the
    work and never says what is signed: the plan does."""
    for one in found:
        case = one.case
        if (target == case.rule or (case.lowers_map and target == guidelines.LAYERS_KEY)
                or (case.plugin is not None and target == case.plugin.id)):
            named = any(offer.id == way for offer in one.offers) and _as_offered(
                case, way, path, fingerprint)
            told = one.to_dict()
            if named:
                told["offers"] = [routes.of_one(offer) if offer["id"] == way else offer
                                  for offer in told["offers"]]
            return {"way": way if named else None, **told}
    return None
