ADR-018: I8G
============

.. dec:: The starter for a documentation repository describes the content it finds
   :id: DEC_ADR_018_I8G
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_018_D11, DEC_ADR_018_D13
   :affects: COMP_CMD_SETUP, COMP_CLI_ONBOARDING, COMP_DOMAINS_DOCS

   - **Where.** ``init`` in a repository whose primary ecosystem is
     ``sphinx`` writes the starter where ADR-020 puts it: the store by
     default, ``invariant-docs/`` in the repository otherwise, refused there
     under I8C's check.
   - **What it adds.** A ``content.rst`` page in the starter's toctree, with
     one element need for each kind of tooling I8F covers that ``init``
     finds, each with its ``paths``, plus one for the toctree layout (the
     content's root ``index`` documents). These are found mechanically, so
     ``init`` writes them. What each element *means* is a design deliverable
     of the first session, as D14 leaves element needs to the design agent.
   - **The external entry** (I8D) is written when the content loads
     ``sphinx_needs``.
   - **Nothing is written into the content tree,** and ``--dry-run`` lists
     ``content.rst`` with the rest of the starter.

Increment 8's builds, each its own session:

+-----------+---------------------------------+---------------------------------------------------+
| Build     | Lands                           | Proven by (toy repositories in the suite,         |
|           |                                 | ruling 24)                                        |
+===========+=================================+===================================================+
| 8a        | BUG_118 in the bugfix lane      | The red test first (``bug-reproducer``): a root   |
|           | (I8B): the precedence in        | ``conf.py`` plus a Sphinx-only ``pyproject.toml`` |
|           | ``adapters.detect``. **Landed** | detects ``sphinx`` alone; adding ``src/pkg``      |
|           | 2026-12-04 (DEC_ADR_015_B118);  | gives ``python`` then ``sphinx``; a content       |
|           | the                             | ``docs/conf.py`` detects ``sphinx``; an           |
|           | ``doctor`` row moved to 8b.     | ``_ext/`` beside a root ``conf.py`` is not code.  |
+-----------+---------------------------------+---------------------------------------------------+
| 8b        | I8C and I8D: the in-repo home   | An in-repo docs project under a root ``conf.py``  |
|           | check at load and in            | refused at load until ``exclude_patterns`` lists  |
|           | ``doctor``,                     | it. A sphinx-needs toy content in a toy store:    |
|           | ``docs.needs.external``, the    | an element linking to a content need builds       |
|           | content's ``needs.json`` built  | strictly; renaming that content need blocks the   |
|           | into the state root, the        | landing, naming the link; a second build with no  |
|           | starter ``conf.py`` reading it, | content change does not rebuild the content's     |
|           | and the digest covering it.     | ``needs.json``. Plain Sphinx content: no entry,   |
|           | I8B's ``doctor`` ecosystem row  | green. A manifest saying ``python`` where         |
|           | (ruling 25).                    | detection says ``sphinx``: the row names both.    |
+-----------+---------------------------------+---------------------------------------------------+
| 8c        | I8E, I8F and I8G:               | A ``.. dec::`` written under the content refused; |
|           | ``design_home`` over the        | the content's own declared need written freely.   |
|           | content, the ``paths`` field,   | A ``conf.py`` change with no decision blocked,    |
|           | ``docs.content_decided`` with   | and passing once a declared decision affects the  |
|           | the extension directories it    | element; an unclaimed CI file named; a prose-only |
|           | covers (``conf_facts`` reading  | change N/A. A change under a directory the        |
|           | literal ``sys.path`` entries),  | content ``conf.py`` puts on ``sys.path`` owes a   |
|           | the judgement guideline, and    | decision, and so does one under ``_ext/`` where   |
|           | ``content.rst`` in the starter. | those entries cannot be read. ``init`` on the toy |
|           |                                 | writes ``content.rst`` that builds strictly, and  |
|           |                                 | nothing in the content tree.                      |
+-----------+---------------------------------+---------------------------------------------------+
| Owed      | The real-repository proof       | One of the four repositories on the other         |
|           | (ruling 24).                    | machine: ``init`` detecting ``sphinx``, the       |
|           |                                 | docs project in the store, ``doctor`` passing,    |
|           |                                 | one session through landing with a read-only      |
|           |                                 | link green. Recorded as residue; it does not hold |
|           |                                 | 8a to 8c.                                         |
+-----------+---------------------------------+---------------------------------------------------+

8a needs nothing from 8b or 8c, so it goes first. 8c's gate reads the
elements that 8b's content build makes linkable, so 8b comes before it.

.. mermaid::

   graph TD
       DETECT["adapters: detect drops an ecosystem that yields (8a, built)"] --> PY["adapters/python_: yields_to_held_content (8a, built)"]
       DETECT --> SPX["adapters/sphinx: holds (8a, built), content needs builder (8b), sys.path entries in conf_facts (8c)"]
       DOCS["domains/docs: content needs.json, INVARIANT_NEEDS_EXTERNAL, content.rst starter (8b, 8c)"] --> SPX
       DOCS --> NEEDS["core/needs: paths field, external needs"]
       MANIFEST["core/manifest: docs.needs.external, in-repo home check (8b)"]
       RULES["core/rules: docs.content_decided, design_home over content (8c)"] --> NEEDS
       RULES --> MANIFEST
