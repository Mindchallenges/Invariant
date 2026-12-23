"""The operations a landing is made of (ADR-046 D16, D17).

A *Service Layer* (``patterns.rst#enterprise.service-layer``): ``session turn``, ``session
sync``, ``session merge`` and ``session resume`` run these. Whose turn it is stays
``core/landingturn``'s, what a moved base does to a verdict ``core/verdicts``', what the
tests still owe ``core/rules``', and each record is written by the domain that owns it.

Whether a session's window is gone or at work is handed in as ``window``, since only the
command line may ask a host or the oracle.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from ..core import git, parts, verdicts
from ..core.errors import InvariantError, StateError, UsageError
from ..core.guidelines import digest_of
from ..core.landingturn import LandingTurn, Line, Place, Sign
from ..core.machines import OVER_STATES
from ..core.rules import RuleContext, evaluate
from ..core.sharing import WAITING_REPORTS

#: How often a session that waits looks whether it is its turn.
LOOK_SECONDS = 2.0
#: The gate that says what is still owed after a sync.
TESTED_RULE = "session.tested_as_landed"


class NotYourTurn(InvariantError):
    """Another session has the turn to land. Nothing was merged."""

    exit_code = 1


@dataclass(frozen=True)
class Window:
    """What a host can say of the window a session runs in (a value)."""

    gone: bool = False
    working: bool = False


@dataclass(frozen=True)
class Named:
    """A session with a place, and for how long it has had it (a value)."""

    session: str
    name: str
    for_seconds: int

    def to_dict(self) -> dict[str, Any]:
        return {"session": self.session, "name": self.name, "for_seconds": self.for_seconds}


@dataclass(frozen=True)
class Turn:
    """Who lands and who waits, seen from one session or from none (a value)."""

    #: 0 is the turn, 1 the first place in the line, ``None`` neither.
    place: int | None = None
    holder: Named | None = None
    line: tuple[Named, ...] = ()
    #: The tasks that have to land before this session may join the line (D15).
    after: tuple[str, ...] = ()

    @property
    def held(self) -> bool:
        return self.place == 0

    def to_dict(self) -> dict[str, Any]:
        return {"held": self.held, "place": self.place or None,
                "holder": self.holder.to_dict() if self.holder is not None else None,
                "line": [n.to_dict() for n in self.line], "after": list(self.after)}

    def own_words(self) -> str:
        """What this is to the session it was seen from; empty for nothing."""
        if self.after:
            return f"lands after {' and '.join(self.after)}: it joins the line once that is over"
        if self.held:
            return f"it has its turn to land, {_for(self.holder)}"
        if self.place is None or self.holder is None:
            return ""
        before = self.place - 1
        ahead = f", {before} more before it" if before else ""
        return f"waits for its turn to land: {self.holder.name} is landing{ahead}"

    def words(self) -> str:
        if self.holder is None:
            return "nobody is landing"
        return "\n".join([f"{self.holder.name} is landing, {_for(self.holder)}",
                          *(f"  {n}. {w.name} waits, {_for(w)}"
                            for n, w in enumerate(self.line, 1))])


@dataclass(frozen=True)
class Synced:
    """What a sync did (a value)."""

    branch: str
    base: str
    behind: int
    came_in: tuple[str, ...] = ()
    #: The rules whose verdict was carried over, and those to be judged again.
    carried: tuple[str, ...] = ()
    judge_again: tuple[str, ...] = ()
    #: What the merge still waits for: gate, message and the lines to run.
    owed: tuple[Mapping[str, Any], ...] = field(default=())

    @property
    def rebased(self) -> bool:
        return self.behind > 0


class LandingDomain:
    """Taking the turn, taking in the base branch, and holding the turn for a merge."""

    def __init__(
        self,
        manifest,
        store,
        sessions,
        pipelines,
        *,
        window: Callable[[str], Window | None] = lambda host: None,
        running: Callable[[int], bool] = lambda pid: False,
        common: Callable[[Any], parts.Common] = lambda manifest: parts.Common(),
        lands_after: Callable[[str], Sequence[str]] = lambda session_id: (),
        shared: Callable[[str], Collection[str]] = lambda session_id: (),
        clock: Callable[[], float] = time.time,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.manifest = manifest
        self.sessions = sessions
        self.pipelines = pipelines
        #: What the host knows of a host session's window, by its id.
        self.window = window
        #: Whether a process runs: the merge that holds the turn.
        self.running = running
        #: The files two tasks of the project may both change.
        self.common = common
        #: The tasks that have to land before a session, in words (ADR-046 D15).
        self.lands_after = lands_after
        #: The files a session shared with another task (ADR-046 D14).
        self.shared = shared
        self.clock = clock
        self.sleep = sleep
        self.turn = LandingTurn(store, self._sign, clock)

    # -- the turn ----------------------------------------------------------------

    def _sign(self, place: Place) -> Sign:
        if place.merging is not None and self.running(place.merging):
            # The project's steps after a merge run while the session reads as merged.
            return Sign(working=True)
        session = self.sessions.get(place.session)
        if session is None or session.state in OVER_STATES:
            return Sign(over=True)
        report = session.reports[-1] if session.reports else {}
        asked = report.get("at") if report.get("outcome") in WAITING_REPORTS else None
        host = session.host_session_id
        window = (self.window(host) if host else None) or Window()
        return Sign(asked=asked, gone=window.gone or bool(host and session.host_ended),
                    working=window.working)

    def take(self, session) -> Turn:
        """Take the turn to land, or a place in the line; run again, keep it. While
        another task has to land first there is no place for it, and it leaves the one it
        has: it could only keep the others waiting."""
        if session.state in OVER_STATES:
            raise UsageError(f"session {session.name} is {session.state}: it has nothing to land")
        after = tuple(self.lands_after(session.id))
        if after:
            line = self.turn.look()
            if line.place_of(session.id) is not None:
                line = self.turn.give_back(session.id)
            return replace(self._seen_by(session.id, line), after=after)
        return self._seen_by(session.id, self.turn.take(session.id))

    def wait(self, session, minutes: float) -> Turn:
        """:meth:`take`, looking again for at most ``minutes`` until it is the turn."""
        until = self.clock() + minutes * 60
        while True:
            seen = self.take(session)
            left = until - self.clock()
            if seen.held or left <= 0:
                return seen
            self.sleep(min(LOOK_SECONDS, max(left, 0.01)))

    def give_back(self, session) -> Turn:
        """Give the turn, or the place in the line, to who comes next."""
        return self._seen_by(session.id, self.turn.give_back(session.id))

    def show(self, session_id: str = "") -> Turn:
        """Who lands and who waits, and ``session_id``'s place. Takes nothing."""
        return self._seen_by(session_id, self.turn.look())

    def _seen_by(self, session_id: str, line: Line) -> Turn:
        return Turn(line.place_of(session_id),
                    self._named(line.holder) if line.holder is not None else None,
                    tuple(self._named(p) for p in line.waiting))

    def _named(self, place: Place) -> Named:
        session = self.sessions.get(place.session)
        return Named(place.session, session.name if session is not None else place.session,
                     max(0, int(self.clock() - place.since)))

    @contextmanager
    def merging(self, session) -> Iterator[None]:
        """Hold the turn around ``session``'s merge and the steps after it.

        A free turn is taken here. One another session has refuses the merge before
        anything runs. A merge that lands hands the turn on; one that does not gives
        back what it took here and leaves a turn that was held before with its session.
        """
        had = self.turn.look().place_of(session.id) == 0
        line = self.turn.take(session.id, merging=os.getpid())
        if line.place_of(session.id) != 0:
            holder = self._named(line.holder)
            raise NotYourTurn(
                f"it is not this session's turn to land: {holder.name} is landing, "
                f"{_for(holder)}. Nothing was merged.\n"
                f"  Take a place in the line, and merge when it is yours: "
                f"invariant session turn --wait 9 --id {session.id}"
            )
        try:
            yield
        except BaseException:
            now = self.sessions.get(session.id)
            if had and (now is None or now.state not in OVER_STATES):
                self.turn.rest(session.id)
            else:
                self.turn.give_back(session.id)
            raise
        self.turn.give_back(session.id)

    # -- taking in the base branch -------------------------------------------------

    def sync(self, session, cwd: Path) -> Synced:
        """Rebase ``session``'s branch onto its base, and keep account of it.

        Every refusal runs before git does, since a rebase rewrites commits. A rebase
        that stops is undone and the decision left to whoever reads why.
        """
        self._refuse_sync(session, cwd)
        with suppress(StateError):  # a sync needs no turn, so its record cannot stop it
            self.turn.touch(session.id)
        behind = git.commits_ahead(cwd, session.base, session.branch)
        if behind == 0:
            return Synced(session.branch, session.base, 0)
        cited = verdicts.cited_files(self._verdicts(session.id))
        before = self._stands(session, cwd, cited)
        done = git.replay(cwd, session.base)
        if not done.ok:
            raise UsageError(self._stopped(session, done))
        after = self._stands(session, cwd, cited)
        ground, came_in = _ground(cwd, before, after, cited)
        carried = verdicts.CarriedOver()
        if ground is not None:
            self.sessions.record_sync(session.id, {
                "from": ground.origin, "onto": ground.onto, "came_in": list(came_in),
                "same": sorted(ground.same), "changed": sorted(ground.changed),
                "gone": sorted(ground.gone)})
            carried = self.pipelines.carry_verdicts(session.id, ground)
        return Synced(
            session.branch, session.base, behind or 0, came_in=came_in,
            carried=carried.carried, judge_again=carried.judge_again,
            owed=self._owed(session.id, cwd))

    def _refuse_sync(self, session, cwd: Path) -> None:
        """What a rebase must not run over, asked before it.

        ``git rebase`` acts on whatever HEAD the calling tree has checked out, so run
        from the main checkout it rebases the base branch onto itself and exits zero:
        the invisible success ``session.ff_merge_target`` refuses at the merge.
        """
        if not session.branch:
            raise UsageError(
                f"session {session.name} owns no branch, so there is nothing to "
                f"rebase.\n  invariant session isolate --execute  creates one"
            )
        here = self.sessions.by_worktree_containing(cwd)
        if here is None or here.id != session.id:
            where = session.worktree or "(this session never isolated)"
            raise UsageError(
                f"a rebase acts on the branch the CALLING tree has checked out, "
                f"and this is not session {session.name}'s worktree.\n"
                f"  Run it from: {where}\n"
                f"  Run from anywhere else it rebases a different branch and "
                f"exits zero, which is the same invisible success "
                f"session.ff_merge_target refuses at the merge."
            )
        branch = git.current_branch(cwd)
        if branch != session.branch:
            raise UsageError(
                f"this worktree has {branch or 'a detached HEAD'} checked out, not "
                f"{session.branch}. A rebase moves HEAD's branch, so it would move "
                f"the wrong one.\n  git switch {session.branch}"
            )
        # Untracked files are not counted: git minds one only when a replayed commit
        # would overwrite it, and scratch files would make this unusable where it runs.
        dirty = git.changed_files(cwd)
        if dirty:
            listed = ", ".join(str(path) for path in dirty[:5])
            raise UsageError(
                f"{len(dirty)} file(s) carry uncommitted changes: {listed}\n"
                f"  A rebase replays commits, so it refuses to run over work that "
                f"is not in one.\n"
                f"  Commit them, or set them aside with 'git stash', then retry."
            )

    def _stopped(self, session, done: git.Replayed) -> str:
        last = done.said.strip().splitlines()
        why = last[-1] if last else "git said nothing"
        lines = [
            f"the rebase onto {session.base} stopped: {why}",
            "  It was aborted, so the branch and its commits are exactly as they were."
            if done.undone
            else "  The abort ALSO failed; check 'git status' before anything else.",
        ]
        if done.met:
            common = self.common(self.manifest)
            both = self.shared(session.id)
            shared = [n for n in done.met
                      if parts.common_file(n, common) or any(parts.same_name(n, b) for b in both)]
            own = [n for n in done.met if n not in shared]
            lines.append(f"  Both changed the same lines in: {', '.join(done.met)}")
            if shared and not own:
                lines.append(
                    f"  Every one of them is a common file of this project, or shared with another "
                    f"task that has landed, so with your turn to land you may bring the two "
                    f"together: git rebase {session.base}, keep what both sides mean, git rebase "
                    f"--continue. Say in your report what you kept. A rebase by hand carries no "
                    f"verdict over: what was judged is judged again.")
                return "\n".join(lines)
            if shared:
                lines.append(f"  Common or shared files among them: {', '.join(shared)}")
        lines.append("  Resolve it by hand — a conflict is a decision about two people's "
                     "intent, and this command will not guess at one.")
        return "\n".join(lines)

    def _stands(self, session, cwd: Path, cited: Sequence[str]) -> _Stand | None:
        """The session's change as it stands, or ``None`` when git cannot say."""
        head = git.resolve_commit(cwd, "HEAD")
        point = git.merge_base(cwd, session.base)
        change = git.own_change(cwd, point, head) if point and head else None
        if change is None:
            return None
        return _Stand(point, head, change, {name: _digest(cwd / name) for name in cited})

    def _verdicts(self, session_id: str) -> list[Any]:
        pipeline = self.pipelines.current(session_id)
        rows = pipeline.evidence.get("verdicts") if pipeline is not None else None
        return rows if isinstance(rows, list) else []

    def _owed(self, session_id: str, cwd: Path) -> tuple[Mapping[str, Any], ...]:
        """What the merge waits for now that the base is in: the gate's own words."""
        session = self.sessions.require(session_id)
        pipeline = self.pipelines.current(session_id)
        ctx = RuleContext(
            manifest=self.manifest, cwd=cwd, session=session.to_dict(),
            pipeline=pipeline.to_dict() if pipeline is not None else None,
            earlier_pipelines=self.pipelines.history(session_id))
        return tuple(
            {"gate": found.rule_id, "message": found.verdict.message,
             "run": list(found.verdict.fixes)}
            for found in evaluate([TESTED_RULE], ctx)
            if not found.verdict.ok and not found.verdict.skipped)


@dataclass(frozen=True)
class _Stand:
    """A session's change at one moment of a sync (a value)."""

    point: str
    head: str
    change: Mapping[str, tuple[str, ...]]
    digests: Mapping[str, str | None]


def _ground(
    cwd: Path, before: _Stand | None, after: _Stand | None, cited: Sequence[str]
) -> tuple[verdicts.Ground | None, tuple[str, ...]]:
    """What the sync did to the ground, and the files that came in. No ground
    where git could not say: then nothing is carried over."""
    if before is None or after is None:
        return None, ()
    came = git.changed_blobs(cwd, before.point, after.point)
    moves = git.line_moves(cwd, before.head, after.head, cited)
    if came is None or moves is None:
        return None, ()
    names = {*before.change, *after.change}
    same = {n for n in names if before.change.get(n) == after.change.get(n)}
    gone = {n for n in before.change if n not in after.change}
    return verdicts.Ground(
        origin=before.point, onto=after.point,
        same=frozenset(same), gone=frozenset(gone), changed=frozenset(names - same - gone),
        before=before.digests, after=after.digests, moves=moves,
    ), tuple(sorted(came))


def _digest(path: Path) -> str | None:
    try:
        return digest_of(path.read_bytes())
    except OSError:
        return None


def _for(named: Named | None) -> str:
    minutes = (named.for_seconds if named is not None else 0) // 60
    if minutes < 1:
        return "for less than a minute"
    return f"for {minutes} minute{'' if minutes == 1 else 's'}"
