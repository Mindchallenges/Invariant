# Installation

`invariant` is one command-line program, installed once per machine. Each
project then adopts it with `invariant init`, which by default keeps the
project's configuration in a store outside the repository and writes nothing
into it; `invariant init --home repo` commits it into the project's
`.claude/` directory instead, to share it.

## Requirements

- Python 3.10 or newer
- git — sessions are linked worktrees
- Claude Code, the one agent host that ships;
  the CLI works on its own, but the hooks and agents are what make a session
  governed rather than merely recorded

## Install the CLI

The package is not on PyPI yet; install it from the repository with any
tool that handles a git URL. `uv` and `pipx` both put the binary in
`~/.local/bin`, which is one of the places the hook shims look.

**uv**

```bash
uv tool install git+https://github.com/Mindchallenges/invariant
```

**pipx**

```bash
pipx install git+https://github.com/Mindchallenges/invariant
```

**From a clone** — the clone becomes the installed tool, so edits in it are
live in every project:

```bash
git clone https://github.com/Mindchallenges/invariant
uv tool install --editable ./invariant
```

Check it:

```bash
invariant --help
command -v invariant        # should print a path; ~/.local/bin/invariant is typical
```

If `command -v` prints nothing, `~/.local/bin` is not on PATH in this shell.
The shims will still find the binary there, but you will want it for yourself:
`uv tool update-shell` or `pipx ensurepath` adds the line.

## Adopt it in a project

```bash
cd <project>
invariant init [--ecosystem python|node|swift|dart|flutter|sphinx|generic] [--profile standard|strict|loose]
               [--home store|repo] [--store <path>] [--host-install]
invariant doctor
```

What `init` writes, in the store home (the default) and in the repository
home (`--home repo`, whose files you then commit), is in the
[Quickstart](quickstart.md#1-adopt-it-into-a-project). If you installed the
hooks (`--host-install`, or `invariant hooks install` and `invariant agents
install` later), start a **new** Claude Code session in that project: hooks
are read at session start.

Run `init` once per repository, not per worktree. A store project is found
from every linked worktree through its link; an in-repo configuration lives
at the repository root and every linked worktree checks it out.

### How the hooks find the CLI

Each shim under `.claude/hooks/` tries, in order:

1. `invariant` on PATH
2. `~/.local/bin/invariant`
3. `<project>/.claude/invariant/bin/invariant` — a project-local install, for
   a machine where nothing can go on PATH

and, finding none, prints an empty verdict and exits zero. A shim never carries
an absolute path with a username in it, because it is committed. The resolved
binary is the same for every project on the machine, so upgrading the CLI
upgrades every project at once.

## Upgrade

```bash
uv tool upgrade invariant          # pipx: pipx upgrade invariant
```

Nothing in a project needs rewriting after an upgrade — the shims are three
lines that `exec` the CLI. `invariant doctor` reports when the installed
*agents* are from an older release, and `invariant agents install` refreshes
them while skipping, by name, any you have edited. See
[Uninstall and upgrade](uninstall.md).

## Several projects, one machine

Runtime state is per repository, in its git common directory
(`.git/invariant/state/`) — a place every linked worktree resolves to the same
way and git never commits — so sessions in different repositories do not see
each other, and sessions in one repository all see the same registry.
`invariant session list` lists the sessions of the repository you are
standing in. The one thing shared across repositories is the binary.

A project whose records must stay out of its repository, such as a
documentation repository that must keep its content its own, can keep them
in a store (ADR-014): a separate git repository, under `~/.invariant/stores/`
by default, linked from the home side. From inside the repository:

```bash
invariant store init            # create a store for this repository, and link it
invariant store link <path>     # or link one that already lists this repository
invariant store status          # which store, and which records live there
```

The repository gains no tracked file: the link is in `~/.invariant/config.yaml`
and the repository's identity in its local git config. The store's own
`invariant.yaml` holds the project's configuration; review and commit it in
the store. The runtime state stays in the repository's git common directory,
as above. Projects that run nothing new keep today's layout. Wiring the host
from outside the repository is ADR-014 increment 3, so until then a store
project has no hooks of its own.

A project that keeps everything else in its repository may keep only its
queue in a store (ADR-035). From the main checkout, at its top level:

```bash
invariant store migrate --to store --records queue [--store <path>] [--dry-run]
```

The command creates the store (at the default path unless `--store` names
one) and starts a parked session whose commit sets `records.queue: store`
and deletes the repository's queue file and plan page; when that session is
reviewed and merged, the merge carries the queue's history and its latest
writes into the store. From then on each queue write, and the plan page
rendered beside it, is committed in the store, so the main checkout no
longer carries the queue's writes and `invariant sweep run` is not refused
by them. The queue then lives on the machine that has the store; another
clone links one with `invariant store link <path>`, and until it does every
queue command says the queue is not on that machine. Moving the queue back
into the repository is not built.

## The Session Oracle

The oracle is the exception to "sessions in different repositories do not see
each other": a machine-wide, read-only view of every session in every
invariant project, which tells you when one is waiting on you and recommends
the next command for each. A project joins it by itself on `init` or its first
session start. `invariant oracle list` works with the plain install. The live
dashboard needs the `[oracle]` extra, which adds Textual:

```bash
pip install 'invariant[oracle]'
# installed as a uv tool: add Textual to that tool's environment
uv tool install --with textual git+https://github.com/Mindchallenges/invariant
```

Then, on macOS, start the background watcher, which also posts a notification
when a session needs you, and open the dashboard:

```bash
invariant oracle install      # a LaunchAgent that keeps `oracle watch` running
invariant oracle tui          # the dashboard; every action asks you to confirm it
invariant oracle status       # is the agent loaded, and is its snapshot fresh
```

Without the watcher the dashboard still works. It scans in-process and shows
a "watcher not running" banner. It never answers a permission prompt for
you. See [the oracle's architecture page](../architecture/oracle.rst).

**Starting a session.** The oracle can open a new Claude window on the Mac,
with Remote Control on, in any registered project:

```bash
invariant oracle start-session <project> --prompt "look at the flaky test" --dry-run
invariant oracle start-session <project>    # opens it; --name sets the label
```

In the dashboard, `n` opens the same start as a confirm: pick the project
(the highlighted row's is chosen for you), add a first message or a label if
you like, and check the name, the exact command, the Claude windows already
open there and the main checkout's uncommitted changes before you press
Start. The phone page's "New session…" sheet is the same start. Claude runs
in its default permission mode, and the oracle answers none of its prompts.
The window closes by itself when Claude exits (or shows itself finished, if
your Terminal profile keeps finished windows). If Claude fails to start, the
window waits for Return so you can read why first.

**After upgrading, run `invariant oracle install --web` again** if you serve
the page, from a shell where `claude` resolves (`command -v claude` prints a
path). The page's agent runs with the `PATH` its plist sets, and the install
adds the folder `claude` is in only when it can find it; a plist written
before the upgrade does not carry it, and a start from the phone then fails
with "no claude on PATH to start".

### The dashboard on your phone, over Tailscale

The oracle can serve its dashboard from the Mac to your phone, with the same
confirm-first actions as the TUI. The full setup, from installing Tailscale
to troubleshooting, is [The oracle on your phone](oracle-web.md). In short:

It listens only on the Mac's Tailscale address, so only devices on your
tailnet can reach it. Each device must be paired once:

```bash
invariant oracle install --web        # serve it always: a LaunchAgent that waits for Tailscale
invariant oracle web                  # or serve it by hand; Ctrl-C stops it
invariant oracle web pair --name phone  # a one-time code and link, valid 5 minutes
invariant oracle web devices          # the paired devices
invariant oracle web revoke <id>      # forget one device
invariant oracle uninstall --web      # stop serving it
```

By hand, `oracle web` refuses to start when Tailscale is not up. The agent
waits for it instead, and binds as soon as Tailscale connects.

Open the link `pair` prints on the phone and press "Pair this device". The
phone keeps a cookie from then on, and every other device gets only a "not
paired" page. The page refreshes itself every few seconds and turns its
"Live · updated N s ago" line red, "Stale", if the rows stop moving. It leads
with what needs you; the guide's [The oracle on your phone](oracle-web.md),
"Using the page", walks through it.

A card with something to run has a button named for its step, such as
"Re-run tests…". Pressing it opens a sheet from the bottom that says what
will happen, shows the command (with Copy) and, behind a toggle, the exact
folder and variables. Nothing runs until you press the button named for the
deed, such as "Run tests". The result appears in the same sheet when the
command ends, and your recent actions are listed under "Recent" in each
session's detail. A step that resumes a session opens a Terminal window on the Mac,
whether or not anyone is at it, running `claude --remote-control <name>`;
pick that session up from Claude Code's Remote Control on the phone. The page
refuses what the TUI refuses, and it never answers a permission prompt.
Every action is logged to `~/.invariant/web/actions.log`.

<!-- invariant: allow-privacy -->
**macOS may ask for Local Network permission.** The first time the Python that
runs invariant listens on the tailnet address, macOS may ask whether it may "find
devices on your local network". Allow it, or the phone cannot connect. You
can grant or revoke it later in System Settings > Privacy & Security > Local
Network, under the Python interpreter (or terminal app) that serves the page.
`--allow-loopback` serves on 127.0.0.1 instead when no Tailscale address is
found, for a test on the Mac itself; loopback needs no permission. The
decisions behind the listener and the pairing are in ADR-008.

**Closing a leftover window asks for Automation permission.** The page's
Leftovers screen can close a Claude Code window that outlived its session:
Claude is asked to exit (one SIGTERM, never a kill), then the Terminal tab is
closed if only a shell is left in it. The first close makes macOS ask whether
the app that runs the oracle may control Terminal. Allow it on the Mac; if
nobody answers, Claude still exits and the tab stays open for you to close by
hand. You can change it later in System Settings > Privacy & Security >
Automation. The same step is `invariant oracle close-host` on the command
line; the decision is ADR-009 D15, and the checks it makes before signalling
are in [the oracle's architecture page](../architecture/oracle.rst).

## Working on invariant itself

```bash
git clone https://github.com/Mindchallenges/invariant && cd invariant
uv sync --group dev
uv run pytest
invariant docs venv && invariant docs build   # the docs project, strictly
```

With `uv tool install --editable .` the clone *is* the installed tool, so a
change is live in every project as soon as it is on the branch the clone has
checked out — which is also the thing to remember when it is not: a fix on a
session branch is live nowhere until it is merged. The repository dogfoods
what it ships; its own manifest is `.claude/invariant.yaml` and reads as a
worked example of the [configuration](configuration.md).
