``domains/guidelines``
======================

.. comp:: ``domains/guidelines``
   :id: COMP_DOMAINS_GUIDELINES
   :part_of: SUB_USE_CASES

   the effects of the project's guidelines ruleset (ADR-012
   D12). Not an FSM. Today it renders the human checklist and the managed
   ``guidelines/index`` block in each instruction file (``guidelines render``),
   inserts that block alone for ``init`` (``insert_index``, writing only the
   blocks the same plan decided with the block inserted,
   :need:`DEC_ADR_040_D3`),
   and shows the checklist text without writing it (``guidelines show``). It
   writes what ``core/rules``' render plan (``plan_render``) decided, from the
   ruleset in the policy tree and into that tree: the tree in hand, or the
   store's main checkout under ``records.guidelines: store`` (ADR-014 D9,
   increment 4c-2), the instruction files staying the repository's. Before
   the first write it hands every path to the ``admit`` callable the CLI
   gives it, the session domain's ``docs_write``, so a write into a store's
   policy is made under the docs lock or not at all; it imports no other
   domain for it. The plan refuses, before any
   write: a target outside the project, the ruleset itself, a suffix that
   disagrees with ``docs.format``, a path exempt from isolation, an existing file
   without its marker, and rendered text with a privacy finding. It names
   whether the file it rewrote was current, stale, or hand-edited. In an
   instruction file it writes only between a block's markers: never a block
   nobody asked to insert, never over a hand edit without ``--overwrite-local``,
   and nothing at all past a malformed pair. It also records and prunes the
   ratchet baseline (``guidelines baseline``), writing what ``core/rules``'
   ``plan_baseline`` decided: never without ``guidelines.baseline``, never to
   another guidelines file or an exempt path, never text with a privacy
   finding, and never from a scan nothing could answer. It writes only the
   generated-file class (cli.md). And it performs the verdict submission
   (``guidelines verdict``, ``guidelines verdicts submit``, A4 increment 1): it
   asks ``plan_verdicts``, refuses the whole submission on any problem, and
   records what the plan accepted into the pipeline's evidence through
   ``PipelineDomain.record_verdicts``, writing nothing into the tree. Each
   accepted submission carries one random token (``new_submission_token``, A4
   increment 8) on every record, returned for the command to print. It shows
   how the verdicts stand (``guidelines verdicts show``, A4 increment 4) by
   returning ``read_standings``, the gate's own read, and writes nothing. And it
   shows the rules one phase selects (``guidelines show --phase``, A5 increment
   1): it resolves the file scope, named files read against the working
   directory and, with ``--touched``, ``core/rules``' ``touched_paths``, then asks
   ``core/guidelines``' ``select`` and ``render_selected``. It writes nothing, and
   refuses an unknown phase, ``--touched`` with no session and a named file
   outside the project (``SelectionRefused``). And it merges the default
   set into the configured ruleset (``merge_defaults``, ADR-032 increment
   1b, :need:`DEC_ADR_032_I1B`), the seed of increment 2's adopt writer: it
   is handed the defaults' text and the catalogue's (``domains/docs``'
   ``default_ruleset``, read by its caller, so it imports no other domain),
   asks ``core/guidelines``' ``merge_defaults`` (with ``layers`` and, since
   :need:`DEC_ADR_033_I7`, a ``plugins`` fill passed through; no command
   passes a fill), validates the result
   against the rule registry, admits the ruleset and the catalogue, then
   writes the ruleset and copies the catalogue beside it where none is
   there. It never rewrites a rule or a catalogue the project has, and
   refuses (``DefaultsRefused``) with nothing written where no ruleset is
   configured or the file is missing, or where the merge or its validation
   fails. ADR-032 increment 2 (:need:`DEC_ADR_032_I2`) adds the user's
   writes: ``plan_except``, ``plan_loosen`` and ``plan_retire`` plan a ruled
   exception, a ruled lowering (to ``warn``, or ``off`` to pause the rule)
   and a rule moved into ``retired`` (ADR-032 ruling 13) through
   ``core/guidelines``' edits, validated against the
   registry (``RulingEdit``, ``EditRefused``), and ``write_edit`` writes one
   only while the file is still the one planned, admitted first; the CLI
   confirms each at a terminal. A rule derived from the plugins map is
   refused by all three, naming the block and the baseline
   (:need:`DEC_ADR_033_I2`). ``plan_essential`` and ``plan_approve``
   (:need:`DEC_ADR_033_I5`) plan the user's two rulings on a plug-in map
   entry, ``essential`` and an external plug-in's ``approved``, through
   ``core/guidelines.set_plugin_ruling``, validated and written as the
   other rulings are. ``plan_adopt`` is ``guidelines adopt``'s
   plan (``Adoption``): with no ruleset, ``fresh_defaults``, the default
   set's files as a project with no ruleset gets them, which the docs
   starter writes too; with one, ``merge_defaults``' merge and each
   default's standing, ``--update`` applied through ``replace_default``.
   ADR-033 increment 1 (:need:`DEC_ADR_033_I1`): the merge and the fresh set
   carry the plugins block, and ``Adoption.plugins`` says it was added and
   its map names no plug-in yet.
   ``write_adoption`` writes the ruleset and the catalogue; the settings,
   the baseline and the render that follow are the CLI's sequence over
   this domain's ``baseline`` and ``render``.
   ADR-037 increment 1 (:need:`DEC_ADR_037_D4`): each ruling planner takes
   ``signed``, the signed record's id, and writes it as the ruled entry's
   fourth key; the CLI plans once without it (what is shown and signed) and
   again with it once the signature has verified. ADR-043 increment 1
   (:need:`DEC_ADR_043_I1`): ``plan_add`` plans ``guidelines add``, the
   user's ruling that adds rules of the project's own, from the text of a
   file the CLI read, through ``core/guidelines.add_rules``, refusing an id
   the parsed ruleset holds (a derived or paused rule included) and
   validating the result, as the other rulings are.
   ADR-045 increment 19 (:need:`DEC_ADR_045_I19B`): ``plan_tighten`` plans ``guidelines tighten``, a rule or the layer map
   that holds again or harder, refused by ``core/guidelines.raising_refusal``; ``plan_amend`` takes a rule's whole list of ``places`` and the user's
   ``own_words``. A ``RulingEdit`` has a ``warning``, what can go wrong, which the terminal, the request and the app show alike (only a removal has one), and
   ``digest``, over the text before, the act and the entry with its ruling, by which ``--if-plan`` knows a plan again.

``GDOM`` is ``domains/guidelines``, the effects the ruleset has on the tree
(IDEA_031 A2 increment 3, ADR-012 D12). It is not an FSM, like ``stats`` and
``sweep``. It has two effects, ``guidelines render`` and the ratchet baseline
(below). Render writes the human checklist in ``docs.format``, whose first line is a managed marker holding the digest of the
rest (``<!-- invariant-managed: … -->`` or ``.. invariant-managed: …``). What the
text is belongs to ``core/guidelines``, which stays pure. What render would
write is the **render plan**, ``core.rules.plan_render``, and the domain writes
what the plan decided (``GDOM -- plan_render --> RULES``). The plan sits in
``core/rules`` rather than in the domain because a rule asks it too:
``guidelines.generated_current`` compares every generated output with the same
plan (A2 increment 5), so the drift gate and ``render --dry-run`` cannot
disagree about "current", and ``core/`` may not import a domain. The plan
reuses three answers rather than keeping copies of them: ``load_ruleset``
(through ``ruleset_or_refuse``), so render refuses exactly what the gate fails;
the policy tree (``guidelines_tree``, ``policy_relpath``), so the checklist
lands in the tree its ruleset was read from; and ``is_exempt_path``, so a
generated file can never sit where isolation would let it land unreviewed,
whether ``session.exempt_paths`` or a declared store would exempt it (ruling
13). It privacy-scans the rendered text before anything is written, through
the existing ``RULES --> PRIVACY``, and a finding refuses the render whole.
In a sphinx-needs docs project (``docs.format: sphinx`` and a source directory
in the tree) the plan has a third output (ADR-018 D12, increment 4):
``<srcdir>/rules.rst``, the rules as needs of the ``rule`` role's type
(``render_rule_needs``), with the managed marker, checked, scanned and named
current, stale or edited exactly as the checklist is, and read by
``guidelines.generated_current`` with it. Where the ruleset names a
catalogue, a fourth output sits beside it (ADR-032 D5, increment 1a):
``<srcdir>/patterns.rst``, the catalogue rendered by ``render_patterns``
(``PATTERNS_PAGE``), one section per family and one label per pattern id, with
the managed marker, checked, scanned and named exactly as the rules page is.
Under the mandate a null
``guidelines.checklist`` is ``<srcdir>/checklist.rst``, beside it, where the
starter's toctree names both. ``CGUIDE --> CNEEDS`` is the need id a rule is
rendered as (``id_stem``) and whether a link is a need id (``is_need_id``).
``GDOM --> CGUIDE`` is what is left in the domain: ``render_checklist`` and
``split_managed`` for ``guidelines show``, and ``select`` and ``render_selected`` for
``guidelines show --phase`` (A5 increment 1), whose ``--touched`` scope is
``core/rules``' ``touched_paths``, the session's declared plus changed files
through ``_changed_set``, and in a store project the store paths changed since
the session started (``_store_since_start``, :need:`DEC_ADR_014_B142`). The CLI's write scope names this
class, generated files the manifest declares (cli.md, Conventions).

The second effect is the ratchet baseline (A3 increment 5, ADR-012 D6):
``guidelines baseline --record`` and ``--prune`` write the file
``guidelines.baseline`` names, and nothing else, from a plan ``core/rules``
decides (``plan_baseline``, the same shape as ``plan_render``, ``GDOM -- plan_baseline --> RULES``). ``--record`` scans every file the index tracks
under each pattern and boundary rule with the evaluator the gate uses, so a
record holds exactly what the gate then finds; ``--prune`` recomputes the
files the change touched and only ever lowers or drops, moving an entry
whose file the change renamed to its new path first (DN-7). The plan refuses
before any write: no ``guidelines.baseline`` (DN-1), a target outside the
project, exempt from isolation or another guidelines file, a rule that cannot
be baselined, a scan with an unanswerable file, and a privacy finding in the
text. The file carries no managed marker, and the engine never writes it at
the landing: the gates only read it.

The same render keeps one managed block, ``guidelines/index``, in each
instruction file (A2 increment 4, ADR-012 D3 and DN-C): the rule index plus
the ``always`` rules, capped by ``guidelines.injection.max_lines``, between a
begin marker holding the body's digest and an end marker. After the header
the body carries the engine's oversight paragraph (:need:`DEC_ADR_040_D2`),
held once in ``core/guidelines.OVERSIGHT``, never counted or cut by the cap,
and left out under ``guidelines.injection.oversight: false``; ``init``
inserts the block wherever a ruleset is configured (:need:`DEC_ADR_040_D3`,
``GuidelinesDomain.insert_index``). ``core/guidelines``
renders the body and reads the pairs back (``render_index_block``,
``find_blocks``, ``block_state``, ``replace_block``, ``append_block``), refusing a
malformed pair by line. The render plan decides the rest: a block is
inserted only on ``--insert``, a hand-edited one is skipped unless
``--overwrite-local`` (the ``classify_installed`` three-way rule), and every
output is decided and privacy-scanned before the first write, so a refusal
writes nothing. Which file a host reads as standing instructions is the
host's answer, so ``hosts/claude_code`` names it (``INSTRUCTION_FILES``,
CLAUDE.md). Nothing below the CLI imports a host, so the CLI supplies it as
``RuleContext.host_instruction_files``, the default of
``guidelines.instruction_files``, everywhere the plan can be asked: on every
rule context it builds (so ``guidelines render``, ``invariant check`` and
``doctor``), to ``PipelineDomain``, whose landing gates hand it on, and to the
oracle's gate cache (``CLI -. injects INSTRUCTION_FILES into the rule context, PIPELINE and OGATES from .-> CC``). ``guidelines show`` prints the checklist
text without writing it, and the capped block's last line points there.

``guidelines.generated_current`` is the drift gate (ADR-012 D3, "Drift is a
rule"; A2 increment 5). It asks the render plan what render would do now and
reports a checklist that is missing, stale or edited by hand, and a block that
is stale or edited by hand, each by file, with ``invariant guidelines render``
as the fix and ``--overwrite-local`` for an edited block. A block nobody
inserted is no finding. A refusal of the plan fails it too, since render could
not fix that drift. It only reports; nothing renders at the landing.
``core/machines`` injects it beside ``ruleset_valid`` at the landing entry when a
ruleset is configured, it warns in every profile (ruling 7), and ``doctor``
prints it as the ``guidelines generated`` row, which warns on drift and never
fails the diagnosis. ADR-012 D12 draws where the family sits.

The same plan answers whether the block's standing layer is missing (A5
increment 4, the A5 ruling D12). The plan carries the ids of the ruleset's
``always`` rules. When there are some and no instruction file holds a
``guidelines/index`` block, ``generated_current`` adds a note to its detail
naming the count, the files it looked in and ``invariant guidelines render --insert guidelines/index``, and does not fail on it: the turn index still
lists the always rules on every turn. ``doctor`` prints the same text as a
``guidelines always layer`` row that warns (``core.rules.always_layer_summary``).
A block that is present counts whatever its state, since a stale or edited
one is the gate's own finding. With no always rules, with a block present,
or with a plan that is refused, there is no row and no note. The files are
the plan's, so ``guidelines.instruction_files`` or the host adapter's default
on the rule context; with neither, the fix names that key. The core never
names a host's file.

The ruleset is pinned on the pipeline at ``start`` (A2 increment 6), as the
methodology is. ``PIPELINE --> RULES`` carries one more name, ``ruleset_pin``,
which reads the ruleset through ``load_ruleset`` from the tree in hand and
answers its path and digest, or why it could not be loaded; the record keeps
that answer, and the pipeline starts either way (ruling DN-D). A pipeline that
pinned one keeps the ``guidelines.*`` landing gates whatever the manifest says
later (``load_pipeline_machine``'s ``guidelines`` flag). The gate that compares
the pinned digest with the current one is ``guidelines.verdicts_complete``, for
verdicts (A4 increment 3, below). The pin governs every rule it holds: with the
tree moved off it, a verdict on a rule the change edited is refused and read as
stale, a rule the pin holds unchanged is judged against the pin, and a rule the
pin lacks against the tree (:need:`DEC_ADR_012_B115`). ``_verdict_facts`` reads
the pinned rules through ``_pinned_rules``: the pin's path at the base
``_base_trees`` names, through ``_base_rules`` with the pinned digest, so only
the pinned bytes count. See the state model, "Domain: pipeline".

**Render writes what the plan decided** (:need:`DEC_ADR_047_D8`): every page and part. It then
removes each part an earlier render left that nobody edited, and the folder once it is empty; one
edited by hand is kept and named. Every path, a removed one included, is asked of the docs lock
first. It decides no text and no address.

**New words and wider places** (:need:`DEC_ADR_045_I1`): ``plan_amend`` plans what ``guidelines amend``
writes from one file, and says whether it asks the user: a rule's new words do, places added to where a
rule looks do not.

**Why a ruling is refused** (:need:`DEC_ADR_044_I1`): ``plan_except``, ``plan_loosen`` and
``plan_retire`` ask ``core/guidelines`` whether the rule takes one at all, and print that refusal. What
only the arguments decide, a path outside the project or a pass that is there already, they still
refuse themselves.
