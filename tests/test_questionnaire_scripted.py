"""ADR-017 increment 3: `invariant configure` and the scripted flags.

D7: `configure [section...]` asks init's questionnaire again on an initialised
project, each default the value the project resolves to now with its
provenance, and writes only the changed answers at their levels, through the
writers' comment rule (init's own comment counts as none, ruling 9). D8:
`--set`, `--answers`, `--yes`, `--level` and `--questions`, on `init` and on
`configure`; every scripted answer is checked as a typed one and a refused one
exits 2 with nothing written. DEC_ADR_017_I3 records what the build settled.

The interactive path is driven through the prompter seams, so no test fakes a
terminal. INVARIANT_HOME is the suite's temporary home (conftest).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from test_questionnaire_interactive import (
    INIT_COMMENT,
    ORIGIN,
    Keyed,
    git,
    make_repo,
    run,
    write_user,
)

from invariant.cli import main as cli_main
from invariant.cli.commands import configure
from invariant.core import questionnaire, stores
from invariant.core.manifest import MANIFEST_RELPATH, Manifest


@pytest.fixture(autouse=True)
def _nobodys_word_is_asked(monkeypatch):
    """What is locked is asked for in ``tests/test_configure_locks.py``; here a
    run writes its answers as it is told to."""
    monkeypatch.setattr("invariant.cli.main._configure_locks", lambda: None)


@pytest.fixture
def toy(tmp_path, monkeypatch):
    """A python repository with no manifest."""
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
def terminal(monkeypatch):
    """Answer `configure`'s prompter seam from a keyed script."""

    def install(**answers: list[str]) -> Keyed:
        keyed = Keyed(**answers)
        monkeypatch.setattr(cli_main, "_configure_prompter", lambda args: keyed)
        return keyed

    return install


def manifest_text(root: Path) -> str:
    return (root / MANIFEST_RELPATH).read_text(encoding="utf-8")


def manifest_raw(root: Path) -> dict:
    return yaml.safe_load(manifest_text(root))


def as_json(capsys, *argv: str) -> tuple[int, dict]:
    code, out = run(capsys, *argv, "--json")
    return code, json.loads(out)


# -- core: scripted input -------------------------------------------------------


def resolved(tmp_path: Path) -> list[questionnaire.Question]:
    manifest = Manifest.from_raw(
        {"project": {"ecosystems": ["python"]}},
        root=tmp_path,
        path=tmp_path / "m.yaml",
        env={},
    )
    catalogue = questionnaire.load_catalogue()
    return questionnaire.resolve(catalogue, manifest, None, list(catalogue.sections))


class TestParseSet:
    def test_split_at_the_first_equals(self):
        assert questionnaire.parse_set("commands:test=pytest -k a=b") == (
            "commands:test",
            "pytest -k a=b",
        )

    @pytest.mark.parametrize("text", ["no-equals", "=value"])
    def test_refused_without_an_id(self, text):
        with pytest.raises(questionnaire.Refused, match="<id>=<value>"):
            questionnaire.parse_set(text)


class TestReadAnswers:
    def write(self, tmp_path: Path, text: str) -> Path:
        path = tmp_path / "answers.yaml"
        path.write_text(text, encoding="utf-8")
        return path

    def test_level_and_answers(self, tmp_path):
        path = self.write(tmp_path, "level: user\nanswers:\n  methodology.pipeline: bugfix\n")
        assert questionnaire.read_answers(path) == ("user", {"methodology.pipeline": "bugfix"})

    def test_an_empty_file_is_no_answers(self, tmp_path):
        assert questionnaire.read_answers(self.write(tmp_path, "")) == (None, {})

    @pytest.mark.parametrize(
        "text, reason",
        [
            ("[1, 2]\n", "must contain a mapping"),
            ("levle: user\n", "'levle', which is not one of level, answers"),
            ("level: moon\n", "level 'moon' is not one of"),
            ("answers: [a]\n", "answers must be a mapping"),
            ("answers: {a: [\n", "is not valid YAML"),
        ],
    )
    def test_refusals(self, tmp_path, text, reason):
        with pytest.raises(questionnaire.Refused, match=reason.replace("[", r"\[")):
            questionnaire.read_answers(self.write(tmp_path, text))

    def test_an_unreadable_file(self, tmp_path):
        with pytest.raises(questionnaire.Refused, match="cannot be read"):
            questionnaire.read_answers(tmp_path / "absent.yaml")


class TestScripted:
    def test_set_reads_yaml_and_wins_over_the_file(self, tmp_path):
        found = questionnaire.scripted(
            resolved(tmp_path),
            ["methodology.gates.coverage_min=85", "privacy.scope=[docs, memory]"],
            {"methodology.gates.coverage_min": 70},
        )
        assert found["methodology.gates.coverage_min"] == questionnaire.Scripted(
            85, "--set methodology.gates.coverage_min"
        )
        assert found["privacy.scope"].value == ["docs", "memory"]

    def test_a_command_is_the_text_given(self, tmp_path):
        found = questionnaire.scripted(resolved(tmp_path), ["commands:test_one={selector}"])
        assert found["commands.test_one"].value == "{selector}"

    def test_an_empty_path_is_none(self, tmp_path):
        found = questionnaire.scripted(resolved(tmp_path), ["guidelines.ruleset="])
        assert found["guidelines.ruleset"].value is None

    def test_an_empty_value_is_none(self, tmp_path):
        found = questionnaire.scripted(resolved(tmp_path), ["session.plan_stale_days="])
        assert found["session.plan_stale_days"].value is None

    def test_text_yaml_cannot_read_is_kept(self, tmp_path):
        found = questionnaire.scripted(resolved(tmp_path), ["agents.tiers={a: ["])
        assert found["agents.tiers"].value == "{a: ["

    def test_a_per_answer_level(self, tmp_path):
        found = questionnaire.scripted(
            resolved(tmp_path), (), {"enforcement.profile": {"value": "strict", "level": "user"}}
        )
        assert found["enforcement.profile"] == questionnaire.Scripted(
            "strict", "--answers enforcement.profile", "user"
        )

    def test_a_per_answer_level_outside_the_levels(self, tmp_path):
        with pytest.raises(questionnaire.Refused, match="level 'moon'"):
            questionnaire.scripted(
                resolved(tmp_path), (), {"enforcement.profile": {"value": "x", "level": "moon"}}
            )

    def test_an_unknown_id_names_the_nearest(self, tmp_path):
        with pytest.raises(questionnaire.Refused) as caught:
            questionnaire.scripted(resolved(tmp_path), ["methodology.pipline=tdd"])
        assert str(caught.value) == (
            "--set methodology.pipline=tdd: the questionnaire has no question "
            "'methodology.pipline'; the nearest is methodology.pipeline"
        )

    def test_a_key_is_not_a_commands_id(self, tmp_path):
        with pytest.raises(questionnaire.Refused, match="nearest is commands:test"):
            questionnaire.scripted(resolved(tmp_path), ["commands.test=pytest"])

    def test_a_step_question_is_not_scripted(self, tmp_path):
        with pytest.raises(questionnaire.Refused, match="init --home"):
            questionnaire.scripted(resolved(tmp_path), (), {"home:location": "x"})

    def test_the_store_step_is_scripted_by_its_id(self, tmp_path):
        # ADR-017 increment 4: the store step's answer is read by the step.
        found = questionnaire.scripted(
            resolved(tmp_path), ["store:location=/s"], {"store:location": "/t"}
        )
        assert found["store:location"] == questionnaire.Scripted("/s", "--set store:location")

    def test_reuse_is_the_current_docs_location(self, tmp_path):
        location = next(q for q in resolved(tmp_path) if q.id == "docs:location")
        assert questionnaire.reused(location, "reuse") == location.default
        assert questionnaire.reused(location, "elsewhere") == "elsewhere"


# -- core: the writers ------------------------------------------------------------


class TestStoreOwnLevelRemoval:
    def store(self, tmp_path: Path, text: str) -> Path:
        root = tmp_path / "store"
        root.mkdir()
        (root / "invariant.yaml").write_text(text, encoding="utf-8")
        return root

    def test_remove_top_takes_the_key_out_of_the_stores_own_level(self, tmp_path):
        root = self.store(
            tmp_path,
            "version: 1\nmethodology: {pipeline: bugfix}\nstore: {repos: {k: {}}}\n",
        )
        result = stores.write_store_settings(root, "k", remove_top=["methodology.pipeline"])
        assert result.written
        raw = yaml.safe_load((root / "invariant.yaml").read_text())
        assert "methodology" not in raw
        assert raw["store"] == {"repos": {"k": {}}}

    def test_a_commented_store_names_the_removal(self, tmp_path):
        root = self.store(
            tmp_path,
            "# mine\nversion: 1\nmethodology: {pipeline: bugfix}\nstore: {repos: {k: {}}}\n",
        )
        result = stores.write_store_settings(root, "k", remove_top=["methodology.pipeline"])
        assert not result.written
        assert "remove methodology.pipeline by hand" in result.reason


# -- D7: invariant configure --------------------------------------------------------


class TestConfigureLane:
    def test_shows_the_current_lane_with_its_provenance_and_writes_a_changed_one(
        self, project, capsys, terminal
    ):
        keyed = terminal(lane=["bugfix"])
        code, out = run(capsys, "configure", "lane")
        assert code == 0, out
        assert any(
            "Which lane" in q and "(now tdd, from default)" in q for q in keyed.asked
        ), keyed.asked
        text = manifest_text(project)
        assert manifest_raw(project)["methodology"] == {"pipeline": "bugfix"}
        # Only init's comment was there: rewritten, the comment put back.
        assert text.endswith(INIT_COMMENT)
        assert text.count("# Everything else") == 1
        assert "write methodology.pipeline: bugfix to" in out
        assert "nothing was committed" in out

    def test_accepting_the_shown_lane_writes_nothing(self, project, capsys, terminal):
        before = manifest_text(project)
        terminal()
        code, out = run(capsys, "configure", "lane")
        assert code == 0, out
        assert manifest_text(project) == before
        assert "nothing to write" in out

    def test_an_operators_comment_holds_the_file_and_prints_the_yaml(
        self, project, capsys, terminal
    ):
        path = project / MANIFEST_RELPATH
        path.write_text(
            path.read_text() + "# mine\nmethodology:\n  gates:\n    coverage_min: 80\n"
        )
        before = path.read_text()
        terminal(lane=["bugfix"])
        code, payload = as_json(capsys, "configure", "lane")
        assert code == 0
        assert path.read_text() == before
        assert payload["actions"] == []
        [held] = payload["settings_by_hand"]
        assert held["path"] == str(path)
        assert "already sets methodology" in held["reason"]
        assert yaml.safe_load(held["yaml"]) == {"methodology": {"pipeline": "bugfix"}}

    def test_the_held_file_is_printed_as_text_too(self, project, capsys, terminal):
        path = project / MANIFEST_RELPATH
        path.write_text(path.read_text() + "# mine\nmethodology:\n  pipeline: tdd\n")
        terminal(lane=["bugfix"])
        code, out = run(capsys, "configure", "lane")
        assert code == 0
        assert "was not written" in out
        assert "Add these by hand:" in out

    def test_the_inherited_value_at_a_level_that_sets_it_removes_the_key_saying_so(
        self, project, capsys
    ):
        assert run(capsys, "configure", "--set", "methodology.pipeline=bugfix")[0] == 0
        code, payload = as_json(capsys, "configure", "--set", "methodology.pipeline=tdd")
        assert code == 0
        assert "methodology" not in manifest_raw(project)
        assert payload["writes"] == [
            {"level": "repo", "sets": {}, "removes": ["methodology.pipeline"]}
        ]
        assert payload["notes"] == [
            (
                "methodology.pipeline: tdd is what the levels below repo resolve, so it "
                "is removed from repo and flows from default again"
            )
        ]
        assert payload["actions"][0].startswith("remove methodology.pipeline from ")


class TestConfigureRefusals:
    def test_outside_a_project_names_init(self, toy, capsys):
        code, out = run(capsys, "configure")
        assert code == 2
        assert "run 'invariant init' first" in out

    def test_an_unknown_section_names_those_it_holds(self, project, capsys):
        code, out = run(capsys, "configure", "lanes")
        assert code == 2
        assert "no section 'lanes'; it holds home, ecosystems" in out

    def test_a_level_the_project_does_not_have(self, project, capsys):
        code, out = run(capsys, "configure", "--level", "store", "--yes")
        assert code == 2
        assert "the level 'store' is not one this project has; it has user, repo" in out

    def test_a_refused_set_exits_2_and_writes_nothing(self, project, capsys):
        before = manifest_text(project)
        code, out = run(
            capsys,
            "configure",
            "--set",
            "methodology.pipeline=bugfix",
            "--set",
            "methodology.gates.coverage_min=101",
        )
        assert code == 2
        assert (
            "--set methodology.gates.coverage_min 101: methodology.gates.coverage_min "
            "must be a number from 0 to 100, got 101"
        ) in out
        assert manifest_text(project) == before

    def test_a_per_answer_level_the_project_does_not_have(self, project, capsys, tmp_path):
        answers = tmp_path / "a.yaml"
        answers.write_text(
            "answers:\n  methodology.pipeline: {value: bugfix, level: store}\n"
        )
        code, out = run(capsys, "configure", "--answers", str(answers))
        assert code == 2
        assert "the level 'store' is not one this project has" in out

    def test_a_malformed_answers_file(self, project, capsys, tmp_path):
        answers = tmp_path / "a.yaml"
        answers.write_text("[1]\n")
        code, out = run(capsys, "configure", "--answers", str(answers))
        assert code == 2
        assert "must contain a mapping" in out


class TestConfigureScripted:
    def test_questions_json_answered_back_writes_what_typed_answers_write(
        self, tmp_path, capsys, monkeypatch, terminal
    ):
        # Typed, in one project.
        typed = make_repo(tmp_path / "typed")
        monkeypatch.chdir(typed)
        assert run(capsys, "init", "--home", "repo", "--name", "toy")[0] == 0
        terminal(profile=["strict"], lane=["bugfix"], coverage_floor=["80"])
        assert run(capsys, "configure")[0] == 0
        typed_raw = manifest_raw(typed)

        # Scripted, from the questions document, in another.
        scripted_root = make_repo(tmp_path / "scripted")
        monkeypatch.chdir(scripted_root)
        assert run(capsys, "init", "--home", "repo", "--name", "toy")[0] == 0
        code, document = as_json(capsys, "configure", "--questions")
        assert code == 0
        assert document["level"] == {
            "choices": ["user", "repo"],
            "default": "repo",
            "value": "repo",
        }
        questions = {
            q["id"]: q for section in document["sections"] for q in section["questions"]
        }
        lane = questions["methodology.pipeline"]
        assert lane["default"] == "tdd"
        assert lane["provenance"] == "default"
        assert "bugfix" in lane["choices"]
        assert questions["commands:test_one"]["placeholders"] == ["selector"]
        assert questions["commands:test_one"]["key"] == "commands.test_one"
        tiers = {s["id"]: s["tier"] for s in document["sections"]}
        assert tiers["lane"] == "core"
        assert tiers["session"] == "advanced"
        answers = tmp_path / "answers.yaml"
        answers.write_text(
            yaml.safe_dump(
                {
                    "level": document["level"]["default"],
                    "answers": {
                        "enforcement.profile": "strict",
                        "methodology.pipeline": "bugfix",
                        "methodology.gates.coverage_min": 80,
                    },
                }
            )
        )
        assert run(capsys, "configure", "--answers", str(answers))[0] == 0
        assert manifest_raw(scripted_root) == {
            **typed_raw,
            "project": {**typed_raw["project"]},
        }
        assert manifest_raw(scripted_root)["enforcement"] == {"profile": "strict"}

    def test_questions_text_writes_nothing(self, project, capsys):
        before = manifest_text(project)
        code, out = run(capsys, "configure", "lane", "--questions")
        assert code == 0
        assert out.startswith("level: repo (default repo; one of user, repo)")
        assert "methodology.pipeline  [choice]" in out
        assert "default tdd, from default" in out
        assert "levels: user, repo" in out
        assert manifest_text(project) == before

    def test_questions_text_names_the_key_current_value_and_placeholders(
        self, project, capsys
    ):
        assert run(capsys, "configure", "--set", "commands:test_one=pytest -x {selector}")[0] == 0
        code, out = run(capsys, "configure", "ecosystems", "--questions")
        assert code == 0
        assert "key commands.test_one" in out
        assert "set at repo: pytest -x {selector}" in out
        assert "needs: {selector}" in out
        assert "choices: " in out

    def test_set_wins_over_the_file_and_level_over_its_level(self, project, capsys, tmp_path):
        answers = tmp_path / "a.yaml"
        answers.write_text("level: user\nanswers:\n  methodology.pipeline: bugfix\n")
        code, payload = as_json(
            capsys,
            "configure",
            "--answers",
            str(answers),
            "--set",
            "methodology.pipeline=docs",
            "--level",
            "repo",
        )
        assert code == 0, payload
        assert payload["level"] == "repo"
        assert payload["answers"] == [
            {"id": "methodology.pipeline", "key": "methodology.pipeline",
             "value": "docs", "level": "repo"}
        ]
        assert manifest_raw(project)["methodology"] == {"pipeline": "docs"}

    def test_a_per_answer_level_goes_to_that_level(self, project, capsys, tmp_path):
        answers = tmp_path / "a.yaml"
        answers.write_text(
            "answers:\n  methodology.gates.coverage_min: {value: 80, level: user}\n"
        )
        code, payload = as_json(capsys, "configure", "--answers", str(answers))
        assert code == 0, payload
        user = yaml.safe_load(write_user_path().read_text())
        assert user["defaults"] == {"methodology": {"gates": {"coverage_min": 80}}}
        assert "methodology" not in manifest_raw(project)
        assert payload["actions"][0].startswith("write methodology.gates.coverage_min: 80 to the user")

    def test_dry_run_prints_the_writes_by_level_and_writes_nothing(self, project, capsys):
        before = manifest_text(project)
        code, out = run(
            capsys,
            "configure",
            "--set",
            "methodology.pipeline=bugfix",
            "--set",
            "methodology.gates.coverage_min=80",
            "--level",
            "user",
            "--dry-run",
        )
        assert code == 0, out
        assert (
            "would write, by level:\n  - user: methodology.pipeline: bugfix, "
            "methodology.gates.coverage_min: 80"
        ) in out
        assert manifest_text(project) == before
        assert not write_user_path().exists()

    def test_dry_run_with_nothing_changed(self, project, capsys):
        code, payload = as_json(capsys, "configure", "--yes", "--dry-run")
        assert code == 0
        assert payload["writes"] == []
        assert payload["dry_run"] is True
        code, out = run(capsys, "configure", "--yes", "--dry-run")
        assert "nothing to write" in out

    def test_an_answer_to_a_section_not_asked_is_still_applied(self, project, capsys):
        code, payload = as_json(capsys, "configure", "lane", "--set", "session.push=true")
        assert code == 0, payload
        assert manifest_raw(project)["session"] == {"push": True}

    def test_a_scripted_command_is_applied_and_the_rest_not_asked(
        self, project, capsys, terminal
    ):
        keyed = terminal()
        code, out = run(
            capsys, "configure", "ecosystems", "--set", "commands:test=pytest -x"
        )
        assert code == 0, out
        assert manifest_raw(project)["commands"] == {"test": "pytest -x"}
        assert "commands.test: pytest -x (given by --set commands:test)" in keyed.said
        table = next(s for s in keyed.said if s.startswith("commands (default"))
        assert "commands.test " not in table
        assert "commands.test_one" in table

    def test_yes_asks_nothing(self, project, capsys, terminal):
        keyed = terminal(lane=["bugfix"])
        code, _out = run(capsys, "configure", "--yes")
        assert code == 0
        assert keyed.asked == []
        assert "methodology" not in manifest_raw(project)

    def test_a_changed_guidelines_key_names_render(self, project, capsys):
        code, payload = as_json(
            capsys, "configure", "--set", "guidelines.checklist=docs/checklist.rst"
        )
        assert code == 0, payload
        assert payload["next"] == ["invariant guidelines render"]

    def test_a_changed_agents_library_names_install(self, project, capsys):
        code, out = run(capsys, "configure", "--set", "agents.library=[feature-architect]")
        assert code == 0, out
        assert "to apply it run: invariant agents install" in out

    def test_reuse_keeps_the_docs_location(self, project, capsys):
        before = manifest_text(project)
        code, payload = as_json(capsys, "configure", "--set", "docs:location=reuse")
        assert code == 0
        assert payload["writes"] == []
        assert manifest_text(project) == before

    def test_all_at_once_is_written_and_names_the_plan_command(self, project, capsys):
        code, payload = as_json(capsys, "configure", "--set", "docs:onboarding=all_at_once")
        assert code == 0, payload
        assert manifest_raw(project)["docs"]["onboarding"] == "all_at_once"
        assert payload["next"] == ["invariant docs assess --plan"]
        assert payload["answers"][0]["id"] == "docs:onboarding"


def write_user_path() -> Path:
    from invariant.core.home import user_config_path

    return user_config_path()


class TestConfigureInteractive:
    def test_asks_the_level_first(self, project, capsys, terminal):
        keyed = terminal(level=["user"], lane=["bugfix"])
        code, out = run(capsys, "configure", "lane")
        assert code == 0, out
        assert keyed.asked[0] == configure.LEVEL_QUESTION
        user = yaml.safe_load(write_user_path().read_text())
        assert user["defaults"] == {"methodology": {"pipeline": "bugfix"}}

    def test_the_home_section_names_store_migrate(self, project, capsys, terminal):
        keyed = terminal()
        assert run(capsys, "configure", "home")[0] == 0
        assert any("'invariant store migrate --to store' moves it" in s for s in keyed.said)

    def test_the_docs_section_offers_the_location_and_onboarding(
        self, project, capsys, terminal
    ):
        keyed = terminal(**{"Where should": ["path"], "paths.docs, relative": ["notes/arch"]})
        (project / "notes" / "arch").mkdir(parents=True)
        code, out = run(capsys, "configure", "docs")
        assert code == 0, out
        assert "Where should invariant's architecture docs live?" in keyed.asked
        assert manifest_raw(project)["paths"]["docs"] == "notes/arch"

    def test_the_docs_onboarding_offer_writes_its_answer(self, project, capsys, terminal):
        keyed = terminal(gaps=["incremental"])
        # The starter's docs name no area; a committed area of code is a gap.
        (project / "billing").mkdir()
        (project / "billing" / "core.py").write_text("x = 1\n")
        git(project, "add", "-A")
        git(project, "commit", "-qm", "billing")
        code, out = run(capsys, "configure", "docs")
        assert code == 0, out
        assert any("gaps" in q for q in keyed.asked), (keyed.asked, keyed.said)
        assert manifest_raw(project)["docs"]["onboarding"] == "incremental"

    def test_an_absent_docs_directory_is_asked_as_a_path(self, project, capsys, terminal):
        import shutil

        shutil.rmtree(project / "invariant-docs" / "architecture")
        keyed = terminal(**{"architecture docs live": ["invariant-docs/arch"]})
        code, out = run(capsys, "configure", "docs")
        assert code == 0, out
        assert any("(now invariant-docs/architecture" in q for q in keyed.asked)


# -- D7: configure in a store project -----------------------------------------


@pytest.fixture
def store_project(tmp_path, monkeypatch, capsys):
    root = make_repo(tmp_path / "widgets", origin=ORIGIN)
    monkeypatch.chdir(root)
    code, out = run(capsys, "init", "--yes", "--name", "widgets")
    assert code == 0, out
    return root


class TestConfigureStore:
    def test_the_default_level_is_this_repositorys_block(self, store_project, capsys):
        code, payload = as_json(capsys, "configure", "--set", "methodology.pipeline=bugfix")
        assert code == 0, payload
        assert payload["level"] == "store-repo"
        manifest = Manifest.locate(store_project)
        assert manifest.source_of("methodology.pipeline") == manifest.store.repo_label

    def test_the_stores_own_level_and_its_removal(self, store_project, capsys):
        code, payload = as_json(
            capsys, "configure", "--level", "store", "--set", "methodology.pipeline=bugfix"
        )
        assert code == 0, payload
        manifest = Manifest.locate(store_project)
        assert manifest.source_of("methodology.pipeline") == manifest.store.label
        assert "the store's own level" in payload["actions"][0]
        code, payload = as_json(
            capsys, "configure", "--level", "store", "--set", "methodology.pipeline=tdd"
        )
        assert code == 0, payload
        assert payload["writes"] == [
            {"level": "store", "sets": {}, "removes": ["methodology.pipeline"]}
        ]
        assert Manifest.locate(store_project).source_of("methodology.pipeline") == "default"

    def test_a_policy_key_at_the_pointer_goes_to_the_block_saying_so(
        self, store_project, capsys
    ):
        code, payload = as_json(
            capsys, "configure", "--level", "repo", "--set", "methodology.pipeline=bugfix"
        )
        assert code == 0, payload
        assert payload["notes"] == [
            (
                "methodology.pipeline goes to store-repo: the pointer holds only "
                "version, store and records"
            )
        ]

    def test_a_commented_store_is_held(self, store_project, capsys):
        store_root = Manifest.locate(store_project).store.root
        path = store_root / "invariant.yaml"
        path.write_text("# mine\n" + path.read_text())
        code, payload = as_json(capsys, "configure", "--set", "methodology.pipeline=bugfix")
        assert code == 0
        [held] = payload["settings_by_hand"]
        assert held["path"] == str(path)

    def test_a_records_answer_at_repo_writes_the_pointer(self, store_project, capsys):
        code, payload = as_json(
            capsys, "configure", "--level", "repo", "--set", "records.memory=repo"
        )
        assert code == 0, payload
        pointer = store_project / stores.POINTER
        assert yaml.safe_load(pointer.read_text())["records"] == {"memory": "repo"}


# -- D8 on init ---------------------------------------------------------------------


class TestInitScripted:
    def test_yes_writes_no_enforcement_block(self, toy, capsys):
        code, out = run(capsys, "init", "--home", "repo", "--name", "toy", "--yes")
        assert code == 0, out
        raw = manifest_raw(toy)
        assert "enforcement" not in raw
        assert raw["project"] == {"name": "toy", "ecosystems": ["python"]}
        assert manifest_text(toy).endswith(INIT_COMMENT)
        # No terminal asked: the configuration report follows.
        assert "run 'invariant configure' to change them" in out

    def test_no_flag_and_no_terminal_is_unchanged(self, toy, capsys):
        code, _out = run(capsys, "init", "--home", "repo", "--name", "toy")
        assert code == 0
        assert manifest_raw(toy)["enforcement"] == {"profile": "standard"}

    def test_set_is_written_at_the_level(self, toy, capsys):
        code, out = run(
            capsys,
            "init", "--home", "repo", "--name", "toy",
            "--set", "methodology.pipeline=bugfix",
            "--set", "enforcement.profile=strict",
        )
        assert code == 0, out
        raw = manifest_raw(toy)
        assert raw["methodology"] == {"pipeline": "bugfix"}
        assert raw["enforcement"] == {"profile": "strict"}

    def test_level_user_writes_the_user_defaults(self, toy, capsys):
        code, out = run(
            capsys,
            "init", "--home", "repo", "--name", "toy",
            "--set", "enforcement.profile=strict", "--level", "user",
        )
        assert code == 0, out
        assert "enforcement" not in manifest_raw(toy)
        user = yaml.safe_load(write_user_path().read_text())
        assert user["defaults"] == {"enforcement": {"profile": "strict"}}

    def test_a_level_init_does_not_offer(self, toy, capsys):
        code, out = run(
            capsys, "init", "--home", "repo", "--name", "toy", "--yes", "--level", "store"
        )
        assert code == 2
        assert "init offers user, repo" in out
        assert not (toy / MANIFEST_RELPATH).exists()

    def test_a_refused_set_exits_2_with_nothing_written(self, toy, capsys):
        code, out = run(
            capsys,
            "init", "--home", "repo", "--name", "toy",
            "--set", "methodology.gates.coverage_min=101",
        )
        assert code == 2
        assert "got 101" in out
        assert not (toy / MANIFEST_RELPATH).exists()

    def test_scripted_docs_location_and_onboarding(self, toy, capsys):
        code, out = run(
            capsys,
            "init", "--home", "repo", "--name", "toy",
            "--set", "docs:location=invariant-docs/arch",
            "--set", "docs:onboarding=incremental",
        )
        assert code == 0, out
        raw = manifest_raw(toy)
        assert raw["paths"]["docs"] == "invariant-docs/arch"
        assert raw["docs"]["onboarding"] == "incremental"

    def test_reuse_keeps_inits_docs_location(self, toy, capsys):
        code, out = run(
            capsys, "init", "--home", "repo", "--name", "toy", "--set", "docs:location=reuse"
        )
        assert code == 0, out
        assert manifest_raw(toy)["paths"]["docs"] == "invariant-docs/architecture"

    @pytest.mark.parametrize(
        "value, reason",
        [("../out", "not a path inside the project"), ("docs/architecture", "content folder")],
    )
    def test_a_refused_docs_location(self, toy, capsys, value, reason):
        code, out = run(
            capsys, "init", "--home", "repo", "--name", "toy", "--set", f"docs:location={value}"
        )
        assert code == 2
        assert reason in out

    def test_a_refused_onboarding(self, toy, capsys):
        code, out = run(
            capsys, "init", "--home", "repo", "--name", "toy", "--set", "docs:onboarding=soon"
        )
        assert code == 2
        assert "'soon' is not one of off, incremental, all_at_once" in out

    def test_questions_prints_the_detected_ecosystems_and_writes_nothing(self, toy, capsys):
        code, document = as_json(capsys, "init", "--home", "repo", "--questions")
        assert code == 0
        questions = {
            q["id"]: q for section in document["sections"] for q in section["questions"]
        }
        assert questions["project.ecosystems"]["default"] == ["python"]
        assert questions["project.ecosystems"]["provenance"] == "detected"
        assert not (toy / MANIFEST_RELPATH).exists()

    def test_questions_in_the_store_home_offers_no_repo_level(self, tmp_path, monkeypatch, capsys):
        root = make_repo(tmp_path / "w", origin=ORIGIN)
        monkeypatch.chdir(root)
        code, document = as_json(capsys, "init", "--questions")
        assert code == 0
        assert document["level"]["choices"] == ["user", "store", "store-repo"]
        assert document["level"]["value"] == "store-repo"

    def test_dry_run_lists_the_writes_by_level(self, toy, capsys):
        code, payload = as_json(
            capsys,
            "init", "--home", "repo", "--name", "toy", "--dry-run",
            "--set", "methodology.pipeline=bugfix",
        )
        assert code == 0
        assert payload["writes"] == [
            {"level": "repo", "sets": {"methodology": {"pipeline": "bugfix"}}, "removes": []}
        ]
        assert not (toy / MANIFEST_RELPATH).exists()
        code, out = run(
            capsys,
            "init", "--home", "repo", "--name", "toy", "--dry-run",
            "--set", "methodology.pipeline=bugfix",
        )
        assert "would write, by level:\n  - repo: methodology.pipeline: bugfix" in out

    def test_yes_on_a_terminal_asks_nothing(self, toy, capsys, monkeypatch):
        keyed = Keyed()
        monkeypatch.setattr(cli_main, "_init_prompter", lambda args: keyed)
        monkeypatch.setattr(cli_main, "_questionnaire_prompter", lambda args: keyed)
        monkeypatch.setattr(cli_main, "_host_install_prompter", lambda args: keyed)
        monkeypatch.setattr(
            "invariant.domains.docs.sync_venv", lambda srcdir: None
        )
        code, out = run(capsys, "init", "--home", "repo", "--name", "toy", "--yes")
        assert code == 0, out
        assert keyed.asked == []
        assert "enforcement" not in manifest_raw(toy)

    def test_the_existing_manifest_refusal_names_configure(self, project, capsys):
        code, out = run(capsys, "init", "--home", "repo")
        assert code == 2
        assert "'invariant configure' changes its settings" in out

    def test_a_store_home_set_goes_to_the_block(self, tmp_path, monkeypatch, capsys):
        root = make_repo(tmp_path / "w", origin=ORIGIN)
        monkeypatch.chdir(root)
        code, out = run(capsys, "init", "--set", "methodology.pipeline=bugfix")
        assert code == 0, out
        manifest = Manifest.locate(root)
        assert manifest.get("methodology.pipeline") == "bugfix"
        assert manifest.source_of("methodology.pipeline") == manifest.store.repo_label


class TestDefaultsPrompter:
    def test_takes_every_default_and_keeps_what_is_said(self):
        prompter = configure.Defaults()
        prompter.say("hello")
        assert prompter.choose("q", [("a", ""), ("b", "")], "b") == "b"
        assert prompter.ask("q", "x") == "x"
        assert prompter.said == ["hello"]


class TestWriteUserHeld:
    def test_a_commented_user_file_is_held_by_configure(self, project, capsys):
        path = write_user("# mine\nversion: 1\n")
        code, payload = as_json(
            capsys, "configure", "--level", "user", "--set", "methodology.pipeline=bugfix"
        )
        assert code == 0
        [held] = payload["settings_by_hand"]
        assert held["path"] == str(path)
        assert path.read_text() == "# mine\nversion: 1\n"
