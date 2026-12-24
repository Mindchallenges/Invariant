Which value wins
================

For any value, later wins:

1. Library defaults
2. Primary adapter defaults (from ``project.ecosystems[0]``), the flat
   ``commands.*`` included
3. Additional adapters, in listed order, each once. Their ``commands`` go to
   their own ``commands.<ecosystem>`` block; anything else they supply fills
   only a key no adapter has set. Layer 3 never writes over layer 2, so the
   primary wins every key it names (ADR-013 D4)
4. Enforcement profile (for rule levels only)
5. The config levels, later wins (ADR-014 D3):

   - 5a. the user's defaults, ``defaults:`` in ``~/.invariant/config.yaml``,
     labelled ``user:~/.invariant/config.yaml`` (built)
   - 5b. the store, labelled ``store:<name>`` and ``store:<name>#<identity>``
     (built)
   - 5c. the repo's own level, ``.claude/invariant.yaml`` (in-repo) or the
     pointer ``.invariant.yaml``, labelled ``repo:<file>`` (built)

6. Environment overrides (``INVARIANT_*``), for one-off escapes

Layer 3 used to merge every adapter's defaults flat, later wins, which
contradicted "the first is primary": for ``[python, node]`` the flat
``commands.test`` resolved to ``npm test`` while the python adapter read its
output (BUG_097).

Layers 5 and 6 are where the operator exercises authority, and they are held to
a different standard than the rest because of it: a rule id either resolves or
is refused by name. See "An override either takes effect or says it did not"
above.

**Built (:need:`ADR-016 <DEC_ADR_016>` D9, increment 1).** Every ``docs.assess`` key resolves
through layer 5's levels, user ``defaults:`` (5a), the store (5b) and an
in-repo project's manifest (5c), with its provenance label in ``config show``,
like any other key. A list is replaced whole by the level above, never
merged. The pointer keeps refusing them, since it holds only ``version``,
``store`` and ``records`` (ruling 11).

**Built (ADR-016 D9, increment 2).** ``docs.onboarding`` resolves the same
way: user ``defaults:``, the store and an in-repo manifest, each with its
label, and the pointer refuses it.

**Built (ADR-016 D9, increment 4).** The ``docs.adopt`` keys resolve the
same way, each with its label, and the pointer refuses them.
``docs.adopt.source`` is refused at the user level, naming the file (ruling
11): where one project's documentation lives is never every project's
default. ``docs.adopt.mode`` is accepted there, and then each project names
its own source.

**Built (:need:`ADR-017 <DEC_ADR_017>` D4, D5, increment 2).** The questionnaire
writes at layer 5's levels: ``user`` (``defaults:``), ``store`` (the store's own
level), ``store-repo`` (its ``store.repos.<identity>`` block) and ``repo``. An
answer equal to the default it was shown with writes nothing (ruling 4);
one equal to what the levels below its level resolve removes the key from
that level when the level sets it, and says so (ruling 12); any other is
written at its level (``core/questionnaire.plan``). An answer its target may
not hold (``project`` and ``records`` at the user level, ``docs.adopt.source``
there too, a policy key at the pointer) goes to the nearest level that may,
searching towards the project's own level first and then away from it
(``route``), and the questionnaire says so. The user level has a writer,
``core/home.write_user_defaults``: merged into ``defaults:``, a removed key
taking its emptied parents with it, ``version`` and ``repos:`` kept, and a file
holding a comment never rewritten (the block to add by hand is returned).
``write_repo_settings`` and ``write_store_settings`` take keys to remove as
well, and a manifest whose only comment lines are exactly ``init``'s
(``core/stores.INIT_COMMENT``, the constant ``init``'s body writes) counts as
holding none: it is rewritten merged and the comment put back at its end
(ruling 9); any other comment, or init's edited, holds the file as before.
At ``init`` the repo level's answers are folded into the manifest it writes.

**Built (ADR-017 D11, increment 4).** ``questionnaire`` resolves at user
``defaults:``, the store's own level, this repository's block and an
in-repo manifest like any key, each with its label in ``config show``;
``core`` and ``advanced`` are lists, replaced whole by the level above, and
``sections`` and ``questions`` merge by id. The pointer refuses it, as it
refuses every policy key. ``--level store`` and ``--level store-repo`` write
the store's own level and this repository's block (``write_store_settings``'
``top`` and ``repo``, each with its removals).

**Built (ADR-017 D2, increment 1): the reading half.** A resolved
``Manifest`` keeps its config levels as read, ``Manifest.levels``, lowest
first, each with the provenance label its values carry (``user:``,
``store:<name>``, ``store:<name>#<identity>``, ``repo:<file>``), so what one level
itself sets can be told from what resolves. ``core/questionnaire`` reads it
for a question's current value at its target level, and reads the levels a
key may be held at off the rules above: the user level refuses ``project``,
``records`` (``core/home.PROJECT_SPECIFIC``) and ``docs.adopt.source``; in a
store project the repo level is the pointer, holding only
``version``, ``store`` and ``records`` (``core/stores.POINTER_KEYS``), and the
store's own level and its block for the repository hold the rest. Nothing is
written, and no resolved value changes.

The user level (ADR-014 D3, 5a)
-------------------------------

**Built (increment 2).** ``~/.invariant/config.yaml``, in the directory
``$INVARIANT_HOME`` moves (ADR-007), is the user level of the configuration.
``core/home`` reads it, and is the one resolution of that directory: the
oracle's ``oracle_home`` asks it, so the oracle's index and the user config
always sit side by side. Its shape:

.. code:: yaml

   version: 1
   store_naming: repo        # repo | url (ruling 14); read and checked
   defaults:                 # level 5a: any manifest key, below a project's own
     methodology: {gates: {coverage_min: 85}}
   repos:                    # identity -> store (D2); read and checked
     github.com/acme/widgets: {store: ~/.invariant/stores/widgets}
   chain:                    # the machine's chain limit (ADR-027 D5, increment 2)
     machine_cap: 10
   signing:                  # signed rulings (ADR-037 D2, increment 1)
     wait_minutes: 10
     signers:
       - {name: Ada, key_id: <base64url>, public_key: <base64url>,
          rp_id: mac.example.ts.net, added: "2026-11-30"}
     revoked:                # ADR-037 D13, increment 3
       - {key_id: <base64url>, revoked: "2026-12-04"}
     minimum_model: fable    # ADR-037 D22, increment 7: null = the host adapter's
     model_ladder: [haiku, sonnet, opus, fable]   # lowest first; null = the adapter's

Its ``defaults`` are merged as layer 5a, **below** the project's own manifest,
for in-repo projects too (ruling 19), so a key the project sets always wins.
A profile named there selects the profile unless the project names one. With
no file, or none of these keys written, the level is empty and nothing
resolves differently. Every value it supplies carries the label
``user:<path>``, the home spelled ``~`` where it lies under the user's home
directory, so ``config show --provenance`` names it; ``doctor``'s ``user defaults``
row lists every one with its key, or says there is none
(``Manifest.user_level_values``). A default a higher level overrides changed
nothing, so it is in neither.

``chain`` is the one block that is the machine's, not a default for every
project: ``machine_cap`` bounds the chained sessions live at once across every
project (:need:`DEC_ADR_027_D16`), which no project's level could say; unset,
there is no cap (:need:`DEC_ADR_038_D4`).

``signing`` is the user's own (:need:`DEC_ADR_037_D2`): the signers whose
passkeys may sign a ruling, written only by ``invariant guidelines signer
add`` at a terminal or, for a further key of a name already registered, by
the oracle page's approval (:need:`DEC_ADR_037_D12`); the keys revoked,
written only by ``invariant guidelines signer revoke`` at a terminal
(:need:`DEC_ADR_037_D13`) or on the word of a key that stays (:need:`DEC_ADR_045_I19`); and how long a ruling command waits for a signature
(``wait_minutes``, 10 by default, at most 120); and, since ADR-037 increment 7
(:need:`DEC_ADR_037_D22`), the model line: a queue entry whose model stands at
or above ``minimum_model`` on ``model_ladder`` is written only once the user
signs it (:need:`DEC_ADR_037_D23`). Each is the host adapter's when absent or
null (Claude Code: ``fable``, on ``haiku``, ``sonnet``, ``opus``, ``fable``);
a model is placed on the ladder as a forbidden model is matched, ignoring
case, and one on no rung counts as at or above the minimum. The line lives
here and in no project level, so no project's configuration moves it.
Refused at load: a key other
than ``signers``, ``revoked``, ``wait_minutes``, ``minimum_model`` and
``model_ladder``; a revoked entry that is not
a mapping of exactly ``key_id`` and ``revoked`` (a date); a key revoked twice,
or both revoked and a signer; a signer that is not a mapping of
exactly ``name``, ``key_id``, ``public_key``, ``rp_id`` and ``added``, each a
non-empty string, ``added`` a date; two signers with one ``key_id``; a
``wait_minutes`` that is not a number above 0 and at most 120; a
``minimum_model`` that is not one non-empty line of text; a ``model_ladder``
that is not a list of non-empty lines of text, or names a rung twice
(ignoring case). An agent's
Edit or Write that changes the block in any way is refused by
``config.rulings_by_user`` (:need:`DEC_ADR_037_I2`), as is any edit of the
signed-ruling log, and ``guidelines.user_rules_ruled`` verifies each signed
ruling a change adds with the keys this block holds. So is an edit that
loosens a locked setting in any file a level is read from, this one's own keys
and its ``defaults`` included, and any edit of ``accepted.json`` or of the log
beside the settings (:need:`DEC_ADR_045_I17`).

The user level holds no project-specific keys except ``repos:`` (D3), so a
project's policy is never set by one operator's home directory alone. Refused
at load, naming the file: a key other than ``version``, ``store_naming``,
``defaults``, ``repos``, ``chain`` and ``signing``; another version; a ``chain`` key other
than ``machine_cap``, or a cap that is not a whole number of at least 1; ``defaults.project`` and
``defaults.records``, which say what one project is and where its records live;
a ``repos`` entry that is not a mapping naming a ``store`` path and nothing else;
and a ``store_naming`` other than ``repo`` or ``url``. A file that exists and cannot
be read is refused too; a home that is no directory reads as no user level,
because an unusable home must never change what a project resolves. A
refusal of the merged configuration that a user default contributed to names
the user level and the keys it set, since the project's own manifest never
set them.

``repos`` is what ``Manifest.locate`` reads to find a repo's store, and
``invariant store link`` writes it. ``store_naming`` is read by ``invariant store init`` when it names a new store (ruling 14).

Finding the project: ``Manifest.locate`` (ADR-014 D2)
-----------------------------------------------------

**Built (increment 2).** ``Manifest.locate(start)`` is the only entry point; it
replaced ``find_root`` and ``load``. It walks up from ``start`` and asks two
questions at each level, in this order:

.. mermaid::

   graph TD
       L["a level, from start upward"] --> M{".claude/invariant.yaml here?"}
       M -- yes --> IR["an in-repo project, exactly as before:<br/>5a the user's defaults, 5c that file"]
       IR --> DQ{"does that file place a record of<br/>DATA_STORE_RECORDS in a store?"}
       DQ -- no --> IRD["done: no store lookup"]
       DQ -- yes --> DS["its data store: the user level's<br/>repos.identity.store, no level layered;<br/>none here: the record unavailable"]
       M -- no --> G{"a git top level (.git here)?"}
       G -- no --> U["the next level up"]
       G -- yes --> P{"a pointer .invariant.yaml here,<br/>or does the identity have a store?"}
       P -- neither --> U
       P -- yes --> S["a store project, rooted here:<br/>5a user, 5b store and store#identity, 5c pointer"]
       U --> L
       U -- "past the filesystem root" --> N["nothing found: refused naming<br/>invariant init and invariant store link,<br/>or the defaults when not required"]

The nearest answer wins, so a linked repo nested inside an in-repo project
finds its own store first, and a plain git repository nested in one is
walked past as it always was. A repo names its store at the first of:

1. its pointer's ``store:``, a path, ``~`` expanded, relative to the repo root;
   or a remote (a URL, or git's ``user@host:path``), found through the user
   level's entry for the identity that ``invariant store clone`` registered
   (ADR-014 D7, increment 5a);
2. the user level's ``repos.<identity>.store``, relative to the user config's
   directory, where the identity is the normalised origin, else the local ID
   (D4);
3. the user level's entry for the repo's local ID, when the repo now has an
   origin that entry is not keyed on: a remote added after the link. The
   lookup still answers, and ``doctor``'s ``repo identity`` row says so and
   offers ``invariant store link --update``. Nothing re-keys by itself.

A store that is named and absent, or that has no ``invariant.yaml``, is refused
naming both. The first clone of a store on a machine is explicit (ADR-014 D7,
ruling 18, built in increment 5a): an absent store's refusal names the
command, ``invariant store clone <remote>``, with ``--path`` and the folder
when a path named it, and a pointer naming a remote with no registration here
is refused naming ``invariant store clone`` with that remote. Nothing clones
implicitly. **A store must list the repo under ``store.repos``**,
by its identity, or by its local ID when the pointer names it; otherwise the
lookup refuses, naming the store, the identity and the line to add, so a
wrong link cannot make one project's gates read another project's records.
While a ``store migrate`` is under way (ADR-014 increment 7a), the refusal
also names the session moving the project, its worktree and the commands that
finish it, read from ``<state root>/migrate.json``
(``core/storemigrate.marker_note``): mid-way through ``--to repo``, the main
checkout finds neither home (ADR-020 D3). ``session merge`` and ``session
resume`` run there all the same, reading the project from the session's
worktree (increment 7b).

**Built (ADR-035 increment 1; :need:`DEC_ADR_035_D5`,
:need:`DEC_ADR_035_D12`, :need:`DEC_ADR_035_I1`).** An in-repo project's
**data store.** ``Manifest._in_repo`` asks for a store only when the
in-repo manifest's own ``records`` place a record of ``DATA_STORE_RECORDS``
in one ("Records and their locations", above); an in-repo project that
places none resolves byte for byte as before. The lookup is the user
level's alone, by the repository's identity, the second and third steps
above (``find_store`` with no pointer): the repository pointer is never
read for an in-repo project, and the committed manifest names no path.

- **The guard holds.** The store must list the identity under
  ``store.repos`` (``store_levels``), or the configuration is refused at
  load, naming the store, the identity and the line to add: a wrong link is
  not a missing store.
- **The block is empty.** The repository's entry under ``store.repos`` must
  be ``{}``: a key there is refused at load, naming it, since it would load
  and do nothing. Nothing of the store is layered (no 5b): the in-repo
  manifest stays the project's one level above the user's defaults.
- **Not on this machine.** With no link for the identity, a repository
  with no identity, or a link naming a folder that does not exist, the
  configuration loads: ``Manifest.data_store`` is ``None`` and
  ``Manifest.unavailable_records`` names the record with the reason and
  ``invariant store link <path>``. A folder that exists but holds no
  ``invariant.yaml`` is no store, and is refused as above, as is a store
  that does not list the identity. ``core/stores`` tells the absent folder
  apart by its own refusal, ``StoreAbsent``, a ``ManifestError``.
- ``invariant store link <path>`` is accepted in an in-repo project whose
  manifest places a record in a data store, and writes the user level's
  link as it does for a store project; ``store init`` there is still
  refused. ``doctor``'s ``data store`` row names the store found or not,
  the identity it lists, its hooks, whether its queue path is clean, and,
  with no remote, that the queue lives on this machine only
  (:need:`DEC_ADR_035_D11`).

The levels of a store project (D3), later wins:

+-------+------------------------------+-----------------------------------+
| Level | Source                       | Label                             |
+=======+==============================+===================================+
| 5a    | the user's ``defaults``      | ``user:~/.invariant/config.yaml`` |
+-------+------------------------------+-----------------------------------+
| 5b    | the store's                  | ``store:<name>``                  |
|       | ``invariant.yaml``, without  |                                   |
|       | its ``store`` block          |                                   |
+-------+------------------------------+-----------------------------------+
| 5b    | that file's                  | ``store:<name>#<identity>``       |
|       | ``store.repos.<identity>``   |                                   |
|       | block                        |                                   |
+-------+------------------------------+-----------------------------------+
| 5c    | the pointer's ``records``,   | ``repo:.invariant.yaml``          |
|       | when there is a pointer      |                                   |
+-------+------------------------------+-----------------------------------+

``<name>`` is the store's folder name, shown for reading only: a store is
matched by identity, never by its name. The repo level is never required:
a store project with no pointer resolves from 5a and 5b. The manifest's
``path`` is the pointer when there is one, else the store's ``invariant.yaml``;
its ``root`` is the repo's git top level, where commands run; its ``store`` says
which store, how it was named, and the key it is listed under. The state
root does not move: it is still the repo's git common directory.

**The pointer is minimal by design.** It may hold ``version``, ``store`` and
``records``, and any other key is refused naming it, so a store project's
policy lives in its store and is reviewed there. A pointer alone, with no
store and no link, still makes a project, resolved from the user level and
the library's defaults.

**Refused in a project defined by a pointer alone: ``guidelines.baseline``.**
Until increment 4c-2 the shrink gate read the base branch's manifest at
``.claude/invariant.yaml`` in the repo, so a baseline was refused in any
project whose manifest was not in its repository. It now reads the base's
manifest where the project's level lives (``Manifest.location``), so a store
project's baseline loads (:need:`DEC_ADR_014_I4C2`). A pointer may set no
policy key, so with no store a baseline could come only from the user level,
which no base branch holds; that one case stays refused.

The store's own ``invariant.yaml`` may also not set ``store_naming``: a store is
named when ``store init`` creates it, before any store level exists, so only
the user level's ``store_naming`` is read (ruled 2026-11-06, ADR-014 D2).

A refusal about a project the walk found names it: ``ManifestError`` carries
``project_root`` and ``manifest_path``, which ``doctor`` prints and the CLI's
cross-project lookup uses (ADR-011). Two questions are asked of ``locate``
rather than of a file's existence: ``Manifest.is_project_root(path)``, which
the oracle's five checks ask (ADR-014 D10; an in-repo manifest still answers
by its existence alone, and a store project that does not load is still a
project), and ``set_by_project(key)``, whether the repo or store level set a
value, which the oracle's index asks to decide whether a project named
itself.

``invariant config show`` prints the fully resolved configuration with the
provenance of each value, because "why is this rule blocking me" must be
answerable without reading the library's source.
