"""A ruling written as one commit (ADR-045 I19B), for ``guidelines … --commit``.

``cli/main`` hands :func:`shown`, :func:`not_now` and :func:`commit` to the commands of the
plug-in ``guidelines``, which may import no host code; ``cli/rule_wiring`` asks the first two
for a change the app only shows. The log, the rules and every page made from them are
written as one commit in each main checkout they lie in, or nothing is: ``domains/checkoutwrite``
finds whether that can be and puts every file back where it is refused.

Functions over one edit and the rules it is of, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

from ..core.errors import InvariantError
from ..core.privacy import PrivacyScanner
from ..core.rules import (
    RenderPlan,
    RenderRefused,
    RuleContext,
    guidelines_tree,
    plan_render,
    ruleset_as,
)
from ..core.signing import SignedRecord, canonical_json
from ..core.signingstore import LOG_NAME
from ..core.store import JsonStore
from ..core.textfile import read_exact
from ..domains import checkoutwrite
from ..domains.guidelines import RulingEdit
from ..domains.recordcommit import RecordCommitter
from ..domains.settingplaces import LOCK

#: Refuses paths whose documents are somebody else's now.
Admit = Callable[[Sequence[Path]], None]


def shown(edit: RulingEdit) -> list[str]:
    """The exact lines a ruling is asked with, signed or typed: what it does, where, the
    entry it writes in full, and what can go wrong."""
    return [f"guidelines {edit.what}: in {edit.relpath}", f"  {edit.shows}:",
            *(f"    {line}" for line in edit.entry.splitlines()),
            *([f"WARNING: {edit.warning}"] if edit.warning else [])]


def not_now(rules: RuleContext, edit: RulingEdit, admit: Admit) -> str | None:
    """Why ``edit`` cannot be written and committed now, ``None`` where it can: one of
    ``domains/checkoutwrite``'s reasons, ``private`` for a text that has something private
    in it, ``pages`` where one made from the rules was changed by hand, or ``unmade`` where
    they cannot be made of the rules as they would be. Nothing is written to find out."""
    why = checkoutwrite.blocked([_log_of(edit), edit.path], admit)
    if why is not None:
        return why
    try:
        plan = _with(rules, edit)
    except InvariantError:
        return _why_unmade(rules, edit)
    if _is_private(rules, edit, plan):
        return "private"
    return checkoutwrite.blocked(_made(plan), admit) or ("pages" if _by_hand(plan) else None)


def _with(rules: RuleContext, edit: RulingEdit) -> RenderPlan | None:
    """What a render would write once ``edit`` is in the rules."""
    assert edit.after is not None  # one that cannot be written in place is refused before
    return plan_render(rules, ruleset=ruleset_as(rules, edit.after))


def _why_unmade(rules: RuleContext, edit: RulingEdit) -> str:
    """Why no page can be made with ``edit``: they could not be made without it either,
    its text is private, or it is something else in it."""
    try:
        plan = plan_render(rules)
    except RenderRefused:
        return "pages"
    return "private" if _is_private(rules, edit, plan) else "unmade"


def _is_private(rules: RuleContext, edit: RulingEdit, plan: RenderPlan | None) -> bool:
    """Whether something in the entry may stand in none of the files it goes into: a text
    is allowed in the file it is allowed in, and in no other."""
    top, scanner = guidelines_tree(rules), PrivacyScanner.from_manifest(rules.manifest)
    texts = [page.path for kind in plan.kinds for page in kind.pages] if plan is not None else []
    return any(scanner.scan_text(edit.entry, path=path.relative_to(top))
               for path in (edit.path, *texts))


def commit(rules: RuleContext, edit: RulingEdit, record: SignedRecord | None, admit: Admit,
           committer: Callable[[Path], RecordCommitter]) -> str | None:
    """Write ``edit``, its record and every page made from the rules, as one commit in each
    main checkout they lie in: why that was refused, with every file as it was, or
    ``None``."""
    with JsonStore(rules.manifest.state_root).lock(LOCK):
        try:
            made = _made(_with(rules, edit))
        except InvariantError as exc:
            return str(exc).splitlines()[0]
        log = _log_of(edit)
        kept = {} if record is None else {log: (read_exact(log) or "") + canonical_json(
            record.to_dict()).decode("utf-8") + "\n"}
        pages = {path: text for path, text in made.items() if read_exact(path) != text}
        files = {**kept, edit.path: edit.after, **pages}
        if checkoutwrite.blocked(files, admit) is not None or edit.path.read_text(
                encoding="utf-8") != edit.before:
            return "something else was written there meanwhile"
        return checkoutwrite.written(files, f"House rules: {edit.what}", committer)


def _log_of(edit: RulingEdit) -> Path:
    """The project's log of signed rulings, beside its rules (ADR-037 D4)."""
    return edit.path.parent / LOG_NAME


def _made(plan: RenderPlan | None) -> dict[Path, str | None]:
    """What a render writes, each its whole text, or ``None`` for a page that goes."""
    if plan is None:
        return {}
    return {**{page.path: page.text for kind in plan.kinds for page in kind.pages},
            **{page.path: None for kind in plan.kinds for page in kind.left if not page.edited},
            **{block.path: block.text for block in plan.blocks if block.text is not None}}


def _by_hand(plan: RenderPlan | None) -> bool:
    return plan is not None and (
        any(page.status == "edited" for kind in plan.kinds for page in kind.pages)
        or any(page.edited for kind in plan.kinds for page in kind.left)
        or any(block.result.status == "edited" for block in plan.blocks))
