invariant queue
===============

::

   invariant queue add [REF] [--brief "<line>" | --brief-file F] [--at N | --next | --after Q<n>] [--priority high|medium|low] [--tier N] [--propose] [--serves ITEM] [--increment REF] [--parts PART]... [--unknown --why "<line>"] [--waits-on REF]... [--retry-of Q<n>] [--methodology LANE] [--model MODEL] [--effort LEVEL] [--sign] [--by NAME] [--project <name|key|root>] [--id <id>] [--json]
       Put work on the project's queue: a session's entry by rank, a user's
       at the end, or either at position N (counting from 1). REF is a work item id, which must name an item in no terminal
       state of its machine, or any other one-line label (at most 200
       characters), taken as is. A REF a queued or started entry already holds
       is refused. --brief is the next session's first prompt: one line, at
       most 2000 characters. REF and --brief are vetted as a handoff note is
       and refused (exit 1) on a privacy finding. The entry's added_by is the
       session the call resolves (--id, INVARIANT_SESSION_ID, or a session the
       call proves), else `user`. --propose makes the entry one the oracle only
       offers and never starts on its own (`oracle chain start` does; ADR-027
       ruling 9). It is the user's alone: no engine path, agent or default
       brief passes it (ADR-027 ruling 24). --project queues in another registered project, matched as
       `oracle projects remove` matches, from wherever the command runs; the
       adder is then `user` when no session here can be resolved. --serves
       names the open work item the entry serves (ADR-027 ruling 18): the
       backlog mirror skips that item while the entry is queued or started.
       --increment names the decision record's increment the entry carries,
       <record id>#<increment> (ADR-031 increment 7, DEC_ADR_031_D20); any
       other shape is refused (exit 2). --waits-on names what the entry waits
       on (ADR-027 ruling 22, DEC_ADR_027_D63, D67): an entry id (Q<n>) or a
       work item id, repeatable and each comma-separated, a range such as
       Q215-Q219 expanded to the entries the queue holds between the two
       (printed). An entry whose ref is a work item is stored as that item
       (said). Refused (exit 2), writing nothing: an entry the queue does not
       hold (a range endpoint too), a work item id that names no item, any
       other text, and a dependency that can already never finish (a failed
       entry with no retry left, a dropped, wont_fix or not_reproducible
       item). A dependency already finished is accepted and said. The chain
       passes the entry over until every dependency is finished.
       --retry-of Q<n> adds a retry of failed entry Q<n> (ADR-027 ruling 23,
       DEC_ADR_027_D77), checked under the queue's lock: refused (exit 2),
       writing nothing, unless Q<n> is failed, its ref is REF, and no queued
       or started retry of that work is on the queue. The entry's retry_of is
       the first entry of the work (Q<n>'s own retry_of, else Q<n>), as the
       chain's retry stores it, so a triage brief and a wait find it; with no
       --brief it takes Q<n>'s brief, with no --waits-on its waits, and its
       mode; with no --model, its model (never its signature), and with no
       --effort its effort.
       --model names the model the entry's window runs on, one word of the
       host's own text (ADR-037 rulings 16 to 19, DEC_ADR_037_D22,
       DEC_ADR_037_D23); with none the window takes host.window_model as
       before. A model that is blank, holds a space or starts with '-', or
       one the forbidden-model list holds, is refused (exit 2). The model
       line is the user config's signing.minimum_model on its
       signing.model_ladder, each else the host adapter's (Claude Code:
       fable on haiku < sonnet < opus < fable); a model is placed on the
       ladder as a forbidden model is matched, ignoring case, and one on no
       rung counts as at or above the minimum. An entry at or above the line
       needs the user's signature, at a terminal too: every check that
       writes nothing runs first, then the add files a signing request (the
       command "queue add", the shown lines, "Add this entry on <model>?",
       the add's own arguments as the payload), announces it and waits up to
       signing.wait_minutes, as a ruling's signed route does (DEC_ADR_037_D1;
       --by names the signer, else the only one). Signed, the entry is
       written with its model and signed: {by, request, record}, and is an
       ordinary entry from then on. Refused, exit 1, nothing written: no
       signer registered (naming guidelines signer list), not signed in the
       wait ("not signed yet", naming the request: run the same command
       again once it is signed), a signature that does not verify, several
       signers and no --by; under --json {"written": false, "refused",
       "request", "signed": null}. Declined on the oracle page (ADR-037
       rulings 28 and 31, DEC_ADR_037_D31): exit 1, nothing written,
       refused "declined" with declined: {note, route}
       (route null here: a model has no other way), its text "declined on the
       oracle page: <note>. Nothing was written."; the same command
       answers so again at once until the request expires (24 h). Adding
       the entry with no --model, on the default model, is the queuing
       session's own next step. A model below the line needs nothing.
       --effort names how long the agent thinks before it acts, one of the
       host's own levels (DEC_ADR_045_I18B); with none the window takes
       host.window_effort. One the host does not know is refused (exit 2),
       naming its levels; a host with no adapter has none, so every effort is
       refused there. No effort asks for a signature by itself.
       --sign has the model and the effort signed though the model line
       would not ask, with the same exits; with neither named it is refused
       (exit 2). What is signed is then what the launch holds the entry to.
       A session's entry with no --at is placed by rank (ADR-031 ruling 9,
       DEC_ADR_031_D10, DEC_ADR_031_I3): before the first queued ranked entry
       (added_by `backlog`, or placed by rank) that ranks after it by
       core/queue.rank_key, else at the end; hand-queued, the oracle's and
       started, done or failed entries are never moved or ranked against. A
       work item ranks by its priority, tier and id (a bug after the ideas of
       its priority, DEC_ADR_045_I24B) in the main checkout's
       backlog (or the store); one the main checkout does not hold yet ranks
       by --tier and --priority, else last. A free label from a session must
       name --priority (refused, exit 2, without it, --at or not) and ranks as
       an item of that priority, its tier --tier, else its --serves item's,
       else none (after the tiered items of its priority); a label ties with nothing and
       goes behind the entries of its own tier and priority. The entry
       keeps `rank: {tier, priority}` and `placed: rank`, and the mirror
       places later items around it. --at from a session places exactly
       (a hand-placed entry, its rank kept). A user's add (no session)
       appends; --priority or --tier there is refused (exit 2). The text
       says how the entry was placed, and the lines --waits-on's check said
       (a range expanded, an entry stored as its item, a dependency finished
       already). Every refusal writes nothing. JSON: {"entry", "told",
       "path", "next", "entries"}.
       --parts and --unknown --why say what the work changes: see `queue
       parts` below, which says it later.

A task in the user's own words, and its own route (:need:`DEC_ADR_045_I26C`)::

       --brief-file F (- is stdin) is the user's own words, at most 2000
       characters, line breaks kept, vetted as a brief is. The entry is marked
       `words`, and the first prompt is the project's oracle.chain.prompt with
       the words after it (Functions, "A task is added"). REF may be left out:
       it is then their first sentence, cut to 80 characters, with a number
       where an open entry has it, or "A task of your own" where that names a
       file, a command or an id. The very same words as an open entry's are
       refused (exit 2). --brief beside it is refused (exit 2), and so is no
       REF without it.
       --next puts the entry before the first queued one; --after Q<n> right
       behind that entry, which it then waits on, as --waits-on would have
       it: one that is done or failed or not on the queue is refused (exit 2).
       Both are found under the queue's lock. Two of --at, --next and --after
       are refused (exit 2).
       --methodology is the route the entry's pipeline runs on, one the
       project can load (else exit 2); with none it is methodology.pipeline.
       One with fewer checkpoints than that is written only with the user's
       yes, asked before anything is written: with --sign the passkey, in the
       one signature that covers the words, the place, the route, the model and
       the effort; else at a terminal a [y/N] with the warning of "Usual
       route", kept as confirmed: {"by": NAME}, --by or the login's name. With
       nobody at a terminal and no --sign it is refused (exit 1): "this route
       has 2 checkpoints fewer than the project's own, so it needs the user's
       yes: --sign". Where the model is signed anyway, that signature is for
       the route as well. A retry has the failed entry's
       route and, with the same words, its yes: other words are asked about anew.
       With --sign, a route alone is enough to sign. The signed plan has the
       `warning` of a route with fewer checkpoints where it has one, for add,
       retry, model and a continuation alike. Another model or effort
       for an entry whose route is signed asks for the signature again, a
       smaller one too, since one signature covers them all; a typed yes
       stays. Words with a NUL character are refused (exit 2). What the
       entry waits on is checked before the user is asked, and under the
       lock again.
       JSON gains "written": true; refused, {"written": false, "refused",
       "request", "signed"} as for a model.

Read and change the queue
-------------------------

::

   invariant queue list [--project <name|key|root>] [--json]
       The queue, in order: position, id, state, ref, who added it, and the
       brief; a proposed entry is marked [proposed], and one serving an item
       (serves ITEM), one a session placed by rank (by rank), one the user
       moved up (by hand), one that
       waits (waits on Q215, IDEA_081: every id stored), a retry (retry of
       Q<n>) and a triage (triage of Q<n>). JSON:
       {"path", "next", "entries": [{"id", "ref", "added_by", "state",
       "brief", "session", "reason", "mode", "triage_of", "retry_of",
       "serves", "blind", "rank", "placed", "increment", "waits_on",
       "resumes", "model", "effort", "methodology", "words", "confirmed",
       "signed", "put_off"}], "dismissed": [item]}, an unset key
       left out, "dismissed" while there is none; an entry naming an increment shows (increment REF), and a
       session's continuation (resumes <session>) (ADR-038 increment 1); an
       entry in a loop of waits standing on the queue is marked [in a loop],
       and the list ends with one "error: a loop holds Q1, Q2, Q3: Q1 → Q2
       carried by Q3 → Q1; drop Q1's wait on Q2: invariant queue wait-on Q1
       --clear" line per loop; JSON adds "loops": [{"entries", "loop",
       "drop", "command"}] (ADR-027 ruling 25, DEC_ADR_027_D81); still exit 0; an
       entry naming a model (model MODEL) or an effort (effort LEVEL), with
       ", signed by NAME" when it carries a signature; an entry that said what it
       changes (parts src/app/, thing:simulator), or (parts not known: WHY),
       and with which entries it was joined (with Q7 Parts). While a batch is
       on, a queued entry of it has a line below it saying why it does not
       run yet, as `oracle chain status` does; JSON adds "beside".
       JSON has them as "parts", a list, and "looked", the reason.
   invariant queue unwait Q<n>... [--on REF] [--if-unchanged DIGEST] [--json]
       Let queued entries start without what they wait on (ADR-045 I7): each
       drops its wait on REF, or every wait of its own without --on. All or
       none: an entry that is not queued, or has no such wait, refuses the edit
       (exit 2). Nothing starts by it. JSON: {"unwaited": [...], "path",
       "next", "entries"}.
   invariant queue retry Q<n> [--by NAME] [--if-unchanged DIGEST] [--id <id>] [--json]
       Queue failed entry Q<n>'s work once more (ADR-045 I7), with its ref,
       first prompt, model, effort, item, increment, continued session and the entries
       joined into it. It stands
       where the first entry that waits on the failed one stands, else first,
       and what waited on the failed one waits on it. Refused (exit 2) while
       another entry has the work, or its item is closed. A model that needs
       the user's signature is signed again (--by names the signer), its plan
       naming the entries joined into it; an effort is not asked about again.
       Added by the session the call resolves, as `queue add` is, else user. JSON:
       {"entry", "path", "next", "entries"}.

       --if-unchanged, on these two, `remove`, `done`, `put-off` and `dismiss`, names the queue as
       it was when the edit was asked about: another one refuses the edit,
       writing nothing. The app's confirmed actions pass it.
   invariant queue remove (Q<n>... | --retry-of Q<n>) [--if-queued-at N | --if-unchanged DIGEST] [--json]
       Take the entries off the queue; an id is never issued again. Several at
       once may wait on each other; the edit is refused while an entry that
       would stay waits on one of them.
       --retry-of Q<n> names the entry by the failed one it retries (ADR-027
       ruling 23, DEC_ADR_027_D77): the newest queued or started retry of
       Q<n>'s work minted after it, refused (exit 2) when there is none; the
       triage brief names this form, so it survives any edit of the queue.
       Ids and --retry-of are exclusive.
       --if-queued-at N, with one id, refuses (exit 2), writing nothing, unless the entry is
       still queued at position N, checked under the queue's lock: the phone's
       confirmed remove (ADR-027 increment 3, DEC_ADR_027_D33). An entry a
       queued entry waits on is refused (exit 2), naming the waiters
       (DEC_ADR_027_D67): clear their waits with `queue wait-on` first.
       JSON: {"removed" (one entry, or a list of several), "path", "next",
       "entries"}.
   invariant queue accept ID [--if-queued-at N] [--json]
       Built (ADR-043 increment 5, ruling 6, DEC_ADR_043_D9,
       DEC_ADR_043_I5). Turn queued entry ID, of the propose mode (add
       --propose), into an ordinary entry where it stands: its mode is
       cleared, and its position, brief, waits, serves, model, effort and
       their signature are kept. The chain then runs it in its turn. Refused (exit
       2), writing nothing: an entry the queue does not hold, one that is not
       queued, one of no propose mode ("ID is not a proposal"), and with
       --if-queued-at N one no longer queued at position N, checked under the
       queue's lock: the phone's confirmed Add to queue…. The plan page is
       rendered again and the write committed as every edit's. JSON:
       {"accepted", "path", "next", "entries"}.
   invariant queue put-off ID (--until YYYY-MM-DD | --no-day | --clear) [--if-unchanged DIGEST] [--json]
       Put suggestion ID off (DEC_ADR_045_B287): it is not counted until that day, which must be to
       come, or with --no-day until it is looked for. --clear brings it back. Nothing starts by it. A
       suggestion is a queued entry of the propose mode, or one the project's chain setting offers; any
       other, and a --clear of one not put off, is refused (exit 2). `queue list` shows "(put off until
       2027-01-07)" or "(put off)". JSON: {"entry", "path", "next", "entries"}.
   invariant queue dismiss Q<n>... [--if-unchanged DIGEST] [--json]
       Take suggestions off the queue, and let what waits for them go on without: each entry left
       no longer waits on one, by its id, its work item, or a finished entry that left its rest to it
       (DEC_ADR_045_B287). One edit, all or none; anything but a suggestion is refused (exit 2). Neither the mirror
       nor the backlog's fallback takes up its work item while that is open; `queue add <item>` and
       `oracle chain start --item` do, and end it. `queue list` ends with "dismissed: IDEA_5". JSON: {"dismissed", "unwaited", "path", "next", "entries"}.
   invariant queue prune --triage [--project <name|key|root>] [--json]
       Built (ADR-038 increment 1, ruling 5, DEC_ADR_038_D3). The user's
       one-time cleanup of the triage entries ruling 9 queued: every entry
       with triage_of set, in any state, is removed, its id never issued
       again; one a queued entry waits on is kept and named. Nothing runs
       it on its own. --triage is required: it is the only kind pruned.
       Exit 0, "nothing to prune" when there is none. JSON: {"removed":
       [{"entry", "ref"}], "kept": [{"entry", "ref", "waiters"}], "path",
       "next", "entries"}.
   invariant queue done ID --reason "<ruling>" [--if-unchanged DIGEST] [--project <name|key|root>] [--json]
       Close queued or started entry ID as done by the user's ruling
       (ADR-027 ruling 23, DEC_ADR_027_D76): its reason is "done by the
       user's ruling: <ruling>" (one line, vetted as a brief is). No failed
       mark, no triage and no retry. A started entry the oracle's chain
       follows also leaves the chain ledger: the start is recorded done with
       the ruling and its session is released (it no longer holds the
       project); its window is left open. Refused (exit 2), writing nothing,
       for an entry already done or failed, or one the queue does not hold.
       JSON: {"done", "dropped", "path", "next", "entries"}, "dropped" the
       chain start let go, or null.
   invariant queue move ID --to N [--if-queued-at P] [--json]
       Put entry ID at position N, counting from 1. --if-queued-at P refuses
       (exit 2), writing nothing, unless the entry is still queued at
       position P. An entry that goes up is marked `placed: hand`, and no
       new item is put before it; one that goes down loses the mark
       (DEC_ADR_045_I24B). JSON: {"path", "next", "entries"}.
   invariant queue increment ID (REF | --clear) [--json]
       Built (ADR-031 increment 7, DEC_ADR_031_D20). Say which decision
       record's increment entry ID carries, as <record id>#<increment> (for
       example DEC_ADR_035#2), or --clear it; naming both, or neither, or a
       reference of another shape, is refused (exit 2). An entry that carries
       several names the run, DEC_ADR_045#2-3 (DEC_ADR_031_D22).
       `docs.increments_carried` reads it. JSON: {"entry"}.
   invariant queue model ID [MODEL | --clear] [--effort LEVEL | --clear-effort] [--by NAME] [--sign] [--if-unchanged DIGEST] [--project <name|key|root>] [--json]
       Change what queued entry ID runs on (DEC_ADR_037_D24,
       DEC_ADR_045_I18B): its model to MODEL, or with --clear to the
       project's own; its effort to LEVEL, or with --clear-effort to the
       project's own. What is not named stays as it is.
       It is signed exactly as queue add --model is (the command "queue
       model") where the model the entry would have is at or above the
       model line, and with --sign also below it. The payload names what
       holds then: {entry, ref, brief, model}, "effort" where there is one,
       and "joined" where other entries were joined into it, whose references
       the shown lines name too. Signed, the entry's model, effort and
       signed are replaced; where nothing is asked it is written at once and
       any signature the entry carried is dropped. Once the signature is
       there and before it is spent, the entry's reference, brief, model,
       effort and joined entries must be what was signed, and it must still be
       queued; the rest of the queue may have changed. An entry that is not is
       refused with exit 1: "refused" says why, "request" names the request, and
       the signature stays unspent. One that changes between that look and the
       write is refused under the queue's lock, exit 2.
       Refused (exit 2), writing nothing: nothing named; a model with
       --clear, or an effort with --clear-effort; a model --model refuses or
       an effort --effort does; an entry that is not queued; a queue other
       than the one --if-unchanged names; --sign where neither a model nor an
       effort is left to sign, --clear on an entry with nothing of its own
       among them; a change that changes nothing. That is judged by what would
       run: a value named again is a change where its signature does not hold
       any more, or where --sign asks for one it does not have.
       Not signed yet, declined, or no signer: exit 1, as queue add has it.
       A run of the oracle's own page (INVARIANT_SETTING_RUN) gives its
       request its number, and nobody is notified of it.
       JSON: {"entry", "written": true}.
   invariant queue parts ID (PART... | --unknown --why "<line>" | --clear) [--json]
       Built (ADR-046 increment 3, DEC_ADR_046_D2). Say what the work of
       queued entry ID changes, so that a later batch can tell which entries
       may run beside each other. PART... replaces the whole list. Each is
       one of these, separated by blanks or commas, relative to the project:
         src/app/store.py       a file, there already or not
         src/app/reports/       a folder and all in it
         src/app/report_*.py    every file the pattern could name
         thing:simulator        something only one task can use at a time
       --unknown --why says that nobody can tell, as for work that changes
       everything; the reason is kept. --clear forgets both. Naming more than
       one of the three, or none, --unknown without --why, or --why without
       --unknown, is refused (exit 2), as is an entry that is not queued.
       A part is refused (exit 2) when it is empty, absolute or outside the
       project, or could be any file of it, and when no file can be meant: a
       backslash, half a pair of braces, a colon after anything but `thing`,
       a `..` after a wildcard, a thing that is not one word. A part or a
       reason that carries private content is refused as a brief is (exit 1).
       A refusal writes nothing. Not refused, but said: a part that is not
       there yet, one that goes through a link (the place it leads to is
       added), and one that lies in a common file
       (oracle.chain.common_files), which keeps nobody waiting. The parts
       are read while a batch is on (`oracle chain parallel`). JSON:
       {"entry", "told"}.
   invariant queue join [ID ID...] [--to <signer>] [--project <name|key|root>] [--json]
       Built (ADR-046 increment 8, DEC_ADR_046_D23). Without an ID it names
       the queued entries that share most of what they change, each group
       with the line that would join it, and writes nothing. With two or
       more it joins them into one session, once you say yes: asked [y/N]
       at a terminal, signed on the oracle page anywhere else (--to names
       the signer), as a ruling is. The upper entry stays at its place,
       with the parts and the waits of all; its first prompt names each of
       the others, which are done, "the rest is carried by" it, so what
       waits for one of them waits for the one session. Each keeps its own
       acceptance. Refused (exit 2), writing nothing: fewer than two
       entries, one that is not queued, a proposal, a continuation, one
       with a model or an effort of its own, a bug not proven yet, and waits that would
       close a loop. Not confirmed: exit 1. JSON: {"offers": [{"entries",
       "refs", "shared"}]}, or {"entry", "joined", "written", "signed"}.
   invariant queue wait-on ID (REF... | --clear) [--json]
       Built (ADR-027 increment 7, DEC_ADR_027_D67). Replace what queued
       entry ID waits on with REF... (each as --waits-on takes them), or
       --clear it; naming both, or neither, an entry that is not queued, and
       every refusal of --waits-on, plus the entry itself and any cycle
       through the entries' waits, is refused (exit 2) with nothing written.
       Since ADR-027 ruling 25 (DEC_ADR_027_D79, D80) a cycle counts a done
       entry's carriers and a failed entry's retry as links, and the refusal
       names the loop ("Q3 → Q1 → Q2 carried by Q3") and the wait to drop;
       `queue add --waits-on` and `--retry-of` refuse a loop the same way.
       Prints what it now waits on, each with its standing, and what the
       check said. JSON: {"entry", "told"}.
   invariant queue link ID (ITEM | --clear) [--json]
       Say which open work item entry ID serves, or --clear it; naming both,
       or neither, is refused (exit 2). A label such as "ADR-029 inc 1"
       serving IDEA_060 keeps the mirror from queueing that idea while the
       label is live (ADR-027 ruling 18, DEC_ADR_027_D48). JSON: {"entry"}.
   invariant queue mirror [--project <name|key|root>] [--json]
       Mirror the backlog onto the queue now, as the oracle's chain step does
       on its own once a minute while a project is idle (ADR-027 ruling 18,
       DEC_ADR_027_D44 to D47): every open item in a mirrored state goes on
       the queue once, added_by `backlog`, by backlog rank among the mirrored
       entries and those a session placed by rank (ADR-031 D10), behind the
       last one the user moved up (DEC_ADR_045_I24B); a queued
       mirrored entry leaves when its item closes or
       another live entry serves it, unless a queued entry waits on it by
       its id (DEC_ADR_027_D67). It reads the main checkout's backlog.
       Exit 0; "oracle.chain.mirror is off" when it is; a mirrored state the
       machine does not have is refused (exit 2). JSON: {"off", "added":
       [{"entry", "ref"}], "removed": [{"entry", "ref"}]}.
   invariant queue render [--project <name|key|root>] [--json]
       Render the plan page (ADR-032 D11, DEC_ADR_032_I6): `plan.rst` in the
       docs project's source directory, read in the main checkout beside the
       queue (the store's, where the docs and the queue are both kept
       there), or, for a queue in an in-repo project's data store, `plan.rst`
       beside the queue file in that store, its linked items plain text
       (DEC_ADR_035_D8), committed there with the queue. The page is the queue in order (position, entry, ref, kind,
       linked item as a :need: reference where it is a need in the docs
       project, else plain text, and status) under the managed marker and
       the queue's digest, then each live session's deliverable plan as of
       today's date. Written under the queue's lock. Prints "<path>: new",
       "current" (not written), "stale" or "edited" (written over the hand
       edit). With no page home, "no plan page: <reason>", exit 0. A file
       there without the marker, or a privacy finding in the text, is
       refused (exit 2) with nothing written. Every other queue command
       above, and the chain's writes, render the page again after their
       edit, under the same lock; a refusal there never fails the edit and
       is printed on stderr ("plan page not rendered: <reason>").
       `docs.plan_current` (warn in every profile; `invariant check`)
       fails when the page's queue digest is not the record's. JSON:
       {"path", "status", "written"}, or {"path": null, "reason"}.

The queue is one JSON file at ``paths.queue`` (``docs/queue.json``), where
``records.queue`` places it, which follows ``records.backlog`` unless set
(manifest.md, "Records and their locations"). A repository queue is read and
written in the main checkout whatever worktree the command runs in, so it is
committed from there. Each edit holds the state root's ``locks/queue.lock`` and replaces the file atomically.
Increment 1 wrote ``queued`` only. Since increment 2 the watcher's chain step
writes ``started`` (with the session once bound), ``done`` and ``failed``, and
until ADR-038 increment 1 queued a failure's triage and retry (ADR-027 ruling
9; since then a failure is only marked, :need:`DEC_ADR_038_D3`); since
ADR-038 a finished session's hand-over writes ``started`` and ``failed``, and
a continuation's entry (``resumes``), through the same domain. The chain's
writes go always through the
CLI's ``ChainHands`` over ``domains/queue``: the oracle writes no record
(:need:`DEC_ADR_027_D18`). A repository queue's writes land in the main
checkout, and the reviewer's memory/config sync commits them
(:need:`DEC_ADR_027_D22`). Since increment 5 the step also mirrors the backlog
(``ChainHands.mirror``) and routes a reproduce-first session's verdict
(``ChainHands.reproduced``), through the same hands. Since ADR-032 increment
6 each of those writes renders the plan page beside the queue again, so the
reviewer's memory/config sync commits the page with ``paths.queue``
(:need:`DEC_ADR_032_I6`).

**A queue in a data store** (:need:`DEC_ADR_035`, increment 2,
:need:`DEC_ADR_035_I2`). An in-repo project may keep its queue in a data
store (``records.queue: store``, the store found through the user level,
:need:`DEC_ADR_035_I1`). There, ``paths.queue`` is joined onto the store's
main checkout, and every queue write above, the chain's through
``ChainHands`` and the landing's page render included, is committed in that
checkout, still under ``locks/queue.lock``: exactly the queue file and its
plan page, staged by pathspec (``core/stores.commit_paths``), never with
``--no-verify``, so the store's own hooks screen each commit. The message is
one line, ``Queue: <verb> <entry id>[, <entry id>...]`` (``Queue: add Q12``,
``Queue: mark Q9 done``, ``Queue: mirror Q13, Q14``, ``Queue: render``),
with no clock time, path or brief. The record is written before the commit
runs, so a commit that fails (a hook's refusal, git refusing) never fails
the edit: it is printed on stderr as "queue not committed: <reason>" and
the next write's commit takes the paths again. The plan page is
``plan.rst`` in the queue file's own directory, beside it in the store; it
belongs to no docs project, so ``docs.format`` is not asked and every
linked item is plain text. Nothing is written or committed on the
repository's base branch, so the reviewer's memory/config sync finds no
queue paths. The queue's path is resolved after the lock is taken, so a
writer that waited while the queue changed home writes to the new one. A
project whose configuration lives in a store, and a repository queue, are
not committed by the queue: their writes are as above.

A clone with no data store loads (:need:`DEC_ADR_035_D12`), and the queue is
unavailable there: every queue command exits 2 with "queue not on this
machine: <reason>; link the store's folder with 'invariant store link
<path>'", the chain's writes are refused the same way, ``docs.plan_current``,
``session.brief_accounted`` and ``docs.increments_carried`` are N/A naming
why, and the oracle's chain view shows the same line. Nothing falls back to
the repository's ``paths.queue``.

.. comp:: The queue commands
   :id: COMP_CMD_QUEUE
   :part_of: COMP_CLI_MAIN

   The command group for ``invariant queue``: add, list, remove, move, and
   since increment 5 link and mirror (:need:`ADR-027 <DEC_ADR_027>` D2,
   :need:`DEC_ADR_027_D10`, :need:`DEC_ADR_027_D44`,
   :need:`DEC_ADR_027_D48`), and since ADR-032 increment 6 render, the plan
   page (:need:`DEC_ADR_032_I6`). Since ADR-031 increment 3 a session's
   ``queue add`` is placed by rank and takes ``--priority`` and ``--tier``
   (:need:`DEC_ADR_031_D10`, :need:`DEC_ADR_031_I3`). Since ADR-027
   increment 7 an entry names what it waits on, ``add --waits-on`` and
   ``wait-on`` (ruling 22, :need:`DEC_ADR_027_D67`,
   :need:`DEC_ADR_027_D69`). Since ADR-027 increment 8 (ruling 23, BUG_162)
   ``done`` closes an entry by the user's ruling, ``remove --retry-of`` and
   ``add --retry-of`` find and link a retry from its failed entry, and
   ``list`` says "retry of" and "triage of" (:need:`DEC_ADR_027_D76`,
   :need:`DEC_ADR_027_D77`); each command's contract is in this section.
   Since ADR-037 increment 7 (IDEA_087, :need:`DEC_ADR_037_D23`,
   :need:`DEC_ADR_037_D24`) an entry names the model it runs on, ``add
   --model``, and ``model`` switches a queued entry's; an entry at or above
   the user's minimum model is written only once the user signs it on the
   oracle page. Since ADR-027 ruling 25 (BUG_194, :need:`DEC_ADR_027_D80`,
   :need:`DEC_ADR_027_D81`) every write that would close a loop of waits,
   carried-by links and retries is refused naming it, and ``list`` flags a
   loop already standing. Since ADR-043 increment 5 (:need:`DEC_ADR_043_I5`)
   ``accept`` turns a proposed entry into an ordinary one where it stands:
   the oracle page's Add to queue…. Since ADR-046 increment 3
   (:need:`DEC_ADR_046_I3`) an entry says what its work changes, ``add --parts`` and
   ``parts``. Since increment 8 (:need:`DEC_ADR_046_I8`) ``join`` makes several entries one
   session, and ``list`` says why an entry of a batch does not run yet.
   Since ADR-045 increment 18
   (:need:`DEC_ADR_045_I18B`) an entry names its effort too, and ``model`` changes both; it is
   the plug-in's as well. Since increment 7
   (:need:`DEC_ADR_045_I7`) ``unwait`` drops one wait or all, ``retry`` queues a
   failed entry's work again, ``remove`` takes several at once, and all three
   with ``done`` take ``--if-unchanged``; ``unwait``, ``retry`` and ``remove`` are
   the ``queue`` plug-in's (``cli/commands/queue``). Since increment 26 (:need:`DEC_ADR_045_I26C`)
   ``add`` takes the user's own words from a file, a place in words, and a route the entry is held to. Since
   :need:`DEC_ADR_045_B287` ``put-off`` and ``dismiss`` answer a suggestion, both the plug-in's.
