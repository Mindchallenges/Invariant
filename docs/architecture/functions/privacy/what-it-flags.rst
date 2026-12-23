What the privacy gate flags
===========================

Of the default patterns, ``links`` is the one whose concept is easiest to state
too broadly, so it is stated here: **a link is a URI whose authority names a
network host.** The authority is the axis, not the scheme.

.. mermaid::

   graph TD
       U["a candidate URI"] --> A{"is there an authority<br/>between :// and the path?"}
       A -- "no — bare or three-slash form" --> N["not a link"]
       A -- yes --> H{"does that authority<br/>name a network host?"}
       H -- "a dotted name with a<br/>TLD-like suffix" --> L["a link — flagged<br/>whatever the scheme is"]
       H -- "an IP literal, v4 or bracketed v6" --> L
       H -- "a single label with no dot,<br/>or a placeholder" --> N

An authority names a network host when it is a dotted name ending in a
TLD-like suffix, or an IP literal — v4, or v6 in brackets. Optional userinfo
before it and a port after it change nothing. That is a finding whatever
scheme carries it, which is the half worth keeping: a private scheme aimed at
a real host leaks exactly as much as a web address does, and narrowing the
pattern to an allowlist of the web's own schemes would have stopped catching
it.

An authority names no network host when it is **absent** — the bare ``file://``
form, or the three-slash local-file form — or when it is a single label with
no dot: ``applephotos://asset/<lid>``, ``scan://<uuid>/document``,
``encrypted-media://local/...``. These are documented identifier *formats*
written with placeholders. They address nothing reachable and can leak
nothing, and every one of them used to be a finding, because the pattern
matched anything before a ``://``. On two architecture documents of one
consuming project that came to 26 findings, 20 of them false — which is the
shape the module's own rule warns about: a noisy privacy gate is one that gets
disabled wholesale rather than tuned (BUG_044).

Two consequences of the test being structural, both deliberate:

- A **single-label host** — a loopback name, or a container-network service
  name — is not a finding, with or without a port. Those name the reader's own
  machine or its private network and identify nobody. The rest of that class is
  the accepted residue: a bare intranet hostname parses the same way, and a
  machine name can carry its owner's. It is accepted rather than unnoticed —
  a personal machine reaches a document far more often through its home path,
  which ``home_paths`` still catches.
- A **reverse-DNS identifier** in the authority position *is* a finding.
  Nothing in the text distinguishes it from a hostname, and where the two are
  indistinguishable this pattern errs noisy rather than silent.

The schemeless ``www.`` form and the scp-style ``user@host:path`` a git remote is
written in are separate arms and are unaffected by any of the above. The scp arm
has one excuse of its own, in "What ``emails``, ``clock_times`` and ``durations`` do
not flag" below: a scaled image name with a line number or other word after it.

What ``ip_addresses`` flags
---------------------------

``links`` is the pattern whose concept is easiest to state too broadly. This one
is the pattern whose concept is easiest to mistake for a *syntax*: **an address,
and not merely four numbers with dots between them.** A dotted quad is a shape
many things wear, and a release plan that numbers its rows four levels deep
wears it exactly — ``#10.14.6.1`` is four integers, every one at or below 255.
Measured in one consuming project's corpus: 55 matches across three documents,
zero of them addresses (BUG_053).

Nothing was broken in the regex, which is the part worth stating plainly. The
pattern matched what it said it matched. What was wrong was its breadth,
against this module's own standing instruction — *a noisy privacy gate is one
that gets disabled wholesale rather than tuned* — and the report is that
sentence coming true: the project had begun suppressing the false matches with
exemption markers, and because a marker reaches to the end of its block
(BUG_045), 58 lines were exempt from a blocking gate to silence four findings.

Two things settle a candidate locally, and only two:

.. mermaid::

   graph TD
       Q["four dotted octets"] --> L{"is it part of a<br/>LONGER dotted run?"}
       L -- yes --> N["not an address"]
       L -- no --> M{"is a reference marker<br/>written hard against it?"}
       M -- "#, § or ¶ with no space" --> N
       M -- "no marker, or a space after one" --> A["an address"]

- **Length.** A run of more than four segments is not an address. ``\b`` could
  not see this: the dot that follows a longer run *satisfies* a word boundary,
  so a five-segment row number yielded its first four segments as a finding.
  This half is structural and is not a judgement call. The guard is spelled
  around the digit rather than around the dot — reject a trailing ``.`` only when
  a digit follows it — because a trailing dot with nothing after it is how
  prose ends a sentence, and the other spelling would have cost every address
  written at the end of one.
- **A reference marker, written with no space.** ``#``, ``§`` or ``¶`` hard against
  the digits marks the number as a row or a section. **Adjacency is the whole
  of the rule**, and it is what keeps this narrow: a marker with a space after
  it opens a heading or a shell comment, either of which may be quoting a real
  address, so a spaced marker leaves the finding standing. The test is anchored
  to the text immediately left of the match rather than searched over the whole
  line, which makes it strictly tighter than the ``_TIME_FALSE_ALARM`` precedent
  it is modelled on.

Worked both ways, in the documentation ranges RFC 5737 reserves. This block
needs the exemption marker for the reason every example here needs one: a
document about what an address looks like cannot state it without writing one
down, and the must-MATCH column is address-shaped by construction.

.. invariant: allow-privacy

+------------------------------+----------------+--------------------------+
| written as                   | verdict        | why                      |
+==============================+================+==========================+
| ``#10.14.6.1``               | not an address | a marker, hard against   |
|                              |                | the digits               |
+------------------------------+----------------+--------------------------+
| ``#10.14.6.1.2``             | not an address | five segments; the       |
|                              |                | marker is not needed     |
+------------------------------+----------------+--------------------------+
| ``1.2.3.4.5``                | not an address | five segments, settled   |
|                              |                | by length alone          |
+------------------------------+----------------+--------------------------+
| ``192.0.2.10``               | an address     | nothing local argues     |
|                              |                | otherwise                |
+------------------------------+----------------+--------------------------+
| ``# 192.0.2.10``             | an address     | the space makes the      |
|                              |                | ``#`` a heading, not a   |
|                              |                | number                   |
+------------------------------+----------------+--------------------------+
| ``reachable at 192.0.2.10.`` | an address     | the trailing dot ends    |
|                              |                | the sentence             |
+------------------------------+----------------+--------------------------+
| ``192.0.2.444``              | not an address | ``444`` is not an octet  |
+------------------------------+----------------+--------------------------+
| ``v1.2.3.4``                 | not an address | held by the boundary     |
|                              |                | before the run           |
+------------------------------+----------------+--------------------------+

**The accepted residue, stated rather than discovered later.** A four-segment
row number written BARE — in a table cell, a field name, a section title — is
indistinguishable from an address by any local rule, and this pattern still
flags it. That is the same call ``links`` makes about a reverse-DNS identifier:
where the text cannot tell two things apart, this gate errs noisy rather than
silent. A project that needs those quiet has ``privacy.allow``; teaching the
engine a project-declared row-id shape is a separate decision and is not
folded in here.

**``_IPV4`` is shared, and the guards are not.** The octet grammar has one
spelling because two patterns need the same notion of an IP literal — this one,
and ``links`` asking whether a URI's authority is one. The narrowing lives on the
``ip_addresses`` entry alone: under a scheme, the authority position has already
proved the number is an address, and a guard that reached ``_IPV4`` would have
cost ``links`` a real class of finding to fix a false one here.

What ``emails``, ``clock_times`` and ``durations`` do not flag
--------------------------------------------------------------

A consuming iOS project could not widen its scope to its whole tree, because
three shapes in ordinary source read as personal data (BUG_110). Each excuse
is one named constant in ``core/privacy``, reached through ``_excused``, in the
adjacency style of the two sections above. The bullets need the marker, since
each names the shape it excuses and this text lands before the scanner that
excuses it:

.. invariant: allow-privacy

- **A scaled image name is no address.** ``name@2x.png`` is the filename an asset
  catalog writes for each scaled variant. An ``emails`` match whose whole domain
  is a scale factor and an image extension is excused
  (``_IMAGE_SCALE_ADDRESS``). So is the scp arm of ``links`` reading the same name
  with a line number, or any other word, after the colon (``_IMAGE_SCALE_SCP``).
  That one is anchored to the
  shape the scp arm alone produces, because ``links`` swallows the rest of the
  word, and a real URL ending in a scaled image has the same suffix.
- **The portrait ratio, as the whole of a quoted literal, is no time.** ``9:16``
  is the one common ratio that is also a valid time, and it is in reach of both
  ``clock_times`` and ``durations``, so an excuse on one would move the finding to
  the other (``_PORTRAIT_RATIO``). The match must be exactly that value, and the
  characters on its two sides must be the same quote: a double quote, a single
  quote or a backtick.
- **The midnight bound names no moment.** ``24:00`` and ``24:00:00`` are the
  end-of-day bound a date format allows. ``durations`` reads them whole
  (``_MIDNIGHT_BOUND``). ``clock_times`` stops its hour at 23, so on the long form
  it reads only the tail. That tail is excused when the text left of it ends in
  a ``24:`` that is not itself the end of a longer run (``_MIDNIGHT_HEAD``). The
  ``clock_times`` lookbehind is left alone, because tightening it would drop
  every time written after a colon.

Worked both ways. This block needs the marker, because the must-match column
is time-shaped and address-shaped by construction.

.. invariant: allow-privacy

+----------------------------+-----------------------+----------------------+
| written as                 | verdict               | why                  |
+============================+=======================+======================+
| ``name@2x.png``,           | not an address        | the whole domain is  |
| ``name@1.5x.webp``         |                       | a scale and an image |
|                            |                       | extension            |
+----------------------------+-----------------------+----------------------+
| ``name@2x.png:12``,        | not a link            | the same name and    |
| ``name@2x.png:assets/img`` |                       | any word after the   |
|                            |                       | colon, on the scp    |
|                            |                       | arm                  |
+----------------------------+-----------------------+----------------------+
| ``someone@2x.com``,        | an address            | no image extension   |
| ``someone@2x.co.uk``       |                       |                      |
+----------------------------+-----------------------+----------------------+
| ``someone@host.2x.png``    | an address            | the scale is not the |
|                            |                       | whole domain         |
+----------------------------+-----------------------+----------------------+
| ``https://name@2x.png/x``  | a link                | a scheme proves the  |
|                            |                       | authority is a host  |
+----------------------------+-----------------------+----------------------+
| ``git@2x.com:org/repo``    | a link                | no image extension   |
+----------------------------+-----------------------+----------------------+
| ``"9:16"``, ``'9:16'``, a  | not a time            | the exact ratio, the |
| backticked one             |                       | whole of a quoted    |
|                            |                       | literal              |
+----------------------------+-----------------------+----------------------+
| ``at 9:16``, ``"09:16"``,  | a time                | anything else        |
| ``"9:16 PM"``,             |                       |                      |
| ``"9:16:00"``, ``"9:17"``  |                       |                      |
+----------------------------+-----------------------+----------------------+
| a mismatched ``"9:16'``,   | a time                | the two sides        |
| an escaped ``\"9:16\"``    |                       | differ; the noisy    |
|                            |                       | side                 |
+----------------------------+-----------------------+----------------------+
| ``ratio 9:16``             | a duration, when on   | a word excuses a     |
|                            |                       | clock time, and no   |
|                            |                       | word excuses a       |
|                            |                       | duration             |
+----------------------------+-----------------------+----------------------+
| ``24:00``, ``T24:00:00Z``  | neither               | the bound            |
+----------------------------+-----------------------+----------------------+
| ``24:10``, ``124:00``,     | a duration, when on   | not the bound        |
| ``24:01:00``               |                       |                      |
+----------------------------+-----------------------+----------------------+
| ``time:24:00:00``          | a time, on the tail   | the ``24:`` ends a   |
|                            |                       | longer run           |
+----------------------------+-----------------------+----------------------+
| ``T14:00:00Z``,            | a time                | hour 14              |
| ``time:14:05``             |                       |                      |
+----------------------------+-----------------------+----------------------+
| ``T24:00:00+02:00``        | a time, on the offset | only the tail is     |
|                            |                       | excused              |
+----------------------------+-----------------------+----------------------+

**The accepted residue, stated rather than discovered later.** A time written
unpadded, alone in quotes or backticks, at exactly that one minute passes. A
mock duration of exactly the bound no longer trips ``durations``.
