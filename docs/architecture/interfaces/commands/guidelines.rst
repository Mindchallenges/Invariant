invariant guidelines
====================

The project's coding guidelines live in one YAML ruleset (ADR-012 D3). Render
and baseline write the generated-file class from Conventions, and nothing
else; a verdict writes only the pipeline's evidence, under the state root;
``show`` and ``verdicts show`` write nothing.

::

   invariant guidelines amend <rule> --file <new words> (--by <who> | --to <signer>)
                              --reason <why> [--json]
       Accepted (ADR-045 D4), not built. Put new words of a rule, its
       statement or where it applies, to the user's ruling, confirmed or
       signed as `guidelines add` is.

   invariant guidelines render [--dry-run] [--insert <block>]... [--overwrite-local]
       Write the human checklist from the ruleset, in docs.format: markdown
       gives a .md file, sphinx a .rst file. The target is guidelines.checklist,
       or with that key null, checklist.<md|rst> beside the ruleset. The
       ruleset is read from the tree in hand (the session's worktree when there
       is one), and the checklist is written into that same tree.

       Built (ADR-014 D9, increment 4c-2; DEC_ADR_014_I4C2). Under
       records.guidelines: store the ruleset and the checklist are the store's:
       read from and written into the store's main checkout (the policy tree),
       while the instruction files stay the repository's (the change tree). A
       write into a store's policy takes the path's docs-lock unit on access,
       as a host Read or Edit does, for the session the call resolves to, and
       records the span; a unit that cannot be granted refuses the whole
       render (exit 2, nothing written), naming the unit, its holder and
       `invariant docs lock`. A guessed session is granted nothing and must
       already hold the unit; with no session, the write goes only into units
       nobody holds or queues for. --dry-run takes no unit.

       The first line is a managed marker holding the digest of everything
       after it: `<!-- invariant-managed: <digest> -->` in markdown,
       `.. invariant-managed: <digest>` in rst. That marker is how a hand edit
       is seen without rendering again.

       The rendered text is privacy-scanned BEFORE anything is written, and any
       finding refuses the whole render. The finding is named by line, pattern
       and redacted match. --dry-run renders and scans in full and reports what
       it would write, and writes nothing.

       The status names what was there: new; current (still rewritten, as
       assets install rewrites a matching file); stale (rendered from an older
       ruleset); or edited (its body no longer matches its marker). Hand edits
       are replaced and named, because the ruleset is the source: the fix for
       drift is to move the change into the ruleset, then render. The file is
       never exempt from isolation, so the replaced text is still in the
       branch's diff.

       Refused (exit 1, nothing written, each naming its fix):
         - a ruleset that does not load or validate (every problem named);
         - a guidelines.checklist that names nothing inside the project, names
           the ruleset itself, or has a suffix that disagrees with docs.format;
         - a docs.format with no checklist renderer;
         - a target that session.exempt_paths or a declared store exempts from
           isolation (ruling 13);
         - an existing file at the target with no managed marker, because
           render did not write it and the text is the project's;
         - a privacy finding in the rendered text.

       Drift is reported without rendering by `guidelines.generated_current`
       (ADR-012 D3), at the landing and as a `doctor` row. It asks the same plan
       this command writes from (`core.rules.plan_render`), so it calls an
       output current exactly when --dry-run does: a checklist that is new
       (missing), stale or edited, and a block that is stale or edited, are its
       findings, each named by file with `invariant guidelines render` as the
       fix, and `--overwrite-local` for an edited block. An absent block is not
       a finding. Anything this command refuses fails the rule as well. The
       rule warns in every profile and never renders. When the ruleset has
       `always` rules and no instruction file carries the block, its detail
       says so, with the count, the files and
       `invariant guidelines render --insert guidelines/index`, and the rule
       does not fail on that alone (A5 increment 4).

       Built (ADR-018 D12, increment 4). Where the docs are a sphinx-needs
       project in the tree (`docs.format: sphinx` and a source directory), the
       render writes a third file, `<srcdir>/rules.rst`: one need per rule of
       the `rule` role's first type (`rule`, `RULE_` by default), id the prefix
       and the rule id upper-cased with every non-alphanumeric character as `_`
       (`RULE_LAYERS_ONLY_THE_CLI_IMPORTS_THE_ORACLE`), its content the
       checklist's text of the rule, with the managed marker
       `guidelines.generated_current` checks as it checks the checklist (new,
       stale, edited, and refused where a file without the marker is there).
       Two rule ids that would collide are refused at ruleset load, naming
       both. Need ids (`NEED_ID`, the starter's `needs_id_regex`) in a rule's
       `links` and `amended[].adr` render as its `decided_by`; a path link
       stays text. Under the mandate (`docs.needs.state: enforced`, which only
       `docs.format: sphinx` loads with) the checklist is rST, and a null
       `guidelines.checklist` puts it at `<srcdir>/checklist.rst`, beside
       `rules.rst`, where the starter's toctree names both. The text output
       adds a line for `rules.rst`, and `--json` a `rules` field, `{"path",
       "status", "written"}`, null with no rules page.

       Built (ADR-032 D5, increment 1a). Where the ruleset names a
       `catalogue` and the docs are a sphinx-needs project in the tree, the
       render writes a fourth file, `<srcdir>/patterns.rst`: the catalogue
       by family, one label per pattern id (so a verdict cites
       `patterns.rst#<id>`), with the managed marker
       `guidelines.generated_current` checks as it checks the rules page. The
       text output adds a line for it, and `--json` a `patterns` field of the
       `rules` field's shape, null with no catalogue or no docs project. A
       rule derived from the layer map is rendered on both pages with a
       "derived from the layer map" line.

       With no ruleset configured it reports "nothing to render" and exits 0
       (ADR-012 D3, "No ruleset, no change"). --json carries status, written,
       dry_run, path, the ruleset digest, and blocks: one entry per instruction
       file with its path, block, status and written.

       The same render rewrites the managed block in each instruction file:
       guidelines.instruction_files, or with that key null the host adapter's
       default (CLAUDE.md for claude_code; none for a host kind with no
       adapter), which the CLI supplies on the rule context, so the drift rule
       reads the same files. An empty list names no file: render writes the
       checklist and no block (BUG_161). A host default exempt from session
       isolation is refused, and the fix names instruction_files: [].
       There is one block, guidelines/index (ADR-012 DN-C): a header
       naming the ruleset, then one line per rule, the `always` rules first with
       their statements, then every other rule's id and title. It is capped at
       guidelines.injection.max_lines lines, and past the cap its last line is
       "N more: `invariant guidelines show`". Between the header and the rule
       lines, set off by an empty line on each side, sits the oversight
       paragraph (ADR-040 D2, DEC_ADR_040_D2): the engine's own text, held in
       one place (`core/guidelines.OVERSIGHT`), saying how agents are
       overseen here, the user's standing ruling on verdicts and the engine's
       checks, and that a ruling only the user gives is asked for, never
       given, by an agent. The cap never counts or cuts it. It is on by
       default; guidelines.injection.oversight: false renders the block as
       before. The block sits between two marker
       lines, and the begin marker holds the digest of the body:

         <!-- invariant:begin guidelines/index digest=<12 hex> -->
         ...
         <!-- invariant:end guidelines/index -->

       Only the text between the markers is render's. Each block's status:
         absent   no block there, and none inserted. Render never inserts one
                  unasked (`init` asks it, ADR-040 D3): --insert
                  guidelines/index appends it after the
                  project's text (creating the file if it is missing), and the
                  operator moves it where they want it. After that it is found
                  by name wherever it sits.
         new      inserted by this render.
         current  the body matches its digest and what render produces now
                  (still rewritten).
         stale    the body matches its digest but came from an older ruleset;
                  rewritten.
         edited   the body no longer matches its digest: a hand edit. Skipped
                  and named, unless --overwrite-local takes the rendered text
                  back. The same three-way rule as an installed asset ("A
                  managed file the operator has edited", above).
       A block of another name is left alone.

       Refused as well, with nothing written to any file, the checklist
       included:
         - a malformed pair (a begin with no end, an end with no begin, a nested
           or crossed pair, two blocks of one name, a line that opens like a
           marker and is not one), named by file and line;
         - an --insert naming a block render does not know;
         - an instruction file outside the project, not a .md file, exempt from
           isolation, or the same file as the ruleset or the checklist;
         - a privacy finding in a block that is about to be written, named by
           file, block and line within the block. Like the checklist's, the scan
           always runs, whatever privacy.enabled and privacy.scope say.

Show and baseline the rules
---------------------------

::

   invariant guidelines show [--phase <role> [--files <path>...]... [--touched]]
       Print the full checklist text from the ruleset in the tree in hand, in
       markdown whatever docs.format says, without its marker line. Writes
       nothing. This is where a capped block points. A ruleset that does not
       load is refused (exit 1); with none configured it says so and exits 0.
       --json carries the ruleset digest and the text.

       --phase prints only the rules a state with that role sees (ADR-012 D7,
       A5 increment 1), selected by core.guidelines.select: design sees design
       and always rules, review sees review, landing and always rules, landing
       and abandon see none. A state carrying none of these roles (tdd's red,
       green and refactor, chore's doing) is a build state and sees what design
       sees, so --phase design is what such a state is shown. Each rule is
       printed as the checklist prints it, under one header line naming the
       ruleset, the phases and the file scope.

       --files narrows the selection to the rules these files bring into play:
       under a rule's applies_to and not set aside by a path exception. A path
       is read against the working directory; one naming nothing inside the
       project is refused (exit 1). --touched adds the declared plus changed
       files of the session resolved from the working directory (its working
       tree, its branch's commits and its declared set; a declared file not yet
       created counts), and in a store project the store files changed since
       the session started, committed or not, spelled store-relative as the
       store's configuration spells them (DEC_ADR_014_B142). With both, the
       scope is the union. An empty scope is
       no file filter: every rule of the phases.

       --json carries phase, phases, the selected rule ids in declared order
       (rules), the ruleset digest, the files and the text. Refused, exit 1,
       writing nothing: an unknown phase, naming the four; --touched with no
       session; and --files or --touched without --phase.

       The shipped agents call it (ADR-012, "As built: A6 increment 5"):
       feature-architect asks --phase design --touched before it plans, and
       compliance-reviewer asks --phase review --touched first in its review.
       Both take the no-ruleset line, "no guidelines ruleset configured;
       nothing to show", as the signal to fall back to the checklist under
       paths.docs, so its wording is pinned by a test.

   invariant guidelines baseline (--record [--rule <id>]... | --prune) [--dry-run]
       Write the ratchet baseline guidelines.baseline names (ADR-012 D6, A3
       increment 5), into the tree in hand: under records.guidelines: store,
       the store's main checkout, with the entries still naming the
       repository's files and the write admitted by the docs lock as render's
       is (ADR-014 increment 4c-2). One entry per line,

         rule-id  path  fingerprint  count

       sorted by path, rule and fingerprint under one header comment, with no
       managed marker. The path is everything between the rule id and the last
       two fields, so a path with spaces still parses.

       --record scans every file the index tracks under each pattern and
       imports boundary rule's applies_to (a fitness boundary rule is never
       baselined: its test keeps its own ratchet, ADR-032 D3), with the evaluator
       guidelines.mechanical_clean uses, and records each (rule, path,
       fingerprint) it finds with how many times. A staged new file counts; an
       untracked one does not. With --rule (repeatable) it replaces only those
       rules' entries and keeps every other rule's, so the existing file must
       then read in full; an entry whose rule is gone from the ruleset, or is
       no longer pattern or boundary, is dropped and named. Without --rule the
       file is replaced whatever it held. It creates a configured file that
       does not exist yet. Admission of the entries it adds is
       guidelines.baseline_only_shrinks' question (A3 increment 6), not this
       command's.

       --prune recomputes the files the change touched and only ever shrinks.
       An entry whose file the change renamed (git's detection from the merge
       base, DN-7) moves to the new path first, merging with one already
       recorded there. Then it lowers a count to what the file still holds, and
       drops an entry whose
       count reaches zero, whose file was deleted, whose rule is gone or no
       longer pattern or boundary, or whose rule no longer applies to its file.
       It never adds an entry and never raises a count. Each lowered, dropped
       or moved entry is named with its reason.

       Refused (exit 1, nothing written, each naming its fix):
         - guidelines.baseline null (DN-1: --record refuses until it names a
           path), or a path naming nothing inside the project;
         - a target that is the ruleset, the checklist, an instruction file or
           a registry the ruleset names, or that isolation exempts (ruling 13);
         - --rule naming no guideline, or a rule that is not pattern or
           boundary (a cochange finding has no fingerprint, DN-4) or is a
           fitness boundary; --rule with --prune;
         - a scan with an unanswerable file: a record of part of the tree is no
           record, and a prune cannot say what such a file still holds;
         - --prune with no file, a file that does not parse, or a changed set
           that cannot be established; --prune when an entry's file is gone,
           a base is recorded, and git cannot say which files the change
           renamed; --record --rule with a file that does not parse;
         - a privacy finding in the text, scanned whatever privacy.enabled and
           privacy.scope say, as render's is.

       --dry-run plans, scans and reports, and writes nothing. With no ruleset
       configured it reports "nothing to record" (or prune) and exits 0. --json
       carries mode, status (new, current or changed), written, dry_run, path,
       the ruleset digest, entries (how many the file holds after), and
       changes: each {rule, path, fingerprint, before, after, reason,
       moved_to}, after 0 for a dropped entry, moved_to the new path for a
       moved one and null otherwise.

       The gates read the file in full or not at all: a line with fewer than
       four fields, a bad fingerprint, a count that is not a positive integer,
       a duplicate, a path outside the project, a rule the ruleset lacks, and a
       rule that is not pattern or boundary each fail guidelines.mechanical_clean
       rather than yield a smaller record.

.. comp:: The guidelines commands
   :id: COMP_CMD_GUIDELINES
   :part_of: COMP_CLI_MAIN

   The command group for rendering, showing and judging the guidelines ruleset
   (ADR-012); each command's contract is in this section.

Pages of a section each
-----------------------

A page ``guidelines render`` would write with more than ``docs.pages.max_lines`` lines (500; null
for no limit) becomes an index at its own address and a page per section in a folder of its name:
``rules/<section>.rst``, ``checklist/<section>.rst``, ``patterns/<family>.rst``. A section still too
long goes on in ``<section>-2.rst``, never cut inside a rule. The index counts what each section
holds; the patterns index lists every id. A part no rule or pattern is on any more is removed, or
kept and named where it was edited by hand; a file without the managed marker is never touched. The
text output counts the parts under their page, and ``--json`` has a ``parts`` list of ``{"path", "of",
"status"}``, status one of new, current, stale, edited, removed, kept. ``guidelines.generated_current``
reads every part (:need:`DEC_ADR_047_D8`).
