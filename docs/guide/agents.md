# The agents

`invariant init` installs five agents into `.claude/agents/`. They are
ordinary Claude Code subagents — markdown files with a frontmatter — written
to drive the CLI, so that the discipline the gates enforce is also the
discipline the agents practise. Claude Code picks them from their
descriptions; you rarely name one.

| Agent | Pipeline role | Invoked when you say |
|---|---|---|
| `feature-architect` | `design` | "add…", "refactor…", "fix this bug", any coding task |
| `compliance-reviewer` | `review` | "ship this", "commit this", "pre-commit", "review and commit" |
| `guideline-judge` | `judge`, once you arm it | dispatched by the parent between the build and the landing |
| `backlog-curator` | — | "we should…", "park this", "file a bug", "X is broken" |
| `bug-reproducer` | — | "reproduce BUG_<id>", "is this bug still real", "prep this for dev" |

## What each one does

### feature-architect — design and build

Reads the architecture index and the pages of the levels the task touches
first (the `docs.read_architecture` gate), plans the change against the
dependency diagrams rather than by file search, implements with TDD to
`methodology.gates.coverage_min` on every touched file, applies the Boy-Scout
rule to files it touches, and updates the architecture pages so the diagrams
stay true: each piece on the page of its level, as [The
documentation](documentation.md) says. It advances the pipeline through `red`,
`green`, `refactor` and stops at `reviewing`; it does not commit.

It **stops early** with a `STOP` report rather than guessing when the task
needs a UI design, an ADR-worthy decision, a cross-cutting refactor you must
scope, or a schema migration you must confirm.

### compliance-reviewer — review, commit, land

Reviews the session's declared files against the project's compliance
checklist and the engine's rules, resolves what it finds, builds, runs the
suite and coverage, writes a risk assessment, and commits. In the documents it
looks for text on the wrong level, a page that became a diary and a page near
the line limit. Then it asks the engine whether the session's plan is complete:

- **open deliverables** → `VERDICT: INCREMENT COMMITTED`. The commit is on
  the session branch and the session stays open. This is a success and the
  designed resting state; do not re-invoke it "to finish".
- **plan complete (or no plan)** → it runs `session review`, `session merge`,
  and `session teardown`, and the work is on the base branch.

It never pushes unless `session.push` is on, and it reviews only the files
you name — see below.

Where a judge role is configured (below), it records no guideline verdict:
the judge has recorded them, and it lands. A fail whose rule says `Fix:
local` it fixes, then hands back `VERDICT: REJUDGE` so the judge looks again
at the rules the fix touched. A fail whose rule says `Fix: design` goes back
to `feature-architect`: it moves the pipeline back to the build and hands
back `VERDICT: DESIGN-FIX`.

### guideline-judge — the verdicts, from an agent that does not land

Judges every judgement rule the change owes against the diff and records the
verdicts with `invariant guidelines verdicts submit`. It reads and runs
commands, and changes no file. Its report lists each fail with its kind of
fix (`design` or `local`, from the rule's `fix` or its family), and flags a
finding worth an ADR or on a rule you own, which come to you. It is installed
everywhere and armed only where you set `agents.roles.judge:
[guideline-judge]`; then `agents.judge_agent_ran` holds the landing until a
judge ran (ADR-040).

The parent runs the loop: `feature-architect`, then `guideline-judge`, then
`compliance-reviewer`; on `REJUDGE` the judge again, then the reviewer; on
`DESIGN-FIX` the architect (design documents first, then code and tests),
the judge, the reviewer. No agent dispatches another.

### backlog-curator — ideas and bugs

Classifies what you said as an idea or a bug, interviews you one round at a
time for the fields the entry needs, checks the backlog for duplicates, links
the architecture page it is about, scores it (value × effort for ideas, severity ×
priority for bugs) and writes it through `invariant item new`. Work items are
data, not code: the entry is committed immediately on the base branch, outside
any session.

### bug-reproducer — prove it before fixing it

Takes a filed bug, writes **one** test that fails on the reported symptom,
runs it, and returns exactly one verdict: `RED-CONFIRMED` (commits the failing
test and moves the item `filed → reproduced`), `ALREADY-FIXED` (names the
commit), `HARNESS-BLIND` (the test cannot see the surface — the attempt is at
fault, not the bug) or `DEVICE-ONLY` (real, but not expressible in the test
target). It never fixes the bug. The work-item machine has no edge from
`filed` to `fixed`, so this agent is how a bug becomes fixable at all. Under
the `bugfix` methodology its session ends at the pipeline's `reproduced`
terminal, which the review boundary accepts, so the proof merges on its own and
the fix is a later session's (ADR-006).

## What they need from you

Each agent's description carries a *parent-agent instruction* — what the
calling Claude session must do around it. Two of them matter to you directly:

1. **Reports are pasted verbatim.** Every agent ends with a fenced report
   block, and the parent is told to paste it into the chat before any summary.
   If you are reading a paraphrase, something upstream ignored the instruction.
2. **The reviewer is told what it owns.** The parent passes `SESSION FILES:`
   (the files edited in this session) and `DELIVERABLES DONE: 1, 3` (plan
   entry numbers from `invariant session plan show`). Name no deliverables and
   it marks none — it will not guess which line of a checklist a diff
   discharged.

## When they need your decision

An agent that needs a decision only you can take files it whole, with
`invariant ask file`: what it is about, why now, the choices with what each leads
to, and which one it recommends. It asks you in the conversation's own dialog and in
Oracle at once: tap your answer in either. The first one counts and closes the other.
While the dialog is open the agent stands still. Where its program has no such dialog,
it does everything your answer cannot change, then waits. Its session cannot merge while a question of its own is open or your
answer unread.

An answer is not a signature. Where a rule needs yours, the agent asks for that
separately, as below.

## When they need your ruling

A finding on a rule you own (`Owner: user` in `invariant guidelines show`)
that an agent cannot fix is yours to rule on. The agent proposes the exact
line (`invariant guidelines except …`, `loosen`, `retire`, `plugins
essential`, `plugins approve`) in its report for you to run.

Once you have registered a passkey and added yourself as a signer
([Signed rulings](signed-rulings.md)), a ruling the change cannot land
without is asked for by `feature-architect` or `compliance-reviewer` itself
(the command with `--to <your signer name>`), and signed by you on the oracle
page. The agent says on the oracle that it is
waiting, and waits, rerunning the same command until you sign; it never goes
on without the signature and never writes the ruling by hand. A refusal is
handed back to you. Optional proposals stay lines in the report.

## How the engine sees them

Two pipeline states carry a role: the design state is owned by
`agents.roles.design` and the review state by `agents.roles.review`, with
`agents.roles.judge` answering for its verdicts where you arm it. When
Claude Code dispatches a subagent, the `PostToolUse` hook records which one
against the current pipeline, and `agents.design_agent_ran` /
`agents.review_agent_ran` check for it on the way into the landing state
(`committed`). A methodology with no design state, such as `chore`, carries
only the review-agent check. Both are
advisory in every shipped profile — set them to `block` once the project has
decided that coding always goes through the agents. `agents.judge_agent_ran`
is the third: not applicable until `agents.roles.judge` names an agent, then
blocking in the `standard` and `strict` profiles.

A dispatch made before any pipeline is running is recorded nowhere, and a
pipeline started afterwards will not see it. So when you dispatch a design or
review agent with no pipeline running, `agents.gated_dispatch_has_pipeline`
warns *before* the agent starts and names the fix
(`invariant pipeline start --methodology <m>`). The dispatch still goes ahead.
Other agents, such as the backlog curator, get no warning.

A judgement verdict records who submitted it, for audit only. When a
subagent runs `invariant guidelines verdict` or `verdicts submit`, the
command prints a submission token. The `PostToolUse` hook reads that token
and stamps the agent's name on those verdicts, once. A verdict you submit
yourself from the main conversation carries no agent. No gate reads the
agent, so who submitted a verdict never changes whether it counts. A
verdict is accepted in a state with the `review` role, or a `judge` role
in a methodology of your own.

## Keeping them current, and making them yours

The library ships each agent in a host-neutral form, naming capabilities
(read, edit, shell, dispatch) rather than a host's tools, and the install
renders it into the host's own file. Library agents are **managed** files:
the frontmatter carries a digest of what was installed, so `invariant doctor` can tell three states apart —
current, installed from an older release, or edited by you.

```bash
invariant agents list                      # installed? loadable? which role and tier?
invariant agents show feature-architect    # the text an install would write; writes nothing
invariant agents show feature-architect --sections  # the section ids it is cut into
invariant agents install                   # rewrite stale copies; skip and NAME edited ones
invariant agents install --overwrite-local # take the shipped version back
```

An agent you have edited is yours: no install flattens it without
`--overwrite-local`, and `doctor` reports it as *edited locally* rather than
as broken. For agents that are entirely your own, list them under
`agents.local` in the manifest and the library leaves them alone; to make one
answer for a pipeline role, name it in `agents.roles`.

```yaml
agents:
  local: [api-reviewer]
  roles:
    design: [feature-architect]
    review: [compliance-reviewer, api-reviewer]
```

An agent may state a capability tier, `light`, `standard` or `deep`. It is a hint
and no gate reads it, and the shipped agents run on your host's default model
until you say otherwise. To choose, map a tier to whatever your host calls the
model you want, and override a tier per agent if you need to:

```yaml
agents:
  tiers:
    backlog-curator: light     # overrides the default its source states
host:
  tier_map:
    deep: <your host's name for it>
```

An install writes that value as the agent's `model` line. A tier with no entry
writes no line. After changing either key, `doctor` lists the affected agents on
its *agent tier hints* row and `invariant agents install` applies them. Set the
model here and not in the installed file: a hand-edited model line makes the copy
*edited locally*.

The same mechanism covers Claude Code commands and skills
(`invariant assets list`, `invariant assets install --kind command|skill`),
should a future release or your project ship any.
