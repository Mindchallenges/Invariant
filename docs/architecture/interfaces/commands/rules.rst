invariant check
===============

::

   invariant check [<rule-id>...]   Evaluate rules; default is every rule bound
                                    to no particular event.
       With --json, each verdict is {rule, level, ok, skipped, message, detail,
       fixes}. A rule that computes findings adds "findings", and today that is
       guidelines.mechanical_clean alone (ADR-012 D5, A3 increments 3 and 4).
       A guideline gate that stops the work adds "choices", the ways it can be
       settled (ADR-044 increment 1, DEC_ADR_044_I1). As text they are printed
       in full where the gate is named on the line; a bare check prints one
       line that leads there. guidelines.mechanical_clean and its findings:

         invariant check guidelines.mechanical_clean [--json]

       evaluates the pattern, boundary and cochange guidelines over the changed
       files and names each finding by rule, path, line and, for a boundary,
       target. A fitness boundary (ADR-032 increment 5) is answered by the
       latest run recorded with `invariant pipeline test` that included its
       test selector over the tree in hand: a pass is clean, a failure is one
       finding whose target is the selector, and no such run is an
       unanswerable finding whose fix is that command with --selector.
       plugins.sdk-semver (ADR-033 D22, DEC_ADR_033_I5) is answered the same
       way from host.sdk.compat_test when the change touches the SDK
       surface, except that a red run passes when host.sdk.version's major
       number rose over the base branch's (read only then), and fails
       otherwise, naming both versions; each plug-in whose sdk range then
       excludes the version is a finding of its plugins.<id>.sdk-range. A cochange finding names the rule and the trigger file, and its
       note says what triggered it and what did not change with it. Under
       --json each finding is a record in D5's shape: rule, kind, severity,
       status (fail, or pass for an exception that applied), finding (new,
       unanswerable or excepted), citations [{path, lines}], fingerprint, target,
       note, fix and the ruleset digest. The fingerprint is what a reasoned
       exception names in the ruleset, and what a baseline entry records.
       With guidelines.baseline configured (A3 increment 5), a pattern or
       boundary finding the baseline records is `baselined`: status pass,
       never counted, whether or not its file is touched. For each touched
       file and rule, F findings of one fingerprint against N recorded give
       min(F, N) baselined and F - N new; N - F stale entries are named in the
       detail with `invariant guidelines baseline --prune` as the fix, and do
       not fail this rule; guidelines.baseline_only_shrinks fails them (DN-5).
       A baseline that does not read in full
       fails the rule. A cochange finding has no line and no
       fingerprint, because it describes the change and not the tree, so no
       baseline can hold it (DN-4); its fix is what the rule owes (the files to
       change, or a registry class's fix), and the verdict's fixes carry each
       blocking finding's fix. The findings are printed and kept nowhere (DN-16).
       The rule is N/A with no ruleset, and fails on a ruleset that does not load
       and on a changed set that cannot be established. There is no guidelines
       verb for this.

         invariant check guidelines.baseline_only_shrinks [--json]

       compares the baseline in the change with the base branch's committed
       copy, read at the merge base at the path the base's own manifest names
       (ADR-012 D6, A3 increment 6). In a store project (ADR-014 D9, increment
       4c-2) the base's manifest is the store's invariant.yaml, its top level
       overlaid by the repository's block, and it and the guidelines records
       kept in the store are read in the store at the commit where the
       session's first docs-lock span began, or at the store's HEAD when the
       session held no span; a store manifest missing there fails. Renames are
       the repository's, since an entry names a code path. Each added entry is named "added <rule>
       <path> <fingerprint> (count N)" and each raised count "raised <rule>
       <path> <fingerprint> from N to M". Growth is admitted, and named with
       its reason in the detail of a passing verdict, when the base configured
       no baseline or the entry's rule is absent from the base's ruleset or
       has a different applies_to, check or exceptions there (DN-6). An entry
       follows a rename git detects from the merge base (DN-7). Each stale
       entry of a touched file is named as mechanical_clean names it, and the
       fix is `invariant guidelines baseline --prune` (DN-5). N/A with no
       ruleset or no baseline. It fails on a ruleset or baseline that does not
       load, a changed set that cannot be established, no base recorded, a
       merge base or rename listing git cannot give, and a base copy that git
       cannot read or that does not parse.

         invariant check guidelines.verdicts_complete [--json]

       asks whether every judgement guideline the change owes a verdict has
       one that still holds (ADR-012 D5, A4 increment 3). A rule is owed when
       its phases name review, landing or always and a changed file present in
       the tree falls under it outside its path exceptions; a deleted file owes
       nothing. A mechanical N/A condition the engine finds true answers the
       rule, and the detail names it ("na, answered by the engine (no-code
       holds: ...)"); a pass or fail recorded on that rule is named as set
       aside. Otherwise the latest recorded verdict answers the rule, checked
       again by P1 to P6 without the review-role predicate, unless the
       user's overturn stands on the rule, which is read first. Each failing rule
       is named: "<rule>: no verdict", "<rule>: the latest verdict no longer
       holds (P3: ...)" for a cited file edited since, a ruleset not the pin,
       a test whose latest run is not green or a mechanical N/A no longer
       true, and "<rule>: fail at blocker". A fail at warn is named in the
       detail of a passing verdict. The fixes name `invariant guidelines
       verdict <rule>` per rule. N/A with no ruleset or no running pipeline;
       it fails on a ruleset that does not load and on a changed set that
       cannot be established. It warns in loose and standard and blocks in
       strict. A live grant naming a judgement guideline (`invariant override
       <guideline-id>`, A4 increment 5) passes every failure of that guideline
       in one evaluation, a warn guideline's included (DN-9): no verdict, a
       stale one, a current fail. The message counts "N passed by override",
       the detail names each with the grant's reason, and a fail at warn passed
       this way is named as deciding nothing. A grant passing nothing (a
       current pass, the engine's N/A, a rule not owed) is named as unused. A
       blocking rule's fixes say only how it is answered; an override is one of
       the ways in `choices`, where it is open (DEC_ADR_044_I1). A rule the
       user overturned has the rework as its fix, and a grant not given over
       that overturn is named as unused with the reason (DEC_ADR_040_B203).
       Every other guideline stays in force.

         invariant check guidelines.blocking_verdicts [--json]

       Built (ADR-032 D7, increment 2). The same read as verdicts_complete
       (core.rules.read_standings), judged on the judgement guidelines at
       blocker alone: a missing verdict, a stale one and a current fail each
       fail it, unless a live grant passes the rule, as above. So a
       blocker's fail stops the landing where verdicts_complete only warns.
       A rule the user overturned (`guidelines verdicts overturn`, ADR-040
       increment 4) fails it whatever its severity, until a pass or na on
       the rule is recorded over a change that differs from what was
       overturned (ruling 13); its fix names the note. No live
       grant passes it but one the user gave over that overturn
       (DEC_ADR_040_B203).
       A path the user excepted (`guidelines except`) is set aside as every
       path exception is (DN-3), so a rule only excepted files meet is not
       owed. Block in standard and strict, warn in loose. N/A with no ruleset
       or no running pipeline.

         invariant check plugins.removal_proven [--json]

       Built (ADR-033 D3, D16, increment 4, DEC_ADR_033_I4). The removal runs
       the change owes: for each plug-in whose paths it touches and each
       transitive dependant (through requires and extends, DEC_ADR_033_D28),
       absent and locked (an essential plug-in owes no locked), and resolved
       for each of them another plug-in requires (none for an essential
       one); empty when it touches host source, the SDK surface or the
       composition root; each build profile it adds or edits, mode profile.
       Each is answered by the latest recorded run of its filled selector
       over the final tree, as a fitness test is: a red run fails, naming
       it; none fails with `invariant pipeline test --selector <filled>`. A
       run no selector fills is named in the detail and left to
       plugins.<id>.removal-test. Block in standard and strict, warn in
       loose. N/A with no ruleset, no plugins map naming a plug-in, or the
       block at severity off; a ruleset that does not load fails it.

         invariant check guidelines.user_rules_ruled [--json]

       Built (ADR-032 D7, increment 2). Compares the ruleset with the base
       branch's committed copy, read where guidelines.baseline_only_shrinks
       reads the baseline's. Each `owner: user` rule of the base, and an
       `owner: user` layer map, that the change removed, lowered, made the
       project's, narrowed (phases or applies_to losing an entry, exclude
       gaining one, a check changed other than by dropping an N/A
       condition; for the map, a layer dropped, retitled, moved or losing a
       path) or reworded, without a `ruled` that is set and differs from the
       base's, fails, named with what changed; so does an exception added to
       such a rule whose `ruled` is one the rule held at the base. Adding a
       rule, a layer, a path or a phase, or raising a severity, needs
       nothing. A removed rule passes only with a `retired` entry for its id
       whose ruled is new in the change (`invariant guidelines retire`); a
       paused one (`severity: off`) needs its new ruled as any lowering does.
       Built (ADR-033 increment 5, DEC_ADR_033_I5): the plugins block too. An
       essential or an approval added or changed, and a kit_skip gaining a
       part, each need their own ruled, equal to none the base's block held
       (`invariant guidelines plugins essential` and `approve` write them);
       an owner: user block removed, lowered, made the project's, its
       evidence or test changed, its compat test, a kit part, a namespace or
       a capability surface dropped, a capability surface losing a glob, or
       a registry's path unset, needs the block's ruled set and new. Adding
       or removing a plug-in needs nothing. The fixes name `invariant guidelines loosen` and
       `invariant guidelines except`, run by the user. Block in every
       profile. N/A with no ruleset; a base copy that cannot be read fails
       it, as for the shrink gate.

       Built (ADR-037 increment 2, DEC_ADR_037_I2): each ruling carrying
       `signed` that the change adds or changes (one the base's ruleset holds
       nowhere, wherever it sits) is re-verified. Its record must be in
       signed-rulings.jsonl beside the ruleset exactly once and read as one;
       its plan must digest to its digest; its signer (`who`) must be in the
       user config's signing.signers with the record's key_id, and the
       assertion must verify with that key over
       sha256(digest|nonce|who|when); and the plan must be the change's own:
       `who` is the ruling's `by`, and the plan's entry holds a ruled with
       exactly its by, date and reason. A record missing, altered or forged
       fails, naming the ruling and why; so does a signer this machine's
       user config does not hold, or a user config or log that cannot be
       read. The plan's file hashes are not recomputed (a later edit of the
       ruleset moves them legitimately). A ruling that landed before is not
       verified again, and the user config is read only when a signed
       ruling is new.

         invariant check agents.rendered_current [--json]

       asks whether every library agent's installed copy is what the host
       would render now from its neutral source and overlay (ADR-012 D8, the
       A6 ruling 10, A6 increment 4). Each one that is not is named "<name>
       (<state>)": absent, edited locally, unreadable, or installed from an
       older version followed by "— <the input that moved>" (the library, the
       overlay, both, or the renderer). A copy differing only in its tier hint
       is current here (the A7 ruling 6). The fixes are `invariant agents
       install`, and, for an edited copy, moving the edit into an overlay, or a
       model line into agents.tiers and host.tier_map, then `invariant agents
       install --overwrite-local`. It reads the plan `agents
       install --dry-run` prints, through a callable the CLI puts on the rule
       context, so the two cannot disagree. A plan the install refuses (an
       overlay that does not apply, a shipped source that does not parse, an
       agents.library name the library does not ship) fails it, naming the
       refusal. N/A for a host.kind with no adapter and for an empty
       agents.library. It warns in every profile, installs nothing, and rides
       the landing entry only where host.kind has an adapter.

.. comp:: The rules and gates commands
   :id: COMP_CMD_RULES
   :part_of: COMP_CLI_MAIN

   The command group for listing rules, checking one, overrides and standing
   enforcement down, running and listing the project's own steps, and
   recording the user's ruling for a loosened built-in at a terminal
   (ADR-021); each command's contract is in this section.
