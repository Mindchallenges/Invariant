Where the privacy gate screens
==============================

Reading edit payloads can only ever cover writes that arrive as an edit
payload. A write made through the shell does not: a ``cat`` heredoc, a ``sed -i``,
a ``cp``, or a generator that emits a document all carry their content in a
``Bash`` command, land in the same file, and used to reach history with the gate
reporting *"nothing in privacy scope was written here"* — a sentence that is
affirmatively false on that route, and indistinguishable from a pass. In one
consuming project whose harness edits Bash-first, that was **every** edit of a
long session (BUG_027).

So the gate screens at a second point, where every route converges:

.. mermaid::

   graph TD
       W["a write"] --> E{"did an edit tool<br/>announce it?"}
       E -- yes --> P["scan the payload<br/>against privacy.scope"]
       E -- "no — shell, generator,<br/>a route nobody enumerated" --> U["not screened yet,<br/>and the verdict says so"]
       U --> C{"git commit"}
       P --> C
       C --> S["scan what is STAGED,<br/>path by path, against privacy.scope"]
       S --> H["history"]
       H --> V{"the review boundary"}
       U --> V
       V --> B["scan what this branch would put into its base<br/>— its commits, its index, its working tree"]
       B --> M["the base branch"]

The commit is the boundary that makes the answer route-independent: nothing in
a staged blob records which tool produced it, so nothing in the gate has to
enumerate them. Five properties of that scan are deliberate:

- **The whole staged blob, not the diff's added lines.** An exemption marker
  reaches a *block* (BUG_045), so a marker on an unchanged line above an added
  one is invisible to a scan of the addition alone — and the gate would block
  on a finding the project had already exempted, at a spot the author cannot
  see in the diff.
- **``privacy.scope`` decides which staged paths are read**, by the same
  project-relative prefix rules as an edit's target. A commit typed in a
  subdirectory names the same blobs, because staged paths are spelled against
  the repository toplevel — but a commit that *redirects git* does not, and
  the two look alike until you ask which index. See below.
- **A staged set or a staged blob that cannot be read FAILS**, in the same
  do-not-relax convention as ``-F`` on an unreadable message (AUD-09). This is
  the one gate whose subject cannot be recovered after the fact.
- **A deleted path is not an unreadable one.** Deletions are excluded from the
  list before any blob is read, so removing a document is not a fail-closed.
- **Bytes that do not decode carry nothing that can leak in text form** — the
  same answer ``PrivacyScanner.scan_file`` and ``invariant privacy scan`` already
  give a binary file. A commit containing a diagram is not a gate no change
  can clear.

Which index — a subdirectory and a ``-C`` are not the same case
---------------------------------------------------------------

A commit typed in a subdirectory and a commit typed as ``git -C <other> commit``
both run somewhere other than where the hook is standing, and only the first
one names the same blobs. ``-C`` changes git's working directory for the invoked
command, so it names a *different repository's index*; the gate read ``ctx.cwd``'s
and vouched for the commit anyway, reporting a scan of blobs with no relation
to what was landing (BUG_048). The message half had the smaller version of the
same blindness: a relative ``-F`` name resolved against the wrong directory.

So the repository is resolved from the command before either half runs:

.. mermaid::

   graph TD
       K["git … commit"] --> R{"does the command<br/>redirect git?"}
       R -- "no" --> W["the call's own directory"]
       R -- "-C, repeatable<br/>and cumulative" --> D["resolve each against<br/>the one before"]
       R -- "--git-dir / --work-tree" --> F["FAIL, naming the option<br/>it will not follow"]
       D --> O{"inside this project?"}
       W --> S["scan that index"]
       O -- yes --> S
       O -- "no — an unrelated checkout" --> A["scan the MESSAGE;<br/>say the content was not"]

Three properties of that resolution are deliberate:

- **``-C`` is repeatable and its paths are cumulative**, each resolved against
  the one before, so ``git -C a -C b`` runs in ``a/b``. A reader that took the
  first and stopped would land one directory up — usually a real directory
  with a real index, which makes the mistake a confident scan rather than an
  error anyone notices.
- **``--git-dir`` and ``--work-tree`` are not followed, and say so.** Resolving
  them means reproducing git's own gitdir/worktree pairing, and a half-right
  resolution reports a scan of a tree nobody asked about — the failure being
  fixed. Naming the option and failing closed is the honest floor (AUD-09).
- **A commit into a repository outside this project abstains rather than
  refusing.** ``privacy.scope`` is spelled project-relative, so it describes no
  path in an unrelated checkout and a scan there would report a scan of
  nothing. Refusing instead is what makes a project turn the rule off — which
  turns it off for the project it was meant to govern (``_is_outside_project``).
  The commit *message* is still scanned, and the verdict states that the
  content was not: a pass naming one route and silent about the other is the
  reading the bug was filed against.

The skip sentences were rewritten in the same change, because the false one is
what let the gap survive a long session unnoticed. Each route now states the
limit that actually applies to it: an edit outside scope still says nothing in
scope was written; a commit says no staged path is inside scope; a shell call
that is not a commit says it is not read as it runs and that what it writes is
screened when it is committed. A skip and a pass are different facts, and a
skip that misstates its own reason is the harder of the two to notice
(BUG_020).

The third point: the review boundary
------------------------------------

``privacy.clean`` is named by seven machines at that boundary — as ``session``'s
exit gate on ``reviewed``, and as the entry gate of the landing state
``committed`` in ``tdd``, ``bugfix``, ``spec-first``, ``docs``, ``docs-project``
(ADR-015 D2) and ``chore`` — and for a long time it screened nothing in the
six that predate ``docs-project``. Which side of the edge it sits
on moved with BUG_037 and does not matter here: both are evaluated on a
TRANSITION, and a transition evaluates a rule with an **empty payload** — no
tool name, no edit, no command that could be a commit. Every route the gate
had needed a payload a transition does not have, so the gate that the review
boundary advertises as its privacy check had never read a byte there
(BUG_047). Its abstention was at
least *visible* by then — a block-level skip renders as ``[skip:BLOCK]`` and is
counted apart (BUG_020) — but visible inertness is still inertness.

A review asks a different question from a commit, which is why it needs its own
subject rather than the commit's. A commit is one act with one index; a review
is a claim about a whole branch, and by the time the claim is made the work is
committed by construction — so the index, the only thing the commit route can
see, is normally empty there. The subject is therefore **everything this
session would put into its base branch**:

- the branch's own commits against its base (``git.branch_files``),
- the index and the working tree, for what is not committed yet,
- and whatever file set the session declared.

That union is ``_changed_set``, the same one ``docs.updated``,
``docs.diagrams_current`` and ``coverage.meets_floor`` already read at their own
end-of-phase gates. Reading it through the one helper is the point rather than
an economy: BUG_012 was a single insight implemented in one rule and not
propagated to the three beside it, and a fifth spelling of the same query is
how that recurs. It carries the refusal with it — when no base is recorded,
nothing was declared, and the branch's commits cannot be read, the changed set
is *unestablished* and the gate FAILS rather than skipping, because an
unanswered question is not a negative answer.

Three limits are deliberate, and stated because a control's edges are the part
a reader has to be able to see. Content is read from the **working tree**,
which is what the merge publishes; a path the branch added and later removed
still sits in the branch's history and is not re-read here, having been
screened at the commit that added it — the boundary that could still have
refused it. A path that no longer exists is skipped rather than failed closed,
so a review that deleted a document is not a gate nobody can clear. And a file
that is **untracked** — never staged, never committed — is in none of the three
sources, which is correct rather than a hole: nothing untracked goes into the
base branch, and the moment it is added the index carries it here and the
commit boundary screens it.

**Deliberately unchanged:** ``session.isolated_before_edit``,
``session.no_edit_in_main_checkout`` and ``pipeline.started_before_edit`` share the
same "is this an edit tool" predicate and are therefore blind to the same
route. They now *say* so instead of returning a reason-less N/A, but their
enforcement is untouched: teaching them to refuse shell commands is a
behaviour change that could wedge a live session, and it is its own scoped
decision rather than a rider on this one.

A store's privacy screen (ADR-014 D8)
-------------------------------------

**Built (:need:`ADR-014 <DEC_ADR_014>` D8, increment 6,**
:need:`DEC_ADR_014_I6` **).** Every store commit is scanned before it can
leave, with the **store's own** ``privacy`` block: the one at the top level of
the store's ``invariant.yaml``, read as the commit being judged holds it, so
an ``allow`` entry counts from the commit that adds it and never for an
earlier one. Its keys are the repository's (``patterns``, ``extra``,
``allow``, ``scope``) plus one of its own:

.. code:: yaml

   privacy:                 # the store's invariant.yaml, top level
     scope: [all]           # the default in a store (D8 item 4)
     allow: []              # paths in scoped entries are store-relative
     store:
       scan: false          # ruling 10: honoured only while the store has no remote

- **Scope in a store defaults to ``all``**, since the store is invariant's own
  record and the part of a project that can be shared. A literal entry is a
  store-relative prefix; ``docs``, ``memory`` and ``reports`` resolve through
  the store-relative ``paths.*`` its top level and its repository blocks set.
  A commit's message is always read. The repository's own content is scanned
  only as far as the scope its levels name, as before: the store's default is
  not merged into anyone's configuration.
- **A message is read as a repository commit's is** (DEC_ADR_024_D5,
  BUG_133): the host's declared attribution trailer passes in the message's
  trailer block, and nowhere else ("Privacy allow", below). ``privacy.clean``'s
  store route takes the declarations of the host the project resolves, from
  the rule context; the commit hooks, the ``pre-push`` hook and the push run
  with no project, and take those of the host the store's own level names in
  ``host.kind``, over the user level and the defaults. The ``commit-msg``
  hook reads the message file as bytes, so a line break git does not make
  reaches the scan and admits nothing, and a message holding a comment line,
  which git keeps under ``-m`` and ``-F``, admits nothing either.
- **Where it runs.** ``store push``, push after landing and the store's
  ``pre-push`` hook scan every outgoing commit, the first push after linking a
  remote the whole unpublished history; a finding refuses the push. The
  ``pre-commit`` and ``commit-msg`` hooks scan at commit time. ``privacy.clean``
  reads a store path with this block at the edit, at a commit made in the
  store and at the review boundary (``cli.rst``, ``store push`` and ``store
  hook``).
- **``privacy.store.scan: false``** turns every screen but the push's off (the
  commit hooks, and ``privacy.clean``'s reading of a store path at the edit,
  the commit and the review boundary, which says so), only while the store
  has no remote, and
  ``doctor`` names it as an active exception. Once a remote exists it is
  ignored and ``doctor`` fails until it is removed; a push always scans, and
  while the key is present it scans the whole history. ``privacy.enabled``
  does not turn the store's screen off.
- **Refused at load**, naming the level: ``privacy.store`` that is not a
  mapping, a key other than ``scan``, a ``scan`` that is not a boolean, and
  ``privacy.store`` set at any level but the store's top level (a
  repository's block in the store, an in-repo manifest, the user level),
  where nothing would read it. A store block that does not load at a commit
  refuses the push that would publish it.
