``core/questionnaire``
======================

.. comp:: ``core/questionnaire``
   :id: COMP_CORE_QUESTIONNAIRE
   :part_of: SUB_ENGINE

   **Owns:** The configuration questionnaire (ADR-017 D1, D2, increment 1): the shipped
   catalogue (``data/questionnaire/catalogue.yaml``) and its check at load
   (``load_catalogue``, ``Catalogue``, ``Entry``, ``Section``); each question
   resolved against a project (``resolve``, ``Question``): its default and
   provenance as ``config show`` reads them, its current value at the target
   level, the levels allowed to hold its key (``allowed_levels``, ``targets``,
   ``default_target``) and its choices; the commands and docs steps expanded
   into the questions they ask, and the home step into ``home:location``
   (ADR-020 D4: ``HOMES``, ``HOME_DESCRIPTIONS``, ``home_question``,
   ``home_of``, the report's first row); the non-interactive ``init`` report
   (``core_report``, ``render_report``, D9); judging an answer (increment 2):
   its kind read (``parse_answer``, ``Refused``), its choices, path rule and
   command shape checked (``command_problem``, ``command_problems``, the one
   shape check ``doctor`` reads, ruling 13) and the configuration it produces
   validated through a ``Draft`` of the levels; the nearest level that may hold
   an answer (``route``, D4); the write plan, changed answers only, the
   inherited value removing a key (``plan``, ``Answer``, ``LevelWrite``,
   ``WritePlan``, D5, ruling 12); scripted input and the questions as data
   (increment 3, :need:`DEC_ADR_017_I3`): ``--set`` and the ``--answers``
   file read (``parse_set``, ``read_answers``), ids mapped to answers with an
   unknown id refused naming the nearest (``scripted``, ``Scripted``), and
   the ``--questions`` document (``questions_document``); since increment 4
   (:need:`DEC_ADR_017_I4`) the levels' ``questionnaire`` block applied over
   the shipped catalogue and every refusal of it, the one function
   ``Manifest.validate`` calls at load (``catalogue``, ``overridden``,
   ``UNASKED_KEYS``: no question over ``docs.format``, ADR-018 D11), the
   record locations a project's home offers (``offered_locations``), the
   review's rows (``placed``, ``Placed``), an answer moved between levels and
   judged again (``Draft.restored``, ``Draft.moved``) and the one-store check
   of a scripted ``store:location`` (``STORE_LOCATION``, ``step_answer``,
   ``store_location_problem``)

   The draft's manifest is the project's own over other levels (``Manifest.over``),
   so it keeps a project's data store (:need:`DEC_ADR_045_I17`)

   **Never does:** Prompt for anything; write any level; run a command; import
   above ``core``

**Built (:need:`ADR-017 <DEC_ADR_017>`, increment 1).** ``CQUEST`` is
``core/questionnaire``'s reading half (D1, D2). ``CQUEST --> QCAT`` is the
shipped catalogue, ``data/questionnaire/catalogue.yaml``: sections of
questions, each over one manifest key, and the four steps the engine asks by
code (``home``, ``commands``, ``docs``, ``store``; ``home`` since ADR-020's switch),
checked as it loads (``load_catalogue``).
``resolve`` answers each question with its default, the value the
configuration resolves to now, and that value's provenance label, both read
from the ``Manifest`` exactly as ``config show --provenance`` reads them, so the
two cannot disagree (``CQUEST --> MANIFEST``). It also gives the question's
current value at the target level, read from ``Manifest.levels``, the config
levels as read, lowest first, each with its label; the levels allowed to
hold its key, read off the rules the levels enforce at load (``CQUEST --> CHOME`` for what the user level refuses, ``CQUEST --> CSTORES`` for what a
pointer holds); and its choices, from the shipped profiles
(``manifest.profile_names``), the pipeline machines
(``core/machines.pipeline_ids``, the shipped machines and
``methodology.extra_machines`` of kind ``pipeline``; ``core/machines`` is not drawn
here, as for its other readers), the adapters, the privacy patterns and the
record locations. It prompts for nothing and writes nothing. ``CLI --> CQUEST`` is the one caller in increment 1: after a non-interactive ``init``,
its report lists each core question's resolved value and provenance
(``core_report``, ``render_report``) and, under ``--json``, carries them as
``configuration`` (cli.md, ``init``).

**Built (ADR-017, increment 2).** ``core/questionnaire`` gained its judging
and planning half. An answer is parsed by its kind (``parse_answer``), checked
against its choices, its path rule and, for a command, its shape
(``command_problem``), then resolved as the configuration it produces: a
``Draft`` holds the config levels as read with every answer so far placed at
its level and resolves them through ``Manifest.from_raw``, so ``validate`` judges
a typed value exactly as a hand-written one (``check``). ``route`` sends an
answer its level may not hold to the nearest level that may, with the note
that says so (D4), and ``plan`` turns the answers into the writes by level,
changed answers only, an inherited value at a level that sets the key
removing it there (D5, ruling 12). It still prompts for nothing and writes
nothing. ``command_problems`` is the one shape check, read by the questionnaire
at entry and by ``doctor``'s ``command shape`` row (ruling 13), which
``CLI --> CQUEST`` draws. ``CQUEST --> CSTORES`` also reads ``without``, the one
removal of a dotted key the writers share.
