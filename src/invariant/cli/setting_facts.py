"""What a comparison of settings needs from the host, the user and the oracle
(ADR-045 I17).

``core/settings`` compares two values and knows no model, no effort level and
no default a host brings. Those are gathered here, once, for the command, the
landing, the hook and the page: the composition root may ask the host's
adapter and the oracle, which nothing below it may.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

from ..core import home, machines, onelook
from ..core.agents import parse
from ..core.manifest import DATA_DIR, Manifest
from ..core.needs import ITEM_ROLES
from ..core.queue import DELIVERED_ROLE
from ..core.settings import Facts, checks_of, in_words
from ..core.space import Limits
from ..domains.queue import MIRROR_ROLE

#: The host's effort levels whose own word is not one a person reads.
EFFORT_WORDS = {"xhigh": "Extra high", "max": "Highest"}


def route_words(lane: str) -> str:
    """What a route is called, as "Usual route" says it: "A new feature"."""
    return in_words("methodology.pipeline", lane)


def setting_facts(manifest: Manifest | None, env: Mapping[str, str] | None = None) -> Facts:
    """The facts for a project's configuration, or the Mac's own for ``None``."""
    from ..hosts.claude_code import ClaudeCodeHost, forbidden_models
    from ..hosts.claude_code_launch import EFFORT_LEVELS

    config = home.load_user_config(env)
    ladder = home.model_ladder_of(config) or tuple(ClaudeCodeHost.MODEL_LADDER)
    return Facts(
        models=ladder, forbidden=forbidden_models(manifest), efforts=EFFORT_LEVELS,
        words=EFFORT_WORDS,
        lanes={} if manifest is None else _lanes(manifest),
        unset={**_mac_unset(), **({} if manifest is None else _project_unset(manifest))},
    )


def _mac_unset() -> dict[str, Any]:
    from ..hosts.claude_code import ClaudeCodeHost
    from ..oracle.usage import DEFAULT_WEEKLY_MAX

    return {
        "chain.weekly_usage_max": DEFAULT_WEEKLY_MAX,
        "signing.minimum_model": ClaudeCodeHost.SIGNED_MINIMUM_MODEL,
        "signing.wait_minutes": home.DEFAULT_WAIT_MINUTES,
        "signing.model_ladder": list(ClaudeCodeHost.MODEL_LADDER),
        **{f"storage.{name}": usual for name, usual in asdict(Limits()).items()},
    }


def _project_unset(manifest: Manifest) -> dict[str, Any]:
    from ..hosts import claude_code

    model = claude_code.window_model(manifest)
    states = {kind: machines.load_item_machine(kind, manifest) for kind in ITEM_ROLES}
    return {
        "host.window_model": claude_code.WINDOW_MODEL,
        "host.window_effort": claude_code.WINDOW_EFFORT,
        "host.forbidden_models": list(claude_code.FORBIDDEN_MODELS),
        "host.tier_effort": dict(claude_code.TIER_EFFORT),
        # An agent with no model of its own works with its conversation's.
        "host.tier_map": dict.fromkeys(claude_code.TIER_EFFORT, model),
        "agents.tiers": _shipped_tiers(),
        "oracle.chain.mirror_states": {
            kind: list(machine.states_with_role(MIRROR_ROLE)) for kind, machine in states.items()},
        "oracle.chain.delivered_states": {
            kind: list(machine.states_with_role(DELIVERED_ROLE))
            for kind, machine in states.items()},
    }


def _shipped_tiers() -> dict[str, str]:
    """The tier each shipped agent is written for, read once in a look that asks it for
    every project."""
    return dict(onelook.once("the shipped tiers", _read_tiers))


def _read_tiers() -> dict[str, str]:
    found = {}
    for path in sorted((Path(DATA_DIR) / "agents").glob("*.md")):
        tier = parse(path.read_text(encoding="utf-8")).tier
        if tier is not None:
            found[path.stem] = tier
    return found


def _lanes(manifest: Manifest) -> dict[str, frozenset[str]]:
    """Every route the project may name, with its checkpoints as a task there
    has them. All of them: a project's own file may stand under a shipped name."""
    return {name: checks_of(machines.load_pipeline_machine(manifest, name))
            for name in machines.pipeline_ids(manifest)}
