When the host's screen changed
==============================

**Built.** ADR-029 is accepted (2026-11-20) and all seven of its increments
have shipped: the last message, the conversation, sending a message, the
interrupt and slash commands, answering a question, answering a permission
prompt with the phone-rule list (above), and this one, ``doctor``'s view of
what the page could not read (ruling 11, :need:`DEC_ADR_029_D11`'s last
bullet). It draws nothing on the page: each session the page cannot read
already says so there and turns send and answer off.

The action path, ``refusal`` and ``recommend`` stay unchanged
(:need:`DEC_ADR_029_D1`).

+--------------------------------+---------------------------------------+---------------------------+
| Module (inc 7)                 | Owns                                  | Never does                |
+================================+=======================================+===========================+
| ``talkdrift`` (new)            | ``NotingTalk``, the decorator on the  | Note a session's text; an |
|                                | ``SessionTalk`` the page and the      | exception's message; keep |
|                                | ``Talker`` are handed: every call     | anything on disk itself;  |
|                                | forwarded unchanged, and what a read  | change what a read        |
|                                | could not read noted; ``TalkDrift``,  | answers; import           |
|                                | the bounded in-memory ledger of those | ``hosts/``                |
|                                | (reason, Claude Code version, first   |                           |
|                                | and last met), and its report         |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``webservice``                 | ``talk`` in ``oracle/web.json``, from | Write the report on a     |
|                                | the ledger's report it is handed,     | read; ask the host        |
|                                | written when it changes;              | anything                  |
|                                | ``web_status``'s ``talk`` and         |                           |
|                                | ``talk_text``, the row's words        |                           |
+--------------------------------+---------------------------------------+---------------------------+
| CLI                            | The ledger and the decorator, built   | Fail ``doctor`` on it; it |
|                                | in ``oracle web``; ``doctor``'s       | is a warning              |
|                                | ``oracle talk`` row, from the report  |                           |
+--------------------------------+---------------------------------------+---------------------------+

.. mermaid::

   graph TD
       CLI["cli: oracle web, oracle web rules, doctor"]
       subgraph oracle["oracle/"]
           WEB[web]
           WSVC["webservice: oracle/web.json, talk_text"]
           DRIFT["talkdrift (inc 7): NotingTalk, TalkDrift"]
           PANEL[panel]
           WEBPAGE[webpage]
           WEBACT[webactions]
           TALK["talk (ADR-029; inc 1 to 6: conversation, last_message, turns, Talker, interrupt, question and permission answers)"]
           PHONE["phonerules (inc 6)"]
           SCAN[scan]
           ATTN[attention]
           HOME[home]
       end
       subgraph hosts["hosts/"]
           HTALK["claude_code_talk (inc 1 to 6: conversation, tool lines, quiet, deliver, digest, interrupt, receipt, pending question and permission, answers, rules)"]
           LAUNCH["claude_code_launch: TerminalTyper (keys), TerminalReader"]
           TELEM["claude_code_telemetry: tail reader"]
       end
       CLI --> WEB
       CLI -. "injects SessionTalk (_oracle_talk) from" .-> HTALK
       CLI -- "wraps the SessionTalk in NotingTalk; hands TalkDrift.report to the loop (inc 7)" --> DRIFT
       CLI -- "oracle web --wait; doctor's oracle talk row: web_status, talk_text (inc 7)" --> WSVC
       CLI -- "oracle web rules, rules remove, revoke" --> PHONE
       DRIFT -- "implements SessionTalk; reads Unreadable's reason and version" --> TALK
       WEB -- "/api/session, /api/talk, /api/talk/confirm" --> TALK
       WEB -- "/api/rules, /api/rules/remove" --> PHONE
       WEB -- "excerpts and waiting prompts from the live read" --> PANEL
       WSVC --> WEB
       TALK -- "fingerprint: a fresh scan" --> SCAN
       TALK -- "waiting, turn, received" --> ATTN
       TALK -- "locks/type-TTY.lock" --> HOME
       TALK -- "an always's rule" --> PHONE
       PHONE -- "web/phone-rules.json, locks/phone-rules.lock" --> HOME
       TALK -- "talk audit lines" --> WEBACT
       HTALK --> LAUNCH
       HTALK --> TELEM

The arrows from ``talk``, ``talkdrift`` and ``phonerules`` to ``hosts/`` do
not exist: the CLI hands ``talk`` the ``SessionTalk`` it builds
(:need:`DEC_ADR_029_D4`), wrapped in ``NotingTalk``, and ``phonerules`` the
seam's ``remove_rule``, as it hands the scan its ``HostProbe`` (ADR-007 D11).
``webservice`` does not import ``talkdrift`` either: it is handed the ledger's
report as a function. The chain's nudge (ADR-027 D28) keeps its own path
through ``ChainHands`` and takes the same per-tab lock.

**What is noted** (:need:`DEC_ADR_029_D57`). After each read through the seam
(``conversation``, ``pending``, ``quiet``, ``rules``), ``NotingTalk`` notes a
conversation that stopped at a shape it did not know, an ``Unreadable``
answer, or a read that raised, then hands the answer back, or raises again,
unchanged. A note is the host's reason, cut at 200 characters, and the Claude
Code version the read named (ADR-029 D16), or none; a read that raised is
noted by its exception's type only. ``TalkDrift`` keeps one entry per reason
and version, at most 16, and drops one not met again for 24 hours. It is
memory only, and a restart starts empty.

.. mermaid::

   sequenceDiagram
       participant Phone as Paired device
       participant Web as WebApp (or Talker)
       participant Noting as talkdrift.NotingTalk
       participant Host as SessionTalk (claude_code_talk)
       participant Drift as talkdrift.TalkDrift
       participant Loop as WebService (oracle web --wait)
       participant Doctor as invariant doctor
       Phone->>Web: /api/state, /api/session, a send
       Web->>Noting: conversation / pending / quiet / rules
       Noting->>Host: the same call
       Host-->>Noting: the answer, Unreadable(reason, version), or a raise
       Noting->>Drift: note(reason, version) when it could not read
       Noting-->>Web: the answer, unchanged
       Loop->>Drift: report() on each look
       Loop->>Loop: write oracle/web.json when talk changed
       Doctor->>Loop: web_status reads oracle/web.json, its pid alive
       Doctor->>Doctor: oracle talk row: passes, or warns per Claude Code version

**The report and the row** (:need:`DEC_ADR_029_D58`,
:need:`DEC_ADR_029_D59`). ``oracle/web.json`` gains ``talk``, each entry's
reason, version and when it was first met (:doc:`state_model.md
</architecture/state_model>`), written within one look of a change and never
on a read. ``doctor`` shows ``oracle talk`` with the other web rows, when the
report is a living page's. It never fails: with nothing noted it passes, and
with something noted it warns, grouped by Claude Code version, saying that
send and answer are off for those sessions and interrupt stays. A version the
read did not name is said so, never taken from the installed Claude Code. A
report without ``talk``, from a page older than this increment, passes as not
reported.

**What is read, and what is kept** (ADR-009 D17, :need:`DEC_ADR_029_D11`).
Built in increments 1, 2, 5 and 6 (above): the conversation and a waiting
question or permission prompt are read from the host's transcript and tab
when the person opens a session or reloads, and every 2 seconds while it is
open and visible. None enters the ``assess`` document, so the watcher's
snapshot, ``oracle list`` and the TUI never carry it, and no oracle file,
log, notification or push payload holds it. A shape the host layer does not
know turns send and answer off for that session, and interrupt stays;
``doctor`` says which shapes, with the Claude Code version, and ``web.json``
holds only those shapes' names, never a session's text.

**What is written.** The talk audit lines in ``web/actions.log`` (device,
row, host, kind, length, hash, a question's choice indexes, a permission
answer's choice index and kind; ADR-008 D13's log, :need:`DEC_ADR_029_D5`),
``received`` on the host's attention sidecar, written by the hook (ADR-007
D5), ``web/phone-rules.json`` (:need:`DEC_ADR_029_D54`), and ``talk`` in
``oracle/web.json`` (:need:`DEC_ADR_029_D58`), all in :doc:`state_model.md
</architecture/state_model>`.

**Routes.** Every one behind the token, every ``POST`` with an action's
``Origin`` rules; a refusal is a 409 with one plain reason. ``GET
/api/session``, ``POST /api/talk``, ``POST /api/talk/cancel``, ``GET
/api/talk/confirm``, ``GET /api/rules`` and ``POST /api/rules/remove`` are
built (increments 2 to 6). Increment 7 adds none.

**Where it may type.** A live Claude window the fresh scan verifies, with a
pid, a start token and a tty, in a Terminal.app tab where Claude runs. A
shell-only tab, a gone or conflicting host, and a window over Remote Control
or in another terminal are not typed into; the last two can still be read. A
host BUG_040 attributes to the wrong project is still the same window, so
the fingerprint, which names the window and not the project, holds for it.

The increments, their order and what each waits for are ADR-029's
"Increments"; the screens and words are :doc:`oracle-panel.md
</architecture/oracle-panel>`'s "Talking to sessions: the design of record".
