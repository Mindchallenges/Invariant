.. _adr-021:

ADR-021 — Projects declare their own steps at lifecycle points
==============================================================

.. dec:: Projects declare their own steps at lifecycle points
   :id: DEC_ADR_021
   :status: accepted
   :amends: DEC_ADR_001
   :affects: COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_CORE_MACHINES, COMP_DOMAINS_SESSION, COMP_DOMAINS_PIPELINE, COMP_CMD_SESSION, COMP_CMD_RULES, COMP_HOSTS_CLAUDE_CODE

   - **Status:** Accepted (2026-11-15) at the user's direction. Rulings 1
     and 2 were given by the user on 2026-11-15, by interview. Rulings 3 to 6
     were given the same day, in the user's review of this record's first
     draft, by interview. Any choice beyond a ruling is marked
     *recommended*. No question is open. Increment 1 built (2026-11-15),
     "As built: increment 1" below. Increment 2 built (2026-11-15), "As
     built: increment 2" below. Increment 3 built (2026-11-16), "As built:
     increment 3" below; every increment is built.
   - **Date:** 2026-11-15
   - **Supersedes:** nothing. Amends
     :need:`ADR-001 <DEC_ADR_001>` D25 (a permanent route past a built-in
     rule is recorded as a ruling, D7 here). Will amend
     ``docs/architecture/manifest.rst`` ("Levels", "Validation"),
     ``docs/architecture/overview.rst`` (``COMP_CORE_RULES``,
     ``COMP_DOMAINS_SESSION``), ``docs/architecture/state_model.rst``
     (``COMP_MACHINE_SESSION``) and ``docs/architecture/cli.rst`` (a ``step``
     command, ``rules loosen``, ``rules carry-over``, ``session merge``,
     ``session teardown``, ``session handoff``) in the increments that build
     it.

Context
-------

A project can configure invariant only through fixed keys. ``commands`` takes
the names in ``COMMAND_NAMES`` (``build``, ``test``, ``lint``, ``coverage`` and
their variants). The rules are the registered ones, which a profile and
``enforcement.rules`` can only re-level. The engine runs a command only for
``test`` and ``coverage`` (``run_command``, recorded by ``_record_test_run``).
``methodology.extra_machines`` can add a machine, but not a command that runs at
a point the session machine owns.

A project adopting invariant asked for "install the newest build on my phone
after every merge". The engine could not express it: no key names a command
that runs after a merge, and no rule can be declared by the project. It is not
the last such request. A project will also want a lint before landing, a
changelog check before merge, or a notification at handoff. A one-off
``after_merge`` key would answer the first request and leave the rest. So the
mechanism is general: a project declares a step, and the step is a rule.

Such a step often cannot run when it falls due. The phone is unplugged, or the
device is elsewhere. Failing the merge for that would punish the work for the
absence of a device. Ignoring it would lose the obligation. The step therefore
has a third outcome besides pass and fail: *owed*.

Letting a project add rules also raises the other direction. Today a project
can set most built-in rules to ``warn`` or ``off`` through
``enforcement.rules``, and nothing records why. Only the floored rules
(``_floored``: ``docs.mandate_kept`` everywhere, and the mandate's rules in an
enforced project) refuse that. ADR-001 D25 says every route past a gate is
recorded. The permanent route through configuration was the exception.

Rulings
~~~~~~~

1. **Loosening a built-in needs a ruling.** A configuration that sets a
   built-in rule below its level in the ``standard`` profile, or replaces a
   built-in gate, must carry a recorded ruling: who gave it, when, and why.
   Validation refuses the configuration without it. Floored rules stay
   impossible to loosen through configuration. Lowerings that exist today are
   carried over by a one-time ruling recorded at migration. (User,
   2026-11-15.)
2. **A failing block step at an after-point holds the next transition.** The
   action it follows has already happened and cannot be refused. So a
   ``block`` step after a merge that fails holds ``teardown`` and ``handoff``
   until it passes or exits *owed*. An owed step holds nothing; it records a
   debt. (User, 2026-11-15.)
3. **Only the user records a ruling.** It is written by a command that needs
   a terminal confirmation, and an agent's edit of a ruling is refused (D7).
   (User, 2026-11-15.)
4. **One pass clears every debt of its step.** Debts belong to the project
   and outlive the session (D4). (User, 2026-11-15.)
5. **Existing lowerings warn for one release** before they are refused
   (D8). (User, 2026-11-15.)
6. **The loose profile is a loosening**, and needs one ruling keyed
   ``profile`` (D6). (User, 2026-11-15.)

Decisions
---------

- :need:`D1 <DEC_ADR_021_D1>`: A step is declared under steps, by name
- :need:`D2 <DEC_ADR_021_D2>`: The lifecycle points
- :need:`D3 <DEC_ADR_021_D3>`: A step is a rule, judged from its recorded runs
- :need:`D4 <DEC_ADR_021_D4>`: Owed is recorded as a debt, never held against the work
- :need:`D5 <DEC_ADR_021_D5>`: A failing after-merge block step holds teardown and handoff
- :need:`D6 <DEC_ADR_021_D6>`: A ruling is required for loosening any built-in
- :need:`D7 <DEC_ADR_021_D7>`: A ruling is recorded by the user, not written by the agent
- :need:`D8 <DEC_ADR_021_D8>`: Existing lowerings are carried over once
- :need:`D9 <DEC_ADR_021_D9>`: The build order
- :need:`I1 <DEC_ADR_021_I1>`: ADR-021 increment 1 as built: where a step's rule lives, what a run is about, and who runs it
- :need:`I2 <DEC_ADR_021_I2>`: ADR-021 increment 2 as built: what holds a merged session, and what releases it
- :need:`B144 <DEC_ADR_021_B144>`: BUG_144: a merged session whose branch git cannot read is held, its merge read from the step's own record
- :need:`I3 <DEC_ADR_021_I3>`: ADR-021 increment 3 as built: when the refusal is in force, where a ruling is written, and what refuses an agent's

.. toctree::
   :maxdepth: 1

   ADR-021/D1
   ADR-021/I3

Consequences
------------

- A project can enforce a check invariant does not know about, at a point
  invariant owns, with the same record and the same routes as a built-in
  rule.
- A device-bound step (an install, a hardware test) no longer stops the work
  or disappears. It becomes a debt that the next sessions see until a run
  passes.
- A project that lowers a built-in rule says who decided it and why, and an
  agent cannot decide it alone.
- **Cost.** A step's command runs inside the lifecycle command. A slow step
  makes ``session merge`` slow, bounded by its ``timeout``.
- **Limit.** A step's command is trusted the way ``commands.test`` is: the
  manifest is the project's, and invariant runs what it names.
- **Limit.** A lower level can re-level a step that a higher level declared.
  Guarding a project's own steps against the user level is not asked for, and
  is filed.

.. mermaid::

   graph TD
       MANIFEST["core/manifest: steps, enforcement.rulings (NEW)"] --> RULES["core/rules: step.&lt;name&gt; (NEW)"]
       SESSION["domains/session: merge, teardown, handoff run steps (NEW)"] --> STEPS["domains/steps: run, record, debts (NEW)"]
       PIPELINE[domains/pipeline] --> STEPS
       RULES --> STEPS
       STEPS --> RUN["run_command"]
       CLI["cli: step run/list, rules loosen/carry-over (NEW)"] --> STEPS
       HOOK["hosts/claude_code: refuse ruling edits (NEW)"] --> MANIFEST
