``oracle/notify``
=================

.. comp:: ``oracle/notify``
   :id: COMP_ORACLE_NOTIFY
   :part_of: SUB_ORACLE

   **Owns:** The ``Notifier`` protocol and ``Notification``; ``OsascriptNotifier``, with
   the quoting injected; ``FanOutNotifier``, every channel in order, each on its
   own, delivered once one delivered, with each channel's ``Outcome``
   (:need:`DEC_ADR_027_D38`); ``NobodyToNotify``; ``RecordingNotifier`` for tests

   A ``Notification`` says where a tap on it leads (``opens``), an address on
   the page's own origin; a channel that opens nothing passes over it
   (:need:`DEC_ADR_045_I9`). Whoever sends one asks ``oracle/appaddress`` for it, which answers the front
   for a screen that is not there (:need:`DEC_ADR_045_I14B`)

   It may be for one channel ``only``: the fan-out passes over the others, so its answer is what
   became of that one (:need:`DEC_ADR_045_B237`)

   **Never does:** Import ``hosts/``; decide what deserves a notification

``oracle/notify``
-----------------

``Notifier`` is a protocol with one method, ``notify(Notification)``. A
``Notification`` has a ``title``, a ``message``, an optional ``subtitle`` and an
optional ``sound``.

- ``FanOutNotifier`` (ADR-027 increment 4, :need:`DEC_ADR_027_D38`) is what
  the seam returns: the Mac banner first, then web push to every phone that
  turned it on ("Web push" below), each channel on its own, so one failing
  never stops or delays the other. It counts as delivered once any channel
  delivered, so the ledgers do not owe a notification the Mac showed; a
  channel that failed beside one that delivered is reported through its
  ``log`` (``oracle watch``'s stderr) and its ``last`` outcomes, and is not
  retried. A question is the exception: it is told once a device received its
  notice (:need:`DEC_ADR_045_B237`). A channel with nobody to send to raises ``NobodyToNotify``, which
  is neither a delivery nor a failure. Without ``cryptography`` it is the Mac
  alone.
- ``OsascriptNotifier`` runs ``osascript -e 'display notification … with title … subtitle … sound name …'``. The script is one argument, with no shell in
  between. A refusal or a missing ``osascript`` raises ``NotifyError``, which
  exits 1.
- ``RecordingNotifier`` keeps what it was asked to send. It is for tests, and
  its ``fail`` flag makes it refuse.

The watcher titles a notification ``invariant: <project>``. The subtitle is the
row's label, which is the label ``oracle list`` prints (``recommend.row_label``,
one spelling for both). The message is the signal's detail. A high or medium
alert plays ``Glass``, and a low one (finished) is a silent banner.

**The quoting is injected** (ADR-007 D13). Turning text into an AppleScript
string literal already has an owner: ``hosts/claude_code_launch.applescript_string``.
The oracle may not import ``hosts/``, so ``OsascriptNotifier`` takes the quoting
function as an argument. The CLI's ``_oracle_notifier`` seam passes in the
host's function. This is the ``HostProbe`` shape again. The suite replaces the
seam with a recorder for every test, and a ``conftest.py`` guard makes
``subprocess.Popen`` refuse ``osascript`` unless a test is marked
``real_osascript``. The one test that runs it evaluates a string literal and
posts nothing.
