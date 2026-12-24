"""ADR-017 increment 4: the advanced step, the review, one store, and the
questionnaire at the levels.

D3.3: after the core sections, "Configure advanced settings?", default no;
yes asks the advanced sections, then a review of where each answer goes,
where any one answer can be moved to another level, re-routed by D4. D3 and
ADR-020 D4: the store step names the one placement, the home's store, and
the record locations follow the home. D11: the levels' `questionnaire` block
reorders, moves, drops and adds, and everything it may not do is refused at
load, a question over `docs.format` with it (ADR-018 D11). `--level store`
and `--level store-repo` write the store's own level and this repository's
block. DEC_ADR_017_I4 records what the build settled.

The interactive path is driven through the prompter seams, so no test fakes
a terminal. INVARIANT_HOME is the suite's temporary home (conftest).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from test_questionnaire_interactive import ORIGIN, Keyed, make_repo, run, write_user

from invariant.cli import main as cli_main
from invariant.cli.commands import configure
from invariant.core import questionnaire, stores
from invariant.core.errors import ManifestError
from invariant.core.home import user_config_path
from invariant.core.manifest import MANIFEST_RELPATH, Manifest

USER_LABEL = "user:~/.invariant/config.yaml"


@pytest.fixture(autouse=True)
def _nobodys_word_is_asked(monkeypatch):
    """What is locked is asked for in ``tests/test_configure_locks.py``; here a
    run writes its answers as it is told to."""
    monkeypatch.setattr("invariant.cli.main._configure_locks", lambda: None)


def manifest_with(tmp_path: Path, raw: dict | None = None, user: dict | None = None):
    return Manifest.from_raw(
        {"project": {"ecosystems": ["python"]}, **(raw or {})},
        root=tmp_path,
        path=tmp_path / "m.yaml",
        env={},
        below=[(USER_LABEL, user)] if user else [],
    )


def as_json(capsys, *argv: str) -> tuple[int, dict]:
    code, out = run(capsys, *argv, "--json")
    return code, json.loads(out)


def manifest_raw(root: Path) -> dict:
    return yaml.safe_load((root / MANIFEST_RELPATH).read_text(encoding="utf-8"))


def user_defaults() -> dict:
    return (yaml.safe_load(user_config_path().read_text()) or {}).get("defaults") or {}


@pytest.fixture
def toy(tmp_path, monkeypatch):
    root = make_repo(tmp_path / "toy")
    monkeypatch.chdir(root)
    return root


@pytest.fixture
def project(toy, capsys):
    """The toy repository initialised in-repo, non-interactively."""
    code, out = run(capsys, "init", "--home", "repo", "--name", "toy")
    assert code == 0, out
    return toy


@pytest.fixture
def store_project(tmp_path, monkeypatch, capsys):
    root = make_repo(tmp_path / "widgets", origin=ORIGIN)
    monkeypatch.chdir(root)
    code, out = run(capsys, "init", "--yes", "--name", "widgets")
    assert code == 0, out
    return root


@pytest.fixture
def terminal(monkeypatch):
    """Answer `configure`'s prompter seam from a keyed script."""

    def install(**answers: list[str]) -> Keyed:
        keyed = Keyed(**answers)
        monkeypatch.setattr(cli_main, "_configure_prompter", lambda args: keyed)
        return keyed

    return install


@pytest.fixture
def interactive(monkeypatch):
    """Answer init's questionnaire and docs seams from one keyed script."""

    def install(**answers: list[str]) -> Keyed:
        keyed = Keyed(**answers)
        monkeypatch.setattr(cli_main, "_init_prompter", lambda args: keyed)
        monkeypatch.setattr(cli_main, "_questionnaire_prompter", lambda args: keyed)
        monkeypatch.setattr("invariant.domains.docs.sync_venv", lambda srcdir: None)
        return keyed

    return install


# -- D11: the catalogue as the levels change it -----------------------------------


class TestCatalogueAtTheLevels:
    def test_the_shipped_catalogue_when_no_level_sets_one(self, tmp_path):
        shipped = questionnaire.load_catalogue()
        assert questionnaire.catalogue(manifest_with(tmp_path)) == shipped

    def test_a_user_level_core_without_coverage_drops_it(self, tmp_path):
        core = ["home", "ecosystems", "profile", "lane", "docs"]
        manifest = manifest_with(tmp_path, user={"questionnaire": {"core": core}})
        found = questionnaire.catalogue(manifest)
        assert found.core == tuple(core)
        # Dropped from both lists, it still answers to `configure coverage`.
        assert "coverage" in found.sections
        assert manifest.source_of("questionnaire.core") == USER_LABEL

    def test_a_list_is_replaced_whole_by_the_level_above(self, tmp_path):
        manifest = manifest_with(
            tmp_path,
            raw={"questionnaire": {"advanced": ["session"]}},
            user={"questionnaire": {"advanced": ["agents", "privacy"]}},
        )
        assert questionnaire.catalogue(manifest).advanced == ("session",)

    def test_a_new_section_and_question(self, tmp_path):
        manifest = manifest_with(
            tmp_path,
            raw={
                "questionnaire": {
                    "advanced": ["agents", "memory"],
                    "sections": {"memory": {"title": "Memory", "questions": ["memory.managed"]}},
                    "questions": {
                        "memory.managed": {"kind": "bool", "prompt": "Is the memory managed?"}
                    },
                }
            },
        )
        found = questionnaire.catalogue(manifest)
        [entry] = found.sections["memory"].questions
        assert (entry.id, entry.key, entry.kind) == ("memory.managed", "memory.managed", "bool")
        assert found.advanced == ("agents", "memory")

    def test_a_shipped_questions_prompt_and_choices(self, tmp_path):
        manifest = manifest_with(
            tmp_path,
            raw={
                "questionnaire": {
                    "questions": {
                        "enforcement.profile": {
                            "prompt": "How strict?",
                            "choices": ["standard", "strict"],
                        }
                    }
                }
            },
        )
        [entry] = questionnaire.catalogue(manifest).sections["profile"].questions
        assert entry.prompt == "How strict?"
        assert entry.choices == ("standard", "strict")
        assert entry.choices_from is None

    def test_a_step_may_be_moved(self, tmp_path):
        manifest = manifest_with(
            tmp_path,
            raw={
                "questionnaire": {
                    "sections": {
                        "records": {"questions": ["records.memory"]},
                        "placing": {"title": "The store", "questions": ["store"]},
                    },
                    "advanced": ["records", "placing"],
                }
            },
        )
        found = questionnaire.catalogue(manifest)
        assert [e.id for e in found.sections["placing"].questions] == ["store"]
        assert found.sections["records"].title == "Records and store"

    @pytest.mark.parametrize(
        "block, reason",
        [
            ({"core": ["nope"]}, "questionnaire.core names 'nope', which is not a section"),
            ({"core": ["lane"], "advanced": ["lane"]}, "'lane' is listed in both core and advanced"),
            ({"core": ["lane", "lane"]}, "questionnaire.core lists 'lane' twice"),
            ({"core": "lane"}, "questionnaire.core must be a list of section ids"),
            (
                {"questions": {"no.such": {"kind": "text", "prompt": "?"}}},
                "'no.such' is not a manifest key",
            ),
            (
                {"questions": {"memory.managed": {"kind": "slider", "prompt": "?"}}},
                "kind 'slider' is not one of",
            ),
            (
                {"questions": {"mine": {"kind": "step", "prompt": "?"}}},
                "a level may move a step, never define one",
            ),
            (
                {"questions": {"docs": {"prompt": "Where?"}}},
                "docs is a step: a level may move a step, never redefine it",
            ),
            (
                {"questions": {"session.plan_stale_days": {"kind": "count", "prompt": "?", "choices": [1]}}},
                "a count question takes no choices",
            ),
            (
                {"questions": {"methodology.gates.coverage_min": {"choices": [80, 90]}}},
                "a percent question takes no choices",
            ),
            (
                {"questions": {"enforcement.profile": {"kind": "text"}}},
                "a shipped question keeps its kind",
            ),
            (
                {"questions": {"session.push": {"kind": "bool", "prompt": "?", "placeholders": []}}},
                "'placeholders', which is not one of",
            ),
            ({"sections": {"lane": {"questions": ["no.such"]}}}, "names the question 'no.such'"),
            ({"sections": {"fresh": {"questions": ["session.push"]}}}, "section 'fresh' needs a title"),
            ({"sections": {"lane": {"questions": []}}}, "needs a list of questions"),
            ({"sections": {"lane": {"questions": ["session.push", "session.push"]}}}, "twice"),
            ({"sections": {"lane": "x"}}, "must be a mapping"),
            ({"questions": {"session.push": "x"}}, "must be a mapping"),
            ({"onboarding": {}}, "'onboarding', which is not one of core, advanced"),
        ],
    )
    def test_refused_at_load(self, tmp_path, block, reason):
        with pytest.raises(ManifestError, match=_escaped(reason)):
            manifest_with(tmp_path, raw={"questionnaire": block})

    def test_a_refusal_names_the_level_that_set_it(self, tmp_path):
        with pytest.raises(ManifestError, match=_escaped(f"({USER_LABEL})")):
            manifest_with(tmp_path, user={"questionnaire": {"core": ["nope"]}})

    def test_a_step_redefined_at_a_level_is_refused_when_the_project_loads(self, project):
        path = project / MANIFEST_RELPATH
        path.write_text(
            path.read_text() + "\nquestionnaire:\n  questions:\n    commands: {prompt: Mine}\n"
        )
        with pytest.raises(ManifestError, match="commands is a step"):
            Manifest.locate(project)

    def test_a_question_over_docs_format_is_refused(self, tmp_path):
        block = {
            "questions": {
                "docs.format": {"kind": "choice", "prompt": "Which?", "choices": ["sphinx"]}
            }
        }
        with pytest.raises(ManifestError, match=r"docs\.format is not asked.*ADR-018"):
            manifest_with(tmp_path, raw={"questionnaire": block})

    def test_the_pointer_refuses_it(self, tmp_path):
        (tmp_path / stores.POINTER).write_text("version: 1\nquestionnaire: {core: []}\n")
        with pytest.raises(ManifestError, match="A pointer holds only"):
            stores.read_pointer(tmp_path)


def _escaped(text: str) -> str:
    import re

    return re.escape(text)


# -- the record locations follow the home (ADR-020 D4) -------------------------------


class TestRecordLocations:
    def test_an_in_repo_project_is_offered_no_store(self, tmp_path):
        manifest = manifest_with(tmp_path)
        assert questionnaire.offered_locations(manifest, "memory") == ("repo",)
        assert questionnaire.offered_locations(manifest, "hooks") == ("repo", "local")

    def test_a_store_project_is_offered_the_store(self, store_project):
        manifest = Manifest.locate(store_project)
        assert questionnaire.offered_locations(manifest, "memory") == ("repo", "store")

    def test_the_questions_carry_them(self, tmp_path):
        catalogue = questionnaire.load_catalogue()
        found = {
            q.key: q
            for q in questionnaire.resolve(catalogue, manifest_with(tmp_path), "repo", ["records"])
        }
        assert found["records.docs"].choices == ("repo",)


# -- D3.3: the advanced step and the review ----------------------------------------


class TestAdvancedStep:
    def test_no_asks_no_advanced_section(self, project, capsys, terminal):
        keyed = terminal()
        code, out = run(capsys, "configure")
        assert code == 0, out
        assert configure.ADVANCED_QUESTION in keyed.asked
        assert not any("publishing to a remote" in q for q in keyed.asked)

    def test_yes_asks_them_then_the_review_and_a_move(self, project, capsys, terminal):
        keyed = terminal(
            **{
                "Which level do": ["repo"],
                "lane": ["bugfix"],
                "advanced": ["yes"],
                "publishing to a remote": ["yes"],
                "Move an answer": ["yes", "no"],
                "Which answer": ["methodology.pipeline"],
                "Which level for": ["user"],
            }
        )
        code, out = run(capsys, "configure")
        assert code == 0, out
        review = "\n".join(keyed.said)
        assert "methodology.pipeline: bugfix at repo" in review
        assert "session.push: true at repo" in review
        assert "methodology.pipeline: bugfix at user" in review
        assert manifest_raw(project)["session"] == {"push": True}
        assert "methodology" not in manifest_raw(project)
        assert user_defaults() == {"methodology": {"pipeline": "bugfix"}}

    def test_a_single_choice_record_is_said_not_asked(self, project, capsys, terminal):
        keyed = terminal(advanced=["yes"])
        assert run(capsys, "configure")[0] == 0
        assert not any("Where the memory lives" in q for q in keyed.asked)
        assert any("records.memory: repo (the only choice here)" in s for s in keyed.said)
        # Hooks have two locations in-repo, so they are asked.
        assert any("Where the host hooks are wired" in q for q in keyed.asked)

    def test_a_move_to_a_level_that_may_not_hold_it_is_re_routed(
        self, project, capsys, terminal
    ):
        keyed = terminal(
            **{
                "Which level do": ["repo"],
                "advanced": ["yes"],
                "Where the host hooks": ["local"],
                "Move an answer": ["yes", "no"],
                "Which answer": ["records.hooks"],
                "Which level for": ["user"],
            }
        )
        code, out = run(capsys, "configure")
        assert code == 0, out
        assert "records.hooks goes to repo: the user level may not hold records" in keyed.said
        assert manifest_raw(project)["records"] == {"hooks": "local"}

    def test_naming_an_advanced_section_asks_it_and_the_review(
        self, project, capsys, terminal
    ):
        keyed = terminal(**{"publishing to a remote": ["yes"]})
        code, out = run(capsys, "configure", "session")
        assert code == 0, out
        assert configure.ADVANCED_QUESTION not in keyed.asked
        assert configure.MOVE_QUESTION in keyed.asked

    def test_a_review_with_nothing_to_write_asks_no_move(self, project, capsys, terminal):
        keyed = terminal()
        assert run(capsys, "configure", "session")[0] == 0
        assert configure.MOVE_QUESTION not in keyed.asked
        assert any("nothing to write" in s for s in keyed.said)

    def test_scripted_runs_ask_no_advanced_question(self, project, capsys):
        code, payload = as_json(capsys, "configure", "--set", "session.push=true")
        assert code == 0, payload
        assert manifest_raw(project)["session"] == {"push": True}

    def test_a_scripted_bool_is_checked_as_one(self, project, capsys):
        code, out = run(capsys, "configure", "--set", "session.push=maybe")
        assert code == 2
        assert "'maybe' is not yes or no" in out

    def test_an_interactive_init_asks_it_after_the_core(self, toy, capsys, interactive):
        keyed = interactive(
            **{"advanced": ["yes"], "publishing to a remote": ["yes"], "Move an answer": ["no"]}
        )
        code, out = run(capsys, "init", "--home", "repo", "--name", "toy")
        assert code == 0, out
        asked = keyed.asked
        assert asked.index(configure.ADVANCED_QUESTION) > max(
            i for i, q in enumerate(asked) if "coverage floor" in q
        )
        assert manifest_raw(toy)["session"] == {"push": True}
        # init's own are not listed in the review.
        assert not any(s.startswith("  project.") for s in keyed.said)


class TestPlaced:
    def test_rows_for_writes_and_removals(self, tmp_path):
        base = manifest_with(tmp_path, raw={"methodology": {"pipeline": "bugfix"}})
        rows, _plan = questionnaire.placed(
            base,
            [
                questionnaire.Answer("methodology.pipeline", "tdd", "repo", "bugfix"),
                questionnaire.Answer("session.push", True, "repo", False),
                questionnaire.Answer("enforcement.profile", "standard", "repo", "standard"),
            ],
        )
        assert [(r.key, r.value, r.level, r.removed) for r in rows] == [
            ("methodology.pipeline", "tdd", "repo", True),
            ("session.push", True, "repo", False),
        ]


class TestMove:
    def test_a_move_the_candidate_refuses_keeps_the_answer(self, tmp_path):
        base = manifest_with(tmp_path)
        asked = configure.Asked(level="repo", draft=questionnaire.Draft(base, USER_LABEL))
        asked.keep(questionnaire.Answer("methodology.gates.coverage_min", 101, "repo", 85))
        with pytest.raises(questionnaire.Refused, match="got 101"):
            asked.move("methodology.gates.coverage_min", "user")
        assert asked.answers[-1].level == "repo"

    def test_an_answer_never_given_cannot_move(self, tmp_path):
        asked = configure.Asked(
            level="repo", draft=questionnaire.Draft(manifest_with(tmp_path), USER_LABEL)
        )
        with pytest.raises(questionnaire.Refused, match="no answer"):
            asked.move("session.push", "user")


# -- D11 end to end: the levels change what is asked -------------------------------


class TestAskedAtTheLevels:
    def test_a_user_level_core_without_coverage_is_not_asked(self, project, capsys, terminal):
        write_user(
            "defaults:\n  questionnaire:\n"
            "    core: [home, ecosystems, profile, lane, docs]\n"
        )
        keyed = terminal()
        assert run(capsys, "configure")[0] == 0
        assert not any("coverage floor" in q for q in keyed.asked)
        terminal(coverage_floor=["80"])
        assert run(capsys, "configure", "coverage")[0] == 0
        assert manifest_raw(project)["methodology"]["gates"]["coverage_min"] == 80
        code, document = as_json(capsys, "configure", "--questions")
        assert code == 0
        assert "coverage" not in [s["id"] for s in document["sections"]]

    def test_the_report_lists_the_core_as_the_levels_set_it(self, toy, capsys):
        write_user(
            "defaults:\n  questionnaire:\n"
            "    core: [home, ecosystems, profile, lane, docs]\n"
        )
        code, out = run(capsys, "init", "--home", "repo", "--name", "toy")
        assert code == 0, out
        assert "methodology.gates.coverage_min" not in out
        assert "methodology.pipeline" in out

    def test_a_store_level_question_over_session_push_is_asked_and_validated(
        self, store_project, capsys, terminal
    ):
        link = Manifest.locate(store_project).store
        stores.write_store_settings(
            link.root,
            link.key,
            top={
                "questionnaire": {
                    "core": ["home", "ecosystems", "profile", "lane", "coverage", "docs", "publishing"],
                    "sections": {"publishing": {"title": "Publishing", "questions": ["session.push"]}},
                    "questions": {"session.push": {"prompt": "Does a session push at landing?"}},
                }
            },
        )
        keyed = terminal(**{"push at landing": ["yes"]})
        code, out = run(capsys, "configure")
        assert code == 0, out
        assert any("Does a session push at landing?" in q for q in keyed.asked)
        manifest = Manifest.locate(store_project)
        assert manifest.get("session.push") is True
        assert manifest.source_of("session.push") == manifest.store.repo_label
        code, out = run(capsys, "configure", "--set", "session.push=maybe")
        assert code == 2
        assert "'maybe' is not yes or no" in out

    def test_a_question_listed_twice_is_asked_once(self, project, capsys, terminal):
        path = project / MANIFEST_RELPATH
        path.write_text(
            path.read_text()
            + "\nquestionnaire:\n  sections:\n    lane: {questions: [methodology.pipeline, "
            "session.push]}\n"
        )
        keyed = terminal(advanced=["yes"])
        assert run(capsys, "configure")[0] == 0
        assert sum("publishing to a remote" in q for q in keyed.asked) == 1


# -- D3, ADR-020 D4: the store step, one placement ---------------------------------


class TestOneStore:
    def test_records_and_docs_in_one_store(self, tmp_path, monkeypatch, capsys):
        root = make_repo(tmp_path / "widgets", origin=ORIGIN)
        monkeypatch.chdir(root)
        place = tmp_path / "the-store"
        code, out = run(
            capsys,
            "init", "--name", "widgets", "--store", str(place),
            "--set", f"store:location={place}",
            "--set", "records.memory=repo",
            "--set", "records.reports=store",
        )
        assert code == 0, out
        manifest = Manifest.locate(root)
        assert manifest.store.root == place.resolve()
        assert manifest.get("records.memory") == "repo"
        assert manifest.get("records.reports") == "store"
        assert manifest.get("records.docs") == "store"
        assert (place / "invariant-docs").is_dir()
        # One store: none was made at the default place.
        default_stores = Path(user_config_path()).parent / "stores"
        assert not default_stores.exists() or not any(default_stores.iterdir())

    def test_store_location_alone_places_the_homes_store(self, tmp_path, monkeypatch, capsys):
        root = make_repo(tmp_path / "widgets", origin=ORIGIN)
        monkeypatch.chdir(root)
        place = tmp_path / "elsewhere"
        code, out = run(capsys, "init", "--name", "widgets", "--set", f"store:location={place}")
        assert code == 0, out
        assert Manifest.locate(root).store.root == place.resolve()

    def test_two_stores_are_refused_with_nothing_written(self, tmp_path, monkeypatch, capsys):
        root = make_repo(tmp_path / "widgets", origin=ORIGIN)
        monkeypatch.chdir(root)
        one, two = tmp_path / "one", tmp_path / "two"
        code, out = run(
            capsys, "init", "--name", "widgets", "--store", str(one),
            "--set", f"store:location={two}",
        )
        assert code == 2
        assert "one store per project" in out
        assert not one.exists() and not two.exists()

    def test_a_store_location_with_the_repo_home_is_refused(self, toy, capsys):
        code, out = run(
            capsys, "init", "--home", "repo", "--name", "toy",
            "--set", f"store:location={toy.parent / 's'}",
        )
        assert code == 2
        assert "--home repo" in out
        assert not (toy / MANIFEST_RELPATH).exists()

    def test_the_answers_file_answers_it_too(self, tmp_path, monkeypatch, capsys):
        root = make_repo(tmp_path / "widgets", origin=ORIGIN)
        monkeypatch.chdir(root)
        place = tmp_path / "filed"
        answers = tmp_path / "answers.yaml"
        answers.write_text(yaml.safe_dump({"answers": {"store:location": str(place)}}))
        code, out = run(capsys, "init", "--name", "widgets", "--answers", str(answers))
        assert code == 0, out
        assert Manifest.locate(root).store.root == place.resolve()

    def test_init_leaves_the_docs_projects_records_to_the_docs_step(
        self, tmp_path, monkeypatch, capsys
    ):
        root = make_repo(tmp_path / "widgets", origin=ORIGIN)
        monkeypatch.chdir(root)
        code, out = run(capsys, "init", "--name", "widgets", "--set", "records.docs=repo")
        assert code == 2
        assert "invariant configure records" in out
        assert Manifest.locate(root, required=False).located is False

    def test_configure_names_the_projects_own_store(self, store_project, capsys):
        own = Manifest.locate(store_project).store.root
        code, out = run(capsys, "configure", "records", "--set", f"store:location={own}")
        assert code == 0, out
        code, out = run(
            capsys, "configure", "--set", f"store:location={store_project.parent / 'other'}"
        )
        assert code == 2
        assert "invariant store migrate" in out

    def test_configure_in_repo_has_no_store(self, project, capsys):
        code, out = run(capsys, "configure", "--set", f"store:location={project.parent / 's'}")
        assert code == 2
        assert "has no store" in out

    def test_the_store_step_names_the_placement(self, store_project, capsys, terminal):
        keyed = terminal()
        assert run(capsys, "configure", "records")[0] == 0
        own = Manifest.locate(store_project).store.root
        assert any(str(own) in s and "one store per project" in s for s in keyed.said)

    def test_an_interactive_store_home_init_says_the_docs_records(
        self, tmp_path, monkeypatch, capsys, interactive
    ):
        root = make_repo(tmp_path / "widgets", origin=ORIGIN)
        monkeypatch.chdir(root)
        keyed = interactive(
            **{"advanced": ["yes"], "Where the memory lives": ["repo"], "Move an answer": ["no"]}
        )
        code, out = run(capsys, "init", "--name", "widgets", "--store", str(tmp_path / "s"))
        assert code == 0, out
        assert not any("Where the architecture docs live" in q for q in keyed.asked)
        assert any(s.startswith("records.docs: follows the docs project") for s in keyed.said)
        manifest = Manifest.locate(root)
        assert manifest.get("records.memory") == "repo"
        assert manifest.get("records.docs") == "store"


# -- --level store and store-repo ----------------------------------------------------


class TestStoreLevels:
    def test_configure_store_repo_writes_this_repositorys_block(self, store_project, capsys):
        code, payload = as_json(
            capsys, "configure", "--level", "store-repo", "--set", "session.push=true"
        )
        assert code == 0, payload
        link = Manifest.locate(store_project).store
        top, repos = stores.read_store_manifest(link.root)
        assert repos[link.key]["session"] == {"push": True}
        assert "session" not in top

    def test_configure_store_writes_the_stores_own_level(self, store_project, capsys):
        code, payload = as_json(capsys, "configure", "--level", "store", "--set", "session.push=true")
        assert code == 0, payload
        link = Manifest.locate(store_project).store
        top, repos = stores.read_store_manifest(link.root)
        assert top["session"] == {"push": True}
        assert "session" not in repos[link.key]

    @pytest.mark.parametrize("level, own", [("store", True), ("store-repo", False)])
    def test_init_under_the_store_home(self, tmp_path, monkeypatch, capsys, level, own):
        root = make_repo(tmp_path / "widgets", origin=ORIGIN)
        monkeypatch.chdir(root)
        code, out = run(
            capsys, "init", "--name", "widgets", "--level", level,
            "--set", "methodology.pipeline=bugfix",
        )
        assert code == 0, out
        manifest = Manifest.locate(root)
        label = manifest.store.label if own else manifest.store.repo_label
        assert manifest.source_of("methodology.pipeline") == label
