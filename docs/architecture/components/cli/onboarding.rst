``cli/onboarding``
==================

.. comp:: ``cli/onboarding``
   :id: COMP_CLI_ONBOARDING
   :part_of: SUB_COMMAND_LINE

   **Owns:** ``init``'s docs offers, within the home (ADR-016 D4, ADR-020
   D4), and the all-at-once plan (ADR-016 D5); for a new project, asking
   again a location whose docs project would be a content folder (ADR-020
   D8, ``domains/docs.refused_srcdir``); the store home placed, created or
   linked and this repository's block written, or held to add by hand
   (``place_store``, ``StorePlacement``, ADR-020 D1). Since ADR-042
   increment 7 (:need:`DEC_ADR_042_D6`, :need:`DEC_ADR_042_I7`), ``init``'s
   offer of the program its launch host needs: the two roles it and
   ``doctor`` ask through, ``ProgramProbe`` (``name``, ``fix``, ``probe``)
   and ``ProgramInstall`` (the probe, ``installable``, ``install``,
   ``question``, ``manual``), each a ``typing.Protocol`` a host module
   meets without importing it, and ``Found``, the ``(path, version)`` pair a
   probe answers (``patterns.rst#domain.value-object``, a ``NamedTuple`` a
   host answers as a plain tuple); ``offer_program``, which probes and, missing
   with an installer found and a prompter given, asks, default no;
   ``install_offered``, which installs on yes after init's writes and probes
   again; and ``ProgramOffer`` (``patterns.rst#domain.value-object``), what
   came of it, with the line to say and its ``--json`` payload.

   **Never does:** write over an existing docs directory; import a host
   module or name a program, a package manager or a launch host itself.

``CONBOARD`` is ``cli/onboarding`` (ADR-016 D4, D5, increment 2): ``init``'s
docs offers and the all-at-once plan, in the CLI layer because it joins
three domains and a store write, as ``cli/conformance`` sits there to drive
the CLI. It asks every question through ``CPROMPTS``, ``cli/prompts``, whose
``Prompter`` protocol the suite answers from a script; ``cli/main``'s
``_init_prompter``, and since ADR-017 increment 2 ``_questionnaire_prompter``
beside it, are the places a ``TerminalPrompter`` is made, and only
when ``prompts.interactive`` allows (no ``--dry-run``, no ``--json``, a terminal
on both sides). Since ADR-020's switch the docs step offers a location
within the home and no store of its own; the store is the home's, which
``place_store`` creates or links and writes the repository's block into
(``core/stores``' ``init_store`` or ``link_repo``, then
``write_store_settings``). The
plan reaches ``domains/docs.plan_deliverables`` for its lines and the session
and pipeline domains, through the CLI's context, for a session started
parked with a ``docs`` pipeline. ``CONBOARD --> GIT`` asks whether the base
carries the manifest (ruling 9).
