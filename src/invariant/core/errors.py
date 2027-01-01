"""Error types, each carrying the process exit code it maps to.

The exit codes are part of the CLI contract (``docs/architecture/cli.rst``): a
shim must be able to tell "a gate said no" apart from "the tool broke", so
those never share a code.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path


class InvariantError(Exception):
    """Base for every error this library raises deliberately."""

    exit_code = 1


class GateFailure(InvariantError):
    """A gate evaluated unclean. Not a crash — a verdict."""

    exit_code = 1

    def __init__(self, message: str, verdicts: list | None = None) -> None:
        super().__init__(message)
        self.verdicts = verdicts or []


class TransitionError(InvariantError):
    """A transition the machine does not permit structurally.

    Distinct from :class:`GateFailure`: a gate failure means "not yet", this
    means "never from here". Policy can downgrade a gate; it cannot make an
    edge exist that the machine does not declare.
    """

    exit_code = 1


class UsageError(InvariantError):
    """The caller asked for something malformed."""

    exit_code = 2


class ManifestError(UsageError):
    """The manifest is missing, unparseable, or invalid.

    ``project_root`` and ``manifest_path`` name the project the refusal is
    about, when the lookup had found one (``Manifest.locate``): a caller that
    reports on a project which does not load, ``doctor`` or the oracle, can
    still say which.
    """

    exit_code = 2
    project_root: Path | None = None
    manifest_path: Path | None = None


class UnknownRuleError(ManifestError):
    """``enforcement.rules`` names an id the rule registry does not carry.

    A :class:`ManifestError` like any other; the id is kept so a reader that
    can tell an older build from a mistyped override can say which it is
    (the oracle, BUG_089).
    """

    def __init__(self, message: str, rule_id: str) -> None:
        super().__init__(message)
        self.rule_id = rule_id


class LimitsCrossed(ManifestError):
    """Two limits of the user's file stand in the wrong order: ``lower`` is over ``upper``.

    The message names the file and both keys, for whoever loads it. Who changes one of
    them in place says it by the other's name instead (``domains/settings``), from the
    keys and what each ``holds``.
    """

    def __init__(self, message: str, lower: str, upper: str, holds: Mapping[str, int]) -> None:
        super().__init__(message)
        self.lower, self.upper, self.holds = lower, upper, holds


class TurnNotReached(InvariantError):
    """A heavy run that was not started: another one had the turn all the while
    (ADR-046 D18), or the machine had too little free space for it (ADR-051 D8). It says nothing about the work, and nothing was recorded.

    The code is the one mail and other queues use for "try again later". It is
    none of this contract's others, nor one a common test program exits with.
    """

    exit_code = 75


class StateError(InvariantError):
    """The state store is unreadable, unwritable, or wedged.

    Always reported rather than worked around. A store problem that gets
    silently papered over produces exactly the invisible non-compliance this
    library exists to eliminate.
    """

    exit_code = 3


class LockTimeout(StateError):
    """A store lock could not be acquired in time.

    Deliberately an error rather than an unbounded wait: a wedged lock must be
    visible, because the recovery path is a human running ``state repair``.
    """

    exit_code = 3
