What is refused at load
=======================

``Manifest.validate()`` runs on every load and refuses, with a named reason: an
unsupported ``version``, an unparseable enforcement level (``block``, ``ask``, ``warn``
or ``off``), an ``enforcement.rules`` KEY naming no registered rule, a non-list
``privacy.scope``, an unknown ``items.backend``, and — because several gates used
to skip, silently and non-blocking, exactly when this was mistyped (AUD-08) —
a ``methodology.pipeline`` that names no shipped or ``extra_machines`` machine.
The three glob lists under ``methodology.gates`` — ``coverage_exclude``,
``non_source`` and ``coverage_advisory_paths`` — must each be a list of strings:
every one of them is a relaxation, and a bare string given for one was iterated
character by character downstream, so ``"web/**"`` contributed a lone ``*`` that
matches every path in the project.
``methodology.gates.build_timeout`` must be null or a positive number of
seconds (ADR-041 D2): ``0``, a negative number, a boolean or a string is
refused, naming the key and the value, so a typo cannot load as a bound that
stops every build at once or as none at all.
A sweep cadence is checked too, because each way it can be wrong is a
setting that loads and quietly keeps demanding the full run it was meant to
retire (ADR-010 D3). ``schedule`` must be a mapping, ``cadence_days`` null or a
positive whole number, ``grace_days`` a whole number of 0 or more, ``gates`` a list
naming only ``coverage.meets_floor``, ``test.all_pass`` or ``build.passes`` (a near
miss is named), and ``held_paths`` a list of globs. A scheduled ``build.passes``
is refused when no declared target carries a ``build``, or when an ecosystem
whose build is armed has no target of its own carrying one: nothing would then
hold the build (ADR-041 D2). ``targets`` is refused as "The targets block"
describes. With a cadence, ``gates`` may not be empty; an
unscheduled ``coverage.meets_floor`` may not be at ``block`` or ``ask``, since its
only satisfying evidence would still be a whole-scheme run; and a scheduled
floor refuses a ``coverage_scope`` other than ``touched`` and a non-empty
``coverage_advisory_paths``. Without one, ``gates`` and ``held_paths`` must be empty,
since they would do nothing. Levels are read resolved — profile, overrides and
``INVARIANT_DISABLE`` — because that is what the gate would do. ``sweep.fresh`` is
refused at ``block`` or ``ask``, with or without a cadence: the user ruled that it
only ever warns, and the engine holds that ruling at load rather than in prose.
``guidelines`` must be a mapping whose keys this build reads (``ruleset``,
``baseline``, ``checklist``, ``instruction_files``, ``injection`` and ``verdicts``). ``ruleset``,
``baseline`` and ``checklist`` are each null or a non-empty path, and ``instruction_files`` is null or a
list of them, empty meaning none (BUG_161); a bare string is refused, as for every declared list.
``records`` is checked as "Records and their locations" above describes.
``injection`` is a mapping whose keys are ``max_lines``, an integer of at least
2 (the block's header and the line that counts what the cap left out),
``on_edit``, a boolean, and ``oversight``, a boolean (ADR-040 D2); any other
key is refused by name. Where
the checklist and the instruction files point is checked by ``guidelines render``, against the tree in hand, not at load. The ruleset's
own contents are not read at load: a manifest is read on every command, and a
ruleset that does not validate is ``guidelines.ruleset_valid``'s verdict, at
the landing and in ``doctor``, naming every problem. A configured path that
names nothing inside the project, or no file in the tree in hand, fails that
rule rather than reading as "no ruleset". The same holds one level down: a
registry file a ``cochange`` rule names (ADR-012's check-kind amendment) is
project content the ruleset points at, not a manifest key. It is read by the
same rule from the same tree, and a missing or invalid registry fails it.
Existence is checked at load; whether the file parses as a machine of the
right *kind* is still the loader's question, and a machine that exists but
cannot load as a pipeline now **fails** the gates that need it
(``pipeline.complete``, ``session.work_would_be_stranded``) rather than being
stepped past. The session machine is read the same way and answers the same
way: ``session.work_would_be_stranded``, ``session.deliverables_complete`` and
``session.branch_is_current`` each need its terminal set to know whether the
session is still in flight, and each FAILS when it cannot be loaded, because a
skip on a rule a project holds at ``block`` reads as a pass.

``agents`` must be a mapping whose keys this build reads (``library``, ``local``,
``roles``, ``overlays`` and ``tiers``).
``library`` and ``local`` are each a list of agent names, none named twice and
none in both; a bare string is refused. ``overlays`` is a mapping of agent name
to a non-empty path, and each name must be in ``library``: an overlay on a
``local`` agent is refused with the fix to edit that agent directly. Where an
overlay points, and what it says, is checked by the install that reads it,
against the tree in hand, not at load. ``tiers`` is a mapping of agent name to one
of ``light``, ``standard`` or ``deep``, and each name must be in ``library``: a ``local``
agent is refused with the fix to remove it, and any other name with the fix to
add it to ``library`` or remove its tier.

``host`` must be a mapping whose keys this build reads (``kind``, ``tier_map``,
``window_model``, ``forbidden_models``, ``window_effort``, ``tier_effort``
and ``launch``). Any
other key is refused by name, because it would load and do nothing, so a
downstream manifest with a stray host key now fails at load (the A7 ruling 14).
``tier_map`` is a mapping whose keys are tiers and whose values are each one line
of text: empty, not a string, or holding a line break, a trailing one included,
is refused. ``window_model`` is null or one such line, and ``forbidden_models``
null or a list of them (ADR-030 D2). ``window_effort`` is null or one such
line, and ``tier_effort`` null or a mapping shaped as ``tier_map`` is: tiers
to one line each (ADR-039 D1). ``launch`` is one such line, never null
(ADR-042 D3). What a value says is never checked. ``kind`` and ``launch``
are not judged at load: the commands that need an adapter or a launcher
refuse a name with none, by name.

**Built (:need:`ADR-021 <DEC_ADR_021>` D1, D2, increment 1).** ``steps`` is
null or a mapping, and each entry is refused, naming it, for: a name not
matching ``[a-z][a-z0-9_]*``; a declaration that is not a mapping; a key
other than ``at``, ``run``, ``level``, ``owed_exit``, ``timeout`` and
``summary``; no ``at`` or no ``run``; an ``at`` that is no point (increment
2 lifted the refusal of ``session.after_merge``); a
``pipeline.enter.<state>`` whose state no lane a pipeline may start in has
(``pipeline_ids``, not only ``methodology.pipeline``); a
``pipeline.enter.<state>`` whose state no lane has an edge into, which is
only ever a lane's initial state (a pipeline starts there and is never
advanced into it, so the step would never run), the refusal naming the
lanes that start in it; an empty ``run``, or
one with a ``{placeholder}`` neither ``vars`` nor ``discover`` fills; a
``level`` other than ``block``, ``warn`` or ``off``; an ``owed_exit`` that
is not a whole number from 1 to 255 (``0`` already means pass); a
``timeout`` that is not a positive number; and a ``summary`` that is not one
line. The steps are checked before ``enforcement.rules``, where a
``step.<name>`` key is known once its step is declared and refused like any
unknown id otherwise. ``INVARIANT_DISABLE`` may name a declared step.

**Built (:need:`ADR-021 <DEC_ADR_021>` D6, D8, increment 3).**
``enforcement.rulings`` is null or a mapping, and each entry is refused,
naming it, for: a value that is not a mapping; a key other than ``by``,
``date`` and ``reason``; one of the three missing or empty; a ``by`` that
is not one line; a ``reason`` that is not text; a ``date`` that is not a
date (a YAML date is read as its ISO text). A ruling whose key the
configuration does not loosen is refused as stale, naming it, and so is a
key that is no rule, ``profile`` or ``machine.<name>``: the record cannot
drift from the configuration. A ruling set at the user level is refused.
A loosening with no ruling is refused, naming ``invariant rules loosen``
with its key and level, once any level of the project carries
``enforcement.rulings``, which ``rules loosen`` and ``rules carry-over``
write (an empty mapping counts). Until then it loads, for one release
(ruling 5, D8): ``Manifest.unruled`` holds it, ``doctor``'s ``rulings`` row
warns and ``rules list`` names it, each pointing at ``invariant rules
carry-over``, and nothing is printed at load, since a manifest is read on
every command. The next release removes the warning and refuses.

**Built (:need:`ADR-017 <DEC_ADR_017>` D6, increment 2).** Every answer the
questionnaire takes is validated by this same ``validate``, as the
configuration it would produce (``core/questionnaire.check``, through a
``Draft`` of the levels resolved by ``from_raw``), so a typed value and a
hand-written one meet one rule. ``methodology.gates.coverage_min`` is refused
at load unless it is a number from 0 to 100, naming the key and the value;
null (no floor) and a quoted number still load, as the gates have always
read them (``float(value or 0)``). Command shape is the exception: it is not
refused at load (ruling 13), and ``doctor``'s ``command shape`` row warns
instead, reading the questionnaire's own check.

**Built (ADR-017 D11, increment 4; :need:`DEC_ADR_017_I4`).** ``questionnaire`` is refused at
load, naming the entry and the level that set it, for a section id the
catalogue and ``sections`` do not hold, a section in both ``core`` and
``advanced``, a question over a key the manifest does not have, a kind
outside the catalogue's, a step defined (``kind: step``) or redefined (a
step's id under ``questions``), ``choices`` on a kind that takes none, and a
key the block does not read. A question over ``docs.format`` is refused too
(:need:`ADR-018 <DEC_ADR_018>` D11: the docs are Sphinx, ruling 1, and no
level asks otherwise). ``validate`` calls ``core/questionnaire.overridden``,
the function ``catalogue(manifest)`` applies the block with, so a load and a
run judge one rule.

An override either takes effect or says it did not
--------------------------------------------------

The rule ids in ``enforcement.rules`` are checked against the registry, and a key
naming nothing is a **refusal at load** carrying the nearest real id.

**Built (:need:`ADR-018 <DEC_ADR_018>` D1, ruling 19, increment 5).** In a project
whose ``docs.needs.state`` is ``enforced``, ``docs.builds_strict``,
``docs.needs_traceable``, ``docs.design_home``, ``docs.decisions_recorded`` and
``items.decisions_linked`` have a floor of ``block``, and ``docs.mandate_kept``
has it in every project, because the change it refuses leaves the project
migrating. A level at any config level setting one lower (``ask``, ``warn`` or
``off``) is refused at load, once ``docs.needs`` itself has loaded, naming ruling 1,
the level that set it and the routes that remain. A ruling does not lower
one either (ADR-021 ruling 1), and the refusal says so when one is recorded
for it. This removes ADR-001
D25's permanent route for those rules only; ``invariant override``,
``pipeline advance --force --reason``, ``invariant standdown`` and ``invariant uninstall`` stand. Neither environment escape is a refusal: ``INVARIANT_PROFILE``
does not lower a floored rule, and ``INVARIANT_DISABLE`` naming one is ignored
with a note on stderr, for the reason below. A migrating project loads any
level for the five, as before.

Only the *value* used to be parsed. ``rule_level()`` answers ``warn`` for any id it
does not hold, so ``privacy_clean: off`` written beside a real ``privacy.clean``
loaded without error, left the real rule at ``block``, and showed a provenance
entry for the typo that read as though the override had taken. ``doctor`` was
green; ``rules list`` shows only real rules, so the discarded key appeared
nowhere (BUG_050).

This is the library's own central claim pointed at its own configuration.
*"Non-compliance is silent"* is the failure it exists to remove, and a
discarded override is that failure aimed at the operator instead of at the
agent — in the one place it costs most, because an override is the single
control this library hands back. The instinct was already written down twice:
``core.rules.evaluate`` fails loudly on a gate naming a rule that does not exist,
*"A gate naming a rule that does not exist would otherwise pass silently
forever"*, and AUD-08 added exactly this check for a mistyped methodology.

Three properties of the check are deliberate:

- **Refused at load, not warned.** A manifest is read on every command, so a
  warning here is printed hundreds of times and read none of them.
- **``INVARIANT_DISABLE`` warns instead, and proceeds.** It is an escape hatch
  reached in a hurry by someone already blocked; refusing to load the whole
  manifest because one token was mistyped would wedge exactly that caller. The
  unknown token is dropped, named on stderr with the nearest real id, and the
  rest of the list applies.
- **``doctor`` survives it.** ``doctor`` is the command someone runs *because* the
  manifest is wrong, and it resolved the manifest before it could report
  anything — so a refusal at load took out the one command that would explain
  it. An unloadable manifest is now a failed ``manifest valid`` row carrying the
  reason.

One consequence worth naming: editing ``methodology.pipeline`` mid-pipeline does
**not** retune the pipeline already running. The methodology is recorded on
the pipeline at ``start`` and the machine is resolved from that record ever
after, so the manifest edit takes effect from the next ``pipeline start``
(AUD-02/AUD-03).
