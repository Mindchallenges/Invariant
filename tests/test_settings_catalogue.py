"""ADR-045 increment 16: every setting is described once, with its lock.

D5: no key without an entry, and no entry nobody accepts. The keys are walked
out of the code's own defaults and validators, never listed here, so a new key
cannot ship without a name, an order and a lock. D8: the locks are the user's
ruling, held here as the record's table has them. The questionnaire keeps its
questions; its choices are held to the catalogue's.
"""

from __future__ import annotations

import ast
import inspect
import re

import pytest
from app_words import old_words

from invariant import adapters
from invariant.cli.main import LAUNCH_HOSTS
from invariant.core import (
    docformat,
    home,
    machines,
    manifest,
    needs,
    questionnaire,
    rules,
    settings,
    settings_catalogue,
    stores,
    storescan,
    storesync,
)
from invariant.core.agents import TIERS
from invariant.core.errors import ManifestError
from invariant.core.manifest import (
    DATA_DIR,
    DEFAULTS,
    RECORD_LOCATIONS,
    Level,
    Manifest,
)
from invariant.core.privacy import PATTERNS
from invariant.core.settings import Facts
from invariant.core.settings_words import unit_words
from invariant.hosts.claude_code import HOST_KIND

CATALOGUE = settings.catalogue()
ENTRIES = {entry.key: entry for entry in CATALOGUE}

# -- the keys the configuration accepts, asked of the code --------------------------------

#: Where each tuple of accepted keys in core/manifest stands. A tuple this map
#: does not place fails a test below, so a new block is never missed.
KEY_TUPLES = {
    "_AGENTS_KEYS": "agents",
    "_HOST_KEYS": "host",
    "_ORACLE_KEYS": "oracle",
    "_REVIEWS_KEYS": "oracle.reviews",
    "_CHAIN_KEYS": "oracle.chain",
    "_GUIDELINES_KEYS": "guidelines",
    "_GUIDELINES_PATH_KEYS": "guidelines",
    "_INJECTION_KEYS": "guidelines.injection",
    "_VERDICTS_KEYS": "guidelines.verdicts",
    "_ASSESS_KEYS": "docs.assess",
    "_DOCS_KEYS": "docs",
    "_NEEDS_KEYS": "docs.needs",
    "_ADOPT_KEYS": "docs.adopt",
    "_AREAS_KEYS": "docs.assess.areas",
    "_PAGES_KEYS": "docs.pages",
    "_QUESTIONS_KEYS": "oracle.questions",
}
#: Tuples that name the parts of one entry of a list or a mapping, no key.
PART_TUPLES = {"_DECLARED_AREA_KEYS", "TARGET_KEYS"}


def leaves(node, prefix=""):
    """Every key that holds a value: an empty mapping is one, a filled one is not."""
    for key, value in node.items():
        if isinstance(value, dict) and value:
            yield from leaves(value, f"{prefix}{key}.")
        else:
            yield f"{prefix}{key}"


def read_by_the_manifest():
    """The keys ``Manifest`` reads of its own data, defaulted or not."""
    tree = ast.parse(inspect.getsource(manifest.Manifest))

    def of_self(node, name):
        return isinstance(node, ast.Attribute) and node.attr == name and (
            isinstance(node.value, ast.Name) and node.value.id == "self")

    for node in ast.walk(tree):
        named = None
        if isinstance(node, ast.Call) and node.args and isinstance(node.func, ast.Attribute):
            if of_self(node.func, "get") or (node.func.attr == "get"
                                             and of_self(node.func.value, "data")):
                named = node.args[0]
        elif isinstance(node, ast.Subscript) and of_self(node.value, "data"):
            named = node.slice
        elif isinstance(node, ast.Compare) and any(of_self(c, "data") for c in node.comparators):
            named = node.left
        if isinstance(named, ast.Constant) and isinstance(named.value, str):
            yield named.value


def accepted_by_a_project():
    found = set(leaves(DEFAULTS)) | set(read_by_the_manifest())
    for name, where in KEY_TUPLES.items():
        found |= {f"{where}.{key}" for key in getattr(manifest, name)}
    found |= {f"records.{record}" for record in RECORD_LOCATIONS}
    found |= {f"enforcement.rules.{spec.id}" for spec in rules.all_rules()}
    found |= {f"sync.{key}" for key in storesync.SYNC_DEFAULTS}
    found |= {f"privacy.store.{key}" for key in storescan.STORE_PRIVACY_KEYS}
    found |= {f"store.{key}" for key in stores.STORE_KEYS} | set(stores.POINTER_KEYS)
    found.add("enforcement.rulings")
    for ecosystem in adapters.available():
        found |= set(leaves(adapters.defaults_for(ecosystem)))
    # A block is not a key: what stands in it is.
    return {key for key in found if not any(other.startswith(key + ".") for other in found)}


def accepted_by_the_mac():
    """The user file's keys. ``defaults`` is a level, not a setting: it holds a
    project's keys, which are walked above."""
    blocks = {"chain": home._CHAIN_KEYS, "signing": home._SIGNING_KEYS,
              "storage": home._STORAGE_KEYS}
    found = {f"{block}.{key}" for block, keys in blocks.items() for key in keys}
    return found | set(home._TOP_KEYS) - {"defaults", *blocks}


class TestCompleteness:
    @pytest.mark.parametrize("key", sorted(accepted_by_a_project() | accepted_by_the_mac()))
    def test_every_accepted_key_has_an_entry(self, key):
        assert settings.find(key).entry

    def test_every_entry_describes_a_key_somebody_accepts(self):
        accepted = accepted_by_a_project() | accepted_by_the_mac()
        nobody = [entry.key for entry in CATALOGUE
                  if not any(key == entry.base or key.startswith(entry.base + ".")
                             for key in accepted)]
        assert nobody == []

    def test_each_is_said_to_be_where_it_is_written(self):
        mac = {settings.find(key).entry.key for key in accepted_by_the_mac()}
        assert mac - {"version"} == {e.key for e in CATALOGUE if e.on == "mac"}

    def test_the_walk_sees_the_keys_with_no_default(self):
        assert {"steps", "targets", "records.queue", "sync.offline", "privacy.store.scan",
                "enforcement.rulings", "store.repos"} <= accepted_by_a_project()

    def test_no_tuple_of_keys_in_the_manifest_is_left_out(self):
        named = {name for name in vars(manifest)
                 if name.endswith("_KEYS") and isinstance(getattr(manifest, name), tuple)}
        assert named - PART_TUPLES == set(KEY_TUPLES)

    def test_a_key_nobody_described_is_refused(self):
        with pytest.raises(ManifestError, match="oracle.chain.invented"):
            settings.find("oracle.chain.invented")


class TestFamilies:
    def test_every_check_has_words_of_its_own(self):
        assert set(ENTRIES["enforcement.rules.<check>"].members) == {
            spec.id for spec in rules.all_rules()}

    def test_every_command_kind_of_work_and_agent_has_too(self):
        agents = {path.stem for path in (DATA_DIR / "agents").glob("*.md")}
        assert set(ENTRIES["commands.<name>"].members) == set(manifest.COMMAND_NAMES)
        assert set(ENTRIES["host.tier_map.<work>"].members) == set(TIERS)
        assert set(ENTRIES["host.tier_effort.<work>"].members) == set(TIERS)
        assert set(ENTRIES["agents.tiers.<agent>"].members) == agents
        assert set(ENTRIES["oracle.chain.delivered_states.<kind>"].members) == set(
            needs.ITEM_ROLES)

    def test_a_part_reads_by_its_own_name(self):
        found = settings.find("enforcement.rules.coverage.meets_floor")
        assert (found.part, found.name, found.first) == (
            "coverage.meets_floor", "Too little is covered", True)

    def test_a_projects_own_step_keeps_the_familys_words(self):
        found = settings.find("enforcement.rules.step.publish")
        assert (found.part, found.member) == ("step.publish", None)
        assert (found.name, found.says) == (found.entry.name, found.entry.says)
        assert not found.first

    def test_the_longest_way_wins(self):
        assert settings.find("commands.node.test").entry.key == "commands.<language>.<name>"
        assert settings.find("commands.test").entry.key == "commands.<name>"
        assert settings.find("commands").part is None

    def test_below_a_mapping_stands_the_mapping(self):
        found = settings.find("steps.publish.run")
        assert (found.entry.key, found.part) == ("steps", "publish.run")


# -- D8: the locks are the user's ruling -------------------------------------------------

#: The record's table, lock by lock. Lowering one takes a new ruling.
D8 = {
    "looser": """
        oracle.chain.queue oracle.chain.backlog oracle.chain.mirror
        oracle.chain.mirror_states oracle.chain.delivered_states
        oracle.chain.reproduce_first oracle.chain.daily_cap chain.machine_cap
        chain.weekly_usage_max oracle.chain.hours oracle.chain.failover
        enforcement.profile enforcement.rules methodology.gates.coverage_min
        methodology.gates.coverage_scope methodology.gates.coverage_exclude
        methodology.gates.non_source methodology.gates.coverage_advisory_paths
        methodology.gates.coverage_baseline guidelines.baseline
        methodology.gates.schedule.cadence_days methodology.gates.schedule.grace_days
        methodology.gates.schedule.gates methodology.gates.schedule.held_paths
        methodology.extra_machines docs.needs.state docs.require_diagram_update
        docs.needs.types docs.needs.require_links docs.needs.refused_paths
        docs.assess.checks docs.assess.sections docs.needs.decision_statuses
        docs.assess.areas.exclude docs.onboarding privacy.enabled privacy.patterns
        privacy.extra privacy.scope privacy.allow memory.managed memory.index_generated
        host.window_model host.tier_map agents.tiers host.window_effort host.tier_effort
        oracle.questions.incomplete host.forbidden_models agents.library agents.roles.design agents.roles.review
        agents.roles.judge signing.minimum_model project.ecosystems session.push
        session.exempt_paths items.exempt session.plan_stale_days methodology.pipeline
    """,
    "always": """
        oracle.chain.prompt oracle.chain.reproduce_prompt records.queue paths.queue
        host.kind signing.model_ladder guidelines.ruleset commands steps targets discover
        vars records.docs records.backlog records.guidelines records.memory
        records.reports records.sweeps records.hooks records.agents paths.state paths.docs
        paths.memory paths.memory_index paths.reports paths.sweeps store_naming repos
        signing.signers signing.revoked
    """,
    "free": """
        oracle.questions.where oracle.questions.window_minutes oracle.questions.keep_days
        oracle.questions.voice_when oracle.questions.voice_after oracle.questions.voice_hours
        oracle.chain.bind_wait oracle.chain.kill_after oracle.chain.stall_after
        oracle.chain.health_after oracle.chain.health_reply oracle.chain.end_window
        oracle.chain.end_window_wait oracle.reviews.days methodology.gates.build_timeout
        docs.format docs.diagrams docs.index docs.adopt.mode
        docs.adopt.source docs.assess.areas.from docs.assess.areas.globs
        docs.assess.areas.declared agents.local agents.overlays host.launch
        signing.wait_minutes guidelines.checklist guidelines.instruction_files
        guidelines.injection.max_lines guidelines.injection.on_edit
        guidelines.injection.oversight guidelines.verdicts.note_max_chars project.name
        questionnaire session.worktree_dir session.worktree_prefix items.backend items.path
        items.closed_path items.id_prefix items.id_strategy items.commit_on_write
    """,
    "none": "enforcement.rulings version",
}
RULED = {key: lock for lock, keys in D8.items() for key in keys.split()}
#: Keys the code accepts and the table does not hold, with the lock proposed.
PROPOSED = {
    "storage.warn_below": "free",
    "storage.starts_from": "looser",
    "storage.runs_from": "looser",
    "storage.tell_above": "free",
    "oracle.chain.common_files": "looser",
    "docs.levels": "looser",
    "docs.pages.max_lines": "looser",
    "docs.needs.srcdir": "always",
    "store": "always",
    "privacy.store.scan": "looser",
    "sync.pull_at_start": "looser",
    "sync.push_after_landing": "looser",
    "sync.offline": "looser",
    "sync.diverged": "looser",
    "sync.timeout_seconds": "free",
}


class TestLocks:
    @pytest.mark.parametrize("key", sorted(RULED))
    def test_as_the_user_ruled(self, key):
        assert settings.find(key).entry.lock == RULED[key]

    def test_what_the_table_does_not_hold_is_named_with_its_proposal(self):
        beside = {e.base: e.lock for e in CATALOGUE if e.base not in RULED}
        assert beside == PROPOSED

    def test_a_setting_whose_files_only_a_person_moves_says_so(self):
        """DEC_ADR_045_I17: what no command moves takes a value only at the Mac."""
        assert {e.key for e in CATALOGUE if e.moves} == {
            *(e.key for e in CATALOGUE if e.key.startswith("paths.")),
            "docs.needs.srcdir", "records.hooks", "records.agents"}

    def test_a_record_is_not_a_setting(self):
        assert [e.key for e in CATALOGUE if not e.settable] == ["enforcement.rulings", "version"]


# -- the words -----------------------------------------------------------------------------

BOARD = {
    "Line": ["Start the next task by itself", "Take work from the backlog",
             "Tasks started a day", "Week’s budget", "Service hours",
             "Tell me when nothing moves for", "Ask a long task how it is going",
             "When a task does not start, try others"],
    "Checkpoints": [
        "Strictness", "Tests pass", "Tests must cover", "Too little is covered",
        "Design documents are up to date", "Nothing private in the text", "Full test run"],
    "Models and agents": ["Main conversation", "Effort", "Design work", "Everyday agent work",
                          "Never used", "A separate judge"],
    # Its rows are a count and two actions, no setting's value.
    "House rules": [],
    "Project": ["Usual route", "Test command", "Send work to the internet by itself",
                "Where the line is kept"],
    "Storage": ["Tell me when less is free than", "New tasks need this much space",
                "Test runs need this much space", "Tell a task to tidy up above"],
    # Alerts and trusted devices are the oracle's own records, no setting.
    "Trusted devices and passkeys": ["Passkeys that can sign"],
    "Questions to you": ["Where a question appears", "Questions without enough to decide",
                         "Talk to me when everything stands still",
                         "Hours you may be asked aloud"],
}


def words():
    """Every text the user reads, with where it stands."""
    for entry in CATALOGUE:
        yield entry.key, entry.name
        yield entry.key, entry.says
        if entry.warns:
            yield entry.key, entry.warns
        for choice in entry.choices:
            yield entry.key, choice.says
            if choice.warns:
                yield entry.key, choice.warns
        if entry.unset is not None:
            yield entry.key, entry.unset.says
            if entry.unset.warns:
                yield entry.key, entry.unset.warns
        for part, member in entry.members.items():
            yield f"{entry.key} {part}", member.name
            yield f"{entry.key} {part}", member.says


class TestWords:
    def test_the_boards_rows_by_name_and_group(self):
        first = {title: set() for title in CATALOGUE.groups.values()}
        for entry in CATALOGUE:
            rows = [w.name for w in (entry, *entry.members.values()) if w.first]
            first[CATALOGUE.groups[entry.group]] |= set(rows)
        assert first == {title: set(rows) for title, rows in BOARD.items()}
        assert list(first) == list(BOARD)

    def test_no_key_command_or_path_in_what_is_read(self):
        technical = re.compile(r"[_/`{}<>\\]|\w\.\w|\binvariant\b|\b[A-Z]+_|\bADR\b|--")
        assert [(key, text) for key, text in words() if technical.search(text)] == []

    def test_a_sentence_is_one_sentence_and_a_name_is_none(self):
        for entry in CATALOGUE:
            for told in (entry, *entry.members.values()):
                assert told.says.endswith(".") and told.says.count(". ") == 0, told.says
                assert not told.name.endswith("."), told.name

    def test_no_old_word_in_what_is_read(self):
        """Ruling 37: the app's own words. A program is named only as a value."""
        read = [*words(), *(("the groups", title) for title in CATALOGUE.groups.values())]
        assert [(key, text) for key, text in read if old_words([text])] == [
            ("host.kind", "Claude Code")]

    def test_no_two_rows_carry_one_name(self):
        names = [w.name for e in CATALOGUE for w in (e, *e.members.values())]
        assert sorted({n for n in names if names.count(n) > 1}) == []

    def test_the_usual_one_says_which(self):
        """"The usual model" alone tells nobody what works for them."""
        facts = Facts(
            words={"xhigh": "Extra high"},
            unset={"host.window_model": "opus", "host.window_effort": "xhigh",
                   "chain.weekly_usage_max": 95, "host.tier_effort": {"deep": "high"},
                   "host.forbidden_models": ["haiku"], "signing.wait_minutes": 10,
                   "oracle.chain.mirror_states": {"bug": ["reproduced"]}})
        for key, said in (
            ("host.window_model", "Opus, the usual one"),
            ("host.window_effort", "Extra high, the usual one"),
            ("chain.weekly_usage_max", "95 %, the usual limit"),
            ("host.tier_effort.deep", "High, the usual one"),
            ("host.forbidden_models", "Haiku, as usual"),
            ("signing.wait_minutes", "10 minutes, the usual time"),
            ("sync.timeout_seconds", "20 seconds, the usual time"),
            # Too long to name, and what nobody said.
            ("oracle.chain.mirror_states", "The usual ones"),
            ("docs.needs.types", "The usual seven"),
            ("host.tier_effort.light", "The usual effort"),
            # Words of its own need no other.
            ("oracle.chain.daily_cap", "No limit"),
        ):
            assert settings.in_words(key, None, facts) == said
        assert settings.in_words("host.window_model", None) == "The usual model"

    @pytest.mark.parametrize("key, behind", [
        ("oracle.chain.health_after", "hours"), ("oracle.chain.bind_wait", "minutes"),
        ("oracle.chain.kill_after", "seconds"), ("oracle.chain.stall_after", "hours"),
        ("methodology.gates.coverage_min", "%"), ("oracle.chain.daily_cap", None),
        ("oracle.chain.failover", None), ("methodology.gates.schedule.cadence_days", "days"),
        ("docs.pages.max_lines", "lines"), ("session.push", None)])
    def test_what_stands_behind_the_field_of_a_number(self, key, behind):
        assert unit_words(settings.find(key).entry) == behind

    def test_what_is_asked_first_stands_first(self):
        """How much must be covered comes before what happens when it is not."""
        order = list(ENTRIES)
        assert order.index("methodology.gates.coverage_min") < order.index(
            "enforcement.rules.<check>")

    @pytest.mark.parametrize("key, value, said", [
        ("oracle.chain.queue", "auto", "By itself"),
        ("oracle.chain.daily_cap", None, "No limit"),
        ("oracle.chain.daily_cap", 12, "12"),
        ("oracle.chain.daily_cap", 1234567, "1234567"),
        ("chain.weekly_usage_max", 95, "95 %"),
        ("oracle.chain.stall_after", 2, "2 hours"),
        ("oracle.chain.stall_after", 1, "1 hour"),
        ("oracle.chain.stall_after", 2.5, "2.5 hours"),
        ("oracle.chain.health_after", 14400, "4 hours"),
        ("oracle.chain.health_reply", 900, "15 minutes"),
        ("oracle.chain.kill_after", 10, "10 seconds"),
        ("oracle.chain.kill_after", 90, "90 seconds"),
        ("oracle.chain.end_window_wait", 10, "10 minutes"),
        ("oracle.reviews.days", 14, "14 days"),
        ("methodology.gates.schedule.cadence_days", 1, "Every day"),
        ("methodology.gates.schedule.cadence_days", 7, "Every 7 days"),
        ("guidelines.injection.max_lines", 40, "40 lines"),
        ("guidelines.verdicts.note_max_chars", 280, "280 characters"),
        ("oracle.chain.hours", None, "Any time"),
        ("oracle.chain.hours", [0, 24], "Any time"),
        ("oracle.chain.hours", [22, 6], "22 to 6 o’clock"),
        ("oracle.chain.hours", [0, 6], "Midnight to 6 o’clock"),
        ("oracle.chain.hours", [22, 24], "22 o’clock to midnight"),
        ("oracle.chain.hours", [8, 20], "8 to 20 o’clock"),
        ("oracle.chain.hours", "nights", "nights"),
        ("enforcement.rules.test.all_pass", "block", "Stops the work"),
        ("enforcement.rules.test.all_pass", False, "Off"),
        ("enforcement.rules", {"test.all_pass": "block"}, "1 entry"),
        ("enforcement.rules", {}, "None"),
        ("session.push", True, "On"),
        ("privacy.allow", [], "None"),
        ("agents.roles.design", [], "Nobody in particular"),
        ("agents.library", [], "None"),
        ("privacy.patterns", ["emails", "links"], "Email addresses and links"),
        ("privacy.patterns", ["emails", "links", "tokens"],
         "Email addresses, links and secret keys"),
        ("project.ecosystems", ["python", "dart"], "Python and Dart"),
        ("agents.roles.judge", ["guideline-judge"], "The judge"),
        ("agents.roles.review", ["compliance-reviewer", "guideline-judge"],
         "The inspection agent and the judge"),
        ("agents.local", ["our-tester"], "Our tester"),
        ("host.window_model", "opus", "Opus"),
        ("host.window_model", "claude-opus-5-5", "Claude Opus 5.5"),
        ("host.window_effort", "high", "High"),
        ("host.tier_map.deep", "fable", "Fable"),
        ("host.forbidden_models", ["haiku", "sonnet"], "Haiku and Sonnet"),
        ("oracle.chain.failover", 0, "None"),
        ("oracle.chain.failover", 1, "One more"),
        ("oracle.chain.failover", 3, "3 more"),
        ("items.id_prefix", "", "Nothing"),
        ("docs.pages.max_lines", 500, "500 lines"),
        ("privacy.scope", ["a", "b", "c", "d"], "4 entries"),
        ("docs.needs.require_links", [{"from": "bug", "to": "element"}], "1 entry"),
        ("docs.diagrams", "mermaid", "Mermaid"),
        ("vars", {"a": 1, "b": 2}, "2 entries"),
        ("vars", "text", "text"),
        ("commands.test", "run the tests", "run the tests"),
        ("project.name", None, "Not set"),
        # A value it should not have is shown, not hidden.
        ("oracle.chain.queue", "sometimes", "sometimes"),
        ("oracle.chain.daily_cap", True, "On"),
        ("enforcement.rules", "block", "block"),
    ])
    def test_a_value_reads_in_words(self, key, value, said):
        assert settings.in_words(key, value) == said


# -- the choices are the code's ----------------------------------------------------------


def values(key):
    return [choice.value for choice in settings.find(key).entry.choices]


class TestChoices:
    @pytest.mark.parametrize("key, known", [
        ("oracle.chain.queue", manifest.CHAIN_MODES),
        ("oracle.chain.backlog", manifest.CHAIN_MODES),
        ("oracle.chain.end_window", manifest.CHAIN_END_WINDOW),
        *((f"oracle.questions.{key}", known)
          for key, known in manifest.QUESTION_CHOICES.items()),
        ("enforcement.profile", manifest.profile_names()),
        ("enforcement.rules", [level.value for level in Level]),
        ("methodology.gates.schedule.gates", manifest.SCHEDULABLE_GATES),
        ("docs.needs.state", needs.STATES),
        ("docs.onboarding", manifest.ONBOARDING_MODES),
        ("docs.adopt.mode", manifest.ADOPT_MODES),
        ("docs.assess.checks", manifest.ASSESS_CHECKS),
        ("docs.assess.areas.from", manifest.AREA_SOURCES),
        ("docs.format", docformat.READERS),
        ("privacy.patterns", PATTERNS),
        ("project.ecosystems", adapters.available()),
        ("methodology.pipeline", machines.pipeline_ids()),
        ("agents.library", [path.stem for path in (DATA_DIR / "agents").glob("*.md")]),
        ("agents.tiers", TIERS),
        ("host.kind", [HOST_KIND]),
        ("host.launch", LAUNCH_HOSTS),
        ("store_naming", home.STORE_NAMINGS),
        ("sync.offline", storesync.OFFLINE_CHOICES),
        ("sync.diverged", storesync.DIVERGED_CHOICES),
        *((f"records.{record}", places) for record, places in RECORD_LOCATIONS.items()),
    ])
    def test_each_value_the_code_takes_has_its_words(self, key, known):
        assert sorted(values(key)) == sorted(known)

    def test_a_value_that_is_not_built_is_not_offered(self):
        assert values("methodology.gates.coverage_scope") == ["all", "touched"]
        assert settings.in_words("methodology.gates.coverage_scope", "affected") == "affected"

    def test_a_switch_is_on_and_off(self):
        for entry in CATALOGUE:
            if entry.shape == "switch":
                assert {c.value: c.says for c in entry.choices} == {True: "On", False: "Off"}

    def test_every_default_is_a_choice(self):
        for entry in CATALOGUE:
            value = Manifest.get(type("Defaults", (), {"data": DEFAULTS}), entry.base)
            if entry.shape in ("choice", "switch") and not entry.family and value is not None:
                assert entry.choice(value), entry.key


#: What each kind of question may be asked over.
ASKED_OVER = {
    "choice": {"choice"}, "bool": {"switch"}, "list": {"list"}, "count": {"number"},
    "percent": {"number"}, "command": {"text"}, "path": {"text"}, "text": {"text", "choice"},
}


class TestQuestionnaire:
    """D5: the questionnaire keeps its questions, and offers nothing the
    catalogue has no words for."""

    @pytest.fixture
    def questions(self, tmp_path):
        project = Manifest.from_raw({}, root=tmp_path, path=tmp_path / "invariant.yaml", env={})
        return [q for q in questionnaire.resolve(questionnaire.load_catalogue(), project) if q.key is not None]

    def test_every_question_is_asked_over_a_described_setting(self, questions):
        assert len(questions) > 15
        for question in questions:
            assert settings.find(question.key).entry.shape in ASKED_OVER[question.kind]

    def test_its_choices_are_the_catalogues(self, questions):
        for question in questions:
            if question.choices is None:
                continue
            said = set(values(question.key))
            if question.key.startswith("records."):
                # A project is offered only the places it can use.
                assert set(question.choices) <= said, question.key
            else:
                assert set(question.choices) == said, question.key


# -- a catalogue that is not whole is refused ----------------------------------------------

WHOLE = {
    "version": 1,
    "groups": {"queue": "Queue"},
    "settings": [{
        "key": "a.b", "name": "A name", "says": "What it does.", "group": "queue",
        "shape": "number", "unit": "count", "order": "higher", "lock": "looser",
        "unset": {"says": "No limit", "is": "loosest"},
    }],
}


def written(tmp_path, change=None, **top):
    """The whole catalogue with one entry's keys changed; ``None`` drops one."""
    import yaml

    entry = {**WHOLE["settings"][0], **(change or {})}
    body = {**WHOLE, "settings": [{k: v for k, v in entry.items() if v is not None}], **top}
    path = tmp_path / "catalogue.yaml"
    path.write_text(yaml.safe_dump(body, sort_keys=False), encoding="utf-8")
    return path


class TestLoading:
    def test_a_whole_one_loads(self, tmp_path):
        read = settings_catalogue.load(written(tmp_path))
        assert [e.key for e in read] == ["a.b"] and read.find("a.b").first is False

    @pytest.mark.parametrize("change, said", [
        ({"name": None}, "needs name"),
        ({"says": "two\nlines"}, "needs says"),
        ({"group": "nowhere"}, "group is 'nowhere'"),
        ({"shape": "colour"}, "shape is 'colour'"),
        ({"order": None}, "order is None"),
        ({"lock": None}, "lock is None"),
        ({"on": "phone"}, "on is 'phone'"),
        ({"unit": None}, "unit is None"),
        ({"typed_in": "hour"}, "typed_in is for a number of seconds"),
        ({"unit": "second", "typed_in": "day"}, "typed_in is 'day'"),
        ({"named": 1}, "named must be true or false"),
        ({"colour": 1}, "has 'colour'"),
        ({"first": "yes"}, "first must be true or false"),
        ({"unset": "never"}, "unset needs what it says"),
        ({"unset": {"says": "None", "is": "empty"}}, "is is 'empty'"),
        ({"unset": {"says": "None", "was": 1}}, "has 'was'"),
        ({"unset": {"says": "None", "is": "loosest", "which": 1}}, "which must be one line"),
        ({"order": "none"}, "has no order"),
        ({"order": "span"}, "does not compare a number"),
        ({"ladder": "models"}, "has ladder"),
        ({"shape": "text", "order": "adding", "unset": None}, "has unit"),
        ({"shape": "switch", "unit": None, "order": "list"}, "needs its choices"),
        ({"choices": []}, "choices must be a list"),
        ({"choices": [{"value": 1}]}, "a choice needs its value"),
        ({"choices": [{"value": 1, "says": "One", "x": 1}]}, "has 'x'"),
        ({"members": {"c": {"name": "C", "says": "It."}}}, "names no part"),
        ({"key": "a.<b>", "members": ["c"]}, "members must map"),
        ({"key": "a.<b>", "members": {"c": {"name": "C"}}}, "member c needs a name"),
        ({"changed_by": 3}, "changed_by must be one line"),
        ({"warns": 3}, "warns must be one sentence"),
        ({"moves": "yes"}, "moves must be true or false"),
        ({"moves": True, "changed_by": "a command"}, "but a command moves them"),
        ({"warns": "It spends more.", "lock": "free"}, "warns of a change that never asks"),
        ({"unset": {"says": "No limit", "is": "loosest", "warns": ""}},
         "warns must be one sentence"),
        ({"unset": {"says": "No limit", "is": "loosest", "warns": "It spends more."},
          "lock": "free"}, "warns of a change that never asks"),
        ({"choices": [{"value": 1, "says": "One", "warns": ["x"]}]},
         "warns must be one sentence"),
    ])
    def test_an_entry_that_is_not_is_refused_by_name(self, tmp_path, change, said):
        with pytest.raises(ManifestError, match=re.escape(said)) as refused:
            settings_catalogue.load(written(tmp_path, change))
        assert (change.get("key") or "a.b") in str(refused.value)

    @pytest.mark.parametrize("top, said", [
        ({"version": 2}, "version 2"),
        ({"groups": ["queue"]}, "groups must map"),
        ({"settings": {}}, "must be a list"),
        ({"settings": ["a.b"]}, "must be a mapping with a key"),
        ({"settings": WHOLE["settings"] * 2}, "described twice"),
        ({"more": 1}, "has 'more'"),
    ])
    def test_the_file_itself(self, tmp_path, top, said):
        with pytest.raises(ManifestError, match=said):
            settings_catalogue.load(written(tmp_path, **top))

    @pytest.mark.parametrize("text, said", [("[1", "not valid YAML"), ("- 1", "a mapping")])
    def test_no_yaml_and_no_mapping(self, tmp_path, text, said):
        path = tmp_path / "catalogue.yaml"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ManifestError, match=said):
            settings_catalogue.load(path)
