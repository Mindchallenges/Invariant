Ideas from IDEA_001
===================

.. idea:: The links pattern's TLD-like suffix rule drops a punycode IDN top-level domain
   :id: IDEA_001
   :status: done
   :area: core/privacy
   :severity: low
   :priority: low

   Found in review of BUG_044, not covered by its tests.

   The scheme arm's host test ends in ``\.[A-Za-z]{2,}`` followed by ``(?![A-Za-z0-9_-])``. A punycode internationalised top-level domain is alphanumeric and ends in a digit or a digit-bearing label, so the suffix rule cannot consume it and the end-of-host lookahead then rejects the partial match. A genuine web address in that form is therefore no longer a finding, where the pre-BUG_044 pattern did flag it.

   Measured: an address whose authority is a two-label name under a punycode top-level domain is not flagged by the scheme arm. The schemeless ``www.`` arm still flags the ``www.``-prefixed spelling of the same address, because that arm has no end-of-host lookahead, so the gap is confined to the scheme arm.

   Narrow, and strictly smaller than the false-positive flood BUG_044 removed, so it was not treated as a blocker on that change. A fix is a suffix alternative for the punycode form, plus a corpus member in the host-authority table of TestLinksNameANetworkHost so the class stays crossed against every scheme.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'Implemented in 7faaafa lineage (merged as cb3815b): punycode TLDs now flagged by links'
        forced: false
      - from: accepted
        to: in_progress
        reason: landed in cb3815b
        forced: false
      - from: in_progress
        to: done
        reason: shipped on main in cb3815b with a punycode corpus member in tests/test_privacy.py
        forced: false

.. idea:: A privacy scan reports nothing about what an exemption marker suppressed
   :id: IDEA_002
   :status: proposed
   :area: core/privacy
   :severity: low
   :priority: medium
   :slug: report-what-a-marker-suppressed
   :residue: REAL-CORPUS DATA POINT, from a consuming project (Heap), 2026-08-24, via BUG_053's reporter. The cost this entry predicts is already being paid and is measurable: to suppress FOUR false ip_addresses matches, that project added exemption markers that — because an exemption reaches to the end of its block (BUG_045) — make 58 lines across two files exempt from a BLOCKING gate. A 14:1 ratio of silenced lines to suppressed findings, and every one of those lines is a region where a real violation would now pass silently. The entry's argument was that a reader of the VERDICT cannot see what a marker set aside\; this measurement adds that a reader of the DIFF cannot easily see it either once the markers are numerous, which weakens BUG_045's structural answer — the reach is two blocks, so a file-wide exemption is a diff full of markers — exactly where it was strongest. Note the ratio is a property of markup with long blocks, reST with 20-line paragraphs, rather than of the exemption design, so read it as an upper bound rather than as typical. The four findings it was spent on are BUG_053's.

   Deferred out of BUG_045 deliberately, so that the scope change and a new
   reporting surface were not one diff.

   ``scan_text`` drops an exempted line before any pattern runs, so nothing
   downstream can tell "this text is clean" from "this text has three findings
   behind two markers". The verdict ``privacy.clean`` prints, and ``invariant privacy scan``'s output, are identical in both cases.

   That is the shape this repository already refuses elsewhere. ``overview.md`` says
   it of the coverage levers: *an exclusion nobody can see is indistinguishable
   from a gate that did not run*, and both ``coverage_exclude`` and
   ``coverage_baseline`` name what they set aside in the verdict for exactly that
   reason. The privacy exemption is the same kind of lever and does not.

   BUG_045's answer to the abuse case is structural — the reach is two blocks, so
   a file-wide exemption is a diff full of markers. That holds, and it only helps
   a reader who is looking at the diff. A reader looking at the *verdict* still
   sees nothing.

   Sketch: collect exempted findings alongside the reported ones rather than
   skipping the line before matching, and have the scan and the verdict end with a
   count — "N match(es) suppressed by M marker(s)" — with the detail available
   behind the existing ``--reveal``/``--verbose`` flags. Redaction rules apply
   unchanged: a suppressed match is still a match and must not be quoted by
   default. The cost to watch is the return type: ``scan_text`` returns a plain list
   today and several callers unpack it, so the count wants its own accessor rather
   than a widened tuple.

.. idea:: A stand-down switch — one temporary, reversible way to hold every gate
   :id: IDEA_003
   :status: done
   :area: core/rules
   :severity: medium
   :priority: high
   :slug: stand-down-switch

   **The want.** One switch that holds every gate, reversibly, without editing
   project policy. Today the smallest expression of "stand down while I do
   something unusual" is either a manifest edit the operator has to remember to
   revert, or ``INVARIANT_DISABLE`` with all twenty-four rule ids spelled out by
   hand.

   **Why the existing routes do not cover it.**

   - The ``loose`` profile is not off. It still blocks
     ``session.no_edit_in_main_checkout`` and ``privacy.clean``, deliberately and
     correctly — it is an observation mode, not a stand-down.
   - ``INVARIANT_DISABLE`` takes a comma-separated list of exact ids. There is no
     wildcard, no ``all``, and a mistyped id is silently ignored
     (:need:`BUG_050 <BUG_050>`).
   - An environment variable does not reach a hook mid-session anyway: the hook
     subprocess inherits what the host was launched with.
   - Editing ``enforcement.rules`` works and is permanent by construction. A
     temporary policy change that lives in the project's committed configuration
     is the wrong shape — it either gets committed by accident or gets forgotten
     and quietly becomes the project's real policy.

   **Shape.** ``invariant standdown --reason '<why>' [--until <event>]``, recorded on
   the session record where ``overrides`` already lives, so it is visible in
   ``session status`` and in the compliance report rather than being a silent hole.
   Every rule reports ``na("stood down — <reason>")`` while it holds. It ends at the
   end of the pipeline or the session, whichever the operator names, or at
   ``invariant standdown --clear``; the default should be the SHORTEST scope that is
   useful, because a stand-down nobody remembers to lift is indistinguishable from
   having uninstalled the tool.

   ``privacy.clean`` deserves an explicit decision rather than a default: it is the
   one gate whose failure cannot be undone after the fact, and this library has
   already argued that case twice (both the ``loose`` profile and the README's
   opinions section keep it blocking). Either hold it out of the stand-down, or
   require it to be named — ``--include privacy.clean`` — so that going past it is
   a separate sentence the operator wrote.

   **Why this belongs to the founding position, not to convenience.** A tool that
   cannot be told to stand down for one task gets uninstalled during that task, and
   what returns afterwards is usually nothing. The README already argues the
   adjacent half: *"a gate that fights legitimate exceptions gets the whole tool
   switched off"*. A stand-down is the supported version of the thing an operator
   would otherwise improvise, and improvised it leaves no record, while this
   leaves one.

   **Effort.** Small-to-moderate. The delivery seam exists (``Level.OFF`` is already
   honoured in ``core/rules.evaluate`` before the rule body runs) and the storage
   seam exists (``Session.overrides``). The work is the scope/expiry semantics and
   making the state loud in ``build_context``, so that no turn passes without the
   agent and the operator being told enforcement is currently held.

   **Related.** :need:`BUG_049 <BUG_049>` is the per-call case; this is the
   per-interval one. They share a seam and could be built together, but they are
   not the same want: one is "let this call through", the other is "stop asking
   for the next while".

   **Provenance.** Raised by a review of the implementation against the project's
   founding position — the operator overrides temporarily or permanently, and only
   the permanent half is currently expressible. Reported 2026-08-20.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
      - from: accepted
        to: in_progress
        reason: null
        forced: false
      - from: in_progress
        to: done
        reason: null
        forced: false

.. idea:: invariant uninstall — a first-class way to remove what init installed
   :id: IDEA_004
   :status: done
   :area: hosts/claude_code
   :severity: low
   :priority: medium
   :slug: uninstall-command

   **The want.** ``invariant uninstall`` — remove the hook shims, unwire the entries
   this library added to the host settings, and say what is being left behind.

   **Why.** Adoption is one command. Withdrawal is hand surgery: delete each
   ``.claude/hooks/invariant-*.sh``, then hand-edit the JSON that ``_wire_settings``
   wrote — merged into the operator's own settings file, so it cannot simply be
   deleted — and know which entries were the library's. Miss one and the shim
   still fires; the shim then finds no ``invariant`` on PATH and exits silently by
   design, so the leftover is invisible until it is not. ``invariant doctor`` will
   report a half-removed install as broken and offer ``hooks install``, pushing back
   toward the state the operator was trying to leave.

   The right to stop using a tool is part of the operator's authority over their
   own project, and it is the part this library currently makes hardest. A tool
   that is easy to adopt and awkward to remove is asking for a trust it has not
   earned yet.

   **Shape.**

   ::

      invariant uninstall [--keep-manifest] [--keep-assets] [--dry-run]
        removes N hook shim(s) from .claude/hooks/
        removes N hook entr(ies) from .claude/settings.json  (yours are untouched)
        leaves  .claude/invariant.yaml           (--keep-manifest is the default)
        leaves  the state directory, with its N session records
        leaves  .claude/agents/*, docs/backlog/*, .claude/memory/*

   Two properties matter more than the command existing:

   - **It removes only what it wrote.** ``_wire_settings`` recognises its own entries
     by the shim path already; removal is the same match, and anything else in the
     settings file is left exactly as found. The same care ``_wire_settings`` takes
     with malformed JSON — refuse rather than overwrite — applies here.
   - **It never deletes the operator's data.** Sessions, work items, memories,
     architecture docs and the manifest survive by default, so uninstalling is not
     a decision about the backlog. ``--dry-run`` enumerates before anything moves.

   **Effort.** Small. The install side is one method and one settings writer; the
   inverse is symmetric and the identity test already exists.

   **Related.** :need:`IDEA_003 <IDEA_003>` is the reversible version of this and
   should be the recommended step before it — a stand-down that works is what makes
   uninstalling rare. :need:`BUG_049 <BUG_049>` is the same authority question at the
   level of a single call.

   **Provenance.** Raised by a review of the implementation against the project's
   founding position: the operator holds the authority, which includes the
   authority to leave. Reported 2026-08-20.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
      - from: accepted
        to: in_progress
        reason: null
        forced: false
      - from: in_progress
        to: done
        reason: null
        forced: false

.. idea:: StatsDomain.resolve does not know that a session name carries its id
   :id: IDEA_005
   :status: done
   :area: domains/stats
   :severity: low
   :priority: medium
   :residue: Shipped: the identifier rung, the three name rungs, and a refusal that lists candidates rather than taking the first hit. NOT shipped, and filed as IDEA_007: joining the earlier hosts on Session.hosts. That join is what makes several records share one name, which this resolver refuses with no selector able to separate them — so IDEA_007 must ship a per-host selector with it.

   **The want.** ``invariant stats show <bare-task-name>`` and ``invariant stats archive <bare-task-name>`` again, now that a session name is an address.

   **Why.** ``SessionDomain.start`` appends the session id to the task slug, so a
   record's ``session_name`` is ``add-widget-abcd1234`` rather than ``add-widget``.
   ``StatsDomain.resolve`` matches the selector against ``host_session_id``,
   ``session_id`` and ``session_name`` by **equality**, so the bare task name — the
   one thing a person actually remembers — no longer selects anything, and the
   refusal it produces names three spellings of which the reader has none to hand.

   **The shape of the fix.** ``domains/session`` already exports the predicate:
   ``name_matches(session_name, session_id, query)`` answers the name half of
   ``resolve_name``'s ladder (full name, bare slug, name prefix) without needing a
   live set to scan — which is the case here, because a telemetry record outlives
   the session that produced it. ``domains/stats -> domains/session`` is an arrow
   ``docs/architecture/overview.md`` already draws. Note that ``name_matches``
   flattens the ladder's precedence, so a selector matching several records still
   has to be disambiguated by the caller rather than resolved to the first hit.

   **Owed by.** Three tests are wrapped in a strict ``xfail`` naming this item:
   ``tests/test_stats_domain.py::TestArchiving::test_a_record_can_be_archived_by_its_invariant_session_name``,
   ``tests/test_cli_stats.py::TestShow::test_one_session_by_name``, and
   ``tests/test_cli_stats.py::TestArchive::test_archiving_promotes_a_record``.
   Delete the markers with the fix; the assertions must pass unchanged.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: increment 5 of the session-outlives-host series takes it
        forced: false
      - from: accepted
        to: in_progress
        reason: null
        forced: false
      - from: in_progress
        to: done
        reason: the three strict-xfail assertions pass unmarked and unmodified; resolve climbs resolve_name's ladder through name_rank
        forced: false

.. idea:: A fix line annotated in parentheses cannot be pasted into a shell
   :id: IDEA_006
   :status: done
   :area: core/rules, domains/stats
   :severity: low
   :priority: low
   :residue: The scan that holds this closed now covers domains/stats as well as core/rules and domains/session. cli/main.py is still unscanned, and its refusals use the aligned two-column form (invariant session list   shows what is registered here), which this rule would reject. Widening the scan there is a separate judgement about that form, not a leftover of this entry.

   **The want.** Every command a refusal names should survive being pasted into a
   shell exactly as printed.

   **What is there now.** Two annotation forms are in use for the prose that
   follows a command in a ``fixes`` line. The ``#`` form is a shell comment, so the
   whole line runs:

   ::

      invariant session plan done <n>     # it is finished

   The parenthetical form is not, and the shell reports a syntax error on it:

   ::

      invariant session teardown  (the normal end of a session)
      invariant pipeline test --phase {phase}  (records the failing run)

   A third shape is a command named in prose without its required argument —
   ``invariant stats archive``, which the parser refuses for a missing ``session``.

   **Found by.** ``tests/test_cli.py::TestEveryCommandARuleNamesCanBeRun``, which
   puts every command string in ``core/rules`` and ``domains/session`` through the
   real argument parser. It strips BOTH annotation forms before parsing, which is
   what lets it pass over these three — so the test that would catch a future one
   is already normalising the existing ones away.

   **Why it is an idea and not a bug.** Nobody is stopped: the command up to the
   annotation is correct, and a reader who deletes the parenthesis gets what they
   wanted. The cost is one paste that fails at the moment somebody is already
   blocked, which is exactly the audience a ``fixes`` line is written for.

   **The change.** Convert the two parenthetical annotations to ``#``, give
   ``stats archive`` its ``<session>`` placeholder, and drop the parenthesis-stripping
   from the test's normaliser so the form cannot come back. Out of scope for the
   increment that found it: that one is ``cli/main.py`` only, and these live in
   ``core/rules`` and ``domains/stats``.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'combined into IDEA_005''s increment: same refusal-message surface, three one-line edits'
        forced: false
      - from: accepted
        to: in_progress
        reason: null
        forced: false
      - from: in_progress
        to: done
        reason: two parenthetical annotations converted, stats archive given its <session>, and the test normaliser no longer strips parentheses
        forced: false

.. idea:: The stats join reads only the current host binding, so a resumed session's earlier records claim nothing is known
   :id: IDEA_007
   :status: proposed
   :area: domains/stats
   :severity: low
   :priority: medium
   :residue: DECISION 2026-10-20 (user-approved): The identity-only join — join earlier hosts for session_id/session_name only, states = None with a new DECLINED_* code naming the real cause, shipped with a per-host selector for StatsDomain.resolve. No per-host arithmetic split.

   **The want.** A stats record from a host session that drove a session EARLIER
   should be joined to that session, and its per-state breakdown should be that
   host's share rather than the session's whole spend.

   **Why it is not just a mapping.** ``StatsDomain._bindings`` builds
   ``{session.host_session_id: session}`` from the scalar CURRENT binding, so after
   a resume every earlier host's record joins to nothing and renders
   ``DECLINED_UNJOINED`` — which BUG_024 fixed into meaning "nothing is known about
   this host session". Here something IS known: ``Session.hosts`` records every
   earlier host, oldest first. A stated wrong cause is the failure BUG_024 warns
   is harder to catch than an absence, so the reason code is wrong today.

   **The naive fix is worse than the bug, and must not be applied.** Mapping every
   id in ``hosts`` to the session makes ``_join`` call ``_breakdown(session.id)`` for
   each of N records, and ``_breakdown`` sums across ALL of that session's
   pipelines. Each of the N records would then carry the session's full per-state
   spend, so the reported total multiplies by N. The record TOTALS are safe —
   ``record.stats`` is folded from that host's own transcript — the damage is
   confined to ``states``.

   **What a real fix needs, and does not have.** A per-host filter keyed on the
   ``usage_host`` recorded on every history row and pipeline entry is the obvious
   shape, and the data is not sufficient for it as recorded:

   1. **``elapsed`` has no host.** A row records seconds spent in the state just
      left; nothing says which host session was driving. Splitting durations by
      ``usage_host`` would attribute a duration by a key that describes a different
      field.
   2. **No per-host baseline.** ``breakdown`` subtracts consecutive watermarks with
      the PIPELINE's ``usage_at_start`` as the first earlier reading. A per-host
      slice's first row has no earlier reading of its own counter, so every
      resumed host loses its first state's spend, or the fix invents a baseline
      nothing records.
   3. **The boundary row belongs to the wrong host.** ``session resume`` run from a
      shell exporting no host id cannot see the new host — the rebind happens
      afterwards, in the host adapter's PostToolUse — so the ``resumed`` row's
      ``usage_host`` is the OLD host and its ``host`` extra is null. Filtering on
      ``usage_host`` assigns that row's interval to the previous host. Nothing is
      mis-measured today, because the following transition is declined by
      ``_incommensurable``'s host check exactly as a rebind should be; what is
      missing is an owner for the reading, which is precisely what this fix
      needs.
   4. **A second axis on ``states_partial``.** Today it means "some pipelines
      predate per-state attribution". A per-host split adds "some rows belong to
      no host", and one flag cannot carry both.

   **A third shape, cheaper than either, worth costing first.** Join the earlier
   hosts for IDENTITY only — ``session_id`` and ``session_name``, so the record stops
   claiming nothing is known — and set ``states = None`` with a new ``DECLINED_*``
   code naming the real cause: the per-state attribution is recorded against the
   session, and this record is one of several host sessions that drove it. That
   fixes the wrong cause without inventing arithmetic. It is not free: it makes
   several records share one name, which ``StatsDomain.resolve`` refuses as
   ambiguous with no selector that separates them (see the refusal it already
   prints), so it needs a per-host selector shipped with it, and the report's
   session table would show N rows under one name.

   **Deferred from IDEA_005 deliberately.** That increment taught ``resolve`` the
   name ladder. This is the telemetry arithmetic, which is a different seam, and
   folding it in would have smuggled a redesign of what a per-state figure MEANS
   into a change about how a record is addressed.

.. idea:: A handoff note is offered to every unbound greeting until it goes stale, even after a session acted on it
   :id: IDEA_008
   :status: done
   :area: domains/session, hosts/claude_code, cli/main
   :priority: medium
   :severity: medium
   :effort: S

   **The want.** A handoff note stops being offered once a session has acted on
   it. Today ``invariant session handoff`` records the note on ``Session.handoffs``,
   and while it is younger than ``session.plan_stale_days`` ``latest_handoff``
   surfaces it in EVERY unbound SessionStart greeting and every unbound
   ``invariant context`` in the project — including the greeting of the very host
   session that was launched to pick it up and has already started or resumed
   the work. ADR-005 (Consequences) names this as a deliberate follow-up; D5 made
   freshness the only expiry so that nothing had to run for an old note to stop
   showing, and that is the half this idea adds a second exit to.

   **Why it matters.** A note that keeps being offered after it was acted on is
   not neutral: an unrelated session opened in the main checkout within the stale
   window is told what to do next by a note whose work is already in flight in
   another session, and may start it a second time. The handoff is the documented
   last step after merge and teardown, so the window in which a stale-but-fresh
   note is wrong is most of its life.

   **Acceptance:**

   - After a handoff, the launched host session's first ``session start`` or
     ``session resume`` in this project marks the handoff its launcher token names
     consumed; the next unbound greeting and ``invariant context`` no longer show
     it.
   - A consumed handoff stays on ``Session.handoffs`` with when it was consumed and
     by which session/host — the record is history, not a queue to pop.
   - A handoff recorded AFTER the consuming start is still offered (consumption is
     per note, not "any start silences all handoffs").
   - An unconsumed note still expires by ``session.plan_stale_days`` exactly as
     today.
   - ``invariant session handoff --dismiss`` dismisses the latest fresh note
     without starting a session (for a handoff the user decided not to act on);
     it is recorded as dismissed, not claimed.

   **Decisions (user, 2026-10-20):**

   1. **Claim signal: a launcher env token.** The handoff launcher prefixes
      ``claude`` in the ``cd <main> && …`` line it types with an environment token,
      e.g. ``INVARIANT_HANDOFF=<session-id>:<at>``. Hook subprocesses inherit the
      environment the host was started with, so the first ``session start`` /
      ``session resume`` in that host reads the token and consumes EXACTLY that
      note, on the PostToolUse binding path. This keeps the write out of
      SessionStart (which state_model.md says must not write), does not depend
      on the host exposing its session name, and is safe with parallel sessions.
      A note launched by hand (no token) is cleared only by dismiss or by
      staleness. There is deliberately NO "any start/resume after ``at``"
      fallback.
   2. **Which note is consumed:** the one the token names — never "every fresh
      note".
   3. **Dismiss:** ``invariant session handoff --dismiss`` marks the latest fresh
      note consumed and records it as dismissed. Same command, not a new
      subcommand.
   4. **Storage:** the consumed marker lives on the ``handoffs`` entry — timestamp,
      consuming session/host, and how (``claimed`` or ``dismissed``). An entry
      without the key reads as unconsumed, preserving the BUG_061 no-migration /
      round-trip contract. The write to the old (possibly torn-down) session's
      record is a standstill-style event, not an edge, like the handoff itself.

   **Risks / open questions:**

   - None open — the four questions (claim signal, which note, storage contract,
     where the write happens) are resolved by the decisions above.

   **Affects:** the session domain's ``latest_handoff`` reader and the
   ``session start`` / ``session resume`` binding path; the SessionStart greeting and
   ``invariant context`` (docs/architecture/cli.md); the ``handoffs`` field and
   "Handing off: an event, not an edge" in docs/architecture/state_model.md;
   ADR-005 D5.

   **Why now / priority:** follow-up named in ADR-005's Consequences from the
   session that shipped ``session handoff``; medium value (every unbound greeting in
   the stale window, with a real risk of duplicated work), small-to-medium effort
   (one field, one write on the binding path, one filter on the reader, plus the
   claim-signal decision).

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
      - from: accepted
        to: in_progress
        reason: null
        forced: false
      - from: in_progress
        to: done
        reason: null
        forced: false
