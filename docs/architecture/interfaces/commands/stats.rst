invariant stats
===============

What a session took and what it cost. Measurement is **scripted** — parsing
and arithmetic, no model in the loop — because a measurement that varies
between runs is not a measurement. See ADR-002.

::

   invariant stats refresh [--force]
       Rebuild the raw store from the host's own transcripts. A record whose
       source watermark has not moved is left alone; --force re-parses anyway.
       The JOIN to an invariant session is re-run either way, because a session
       can be named, bound or advanced without its transcript changing.

   invariant stats report [--write]
       Render the report. Without --write it goes to stdout and nothing is
       written. With it, the artifact lands in paths.reports, carrying a
       fingerprint of the store it was rendered from — which is what `stats
       check` compares against, and why stdout-only was rejected: the staleness
       contract needs an anchor.

   invariant stats show <session>
       <session> is a selector, not a spelling: the host session id, the
       invariant session's id, its full name, its bare task name, or a prefix of
       the name — the same ladder `session resume` takes, because it is the same
       question asked of a record that outlives the session. A selector matching
       several records REFUSES and lists them by full name; it never takes the
       first hit, which would render one session's telemetry under another's
       name. The listing names no host session identifier, for the reason
       `check` names none.

       One session in full, including its per-state breakdown. A session with no
       breakdown says so explicitly and says WHY: recorded before per-state
       attribution existed, no pipeline state left yet, no pipeline at all, no
       invariant session joined to the record, or the reason itself never
       recorded — five facts, five sentences. Never a zero and never a blank: a
       blank invites the reader to conclude the work was free, and a cause that
       is not the real one invites them to stop asking. The unjoined case is the
       one that most tempts an over-claim: nothing in such a record can
       distinguish "ran before the instrumentation" from "ran after and was never
       joined", so it names the absent join and stops there (BUG_024). A state whose two watermarks cannot be subtracted — the counter
       changed under a rebind, the reading went backwards, or it did not move —
       renders as unattributable, with the reason, and never as a figure.

   invariant stats archive <session>
       Promote a record to permanent. The raw store is a cache only while the
       host's transcripts survive; once they are pruned it is the only copy, and
       this is where the user decides what outlives the host's retention.

   invariant stats check
       Staleness against the source, host sessions not yet ingested, records that
       are now the only copy and are not archived, models missing from the price
       table, and whether the rendered report matches the store. Exit 1 on any.
       Problems are named by the invariant session's name or counted, never by a
       host session identifier: this output gets pasted into commits, and the
       repair is the same single command whichever record is affected.

Two properties of the output are not stylistic:

- **Every currency figure is a floor**, labelled "excludes subagent spend". A
  subagent's own loop is billed and never written down, so the honest answer
  is "at least this much". The agents view reports launches, declared model
  and frequency, and no cost at all — estimating the missing share would be
  modelling stacked on modelling, producing an invented number in the same
  units as a measured one.
- **Tokens are measured, cost is modelled.** A model missing from the price
  table prices ``None``, never zero, and a session containing one reports no
  total rather than a partial one. A total that silently omits a model's spend
  is worse than no total, because it looks like a total.

Deliberately absent: any gate that regenerates the report at teardown.
Teardown is the step that must never acquire new ways to refuse.

.. comp:: The stats commands
   :id: COMP_CMD_STATS
   :part_of: COMP_CLI_MAIN

   The command group for what a session took and what it cost; each command's
   contract is in this section.
