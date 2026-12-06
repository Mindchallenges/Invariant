"""A write plan applied through the level writers (ADR-017 D5).

Lowest level first: the user level through `core/home.write_user_defaults`,
the store's own level and this repository's block through
`core/stores.write_store_settings`, the repo level through
`core/stores.write_repo_settings`. Each keeps the comment rule: a held file
writes nothing and is returned as ``{"path", "reason", "yaml"}`` to add by
hand.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ....core import questionnaire
from ....core.home import write_user_defaults
from ....core.manifest import Manifest
from ....domains.docs import setting_lines


@dataclass(frozen=True)
class Applied:
    """What a level writer did: the action line, and the held file, if any,
    as ``{"path", "reason", "yaml"}`` to add by hand (D5)."""

    action: str | None
    by_hand: dict[str, str] | None = None


def write_user(write: questionnaire.LevelWrite) -> Applied:
    """The user level's share of a plan, through `write_user_defaults`."""
    result = write_user_defaults(write.sets, write.removes)
    if not result.written:
        return Applied(
            action=None,
            by_hand={
                "path": str(result.path),
                "reason": result.reason,
                "yaml": result.by_hand or "",
            },
        )
    changed = [*setting_lines(write.sets), *(f"remove {key}" for key in write.removes)]
    return Applied(action=f"write {', '.join(changed)} to the user level's defaults ({result.path})")


def by_hand_lines(by_hand: Mapping[str, str]) -> list[str]:
    """What a run prints for a user level file it would not rewrite."""
    return [
        f"The user level's defaults were not written: {by_hand['reason']}.",
        f"Add these by hand to {by_hand['path']}, merging them into its defaults block:",
        "",
        by_hand["yaml"].rstrip("\n"),
    ]


def plan_lines(plan: questionnaire.WritePlan) -> list[str]:
    """The writes by level, as `--dry-run` prints them."""
    lines = []
    for write in plan.writes:
        changed = [*setting_lines(write.sets), *(f"remove {key}" for key in write.removes)]
        lines.append(f"{write.level}: {', '.join(changed)}")
    return lines


def apply(manifest: Manifest, plan: questionnaire.WritePlan) -> tuple[list[str], list[dict]]:
    """Write ``plan`` through the level writers, lowest level first (D5):
    ``(actions, by_hand)``, each held file as ``{"path", "reason", "yaml"}``."""
    from ....core.stores import POINTER, write_repo_settings, write_store_settings

    actions: list[str] = []
    held: list[dict[str, str]] = []
    for write in plan.writes:
        if write.level == "user":
            applied = write_user(write)
            if applied.action is not None:
                actions.append(applied.action)
            if applied.by_hand is not None:
                held.append(applied.by_hand)
            continue
        if write.level in ("store", "store-repo"):
            link = manifest.store
            if write.level == "store":
                result = write_store_settings(
                    link.root, link.key, top=write.sets, remove_top=write.removes
                )
            else:
                result = write_store_settings(
                    link.root, link.key, repo=write.sets, remove_repo=write.removes
                )
            where = f"the store's own level ({result.path})" if write.level == "store" else (
                f"this repository's block in the store ({result.path})"
            )
        else:
            path = manifest.root / POINTER if manifest.store is not None else manifest.path
            if not path.is_file():
                path.write_text("version: 1\n", encoding="utf-8")
            result = write_repo_settings(path, write.sets, write.removes)
            where = str(path)
        if result.written:
            if write.sets:
                actions.append(f"write {', '.join(setting_lines(write.sets))} to {where}")
            if write.removes:
                actions.append(f"remove {', '.join(write.removes)} from {where}")
        else:
            held.append(
                {"path": str(result.path), "reason": result.reason, "yaml": result.by_hand or ""}
            )
    return actions, held


def held_lines(held: Mapping[str, str]) -> list[str]:
    """What a run prints for a file it would not rewrite."""
    return [
        f"{held['path']} was not written: {held['reason']}.",
        "Add these by hand:",
        "",
        held["yaml"].rstrip("\n"),
    ]
