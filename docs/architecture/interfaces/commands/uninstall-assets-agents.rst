Uninstall, assets and agents
============================

::

   invariant uninstall [--remove-assets] [--remove-manifest] [--dry-run]
       Remove the hook shims, unwire the entries this library added to the host
       settings file, and SAY WHAT IS LEFT BEHIND.

       Built (ADR-014 D11, increment 3): a `local` install is taken back out
       by its receipt, `<state root>/host/claude_code/installed.json`, which
       lists each settings entry it added verbatim, each `.git/info/exclude`
       line it added, each file with its hash, and the directories it
       created. Uninstall removes exactly those, agents included, and nothing
       else; when what remains of `settings.local.json` or the exclude file is
       what it held before the first install, its earlier bytes are written
       back, and a file the install created is removed once nothing else is
       in it. A file whose hash no longer matches, an agent the user edited,
       is left in place and named, and keeps its exclude line; so does a
       `settings.local.json` invariant created that still holds the user's
       own keys. `--dry-run` names the receipt's settings entries, exclude
       lines and files; `--json` carries them as `local`. The committed
       settings file is rewritten only when it held an entry of ours.

       The inverse of `init`, and it exists for the reason `init` does not need
       one stated: adoption was one command and withdrawal was hand surgery —
       delete each shim, then hand-edit the JSON `_wire_settings` merged its
       entries into, and know which entries were the library's. Miss one and the
       shim still fires; it then finds no `invariant` on PATH and exits silently
       BY DESIGN, so the leftover is invisible until it is not. The right to stop
       using a tool is part of authority over one's own project (IDEA_004).

       Two properties matter more than the command existing:

       * **It removes only what it wrote.** `_wire_settings` recognises its own
         entries by the shim path; removal is the same test, in one function, so
         an install that recognises its entries and a removal that does not is
         impossible to write. Everything else in the settings file is left exactly
         as found, and an emptied event list is deleted rather than left as `[]`.
         Malformed JSON is REFUSED rather than overwritten — the same care
         `_wire_settings` takes, and more so: there a bad parse costs the operator
         their wiring, here it would cost them the whole file as the last thing
         the tool ever did to their project.

       * **It never deletes the operator's data.** Sessions, work items, memories,
         architecture docs and the manifest survive by default, so uninstalling is
         not a decision about the backlog. An asset the operator has EDITED
         survives even `--remove-assets`, by the same rule `assets install`
         follows. `--dry-run` enumerates before anything moves, which is not a
         nicety here: what a removal takes away cannot be got back by running it
         again.

       An agent whose render the install refuses (an overlay that does not
       apply, a shipped source that does not parse) does not refuse the
       removal (ADR-012, A6 increment 4). Its copy is judged against the
       render without the overlay, which gives the same answer, because the
       classifier reads the copy's own witness: an untouched copy is removed
       and an edited one kept. A source that does not parse leaves nothing to
       judge against, so its copy is kept and listed under `kept`. An
       agents.library name the library does not ship still refuses it.

       A COMPLETE removal stops reading as broken. `doctor`'s shim check used to
       offer `hooks install` for any absence, pushing back toward the state the
       operator was leaving; where every shim is gone it now says "not installed"
       and passes, naming `invariant hooks install` as the way back, since
       not installing is the user's choice (ADR-020 D9). A HALF removal is
       still reported as broken, because it is.

Assets and agents
-----------------

::

   invariant assets list [--kind agent|command|skill]
       Every host asset: kind, whether the host can load it, and whether this
       library or the project owns it.

       The asset commands (assets list, assets install, agents list, agents
       show, agents install) ask the manifest's host.kind for the host adapter, since the
       files are that host's format in that host's locations. A kind with no
       adapter in this release is refused by name, exit 2, before anything is
       read or written; claude_code is the only one (ADR-012, the A6 ruling 12).

   invariant assets install [--kind ...] [--overwrite-local] [--dry-run]
       Reinstall library-shipped assets and nothing else. Not a flag on `init`:
       `init --force` rewrites the manifest, so routing a repair through it would
       trade a broken asset for a discarded enforcement configuration.

       An asset you have EDITED is skipped and named, whichever release
       installed it. See "A managed file the operator has edited" below.
       --overwrite-local asks for the shipped version back; --dry-run enumerates
       every target, its divergence, and whether the run would write it.

       It reads the install plan, ClaudeCodeHost.plan_assets, which is the
       one plan: `doctor`'s currency rows, `agents install`, `init` and
       `uninstall --remove-assets` read it too, so no two of them can classify
       one target differently.

       Each rewritten stale copy says which input moved: `agent:<name> — the
       overlay changed` (or the library, both, or the renderer; see "A managed
       file the operator has edited" below), and --dry-run appends the same to
       the target's line. --json carries it as `changed`. A skipped agent adds
       the hint to move the edit into an overlay, or a model line into agents.tiers
       and host.tier_map.

   invariant agents list
       Every library agent: installed or not, whether the host can load it,
       which pipeline role it answers for, and its capability tier (ADR-012 D9):
       `tier deep (source) -> <value>`, `tier light (agents.tiers), not mapped`, or
       `no tier`. --json carries them as `tier`, `tier_from` and `mapped`. The
       library is the manifest's agents.library (ADR-012, the A6 ruling 11).

   invariant agents show <name> [--sections]
       One library agent as the host would install it, without the marker an
       install adds. Writes nothing. The text is the host adapter's render of
       the agent's host-neutral source (ADR-012 D8, A6 increment 2) with the
       project's overlay applied (agents.overlays, A6 increment 3): for Claude
       Code, the capabilities as a `tools:` line, the section anchors dropped,
       a `model` line only where host.tier_map maps the agent's tier (ADR-012
       D9, A7 increment 2), and, for an agent with a tier, an `effort` line from
       host.tier_effort, else the host adapter's level for that tier (ADR-039
       D4); a level the host does not know is refused, naming its levels. Printed byte for byte, so it can be redirected and
       diffed against an installed copy. --sections lists the section anchors
       instead, in order, those an overlay inserts included: the ids an overlay
       can target. A name the library does not ship is refused naming the ones
       it does, exit 2, and the host is the manifest's host.kind, as for the
       other agent commands. An overlay that does not apply is refused as the
       install refuses it.

       A body names the invariant commands it runs as literal text, so the
       render never reads the ruleset (A6 increment 5). Every command a shipped
       body names, in a code span or on a line of its own, parses with this
       CLI's parser (tests/test_agent_bodies.py): a renamed flag or subcommand
       fails a test instead of leaving an instruction nobody can run. The
       review agent runs, in order, `guidelines show --phase review --touched`,
       `check guidelines.mechanical_clean`, `guidelines verdicts show`, and one
       `guidelines verdict` per owed rule, and pastes the standings into its
       report.

   invariant agents install [--overwrite-local] [--dry-run]
       Reinstall the library agents and nothing else. Deliberately not a flag on
       `init`: `init --force` rewrites the manifest, so routing an agent repair
       through it would trade a broken agent file for a discarded enforcement
       configuration. Same edit protection as `assets install`, and it matters
       more here: this is the command `doctor` actually points people at. It is
       that command's plan and writer narrowed to agents, and its loadable row
       is `doctor`'s row, naming `agents install` as the repair; it once kept a
       classifier loop, a writer and a check of its own.

       It installs what agents.library lists, and never touches an agent in
       agents.local. Under `records.agents: local` each agent it writes is
       listed in `.git/info/exclude` and recorded with its hash in the
       install receipt (ADR-014 D11), which is how `uninstall` later tells a
       copy it wrote from one the user has edited. Each agent is rendered with its overlay, if
       agents.overlays names one (ADR-012 D8, A6 increment 3; manifest.md,
       "Agents: the library, the project's own, and overlays"). Each rewritten
       stale copy is named with the input that moved, `updated <name> — the
       overlay changed`, and --dry-run says the same. A copy whose tier hint moved
       is rewritten too, `updated <name> — the tier hint changed`. An edited copy
       is skipped and named, with the fix to move the edit into an overlay, or a
       model line into agents.tiers and host.tier_map.

       A bad overlay is refused before anything is written, exit 1, by this
       command and by `assets install`, naming each problem with its fix: an
       unknown key or operation; an anchor the agent does not carry, with the
       nearest real one; an inserted id that is already a section; an overlay
       path outside the project, exempt from session isolation (an overlay is
       policy, ADR-012 D10) or naming no file; and a privacy finding the
       overlay brings into the merged text. So is an agents.library name the
       library does not ship. `doctor` reports the refusal on its `library
       agents current` row rather than failing to run, and so does
       `agents.rendered_current`.

       --dry-run --json carries `plan`, one entry per agent with its
       `identity`, `state`, `write` and `changed` (the input that moved), as
       `assets install --dry-run` does, beside `would_install` and
       `would_skip`. That plan is what `agents.rendered_current` reads.
