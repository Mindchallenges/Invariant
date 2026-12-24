Layers
======

invariant's packages fall into the four clean-architecture layers, innermost
first (ADR-032 ruling 11, :need:`DEC_ADR_032_D12`). An inner layer never
imports an outer one.

.. list-table::
   :header-rows: 1
   :widths: 25 35 40

   * - Layer
     - Packages
     - Holds
   * - Entities
     - ``src/invariant/core/``
     - the host-agnostic engine: models, schemas, rules and their pure
       functions
   * - Use Cases
     - ``src/invariant/domains/``
     - the state domains, each owning one lifecycle or set of effects
   * - Interface Adapters
     - ``src/invariant/adapters/``, ``src/invariant/hosts/``
     - ecosystem knowledge and agent-host bindings
   * - Frameworks & Drivers
     - ``src/invariant/oracle/``, ``src/invariant/cli/``
     - the entry point and composition root, and the machine-wide oracle
       (all of ``oracle/``, chain included)

The guidelines ruleset (``docs/guidelines/ruleset.yaml``) holds the same map
in its ``layers`` block. From it the engine derives one direction rule per
inner layer, ``layers.<id>-depends-inward``, checked on the ``imports``
engine by ``guidelines.mechanical_clean``. The inward-pointing imports that
existed when the map was adopted are recorded in the ratchet baseline
(``docs/guidelines/baseline.txt``, :need:`DEC_ADR_032_I1B`), so they pass
and a new one blocks. They are paid down by the Boy-Scout rule, chiefly by
moving the adapter seam inward behind an injected interface. The ruleset's
two oracle bans stay rules of their own beside the derived ones.
The oracle's app has the same four layers inside ``oracle-app/src``
(``entities``, ``use-cases``, ``adapters``, then ``ui`` and ``app``), held by ESLint
(:need:`DEC_ADR_045_D14`, :doc:`/architecture/components/oracle-app/shell`).
``src/invariant/data/`` holds data files rather than code, and the
package's root modules (``__init__``, ``__main__``) sit in no layer. The
diagram below draws the components package by package.

The same ruleset's ``plugins`` block (ADR-033, :need:`DEC_ADR_033_I7`) maps
each top-level command group as a plug-in, its id the command's name
(ruling 25). ``cli/main.py`` is host, the composition root and the presence
registry: its parser names the groups, and the map must name the same ones.
A plug-in's paths are the modules only its group uses, read strictly over
the import graph (today ``oracle/tui.py`` for ``oracle``), and the home its
code moves to, ``src/invariant/cli/commands/<id>/``, whose ``__init__.py``
is the entry the composition root will import. ``configure`` is the first
group whose code is there (ADR-017 ruling 14, :need:`DEC_ADR_017_I3`): the
questionnaire engine, which ``init`` requires. ``pipeline``'s ``build``
and ``lint`` handlers are the second (ADR-041 D11, :need:`DEC_ADR_041_I1`,
:need:`DEC_ADR_041_I2`): they import no host code, and the composition root
injects what they run. ``queue`` (:need:`DEC_ADR_046_I3`) and ``session``
(:need:`DEC_ADR_046_I6`) have their first handler there in the same way, and so have ``ask``,
``config``'s two commands and three verbs of ``queue`` (:need:`DEC_ADR_045_I7`,
:need:`DEC_ADR_045_I8`, :need:`DEC_ADR_045_I17`). Every other module, ``core/`` and
``domains/`` included, is shared and so host. The features of the oracle's app are plug-ins
of the same map (:need:`DEC_ADR_045_I4B`), each with a folder in the app and its modules in
``oracle/`` (:doc:`/architecture/components/oracle-app/plug-ins`), and
``oracle-app/src/plugins/registry.ts`` is their composition root and presence registry beside
``cli/main.py``. ``host.sdk.surface`` lists the host's files a plug-in may import, one by one:
what those features need. The findings of the rules derived
from the map that existed when it was adopted are baselined like the layer
findings; the app's features have none. ``tests/test_plugin_removal.py`` proves
each group and each feature removable (``absent``, ``locked``), a feature in both
its halves, ``configure``, which ``init`` requires, buildable with its command off
(``resolved``, :need:`DEC_ADR_033_D28`), and the host without any (``empty``).
Moving each
group into its home is backlog work, paid down by the Boy-Scout rule.

**Dependency rule:** arrows point down and never back up. ``core/`` knows
nothing about hosts or the CLI. ``adapters/`` know their ecosystem and nothing
about state. ``hosts/`` know their agent host, implement the protocols ``core/``
defines, and reach the engine only through the CLI. This is what makes the
Claude Code binding replaceable.
