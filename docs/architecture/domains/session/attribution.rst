Attribution
===========

Which session a tool call belongs to, most reliable first:

1. An explicit ``--id``, else ``INVARIANT_SESSION_ID``. The argument outranks the
   variable, and the two naming different sessions is refused before
   anything is recorded (IDEA_042).
2. The host's session identifier, when the caller supplies one.
3. The session whose worktree contains **the file the call names** — the
   destination of a write, or the path a read was aimed at.
4. The session whose worktree contains the working directory.
5. The single session registered at or above the working directory.

Steps 2 and 3 exist because step 4 cannot be relied on: a host runs hooks from
the project root and may reset the working directory between tool calls, so
with several sessions live, every one of them looks identical from the shared
checkout — attribution fails precisely when the isolation rules need it.

Step 3 is what keeps an edit attributable when step 2 is unavailable, which is
the common case rather than a rare one: a session registered before the host
identifier was recorded has none, and the documented fallback —
``INVARIANT_SESSION_ID`` — is an environment variable that an edit tool call has
no way to carry. A destination path depends on neither.

The order matters. ``target`` sits *below* the host identifier so that who is
writing beats where the bytes land: a session writing into a peer's worktree
stays attributed to the writer, which is what makes that a detectable
violation instead of a silent reattribution. And a target that belongs to no
worktree is not an answer — resolution falls through, so an edit aimed at the
shared checkout still reaches ``session.no_edit_in_main_checkout`` with a session
to report against.

When step 3 succeeds and the session has no host identifier recorded, the
mapping is **learned**: the next call from that host session resolves by
identifier alone, including calls that carry no path at all. Only step 3 may
teach it. Learning from a weaker signal would bind the wrong pair permanently.
Learning is reserved to a call that *wrote* — a read is evidence of where the
reader was looking, not of who owns the worktree.

**Built (:need:`ADR-014 <DEC_ADR_014>` D5, increment 4b;
:need:`DEC_ADR_014_I4B`).** A store has no worktree per session, so a store
doc path names no session by itself. A Read or an edit of one is attributed by
the ordinary order above (host binding, then the working directory) and then
checked against the holder of the path's docs-lock unit; holding the lock
never turns an ambiguous resolution into a proof (BUG_028). In order, at a
pre-tool-use call naming a store path of the host's own project:

1. **Which paths.** ``core/doclock.classify`` places the path: outside the
   store, a data record kept there (memory, the backlog, reports, sweeps:
   outside the lock, ruling 20), ungoverned (its git directory, anything
   under no policy record and no area), or a policy path with its unit (under
   ``records.docs`` or ``records.guidelines`` kept in the store, the store's
   own ``invariant.yaml``, which holds the guidelines' policy keys since
   increment 4c-2, :need:`DEC_ADR_014_B143`, or matched by a declared area).
2. **The grant.** For a session the call *proves* (explicit, host, target,
   prompt, cwd), the session domain takes the unit when it is free: nobody
   holds it, nobody queues for it, and the session's lease waits for no unit
   sorting before it, so the grant can never leave the lease holding a unit
   after one it waits for (``docs_access``). The same call refreshes the
   heartbeat and opens any span a release handed to the session. A guessed
   session (``origin``) is granted nothing.
3. **The rule.** ``store.docs_lock_held`` then allows the call if the
   resolved session, proven or guessed, holds the unit, and refuses it
   otherwise, naming the unit, its holder, the session's queue position and
   the command to run (``docs lock``, ``--wait``, or ``--take-over`` for a
   stale holder). A call that resolves to no session is ungoverned, as at
   every pre-tool-use rule.

``docs_roots`` names the store's main checkout for docs kept in a store. A
path in the host project's own store is home, not foreign. A path in another
project's store (``core/stores.store_root_of``, when no project claims it) is
**unplaced**, reason ``store``: no path in a store names a session, so it is
recorded nowhere and a Read says so. D5 had that path reach its repository
through ``store.repos`` and the user config; neither names a checkout, and the
lease record's holder is the lock, which may not stand in for attribution, so
the honest answer is the one ADR-011 gives any path no worktree contains. This
extends ADR-011 to a session's legs. 4a's ``docs lock`` names its session
explicitly (``--id``, then the ordinary order) and records nothing as
evidence.

**A read of a store doc carries its lease.** The ``docs_read`` row of a store
policy path is ``{"path", "lease", "unit"}``, the lease ``None`` when the
session did not hold the unit; every other row is the path, as before, so an
in-repo project's evidence is unchanged. For docs kept in a store,
``docs.read_architecture`` counts only rows whose lease one of the session's
spans ran under (it holds or held it), and says how many reads it set aside.

**A resolution is not automatically an identification.** Steps 1–4 name the
session from something the call itself carried; step 5 names the only session
left standing. Both return a session, and only the first four are evidence.
Writing evidence on step 5 is how a *foreign* session's agent came to sit in a
pipeline that never dispatched it: a curator run in the shared checkout, under
a host bound to nothing, resolved to whichever session happened to be the sole
attributable candidate — and the pipeline that received it would then clear a
block-level ``agents.*_ran`` gate on work that never happened in it (BUG_028).

So the evidence writers ask ``Resolution.proven``, not ``resolution.session is not None``. Enforcement and display still use step 5: telling somebody where they
probably are is a fair use of a guess, and recording a fact against them is
not.

**What may not be recorded may still have to be said.** The ``proven`` rule
decides what gets written; it does not decide what may be left unsaid. A
session has two copies of every file — the shared checkout's and its
worktree's — and only the worktree spelling identifies the reader, so a docs
read aimed at the shared checkout while several sessions are live resolves at
step 5 or lower and is discarded. Discarding it is correct. Its **silence** was
not: ``docs.read_architecture`` is block-level, and a discarded read and an
absent one produced the same verdict and the same remedy line, so the advice
the gate gave back was the action that had just been thrown away (BUG_046). An
unproven read of an architecture doc now reports the drop in the turn it
happened, on the same reasoning as an unrecordable dispatch — and with the same
restraint, since ``Read`` fires on everything an agent opens: only a read that
would have been evidence speaks, and only when a governed session exists to
hear it. An ungoverned turn stays silent.

**A proof of identity is not a proof of place**, and an actor row needs both.
Step 2 deliberately outranks step 3 — who is acting beats where the bytes land
— so it answers identically for an architect writing inside its own worktree
and for a curator filing a bug in the shared checkout, because a subagent
shares its parent's host identifier. Both are ``host``, both are proven, and only
one of them worked in the pipeline. A *dispatch* row can live with that: at
dispatch time there is no better evidence, and the row only claims the request
resolved here. An *actor* row claims the agent worked here, so for the host
route — and only for it — the location is asked for explicitly rather than
inferred. A session with no worktree passes on the binding alone, having no
location to contradict.

**A shell call's place is where its commands run**
(:need:`ADR-025 D1 <DEC_ADR_025_D1>`, BUG_125). A call naming a destination
is placed by it. A shell call names none, and the hook's working directory
cannot place it: a subagent's shell starts at the host's working directory,
the shared checkout, on every call, so a subagent working only through the
shell spells every call ``cd <worktree> && ...`` and the hook never stands
anywhere but the shared checkout. Such a call is placed by the directory each
of its commands runs in, read by ``core/shell.working_directories`` from the
hook's working directory: a top-level ``cd <dir>`` or ``pushd <dir>`` in
sequence (``&&`` or ``;``) moves every command after it, and ``git -C <dir>``
moves that git invocation; a newline ends a command, a ``cd`` is logical and
``git -C`` physical, and a directory not there after the call was never
entered. The call is placed in a worktree only when every
one of its commands runs inside that one session's worktree. A path a command
only names is not place, so ``echo <worktree>`` and ``grep x <worktree>`` run
from the shared checkout stay the shared checkout's, and so does the curator
above. A command whose directories cannot be told from its text (a ``cd`` in
a pipe, a subshell or behind ``||``, an expanded target, ``--git-dir``) is
placed nowhere, and one that runs nothing (a bare ``cd``) places nothing. A
change inside a nested shell string (``bash -c '...'``) is not read. Any
other pathless call stands where the hook does.

Where the location contradicts the binding, the location wins and the run is
recorded against the session it landed in. That is step 2 inverted, for the
same reason the dispatch route already inverts it when a brief names a
worktree: the host is not acting there, it is delegating into it, and the run
belongs to the delegate. One binding holds one session, so a parent driving two
tracks cannot represent the second — and refusing outright would leave that
track unable to record any agent that never names a path, which is the original
wedge from the other end. The inversion is safe because it applies only when
the host names an ACTOR, and a main-loop turn never does: a session reaching
into a peer's worktree by hand stays attributed to the reacher, and stays a
detectable crossing. When a *dispatch* cannot be recorded — the route was a guess, or the
session has no pipeline — the hook says so in the turn where it happened,
because the alternative is the caller discovering it at a blocking gate at the
end of the phase, when nothing it can do will satisfy it.

**One order, every recorded call.** Enforcement resolved through this order and
recording did not: a docs read and an agent dispatch used steps 2 and 4 only,
so a ``Read`` naming a file inside a session's worktree was not attributed to
that session while several were live — the payload carried the answer and the
recording pulled the same key out one line later purely to store it (BUG_010,
narrow half). Both now resolve here. A call carrying no path, which is every
agent dispatch, simply finds nothing at step 3 and continues; that is the
order working, not an exception to it.

**Which project, before which session (ADR-011).** The order above runs inside
one registry, and the state root is per-repository (see "Storage layout"). So
a session in another project cannot be found by searching the host's registry,
however the call names it. A host rooted in project A that drove a session in
project B therefore recorded nothing at all (BUG_040). Before f1396f9 it was
worse: the call was recorded into A by A's host binding, which greened a gate
in A on work done in B (BUG_010).

Attribution is now within **the project the call's path names**. That is the
host's project unless the path lies in another project's live session
worktree. Before the order runs, the hook asks which project the call's paths
belong to:

- **Where a path's project comes from.** The project is the nearest manifest
  above the path, loaded from its repository's main checkout. It is foreign
  when its state root differs from the host's. Nothing else is consulted, the
  oracle's index included: the index only knows projects a host has been
  rooted in, and that is exactly what the failing case lacks.
- **When the call is re-rooted.** A ``file_path`` is re-rooted when it lies in a
  live session worktree of that foreign project. A brief is re-rooted when
  every live-worktree match among the paths it names, the host project's
  included, lands on one session, and that session is foreign. The call is
  then handled whole, PreToolUse and PostToolUse alike, by a context rooted in
  that project. That context stands in the session's worktree and carries no
  host identifier. Inside it the order above runs unchanged, and resolves at
  step 3 (or at ``prompt``, for a dispatch).
- **No binding crosses roots.** ``SessionEnd`` fires in the host's own project,
  so a binding learned in a foreign registry could never be marked spent.
  Step 2 therefore does not operate across roots, and nothing is learned
  there.
- **An unplaced call is recorded nowhere.** This is a call that names a path
  inside another invariant project and fails the test above: no live
  worktree contains the path (the main checkout, or a torn-down or stranded
  session's worktree), or its matches span more than one session. It is
  recorded nowhere, the host's project included. A dispatch, or a read that
  would have been docs evidence there, says so in its own turn, under the
  BUG_046 restraint above. An edit stays silent, because nothing a gate waits
  for was lost.
- **Explicit identity disables the route.** An explicit ``INVARIANT_SESSION_ID``
  names a session in the project that reads it, so it keeps the call at home.
- **Ungoverned paths are ignored.** A path in no invariant project changes
  nothing, as before.
