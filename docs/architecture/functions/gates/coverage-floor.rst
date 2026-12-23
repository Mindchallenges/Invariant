The coverage floor and its levers
=================================

Alongside it sits the one lever that is policy rather than fact —
``methodology.gates.coverage_exclude``, glob patterns a project states in its
manifest. Both hold paths out of the FLOOR and never out of the MEASUREMENT,
both run AFTER the no-row check so neither can hide a path-spelling mismatch,
and both name what they set aside in the verdict. An exclusion nobody can see
is indistinguishable from a gate that did not run.

That ordering is deliberate and it left a question nothing could answer. "Not
held to the floor" presumes a row exists to hold; a path that is not code at
all fails one step earlier, at the missing-row check, where ``coverage_exclude``
by construction cannot reach it. The engine answers that itself wherever it can
— prose, configuration, markup, stylesheets and vector art are held out of the
changed-source set for every ecosystem, and an adapter reporting a file
inert or a reporter's configured scope excluding it are both positive evidence.
What none of those reaches is a kind that is real source SOMEWHERE and an asset
HERE: a Swift project versioning Claude Design bundles beside the code they
specify was blocked by ``coverage.meets_floor`` on their ``.jsx``, on the bundle
directory itself, and on markup, with no manifest key that could say so and no
test anybody could write to clear it. ``methodology.gates.non_source`` is that
key. It is the project asserting what the engine cannot check, so it is applied
where the built-in suffixes are, it is empty by default, and every path it
holds out is named in the verdict with the pattern that spent it.

Extensionless repository metadata — ``LICENSE``, ``NOTICE``, ``CODEOWNERS`` and their
kin, matched by whole name — joins the built-in set, since no reporter in any
ecosystem has a row for one. ``docs.updated`` reads only part of this answer: the
prose suffixes, those names and ``non_source``. "Nothing could measure it" is the
coverage question; "nothing could make a diagram wrong" is the docs question,
and configuration and markup pass the first while failing the second (BUG_064).
It also shares one hold-out the coverage gate makes: a path a declared
ecosystem's adapter claims through ``is_test_file`` is the suite, not the
architecture it measures, so a fix confined to test code lands without an
architecture-doc edit, each such path named in the verdict (BUG_102).

A third lever answers a question neither of those can: the floor is right for
new code and wrong for old. A file months below it blocks a two-line, fully
covered, net-negative edit, so the gate refuses precisely the change that
improves it. ``methodology.gates.coverage_baseline`` names a recorded per-file
shortfall — the same idiom as ``scripts/arch_layering_baseline.txt`` — and the
floor is RATCHETED against it: at or above the record is a pre-existing
shortfall and does not block, below the record is a regression and gets its own
verdict rather than the floor's, and no record at all fails exactly as before,
because the relaxation must rest on evidence somebody wrote down. It is asked
LAST, of files the floor has already rejected, so a record cannot buy a pass for
a path with no coverage row and a stale entry cannot become a second, higher
floor for a file that already clears the first. A record read only in PART is an
error, never a smaller record: a dropped entry stops being enforced and stops
being honoured at the same time, with nothing in any verdict to say so.

A fourth lever answers a question about WHERE the floor binds rather than what
a path is or what it once measured. A consuming project ruled that one
development phase lands new, flag-off code under two subtrees on scoped suites,
with the floor advisory there and blocking everywhere else, and one full
coverage pass owed when the phase ends. Its only coverage lane was a full-suite
run, so a milestone touching nothing but the new code could not land without
that run or a force. Dropping the gate from the methodology, the way ``bugfix``
binds none, cannot tell shared code from new code, and was filed there as a
defect. ``methodology.gates.coverage_advisory_paths`` is the key. It splits the
touched source files, after the claims about what a path IS (``non_source``, the
built-in prose and configuration suffixes) and before any question about what
was measured, into ADVISORY and HELD:

.. mermaid::

   graph TD
       T["touched source files<br/>(after non_source and the built-in suffixes)"] --> C{"coverage.meets_floor<br/>on a sweep cadence?"}
       C -- no --> S{"under a<br/>coverage_advisory_paths glob?"}
       C -- yes --> K{"under a<br/>schedule.held_paths glob?"}
       S -- no --> H["HELD: today's floor, unchanged<br/>no-record and no-row blocks, trust checks,<br/>floor, coverage_exclude, ratchet"]
       S -- yes --> A["ADVISORY: never fails the gate<br/>(reason: the glob)"]
       K -- yes --> HF["HELD, and the coverage on record<br/>must be a FULL run"]
       K -- no --> AS["ADVISORY<br/>(reason: the sweep cadence)"]
       HF --> H
       H --> V{"anything held?"}
       V -- yes --> R["the held verdict, with every advisory file<br/>named: its figure, flagged under the floor,<br/>or not measured"]
       V -- no --> P["PASS with no coverage run required,<br/>naming the count and the reason: the key and the<br/>run still owed, or the cadence that holds the floor"]
       A --> R
       A --> P
       AS --> R
       AS --> P

The split happens on the way IN to the floor and the report on the way OUT, so
no branch of the held-file logic learned that advisory files exist — which is
the property that keeps every held-file guarantee intact. An advisory figure is
never invented: with no coverage recorded the file reads "not measured", with a
recording but no row it reads "no coverage row", and a run carrying an
overstating hazard says its figures may read high. The same ``_first_matching_glob``
over ``_declared_in_project`` reads all three glob lists, so they cannot disagree
about what a pattern names. A glob matching nothing is not an error at gate
time; a configured list is instead an ACTIVE EXCEPTION row in ``doctor``
(``core.rules.coverage_advisory_exception``, one wording for both readers),
informational for the reason the parked-session row is — the list is a
deliberate phase state, and its removal is what ends the phase.

A fifth lever arms the same split a second way. A consuming project ruled
that a change never runs the whole suite or whole-scheme coverage: a weekly
sweep does, and files what it finds. ``methodology.gates.schedule`` puts
``coverage.meets_floor``, ``test.all_pass`` and ``build.passes`` on that
cadence (ADR-010; ADR-041 D2, whose ``targets`` matrix the sweep builds). A
scheduled floor makes every touched file advisory except those under
``schedule.held_paths``, which stay held and must be measured by a full run, so
``_split_advisory`` is still the one place a file is classed and each advisory
entry carries its reason — a glob, or the cadence. The two arms exclude each
other at load: under a cadence every file is already advisory, so a
``coverage_advisory_paths`` beside it would load and do nothing. A scheduled
``test.all_pass`` keeps its logic and judges the change's scoped run, because a
scoped red is a real red; what moves to the sweep is only the claim that the
WHOLE suite is green. ``sweep.no_full_run`` reports a full run made on a change
anyway, exactly at the CLI and, through the adapter's ``test_scope_of``, at the
hook. What holds the evidence is ``invariant sweep run`` (``core/sweep``,
``domains/sweep``): a held file under the floor at a sweep, and not under it at
the last one, is filed as a drop, judged by the floor's own policy. How old
that evidence is, is ``sweep.fresh``, injected beside each scheduled gate: it
warns on no sweep or one past ``cadence_days + grace_days`` and never blocks,
and the advisory verdict names the last sweep's figure and commit for each
file it reports.
