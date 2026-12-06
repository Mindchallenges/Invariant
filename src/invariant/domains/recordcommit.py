"""What commits a data record's written paths (ADR-035 D3, D6; ADR-036 D2).

The domains that write a data record where it is read, the queue and the
work items, hand the paths an edit wrote to a :class:`RecordCommitter` once
the record is written. The protocol lives here, beside its Null Object,
because both domains take it and ``domains/queue`` imports
``domains/workitem``. The implementations, which know git, are the CLI's,
the composition root, which injects them.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class RecordCommitter(Protocol):
    """What commits a record's written paths: a Strategy.

    ``commit`` takes the paths an edit wrote and the one-line message, and
    answers ``None`` when it committed or had nothing to commit, else why it
    did not. It is called after the record is written, so its answer never
    fails the edit.
    """

    def commit(self, paths: Sequence[Path], message: str) -> str | None: ...


class NoCommit:
    """The committer that commits nothing: a Null Object, the default of every
    domain built without one."""

    def commit(self, paths: Sequence[Path], message: str) -> str | None:
        return None
