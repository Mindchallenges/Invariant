# Configuration

One file, `.claude/invariant.yaml`. Every key has a default, so a working
manifest is three lines; everything on this page is an *override*. The
complete schema with every default is in the
[manifest reference](../architecture/manifest.rst).

```bash
invariant config show --provenance     # every resolved value and the layer it came from
invariant rules list                   # every rule, its hook event, its resolved level
```

Resolution order, lowest to highest: library defaults → the adapter for the
first ecosystem → the enforcement profile → your manifest. `--provenance`
labels each value with the layer that set it, which is how "why is this rule
blocking me" gets answered without reading library source.

## Changing one setting

You can edit the file by hand. Or let the command do it, which says what changes,
keeps your comments and commits the change on its own:

```bash
invariant config show methodology.gates.coverage_min    # one setting, told in words
invariant config set methodology.gates.coverage_min 90
invariant config set enforcement.profile loose --by Ada --reason "first week here"
invariant config set oracle.chain.hours 8-20 --all-projects
invariant config set methodology.gates.coverage_min --unset    # the value below shows again
```

A change that makes something safer is made at once. One that makes it looser asks
first: at your terminal, with your name and why (`--by`, `--reason`), or with your
passkey on the oracle page (`--to <your signer name>`), which is how an agent has to
ask. `--dry-run` only says what it would do. `--level user` sets your default for
every project that has no value of its own.

It refuses to touch a file with unsaved changes, and a setting whose files another
command moves; it names that command. `invariant configure` and the settings in
[the oracle's app](oracle-app.md#settings) write the same way.

## Enforcement

### Profiles

```yaml
enforcement:
  profile: standard        # strict | standard | loose
```

| profile | blocks | for |
|---|---|---|
| `loose` | edits in the main checkout; personal data in a document | adopting: watch what it *would* have said, then tighten from evidence |
| `standard` | the above, plus: isolate before editing; read the docs before designing; update them on a structural change; keep their pages short and on a level; a bug reproduced before fixed; the push barrier; a green suite to land | the default |
| `strict` | everything the engine can prove — coverage floor, pipeline complete, memory index current, teardown done. Two heuristics stay advisory | a team already burned by each of these |

### Per rule

```yaml
enforcement:
  profile: standard
  rules:
    coverage.meets_floor: block     # block | ask | warn | off
    docs.diagrams_current: "off"    # quote off — bare `off` is YAML for false
```

A level is a property of how a verdict is *delivered*, not of the rule's
logic, so any rule can be set to any level with no code change. `ask`
delivers the verdict to you as a Claude Code permission prompt, with the
reasoning as its text — the override is in band. A key that names no rule is
refused at load with the nearest real id, so a typo cannot silently relax
nothing.

## Commands

The adapter supplies defaults for the ecosystem (`pytest`, `npm test`,
`xcodebuild test`); override any of them, especially when the tool is not on
PATH in the shell the hooks run in:

```yaml
commands:
  build: uv run python -m build
  test: uv run pytest
  test_one: uv run pytest {selector}
  lint: uv run ruff check .
  coverage: uv run pytest --cov --cov-report=term-missing
```

A command that cannot be found records exit 127 — command-not-found rendered
as a red suite — and every test gate then reads noise. `invariant doctor`
reports each command as configured; `invariant pipeline test` is the quick
way to see whether it actually runs.

Where an ecosystem measures and *reports* coverage with separate programs,
set `coverage_report` too; joining the two into one shell command is refused,
because a shell reports only the last command's status.

## Methodology and coverage

```yaml
methodology:
  pipeline: tdd              # default for `pipeline start`
  extra_machines:            # project-local machines; same id shadows a shipped one
    - .claude/machines/spike.yaml
  gates:
    coverage_min: 85
    coverage_scope: touched  # touched | affected | all
    coverage_exclude: ["src/generated/**"]   # measured, reported, not held to the floor
    non_source: ["fixtures/**", "design/**"] # no run could produce a row; not code
    coverage_baseline: .claude/coverage-baseline.txt  # ratchet: below the floor but not below its entry passes
    coverage_advisory_paths: ["web/**"]       # floor advisory here: reported, never blocks
```

`coverage_exclude` and `non_source` answer different questions — "measured but
not held" against "cannot be measured at all" — and every path either one
sets aside is named in the verdict. `coverage_baseline` is one
`<path> <pct>` per line; a file regresses below its entry and the gate blocks,
a file below the floor but at its entry does not.

`coverage_advisory_paths` (shown above as `["web/**"]`, empty by default) is
for a phase that lands new code on scoped test suites with one full coverage
pass owed at its end. A touched file under one of its globs is named in the
verdict with its figure, or as not measured, and never fails the gate; every
other file is held exactly as before. A change that touches only advisory paths
passes without a coverage run, and the verdict says so. `invariant doctor`
lists a configured list as an active exception. Ending the phase is deleting
the list, after the owed coverage run. Each of the three glob lists must be a
YAML list: a bare string is refused at load.

### More than one ecosystem

A Python package with a web app in the same repository declares both, the main one
first. The flat `commands` are the first one's; every other has a block of its own:

```yaml
project:
  ecosystems: [python, node]
commands:
  test: uv run pytest
  node:
    test: npm test
    test_one: npm test -- --run {selector}
```

`invariant pipeline test` and `invariant pipeline coverage` then run every
ecosystem's suite, one after the other; `--ecosystem node` runs one, and a selector
runs only the suite it belongs to. A changed file is held to its own ecosystem's
tests and coverage, and `invariant sweep run` runs them all. Node's coverage is read
from the `json-summary` report. The defaults are Vitest's; a Jest project sets
`coverage` and `coverage_one` itself:

```yaml
commands:
  node:
    coverage: npm test -- --coverage --coverageReporters=json-summary --coverageDirectory={result_bundle}
    coverage_one: npm test -- --coverage --coverageReporters=json-summary --coverageDirectory={result_bundle} {selector}
```

### A sweep cadence

A project that never runs the whole suite or whole-scheme coverage on a change
moves those gates to a scheduled sweep (ADR-010):

```yaml
commands:
  test_one: uv run pytest {selector}
  coverage_one: uv run pytest --cov --cov-report=term-missing {selector}
methodology:
  gates:
    schedule:
      cadence_days: 7          # null (default): no cadence
      grace_days: 3
      gates: [coverage.meets_floor, test.all_pass]
      held_paths: ["core/**"]  # touching these still owes a full run before merge
```

A change then records its affected suites — `invariant pipeline test
--selector <tests>` and `invariant pipeline coverage --selector <tests>`. The
floor reports each touched file's scoped figure without holding it, a red
scoped run still fails `test.all_pass`, and `sweep.no_full_run` warns (blocks
under `strict`) when a full run is made on a change anyway. `invariant
override sweep.no_full_run --reason "<why>"` lets one deliberate full run
through. The manifest refuses a cadence that would still demand a full run per
change, such as an unscheduled `coverage.meets_floor` at `block`.

`commands.coverage_one` is the scoped sibling of `test_one`, with `{selector}`
substituted; each adapter supplies one, so it needs setting only when yours
differs. `held_paths` (empty by default) is the exception a project keeps for
itself: a touched file under one of those globs is held to the floor exactly as
before, and its evidence must be a full run, so record the bare `invariant
pipeline test` and `invariant pipeline coverage` for that change.
`sweep.no_full_run` answers clean for it and says why.

**Running the sweep.** `invariant sweep run` runs the whole suite once
(`commands.coverage` when the floor is scheduled, else `commands.test`) from
the main checkout, on a branch, with no tracked change (a queue kept in a
store, `invariant store migrate --to store --records queue`, makes no such
change there); it refuses anywhere else. It re-runs each new red alone, files every new red, flaky test and floor
drop as a bug carrying the commit range since the last sweep, never files a
finding an open item already holds, and commits one record under
`paths.sweeps` (default `docs/sweeps`) together with the items it filed. The
first sweep on a branch is a baseline and files nothing; `--dry-run` writes,
files and commits nothing. Scheduling it is yours — cron, a LaunchAgent or CI:

```
# crontab: early every Monday morning, from the main checkout
0 6 * * 1  cd /path/to/project && invariant sweep run
```

**Reading it.** `invariant sweep status` prints the last sweep on the branch,
its age in days, the cadence it is held to and the `sweep.fresh` verdict;
`invariant sweep show [<seq>]` prints one record. Under a cadence the floor's
advisory verdict names, for each touched file, the last sweep's figure for it
and that sweep's commit beside the scoped figure.

**Freshness.** `sweep.fresh` warns when no sweep is recorded on the base
branch, or when the last one is older than `cadence_days + grace_days` (on a
weekly cadence with the default grace of 3, after day 10), naming its age and
commit; a clean verdict names the age too. It rides beside each scheduled gate
on every transition and `invariant pipeline gates`, runs in `invariant check`,
and `invariant doctor` shows a "sweep cadence" row. It never blocks: the
manifest refuses `sweep.fresh` at `block` or `ask`. The records are read from
the base branch's commits, so every worktree and every clone that has pulled
the branch sees the same answer.

## Sessions

### Where worktrees live

```yaml
session:
  worktree_dir: null           # default: beside the repository, ../<project>-wt-<id>
  worktree_dir: .claude/worktrees   # inside it; add this path to .gitignore
  worktree_prefix: null        # null derives it from the directory name
```

Inside the repository is the better default for Claude Code specifically: the
host trusts the directory it already manages and stops confirming every entry
into a new one. `init` does not choose it for you because it needs a
`.gitignore` line a reader should see.

### Publishing

```yaml
session:
  push: false                  # true makes `session push` legal, once, after the merge
```

### What a session need not own

```yaml
session:
  exempt_paths: [".claude/*", ".claude/**", "MEMORY.md"]
  plan_stale_days: 7
```

Paths matching `exempt_paths` are never held to `session.own_file_set_only`
or to isolation — the manifest, hooks and the memory index are edited in
place. `plan_stale_days` is how long an open plan may sit before unmerged
work stops reading as parked and starts reading as stranded.

## Documentation

```yaml
paths:
  docs: docs/architecture      # what the docs-first gate reads
docs:
  format: markdown             # markdown | sphinx
  diagrams: mermaid            # mermaid | plantuml | none
  require_diagram_update: true
  levels: null                 # null: the template's eight | a list of your own
  pages:
    max_lines: 500             # the most lines one page may have | null: no limit
```

Point `paths.docs` at wherever your architecture documents live. The gate
needs a *read* of something under it before a design state can be left, and
an *update* to something under it when the change is structural;
`docs.diagrams_current` additionally wants a diagram touched when the
structure changed, and `diagrams: none` turns that off honestly.

`docs.levels` names the folders your architecture pages are sorted into. Null
means the template's eight, and a list replaces them whole:

```yaml
docs:
  levels:
    - {id: system, folder: system}
    - {id: component, folder: parts, title: Parts}
    - {id: safety, folder: safety, question: "What must never happen?", required: true}
```

Each entry has an `id` and a `folder`, one plain name. It may give a `title`, the
`question` its pages answer, the need `type` of its subject, its kind of
`drawing`, and whether the level is `required`. What it leaves out comes from the
template's level of the same id. An id or a folder given twice, a key that is
none of these, or an empty list is refused at load, by name.

`docs.pages.max_lines` is a whole number of at least 1, or null. At a landing
`docs.page_size` holds the pages to it, and `docs.page_level` holds new ones to
the levels, both from the moment every required level has a page.
[The documentation](documentation.md) says which page may be longer, and what cuts
one that is too long.

## Questions to you

```yaml
oracle:
  questions:
    where: both          # both | oracle | window_first
    window_minutes: 10   # with window_first: how long the window has it alone
    incomplete: refuse   # refuse | mark: a question that leaves out what you need
    keep_days: 30
```

Agents ask you with `invariant ask`, and you answer on your phone or in their window
([The oracle's app](oracle-app.md#a-question-of-an-agent)). With `both` the question
stands in the conversation's dialog and in Oracle at once; `oracle` opens no dialog as
long as an alert reaches one of your devices; `window_first` opens the dialog at once and sends the notice after `window_minutes`. With `refuse` a question
that is not complete goes back to its agent; with `mark` you see it, and what is
missing.

## Work items

```yaml
items:
  backend: markdown            # markdown | json | sphinx_needs | none
  path: docs/backlog           # a directory of files, or one file, by backend
  id_prefix: ""                # ADDITIONAL to the type's own: "" mints BUG_001
  id_strategy: numeric         # numeric → BUG_001 | slug → BUG_DRAIN_STALLS
  exempt: true                 # items are data; written outside any session
```

Lifecycle semantics live above the backend. A bug reaches `fixed` only
through `reproduced` whatever format stores it; `backend: none` keeps the
machine and the agents while an external tracker holds the records.

## Memory

```yaml
paths:
  memory: .claude/memory
  memory_index: MEMORY.md
memory:
  managed: true                # false: the library never writes here
  index_generated: true        # MEMORY.md is regenerated from the directory
```

With `managed: true` the `Stop` hook validates the store — schema, dead
`[[links]]`, index currency, candidate duplicates — and `invariant memory
write` is the way entries are added. A project that keeps its own memory
convention sets `managed: false` and nothing is touched.

## Privacy

```yaml
privacy:
  enabled: true
  patterns: [home_paths, emails, ip_addresses, tokens, clock_times, links]
  extra: ['ACME-[0-9]{6}']     # project-specific regexes
  allow:
    - "github.com/acme/widgets"        # a value, exempt wherever it appears
    - paths: ["design/vendor/"]        # a place: every finding under it
      reason: "vendored third-party assets (register entry 3)"
    - paths: ["Tests/"]                # a place, narrowed
      patterns: [links, clock_times]   # only these patterns
      values: ["example.com"]          # only matches containing one of these
      reason: "reserved-domain fixtures (register entry 4)"
  scope: [docs, memory, reports, commit_messages, "docs/"]
```

`scope` keywords resolve through `paths.*`; any other entry is a
project-relative prefix, which is how to widen the scan beyond what the paths
name (here, to all of `docs/` rather than only `docs/architecture`).

`allow` takes two kinds of entry. A plain string is a *value* that is
legitimately public — your own repository's URL — and is exempt wherever a
match contains it. A mapping is *path-scoped*: `paths` (required, a non-empty
list) are project-relative prefixes or globs, matched the way every other
declared glob is — the path itself or anything beneath it, so
`design/vendor/` does not reach `design/vendored/`. `patterns` and `values`
are optional narrowings, and every condition an entry gives must hold.
`reason` is required, so the manifest says why a place is exempt — cite the
entry in your exceptions register. A scoped entry reaches only text that has
a path: a commit message or a handoff note is reached by plain values alone.
An unknown key, an unknown pattern name, an empty list, a `reason` left out,
or a path that is absolute, climbs out of the project or names the whole of
it refuses the manifest at load rather than loading and matching nothing.

The in-text marker `invariant: allow-privacy` is for a *place* inside a
file, and reaches only the block it precedes.

Two patterns exist but are opt-in. `device_ids`: hex device ids collide with
git hashes, which documents cite constantly. `durations`: a countdown or an
elapsed time (`mm:ss` past the 23 that `clock_times` stops at, or `h:mm:ss`),
for a tree whose mock durations should be found; no duration word excuses
one. `clock_times` is excused by a duration, version or ratio word written
immediately before the time (`took`, `timeout=`, `version`, `of`), not by one
elsewhere on the line.

<!-- invariant: allow-privacy -->

Neither time pattern flags the portrait aspect ratio
`9:16` when it is exactly the whole of a quoted literal, so a time written
unpadded, alone in quotes or backticks, at that one minute also passes. Neither
flags the end-of-day bound `24:00`, with or without seconds, so a mock duration
of exactly that value is not found. `emails` does not flag a scaled image name
such as `name@2x.png`, where the whole domain is a scale factor and an image
extension. Neither does the `user@host:path` form of `links` when the same name
has a line number or other word after the colon. When the text scanned is the manifest itself, a match
exactly equal to a value in any scoped `allow` entry is not a finding, whichever
pattern it trips. That goes by equality, so the same value elsewhere in the
manifest is excused too, a declared prefix excuses nothing longer, and two URIs
in a flow list with no space between them stay a finding. A new address-shaped
value still needs the inline marker on the edit that first adds it.

`links` does not flag a URI a parser only compares as
a string: an XML namespace (`xmlns="…"`, `xmlns:xlink="…"`), the URIs of an
`xsi:schemaLocation`, or a DOCTYPE's system identifier; the same host in an
`href` is still a link.

`privacy.clean` is held out of `standdown` by design, and `loose` keeps it at
`block`. It is the one gate whose failure cannot be undone after the fact.

## Agents

```yaml
agents:
  library: [feature-architect, compliance-reviewer, guideline-judge, backlog-curator, bug-reproducer]
  local: [api-reviewer]        # yours; checked for loadability, never for drift
  roles:
    design: [feature-architect]
    review: [compliance-reviewer, api-reviewer]
    judge: [guideline-judge]   # empty by default; set, the judge records the verdicts
```

## A complete example

A Python service that wants worktrees inside the repo, a hard coverage floor,
and a tracker elsewhere:

```yaml
version: 1

project:
  name: widgets-api
  ecosystems: [python]

commands:
  test: uv run pytest
  test_one: uv run pytest {selector}
  lint: uv run ruff check .
  coverage: uv run pytest --cov --cov-report=term-missing

methodology:
  gates:
    coverage_min: 90

enforcement:
  profile: standard
  rules:
    coverage.meets_floor: block
    agents.design_agent_ran: block
    agents.review_agent_ran: block

session:
  worktree_dir: .claude/worktrees

items:
  backend: none

privacy:
  allow: ["github.com/acme/widgets-api"]
  scope: [docs, memory, reports, commit_messages, "docs/"]
```
