A managed file the operator has edited
======================================

Library assets are **managed** files: each carries a marker holding the digest
of what was shipped, which is what makes divergence detectable at all. So
"managed" reasonably means the library owns the bytes — and it does not,
quite. The project already offers ``agents.local`` for project-owned agents, and
an operator who edits a *shipped* one is saying something, usually "your
version is nearly right".

The resolution: **the library owns the shipped copy and the operator owns the
installed one.** An install that would diverge from what is on disk is a
question rather than a write.

The marker is what separates the two divergences, and one function —
``assets.classify``, read through ``classify_installed`` by the install plan —
is the only place that judgement is made. The marker is its own witness: an
install writes the digest of the very text it writes, so a body that still
hashes to its own marker is exactly what some release put there, and a body
that does not was changed after. For an agent, what is shipped is the
render of its host-neutral source, so an installed copy is judged against
the render, and a copy an earlier release wrote reads as older, not edited,
when only the format moved (ADR-012, A6 increment 2).

Since A6 increment 3 the marker records three digests (ADR-012, the A6
ruling 1): ``source=<d> overlay=<d|none> body=<d>``, the neutral source's,
the overlay's, and the rendered body's own. The body digest is the witness,
and the classifier reads nothing else, so a one-digest marker an earlier
release wrote, which is that witness alone, classifies the same way with no
history. The other two say which input a stale copy answers to: the library
changed, the overlay changed (added, edited or removed), both, or, where
neither moved, the renderer. A one-digest marker records no inputs, so it is
"the overlay changed" when one is configured now, and otherwise says it
cannot tell the library from the renderer.

An agent's ``model`` line is a rendered hint (ADR-012 D9, the A7 ruling 6), so one
more question follows the witness, for agents only. An untouched copy that
differs from the render only in that line is ``tier hint moved``: an install
rewrites it and names it, ``--dry-run`` shows the write, and ``agents.rendered_current``
and the ``library agents current`` row read it as current, the one place the dry
run and the rule differ. The host answers ``current`` on its ``AgentCopy``, so no
rule ever sees the state. A model line edited by hand fails the witness first,
and reads as edited locally.

.. mermaid::

   graph TD
       T["an installed asset"] --> A{"is it there, with<br/>frontmatter on line 1?"}
       A -- "no file" --> AB["absent: written"]
       A -- "no frontmatter" --> U["unreadable: written"]
       A -- yes --> E{"does its body still<br/>reconstruct to what we ship?"}
       E -- yes --> C["current: rewritten, at no cost"]
       E -- no --> M{"does its body still hash<br/>to its own marker's digest?"}
       M -- "no, or it has no marker:<br/>it changed after it was written" --> L["edited locally: the operator's work,<br/>whichever release installed it"]
       M -- "yes: some release wrote it<br/>and nobody touched it" --> H{"an agent, differing from<br/>the render only in its model line?"}
       H -- yes --> TM["tier hint moved: rewritten and named;<br/>current to every gate"]
       H -- no --> O["installed from an older version"]
       L --> S["skipped, and NAMED, with the fix:<br/>move the edit into an overlay,<br/>or a model line into agents.tiers and host.tier_map"]
       O --> W["rewritten; this is what<br/>the command exists for"]
       W --> I{"which input moved?<br/>the marker against today's digests"}
       I --> IN["named: the library, the overlay,<br/>both, or the renderer"]

The witness question is the second rule. The first asked whether the
marker held the digest *this* release ships, and so could only see an edit
made to a copy the current release had installed. A copy an earlier release
installed, then edited, carries that release's digest, and went to "older
version", which both install commands rewrote without naming it (BUG_106).
A file with frontmatter and no marker is the project's own under a shipped
name, and is kept as well.

The edited-or-older distinction was computed all along, rendered into a **failing** ``doctor``
check, and then ignored by the only command ``doctor``'s output pointed at:
``install_assets`` overwrote every target unconditionally, with no ``--force``, no
per-asset skip, no backup, and a ``--dry-run`` that named nothing it would
flatten. The knowledge needed to protect the edit existed; the code that acted
on it did not (BUG_051).

Four consequences are load-bearing:

- **An agent edit belongs in an overlay.** An edited agent copy is kept, and
  the skip, the dry run and the ``doctor`` row each name the fix: move the
  edit into an overlay (``agents.overlays``), which every upgrade re-applies,
  then take the shipped version back with ``--overwrite-local``.
- **A skip is named, never counted.** The defect was an install reporting a
  tidy total while a flattened file went unmentioned; a skip nobody can see is
  the same fault with the opposite sign.
- **The currency row says how to reverse it.** A locally edited asset is a
  standing FAILED check, and it must not read as a demand to discard the edit —
  so the row states that the edits are kept and names ``--overwrite-local``.
- **A target that already matches is still rewritten.** It costs nothing, and a
  repair command reporting "installed 0" on a healthy project reads as a
  failure. The one case withheld is the one where writing destroys work.

The managed block ``guidelines render`` keeps in an instruction file follows the
same rule (ADR-012 D3), and asked the witness question first. Its begin
marker holds the digest of its body, so a
body that no longer matches is the operator's edit: skipped and named, and
``--overwrite-local`` takes the rendered text back. The generated checklist is
the exception. The whole file is render's and the ruleset is its only source,
so its hand edits are replaced and named.
