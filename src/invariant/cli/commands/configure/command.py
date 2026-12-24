"""An `invariant configure` run (ADR-017 D7, D8).

The level (asked unless given), the sections named or every core one and
the advanced question, the `home`, `docs` and `store` steps handled here,
every scripted answer the sections did not reach, the review of where each
answer goes, the whole candidate checked once more, then the plan. The
scripted flags are read here for `init` and `configure` alike
(`scripted_flags`), and `configure_command` returns a run's payload and text;
the composition root registers the parser and emits.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ....core import questionnaire
from ....core.errors import InvariantError, ManifestError, UsageError
from ....core.manifest import Manifest
from ...prompts import Prompter
from .asking import (
    Asked,
    Defaults,
    apply_given,
    apply_rest,
    ask_advanced,
    ask_level,
    ask_one,
    ask_sections,
    destination,
    review,
    say_notes,
    store_step,
)
from .writes import apply, held_lines, plan_lines

# -- invariant configure (D7) ------------------------------------------------

#: The commands a changed key names, never run (D7): `configure` writes
#: configuration only.
NEXT_COMMANDS = (
    ("agents.library", "invariant agents install"),
    ("guidelines.", "invariant guidelines render"),
)

#: The docs step's entry, as `resolve_entry` expands it.
_DOCS_ENTRY = questionnaire.Entry(id="docs", kind="step", prompt="docs")


@dataclass
class Run:
    """A `configure` run's outcome: the answers asked, and the plan."""

    asked: Asked
    plan: questionnaire.WritePlan
    notes: list[str]
    #: Each key's question id (``docs:location`` for ``paths.docs``).
    ids: Mapping[str, str] = field(default_factory=dict)

    def changed(self) -> list[dict[str, Any]]:
        """Each answer that differs from the default it was shown with."""
        return [
            {"id": self.ids.get(a.key, a.key), "key": a.key, "value": a.value, "level": a.level}
            for a in self.asked.answers
            if a.value != a.default
        ]

    def next_commands(self) -> list[str]:
        """The commands the written keys name (D7, DEC_ADR_017_I3)."""
        keys = [
            key
            for write in self.plan.writes
            for key in [*_dotted(write.sets), *write.removes]
        ]
        found = [
            command
            for prefix, command in NEXT_COMMANDS
            if any(k == prefix or k.startswith(prefix) for k in keys)
        ]
        onboarding = [
            write.sets.get("docs", {}).get("onboarding") for write in self.plan.writes
        ]
        if "all_at_once" in onboarding:
            found.append("invariant docs assess --plan")
        return found


def _dotted(mapping: Mapping[str, Any], prefix: str = "") -> list[str]:
    keys = []
    for key, value in mapping.items():
        dotted = f"{prefix}{key}"
        if isinstance(value, Mapping) and value:
            keys.extend(_dotted(value, f"{dotted}."))
        else:
            keys.append(dotted)
    return keys


def _docs_root(manifest: Manifest):
    """The root `paths.docs` is read against: the store's under
    ``records.docs: store``, else the project's (ADR-014 D1)."""
    if manifest.store_root is not None and manifest.get("records.docs") == "store":
        return manifest.store_root
    return manifest.root


def _store_root(manifest: Manifest) -> Path | None:
    """The one store this project's records may be placed in (D3): its
    home's, or an in-repo project's data store; ``None`` for neither."""
    if manifest.store is not None:
        return manifest.store.root
    if manifest.data_store is not None:
        return manifest.data_store.root
    return None


def _home_step(prompter: Prompter, manifest: Manifest) -> None:
    """The home section on an initialised project: where the configuration
    lives, and what moves it (ADR-020 D2). It changes nothing."""
    other = "repo" if manifest.store is not None else "store"
    prompter.say(
        f"the configuration lives at {questionnaire.home_of(manifest)}; "
        f"'invariant store migrate --to {other}' moves it"
    )


def _docs_step(
    prompter: Prompter,
    asked: Asked,
    given: Mapping[str, questionnaire.Scripted],
    asking: bool,
) -> None:
    """The docs section on an initialised project (D7): ADR-016 D4's offers,
    the location within the project's docs root, then, when the docs there
    have gaps, how they are closed; `not_now` keeps the value as it is. A
    scripted `docs:location` or `docs:onboarding` is applied instead."""
    from ....domains import docs as docs_domain
    from ... import onboarding

    location, mode = questionnaire.resolve_entry(
        asked.draft.manifest(), asked.level, "docs", _DOCS_ENTRY
    )
    if location.key in given:
        apply_given(prompter, location, asked, given[str(location.key)])
    elif asking:
        root = _docs_root(asked.draft.base)
        current = str(location.default)
        if (root / current).exists():
            level = destination(prompter, location, asked)
            within = "the store" if root != asked.draft.base.root else "the repository"
            while True:
                value = onboarding.offer_location(prompter, root, current, within=within).docs
                reason = (
                    None
                    if value == location.default
                    else questionnaire.check(location, value, asked.draft, level)
                )
                if reason is None:
                    break
                prompter.say(f"refused: {reason}")
            asked.keep(questionnaire.Answer(str(location.key), value, level, location.default))
        else:
            ask_one(prompter, location, asked)
    if mode.key in given:
        apply_given(prompter, mode, asked, given[str(mode.key)])
        return
    if not asking:
        return
    try:
        assessment = docs_domain.assess(asked.draft.manifest())
    except InvariantError as exc:
        # An assessment that cannot run is not a failed run.
        prompter.say(f"the docs were not assessed: {exc}")
        return
    if not assessment.to_write():
        return
    chosen = onboarding.offer_onboarding(prompter, assessment)
    if chosen == "not_now":
        return
    level = destination(prompter, mode, asked)
    reason = questionnaire.check(mode, chosen, asked.draft, level)
    if reason is not None:
        prompter.say(f"refused: {reason}")
        return
    asked.keep(questionnaire.Answer(str(mode.key), chosen, level, mode.default))


def run(
    manifest: Manifest,
    prompter: Prompter,
    catalogue: questionnaire.Catalogue,
    *,
    sections: list[str] | None,
    level: str | None,
    given: Mapping[str, questionnaire.Scripted],
    asking: bool,
) -> Run:
    """A `configure` run (D7): the level (asked unless given), the sections
    named, or the core and then the advanced question (D3.3), every
    scripted answer they did not reach, the review where a section beyond
    the core was asked, then the plan. Nothing is written. A refused
    scripted answer raises :class:`questionnaire.Refused`, a
    ``store:location`` naming any store but the project's among them (D3)."""
    root = _store_root(manifest)
    placement = given.get(questionnaire.STORE_LOCATION)
    if placement is not None:
        problem = questionnaire.store_location_problem(placement.value, root)
        if problem is not None:
            raise questionnaire.Refused(f"{placement.flag} {placement.value}: {problem}")
    if level is None:
        level = ask_level(prompter, manifest) if asking else questionnaire.default_target(
            manifest
        )
    asked = Asked(level=level, draft=questionnaire.Draft(manifest))
    steps = {
        "home": lambda _asked: _home_step(prompter, manifest),
        "docs": lambda a: _docs_step(prompter, a, given, asking),
        "store": lambda a: store_step(prompter, a, root),
    }
    named = list(sections or [])
    ask_sections(
        prompter, catalogue, asked, named or catalogue.core,
        given=given, steps=steps, asking=asking,
    )
    beyond = any(sid not in catalogue.core for sid in named)
    if asking and not named:
        beyond = ask_advanced(
            prompter, catalogue, asked, given=given, steps=steps, asking=asking
        )
    apply_rest(prompter, catalogue, asked, given)
    if asking and beyond:
        review(prompter, asked, questionnaire.targets(manifest))
    # The whole candidate once more, before anything is written (D5).
    try:
        asked.draft.manifest()
    except ManifestError as exc:
        raise questionnaire.Refused(f"the answers together do not load: {exc}") from exc
    plan = questionnaire.plan(manifest, asked.answers)
    say_notes(prompter, plan.notes)
    ids = {
        str(q.key): q.id
        for q in questionnaire.resolve(catalogue, manifest, level, list(catalogue.sections))
        if q.key is not None
    }
    return Run(asked=asked, plan=plan, notes=[*asked.notes, *plan.notes], ids=ids)



# -- the flags and the command -----------------------------------------------


def scripted_flags(
    args, catalogue: questionnaire.Catalogue, manifest: Manifest
) -> tuple[str | None, dict[str, questionnaire.Scripted]]:
    """``(level, given)``: the scripted level, ``--level`` over the answers
    file's, and the scripted answers by key (D8), for `init` and `configure`
    alike. A refusal is a usage error, before anything is written."""
    try:
        file_level, answers = (
            questionnaire.read_answers(Path(args.answers)) if args.answers else (None, {})
        )
        level = args.level or file_level
        index = questionnaire.resolve(
            catalogue,
            manifest,
            level if level in questionnaire.targets(manifest) else None,
            list(catalogue.sections),
        )
        given = questionnaire.scripted(index, args.set, answers, f"--answers {args.answers}")
    except ManifestError as exc:
        raise UsageError(str(exc)) from exc
    return level, given


def configure_command(
    args, cwd: Path, terminal: Prompter | None,
    allow: Callable[[Any, Any, Prompter | None], Any] | None = None,
) -> tuple[dict, str]:
    """`invariant configure` (D7, D8): ``(payload, text)``. ``terminal`` is
    who answers, or ``None`` for a run that may not ask. Refused as a usage
    error outside a project, for a section or level the project does not
    have, and for any scripted answer that does not validate, with nothing
    written. ``allow`` answers the plan once the user allowed what is locked in
    it (ADR-045 I17), and is told when it is written."""
    manifest = Manifest.locate(cwd, required=False)
    if not manifest.located:
        raise UsageError(f"{cwd} is not in an initialised project; run 'invariant init' first")
    try:
        catalogue = questionnaire.catalogue(manifest)
    except InvariantError as exc:
        raise UsageError(f"the questionnaire cannot be asked: {exc}") from exc
    unknown = [s for s in args.sections if s not in catalogue.sections]
    if unknown:
        raise UsageError(
            f"the questionnaire has no section {unknown[0]!r}; it holds "
            + ", ".join(catalogue.sections)
        )
    level, given = scripted_flags(args, catalogue, manifest)
    offered = questionnaire.targets(manifest)
    if level is not None and level not in offered:
        raise UsageError(
            f"the level {level!r} is not one this project has; it has {', '.join(offered)}"
        )
    if args.questions:
        document = questionnaire.questions_document(
            catalogue,
            manifest,
            level or questionnaire.default_target(manifest),
            args.sections or None,
        )
        return document, questionnaire.render_questions(document)
    asking = terminal is not None and not args.yes
    prompter = terminal if asking else Defaults()
    try:
        result = run(
            manifest,
            prompter,
            catalogue,
            sections=list(args.sections) or None,
            level=level,
            given=given,
            asking=asking,
        )
    except ManifestError as exc:
        raise UsageError(str(exc)) from exc
    said = list(prompter.said) if isinstance(prompter, Defaults) else []
    payload: dict[str, Any] = {
        "level": result.asked.level,
        "answers": result.changed(),
        "writes": [
            {"level": w.level, "sets": w.sets, "removes": list(w.removes)}
            for w in result.plan.writes
        ],
        "notes": result.notes,
        "dry_run": args.dry_run,
        "next": result.next_commands(),
    }
    planned = plan_lines(result.plan)
    nothing = "nothing to write: every answer is what the project resolves to now"
    if args.dry_run:
        payload.update(actions=[], settings_by_hand=[])
        text = (
            "would write, by level:\n" + "\n".join(f"  - {line}" for line in planned)
            if planned
            else nothing
        )
        return payload, "\n\n".join(part for part in ["\n".join(said), text] if part)
    allowed = None if allow is None else allow(
        result.asked.draft, result.plan, prompter if asking else None)
    actions, held = apply(manifest, result.plan if allowed is None else allowed.plan)
    if allowed is not None and not held:
        allowed.written()
    payload.update(actions=actions, settings_by_hand=held)
    parts = ["\n".join(said)]
    if actions:
        parts.append("configured:\n" + "\n".join(f"  - {a}" for a in actions))
    elif not held:
        parts.append(nothing)
    parts.extend("\n".join(held_lines(entry)) for entry in held)
    if payload["next"]:
        parts.append(
            "configure writes configuration only; to apply it run: "
            + " and ".join(payload["next"])
        )
    if actions:
        parts.append("nothing was committed; review the files written")
    return payload, "\n\n".join(part for part in parts if part)
