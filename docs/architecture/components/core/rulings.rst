``core/rulings``
================

.. comp:: ``core/rulings``
   :id: COMP_CORE_RULINGS
   :part_of: SUB_ENGINE

   **Owns:** what a configuration loosens and the rulings that allow it
   (:need:`ADR-021 <DEC_ADR_021>` D6 to D8, increment 3): the loosenings
   (``loosenings``, ``Loosening``, ``profile_loosens``, ``shadows``) judged on
   the configured levels against the shipped ``standard`` profile; the
   load's judgement (``judge``): a ruling's ``by``, ``date`` and ``reason``,
   a stale ruling, a ruling at the user level, and a loosening with no
   ruling refused once a level carries ``enforcement.rulings``
   (``in_force``), collected for one release before that (``unruled``,
   ``warning``) and while ``collecting``; where a ruling is written
   (``own_level``: the in-repo manifest, or the repository's block in the
   store's ``invariant.yaml``), what ``rules loosen`` and ``rules
   carry-over`` would write (``plan_loosen``, ``plan_carry_over``, ``Plan``),
   the comment above an entry as a carried-over reason (``comment_for``), the
   line edit that keeps every other line of the file and is refused unless
   it reads back as exactly the settings meant (``edit_text``), and the write
   that puts the file back when the configuration would not load
   (``write``); which files a config level is read from
   (``is_config_file``), and which rulings an edit adds or changes
   (``changed_rulings``); which ``ruled`` entries an edit of any YAML file
   adds or changes, each keyed by where it sits (``changed_ruled``, ADR-032
   increment 2); whether a file is the user config (``is_user_config``) and
   whether an edit changes its ``signing`` block (``changed_signing``),
   :need:`DEC_ADR_037_I2`

   **Never does:** ask for the confirmation (the CLI does, at a terminal);
   decide that an edit is refused (``core/rules`` does, from its answer)

**Built (ADR-021 increment 3, :need:`DEC_ADR_021_I3`).** Rulings.
``core/rulings`` is the one answer to what a configuration loosens (D6): a
registered rule below its ``standard`` level, a profile that sets one there
(keyed ``profile``) and an ``extra_machines`` entry shadowing a shipped
machine (keyed ``machine.<name>``), judged on the levels as configured,
before the environment's escapes. ``MANIFEST -. CRULINGS`` is ``validate``
asking it at every load, at call time, since ``core/rulings`` imports the
manifest's ``Level`` and profiles (``CRULINGS --> MANIFEST``).
``CLI --> CRULINGS`` is ``rules loosen`` and ``rules carry-over`` (D7, D8),
which plan the entries, ask at a terminal, and write them in place in the
project's own level through it, and the surfaces that show an unruled
loosening: ``rules list`` and ``doctor``'s ``rulings`` row.
A shadowing machine is read through ``core/machines.shipped_ids`` at call
time; ``core/machines`` is not drawn here. ``RULES --> CRULINGS`` is
``config.rulings_by_user``, the ``pre-tool-use``
rule that refuses an agent's edit adding or changing a ruling. The host
evaluates it as it evaluates every ``pre-tool-use`` rule, so no arrow
leaves ``hosts/`` for it. ADR-032 increment 2 (:need:`DEC_ADR_032_I2`)
widens its reach to the configured guidelines ruleset and its catalogue:
the same arrow gains ``changed_ruled``, every ``ruled`` mapping an edit
adds or changes, and the host is unchanged.
