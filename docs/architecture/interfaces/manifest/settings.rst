Every setting, its order and its lock
=====================================

.. iface:: The catalogue of settings
   :id: IF_SETTINGS_CATALOGUE
   :uses: COMP_DATA_SETTINGS, COMP_CORE_SETTINGS
   :decided_by: DEC_ADR_045_D5, DEC_ADR_045_D7, DEC_ADR_045_D8, DEC_ADR_045_I16, DEC_ADR_045_I17

   Every key the configuration accepts is described once in plain words, with which way is looser
   and who may loosen it, and every place that shows or changes a setting reads that description.

The description is data, ``src/invariant/data/settings/catalogue.yaml``, and its head says what an
entry may hold. The page, ``config show``, ``config set`` and ``configure`` ask it through
``core/settings``. A key the configuration accepts that has no entry fails the suite, and so does an
entry nobody accepts.

.. mermaid::

   flowchart TD
       C["A change to a setting"] --> L{"Its lock"}
       L -- "free" --> W["Written"]
       L -- "looser" --> D{"Looser than before?"}
       D -- "no" --> W
       D -- "yes, or not comparable" --> S{"The passkey, or a typed yes at the Mac?"}
       L -- "always" --> S
       S -- "yes" --> K["Written, with the signature or the yes kept beside it"]
       S -- "no" --> N["Nothing is written"]

What an entry says
------------------

.. list-table::
   :header-rows: 1
   :widths: 22 78

   * - Part
     - What it holds
   * - ``key``
     - the dotted key; ``<part>`` in it makes one entry of a family, such as
       ``enforcement.rules.<check>``, whose known parts have words of their own
   * - ``name``, ``says``
     - what a person reads: a name and one sentence, with no key, command or path
   * - ``group``
     - one of seven: Line, Checkpoints, Models and agents, House rules, Project, Trusted devices and
       passkeys, Questions to you
   * - ``on``
     - a project's setting, or this Mac's (``~/.invariant/config.yaml``)
   * - ``shape``, ``choices``, ``unit``, ``unset``
     - how it is picked or typed, and what "nothing set" means
   * - ``order``
     - which way is looser: fewer checks, a higher number, a longer list, a bigger model, wider
       hours, or no way at all
   * - ``lock``
     - ``free``; ``looser``, where making it looser asks; ``always``
   * - ``warns``
     - one sentence of what can go wrong, on the few settings where a change is dangerous
   * - ``changed_by``, ``moves``
     - its files are moved by a command, or by hand, and not by writing a new value

**Two yardsticks, one order.** "Loosening a built-in" (:doc:`rule-levels`) compares a level with the
shipped ``standard`` profile, at every load. A lock compares a value with the one before the change.
Both ask ``core/rulings`` which level is looser.

**Not comparable is looser.** One entry added and another taken away, a model on no rung of the ladder,
a value of the wrong shape: each asks. A mistake costs a signature too many, never one too few.

Changing one
------------

By ``invariant config set`` (:doc:`/architecture/interfaces/commands/config`), from the oracle's app,
through ``invariant configure``, or by hand. The first three make the same plan, keep the same proof and
write the same way: one key in the text, every comment and line end as it was
(:doc:`/architecture/functions/oracle-app/a-setting-is-changed`). From the oracle a looser value is
signed with the user's passkey; at the Mac's keyboard a typed yes stands (ADR-045 :ref:`rulings 3 to 5
<adr-045-ruling-3>`, :ref:`27 <adr-045-ruling-27>`).

A change by hand is held three times. The load asks for a ruling where a check is loosened. An agent's
edit that loosens any locked key is refused (``config.rulings_by_user``). And at the landing
``config.changes_signed`` asks of every locked key that got looser since the merge base for a signature or a
typed yes that the base does not have; no level may lower that check (``Manifest.floored``). The Mac's own
file passes no landing: what is looser there than the user allowed keeps the chain from starting anything by
itself, and fails that check too.
