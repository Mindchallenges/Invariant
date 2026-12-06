"""The `configure` plug-in: the configuration questionnaire's engine (ADR-017).

Its entry, which the composition root imports and `init` requires (ADR-017
ruling 14): asking (`asking`), writing a plan through the level writers
(`writes`) and an `invariant configure` run (`command`). `core/questionnaire`
owns the catalogue and every judgement; this asks and writes.
"""

from __future__ import annotations

from .asking import (
    COMMANDS_QUESTION,
    LEVEL_DESCRIPTIONS,
    LEVEL_QUESTION,
    Asked,
    Defaults,
    apply_given,
    apply_rest,
    ask_level,
    ask_sections,
    heading,
    say_notes,
    typed,
)
from .command import NEXT_COMMANDS, Run, configure_command, run, scripted_flags
from .writes import Applied, apply, by_hand_lines, held_lines, plan_lines, write_user

__all__ = [
    "COMMANDS_QUESTION",
    "LEVEL_DESCRIPTIONS",
    "LEVEL_QUESTION",
    "NEXT_COMMANDS",
    "Applied",
    "Asked",
    "Defaults",
    "Run",
    "apply",
    "apply_given",
    "apply_rest",
    "ask_level",
    "ask_sections",
    "by_hand_lines",
    "configure_command",
    "heading",
    "held_lines",
    "plan_lines",
    "run",
    "say_notes",
    "scripted_flags",
    "typed",
    "write_user",
]
