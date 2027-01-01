The settings of the oracle
==========================

**Built (:need:`ADR-027 <DEC_ADR_027>` increment 1, :need:`DEC_ADR_027_D12`).**

.. code:: yaml

   oracle:
     chain:
       queue: auto        # auto | propose | off: work from the queue
       backlog: auto      # auto | propose | off: backlog work, mirrored or the fallback (inc 5)
       hours: null        # null (always), or [start, end] in whole local hours
       daily_cap: null    # null: no cap (ADR-038); else chained starts a local day
       prompt: null       # a start's first prompt without a brief; null: the shipped one
       bind_wait: 600     # seconds a hand-over waits for its successor to bind (ADR-038); twice it bounds the oracle's own start (ruling 16)
       kill_after: 10     # seconds the hand-over's end and close-host wait after SIGTERM before SIGKILL (ADR-042)
       failover: 1        # further runnable entries a hand-over, or an idle chain's start, tries after one fails (ADR-042, ADR-038 D21)
       stall_after: 2     # hours without activity before a live session reads stalled (2b)
       mirror: true       # every open backlog item on the queue (increment 5)
       mirror_states: null  # null: each item machine's mirror role; or type -> states
       delivered_states: null  # null: each machine's delivered role; or type -> states (ruling 22)
       reproduce_first: true  # a filed bug's entry starts a reproduction first
       reproduce_prompt: null  # that start's first prompt; null: the shipped one
       health_after: 14400      # seconds a live session runs before the oracle's health check (ADR-038)
       health_reply: 900        # seconds the health check waits for the session's report
       end_window: chained      # chained | all | off: whose final landing ends its window (ADR-031)
       end_window_wait: 10      # minutes, plus 120 s, the chain step lets an ending window end
       common_files: []         # files and folders two tasks may both change (ADR-046)

``queue`` and ``backlog`` say what the oracle may do with work from each
source: start it and notify (``auto``), offer it for one tap (``propose``), or
leave it to the user (``off``). ``hours`` bounds ``auto``: outside
``[start, end)``, which wraps past midnight when ``start`` is the later hour,
an ``auto`` start waits, never proposed (ADR-027 ruling 24); ``propose`` is a
mode only the user sets. Whole hours, so no clock time is
written in a configuration file. Refused at load, naming the key: a mode
outside the three, ``hours`` that is not two different whole numbers from 0
to 24, and any other key under ``oracle`` or ``oracle.chain``. Increment 1
reads these in ``invariant oracle next``; increment 2's chain step acts on
them.

**Built (increment 2,** :need:`DEC_ADR_027_D16`, :need:`DEC_ADR_027_D19`\ **).**
``daily_cap`` is null or a whole number of at least 1: the chained starts the project
may make in one local calendar day; it holds an ``auto`` start, never a
proposal or a start the user asks for. Since ADR-038 increment 1 it is null
by default, no cap (:need:`DEC_ADR_038_D4`, :ref:`ruling 13
<adr-038-ruling-13>`), and when set it withholds a finished session's
hand-over too. ``prompt`` is the first prompt of a
start whose entry has no brief, a template naming ``{ref}``, ``{title}`` and
``{entry}``. ``triage_prompt`` was withdrawn by ADR-038 ruling 5
(:need:`DEC_ADR_038_D3`): a failure queues no triage, and a manifest that
still names it is refused at load, naming the ruling. ``{retry}`` is retired
(ruling 23, :need:`DEC_ADR_027_D77`), and a template naming it is refused at
load. ``prompt`` is one line (it becomes a first prompt);
null takes the shipped sentence (``DEFAULT_CHAIN_PROMPT``), and any other placeholder, a format spec, an
unbalanced brace or a line break is refused at load. A literal brace is
doubled. Every shipped default, ``DEFAULT_REPRODUCE_PROMPT`` too, opens with
"First run invariant session start <task>, invariant session isolate
--execute and invariant session plan add": a chained window binds only to the
session it starts itself (BUG_158, :need:`DEC_ADR_027_D62`). Since ADR-042
increment 2 (BUG_192, :need:`DEC_ADR_042_D8`) each also says that when the
task's session already exists, the window runs ``invariant session resume
<its name>`` instead, which binds it. A project's own
template is taken as written, so it must carry that step too.

**Built (ADR-038 increment 1,** :need:`DEC_ADR_038_D2`,
:need:`DEC_ADR_038_I1`\ **).** ``bind_wait`` is the seconds, a whole number
of at least 1 (default 600), a finished session's hand-over waits for its
successor's invariant session to bind before it closes that window and
launches once more. A continuation's prompt is the shipped
``DEFAULT_CONTINUE_PROMPT``, naming ``{session}``, which opens with
``invariant session resume``; it is no setting.

**Built (ADR-042 increment 1,** :need:`DEC_ADR_042_D2`,
:need:`DEC_ADR_042_I1`\ **).** ``kill_after`` is the seconds, a whole number
of at least 1 (default 10), the hand-over's end waits for the finished
window's ``claude`` to exit after its SIGTERM before it sends SIGKILL to that
one process. It acts only once the successor is bound and every guard of
the end holds; a window the person typed into is asked, never killed. Since
ADR-042 ruling 9 the page's confirmed Close, ``oracle close-host``, waits the
same seconds before its SIGKILL, read from the project the command runs in.
A boolean, zero, a fraction or text is refused at load.

**Built (ADR-042 increment 3,** :need:`DEC_ADR_042_D10`,
:need:`DEC_ADR_042_I3`\ **).** ``failover`` is how many further runnable
entries, a whole number of at least 0 (default 1), a finished session's
hand-over tries after an entry fails, before it leaves the chain idle and
says how to start it; 0 stops at the first failure. A boolean, a negative
number, a fraction or text is refused at load.

**Built (increment 2b,** :need:`DEC_ADR_027_D26`\ **).** ``stall_after`` is
the hours, a number above 0, that a live session may go with no transcript
activity, record change or commit before the oracle's ``stalled`` signal is
raised on it (:ref:`ruling 11 <adr-027-ruling-11>`); ``0.5`` is half an hour.
A boolean, zero, a negative number or text is refused at load.

**Built (increment 5,** :need:`DEC_ADR_027_D45`, :need:`DEC_ADR_027_D49`,
:need:`DEC_ADR_027_D50`\ **).** The whole backlog reaches the chain
(:ref:`rulings 18 to 20 <adr-027-ruling-18>`), on by default in every project:
``backlog`` is ``auto``, and governs the entries the backlog mirror writes as
well as the fallback. ``mirror`` puts every open item in a mirrored state on
the queue, once, by backlog rank; ``mirror_states`` names those states per
item type (``{bug: [filed, reproduced]}``), a type it leaves out not mirrored,
and null takes each machine's ``mirror`` role (the shipped bug machine
``filed`` and ``reproduced``, ideas ``proposed``, ``accepted`` and
``in_progress``). ``reproduce_first`` starts an entry naming a bug in a
``reproduce`` state (``filed``) with ``reproduce_prompt``, a template naming
``{ref}``, ``{title}``, ``{entry}`` and ``{attempt}``, null for
``DEFAULT_REPRODUCE_PROMPT``. Refused at load, naming the key: ``mirror`` or
``reproduce_first`` that is not a boolean, ``mirror_states`` that is not null
or a mapping of ``idea`` or ``bug`` to a non-empty list of state names, and a
``reproduce_prompt`` the prompt rules above refuse. A state the machine does
not have, or a terminal one, is refused when the mirror runs, since a
project's own machine is read then. A project opts out of any of it here:
``mirror: false``, ``backlog: propose`` or ``off``, ``reproduce_first: false``.

**Built (ruling 22, IDEA_082,** :need:`DEC_ADR_027_D66`\ **).**
``delivered_states`` names, per item type, the states in which a queue entry
waiting on an item of that type is met (``{bug: [fixed, verified, closed]}``);
a type it leaves out takes its machine's ``delivered`` role, and null takes
each machine's role (the shipped idea ``done``, the bug ``fixed``,
``verified`` and ``closed``). Refused at load as ``mirror_states`` is: not
null or a mapping of ``idea`` or ``bug`` to a non-empty list of state names.
A state the machine does not have is refused when the wait is read; unlike
``mirror_states``, a terminal state is allowed, since finishing is what it
names.

**Withdrawn (ADR-038 increment 2,** :need:`DEC_ADR_038_D7`\ **).** The
``close_*`` settings below went with ruling 21's ask: a manifest that still
names ``close_ask_after``, ``close_ask_again``, ``close_asks`` or
``close_answer_within`` is refused at load, naming the withdrawal, as
``triage_prompt`` is; ``invariant doctor`` and every other command say so
when they load the manifest. Until then, a landed
chained session's window was asked whether it may close once it had been quiet
``close_ask_after`` minutes; after a "not yet" it is asked again
``close_ask_again`` minutes later, ``close_asks`` times in all; and an ask
with no answer within ``close_answer_within`` minutes goes to the user with
Close and Leave open. The three times are minutes, numbers above 0;
``close_asks`` is a whole number of at least 1. A boolean, zero, a negative
number or text is refused at load. They are read when the window lands, so a
change applies from the next one.

**Built (ADR-038 increment 2,** :need:`DEC_ADR_038_D9`,
:need:`DEC_ADR_038_I2`\ **).** ``health_after`` is the seconds, a whole number
of at least 1 (default 14400, four hours), a live session may run since its
window started, or since its last health check, before the oracle types one
health check into its window, which it does only where the session does not wait
on the user (:need:`DEC_ADR_038_B198`); ``health_reply`` is the seconds, a whole number
of at least 1 (default 900), the check waits for the session's ``session
report`` before it notifies the user. A boolean, zero, a negative number,
a fraction or text is refused at load. The chain step reads them per project
on each check.

**Built (ADR-031 increment 1,** :need:`DEC_ADR_031_D3`\ **,**
:need:`DEC_ADR_031_I1`\ **).** ``end_window`` says whose final landing (the
teardown of a session with no deliverable open) ends its own Claude window:
``chained`` (the default), only the session bound to the project's
``current`` chained start in the oracle's ledger, read without its lock, a
ledger that cannot be read or no oracle home reading as not chained;
``all``, every final landing, hand-started and handoff-opened sessions
included; ``off``, none, leaving ruling 21's ask as the only way a landed
chained window closes. ``end_window_wait`` is, since increment 6
(:need:`DEC_ADR_031_D15`), the chain step's bound only: an ``ending`` window
not gone ``end_window_wait`` minutes plus 120 s after its landing falls back
to watching (:need:`DEC_ADR_031_I2`). The landing closer no longer reads it;
it ends the window ``CLOSE_DELAY_SECONDS`` after the teardown unless the
person typed in it. A number above 0. Anything else for either, a boolean included, is refused at
load. Both are read by ``session teardown`` into the landing record, so a
change applies from the next landing; the user level may set them for every
project in the usual layering.

The machine's own limits are not a project's: ``chain.machine_cap`` (unset,
no cap, since ADR-038 increment 1; :need:`DEC_ADR_038_D4`), the most chained
sessions live at once across every project, and
``chain.weekly_usage_max`` (default 95, increment 2b,
:need:`DEC_ADR_027_D25`), the plan's weekly usage in percent at or above
which nothing starts or is proposed on its own, are a top-level block of the
user level, ``~/.invariant/config.yaml``, beside ``defaults`` and ``repos``:

.. code:: yaml

   chain:
     machine_cap: 10
     weekly_usage_max: 95

Beside it stands ``storage``, the limits of this machine's free space (ADR-051 increment 1, :need:`DEC_ADR_051_D12`), in whole GB of a thousand million bytes:

.. code:: yaml

   storage:
     warn_below: 100     # the user is told
     starts_from: 50     # with less, nothing starts by itself; to lower it needs the passkey
     runs_from: 20       # with less, no test run and no build begins; to lower it needs the passkey
     tell_above: 10      # a conversation whose temporary folder is larger is told

These are the values that hold where nothing is set. ``runs_from`` may not be over ``starts_from``, nor that over
``warn_below``: a file in which it is so is refused at load, naming both.

Any other key under ``chain`` or ``storage``, a limit of ``storage`` that is not a whole number of at least 1, a cap that is not a whole number of at least
1, or a weekly maximum that is not a percentage above 0 and at most 100, is
refused naming the file.

The Recent reviews window (ADR-040)
-----------------------------------

**Built (ADR-040 increment 3, :need:`DEC_ADR_040_I3`).**

.. code:: yaml

   oracle:
     reviews:
       days: 14     # the landings the oracle page's Recent reviews shows, in days

``days`` is how far back the oracle page's Recent reviews feed reaches for
this project's landings: a whole number of at least 1, refused at load
otherwise, naming the key. It resolves through the levels as ``oracle.chain``
does (the user's ``defaults:``, the store, the repository), so each project's
window is its own; any other key under ``oracle.reviews`` is refused.
Since ADR-043 increment 3 (:need:`DEC_ADR_043_I3`) the feed is the Reviews
screen, and the window is how far back it counts.

``oracle.chain.common_files`` (ADR-046)
---------------------------------------

**Built (ADR-046 increment 3,** :need:`DEC_ADR_046_D3`, :need:`DEC_ADR_046_I3`\ **).** A list of
files and folders that two tasks may both change while a batch runs, empty by default. A list on
one level replaces the one below it. It adds to what counts as common by itself: the backlog, the
architecture pages, the decision records and what invariant writes
(:doc:`/architecture/components/core/commonfiles`).

Each entry is written and checked as a part of a queue entry is
(:doc:`/architecture/components/core/parts`). Refused at load, naming the key and the entry: a
value that is no list, an entry that is no text or that a part is refused for, a pattern (it would
let more pass than it names), a ``thing:`` (only one task can use it), and the configuration, the
ruleset, its baseline or another file that says how work is judged. A folder that holds one of
those is taken, and the file in it stays strict.

Whoever adds a file lets more run together, and two tasks that change the same lines of it meet
when the second one lands. A build of invariant that does not know the key refuses the whole
configuration, so set it once every checkout that reads it runs a build that does.

Questions to the user (ADR-045)
-------------------------------

.. code:: yaml

   oracle:
     questions:
       where: both            # both | oracle | window_first: where a question is shown first
       window_minutes: 10     # under window_first, how long the window has it alone
       incomplete: refuse     # refuse | mark: a question without enough to decide
       keep_days: 30          # days a question that is over is kept
       voice_when: standstill # standstill | waiting: when one may be offered aloud
       voice_after: 15        # minutes unanswered until then; null: never
       voice_hours: [8, 21]   # whole local hours; null: at any hour

What becomes of a question an agent asks (:need:`DEC_ADR_045_D18`, :need:`DEC_ADR_045_D19`,
:need:`DEC_ADR_045_D22`, :need:`DEC_ADR_045_D23`). Under ``where: both`` it stands in the conversation's own dialog and in
Oracle at once, and the first answer closes the other (:need:`DEC_ADR_045_B236B`). ``oracle`` keeps
the dialog from opening where an alert reaches the user, and leaves one line in the window, "A
question waits for you in Oracle."; where none does, the window asks all the same;
``window_first`` opens the dialog at once and holds the notice back for ``window_minutes``. ``incomplete: mark`` shows a question that leaves out what the user needs, with
what is missing named, instead of sending it back to its agent. After ``keep_days`` a question that is
over is deleted with everything sent for it. While these settings cannot be read, none is deleted and none is offered aloud. The three ``voice_*`` keys say when a question nobody
answered is offered aloud, with one alert more (:need:`DEC_ADR_045_I11`): under ``standstill`` once its
agent has had nothing left to do for ``voice_after`` minutes, under ``waiting`` that long after it was
asked, and only inside ``voice_hours``, a span that may go over midnight (``[22, 6]``). They act where an
answer can be spoken on this Mac (``invariant oracle speech install``). Refused at load, naming the key: a
word outside those, a number of minutes or days that is not one, hours as ``hours`` refuses them, and
any other key under ``oracle.questions``.

Every key on this page and the others is described once, with its order and its lock, on
:doc:`settings`.
