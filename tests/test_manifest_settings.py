"""ADR-045 increment 17: what the configuration offers those who change settings.

The keys a level may hold, asked of the module that reads them; the same
project with one level put in place of what it has; the checks no level may
lower, each with its reason; and the questions' own keys with their checks.
"""

from __future__ import annotations

import pytest
import yaml

from invariant.core import home, questionnaire, questions, stores
from invariant.core.errors import ManifestError
from invariant.core.home import load_user_config, parse_user_config
from invariant.core.manifest import (
    CHANGES_SIGNED,
    DEFAULTS,
    MANDATE_KEPT,
    MANDATE_RULES,
    MANIFEST_RELPATH,
    Manifest,
    accepted_keys,
    read_in_repo,
)
from invariant.core.rulings import confirmed


def project(tmp_path, raw=None, below=(), **more):
    return Manifest.from_raw(raw or {}, root=tmp_path, path=tmp_path / "invariant.yaml", env={},
                             below=below, **more)


class TestAcceptedKeys:
    def test_it_agrees_with_what_the_readers_read(self):
        """The walk over the defaults and the validators, made on its own."""
        from test_settings_catalogue import accepted_by_a_project, accepted_by_the_mac

        assert accepted_keys() == accepted_by_a_project()
        assert home.accepted_keys() == accepted_by_the_mac()

    def test_a_key_without_a_default_is_one(self):
        assert {"steps", "targets", "records.queue", "sync.offline", "privacy.store.scan",
                "enforcement.rulings", "store.repos",
                "enforcement.rules.test.all_pass"} <= accepted_keys()


class TestWithALevel:
    def test_one_level_takes_the_place_of_what_it_had(self, tmp_path):
        user = ("user:config", {"session": {"push": True}})
        base = project(tmp_path, {"project": {"name": "Billing"}}, [user])
        own = base.levels[-1][0]
        after = base.with_level(own, {"project": {"name": "Website"}})
        assert (after.get("project.name"), after.get("session.push")) == ("Website", True)
        assert base.get("project.name") == "Billing"
        assert after.source_of("session.push") == "user:config"
        below = base.with_level("user:config", {})
        assert (below.get("project.name"), below.get("session.push")) == ("Billing", False)

    def test_a_users_level_where_there_was_none(self, tmp_path):
        base = project(tmp_path, {"session": {"plan_stale_days": 3}})
        after = base.with_level("user:config", {"session": {"plan_stale_days": 9, "push": True}})
        assert (after.get("session.plan_stale_days"), after.get("session.push")) == (3, True)

    def test_it_is_judged_as_a_load_is(self, tmp_path):
        base = project(tmp_path)
        with pytest.raises(ManifestError, match="daily_cap"):
            base.with_level(base.levels[-1][0], {"oracle": {"chain": {"daily_cap": 0}}})

    def test_a_level_the_project_does_not_have(self, tmp_path):
        with pytest.raises(ManifestError, match="no level"):
            project(tmp_path).with_level("store:elsewhere", {})

    def test_the_environment_does_not_stand_in_front_of_it(self, tmp_path, monkeypatch):
        """Two configurations are compared, so neither may hide behind a way
        round that somebody set for one command."""
        monkeypatch.setenv("INVARIANT_PROFILE", "loose")
        base = project(tmp_path)
        after = base.with_level(base.levels[-1][0], {"enforcement": {"profile": "strict"}})
        assert after.get("enforcement.profile") == "strict"

    def test_a_store_kept_for_its_records_stays(self, tmp_path):
        from invariant.core.stores import StoreLink

        link = StoreLink(
            root=tmp_path / "kept", name="kept", identity=None, key="billing", via="user")
        base = project(tmp_path, {"records": {"queue": "store"}}, data_store=link)
        after = base.with_level(base.levels[-1][0],
                                {"records": {"queue": "store"}, "session": {"push": True}})
        assert after.data_store == link and str(after.get("paths.queue")).startswith(
            str(tmp_path / "kept"))
        # The questionnaire's draft forgot it, and was refused.
        draft = questionnaire.Draft(base, "user:config").placed("session.push", True, "repo")
        assert draft.manifest().data_store == link


class TestFloored:
    def test_each_with_its_reason_in_a_sentence(self, tmp_path):
        migrating = project(tmp_path).floored()
        assert set(migrating) == {MANDATE_KEPT, CHANGES_SIGNED}
        assert migrating[CHANGES_SIGNED] == (
            "This keeps your own yes from being passed over, so it stays on.")
        strict = project(tmp_path)
        strict.data["docs"]["needs"]["state"] = "enforced"
        assert set(strict.floored()) == {*MANDATE_RULES, MANDATE_KEPT, CHANGES_SIGNED}
        assert set(strict.floored().values()) - {migrating[CHANGES_SIGNED]} == {
            "Your documents are held to the strict form, so this stays on."}

    def test_a_kept_yes_cannot_be_switched_off(self, tmp_path):
        """Not by a level, not by a profile, not from the environment."""
        with pytest.raises(ManifestError):
            project(tmp_path, {"enforcement": {"rules": {CHANGES_SIGNED: "warn"}}})
        bent = Manifest.from_raw({}, root=tmp_path, path=tmp_path / "invariant.yaml",
                                 env={"INVARIANT_DISABLE": CHANGES_SIGNED})
        assert bent.data["enforcement"]["rules"].get(CHANGES_SIGNED, "block") == "block"


class TestQuestions:
    def test_the_defaults_are_those_the_questions_have(self):
        kept = dict(vars(questions.QuestionSettings()))
        kept["voice_hours"] = list(kept["voice_hours"])
        assert DEFAULTS["oracle"]["questions"] == kept

    @pytest.mark.parametrize("key, value", [
        ("where", "oracle"), ("where", "window_first"), ("window_minutes", 1),
        ("incomplete", "mark"), ("keep_days", 1), ("voice_when", "waiting"),
        ("voice_after", None), ("voice_after", 1), ("voice_hours", None), ("voice_hours", [22, 6])])
    def test_what_each_takes(self, tmp_path, key, value):
        held = project(tmp_path, {"oracle": {"questions": {key: value}}})
        assert held.get(f"oracle.questions.{key}") == value

    @pytest.mark.parametrize("key, value", [
        ("where", "phone"), ("where", None), ("window_minutes", 0), ("window_minutes", None),
        ("window_minutes", True), ("incomplete", "drop"), ("keep_days", 0), ("keep_days", 1.5),
        ("voice_when", "never"), ("voice_after", 0), ("voice_after", "15"),
        ("voice_hours", [8]), ("voice_hours", [8, 8]), ("colour", 1)])
    def test_and_what_it_refuses_by_name(self, tmp_path, key, value):
        with pytest.raises(ManifestError, match=f"oracle.questions.{key}"):
            project(tmp_path, {"oracle": {"questions": {key: value}}})

    def test_a_block_that_is_none(self, tmp_path):
        with pytest.raises(ManifestError, match="oracle.questions"):
            project(tmp_path, {"oracle": {"questions": "both"}})


class TestTheMacsOwnText:
    """A text that is about to be written is judged as the file's load is."""

    def test_it_reads_as_the_file_would(self, tmp_path):
        text = yaml.safe_dump({"chain": {"machine_cap": 3}, "defaults": {"session": {"push": True}}})
        held = parse_user_config(text, tmp_path / "config.yaml")
        assert (held.chain, held.defaults) == ({"machine_cap": 3}, {"session": {"push": True}})
        assert parse_user_config("", tmp_path / "config.yaml").chain == {}

    @pytest.mark.parametrize("text, said", [
        ("chain: {machine_cap: 0}", "machine_cap"), ("[1", "not valid YAML"), ("- 1", "a mapping"),
        ("other: 1", "'other'")])
    def test_and_is_refused_as_the_file_would_be(self, tmp_path, text, said):
        with pytest.raises(ManifestError, match=said):
            parse_user_config(text, tmp_path / "config.yaml")


class TestAFileThatIsNoText:
    """A write that was cut inside a letter: refused as any file nobody can read is, so that whoever
    shows the settings says so."""

    CUT = "chain: {}  # fü".encode()[:-1]

    def test_the_users(self, tmp_path):
        (tmp_path / "config.yaml").write_bytes(self.CUT)
        with pytest.raises(ManifestError, match="the user config .* cannot be read"):
            load_user_config({"INVARIANT_HOME": str(tmp_path)})

    def test_the_projects_own(self, tmp_path):
        path = tmp_path / MANIFEST_RELPATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.CUT)
        with pytest.raises(ManifestError, match="is no text"):
            read_in_repo(path)
        with pytest.raises(ManifestError, match="is no text"):
            Manifest.locate(tmp_path)

    @pytest.mark.parametrize("what", ["the pointer", "the store config"])
    def test_what_names_its_store_and_the_stores(self, tmp_path, what):
        path = tmp_path / "store.yaml"
        path.write_bytes(self.CUT)
        with pytest.raises(ManifestError, match=f"{what} .* cannot be read"):
            stores._read_yaml(path, what)


YES = {"by": "Ada", "date": "2026-01-02", "reason": "We moved."}


class TestConfirmations:
    """A typed yes to a locked setting is kept beside it (ADR-045 D7, I17)."""

    def held(self, tmp_path, key, ruling, **more):
        return project(tmp_path, {"enforcement": {"rulings": {key: ruling}}, **more})

    def test_it_names_the_value_it_allows(self, tmp_path):
        ruling = {**YES, "value": True}
        held = self.held(tmp_path, "setting.session.push", ruling, session={"push": True})
        assert confirmed(held.data["enforcement"]["rulings"], "session.push") == ruling
        assert confirmed({}, "session.push") is None

    def test_one_whose_value_is_not_set_any_more_refuses_no_load(self, tmp_path):
        self.held(tmp_path, "setting.session.push", {**YES, "value": True})

    @pytest.mark.parametrize("ruling, said", [
        (YES, "value"), ({**YES, "value": 1, "x": 1}, "x"), ({"value": 1}, "by"), ("yes", "mapping")])
    def test_what_it_must_say(self, tmp_path, ruling, said):
        with pytest.raises(ManifestError, match=said):
            self.held(tmp_path, "setting.session.push", ruling)

    def test_a_lowered_check_may_name_the_signature_it_rests_on(self, tmp_path):
        rules = {"rules": {"test.all_pass": "warn"},
                 "rulings": {"test.all_pass": {**YES, "signed": "sr-0123456789ab"}}}
        project(tmp_path, {"enforcement": rules})
        rules["rulings"]["test.all_pass"]["value"] = "warn"
        with pytest.raises(ManifestError, match="value"):
            project(tmp_path, {"enforcement": rules})
        rules["rulings"]["test.all_pass"] = {**YES, "signed": 3}
        with pytest.raises(ManifestError, match="signed"):
            project(tmp_path, {"enforcement": rules})
