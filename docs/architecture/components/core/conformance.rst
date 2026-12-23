``core/conformance``
====================

.. comp:: ``core/conformance``
   :id: COMP_CORE_CONFORMANCE
   :part_of: SUB_ENGINE

   **Owns:** The conformance scenario model (``Scenario``, ``Step``, ``Expected``) and
   where the shipped scenarios live (``data/conformance/``). Loading a scenario
   and refusing it whole: an unknown key, an unknown step kind, a known answer
   that names an unregistered rule (a refusal may also name a verdict
   predicate, ``core/verdicts.PREDICATES``), or a ``verdicts`` expectation on a
   step that does not show the verdicts or naming an answer that is not a
   standing. Reducing a replay's ``--json`` documents to an ``Outcome`` (a
   status per rule per destination; the rules, and a refused verdict
   submission's predicates, each refusal named; and each judgement guideline's
   answer per step that showed the verdicts). Comparing an outcome with a known
   answer, or with another replay's outcome, and rendering the divergence
   (ADR-012 D11)

   **Never does:** Evaluate a rule or a verdict, or run anything. The replay
   that drives the CLI is ``cli/conformance``'s. Read prose

``CONF`` and ``CREPLAY`` are the conformance harness's engine layer (IDEA_031 A1,
ADR-012 D11). A scenario is package data under ``CONFDATA``: a ``scenario.yaml``
(the manifest the replay runs under, its steps and its known answer) and a
``tree/`` that seeds a fresh repository. ``core/conformance`` loads and validates
one (``CONF --> CONFDATA``), reduces what a replay printed to a gate status per
rule per destination, compares that with the known answer and renders the
difference. Its first arrow into the engine, ``CONF --> RULES``, is ``get_rule``: a
known answer naming an unregistered rule is refused at load. Its second,
``CONF --> CVERD`` (A1 increment 4, A4 increment 7), is vocabulary only:
``PREDICATES``, the names a refused verdict submission gives (``pipeline``,
``submission``, ``shape``, P1 to P7), which a known answer's refusal may name
beside a rule, and the standing names (``missing``, ``stale``, ``engine``, and a
current verdict's status) a known answer's ``verdicts`` holds per step that
showed them. It never evaluates a rule or a verdict. Every status it reads is
one the CLI reported through ``pipeline gates --json``, ``pipeline advance --json``, a refused ``guidelines verdict --json`` or ``guidelines verdicts submit --json``, and ``guidelines verdicts show --json``, so the harness cannot answer
differently from the engine. A ``verdicts`` step submits its entries in bulk
from a file the replay writes beside the repository, never into it. The
replay drives the CLI, and ``core/``
knows nothing about the CLI, so it sits in ``cli/conformance``
(``CREPLAY -- drives in-process --> CLI``). It takes ``main`` as a parameter, so
its tests can put a recorder in its place. A replay strips every ``INVARIANT_*``
and ``CLAUDE_*`` variable, gives the oracle a home of its own, and keeps git
away from the machine's configuration, so two replays in fresh trees must
agree. The suite proves they do. It also drops every name in
``core/git.REPOSITORY_ENV`` (``CREPLAY --> GIT``), so a replay run from a git
hook or ``git bisect run`` seeds the scenario's repository, not the caller's
(:need:`DEC_ADR_007_B174`).
