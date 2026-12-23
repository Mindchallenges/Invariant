What the privacy gate reads, and what is allowed
================================================

``privacy.scope`` is a list of two kinds of entry:

- **Keywords**, which resolve through ``paths.*`` so the scope follows the
  declaration: ``docs`` → ``paths.docs``; ``memory`` → ``paths.memory`` **and**
  ``paths.memory_index`` (the generated index is a concentrate of exactly the
  text the memory scope protects, and was the unscanned second copy —
  AUD-15); ``reports`` → ``paths.reports`` (the one rendering of the raw stats
  store that leaves the machine); ``commit_messages``, which scans ``git commit``
  messages in every spelling git accepts (DEC_ADR_024_D4): every ``-m`` and
  ``--message[=]``, a value attached (``-mfix``), inside a cluster (``-am``)
  or after an abbreviated long option (``--mess=``), joined as git joins
  them, each a paragraph, so a later ``-m`` is read and the last is the
  trailer block (BUG_132); ``-F <file>`` by reading the file; and each
  ``--trailer`` value. What the command names and git does not write (a value
  a ``--no-message`` drops, every ``-F`` but the last) is read as well, the
  noisy side; the trailer block is read from what git writes. The commit's
  words end at the shell operator that ends the command, and at ``--``, and
  are read as bash hands them to git (quotes removed, ``$'...'`` decoded, a
  backslash-newline joined; an operator character inside quotes is a
  word's). A relative ``-F`` path after a ``cd`` in the same command is
  refused: the hook cannot follow the directory change. A message the gate is configured to scan and
  cannot read (``-F`` on an absent file, ``-F -`` from stdin, a message git
  opens an editor for, a ``-t`` template git writes unedited) FAILS rather
  than passing unread, in the same do-not-relax convention as the git helpers
  (AUD-09), and so does a combination git itself refuses (``-m`` with ``-F``,
  ``-C`` or ``-c``, for one), which makes no commit. Text git copies from a
  commit the repository holds (``-C``, ``--amend --no-edit``, the subject
  ``--fixup`` and ``--squash`` name) is not read: it is in history already.
  When the same command writes the
  ``-F`` file — a ``>``, ``>>`` or ``>|`` redirect (a heredoc-fed ``cat >`` included)
  or a ``tee [-a]`` argument landing on the path git would read — the refusal
  names that cause: the hook runs before the command, so the file cannot
  exist yet, and the remedy is to write it in a separate call first, or use
  ``-m``. Any write it does not recognise keeps the generic wording (BUG_067).
  The one line a message carries that the gate does not read is the host's
  own attribution trailer, in the message's trailer block and in the shape
  the host adapter declares (DEC_ADR_024; "Privacy allow", below); a
  ``--trailer`` value is never admitted as it;
  ``all``, which scans everything.
- **Literal project-relative path prefixes** — any entry that is not a
  keyword. This is how a project widens scope beyond what ``paths.*`` names:
  a repository whose ``paths.docs`` is ``docs/architecture`` can declare ``docs/``
  so its audits and ADRs — committed prose where a leak is just as permanent —
  are scanned too (AUD-15). This library's own manifest does exactly that.

Privacy allow
-------------

``privacy.allow`` answers a different question from ``privacy.scope``: not which
places are read, but which matches inside them are not findings. It used to
hold only literal values, each exempting any match that contains it wherever
it appears — the right reach for a value that is public everywhere (the
project's own repository address), and far too wide for a place that is
legitimately full of matches. A consuming project's exceptions register
named three such places: vendored third-party canvas assets (every finding
under one prefix), a test tree of reserved-domain URLs and synthetic
identifiers (some patterns only, under one prefix), and captured pages (every
finding under one prefix). Expressed as values, each would have exempted the
same strings in the project's documents too.

So an entry is one of two kinds:

.. code:: yaml

   privacy:
     allow:
       - "github.com/acme/widgets"          # a value, everywhere
       - paths: ["design/vendor/"]         # required, non-empty
         patterns: [links, clock_times]    # optional: only these pattern names
         values: ["example.com"]           # optional: only matches containing one
         reason: "register entry 3"        # required

.. mermaid::

   graph TD
       M["a match, its pattern name,<br/>and the path of the text, if any"] --> T{"on a line of a commit message's<br/>trailer block that a trailer the host<br/>declares admits (DEC_ADR_024)?"}
       T -- yes --> X
       T -- no --> V{"contains a<br/>plain value?"}
       V -- yes --> X["not a finding"]
       V -- no --> P{"does the text<br/>have a path?"}
       P -- "no: a commit message,<br/>a note, a value" --> F["a finding"]
       P -- yes --> R["spell it project-relative<br/>(project_relative, against the root)"]
       R --> O{"inside the project?"}
       O -- no --> F
       O -- yes --> E{"some scoped entry: path under one of its paths<br/>(glob_matches) AND pattern named, if given<br/>AND a value contained, if given?"}
       E -- yes --> X
       E -- no --> D{"is the text the manifest itself, and the match<br/>exactly a value some scoped entry declares?"}
       D -- yes --> X
       D -- no --> F

Seven properties are deliberate:

- **The host's attribution trailer is not an allow entry** (DEC_ADR_024,
  BUG_127). The host adapter declares the trailers it asks agents to append,
  each a token and the whole shape of its value; for Claude Code that is
  ``Claude-Session`` and a link to the host's own ``claude.ai/code/session_``
  path. The CLI hands the declarations to the rule context, and
  ``PrivacyScanner.scan_message`` skips a line only when it sits in the
  message's trailer block (the last paragraph, not the subject, every line
  ``Token: value``; with ``-m``, the last ``-m``), carries a declared token
  spelled exactly, and its
  value matches the declared shape whole. The lines are git's: a message
  holding a line break git does not honour admits nothing. Nothing a project writes is
  needed, and nothing reaches further: the same link in the body, after the
  block, under another token or with more after the session id is a finding,
  as is a forged link under the host's token, and a document, memory, report
  or staged file is read as before. A store commit's message is read the same
  way, by ``privacy.clean`` and by the store's own screen (DEC_ADR_024_D5; "A
  store's privacy screen", above).
- **A scoped entry needs a place.** Text scanned without a path — a commit
  message, a handoff note, a guidelines verdict note, a value the oracle
  masks — is reached by plain values only. The sweep used to scan its commit
  message as though it were a file called ``commit message``; it now scans it
  path-less and only *names* it so in what it prints.
- **Paths are compared project-relative, whatever the caller held.** An
  absolute path is spelled against the manifest root through
  ``project_relative``, the same normaliser every declared path goes through;
  one under no checkout it knows is outside the project and no scoped entry
  reaches it — the noisy side, not the silent one. A relative path is taken
  as already project-relative, which is how every caller spells one (a
  staged path, a path on the review boundary, a generated file's target).
  ``invariant privacy scan`` resolves what was typed against the directory it
  was typed in before scanning, and reports in the spelling it was given.
- **Declared paths are globs, matched by ``glob_matches``.** A prefix is a
  path segment, not a string prefix: ``design/vendor/`` does not reach
  ``design/vendored/``.
- **Every malformed entry refuses the manifest at load** — an unknown key, an
  unknown pattern name, an empty ``paths``, ``patterns`` or ``values``, a missing
  ``reason``, a path that is absolute, climbs out with ``..``, or names the
  project root. Each would otherwise load and match nothing (the finding it
  was written for keeps blocking with no word why) or match everything (the
  root, which a plain value already says more honestly). A bare string given
  for the whole list is refused for the same reason the glob lists are: it
  would be iterated character by character, and a single letter allows
  almost every match. A pattern name that exists but is not enabled is
  accepted; the entry takes effect if the pattern is.
- **``reason`` is required** because a scoped entry is the widest exemption the
  manifest can state, and the manifest is where a reviewer reads it.
- **A manifest does not flag the values it declares** (BUG_110). A scoped
  entry's paths do not reach the manifest that declares the entry, so a values
  list could never be clean once ``privacy.scope`` covered the manifest. When the
  text scanned is the manifest, a match exactly equal to a value of any scoped
  entry is not a finding, whichever pattern it trips and whatever that entry's
  ``patterns`` narrow to, because the value is the operator's own literal. The
  edges are these:

  - **Equality, not the containment a plain value or ``values`` uses elsewhere**,
    so a declared ``10.`` excuses no address beginning with it. Trailing quote,
    comma and bracket punctuation is stripped from the match first, because
    ``links`` runs to the next space. So a URI in a spaced flow list is excused,
    and two written with no space between them are one match that stays a
    finding: the noisy side.
  - **Position is not seen.** The same declared value written elsewhere in the
    manifest, outside the allow list, is excused too.
  - **The values are the loaded list, never the scanned text.** A new
    address-shaped value still needs the inline marker on the edit that first
    adds it, since the edit gate builds its scanner from the manifest on disk,
    which does not hold the value yet. The commit gate reads the same disk, so
    a value that reached it by a route no edit gate saw counts as in force at
    the commit, as a plain allow string already does. This is a property of the
    scanner alone: BUG_063, below, still governs a merge.
  - **The path is the manifest's own**, spelled once at construction through
    ``project_relative`` against the root. ``from_manifest`` hands it over, and a
    scanner built without it has no such excuse. The same value in any other
    file with no covering entry stays a finding.

Out of scope here and still open: BUG_063, a session merge reads
``privacy.allow`` from the manifest the merge replaces, so an entry cannot land
with the content it allows. Scoped entries share that limit; they do not
widen it.

The gate reads every payload shape the edit tools produce: ``content``
(Write), ``new_string`` (Edit), ``edits[].new_string`` (MultiEdit) and
``new_source`` (NotebookEdit). The last two were unscanned while the isolation
rules fired on all four tools, so the same data that blocked a ``Write`` passed
through a ``MultiEdit`` untouched (AUD-06).

The exemption marker, and how far it reaches
--------------------------------------------

Every gate needs an escape hatch for the case it gets wrong, and this one is a
string written into the text being scanned: ``invariant: allow-privacy``. The
spelling lives in exactly one place — ``EXEMPTION_MARKER`` in ``core/privacy`` —
read both by the scanner and by the rule that prints the advice, so the two
cannot come to disagree about it.

**The rule, in one sentence:** a marker exempts its own line; and when nothing
but comment punctuation precedes it on that line, it also exempts the rest of
the block it opens and the whole of the next block, where a block is a run of
consecutive non-blank lines.

.. mermaid::

   graph TD
       M["a line carrying the marker"] --> Q{"anything alphanumeric<br/>to its LEFT?"}
       Q -- yes --> INLINE["INLINE — that line, and no other"]
       Q -- no --> BLOCK["BLOCK — that line,<br/>the rest of its own block,<br/>and the whole of the NEXT block"]
       BLOCK --> STOP["the blank line after the next block<br/>ends the reach; nothing beyond it"]

The inline half is the older of the two and is unchanged. It is the right form
in source code, where every language has an inline comment, and it is what the
``allow`` list is not: ``privacy.allow`` exempts a literal string everywhere it
appears, and a marker exempts a *place*.

The block half exists because the inline form is unwritable in the markup this
gate mostly scans. ``privacy.scope`` defaults to documents, memories and reports
— all prose — and **reStructuredText and Markdown have no inline comment**: a
comment there owns its line. So the only way to exempt a finding in prose was
to append the marker to the prose itself, where it renders into the published
output. One consuming project shipped six of those, visible in its built HTML
as parentheticals, before this was fixed (BUG_045).

**A block and not a line**, because in RST the marker cannot be put next to
what it covers. A comment inserted mid-paragraph *splits the paragraph*; a
comment inserted between list items *ends the list* and starts a second one.
Both change the rendered output, which is the thing the marker exists to leave
alone — so the comment can only go before the whole block, and in practice the
finding is mid-block every time. A one-line reach would exempt nothing that
needs exempting.

**Two blocks and not the rest of the file, or of the section**, because the
reach is the whole risk. A marker is a place a real leak can be parked, so its
cover has to be something a reviewer reading the diff can see the end of. Its
own block is included so that a comment wrapped over two lines covers what
follows it rather than only itself, and the reach runs FORWARD only — a line
above the marker in the same block is still scanned. Blank lines between the
marker and the block it covers are skipped, because RST needs one to close the
comment; what follows them is still exactly one block.

A file can be exempted only by marking every block in it, which is a diff full
of markers rather than a single line nobody notices. That is the intended
trade: the escape hatch is cheap to use honestly and conspicuous to abuse.

Two things the engine deliberately does not know. It does not parse markup, so
whether the marker's line is *really* a comment is the author's problem — a
bullet beginning with the marker is block-scoped and also renders. And a
comment is still source text: Sphinx keeps the marker out of every rendered
page, but a published ``_sources`` mirror or a machine-readable export of the
directive bodies carries the source verbatim, as it does for the inline form.
