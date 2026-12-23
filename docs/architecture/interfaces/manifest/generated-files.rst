Generated files are declared, and never exempt
==============================================

``guidelines.checklist`` is the first key of a third kind (ADR-012 ruling 13).
A declared store is writable because it is exempt from session isolation.
A generated file is writable only by the command that generates it, and it is
**never** exempt: a render is a policy projection and is reviewed on the
session's branch like any edit (cli.md, Conventions). ``guidelines render``
therefore refuses a target that ``session.exempt_paths`` or a declared store
would exempt, through the same ``is_exempt_path`` the isolation rules ask. It
also refuses a target that is the ruleset itself, a suffix that disagrees
with ``docs.format`` (``.md`` for markdown, ``.rst`` for sphinx), and an existing
file at the target that carries no ``invariant-managed`` marker, which render
did not write.

``guidelines.instruction_files`` is the second key of that kind, with one
difference: an instruction file is the project's, and only the managed block
inside it is generated. Render rewrites the text between the block's markers
and nothing else, never inserts a block without ``--insert``, and skips a block
edited by hand unless ``--overwrite-local`` (cli.md, Guidelines). It refuses an
instruction file that is exempt, outside the project, not markdown, or the
ruleset or checklist itself. A null value is the host adapter's default, and
an empty list means no instruction file at all (BUG_161): render writes the
checklist and no block, and the drift rule checks the checklist alone. That is
how a project whose host default is exempt from isolation (a ``CLAUDE.md`` in
``session.exempt_paths``) renders at all, so the refusal for an exempt default
names ``instruction_files: []`` as its fix. The
CLI supplies it from the adapter for ``host.kind``, on the rule context, to the
pipeline domain and to the oracle's gate cache, because nothing below the CLI
imports a host, and a host kind with no adapter has none. The drift rule,
``guidelines.generated_current``, reads both keys through the same render plan
``guidelines render`` writes from, so it judges exactly the outputs render
would write. These files are also where the always-layer warning looks (A5
increment 4): with ``always`` rules in the ruleset and no block in any of them,
``doctor`` warns and the drift rule notes it, naming the files and
``invariant guidelines render --insert guidelines/index``; with no file to look
in, the fix names this key. An explicit empty list is the one exception: the
project chose no standing block, as under ``records.agents: local``, so there
is no warning and the turn index carries the always rules by design.

``guidelines.baseline`` is the third key of that kind (A3 increment 5,
ADR-012 D6). It is the ratchet's record: one line per (rule, path,
fingerprint) with a count, ``rule-id  path  fingerprint  count``, where the
path is everything between the first field and the last two, so a path with
spaces still parses. A line is a comment only when its first non-blank
character is ``#``. Null means no baseline, and every pattern or boundary
finding is new (DN-1). A configured path whose file does not exist is an
error. The file is read in full or not at all, like ``coverage_baseline``: a
line with fewer than four fields, a fingerprint that is not twelve lowercase
hex digits, a count that is not a positive integer, an entry recorded twice
(after the path is normalised), a path outside the project, a rule the
ruleset lacks, and a rule that is not pattern or boundary (DN-4: a cochange
finding has no fingerprint) each fail every gate that reads it, never a
smaller record. So does a path isolation exempts, because a baseline anyone
could widen unreviewed is a relaxation of every rule. Only ``guidelines baseline --record`` and ``--prune`` write it, and the engine never writes it at
the landing. It refuses a target that is the ruleset, the checklist, an
instruction file or a registry, outside the project, or exempt, and text
with a privacy finding (cli.md, Guidelines). It carries no managed marker.

The baseline only shrinks (A3 increment 6, ADR-012 D6).
``guidelines.baseline_only_shrinks`` compares it with the base branch's
committed copy, read through git at the merge base, at the path the base's
own manifest gives for ``guidelines.baseline``. Changing the key to a new file
is therefore compared with the old file, not with nothing. An added entry or
a raised count fails, unless the base configured no baseline, or the entry's
rule is absent from the base's ruleset or has a different ``applies_to``,
``check`` or ``exceptions`` there (DN-6). A stale entry, one for a touched file
recording more findings than the file now holds, fails it too, with
``invariant guidelines baseline --prune`` as the fix (DN-5). An entry follows a
rename git detects, and ``--prune`` rewrites its path (DN-7). A base copy that
does not parse, or that git cannot read, fails the rule rather than admitting
everything. It blocks in every profile, is N/A with no ruleset or no
baseline, and is injected at the landing only when both are configured.
