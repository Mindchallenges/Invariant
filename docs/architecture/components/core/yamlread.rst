``core/yamlread``
=================

.. comp:: ``core/yamlread``
   :id: COMP_CORE_YAMLREAD
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_050_D8
   :uses: COMP_CORE_KEPT

   **Owns:** ``safe_load``, what a YAML text says: the same value and the same error, with the same words and the same place, as
   ``yaml.safe_load`` gives for it. It has PyYAML's fast parser (libyaml) read the text where both parsers are known to read it alike, and
   the slow one everywhere else. A text it has read before it does not read again (:need:`COMP_CORE_KEPT`), and each caller gets a value of its own.

   **Never does:** give out an error of the fast parser; read a file; say where in a text something stands (``yaml.compose`` does, and stays the
   slow parser's).

How a text is read
------------------

.. mermaid::

   flowchart TD
       T["a text"] --> K{"read before?"}
       K -- yes --> C["a copy of what it said"]
       K -- no --> G{"is it a text, and has it none of the forms below?"}
       G -- no --> S["the slow parser: the value, or the error"]
       G -- yes --> F{"the fast parser reads it, no deeper than 50 levels, with no '?' in a flow collection"}
       F -- no --> S
       F -- yes --> C

The two are different programs with one grammar. Where the fast one refuses a text, whatever the reason, the slow one reads it and says why. What is
left is where the fast one *reads* what the slow one refuses, or reads another value. These forms go to the slow one unseen:

.. list-table::
   :header-rows: 1
   :widths: 44 56

   * - Form
     - What the fast parser makes of it
   * - A tab, a carriage return, U+0085, U+2028, U+2029, U+FEFF, any character YAML does not allow
     - It takes a tab after a value and U+FEFF inside a text, and folds U+2028 otherwise
   * - ``?`` where a value or a key can begin, and ``?`` in a plain word inside ``[ ]`` or ``{ }``
     - A key of its own before a bracket (``[?]]``), and a part of the word (``[c? x]``)
   * - ``!`` where a value or a key can begin, whatever follows it
     - An empty text where the slow one has nothing (``! ``), and it takes ``{!,}`` and a tag with a second ``!`` in it (``!=!x``)
   * - ``#`` right after the head of a block of text (``>#``, ``|-#``)
     - A comment
   * - A line that begins with ``%``, ``---`` or ``...``
     - Nothing that differs was found. Several documents in a text and directives are rare, and were not looked at as closely
   * - More than 50 levels
     - It has no limit of its own, and the slow one has, by how deep its caller stands

**How that was found out.** The parsers were held beside each other over every text of up to four pieces out of 33 (1.2 million), up to
five out of 22 (5.2 million) and up to six out of 14 (4.8 million), over random texts of 60 pieces at most, over every character below U+0300 and those
around each border, over keys around the 1024 characters a key may have, over nesting to 20 000 levels, and over real files with lines changed in
them.

**What that had missed.** A first guard let ``!=`` pass, since it is an ordinary word in a sentence, and all of these texts agreed. The inspection of the increment then found
``<<: !=! {a: 1}``: the slow parser refuses the tag, and the fast one takes it. Everywhere else a tag nobody knows is refused later, by the part both parsers share, so the difference does not show.
Under ``<<`` the tag is thrown away with its mapping, and a settings file that must be refused was read. The builder's texts had missed it, because none put a tag with two marks below a merge.
So now every ``!`` where a value or a key can begin goes to the slow parser. That costs nothing: of the 368 texts a read of six projects parses, two go there, in under two milliseconds, and
of the 49 YAML files of this repository none does.

With the guard above nothing differed, in the same texts and in new random ones made of tags, merges and ``!=``. ``tests/test_yamlread.py`` keeps a smaller set of the same kinds, and the forms the
inspection found.

**Where libyaml is not there,** the slow parser reads everything, as before.
