ADR-012: Context to ``cochange``, pair form
===========================================

Context
-------

A project's coding guidelines are still prose. A downstream iOS project keeps
39 compliance items (a two-part Boy-Scout rule and rules 1–37) in one
reStructuredText checklist that two agents are told to read. The design agent
enforces the build-time subset; the review agent marks every rule ``[BLOCKER]``,
``[WARN]``, ``[OK]`` or ``[N/A]`` in its report. Everything ADR-001 said about
prose-as-control-flow is true of that checklist:

1. **Nothing records that a rule was applied.** The report is text the parent
   relays. No artifact says which rules were evaluated against which lines.
2. **A verdict cannot be audited against the diff.** ``[OK]`` on "views never
   touch concrete services" carries no citation, so a reader cannot tell a
   checked rule from a skipped one.
3. **Rule edits are ungated.** The checklist is a document anyone edits on any
   lane. The agent copies that read it were edited by hand too, and BUG_051
   shows what an install did to those edits.
4. **The outcome depends on the model.** Which rules get applied, and how
   carefully, varies with whichever model reads the prose that day. The engine
   has no way to tell a careful run from a careless one.

The user's standing goal answers the fourth point, in their words: "my goal was
always to have a model agnostic tool that can follow the steps regardless of
the LLM behind". Determinism comes from the engine, the gates and the
evidence, never from pinning a model. The shipped ``compliance-reviewer``
currently carries ``model: sonnet`` in its frontmatter, which is a model id a
shipped asset depends on. That pin contradicts the goal and is removed by A6
and A7 below.

What the checklist is made of
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Deliverable B1 sorted the downstream project's 39 items by the check each one
needs, with live hit counts taken read-only:

+--------------------+-------+--------------------+--------------------+
| Kind               | Count | Items              | What it showed     |
+====================+=======+====================+====================+
| Already owned by   | 4     | Boy-Scout scope,   | The checklist      |
| the engine         |       | coverage floor,    | restates gates the |
|                    |       | risk assessment    | engine already     |
|                    |       | present, simulator | runs.              |
|                    |       | destination        |                    |
+--------------------+-------+--------------------+--------------------+
| Pattern, regex is  | 7     | inline backlog     | Needs comment and  |
| enough             |       | TODOs, destructive | string awareness,  |
|                    |       | SQL in migrations, | path scoping and   |
|                    |       | Application        | reasoned           |
|                    |       | Support writes,    | exceptions. One    |
|                    |       | test frameworks in | destructive-SQL    |
|                    |       | production code, a | hit is a           |
|                    |       | tag prefix on one  | legitimate final   |
|                    |       | import path,       | drop; one emoji is |
|                    |       | emoji, "removed"   | a real data value. |
|                    |       | comments           |                    |
+--------------------+-------+--------------------+--------------------+
| Pattern needing a  | 5     | views using        | Needs to know the  |
| syntax tree        |       | singletons, bare   | enclosing          |
|                    |       | debug guards,      | declaration, not   |
|                    |       | identity text that | just the token.    |
|                    |       | must be tappable,  | The singleton rule |
|                    |       | eager iteration    | alone has about 73 |
|                    |       | over a collection, | hits in 56 files.  |
|                    |       | snapshots of       |                    |
|                    |       | nondeterministic   |                    |
|                    |       | views              |                    |
+--------------------+-------+--------------------+--------------------+
| Co-change or       | 5     | structural change  | "If X changes, Y   |
| registry           |       | needs docs, a      | must change too",  |
|                    |       | container member   | or "if X is listed |
|                    |       | needs its two      | in registry R".    |
|                    |       | mocks, a new       | The plan's three   |
|                    |       | screen needs a     | kinds had no home  |
|                    |       | design handoff, a  | for these.         |
|                    |       | production edit    |                    |
|                    |       | needs a test diff, |                    |
|                    |       | a file in an open  |                    |
|                    |       | duplication entry  |                    |
+--------------------+-------+--------------------+--------------------+
| Judgement          | 18    | data-safety        | Several reduce to  |
|                    |       | patterns, store    | "this invariant is |
|                    |       | placement,         | backed by a test". |
|                    |       | cardinality        |                    |
|                    |       | invariants, reload |                    |
|                    |       | and cache policy,  |                    |
|                    |       | robustness and     |                    |
|                    |       | design             |                    |
|                    |       | conformance,       |                    |
|                    |       | single source of   |                    |
|                    |       | truth, and others  |                    |
+--------------------+-------+--------------------+--------------------+

Two lessons from B1 shape this record. First, the project is one Swift module
of about 1,070 files with one app target, so its layer boundaries are
folder-to-type references, not imports. A file-import scan cannot express
them; that needs a symbol index. Second, the ratchet is not optional: one rule
already has dozens of existing hits, and a gate that blocks on them on day one
gets switched off.

Amendment: check-kind sub-schemas (accepted 2026-10-27)
-------------------------------------------------------

**Status: accepted.** DN-A asked for concrete schemas for the three kinds A2
increment 1 refused (``boundary``, ``cochange``, ``judgement``), so that A2
increment 2 had something exact to validate. The amendment was drafted with
fourteen open choices. The user ruled on all of them on 2026-10-27 and took
the recommendation every time except DN-A3. There, a boundary has two
polarities and no carve-out. A2 increment 2 validates everything below (D3,
"As built: A2 increment 2"). A3 evaluates the ``boundary`` and ``cochange``
kinds, and A4 evaluates ``judgement``.

What the schemas must carry
~~~~~~~~~~~~~~~~~~~~~~~~~~~

The schemas are fitted to the downstream project's 39 items as B1 sorted them,
and to this repository's own layering scans:

+----------------------+----------------------+---------------------------+
| B1 kind              | Items                | How each is written under |
|                      |                      | this amendment            |
+======================+======================+===========================+
| Owned by the engine  | 0a Boy-Scout scope,  | ``engine``. Under the     |
| (4)                  | 0b coverage floor, 2 | pure ratchet 0a has no    |
|                      | risk assessment, 26  | engine gate, so the       |
|                      | simulator            | project decides whether   |
|                      | destination          | to keep it as             |
|                      |                      | ``judgement``             |
|                      |                      | (Consequences).           |
+----------------------+----------------------+---------------------------+
| Pattern, regex (7)   | 4, 8, 18, 27, 28,    | ``pattern``, as built in  |
|                      | 31, 33               | increment 1.              |
+----------------------+----------------------+---------------------------+
| Pattern, syntax tree | 5, 6, 19, 20, 25     | ``judgement`` over the    |
| (5)                  |                      | same ``applies_to`` until |
|                      |                      | a syntax engine ships     |
|                      |                      | (ruling 3).               |
+----------------------+----------------------+---------------------------+
| Co-change or         | 1 docs, 7 two mocks, | 1 is better written as    |
| registry (5)         | 23 design handoff,   | ``engine: docs.updated``, |
|                      | 24 test diff, 35     | which already asks it. 7, |
|                      | duplication registry | 23 and 24 are the         |
|                      |                      | ``cochange`` pair form.   |
|                      |                      | 35 is the registry form.  |
+----------------------+----------------------+---------------------------+
| Judgement (18)       | 3, 9–17, 21, 22, 29, | ``judgement``. 36 and 37  |
|                      | 30, 32, 34, 36, 37   | each bundle several       |
|                      |                      | obligations. One verdict  |
|                      |                      | answers one rule, so they |
|                      |                      | are written as several    |
|                      |                      | rules (for example        |
|                      |                      | 36a–36d), each with its   |
|                      |                      | own evidence.             |
+----------------------+----------------------+---------------------------+
| Boundary             | 5 and 37's           | A single-module Swift     |
|                      | structural half      | app's layers are          |
|                      |                      | folder-to-type            |
|                      |                      | references, which need    |
|                      |                      | ``symbols``. In v1 they   |
|                      |                      | are ``judgement``. The    |
|                      |                      | first user of             |
|                      |                      | ``boundary`` is this      |
|                      |                      | repository: "nothing in   |
|                      |                      | ``core/`` imports         |
|                      |                      | ``oracle/``" and "no      |
|                      |                      | ``hosts`` to ``oracle``   |
|                      |                      | arrow", which the suite   |
|                      |                      | checks today with         |
|                      |                      | hand-written import       |
|                      |                      | scans.                    |
+----------------------+----------------------+---------------------------+

Every kind keeps the common rule keys exactly as increment 1 validates them.
In particular, ``applies_to`` is always the set of files the rule is *about*. The
schemas below reuse it instead of adding a second "source" glob. One spelling
of "which files" goes through ``project_relative`` and one matcher, so a rule
cannot disagree with itself about scope.

``boundary``
~~~~~~~~~~~~

"Does a changed file under ``applies_to`` reference a project file this rule
does not let it reference?" A rule states that in one of two polarities
(DN-A3), and states exactly one:

- **``forbid``**, a deny-list. A reference to a file matching any of its globs
  is a finding.
- **``only``**, an allow-only list. A reference to a project file matching none
  of its globs is a finding. The list is read as written: a rule whose files
  may reference their own layer lists that layer, so nothing is allowed
  implicitly.

There is no carve-out form: no ``allow`` inside ``forbid``, and no ``forbid``
beside ``only``. A rule that needs one names the narrower globs instead, or it
is written as two rules.

+------------+------------------+------------------+------------------+
| Key        | Type             | Required         | Validation       |
+============+==================+==================+==================+
| ``kind``   | ``boundary``     | yes              |                  |
+------------+------------------+------------------+------------------+
| ``engine`` | string           | yes, no default  | ``imports``      |
|            |                  |                  | only.            |
|            |                  |                  | ``symbols`` is   |
|            |                  |                  | refused as       |
|            |                  |                  | deferred (ruling |
|            |                  |                  | 3), and any      |
|            |                  |                  | other value is   |
|            |                  |                  | refused naming   |
|            |                  |                  | the boundary     |
|            |                  |                  | engines.         |
+------------+------------------+------------------+------------------+
| ``forbid`` | list of glob     | exactly one of   | Non-empty. A     |
|            | strings          | ``forbid`` and   | bare string is   |
|            |                  | ``only``         | refused (the     |
|            |                  |                  | AUD-08           |
|            |                  |                  | precedent). Each |
|            |                  |                  | glob must be a   |
|            |                  |                  | non-empty        |
|            |                  |                  | project-relative |
|            |                  |                  | path glob        |
|            |                  |                  | (DN-A2): an      |
|            |                  |                  | absolute glob,   |
|            |                  |                  | or one whose     |
|            |                  |                  | ``..`` climbs    |
|            |                  |                  | out of the       |
|            |                  |                  | project, is      |
|            |                  |                  | refused. A glob  |
|            |                  |                  | identical to one |
|            |                  |                  | in               |
|            |                  |                  | ``applies_to``   |
|            |                  |                  | is refused,      |
|            |                  |                  | because every    |
|            |                  |                  | file would then  |
|            |                  |                  | forbid itself.   |
+------------+------------------+------------------+------------------+
| ``only``   | list of glob     | exactly one of   | The same as      |
|            | strings          | ``forbid`` and   | ``forbid``,      |
|            |                  | ``only``         | except that a    |
|            |                  |                  | glob may repeat  |
|            |                  |                  | one in           |
|            |                  |                  | ``applies_to``,  |
|            |                  |                  | which is how a   |
|            |                  |                  | layer allows     |
|            |                  |                  | references       |
|            |                  |                  | within itself.   |
+------------+------------------+------------------+------------------+

Both keys present, or neither, is refused.

.. code:: yaml

   - id: layers.core-never-imports-oracle
     section: layers
     title: Nothing in core imports the oracle
     statement: >
       The engine works whether or not the oracle is ever used, so no module
       under core reaches into oracle.
     severity: blocker
     phases: [review, landing]
     applies_to: ["src/invariant/core/**/*.py"]
     check:
       kind: boundary
       engine: imports
       forbid: ["src/invariant/oracle/**"]

   - id: layers.core-references-only-core
     section: layers
     title: core references nothing above core
     statement: A module under core imports only other modules under core.
     severity: blocker
     phases: [review, landing]
     applies_to: ["src/invariant/core/**/*.py"]
     check:
       kind: boundary
       engine: imports
       only: ["src/invariant/core/**"]

A finding is one (referencing file, referenced file) pair. The adapter's
``references`` answer names project-relative files, and an import the adapter
resolves to nothing in the project (a third-party package) is outside the
kind. A file the adapter cannot answer for fails as unanswerable. It does not
pass, as with a pattern rule whose adapter has no mask (D4). A file of a kind
that cannot import has nothing to answer for and passes
(:need:`DEC_ADR_012_B188`). Rule-level
``exceptions`` exempt a *referencing* path, and they stay the only escape.
Fingerprinting a finding needs the referencing line's text (D6), so A3 refines
D4's ``Adapter.references(path) -> set[str] | None`` to return the line beside
each target.

``cochange``, pair form
~~~~~~~~~~~~~~~~~~~~~~~

"If a file under ``applies_to`` changed in this way, did the files ``then`` names
change too?" It is evaluated over ``core/rules._changed_set``, and an
unestablished changed set fails, as it does for ``docs.updated``.

+-----------------+----------------+-----------------+---------------------+
| Key             | Type           | Required        | Validation          |
+=================+================+=================+=====================+
| ``kind``        | ``cochange``   | yes             |                     |
+-----------------+----------------+-----------------+---------------------+
| ``form``        | ``pair``       | yes             | ``pair`` or         |
|                 |                |                 | ``registry``, and   |
|                 |                |                 | it selects the key  |
|                 |                |                 | set, so an unknown  |
|                 |                |                 | key is refused per  |
|                 |                |                 | form.               |
+-----------------+----------------+-----------------+---------------------+
| ``when``        | mapping        | yes             | Keys ``change``,    |
|                 |                |                 | ``match``, ``in``.  |
|                 |                |                 | Unknown keys are    |
|                 |                |                 | refused.            |
+-----------------+----------------+-----------------+---------------------+
| ``when.change`` | string         | yes, no default | ``any`` (the file   |
|                 |                |                 | is in the changed   |
|                 |                |                 | set), ``added``     |
|                 |                |                 | (the file is new on |
|                 |                |                 | the branch), or     |
|                 |                |                 | ``executable`` (the |
|                 |                |                 | adapter's           |
|                 |                |                 | ``executable_text`` |
|                 |                |                 | differs, so a       |
|                 |                |                 | comment-only edit   |
|                 |                |                 | triggers nothing:   |
|                 |                |                 | BUG_026's seam).    |
+-----------------+----------------+-----------------+---------------------+
| ``when.match``  | regex string   | no              | It narrows the      |
|                 |                |                 | trigger to a file   |
|                 |                |                 | where a line the    |
|                 |                |                 | diff adds matches.  |
|                 |                |                 | It must compile.    |
|                 |                |                 | Given with ``in``,  |
|                 |                |                 | or not at all.      |
+-----------------+----------------+-----------------+---------------------+
| ``when.in``     | string         | with ``match``  | ``code``,           |
|                 |                |                 | ``comments``,       |
|                 |                |                 | ``strings`` or      |
|                 |                |                 | ``any``, as for     |
|                 |                |                 | ``pattern``.        |
+-----------------+----------------+-----------------+---------------------+
| ``then``        | mapping        | yes             | Exactly one of      |
|                 |                |                 | ``all_of``,         |
|                 |                |                 | ``any_of``,         |
|                 |                |                 | ``each``. None, or  |
|                 |                |                 | two, is refused:    |
|                 |                |                 | this is D3's "a     |
|                 |                |                 | ``cochange`` whose  |
|                 |                |                 | ``then`` names      |
|                 |                |                 | nothing".           |
+-----------------+----------------+-----------------+---------------------+
| ``then.all_of`` | list of glob   | one of three    | Non-empty, and not  |
|                 | strings        |                 | a bare string.      |
|                 |                |                 | Every glob must     |
|                 |                |                 | match at least one  |
|                 |                |                 | changed file.       |
+-----------------+----------------+-----------------+---------------------+
| ``then.any_of`` | list of glob   | one of three    | Non-empty, and not  |
|                 | strings        |                 | a bare string. At   |
|                 |                |                 | least one changed   |
|                 |                |                 | file must match one |
|                 |                |                 | of them.            |
+-----------------+----------------+-----------------+---------------------+
| ``then.each``   | path template  | one of three    | It is evaluated     |
|                 | string         |                 | once per trigger    |
|                 |                |                 | file, and the       |
|                 |                |                 | derived path must   |
|                 |                |                 | be in the changed   |
|                 |                |                 | set. The tokens are |
|                 |                |                 | ``{path}``,         |
|                 |                |                 | ``{dir}``,          |
|                 |                |                 | ``{name}``,         |
|                 |                |                 | ``{stem}`` and      |
|                 |                |                 | ``{suffix}``. An    |
|                 |                |                 | unknown token is    |
|                 |                |                 | refused, and so is  |
|                 |                |                 | a template with no  |
|                 |                |                 | token.              |
+-----------------+----------------+-----------------+---------------------+

.. code:: yaml

   # Item 24: a behaviour change needs a test diff.
   - id: tests.behaviour-change-has-test-diff
     section: tests
     title: Every behaviour change carries a test diff
     statement: A change to executable Swift code under App/ comes with a change under AppTests/.
     severity: blocker
     phases: [design, review, landing]
     applies_to: ["App/**/*.swift"]
     check:
       kind: cochange
       form: pair
       when: {change: executable}
       then: {any_of: ["AppTests/**/*.swift"]}

   # Item 7: a container member needs its two mocks.
   - id: di.container-member-updates-mocks
     section: di
     title: A new container member updates both mock containers
     statement: >
       When the dependency container gains a member, the dummy and the mock
       container gain it in the same change.
     severity: blocker
     phases: [design, review, landing]
     applies_to: ["App/Composition/PreviewDependencies.swift"]
     check:
       kind: cochange
       form: pair
       when: {change: any, in: code, match: '^\s*(var|let|func)\s'}
       then:
         all_of:
           - App/Composition/DummyPreviewDependencies.swift
           - App/Composition/MockPreviewDependencies.swift

   # Item 23: a new screen needs a design handoff.
   - id: ui.new-screen-has-handoff
     section: ui
     title: A new screen or sheet has a design handoff
     statement: A new screen or sheet lands with its handoff under design/.
     severity: blocker
     phases: [design, review, landing]
     applies_to: ["App/UI/**/*Screen.swift", "App/UI/**/*Sheet.swift"]
     check:
       kind: cochange
       form: pair
       when: {change: added}
       then: {any_of: ["design/**"]}

   # This repository: a core module and its paired test move together.
   - id: tests.core-module-has-paired-test
     section: tests
     title: A core module change touches its paired test file
     statement: A change to src/invariant/core/X.py touches tests/test_X.py.
     severity: warn
     phases: [landing]
     applies_to: ["src/invariant/core/*.py"]
     check:
       kind: cochange
       form: pair
       when: {change: executable}
       then: {each: "tests/test_{stem}.py"}
