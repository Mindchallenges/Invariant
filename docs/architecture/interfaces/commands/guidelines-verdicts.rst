invariant guidelines verdicts
=============================

::

   invariant guidelines verdict <rule-id> --status pass|fail|na
       [--cite <path> <first> <last>]... [--test <selector>]...
       [--na-condition <id>] [--note "<text>"]
   invariant guidelines verdicts submit <file.json>
       Answer a judgement guideline with a cited verdict (ADR-012 D5, A4
       increment 1). The first form is one verdict; the second is a JSON list
       of D5 objects, each {rule, status, citations: [{path, lines: [first,
       last]}], tests, na_condition, note}. An object may also carry ruleset
       and a citation's blob, and each must then equal what the engine
       records. The session is resolved by working directory, and both need a
       running pipeline.

       Checked by core.rules.plan_verdicts. The guidelines.verdicts_complete
       gate (A4 increment 3) reads the same facts and checks every recorded
       verdict again with the same predicates, the review role aside. A
       verdict is accepted only when every predicate holds:
         P1  the rule is a judgement guideline; it is judged against the
             ruleset the pipeline pinned (no pin, or a null one, takes the
             tree's). With the tree moved off the pin (DEC_ADR_012_B115), a
             rule the pin lacks is judged against the tree's ruleset and its
             record carries the tree's digest, a rule the pin holds unchanged
             is judged against the pin, and a rule the change edited is
             refused naming it and both digests; when the pinned rules cannot
             be read at the base, every rule is refused, naming why.
             "Unchanged" compares the rule's statement, applies_to (with
             exclude) and check only (ADR-037 ruling 11, DEC_ADR_037_D16): a
             ruling that moved only exceptions, ruled entries, severity or
             prose keeps the pin. Each verdict recorded against the pin while
             the tree's digest is another appends {rule, pin, tree, state} to
             evidence["pin_judgements"]. The turn hook names the same rules
             a verdict is refused on (core/verdicts.refused_on_pin), or says
             every other rule is judged against the pin. A
             changed file present in the tree falls under the
             rule's applies_to outside its path exceptions (a deleted file
             does not count); the state carries the review role, or is the
             pipeline's landing state while the session has not merged
             (ADR-046 D17: the base branch may have come in since), and the
             rule's phases name review, landing or always. The pinned rules
             are read at the merge base, else where the branch stood before
             one of its syncs.
         P2  a pass or fail rests on the evidence the rule's `evidence` names:
             citation, test, either or both. A kind it does not name is
             refused, not ignored.
         P3  each citation is spelled project-relative and names a UTF-8 text
             file the change touched, present in the tree (any touched file,
             under applies_to or not), with 1 <= first <= last <= its line
             count. For scope: diff, one cited range meets a line the change
             added (git, from the merge base to the working tree). No base,
             no merge base, or lines git cannot give: unanswerable, refused.
         P4  each test is a selector equal to an entry of `selectors` on a
             run `pipeline test` recorded in this pipeline. A full run never
             vouches for a named test. For a pass, the latest run naming it
             passed and was not read as red.
         P5  an na names one of the rule's declared conditions with
             --na-condition, and carries no citations and no tests. A claim
             is the agent's pick, recorded for audit. A mechanical condition
             is the engine's to answer: the na is accepted only when the
             engine finds it true over the change, and refused, naming the
             file and line or why it cannot answer, when it is false or
             unanswerable. An na on an `owner: user` rule is refused
             whatever condition it names (ADR-032 D7, increment 2): only the
             user excepts such a rule, and only the engine's mechanical
             conditions answer it N/A, which the gate reads on its own.
         P6  the note is at most guidelines.verdicts.note_max_chars characters
             (default 280), and the privacy scan finds nothing in it, whatever
             privacy.scope says. A note may not carry the exemption marker.
         P7  a pass or an na on a rule the user overturned is judged over a
             change that differs from the one overturned (ADR-040 ruling 13,
             DEC_ADR_040_B203): the files the change touches, by content,
             compared with the change the overturned verdict was judged over
             and with the change as it stood at the overturn. A commit, or an
             edit made and reverted, is no difference. A change that cannot
             be read is refused too. A fail is recorded, and clears nothing.
       Each record keeps the digest of the change it was judged over, as
       change, the engine's key.

       Refused (exit 1, nothing recorded): any failed predicate, named per
       entry with its fix ("entry 2 (data.tested): P2: ..."); no session, no
       running pipeline, no ruleset configured, a ruleset that does not load;
       a file that cannot be read or is not JSON, not a list, or empty; a
       shape the schema does not have (an unknown key, a line that is not an
       integer); one rule answered twice. A bulk submission with any invalid
       entry records none of them (DN-11).

       Under --json a refusal still prints a document (A4 increment 7):
       {recorded: [], refused: [{entry, rule, predicate, problem}]}, one
       object per line of the refusal, in its order. predicate is one of
       core/verdicts.PREDICATES: P1 to P7, shape for a shape problem, pipeline
       for a refusal of the whole with nothing to check against (no session,
       no running pipeline, no ruleset, a ruleset that does not load, a
       pipeline that moved), and submission for a file that cannot be read or
       is not JSON. entry counts from 1 and is null, with rule, for a problem
       of the whole; rule is null for an entry that names none. problem is the
       line the text form prints. A host, a script or the conformance harness
       reads which predicate failed from here, never from the prose. The exit
       is still 1.

       Accepted verdicts are appended to the pipeline's evidence["verdicts"]
       (state_model.md), each with its citations' blobs (the cited file's
       digest in the tree), the pinned ruleset digest, the state and surface
       "cli", the submission's token, and no clock time. Nothing is written
       into the tree. The text's first line is "recorded N verdicts (ruleset
       <digest>, state <state>, token <hex>)". --json carries recorded (the
       records), ruleset, state and token. After the records the text ends
       with the oversight paragraph's verdicts line (ADR-040 D2,
       `core/guidelines.OVERSIGHT_ON_SUBMIT`), and --json carries it as
       oversight; guidelines.injection.oversight: false leaves both out
       (oversight null).

       The token is 32 random hex digits, one per accepted submission, on
       every record it wrote (A4 increment 8). It is the engine's: an object
       naming token, like one naming agent, model, state or surface, is refused
       as an unknown key. Its only reader is the host. A host that can name the
       agent acting in the call (Claude Code's agent_type, on a subagent's
       own shell calls) reads the token out of this output after the command
       returns and stamps that agent on the records, once. A main-loop call
       is not stamped. The same stamp carries the model that agent's own
       transcript shows, when it can be read (A7.3), and a submission naming
       model is refused as an unknown key too. No gate reads the agent, the
       model or the token (ADR-012 DN-12); pipeline status --json prints them.

   invariant guidelines verdicts propose
       Retired (ADR-040 ruling 10, DEC_ADR_040_D10, increment 5,
       DEC_ADR_040_I5), with no alias or shim: the parser no longer knows
       it, so it is refused as any unknown command is (exit 2). It filed a
       review's verdicts as one signing request for the owner to sign on the
       oracle page (ADR-037 rulings 12 to 14, DEC_ADR_037_D17), the exception
       route since ruling 15 (DEC_ADR_037_D21); no template had run it since
       ADR-040 increment 1 (DEC_ADR_040_D5). Verdicts are recorded with
       `verdicts submit` above, and the user oversees them after the fact on
       the oracle page's Reviews screen (DEC_ADR_040_D8, DEC_ADR_043_D5), overturning any
       with `verdicts overturn` (DEC_ADR_040_D9). Its retirement closed
       BUG_183: no command left carries the shared --id without resolving a
       session.

   invariant guidelines verdicts show
       Show what guidelines.verdicts_complete sees over the change in hand
       (ADR-012 D5, A4 increment 4), for the session resolved by working
       directory, in any state. It writes nothing. The command and the gate
       ask one read, core.rules.read_standings, and the gate's verdict is
       core.rules.standings_verdict over that read, so the two cannot
       disagree.

       One line per judgement guideline the change owes a verdict, in ruleset
       order, led by its standing:
         current  the latest verdict still holds: "pass", or "fail at blocker"
                  or "fail at warn";
         stale    the latest verdict no longer holds, naming every predicate it
                  now fails and its fix. A cited file edited after the verdict
                  names both blobs and asks for the rule again;
         missing  no verdict;
         engine   answered by a mechanical N/A condition the engine finds true,
                  with its reason, and "the pass (or fail) recorded on it is
                  set aside" when one was;
         overturned  the user overturned a verdict on it, with the note, and
                  no pass or na over a changed change has answered that yet,
                  in this pipeline or an abandoned one before it.
       A missing, stale or failing rule a live grant passes (A4 increment 5)
       keeps its standing and adds "passed by override, granted with
       `invariant override <rule>` (reason: ...)"; it does not block. An
       overturned rule is passed only by a grant given over that overturn
       (DEC_ADR_040_B203).
       Then, under "recorded on guidelines the change no longer owes:", each
       rule with a recorded verdict that is not owed now: the latest status,
       how many were recorded, and why it is not owed (core/verdicts.not_owed,
       the reading owed asks: no changed file meets its applies_to, its phases
       name neither review, landing nor always, it is not a judgement
       guideline, or it is gone from the ruleset). Then, under "grants on
       judgement guidelines that pass nothing here:", each live grant naming a
       judgement guideline that passed nothing, and why: its latest verdict
       holds, the engine answers it, the change does not owe it a verdict, or
       the user overturned the verdict and the grant was not given over that
       overturn.
       Last, the gate's own line, rendered as a gate prints, with its "try:"
       fixes.

       Exits 0 whenever it can show the standings, whatever the gate would
       say, as `pipeline gates` does; `invariant check
       guidelines.verdicts_complete` is the gate's own exit. With no ruleset
       configured, or no running pipeline, it says no verdict is owed and
       exits 0, where the gate is N/A. Refused (exit 1), naming the gate's
       message and its "try:" fixes: no session; a ruleset that does not
       load; a changed set that cannot be established.

       --json carries status (standings, no-ruleset or no-pipeline), ruleset
       (the digest verdicts are judged against), state, owed (each {rule,
       severity, standing, status, reason, problems: [{predicate, message,
       fix}], set_aside, blocks, warns, override, overridden}), not_owed (each
       {rule, status, recorded, reason}), unused_grants (each {rule, reason,
       why}) and gate (the verdict payload). override is the reason of the
       grant that passes the rule, or null. It never reads or shows the acting
       agent (DN-12), and it never spends a grant. A rule the user overturned
       stands overturned (ADR-040 increment 4), its status fail and its
       reason the user's note.

   invariant guidelines verdicts overturn <session> <rule> --note "<text>" [--json]
       Built (ADR-040 D9, ruling 6, increment 4; DEC_ADR_040_I4). The user's
       overturn of the latest verdict recorded on <rule> in <session>, in the
       project the working directory resolves (the oracle page runs it in
       the project's main checkout, as the Chain screen's queue actions run).
       The session is named by its id and read from the project's state
       root, a torn-down one included. No passkey: it only tightens. The
       note is one line of 1 to 280 characters once its ends are trimmed,
       and the privacy scan finds nothing in it, whatever privacy.scope says.
       What the rule is then owed is a changed change and a new pass or na
       (ADR-040 ruling 13).

       Which verdict: the latest on the rule, before the merge in the
       running pipeline, after it in every pipeline of the session (the
       completed first, in the order recorded). Its status must be pass or
       na; a fail is not overturned (it only tightens), nor is the user's
       overturn already recorded, except one that carries no change to
       compare with, which nothing else can clear.

       Before the merge (the session's history never reached merged, and it
       is neither abandoned nor torn down) the user's fail is appended to the
       running pipeline's evidence["verdicts"] in the state the pipeline is
       in: the overturned verdict's citations, with their blobs, its tests
       and ruleset, status fail, the note, surface cli, overturned, the
       status it overturned, and change, the digest of the session's change
       as it stands (engine-only keys a submission may not carry).
       guidelines.blocking_verdicts then holds the landing whatever the
       rule's severity, until the change differs from what was overturned and
       a pass or na on the rule is recorded over it; a fail the session
       records does not clear it, and a new pipeline in the session does not
       drop it (ADR-040 ruling 13). No override the session holds or grants
       itself passes it (DEC_ADR_040_B203; see `override`). The text is
       "recorded the user's fail on <rule> in session <id> (state <state>);
       guidelines.blocking_verdicts holds its landing until the change
       differs from the one overturned and the rule passes again", and, where
       the change could not be read, "the change could not be read, so
       nothing clears this overturn until you make it again".

       After the landing an idea item is filed, titled "Overturned verdict:
       <rule> on <commit>" (the landed commit's first 12 characters, else
       "on session <id>"), its body the note, the overturned verdict and the
       session, and queued auto at position 1, added by user, its brief one
       line naming the rule, the commit, the note and the route by the
       rule's fix kind. The item and the entry are written as `item new` and
       `queue add` write them, each committed where the project commits such
       writes. The text is "filed <item> "<title>" and queued it as <entry>
       at the head of the queue".

       --json carries route (recorded or filed), session, rule, overturned
       (the status overturned), state, record, item, entry and title, each
       null where the route has none.

       Refused (exit 1, nothing written): a note empty, over 280 characters,
       of more than one line or with a privacy finding; no such session; no
       verdict on the rule; a latest verdict that is a fail or the user's
       overturn already; before the merge, no running pipeline, or one in a
       terminal state ("overturn it once it has landed"); a session that
       ended without a merge ("it never landed"); after the landing, an
       open item of the same title (overturned already, named).
