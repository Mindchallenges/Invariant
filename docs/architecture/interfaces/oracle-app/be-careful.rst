Be careful: a dangerous change says so
======================================

.. ui:: The warning on a change
   :id: UI_APP_WARNING
   :uses: COMP_APP_UI, COMP_APP_SETTINGS
   :decided_by: DEC_ADR_045_I16, DEC_ADR_045_I18, DEC_ADR_045_I19B

   Boards 7 and 8 again (:doc:`screens`): what can go wrong, directly above the button that does it,
   on both steps of a change that is dangerous.

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`) and built, for a setting, a house rule and a new device.

Board 31 · Where it stands
--------------------------

- **On the choice** (board 7): the setting's sheet with the looser choice picked, "This makes it looser, so it needs your
  passkey.", then the warning, then "Sign and save". A choice that warns shows nothing in the list, only its lock: the
  sentence comes with the pick.
- **At the passkey** (board 8): the project, the old value struck through, the new one large, "Your signature is kept with the
  change. Without it, the new value is refused.", then the warning again, then "Use my passkey" and "Go back".

How it looks and sounds
-----------------------

A triangle with "!", "**Be careful.**", and one sentence, in ``bad``, inside an outline of ``stop``. So it is told by a sign, by
words and by a frame, and not by colour alone. A screen reader hears it as the button's own description.

A setting's change that is not looser has none, and neither has "Save". Which settings warn, and with which sentence, is the catalogue's
(:doc:`/architecture/interfaces/manifest/settings`), so the terminal's question and a signing request say the same. For example,
the usual route set to no steps at all: "Nothing checks the work before it lands."

What is no setting warns in three cases: a house rule is removed; a house rule is changed while a task is under way (both on
:doc:`house-rules`); and a device is trusted (:doc:`trusted-devices`). There the sheet has its warning from the moment it opens, since
opening it is the pick. Two reasons are said in one warning, one after the other.
