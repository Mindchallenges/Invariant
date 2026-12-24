The system
==========

.. sys:: invariant
   :id: SYS_INVARIANT

   Keeps the discipline of agents' work as state a program owns, so that a rule
   holds whether or not a model remembers it. It never writes a project's
   product code and never decides what only the user can.

What is around it
-----------------

.. mermaid::

   flowchart LR
       USER["You: a terminal on the Mac, or the phone"]
       HOST["The agent host: Claude Code and its windows"]
       INV["invariant"]
       REPO[("Your projects: git repositories")]
       STORE[("Stores: a project's records outside its repository")]
       HOME[("The home folder's .invariant: projects, ledgers, phones")]
       TOOLS["Each project's own tools: tests, builds, linters, Sphinx"]
       USER -- "runs commands, signs, answers" --> INV
       HOST -- "asks before and after a tool call" --> INV
       INV -- "starts and ends windows" --> HOST
       INV -- "reads and changes, a worktree per session" --> REPO
       INV -- "keeps records there when a project asks for it" --> STORE
       INV -- "keeps the machine's own state" --> HOME
       INV -- "runs and reads" --> TOOLS

What it is made of
------------------

.. mermaid::

   flowchart TD
       CLI["The command line"]
       ORACLE["The oracle"]
       APP["The oracle's app, in a browser"]
       HOSTS["The agent hosts"]
       USE["The use cases"]
       ENGINE["The engine"]
       ADAPT["The ecosystem adapters"]
       DATA["The shipped data"]
       APP -- "asks over HTTPS" --> ORACLE
       DATA -- "holds it, built" --> APP
       CLI -- "puts together" --> ORACLE
       CLI -- "puts together" --> HOSTS
       CLI -- "calls" --> USE
       ORACLE -- "reads through" --> USE
       ORACLE --> ENGINE
       HOSTS --> ENGINE
       USE --> ENGINE
       USE -- "run commands through" --> ADAPT
       ENGINE -- "asks about an ecosystem" --> ADAPT
       ENGINE -- "loads" --> DATA

Each box is a page of :doc:`/architecture/subsystems/index`.

``invariant`` turns agent-workflow discipline from prose the model is asked to
remember into state a script owns. See :need:`DEC_ADR_001` for why.

This document is the authoritative map of the components and their
dependencies. Per the library's own docs-first rule, read it before changing
code, and update it when a structural relationship changes.

Compliance checklist
--------------------

This project's canonical checklist is the engine's guidelines ruleset,
``docs/guidelines/ruleset.yaml``, which the manifest names as
``guidelines.ruleset``. ``invariant guidelines render`` writes it out twice, as
the checklist (:doc:`/checklist`) and as one ``rule`` need per rule
(:doc:`/rules`, ADR-018 D12), and writes the pattern catalogue beside the
ruleset (``docs/guidelines/patterns.yaml``) as :doc:`/patterns` (ADR-032 D5).
The pages are generated, so a rule changes in the ruleset and is never
copied here.

Reviewers take the rules from the engine rather than from this page.
``invariant guidelines show --phase review --touched`` prints the rules a
change's files bring into play, ``invariant check guidelines.mechanical_clean``
evaluates the pattern, boundary and cochange rules over the change, and
``invariant guidelines verdicts show`` lists the judgement rules still owed a
verdict, each submitted with ``invariant guidelines verdict``.

Only a project with no ruleset reviews against a checklist written in its
architecture docs: there, ``compliance-reviewer`` and ``feature-architect`` mark
that checklist's rules by hand. This section deliberately holds no rules of
its own, so with the ruleset configured nothing here is reviewed beside it.

Pages below this one
--------------------

.. toctree::
   :maxdepth: 1

   layers
   flows
   where-things-are-kept
   kept-per-user
