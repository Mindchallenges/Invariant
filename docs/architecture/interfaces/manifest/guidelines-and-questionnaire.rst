The settings of guidelines and questionnaire
============================================

``guidelines.injection.on_edit`` (A5 increment 3) says whether an edit
carries, after it lands, the statements of the judgement rules that apply to
the edited file in the current phase. It defaults to true, so a project with
a ruleset gets them without naming the key. False turns off the statements
alone: the new pattern and boundary findings an edit adds are advised either
way, since they are what the landing gate will hold. With it false the edit
layer reads nothing for the statements. It is a boolean; a string, a number
or null is refused at load, since ``"no"`` would read as true and null as false.

``guidelines.injection.oversight`` (ADR-040 D2, :need:`DEC_ADR_040_D2`)
says whether the ``guidelines/index`` block carries the oversight paragraph:
the engine's own text, held once in ``core/guidelines.OVERSIGHT``, stating
how agents are overseen in the project (the user's standing ruling that
verdicts need no signature, the engine's checks on each verdict, and that a
ruling only the user gives is asked for by an agent, never given). It sits
after the block's header and is never counted or cut by ``max_lines``. The
same switch decides whether ``guidelines verdict`` and ``verdicts submit``
end their output with the paragraph's verdicts line. It defaults to true and
resolves through the levels like every key, so a user's ``defaults:`` can
turn it off everywhere; false renders the block as it was before ADR-040.
It is a boolean, refused otherwise at load, as ``on_edit`` is.

``guidelines.verdicts.note_max_chars`` caps the note a judgement verdict
carries (A4 increment 1). The note is inert: recorded for audit and read by
no gate (ADR-012 D5, item 6). ``invariant guidelines verdict`` and ``invariant guidelines verdicts submit`` refuse a note longer than the cap, and one the
privacy scan flags. That scan runs whatever ``privacy.enabled`` and
``privacy.scope`` say, because the note is about to be written into evidence.
``guidelines.verdicts`` is a mapping with this one key. Any other key, and a
cap that is not a positive integer (zero, negative, a string, a boolean), is
refused at load.

The landing gate over those verdicts, ``guidelines.verdicts_complete`` (A4
increment 3), has no key of its own: like ``guidelines.mechanical_clean`` its
level comes from the profile, warn in ``loose`` and ``standard`` and block in
``strict`` (ruling 7), and ``enforcement.rules`` raises it. A manifest naming it
loads only on a build that registers it, so a project raises it after the
build that ships the gate is installed.

**Accepted, not yet built.** :need:`ADR-015 <DEC_ADR_015>` adds ``commands.derived``, the pin of accepted CI-derived commands (D3),
and ``trigger``, ``full_run_budget_seconds``, ``measure_runs`` and ``return_margin``
under ``methodology.gates.schedule`` (D5). Every new key defaults to today's
behaviour. Each key lands with its decision's increment: ADR-014's 2 for D1
to D4, 4 for D5, 5 for D7 and 6 for D8; ADR-015's 3 for D3 and 4 for D5.

**Built (:need:`ADR-017 <DEC_ADR_017>` D11, increment 4; :need:`DEC_ADR_017_I4`).** A top-level
``questionnaire`` block changes the catalogue ``init`` and ``invariant configure``
ask:

.. code:: yaml

   questionnaire:
     core: null        # section ids in order; null: the shipped list,
                       # [home, ecosystems, profile, lane, coverage, docs]
     advanced: null    # null: [agents, guidelines, records, privacy, session]
     sections: {}      # id -> {title, questions: [question ids]}: a new section,
                       # or a shipped one's title or question list replaced whole
     questions: {}     # id -> {key, kind, prompt, choices, choices_from}: a new
                       # plain question (its id is its key), or a shipped one's
                       # prompt and choices

A section left out of both lists is not asked, and still answers to
``configure <section>``. A section's question ids name a shipped question,
a step included (a step may be moved, never defined: ruling 11), or one
under ``questions``; one listed in two sections a run asks is asked once, at
its first place. A new question needs a kind and a prompt; over a shipped
one only the prompt and the choices change. Every default is the shipped
catalogue, which changes no resolved value.
