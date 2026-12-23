ADR-018: Increments (continued) to As built: increment 6 (2026-11-10)
=====================================================================

.. mermaid::

   graph TD
       CLI["cli: init starter, docs venv / build / decision new / migrate, session decisions, item migrate"] --> DOCS["domains/docs: starter, build and its record, traceability, migration"]
       CLI --> WORKITEM["domains/workitem: item migrate, the decision-id check on an item write"]
       CLI --> GDOM["domains/guidelines: render writes rules.rst"]
       DOCS --> NEEDS["core/needs: needs.json reader, roles, link rules (NEW)"]
       DOCS --> FMT["core/docformat: + rst reader"]
       DOCS --> SPHINX["adapters/sphinx (ADR-015 D1, NEW)"]
       DOCS --> VENV[("docs/.venv: pinned sphinx toolchain")]
       WORKITEM --> ITEMS["core/items: SphinxNeedsBackend + history (BUG_073)"]
       WORKITEM --> NEEDS
       GDOM -- "the pure rules.rst renderer" --> GUIDE["core/guidelines"]
       RULES["core/rules: docs.builds_strict, docs.needs_traceable, docs.design_home, docs.decisions_recorded, items.decisions_linked (NEW); read recorded builds, run nothing"] --> NEEDS
       RULES --> MANIFEST["core/manifest: docs.needs, state, block floor"]
       MACHINES["core/machines: DOCS_FIRST_GATES + the new landing gates"] -. names, never imports .-> RULES
       SESSION["domains/session: decisions on the session record"] --> RULES

As built: increment 1 (2026-11-09)
----------------------------------

The decision text above is left as accepted. Increment 1 built the history
block with the marker spelled ``.. invariant-history:``, with **one** colon,
where this record and BUG_073 write ``.. invariant-history::``. In
reStructuredText ``name::`` is directive syntax, and an unknown directive is
an error, so the strict build fails with ``Unknown directive type``. The
one-colon form is a comment: it renders nothing, passes the strict build and
needs no ``conf.py`` change, which are exactly option B's requirements. This
was checked on Heap's pinned environment (Sphinx 9.1.0, docutils 0.22.4,
sphinx-needs 8.1.1). The architecture docs use the built spelling
(manifest.md, "The ``sphinx_needs`` round trip").

As built: increment 2 (2026-11-09)
----------------------------------

ADR-015 D1's ``sphinx`` adapter and ``core/docformat``'s rST reader, as the
architecture docs describe them (manifest.md, "Adapters"; overview.md,
``adapters/`` and the ``docformat`` row; cli.md, ``init``, ``doctor`` and the ``docs``
group). Where the build departs from the accepted text, or settles what it
left open:

- **D3's default rule stops below the repository root.** Read literally, "the
  nearest directory at or above ``paths.docs`` that holds a ``conf.py``" reaches
  a root ``conf.py``, which is ADR-015 D1's first detection home and a
  documentation repository's own content, so detection would skip exactly
  the tree it exists to find. The starter puts the docs project at ``docs/``
  and ruling 18 keeps it apart from the content, so the root is never the
  docs project. Until ``docs.needs.srcdir`` is a key (increment 3) the rule is
  read against the default ``paths.docs``. A documentation repository keeping
  its content at ``docs/`` is therefore detected only by ``init --ecosystem sphinx``; D13's store default means its docs project is not there.
- **``{outdir}`` is the per-run result bundle**, ``{result_bundle}/html``,
  ``/linkcheck`` and ``/needs``, not a ``vars`` entry. It lies under the state
  root as D1 requires, is cleared before each run, and is never shared by
  two sessions. ``{srcdir}`` is the ``vars`` entry ``init`` fills in.
- **The needs builder step is written by ``init``.** Adapter defaults are
  static, so whether ``conf.py`` configures ``sphinx_needs`` is read once, at
  ``init``, which writes the two-step ``commands.test`` and ``commands.test_one``.
  ``conf.py`` is read through ``ast``, never run; extensions built at run time
  are said in the report and the linkcheck test is written alone.
- **The narrowing settings are a note, not a hazard.** Any recorded hazard
  fails ``test.all_pass``, so the settings D1 says are annotated, not blocked,
  are noted on the run by a new base hook, ``annotate(result, root)``, which
  ``domains/pipeline`` and ``domains/sweep`` ask after ``read_run``. The list adds
  ``nitpick_ignore_regex`` and ``suppress_warnings`` to D1's three: both narrow
  what ``-W -n`` refuses in the same way.
- **The base adapter gains** ``coverage_applicable`` and ``coverage_reason``
  (D1's names), ``claims(relative, root)`` for the files that N/A covers, and
  ``init_settings(root)``. With ``conf.py`` at the root, ``claims`` covers only
  ``conf.py``, the documents, ``_static`` and ``_templates``, so a stacked
  ecosystem's code keeps its floor.
- **``owns_selector`` claims a document by suffix** (``.rst``, or a MyST ``.md``):
  it is asked without a root, so "a path under the source directory" cannot
  be read there.
- **A failed link is retried once** through ``-D linkcheck_retries=2`` on the
  linkcheck step.
- **The rST reader does not read ``:ref:`` as a link.** It names a label, not a
  file, and ADR-016 D1's links check is of file targets only. A ``:doc:`` or
  ``toctree`` target names a document without its suffix and resolves to the
  ``.rst`` file.
- **``doctor``'s ``coverage: not applicable (sphinx)`` row is built.** ADR-015
  D2's command rows per lane are not: they are that record's increment 2,
  with its lane.

The proofs: a toy Sphinx tree built by Heap's pinned environment (Sphinx
9.1.0, sphinx-needs 8.1.1), a broken ``:doc:`` reference failing the recorded
test by document, line and type and its fix passing, with
``coverage.meets_floor`` N/A naming the adapter; a toy Python project with a
starter-shaped ``docs/conf.py`` detected as ``python``; and ``docs assess`` over an
rST tree printing the same gaps twice.

As built: increment 3 (2026-11-09)
----------------------------------

D1's ``docs.diagrams`` list, D2, D3's ``docs.needs.srcdir`` and items placement,
D4, D5, D6 and D10's state, as the architecture docs describe them
(manifest.md, "Full schema"; cli.md, ``doctor`` and the ``docs`` group;
state_model.md, the docs gates; overview.md, ``core/needs``). Where the build
settles what the text left open:

- **The record is keyed by the tree's digest**, at
  ``<state>/docs/builds/<digest>.json``, and the build's ``needs.json`` is kept
  beside it as ``<digest>.needs.json``. The HTML still goes to
  ``<state>/docs/build/html``, as D5 says, which the next build rewrites, so the
  record cannot point into it. Two builds never share that directory: a
  build holds a lock on the state root and a second one refuses after a
  second's wait, naming the command to run again.
- **The digest** is of every file under the source directory, path and
  bytes, leaving out hidden directories (the ``.venv``) and ``_build``. The
  environment enters it through ``requirements.txt``, which is in the tree.
- **The environment's hash** is ``.venv/invariant-requirements.sha256``, the
  SHA-256 of ``requirements.txt``, written only after ``uv pip sync``
  succeeded. ``uv venv`` runs only when ``.venv/bin/python`` is absent. A
  ``docs build`` refuses a stale environment as it refuses a missing one,
  naming ``invariant docs venv``, and records nothing.
- **A green digest is not built again; a red one is.** ``docs build --force``
  rebuilds a green one. Exit 0 when green, 1 when not.
- **The level by state** is set at load: every profile says ``warn``, and an
  enforced project's load raises both rules to ``block``, with the provenance
  ``profile:<name> (docs.needs.state: enforced)``, so ``config show`` and ``rules list`` say what holds. A level may still lower them until increment 5's
  floor.
- **"Touches ``docs.needs``"** compares the block in the repository's manifest
  with the base's, as parsed YAML. A base that cannot be read counts as a
  change, the side an unanswerable question falls on. The user and store
  levels are not compared; ADR-014 D9's store leg is where a store's change
  is seen.
- **N/A versus failure.** A migrating project with no docs project is N/A;
  an enforced one is refused at load (no ``conf.py`` at or above ``paths.docs``
  and no ``srcdir``) and fails the gate if it reaches one. A docs project in a
  store answers "not established", the failure D5 recommends.
- **Reading ``needs.json``.** The current version is ``current_version``'s entry,
  or the last one. A need's link options are the fields ``needs_schema`` marks
  ``field_type: links`` (both majors write it, run on Heap's 8.1.1 and dang's
  9.2.0 output), or, without a schema, the keys with a ``_back`` twin.
  ``parent_needs`` is one of them, so a decision nested inside an element links
  to it. An external need (``is_external``) is another project's and is held to
  nothing. A decision with no status fails D6 item 4, as one outside the list
  does. A verdict names twenty failures at most, then the count.
- **The item roles take exactly their own directive** (``idea``, ``bug``), the
  *recommended* rule of D2, refused at load like the prefix.
- **``docs.diagrams``** keeps its value as written; ``Manifest.diagram_formats()``
  reads it as a list, ``none`` and null as no format, so no manifest and no
  ``config show`` output changes. A name with no known marker is not refused:
  ``docs.diagrams_current`` then finds no diagram, as before.
- **The adapter's detection keeps its default rule.** An adapter is handed
  the root alone (manifest.md, "Adapters"), so a configured ``paths.docs`` or
  ``docs.needs.srcdir`` does not reach detection; ``core/needs.srcdir_of`` is
  where the key is read, with the adapter's rule as its default.
- **``doctor``'s ``docs venv`` row** passes while a project migrates on a docs
  format other than ``sphinx``, saying the environment is not required until
  the migration, so invariant's own ``doctor`` is not red twice for one debt.
  The ``docs mandate`` row carries that debt.
- **For increment 4's starter:** sphinx-needs 8.1.1 warns ``needs.deprecated``
  on ``needs_extra_links`` ("use ``needs_links``"), which fails a strict build,
  so the starter's ``conf.py`` declares its links with ``needs_links`` (run).

The proofs: on a toy docs project, enforced, in Heap's pinned environment
(Sphinx 9.1.0, sphinx-needs 8.1.1, behind ``INVARIANT_TEST_SPHINX_BUILD``), a
dangling link (``[needs.link_outgoing]``), an unregistered option and a
docutils error each block ``docs.builds_strict`` named by file and line, and
the fix passes both gates; a decision with no element link blocks
``docs.needs_traceable`` by name. With a stand-in ``sphinx-build``: a landing
with no docs change N/A; an unmapped directive named; no record for the
digest blocking, naming ``invariant docs build``; a green digest not built
again; a role with no needs passing; the same project migrating on ``sphinx``
warning on each; on ``markdown``, N/A. Heap's ``needs.json`` (run, 1,291 needs,
behind ``INVARIANT_TEST_NEEDS_JSON``) classified with its seven element types
mapped to ``element`` and nothing unmapped. This repository, migrating on
``docs.format: markdown``: both gates N/A.

As built: increment 4 (2026-11-09)
----------------------------------

D11 and D12, as the architecture docs describe them (cli.md, ``init``, ``docs assess``, ``docs adopt`` and ``guidelines render``; overview.md, ``domains/docs``,
``core/guidelines``, ``core/docformat``, ``core/needs``; manifest.md,
``guidelines.checklist``). Where the build settles what the text left open:

- **The pins.** ``requirements.txt`` pins sphinx-needs 9.2.0, Sphinx 9.1.1,
  sphinxcontrib-mermaid 2.1.1 and every package they pull, resolved for
  Python 3.12 (run with ``uv pip compile``). sphinx-needs 9.2 is the release
  dang's strict build is green on (run, above), and its keys are
  ``needs_fields`` and ``needs_links``, which 8.1.1 already warns the old keys
  over (increment 3). Sphinx 9.1 is the newest release on Python 3.12; 9.2
  needs 3.13. The suite builds the starter strictly in exactly this set,
  created by ``init`` itself on Python 3.14, and the same set was run by hand
  on 3.12: both green, no warning.
- **The source directory is the directory above ``paths.docs``**, so the
  default is D3's ``docs/`` around ``docs/architecture``, and a path offered at
  ``init`` (``design/arch``) gets ``design/``. The starter is not written, and
  the project stays migrating with a note saying why, where that directory
  would be the root, already holds a ``conf.py`` (a Sphinx project of the
  project's own, D13's), or holds any file the starter writes. Nothing is
  ever written over.
- **``docs.needs.srcdir`` is written**, though the default rule would find
  it: ``--dry-run`` resolves the manifest it would write before ``conf.py``
  exists, and an enforced manifest with no docs project is refused at load.
- **In a store** the starter goes under the store root, where
  ``records.docs`` resolves (ADR-016 ruling G), and its keys go to this
  repository's block with ``records.backlog: store`` (D3). D5's store leg
  answers it "not established" until increment 8, as D5 recommends.
- **The two generated pages are written by the starter from no ruleset**,
  with the managed marker, so the toctree names pages that exist before any
  ruleset does and ``guidelines render`` takes them over. So that the toctree
  names the checklist where it will be rendered, a null
  ``guidelines.checklist`` is ``<srcdir>/checklist.rst`` under the mandate,
  beside ``rules.rst``, instead of beside the ruleset.
- **``rules.rst`` is rendered where ``docs.format`` is ``sphinx``** and the
  source directory lies in the tree (a store's is not this command's), so a
  migrating project on Markdown, such as this one, gains no page. The need
  type is the ``rule`` role's first type. A link is a need id when it matches
  the starter's ``needs_id_regex``, ``^[A-Z][A-Z0-9_]*_[A-Z0-9_]+$``
  (``core/needs.NEED_ID``); a path never does.
- **The item fields** are read by ``conf.py`` at build time from the items
  pages it names (``_ITEM_FILES``, the backlog page), less the options a need
  directive owns, as dang's ``_backlog_fields`` does.
- **The element needs** are the assessment's own areas, so a fresh starter
  has no ``areas`` gap; an id is the element prefix and the area's name as a
  need id, or its path where two names would collide. "Sphinx-needs
  present", for the assessment's element-need rule, is ``docs.format: sphinx``
  with a ``conf.py`` whose literal ``extensions`` list ``sphinx_needs``; one that
  cannot be read keeps the whole-text rule.
- **Adoption** refuses Markdown in place anywhere, and any source not in
  ``sphinx`` in an enforced project, by copy too; both after the location
  checks, so a source outside the roots is still told why first.
- **``init --force``** over an enforced manifest keeps the keys that make it
  enforced: rewriting the manifest never moves a project back to
  migrating, which D10 keeps to the reasoned route.
- **The environment** is created when either prompter may ask (the docs
  step's or the questionnaire's), and a failure, ``uv`` absent or a sync that
  failed, is reported with ``invariant docs venv`` named, never a failed
  ``init``.
- **Not built here:** the refusal of a level question over ``docs.format``,
  which D11 places with ADR-017 increment 3 (increment 8).

The proofs: ``init`` on a toy Python project and a toy Flutter tree writing
the starter, the manifest enforced on it, and the assessment finding no gap;
interactive ``init`` creating the environment with uv and ``docs build`` green
on both, then ``guidelines render`` with this repository's ruleset green too
(behind ``INVARIANT_TEST_SPHINX_BUILD``); ``--dry-run`` naming every file
written without a terminal, neither creating an environment, both naming
``invariant docs venv``; ``guidelines render`` writing ``rules.rst`` and
``generated_current`` catching a hand edit; a collision of two rule ids
refused at load. The existing init proofs (ADR-016's offers, ADR-017's
report) stand where the docs exist, and change only where the starter
replaced the Markdown one.

As built: increment 5 (2026-11-10)
----------------------------------

D7's ``docs decision new``, D8, D9, D10's switch and ruling 19's floor, as
the architecture docs describe them (cli.md, the ``docs`` group, ``session decisions`` and "Work items"; manifest.md, ``docs.needs.refused_paths`` and "An
override either takes effect or says it did not"; state_model.md, the docs
gates; overview.md, ``core/needs``, ``core/rules``, ``domains/docs``,
``domains/session`` and ``domains/workitem``). Where the build settles what the
text left open:

- **A record page** is ``<srcdir>/decisions/ADR-<nnn>-<slug>.rst``, the slug
  the title lower-cased with every run of other characters as ``-``. It holds
  the label ``adr-<nnn>``, the title ``ADR-<nnn> — <title>``, and one need, the
  record, of the ``decision`` role's first type, in the first of
  ``docs.needs.decision_statuses``, with a paragraph naming what to write next.
  The next number is one past the highest any ``.rst`` under ``decisions/``
  spends, by file name (``ADR-<n>``) or by a need id ``<prefix>ADR_<n>`` of any
  decision type, read with ``core/docformat``'s ``rst_directives``. A record is
  never deleted (a superseded one stays, linked, D7), so the pages are the
  whole record of spent numbers, as the two stores are for items. The page
  is appended to the last toctree of
  ``decisions/index.rst``, which gains one if it has none; a toctree with
  ``:glob:`` lists it already and is left alone, since an explicit entry
  beside a glob would be listed twice. With no ``decisions/index.rst`` the
  command is refused, naming it, because a page in no toctree fails the
  strict build. The record need is a decision like any other, so
  ``docs.needs_traceable`` holds it to ``require_links``; the command's output
  names the rules it owes.
- **``docs.design_home``** reads ``docs.needs.refused_paths`` (null: D8's three
  globs; a list replaces them whole, as ``types`` does) and refuses, beside
  them and whatever the list says, any ``.md`` or ``.markdown`` file under
  ``paths.docs`` or ``<srcdir>/decisions/``. The generated files invariant
  declares, the checklist and the instruction files, are never refused.
  Like the isolation rules, it screens the edit tools only (BUG_020's
  stated limit).
- **What "held" means for an item.** ``items.decisions_linked`` reads the
  recorded build of the tree as it stands, else the last build recorded
  under the state root that kept a ``needs.json`` (by its ``at``), because an
  item is written into a tree that has not been built yet. With no record it
  refuses, naming ``invariant docs build``. An id is a whole token carrying a
  prefix of a ``decision``, ``requirement``, ``ui`` or ``rule`` type and ending on a
  letter or a digit, so prose naming the pattern (``DEC_ADR_<nnn>``) is no id.
  It runs at three places: the hook, on what an edit tool writes into
  ``items.path`` or ``items.closed_path``; ``invariant item new``, ``transition``
  (its reason and ruling) and ``residue --add``, in ``domains/workitem``, before
  anything is saved, where ``item transition --force --reason`` passes it as
  the recorded route; and the landing, over the lines the session added to
  those stores (``core/git.changed_lines``).
- **``session decisions``** has ``add <DEC_id>``, ``add --draft "<one line>"``,
  ``resolve <n> <DEC_id>`` (the draft's text is kept beside the id), ``remove <n>`` and ``show``, numbered as a plan is. An id must be a need id with a
  decision type's prefix.
- **``docs.decisions_recorded``** reads the declared entries and the decision
  ids the plan's deliverables and the session's own commit messages
  (``<base>..HEAD``) cite. The items it changed are ``items.decisions_linked``'s,
  so no id is reported twice. Every id must be held by the green record of
  the tree as it stands. It is N/A with no session and with nothing declared
  or cited.
- **The switch is a sixth rule, ``docs.mandate_kept``.** It compares
  ``docs.needs.state`` in the repository's manifest at the session's base with
  the tree in hand; an absent key reads as ``migrating``. Any other change
  passes, checked, rather than skipping, so a migrating project's landing
  does not show a skipped block-level gate every time; with no base to
  compare it is N/A. It blocks in every profile, and its floor holds in every state, because the change it
  refuses leaves the project migrating, where the other rules' floor no
  longer applies (a level lowering it in the same change would otherwise
  pass it). A store's manifest is not compared: that is ADR-014 D9's store
  leg (increment 8).
- **The floor** (ruling 19) is checked at load, once ``docs.needs`` has: any
  level below ``block`` (``ask``, ``warn``, ``off``) on one of the five rules in an
  enforced project, or on ``docs.mandate_kept`` anywhere, is refused, naming
  ruling 1, the level that set it and the three recorded routes. The two
  environment escapes are not refusals: ``INVARIANT_PROFILE`` does not lower a
  floored rule, and ``INVARIANT_DISABLE`` naming one is ignored with a note on
  stderr, for the reason a mistyped token there is not a refusal (BUG_050):
  it is reached by somebody already blocked.
- **The starter's ruleset.** ``init`` writes ``docs/guidelines/ruleset.yaml``
  (ADR-012 D3's default) with a ``docs`` section and the two judgement rules,
  both ``warn`` and in the ``review`` phase: ``docs.items-carry-no-design`` applies
  to the items store, ``docs.decisions-are-declared`` to every path. It sets
  ``guidelines.ruleset``, and renders ``rules.rst`` and ``checklist.rst`` from it,
  so ``guidelines.generated_current`` is quiet on a fresh starter. A ruleset
  the project configures is never rewritten, and neither is a file already
  at that path, or a store's: ``init`` then prints the two rules to add by
  hand, unless the configured ruleset holds both already. ``init --force``
  over an enforced manifest keeps ``guidelines.ruleset`` with the keys it
  already kept (increment 4).
- **The design agent** is ``feature-architect``, the bugfix lane's design step
  too (``agents.roles.design``). Its design phase ends with ``session decisions add``, and its report gains the ``DECISIONS:`` block.
- **Migrating.** Every rule here warns, and a level may lower the five
  freely. invariant itself warns on a write to ``docs/adr/`` or to Markdown
  under ``docs/architecture/``, which is its debt until increment 7 (ruling 4).
  This record is written as Markdown under that warning, as its own
  "format" note says.

The proofs, on increment 3's enforced toy project with its stand-in
``sphinx-build``: ``docs decision new`` minting ``DEC_ADR_001``, numbering past a
page written by hand, listing each page and leaving a globbing toctree
alone; a write to ``docs/adr/ADR-002.md`` refused naming ``docs decision new``,
and a Markdown guide page and a report under ``paths.reports`` written freely;
an item edit, an ``item new``, a ``transition`` and a ``residue --add`` naming an
unknown ``DEC_`` refused, nothing saved; a session with a draft blocked at the
landing until it is a need the green build holds; ``enforcement.rules: {docs.builds_strict: warn}`` refused at load naming ruling 1; through the hook
of a project ``init`` made enforced, ``invariant override docs.design_home --reason`` passing one write and the next refused. The same toy project
migrating: each warns. Behind ``INVARIANT_TEST_SPHINX_BUILD``, a minted record
page building strictly in the starter's pinned environment.

As built: increment 6 (2026-11-10)
----------------------------------

D14's three commands, as the architecture docs describe them (cli.md, the
``docs`` group and "Work items"; manifest.md, "The ``sphinx_needs`` round trip"
and "The ids a store has spent, and the closed store"; overview.md,
``core/mdconvert``, ``core/items``, ``domains/docs`` and ``domains/workitem``). Where
the build settles what the text left open:

- **``item migrate --to <backend> [--path] [--closed-path] [--dry-run]``.**
  The target is any file-backed backend (``markdown``, ``json``,
  ``sphinx_needs``), and the source is the configured store and, when
  ``items.closed_path`` is set, its closed store too. ``--path`` defaults, for
  ``sphinx_needs``, to the docs project's items page (``<srcdir>/backlog.rst``,
  the starter's); every other target names it. With ``--closed-path``, an item
  in a terminal state of its own machine goes there (``fixed`` is not
  terminal); without it every item goes to ``--path``, as a project with no
  closed store keeps them now. A closed store no item goes to is not
  written, so the switch never names an empty file.
- **The read-back.** The whole move is made on a staged copy of the target
  stores and read back by a fresh backend before anything is written: type,
  title, status, every field, residue, history and body must read back
  exactly (``core/items.differences``). Nothing is normalised: a number where
  ``sphinx_needs`` writes text, or a line break in an option, is a difference
  that refuses the move, naming the item and the field. Items the target
  holds already are kept; an id the move would bring again is refused. The
  source store and the manifest are never written: the output names the
  settings the migration session switches last, and the session deletes the
  source, as D14 says.
- **The ``sphinx_needs`` residue is lossless.** It is one option, entries
  joined by ``;``, so an entry holding a ``;`` read back as two: eleven of this
  repository's items carry one. An entry's ``;`` is now written ``\;`` and its
  ``\`` as ``\\``; any other backslash reads as written, so every existing
  residue reads as before. Checked under the strict build (below).
- **Item bodies are kept as written** (D14 as it then read: "keeps its ...
  body"; ruling 20 has since amended it, "As built: ruling 20" below), so a
  Markdown body moves into an rST directive as Markdown. Run on a copy of
  this repository's backlog in the starter's pinned environment, the strict
  build fails on the bodies with 162 docutils diagnostics (123 warnings, 39
  errors: unclosed inline markup, unexpected indentation, Markdown fences).
  Converting bodies would contradict the read-back D14 asks for, so it is
  not done here. Increment 7 owes the choice (Open questions, below).
- **pandoc, pinned in the docs environment.** The pin is
  ``pypandoc_binary==1.17`` (pandoc 3.9), found at
  ``.venv/lib/python*/site-packages/pypandoc/files/pandoc``. It is not in the
  starter's ``requirements.txt``: a project that starts enforced never
  migrates, and the binary is large. A migration in an environment without
  it is refused, naming the line to add and ``invariant docs venv``; an
  environment out of sync is refused as ``docs build`` refuses it.
- **The converter works on pandoc's tree.** pandoc reads the Markdown (``gfm``
  by default; ``--from`` names another reader) into its JSON tree,
  ``core/mdconvert`` rewrites the tree, and pandoc writes the rST. The rewrite
  is pure and testable without pandoc. pandoc writes a raw block and the
  block after it on adjacent lines, which ends a directive "without a blank
  line" under ``-W``, so every raw block carries a closing marker line that is
  turned back into a blank line after pandoc writes.
- **Links.** A link to another record's Markdown file (``ADR-<n>…``) becomes
  ``:need:`` to its record need. A link to a page of the docs project, one in
  the same batch or one there already (as ``.rst``, or as a document the
  project reads), becomes ``:doc:``. An external URL stays. An anchor is
  dropped and said. Anything else is not converted: an in-page anchor (a
  Markdown heading's anchor has no Sphinx label), a file that is not a page,
  or a page outside the docs project or not converted yet. So architecture
  pages are converted before the records that link to them.
- **What is left unconverted.** Raw HTML, inline or block, and a link that
  cannot be converted. The smallest block holding it (a paragraph, a list
  item's paragraph, a table, a heading) becomes ``.. invariant-unconverted:: <reason>``, holding the block's Markdown as pandoc writes it back. A block
  that is one HTML comment becomes an rST comment, so a privacy exemption
  marker keeps covering its block (ADR-001 D24). A ``mermaid`` code block
  becomes ``.. mermaid::``, a ``plantuml`` or ``uml`` one ``.. uml::``. Section ids
  are dropped: pandoc writes them as labels, labels are global in a Sphinx
  project, and every record has a "Context".
- **A record page** is named as ``docs decision new`` names one,
  ``ADR-<nnn>-<slug of the title>.rst``, keeping the record's number, with the
  label ``adr-<nnn>`` and the record's heading. The record need holds the
  metadata list. Its status is the first word of ``Status:``, lower-cased, and
  must be one of ``docs.needs.decision_statuses``, or the record is refused.
  Its links: a metadata sentence saying "amends" or "supersedes" links every
  ADR it names, in its text or as a link's target. The first sentence under
  ``Supersedes:`` supersedes, and every sentence under ``Amends:`` amends.
  "Amended by" and "Superseded by" are the other record's links and are not
  written. Every heading ``D<k>`` followed by a dash, colon or full stop
  becomes the need ``<prefix>ADR_<nnn>_D<k>``, ``part_of`` the record, in its
  status, and replaces the heading; a deeper heading inside it becomes a
  rubric, because a section cannot open inside a directive. Under a heading
  starting "Ruling", each numbered item, and each bullet opening with a
  letter and a full stop (``A.``), is its own one-item list under the label
  ``adr-<nnn>-ruling-<k>``. A key used twice is labelled once. Prose citing a
  ruling is left as written. A record whose decisions are not ``D<k>``
  headings (ADR-001's are table rows) converts to its record need alone, and
  its decisions are a deliverable. The pages are listed in
  ``decisions/index.rst`` in number order. A number a page there already spends,
  or one two files of the batch carry, is refused, and every file is
  converted before anything is written.
- **A prose page** is written beside its source as ``.rst``, or under
  ``--into``. It must lie in the docs project and is never written over.
  It is listed in the toctree of the nearest ``index.rst`` at or above it;
  with none, a note says to list it. A page under ``paths.docs`` is reported
  as owing its element needs, which the converter never writes (D14).

Converting all nineteen of this repository's records as a smoke run gave
ADR-018 its record and D1 to D14 and ADR-001 its record alone, and left four
constructs: ``<format>`` in ADR-016 and ``<name>`` in ADR-008, which a Markdown
reader takes as HTML tags (GitHub renders them as nothing), and two links in
ADR-009 to ``oracle-panel.md``, which is not a page yet.

The proofs: a copy of this repository's backlog (163 items now, 161 when this
record was written) migrated to ``sphinx_needs`` with a closed store, and read
back field for field and history row for row; any-to-any moves, a read-back
that differs and an id clash each writing nothing; with a stand-in for
pandoc, the tree rewrite, the record page, the rulings and the links. Behind
``INVARIANT_TEST_SPHINX_BUILD`` (the starter's pins, sphinx-needs 9.2.0, with
``pypandoc_binary`` in the same environment), the following hold. A copy of
ADR-016 converted leaves exactly its ``<format>``. With that one construct
rewritten in the copy, it converts with D1 to D9 as needs ``part_of``
``DEC_ADR_016`` and builds strictly. A paragraph of raw HTML, migrated as
prose, fails the build on ``invariant-unconverted``, by file and line. And an
item whose residue holds a ``;`` builds strictly.
