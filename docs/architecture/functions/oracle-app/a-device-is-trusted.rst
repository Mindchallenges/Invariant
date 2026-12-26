A device is trusted
===================

.. func:: A device is trusted
   :id: FUNC_APP_DEVICE_TRUSTED
   :uses: COMP_ORACLE_PHONES, COMP_ORACLE_DEVICES, COMP_ORACLE_WEB, COMP_ORACLE_SETTINGTURNS, COMP_ORACLE_SIGNEDRUNS, COMP_CLI_DEVICE_WIRING, COMP_CLI_DEVICE_PAIRING, COMP_APP_SETTINGS
   :decided_by: DEC_ADR_008_D3, DEC_ADR_045_I19, DEC_ADR_045_I19B

   One more device may open Oracle, on the word of a passkey; one that is not wanted any more is out at its next request.

What each screen says is :doc:`/architecture/interfaces/oracle-app/trusted-devices`, what is kept of a device
:doc:`/architecture/deployment/paired-phones`.

.. mermaid::

   sequenceDiagram
       actor U as You
       participant P as The device in hand
       participant W as The web agent
       participant C as invariant oracle web pair
       participant S as devices.json
       participant N as The new device
       U->>P: Trust another device, Use my passkey
       P->>W: POST /settings/apply, with the turn
       W->>C: pair --to the passkey's owner
       C->>W: a request: one more device, and the warning
       U->>P: the passkey
       C->>S: a code, as its hash, with an id
       C-->>W: the code and the link, in its answer
       P->>W: GET /devices/code
       W-->>P: the link, the code, until when
       U->>N: opens the link, or types the code
       N->>W: POST /pair
       W->>S: is it good? then the device, with the code's id and what its browser says it is
       W-->>N: a cookie, and Oracle
       P->>W: GET /devices/code
       W->>S: which device used this code?
       W-->>P: "“iPad” is trusted now."

Where the code is
-----------------

As a hash in ``devices.json``, whole in the answer of the command, and on the screen that asked. The command writes its answer into a temporary file
of the web agent that has no name, so nothing finds it by one and nothing of it is left once the web agent has let go of the run; the agent reads it
from there and holds it in memory for as long as it remembers the run (fifteen minutes). It is given out only while it works, and only to the device
that began the run. It is in no request, no record, no line of the audit and no store of the browser. So a start of the web agent, a reload and a
closed sheet each lose it, and nothing is lost by that: it ends by itself, and another is a tap and a passkey away.

Taken out again
---------------

"Remove" begins ``oracle web revoke`` with the device's id, as a run that needs no passkey. The device's token is forgotten, its alerts end,
and the permissions it gave stay and are named. The next request it makes is answered as anybody's: 401, and the page for a device that is
not trusted. Where it is the one in the hand, that comes in the place of the run's end, so the app takes it as the end.

When it goes wrong
------------------

- **Nobody signs:** no code was made.
- **Ten wrong codes in a row** end every open code, whoever asked for it. The screen says that it has ended and that no device can use it any more.
- **The new device cannot reach the Mac:** it is not in the private network. The link opens nothing there, and the code ends unused.
- **The store cannot be written:** no code is made, or the new device is told that it could not be kept.
