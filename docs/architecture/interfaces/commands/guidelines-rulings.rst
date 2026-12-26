Rulings, defaults and signers
=============================

What the six commands that rule on a rule share (:need:`DEC_ADR_045_I19B`), each for itself and in any mix:

::

   invariant guidelines except|loosen|tighten|retire|amend|add ... [--project <p>] [--dry-run] [--commit] [--if-plan <digest>]
       --project names the project by the name or the folder it is
       registered under; without it, the one the command is run in. No such
       project, or more than one of that name: exit 2.
       --dry-run prints the plan with its `digest`, asks nobody and writes
       nothing; it can be run anywhere. --json has `file`, `entry`, `about`
       (what it is on, as data) and `digest`. A plan that can go wrong shows
       it as its last line, "WARNING: ...", which the request has as `warning`.
       --if-plan refuses any other plan than the one of that digest, exit 1,
       nothing written: "Something changed since this was shown." The digest
       is over the rules as they were, the entry with its ruling, and the
       act; so another day, another name or another rule is another plan.
       --commit writes the log, the ruleset and every page `render` makes,
       and commits them as one change in the project's main checkout (two,
       where the rules are in a store: the store's first). The
       record is in hand until then, so a commit git refuses puts every file
       back and leaves none of it; what the store had taken is taken back by
       a commit of its own, "Taken back: ...". --json has `committed: true`
       beside `written`. Refused, exit 1, before anybody is asked,
       and once more when the signature is there and before it is spent: in a
       session's worktree; where one of these files has changes nobody has
       kept; while a merge or a rebase is under way, or git's lock is held;
       where the project's documents are held by a task; where a page made
       from the rules was edited by hand; where the pages cannot be made of the
       rules as they would be, which is found with nothing written; where a
       text has something private in it. --json has `blocked` then: worktree,
       unsaved, under-way, unanswered, held, pages, unmade or private. Where
       the entry cannot be written in place it is refused too, with no
       `blocked`, naming the file to add it to by hand. A project named by
       --project, and any --commit, is ruled on from outside of a task: the
       request then names no task and carries no other ways. Without --commit nothing is
       committed, so an agent's ruling lands with its task.
       With INVARIANT_SETTING_RUN set, the request carries that run and is not
       announced: whoever began the run is looking at it (ADR-045 I18).

::

   invariant guidelines except <rule-id> <path> [--fingerprint <fp>] (--by <who> | --to <signer>) --reason <why>
       Built (ADR-032 D7, increment 2; DEC_ADR_032_I2). Record the user's
       exception to a guideline: an entry under the rule's `exceptions`
       (for a rule derived from the layer map, under its layer's in the
       map), {path, reason, fingerprint, ruled: {by, date: today, reason}}.
       <path> is a project-relative path or glob; --fingerprint (twelve hex,
       as `check guidelines.mechanical_clean` prints it) excuses one finding
       instead of the whole file. It shows the ruleset, the rule and the
       entry, and asks "Record this exception? [y/N]" at a terminal; with no
       terminal on stdin, or under --json, it refuses, writing nothing and
       exiting 1, as `rules loosen` does: an exception an agent could write
       is the agent ruling for the user. There is no --yes. An agent that
       would except a finding proposes this line in its report instead.

       The entry is written into the ruleset in place, every other line
       kept, under the docs lock as `render`'s writes are, and only when the
       result reads back as exactly the ruleset plus the entry and still
       validates; otherwise nothing is written and the entry is printed to
       add by hand. A ruleset changed while the question was asked is not
       written over. Refused, exit 2, naming the fix: no ruleset configured
       or one that does not load, a rule id the ruleset lacks, an engine
       guideline (its rule is overridden instead), a path that is not
       project-relative, a malformed fingerprint, and an exception the rule
       already carries.

   invariant guidelines loosen <rule-id | layers> --level warn|off (--by <who> | --to <signer>) --reason <why>
       Built (ADR-032 D7, increment 2; ruling 13). Lower a guideline and
       record the user's ruling on it: `severity: warn` or `severity: off`
       and `ruled: {by, date: today, reason}` on the rule, replacing an older
       ruling. `off` pauses the rule: it stays in the ruleset, no gate
       evaluates it, no verdict is owed on it, `guidelines show` and the
       generated pages leave it out, and its baseline entries are kept for
       when it is raised again. `layers` lowers the layer map, whose severity
       every derived rule takes; a derived rule's id is refused naming that
       route. The same terminal confirmation, in-place write and refusals as
       `except`, and refused too: a rule already at or below the level asked
       for (raising needs nothing), and to warn a registry rule one of whose
       outcomes is blocker (DEC_ADR_044_I1); `off` is taken. A version-1
       ruleset holds no ruling, so it is refused there, as `except` and
       `retire` are, naming version: 2.
       The severity is --level (ADR-040 ruling 12, DEC_ADR_040_D4), so --to
       names the signer asked on the signed route, as on every ruling
       command. No alias keeps the old spelling: without --level, `--to warn`
       or `--to off` is refused, exit 2, nothing written, "the severity
       loosen lowers to is --level warn; --to names the signer asked on the
       signing route"; no --level at all is refused, exit 2, "--level is
       required: warn, or off to pause the rule".

   invariant guidelines tighten <rule-id | layers> --level warn|blocker (--by <who> | --to <signer>) --reason <why>
       Built (ADR-045 increment 19; DEC_ADR_045_I19B). Make a rule hold
       again, or harder: a rule that is off warns or stops the work, one that
       warns stops it. `severity` and `ruled: {by, date: today, reason}` are
       written as `loosen` writes them, and what was found before stays found
       in the baseline. `layers` is the layer map, as for `loosen`. The same
       confirmation ("Record this ruling?"), in-place write and refusals.
       Refused too, exit 2: a rule that holds like that or harder already; a
       rule that follows from a map, naming the map; a version-1 ruleset.

   invariant guidelines retire <rule-id> (--by <who> | --to <signer>) --reason <why>
       Built (ADR-032 ruling 13, increment 2). Take a declared rule out of the
       ruleset for good: its lines are removed and `{id, ruled: {by, date:
       today, reason}}` is appended to the version-2 top-level `retired`
       list, the ruling guidelines.user_rules_ruled reads for the removal;
       `guidelines adopt` never adds a retired id back. The lines shown end
       with "WARNING: No work is held to this rule any more." The same terminal
       confirmation, in-place write and refusals as `except`; a derived
       rule's id is refused naming `loosen layers --level off`.

   invariant guidelines plugins essential <plugin-id> --reason <why> (--by <who> | --to <signer>)
       Built (ADR-033 D21, increment 5; DEC_ADR_033_I5). Mark a plug-in of
       the plugins map essential: its map entry's essential: {reason, ruled:
       {by, date: today, reason}}, the one --reason serving both, replacing
       an older one. An essential plug-in is enabled in every build profile
       (a profile only resolving it is refused, DEC_ADR_033_D27), carries no
       entitlement and owes no locked or resolved run; it still owes absent
       and empty.
       The same terminal confirmation ("Mark this plug-in essential?"),
       in-place write, read-back and docs lock as `except`; with no terminal,
       or under --json, it refuses and writes nothing (exit 1). There is no
       --yes. Refused, exit 2, naming the fix: no ruleset or one that does
       not load, no plugins block, a plug-in the map lacks, a plug-in with
       entitlements, the same reason it already carries, and a result that
       does not validate (a build profile leaving the plug-in out is named).

   invariant guidelines plugins approve <plugin-id> (--by <who> | --to <signer>) --reason <why>
       Built (ADR-033 D23, increment 5; DEC_ADR_033_I5). Approve an external
       plug-in's capabilities: its map entry's approved: {capabilities,
       ruled: {by, date: today, reason}}, the capabilities those the entry
       declares as they stand, replacing an older approval. Widening the
       entry's capabilities later voids it: plugins.<id>.approved names each
       capability not approved until the user runs this again. The same
       terminal confirmation ("Approve these capabilities?"), write and
       refusals as `essential`, and refused too: an in-repo plug-in (an
       approval belongs to an external one) and an approval already covering
       exactly the declared capabilities.

   invariant guidelines amend <file> (--by <who> | --to <signer>) --reason <why> [--dry-run]
       Built (ADR-045 D4, increment 1; DEC_ADR_045_I1). Give rules new words
       and wider places in one request. <file> is YAML: `decision`, the need
       that decided it, asked for where a statement changes, and `rules`, each
       an `id` with one or more of `statement` (the whole new text),
       `applies_to` and `links` (what is added). These take no path out.
       `places` is a rule's whole list of places (DEC_ADR_045_I19B): it takes
       the place of `applies_to`, so what is not in it does not hold there any
       more. The entry names what goes and what comes, and it always asks.
       `own_words: true` stands in for `decision` where the words are the
       user's own: the reason is the note, and `adr` is left out.
       A rule whose words or whose whole list
       change gets `ruled` with today's date and one more `amended` entry; a
       rule that only gains paths gets neither, and a file that changes no
       words asks for nothing and is written at once. Every other byte of the
       ruleset is kept, and the whole must read back as exactly that and
       validate. The request shows each statement as it was, as a comment,
       above the new one. Asking, waiting, signing, the log and --dry-run are
       `add`'s. A rule reworded or widened is another obligation: a verdict
       from before is asked again, so such a change lands before the work it
       is to judge.

       Refused, exit 2, nothing written, naming the fix: no such rule; one
       derived from a map; an id twice; another key; neither `decision` nor
       `own_words` where a statement or `places` changes, or both of them;
       `places` beside `applies_to`, empty, or as they are; a file that changes
       nothing. A path the rule holds
       already is named and skipped.

   invariant guidelines add <file> (--by <who> | --to <signer>) --reason <why> [--dry-run]
       Built (ADR-043 D3, increment 1; DEC_ADR_043_I1). Record the user's
       ruling that adds rules of the project's own. <file> (read against
       the working directory) is YAML in the ruleset's own shape: `rules`,
       one or more, and optionally `sections`, the new sections they name.
       Each section is appended to the ruleset's `sections` and each rule to
       its `rules`, the file's lines copied as written and re-indented to
       the list's own indent, every rule given `ruled: {by, date: today,
       reason}` as its last key (with `signed: <record id>` when signed).
       Every other byte of the ruleset is kept; the result must read back
       as exactly the ruleset plus the additions and validate against the
       rule registry, or nothing is written and the entry is printed to add
       by hand, as for `except`. It shows the ruleset, what it adds and the
       entry written, and asks "Add these rules? [y/N]" at a terminal; with
       no terminal, or under --json, it takes the signed route below. The
       plan carries the entry in full and not the file's path, so the user
       signs exactly the text that lands, and the same file over the same
       ruleset on the same day is the same plan, found again by a rerun.
       --dry-run prints the plan anywhere, files no request and writes
       nothing; --json carries file, entry, about (what it is on, as data,
       and what a path covers: DEC_ADR_044_I4), session, written, signed (and dry_run).

       Refused, exit 2, nothing written, each naming its fix: no ruleset
       configured or one that does not load; a file that cannot be read, is
       not a YAML mapping, holds a key other than sections and rules, or
       names no rule; an item with no id, or an id twice in the file; a
       rule id the ruleset holds (declared, paused or derived) or retired;
       a section id it holds; a rule carrying ruled, origin or exceptions;
       a sections or rules list written inline; a result that does not
       validate. Each added rule's ruled names the signed record, so
       guidelines.user_rules_ruled re-verifies every one at the landing, as
       it does every signed ruling a change adds.

Adopt the defaults
------------------

::

   invariant guidelines adopt [--layer <id>=<glob>]... [--update <id>]... [--to <signer>] [--dry-run]
       Built (ADR-032 D8, increment 2). Copy invariant's default guidelines
       into this project. With no ruleset configured it writes the default
       set at the docs project's guidelines folder (ADR-020 D10), the
       catalogue beside it, sets guidelines.ruleset and, where unset,
       guidelines.baseline (baseline.txt beside the ruleset) at the
       project's own level, records the baseline, and renders. With one it
       adds each default rule, section and the layer block the ruleset
       lacks, never one it retired, and rewrites nothing the project wrote (the merge of ADR-032
       increment 1b), records the baseline for each pattern or boundary rule
       it added (`baseline --record --rule`), and renders.

       --layer fills a layer's paths in a map it adds (repeatable; a layer
       id the defaults name); without it the map stays empty and the run
       says so. Refused where the ruleset maps its layers already.

       It lists each default the ruleset holds with an origin: current;
       updatable (the copy is as it was copied, and the shipped rule, filled
       for this project, moved); or diverged (the project changed its copy,
       which is left). --update <id> (repeatable) replaces an updatable rule
       with the shipped one; any other is refused. The layer map is listed
       and never replaced: it holds the project's paths.

       ADR-033 increment 1 (DEC_ADR_033_I1): the default set is version 3
       and carries the plugins block, empty, and the judgement rule
       plugins.features-are-plugins. adopt adds the block (before rules,
       after the layer block) and the rule where absent, raising the
       version to 3, and never rewrites a present block; the plan says "the
       plugins block added" and that its map names no plug-in yet. The
       block is listed as `plugins` (current while untouched, diverged once
       filled) and never replaced. --json's added carries plugins.

       ADR-041 increment 6 (DEC_ADR_041_I6): the default set takes in the
       ecosystem sets of the project's declared ecosystems. A project
       declaring dart or flutter gets the dart set: a section `dart` and
       the three marker rules, dart.suppression_added,
       dart.coverage_ignore_added and flutter_test.update_goldens, each
       blocker, owner: user, phases [review, landing], on the pattern
       kind's markers engine, origin {set: dart, version: 3}. adopt adds
       them as it adds any absent default and renders them; no baseline is
       recorded for them, since a marker finding describes the change.

       A run that would add and update nothing writes nothing and says
       "nothing to adopt", exit 0. Otherwise it prints the plan and asks
       "Adopt the defaults? [y/N]" at a terminal; with no terminal, or under
       --json, it refuses as `rules loosen` does. --dry-run prints the plan
       anywhere and writes nothing. --json carries status, ruleset, added
       (sections, rules, layers, catalogue), standings ({rule, standing}),
       updated, settings and written.

   The signed route (ADR-037 D1, increment 1)
       Every command above that confirms at a terminal (except, loosen,
       tighten, retire, plugins essential, plugins approve, add, adopt) and `override`
       naming an owner: user guideline share one helper. At a terminal, and
       not under --json, it asks exactly as described. With no terminal, or
       under --json, and no signer in the user config, it refuses exactly as
       described. With a signer registered it does not refuse: it builds the
       planned confirmation (the command, the project's identity, each file
       it writes with the SHA-256 of its text before and after, the lines
       shown, the question and the payload) and its digest, finds the open
       signing request for that digest in <invariant home>/signing/ or files
       one, pushes a new one to the phone through the oracle's notifier, and
       waits up to signing.wait_minutes (10) for the signature the oracle
       page stores, saying on stderr what it waits for. A signature is
       verified (the challenge sha256(digest|nonce|who|when), the origin and
       RP id, user presence and verification, the ECDSA P-256 signature with
       the signer's key), its nonce is spent, and the record is appended to
       signed-rulings.jsonl beside the ruleset; then the command writes, the
       ruled entry carrying `signed: <record id>` (an override grant carries
       it beside `by`; adopt has no ruled entry). Who is asked (ADR-040
       D4, DEC_ADR_040_D4, amending DEC_ADR_037_D7): on this route --to
       names the signer, else the only one; a --to naming no registered
       signer, or none with several registered, is refused, naming the
       signers. --by is refused on this route, exit 1, nothing written:
       "--by is the ruler's own name at a terminal; to ask a signer, add
       --to <signer>, or nothing when one signer is registered". The name is
       resolved before the plan, so the entry shown and signed carries the
       signer's name as its `by`. At a terminal --by is required (the person
       giving the ruling) and --to is refused, exit 2. `loosen` takes --to
       too, its severity being --level (ADR-040 ruling 12). The stderr line
       reads "waiting
       for a signature: request <id> asks <who> to sign it on the oracle
       page (up to N min)". A signature that does not verify, a spent nonce
       and a plan changed since the signature are refused, exit 1, writing
       nothing. On timeout it exits 1 naming the request ("sign it on the
       oracle page, then run the same command again"); a later run over the
       same files finds the request by its digest and uses the signature.
       --json carries `request` (the id) and `signed` (the record id, or
       null).

       Declined (ADR-037 increment 8, rulings 25 to 29, DEC_ADR_037_D29,
       DEC_ADR_037_D31). The user may decline a ruling's request on the
       oracle page, with an optional note of at most 280 characters and no
       passkey. The wait ends at its next read: exit 1, nothing written;
       --json carries refused "declined", `request`, `declined` ({note, route}) and
       signed null; the text is "declined on the oracle page: <note>.
       Nothing was written." The declined request is not spent, so until it
       expires (24 h) the same command over the same plan answers declined
       at once, filing and pushing nothing; a changed plan is a new
       request, and after the expiry the command files afresh.

       Another way (ADR-044 increment 4, DEC_ADR_044_I4). A request about
       a rule that stops the work now carries the ways past it, as `invariant
       check <rule>` answers them under `choices`, and which one the command
       asks for. They are no part of what is signed. While it waits the
       command prints them on stderr. A decline may name one of them: `route`
       is then {id, title, command}, else null, and the text ends "The user
       asks for “<title>” instead. Run: <command>", or for the fix "The user
       wants it fixed." The command's reason names the declined request, so
       running it files a new one. Nothing is written before its signature.

       Signed verdicts (ADR-037 rulings 12 to 14, DEC_ADR_037_D17,
       increment 5) took this route through `guidelines verdicts propose`,
       whose request's passkey signed the verdicts the owner kept. Retired by
       ADR-040 increment 5 (DEC_ADR_040_D10, DEC_ADR_040_I5): every signing
       request is a ruling's, its challenge over the plan's digest. A
       judgement verdict is recorded with `verdicts submit` and overseen
       after the fact.

Signers
-------

::

   invariant guidelines signer add <pending-id>
   invariant guidelines signer list
       Built (ADR-037 D2, increment 1). `add` turns a registration the
       oracle page filed (its "Register…" on a passkey just created) into a
       signer: it shows the name, the key id and the host name the key is
       bound to and asks "Add this signer? [y/N]", only at a terminal; with
       no terminal, or under --json, it refuses and writes nothing (exit 1).
       It writes {name, key_id, public_key, rp_id, added: today} under
       signing.signers in the user config and drops the pending
       registration. Refused, exit 2: no such pending registration, a key
       already registered, and a user config holding comments (the block is
       printed to add by hand). `list` prints each signer and each pending
       registration, anywhere; --json carries signers and pending.
       Increment 3 (DEC_ADR_037_D13): `add` also refuses a revoked key, exit
       2, naming the date it was revoked; `list` prints each revoked key
       with its date, and --json carries `revoked`. A registration under a
       name that already has a signer may instead be approved on the oracle
       page by that name's key (DEC_ADR_037_D12); the first key of a name is
       added here.

   invariant guidelines signer revoke <key-id> [--to <signer>]
       Built (ADR-037 ruling 7, DEC_ADR_037_D13, increment 3). Terminal
       only: with no terminal, or under --json, it refuses and writes nothing
       (exit 1), as `add` does. At a terminal it shows the signer's name, the
       key id, the host the key is bound to and the date it was added, says
       when it is its name's last key or the last of all (a ruling with no
       terminal is then refused, as with no signer), and asks "Revoke this
       key? [y/N]"; a decline writes nothing (exit 1). It removes the key
       from signing.signers and appends {key_id, revoked: today} to
       signing.revoked in the user config. Refused, exit 2: a key id no
       signer holds (the registered keys are named), a key already revoked
       (its date named), and a user config holding comments (the change is
       printed to make by hand). A revoked key verifies nothing: the page,
       the command's wait and the landing read keys from signing.signers
       only, and `add`, the page's approval and the user config's load
       refuse a revoked key id. A ruling it signed that has landed is not
       verified again (DEC_ADR_037_I2).
       With --to it needs no terminal (DEC_ADR_045_I19, DEC_ADR_045_I13B):
       the signer is asked on the oracle page, and only a key that stays can
       sign. Refused before anybody is asked: the last key, and a user config
       holding comments. The record goes into this Mac's own
       signed-rulings.jsonl. --json carries `written`, `refused`, `says` and
       `signed`; exit 1 where nothing was written. The oracle's app begins
       this command for "Remove".
