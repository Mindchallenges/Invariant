"""Which files of a project two tasks may both change without waiting (ADR-046 D3).

One function, :func:`common_files`, reads the answer from the configuration there is: the
backlog, the architecture pages and the decision records, what invariant writes itself,
the records that only grow, and what the project adds with ``oracle.chain.common_files``.
What every change is judged by is never common, also where a common folder holds it.

Where a host keeps its agents and its instructions is a host's answer, and nothing in
``core`` imports one, so whoever asks hands those in. What two parts share is
``core/parts``'.
"""

from __future__ import annotations

import posixpath
from collections.abc import Iterable
from pathlib import Path

from . import needs, rules
from .manifest import Manifest, project_relative
from .pagecheck import RECORDS_DIR
from .parts import Common
from .queue import PLAN_PAGE
from .signingstore import LOG_NAME


def common_files(manifest: Manifest, instruction_files: Iterable[str] = (),
                 agent_files: Iterable[str] = ()) -> Common:
    """The common files of ``manifest``'s project, and those that never are.

    ``instruction_files`` and ``agent_files`` are the host's: the files that carry the block
    of guidelines where the project names none, and the copies of the library's agents.
    What a project keeps in a store is no file of its repository and is left out.
    """
    found = [
        *(manifest.get(key) for key in ("items.path", "items.closed_path", "paths.docs")),
        *_of_the_documents(manifest),
        *_written(manifest, tuple(instruction_files)),
        *agent_files,
        manifest.get("paths.sweeps"),
        _ruling_log(manifest),
        *manifest.get("oracle.chain.common_files"),
    ]
    inside = (project_relative(name, [manifest.root]) for name in found)
    return Common(
        files=tuple(dict.fromkeys(name for name in inside if name not in (None, "."))),
        strict=manifest.policy_files(),
    )


def _of_the_documents(manifest: Manifest) -> tuple[str, ...]:
    """The decision records' folder and the plan page of a documents project."""
    source = needs.srcdir_of(manifest)
    return () if source is None else (str(source / RECORDS_DIR), str(source / PLAN_PAGE))


def _written(manifest: Manifest, instruction_files: tuple[str, ...]) -> list[str]:
    """What ``guidelines render`` writes, as the gates know it."""
    ctx = rules.RuleContext(manifest=manifest, cwd=Path(manifest.root),
                            host_instruction_files=instruction_files)
    return sorted(rules.generated_files(ctx))


def _ruling_log(manifest: Manifest) -> str | None:
    ruleset = manifest.get("guidelines.ruleset")
    return posixpath.join(posixpath.dirname(str(ruleset)), LOG_NAME) if ruleset else None
