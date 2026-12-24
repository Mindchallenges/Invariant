The settings' own parts
=======================

Every setting is described once, in ``data/settings/catalogue.yaml``, and the page, the two
commands, ``configure`` and ``invariant doctor`` ask these modules about it
(:need:`DEC_ADR_045_D5`, :need:`DEC_ADR_045_I16`, :need:`DEC_ADR_045_I17`). How a change goes
from a tap to a commit is :doc:`/architecture/functions/oracle-app/a-setting-is-changed`.

``core/settings`` answers for all of them; the parts below it change for reasons of their
own.

.. comp:: ``core/settings``
   :id: COMP_CORE_SETTINGS
   :part_of: SUB_ENGINE
   :uses: COMP_CORE_SETTINGS_CATALOGUE, COMP_CORE_SETTINGS_ORDERS, COMP_CORE_SETTINGS_WORDS

   **Owns:** the five questions about a setting, each a pure function of values the
   caller gives: ``find``, which entry a key has, a key without one refused, since a
   key nobody described has no lock and must not pass for a free one; ``compare``,
   where a change leads (looser, tighter, the same); ``locked``, whether it asks for
   the user's word; ``warning``, one sentence of what can go wrong
   (:ref:`ruling 34 <adr-045-ruling-34>`); and ``in_words``. A Facade
   (``patterns.rst#gof.facade``) over its three parts.

   **Never does:** read a project, the user's file or a host: what a comparison needs of
   them is handed in as ``Facts``.

.. comp:: ``core/settings_catalogue``
   :id: COMP_CORE_SETTINGS_CATALOGUE
   :part_of: COMP_CORE_SETTINGS
   :uses: COMP_DATA_SETTINGS, COMP_CORE_MANIFEST

   **Owns:** reading and checking the catalogue once: ``Entry`` (its key, name, one
   sentence, group, shape, choices, order, lock, warning), ``Member`` for a named part of a
   family such as ``enforcement.rules.<check>``, ``Found``, what a key names, and
   ``Catalogue.find``. A file that is not whole is refused, naming the entry: a setting with
   no lock, or an order nobody knows, would be a hole in the lock.

   **Never does:** compare two values, or word one.

.. comp:: ``core/settings_orders``
   :id: COMP_CORE_SETTINGS_ORDERS
   :part_of: COMP_CORE_SETTINGS
   :uses: COMP_CORE_SETTINGS_CATALOGUE, COMP_CORE_RULINGS, COMP_CORE_MACHINES, COMP_CORE_MODELLINE, COMP_CORE_AGENTS, COMP_CORE_MANIFEST

   **Owns:** which of two values is looser: one comparison per order the catalogue names, a
   Strategy (``patterns.rst#gof.strategy``) in one table, ``Comparison`` with the reason in
   plain words, and ``Facts``, what a comparison needs and the core cannot know. What
   another module knows is asked of it: how strong a level is, of ``core/rulings``; which
   checks a kind of work has, of ``core/machines``; the model ladder, of
   ``core/modelline``. **It fails closed:** two values that cannot be compared are looser.

   **Never does:** read a project; name a model or an effort level of its own.

.. comp:: ``core/settings_words``
   :id: COMP_CORE_SETTINGS_WORDS
   :part_of: COMP_CORE_SETTINGS
   :uses: COMP_CORE_SETTINGS_CATALOGUE, COMP_CORE_SETTINGS_ORDERS

   **Owns:** how a value reads: a choice by its words in the catalogue, a number with what
   it counts, "nothing set" as what it means, a long list or a mapping by its count
   (``oracle.information-is-counted``). The page and ``config show`` say the same because
   both ask here.

   **Never does:** hide a value the setting should not have: it is shown as it is.

.. comp:: ``core/settings_values``
   :id: COMP_CORE_SETTINGS_VALUES
   :part_of: COMP_CORE_SETTINGS
   :uses: COMP_CORE_SETTINGS_CATALOGUE, COMP_CORE_SETTINGS_ORDERS, COMP_CORE_SETTINGS_WORDS

   **Owns:** ``read``, a typed text as a value of the setting's shape (a choice's own word
   or its words, hours as ``8-20``, a list with commas, a mapping as YAML), and ``typed``,
   the way back, what stands in the field before anybody types. The command and the page's
   field read alike.

   **Never does:** judge more than the shape: whether the project can hold the value is the
   load's answer.

.. comp:: ``core/settings_walk``
   :id: COMP_CORE_SETTINGS_WALK
   :part_of: COMP_CORE_SETTINGS
   :uses: COMP_CORE_SETTINGS

   **Owns:** two resolved configurations in, each setting that changed out (``changed``,
   ``Change``) and those of them that need the user's word (``locked``). A value that only
   follows another, a check's level out of the profile or a command out of the language, is
   that other's change and is not named twice.

   **Never does:** read a file: the caller resolves both sides over the same lower levels.

.. comp:: ``core/settings_signed``
   :id: COMP_CORE_SETTINGS_SIGNED
   :part_of: COMP_CORE_SETTINGS
   :uses: COMP_CORE_SIGNING, COMP_CORE_RULINGS, COMP_CORE_SETTINGS_ORDERS

   **Owns:** whether somebody's word allows a value: ``signed_for``, the newest record
   whose plan names the key and the value and whose part is this project's, or why the one
   that names it does not hold; ``confirmed_for``, a typed yes to exactly that value.

   **Never does:** decide that a change needs one (``core/settings`` does).

.. comp:: ``core/settings_landing``
   :id: COMP_CORE_SETTINGS_LANDING
   :part_of: COMP_CORE_SETTINGS
   :uses: COMP_CORE_SETTINGS_WALK, COMP_CORE_SETTINGS_SIGNED, COMP_CORE_SETTINGS_LINES, COMP_CORE_RULINGS, COMP_CORE_MANIFEST, COMP_CORE_HOME, COMP_CORE_SIGNING, COMP_CORE_IDENTITY, COMP_CORE_GIT

   **Owns:** the proof that no locked setting got looser without the user's word, which
   ``config.changes_signed`` asks at a landing. ``judged`` takes a ``Landing`` (the project,
   the change's tree, the commits its settings and its log are compared with, and how a
   commit is read) and what is looser in the user's own file, and gives an ``Answer``. The
   project's own level at the merge base is walked against the one the change leaves: as the
   file lies in the tree and, where that is something else, as it is committed. Each locked
   change needs a word the base does not have: a signed record that verifies and is this
   project's, or a typed yes to that value. A word for a whole block covers each of its
   parts. The keys a ``store migrate`` moves are left to that command until its move is
   finished. Without facts every model counts as bigger; without the user's own file the
   answer says that nobody looked. **It fails closed:** what cannot be read or compared is no
   yes.

   **Never does:** import ``core/rules``: what the registry knows of a landing is handed in;
   find the merge base or a store's base; ask for a word.

.. comp:: ``core/settings_edit``
   :id: COMP_CORE_SETTINGS_EDIT
   :part_of: COMP_CORE_SETTINGS
   :uses: COMP_CORE_SETTINGS_WALK, COMP_CORE_SETTINGS_LINES, COMP_CORE_RULINGS, COMP_CORE_MANIFEST, COMP_CORE_HOME, COMP_CORE_GIT

   **Owns:** what an edit of a settings file by hand would loosen, which
   ``config.rulings_by_user`` asks before the edit is made. ``refused`` walks each level the
   file holds (a repository's one, the two of the user's own file, a store's own and one for
   each repository in it) from the text before to the text after, and gives the ``Answer``
   that refuses, or ``None``. A text that did not load is compared with the last one that
   did. No word is looked for here, since an agent's edit cannot hold one.

   **Never does:** import ``core/rules``; guard a ruling, a signer or the signed log, which
   ``core/rules`` does with ``core/rulings``.

.. comp:: ``core/settings_lines``
   :id: COMP_CORE_SETTINGS_LINES
   :part_of: COMP_CORE_SETTINGS
   :uses: COMP_CORE_SETTINGS, COMP_CORE_SETTINGS_WALK, COMP_CORE_SETTINGS_VALUES

   **Owns:** what a refusal of a locked change says: ``Answer``, a value the registry turns
   into its verdict; ``in_words``, a change with both values; and ``lines_for`` and
   ``line_for``, the command that settles it with the user's word, one for all the parts of a
   block. The landing and the hook say the same because both ask here.

   **Never does:** decide what is locked, or who allowed it.

Who asks them: ``config set``, ``config show``, ``configure`` and the app's Settings screen;
and ``core/rules``, whose check at the landing (``config.changes_signed``) asks
``core/settings_landing`` and whose edit hook (``config.rulings_by_user``) asks
``core/settings_edit``. Neither imports ``core/rules``, and no setting's module does, so the
registry reads them at its top like every other reader.
