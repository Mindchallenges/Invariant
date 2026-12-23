Host binding
============

A host session and an invariant session are **1:1**. The binding is what makes
attribution answerable at all: without it, several sessions running against one
repository are indistinguishable from the shared checkout.

It is made automatically. ``session start`` runs through a shell, and a shell
tool call carries no hook payload, so the CLI cannot see the host identifier —
the host adapter records it in ``PostToolUse``, which has the identifier and
brackets the exact call that registered the session, reading the new session's
id out of that command's own output rather than guessing.

Two commands claim a session that way, and **exactly** two: ``session start`` and
``session resume``. Both run through a shell, so the CLI can see the host
identifier for neither; everything else that names a session is a query. The
narrowness is load-bearing rather than tidy. The id is read as ``session <id> (``
anywhere in the tool response, and ``session plan show`` prints a header spelled
``plan for session ab12cd34 (add-widget) — 2/5 done``, so a pattern widened to
"any ``invariant session`` command" would bind this host to whatever session a
read-only query happened to name — quite possibly one the caller was only
looking at. ``session status``, ``session list``, ``session sync`` and ``context`` all
print the same sequence.

**The claim binds; it does not re-resume.** By the time ``PostToolUse`` sees a
resume's output, ``SessionDomain.resume`` has already incremented
``resumed_count`` and written the standstill row, so the hook calls
``adopt_host_session`` for both verbs rather than routing the resume back through
the domain method of the same name. A second call there would count one pickup
twice and leave two ``resumed`` rows describing one event. ``adopt_host_session``
is sufficient, and it is sufficient because of the narrowing above: its refusal
names a **live** binding only, so a spent one goes straight through to
``_bind_host`` — which is where ``host_ended`` is cleared and the outgoing id is
kept. What the hook owes is the half the CLI could not do, which is *which*
host session claimed it, and nothing more.

The verdict commands are the second place a command's output links a shell
call to what it wrote (ADR-012 A4 increment 8, ruling c). ``invariant guidelines verdict`` and ``verdicts submit`` print the submission's token. The
hook reads it from ``tool_response`` (``_response_text``, the one reading both
use) and stamps the acting agent on the records carrying it. The command
pattern is narrow for the reason the claim's is: ``verdicts show`` is a read
and is not matched.

The one other thing that call carries is the handoff claim. A host launched by
``session handoff`` inherits ``INVARIANT_HANDOFF``, and the same PostToolUse that
binds its first ``start`` or ``resume`` passes that token to
``SessionDomain.claim_handoff`` (see "A note leaves the offer three ways"). It is
here for the reason the binding is: this is the first moment a write is both
allowed and bracketed by the act it records.

Enforced in both directions. A host session that already owns a live session
cannot start a second; a session bound to a **live** host is not rebound to
another without ``--force``. Rebinding silently would hand a pipeline, its
evidence and its declared file set to an owner that never did the work. A
binding whose host has *ended* is spent rather than live, and replacing that one
is a different operation — see "A session outlives its host" below.

The binding is host-to-session and **never** host-to-worktree. Registering
without isolating is legitimate — a device soak owns no code — so a session
with no worktree is fully bound and fully valid.

Three kinds of session stop competing for attribution, because none of them was
ever a real answer:

+----------------------------------+----------------------------------+
| Excluded                         | Why it was never the caller      |
+==================================+==================================+
| **Stranded** — worktree          | Cannot be worked in. Left in, it |
| recorded, gone from disk         | pads every ambiguity report      |
|                                  | forever.                         |
+----------------------------------+----------------------------------+
| **Host ended** — ``SessionEnd``  | Whoever is asking, it is not     |
| fired                            | them.                            |
+----------------------------------+----------------------------------+
| **Bound elsewhere**              | Under 1:1 that is a definite no, |
|                                  | not an unknown.                  |
+----------------------------------+----------------------------------+

A host session that owns nothing is therefore **not ambiguous** — it owns
nothing. It is told to start a session, or to claim an unowned one, rather than
asked to pick from a list in which none of the entries is it.

``SessionEnd`` marks the binding spent; it does **not** abandon the session. The
session may hold unmerged work in a live worktree, and destroying that because
a terminal closed would be the library doing the one thing it exists to
prevent. ``invariant session reap`` abandons a stranded session only once its
branch is gone too — a worktree can be removed while its branch still holds
recoverable commits, so the narrow condition is the safe one.

A session outlives its host
---------------------------

A plan that needs several agent-host sessions runs on **one** invariant session
and merges once, at the end. Without that, the second Claude session starts a
second invariant session under the same task name, the plan forks, and two
branches hold half the work each. The binding is what has to give, and the
distinction that lets it give safely is between a binding that is **spent** and
one that is **live**.

+---------+---------------------+----------------+---------------------+
| Binding | ``host_session_id`` | ``host_ended`` | May be replaced     |
+=========+=====================+================+=====================+
| Live    | set                 | false          | only with           |
|         |                     |                | ``--force`` — this  |
|         |                     |                | is the hand-over    |
|         |                     |                | ADR-001 D19 forbids |
+---------+---------------------+----------------+---------------------+
| Spent   | set                 | true           | yes:                |
|         |                     |                | ``session resume``, |
|         |                     |                | or                  |
|         |                     |                | ``session adopt``   |
+---------+---------------------+----------------+---------------------+
| None    | unset               | —              | yes                 |
+---------+---------------------+----------------+---------------------+

``SessionEnd`` marks a binding spent, and a spent binding has nobody on the other
end to have a pipeline, an evidence trail or a declared file set taken away from
them. That is the whole of the argument: the refusal in ``adopt_host_session``
exists to stop work changing owner behind its owner's back, and there is no
owner. So the refusal is narrowed by one clause rather than removed, it now says
the binding is *live*, and it names ``session resume`` as the route for the other
case.

**The resumable set is the exact complement of the attributable one.**
``attributable()`` answers "who could be calling right now", and excludes a
session whose host has ended because whoever is asking, it is not them.
``resumable()`` answers "what did somebody put down here", and admits only those.
The two lists are disjoint by construction, which is why the predicate is
written from ``live()`` rather than by widening ``attributable`` with a flag:
widening it would make the hooks that decide whether an edit is allowed start
seeing candidates that are provably not the caller, which is the ambiguity the
1:1 binding exists to remove. Two further filters remove sessions that are not
really on offer — a **stranded** one has no worktree to work in, and one
registered elsewhere is somebody else's.

**Resume replaces the binding; it never vacates it.** The tempting shortcut is
to clear ``host_session_id`` and let the ordinary unbound path pick the session
up. It is a defect, and the chain is worth writing down because every link is
invisible from the line that would cause it: a vacated session rejoins
``attributable()``; a *peer* host that owns nothing and had one origin candidate
now has two; ``resolve`` answers ``ambiguous``; ``Context.rule_context`` renders that
as ``session=None``; and ``pre-tool-use`` **denies** an unattributed edit. Resuming
one session must not be able to refuse another session's tool call. For the same
reason the write clears ``host_ended``: ``by_host_session`` filters on it, so a
session picked up with the flag still set resolves to nobody for every
subsequent hook in its new host.

**A session can be put down at birth.** ``start(parked=True)`` registers a
session for a later host rather than for the caller (ADR-016 ruling 9): it
binds no host whatever the environment names, takes a fresh identifier
rather than ``INVARIANT_SESSION_ID``, and is saved with ``host_ended`` set, so
it is in ``resumable()`` from the start and ``session resume`` binds it like any
other. ``invariant docs assess --plan`` records the all-at-once docs plan on
one; the command that records a plan is not the host that will do it, and
its output never prints the binding sequence ``session <id> (``.

**Resumption is never automatic.** A host session that finds a resumable
session has not thereby claimed it. Picking up unfinished work brings a pipeline
state, a declared file set and a branch along with it, so it is a decision
somebody makes and a command somebody runs. What *is* automatic is the refusal
in the other direction: ``session start`` refuses a task name whose resumable
session is sitting right there, names the address and its progress, and gives
the command that picks it up. A warning printed above a successful ``start`` would
be prose-as-control-flow — it does not stop the fork, and by the time anyone
reads it there are two branches. ``--force`` starts a genuinely separate session.

**The greeting names what it will not do automatically.** A session somebody
parked here is invisible unless it is offered, and the greeting listed only
sessions with **no** owner — so the one kind that can actually be picked up was
the single thing it could not mention, and finding it required already knowing
it was there. ``SessionStart`` now prints the resumable set **above** the unowned
one: a definite offer, carrying a name, a state and a progress count, above a
conditional hedged with "only if it is yours". The other order buries the
answer under the caveat. It is capped at three against six for the unowned
list, because each line carries a progress clause and runs about twice as wide
and the block is injected on every ``SessionStart``; the overflow is named rather
than dropped, behind ``invariant session list``. Nothing on that path writes —
``resumable()`` is written from ``live()`` and sorts a list — and nothing may start
to, because a hook that wrote on every ``SessionStart`` would stamp heartbeats
and race every other host against one registry in order to say hello.

One write sits beside that path and does not contradict it, because it touches
neither this project's registry nor any session. The ``hook`` command registers
the project in the oracle's USER-level index ("User-level state" below) after
the greeting is computed: it reads first and takes that index's lock only for a
project the index has never seen, so it writes once per project, ever, and not
once per start. It is skipped for ``doctor``'s probe, and a failure there is
swallowed whole — it can never change the greeting or mark the hook degraded.

**The turn projection reports the plan, not the checklist.** A session that
outlived a host says so once, with the count; then at most two lines from
``core.plan.summary_lines`` — the next deliverable and the one after it — and
everything else behind ``invariant session plan show``. It sits below the
stand-down banner, which keeps its place as the only line reporting an absence
of enforcement, and above ``session may go to:``, which is machinery: the plan is
what the turn is *about*. Both halves are silent by default, so a session with
no plan that was never resumed projects exactly as it did before this existed.
An empty plan renders nothing at all rather than ``(no deliverables recorded)``,
which is the opposite of what ``plan show`` does and deliberate: that answer is
right for a direct question and wrong for a line every project sees on every
turn, where a permanent report of an absent checklist is what teaches a reader
to skip the whole block.

Resume also refuses a **merged** or **pushed** session without ``--force``: the
deliverable set already landed, and accumulating new commits onto a merged
branch puts them behind a spent ``push_barrier``, which is finished work with no
route out of the session holding it.

**A name is an address.** ``session start`` appends the session id to the task
slug, so the name a human types identifies exactly one session. Uniqueness is
then structural rather than checked — ids are unique, therefore ``slug-id`` is —
and the rejected alternative, keeping bare slugs and refusing a duplicate,
refuses the case this feature exists for. Lookup is a ladder, first hit wins:
exact id, exact name, bare slug, unique name prefix. Every rung but the first is
scoped to live sessions; the first is not, so an id naming a torn-down session
is told it is torn down rather than told it does not exist.

**The resume is recorded in ``history`` as a standstill row** — same shape as a
transition, with ``from`` equal to ``to``. It is not decoration. It is where the
usage counter changes identity, so the seam sits on a row that says it is a
seam; and it absorbs the dormant interval, because ``elapsed`` is wall time since
the last heartbeat and without this row the days between two host sessions land
on the next real transition and read as "this state took three days".
