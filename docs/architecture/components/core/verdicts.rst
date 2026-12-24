``core/verdicts``
=================

.. comp:: ``core/verdicts``
   :id: COMP_CORE_VERDICTS
   :part_of: SUB_ENGINE

   **Owns:** The judgement verdict (ADR-012 D5, A4 increment 1, DN-1): ``VerdictRecord``
   and ``Citation``, the record ``evidence["verdicts"]`` holds (rule, status,
   citations with each file's blob, tests, na condition, note, ruleset, state,
   surface; no clock time; ``agent``, the acting agent the host stamps, and
   ``token``, the submission's, each written only when set and both dropped by
   ``resubmitted``, A4 increment 8); a submission read into ``Submitted`` and
   ``Cited`` with every shape problem named (``parse_entry``,
   ``parse_submission``); one pure check per D5 predicate, P1 to P7, each
   answering ``Problem``\ s with the predicate and the fix, P5 accepting an
   ``na`` on a mechanical condition only when the engine's ``NaAnswer`` holds
   (A4 increment 2); ``check`` over one entry and ``check_all`` over a
   submission, one rule answered twice refused; each refused line as a
   ``Refusal`` naming its predicate, entry and rule apart from the prose, and
   ``PREDICATES``, every name a refusal gives (A4 increment 7); P5's
   refusal of any ``na`` on an ``owner: user`` rule (ADR-032 D7, increment
   2); for
   ``guidelines.verdicts_complete`` (A4 increment 3), the owed rules (``owed``,
   over ``not_owed``, the one reading of why a rule is or is not owed), a
   record read back as a submission (``resubmitted``) and each owed rule's
   ``Standing`` (``standings``: current, missing, stale, or answered by the
   engine's N/A, a pass or fail on it set aside); for ``guidelines verdicts
   show`` (A4 increment 4), the recorded verdicts on rules no longer owed
   (``unowed``); the state roles a verdict is accepted in
   (``ACCEPTING_ROLES``: ``review`` and ``judge``, DN-2 widened by
   :need:`DEC_ADR_040_D6`), asked of the state and never of who submitted

   Since ADR-037 increment 5: ``judged_alike`` (a rule's statement,
   applies_to with exclude, and check), ``pinned_judgement``, the one
   judgement of the digest a verdict is judged against, which
   ``judged_against`` and ``refused_on_pin`` (the rule ids a verdict is
   refused on, for the turn hook) both ask (:need:`DEC_ADR_037_D16`); and
   ``signed`` on a ``VerdictRecord``, an engine-only key ``resubmitted``
   drops (:need:`DEC_ADR_037_D17`)

   Since ADR-040 increment 4 (:need:`DEC_ADR_040_I4`): the user's overturn.
   ``overturned``, the engine-only key of the user's fail (the status it
   overturned); ``overturnable``, the latest record on a rule and why it
   may not be overturned; ``overturn_record``, the user's fail built from
   it; the ``overturned`` standing (``OVERTURNED``), a failure at any
   severity read without the re-check and set aside by no engine N/A,
   which ``_standing_of`` builds carrying its behaviour as data:
   ``holds_any_severity`` and its own ``fix`` line, so the gates that read
   a ``Standing`` never test its kind; since BUG_203
   (:need:`DEC_ADR_040_B203`) ``refuses_grant`` beside them, why a grant not
   given over the overturn passes it nothing, ``change`` on a
   ``VerdictRecord`` and on the user's fail, an engine-only key, and
   ``overturn_in_force``, the one reading of whether the overturn stands on
   a rule, which the standing and P7 both ask through ``Facts``, answering an
   ``Overturn`` with its note, its name, the changes overturned and its fix
   line; and
   the follow-up's title, body and brief (``followup_title``,
   ``followup_body``, ``followup_brief``)

   Since ADR-046 increment 6 (:need:`DEC_ADR_046_D17`, :need:`DEC_ADR_046_I6`): what a
   ``session sync`` does to a verdict. ``carried_over`` over the latest record on
   each rule and a ``Ground`` (the files of the session's own change that are the
   same, are not, or are no longer in it; the cited files' content before and after;
   where their lines went, as ``Hunk``\ s) answers a ``CarriedOver``: the records to append
   and the rules to be judged again. ``cited_files``, the files whose content and lines
   it needs. The keys ``point``, ``after_sync`` and ``carried`` on a record and ``was`` on
   a citation, all the engine's. A verdict that cites nothing is stale once the
   change stands on another commit than its ``point`` (``GROUND``). P1's role
   check lets a landed pipeline take a verdict while its session has not merged
   (``Facts.reopened``)

   A ``Standing`` also says what a blocked decision is shown from (:need:`DEC_ADR_044_I1`): the
   changed files the rule falls on (``files``), those its latest verdict cites (``cited``) and that
   verdict's ``note``. ``stopped()`` is the standing as ``core/routes``' ``Stopped``

   **Never does:** Read a file, call ``git``, read the clock or scan for
   privacy itself: the bytes, the added lines, the test runs, the pin, the scan
   and the engine's answer to a mechanical N/A condition arrive as ``Facts``.
   Evaluate an N/A condition itself (``core/findings`` does). Record a verdict
   (``domains/pipeline`` does). Read the note or the agent to decide anything
   (D5 item 6, D1 item 2)

``CVERD`` is ``core/verdicts``, the judgement verdict (IDEA_031 A4 increment 1,
ADR-012 D5 and the A4 rulings DN-1 to DN-12). A judgement guideline is
answered by a cited verdict submitted through ``invariant guidelines verdict``
or, in bulk, ``invariant guidelines verdicts submit``. ``core/verdicts`` holds the
record (``VerdictRecord``), the parsing of a submission and one pure check per
D5 predicate. P1: the rule is a judgement guideline, it can be judged against
the pin (DN-6; ``judged_against``, :need:`DEC_ADR_012_B115`: a rule the pin
lacks is judged against the tree, a pinned rule the change edited is refused),
the change meets its ``applies_to`` through a changed file
present in the tree and not path-excepted (DN-3), and the state is a
review-role state owing the rule (DN-2). P2: the evidence kinds the rule
allows. P3: each citation is a real range of a touched UTF-8 file, meeting an
added line for ``scope: diff`` (DN-4, DN-5). P4: each test is a selector a
recorded run named exactly, green for a pass (DN-8). P5: an ``na`` names a
declared condition; a claim is the agent's pick, and a mechanical one holds
only when the engine finds it true over the change (A4 increment 2). P6: the
note is capped by ``guidelines.verdicts.note_max_chars`` and privacy-scanned.
P7: a pass or ``na`` on a rule the user overturned is judged over a change that
differs from the one overturned (:need:`DEC_ADR_040_B203`).
It is pure (DN-1): the bytes, the added lines, the test runs, the pin, the
scan and the engine's answer to a mechanical condition arrive as ``Facts``.
``CVERD --> CFIND`` is two names: ``meets``, the one reading of DN-3 (a changed
file present in the tree, under ``applies_to``, not path-excepted), so a
judgement rule's globs match as a mechanical rule's do, and ``NaAnswer``, the
engine's answer P5 reads;
``CVERD --> CGUIDE`` is the ruleset model and ``digest_of``, the blob a citation
records; ``CVERD --> MANIFEST`` is ``project_relative``, the spelling a citation
must already have.

``core.rules.plan_verdicts`` is the one validation (``RULES --> CVERD``): it makes
every read from the tree in hand (the ruleset, the pin, the machine's roles,
``_changed_set``, ``git.changed_lines``, the pipeline's ``test_runs``, the privacy
scanner, and for the mechanical N/A conditions the reads and the change's
history ``guidelines.mechanical_clean`` hands ``core/findings``) and records
nothing. ``domains/guidelines``
performs the submit (``GDOM -- plan_verdicts --> RULES``) and records what the
plan accepted through ``PipelineDomain.record_verdicts`` (``GDOM --> PIPELINE``,
horizontal, on the ``stats --> session`` precedent) into the append-only
``evidence["verdicts"]``. A submission is recorded whole or refused whole,
every problem named per entry with its predicate and fix, exit 1 (DN-11).

``guidelines.verdicts_complete`` is the landing gate over those records (A4
increment 3, ADR-012 D5 "The gate"). It reads the same ``Facts`` the plan
gathers (``_verdict_facts``) and asks ``core/verdicts`` one question,
``standings`` (the second name ``RULES --> CVERD`` carries). ``owed`` is the set
of judgement rules the change owes a verdict: phases naming review, landing
or always (DN-2), met by a changed file present in the tree outside the path
exceptions (DN-3, ``meets``), so a deleted file owes nothing. A mechanical N/A
condition the engine finds true answers a rule itself and no verdict is owed
(D5 item 5); a pass or fail recorded on that rule is set aside, because the
gate is over applicable rules, and named in the detail. Every other owed rule
is answered by its latest record, read back as the submission it was
(``resubmitted``) and put through ``check`` again with every predicate but the
review-role one, which is submission's (DN-2). A cited file whose blob
changed, a recorded ruleset that is not the one the rule is judged against now
or a rule the change edited (DN-6), a test whose latest run is not
green (DN-8), a mechanical N/A no longer true, or a record that no longer
parses makes it stale, and stale is missing (D5, "Staleness"). An earlier
record is never brought back over a stale latest one. The gate fails on a
missing or stale verdict and on a current ``fail`` at blocker severity; a
``fail`` at warn is reported inside a pass. It is N/A with no ruleset or no
pipeline, fails on a ruleset that does not load and on a changed set that
cannot be established, and never reads the acting agent (D1 item 2, DN-12).
``core/machines`` injects it in ``GUIDELINES_GATES`` beside ``mechanical_clean``;
it warns in ``loose`` and ``standard`` and blocks in ``strict`` (ruling 7).

A grant naming a judgement guideline (A4 increment 5) is A3.7's grant, read
by this gate instead of ``mechanical_clean``: ``core.rules.guideline_grants``
splits the live grants by the guideline's kind, so each family gate reads and
names only its own, and ``guideline_family_gate`` is the one reading of which
gate a guideline's grant passes. ``core/verdicts.standings`` takes the grants
and marks each failing standing of a granted rule with the grant's reason
(``Standing.override``): no verdict, a stale one, a current fail, at either
severity (DN-9). The engine's N/A still answers the rule first. A verdict the
user overturned is passed only by a grant the user gave over that overturn
(:need:`DEC_ADR_040_B203`): ``core.rules.grants_over_overturn`` names those
grants by the ``over`` each carries, and ``standings`` takes them beside the
grants, so ``RULES --> CVERD`` carries one more name, ``overturn_in_force``. That
reading runs over the session's pipelines (``RuleContext.earlier_pipelines`` and
the running one) and the change now: the overturn stands until a pass or ``na``
is recorded over a change that differs from what was overturned (ADR-040 ruling
13), the change told apart by ``core/git.change_digest`` over the files it
touches. A marked
standing does not block, and ``unused_grants`` names each grant that passed
nothing. ``read_standings`` carries the grants and the unused ones, so the
gate and ``guidelines verdicts show`` print the same override. Both family
gates report what a grant passed in ``Verdict.overridden``, and ``cli/main``
spends from it on one path after an advance the grant decided. No new
arrow: ``RULES --> CVERD`` carries the grants as values.

A landing keeps what the family decided (A4 increment 6, ADR-012 DN-7).
``PipelineDomain.advance``, entering a state with the ``landing`` role
(``core/machines.LANDING_ROLE``), appends one entry to
``evidence["guidelines_landings"]`` in the same save that moves the state,
built by ``guidelines_landing`` from the verdicts that advance evaluated: each
``guidelines.*`` gate's outcome and level, the digest it judged against
(``Verdict.ruleset``), ``mechanical_clean``'s findings, ``verdicts_complete``'s
standings (``Verdict.standings``, each ``Standing.record``, the form ``guidelines verdicts show --json`` prints too), and each grant either gate read
(``Verdict.grants``), spent or held. Spent or held is
``core.rules.grant_outcomes``, which ``cli/main``'s spend asks as well, so the
record and the spend cannot disagree. That is the label on ``PIPELINE --> RULES``; no arrow is new. A refused advance records nothing, a forced one
records the same shape with ``forced: true``, and the record holds no clock
time and is read by no rule. See the state model, "Domain: pipeline".

``invariant guidelines verdicts show`` prints what that gate sees (A4
increment 4). The gate's reads are one function, ``core.rules.read_standings``,
and its verdict is ``standings_verdict`` over that read. The command asks the
same read through ``domains/guidelines`` (``GDOM -- read_standings --> RULES``),
so the two cannot disagree. Besides each owed rule's ``Standing``, the read
carries ``core/verdicts.unowed``: the recorded verdicts on rules the change no
longer owes, each with why, from ``not_owed``, which is also the reading ``owed``
asks. It writes nothing.
