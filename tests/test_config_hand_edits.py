"""ADR-045 increment 17: an agent's edit of a settings file that loosens what
is locked is refused where it is made (``config.rulings_by_user``).

The landing asks the same question later (``test_config_changes_signed``). Here
it is asked of the text an edit would leave, for every file a level of the
configuration is read from.
"""

from __future__ import annotations

import subprocess
import time

import pytest
import yaml
from settings_projects import TEXT, git, make

from invariant.cli.main import main
from invariant.cli.setting_facts import setting_facts
from invariant.core.home import invariant_home, user_config_path
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.rules import RuleContext, evaluate

HOOK = "config.rulings_by_user"
COVER, PUSH = "methodology.gates.coverage_min", "session.push"


def judged(root, payload, facts=setting_facts):
    (one,) = evaluate([HOOK], RuleContext(
        manifest=Manifest.locate(root), cwd=root, payload=payload, setting_facts=facts))
    return one.verdict


def edit(path, old, new):
    return {"tool_name": "Edit", "tool_input": {
        "file_path": str(path), "old_string": old, "new_string": new}}


def write(path, text):
    return {"tool_name": "Write", "tool_input": {"file_path": str(path), "content": text}}


@pytest.fixture
def billing(tmp_path):
    return make(tmp_path / "billing", "Billing")


@pytest.fixture
def file(billing):
    return billing / MANIFEST_RELPATH


class TestAProjectsFile:
    def test_a_loosened_one_is_refused_with_both_values_and_the_line(self, billing, file):
        verdict = judged(billing, edit(file, "coverage_min: 85", "coverage_min: 70"))
        assert not verdict.ok and "Tests must cover: 85 % -> 70 %" in verdict.message
        assert verdict.fixes == (f"invariant config set {COVER} 70 --to <signer>",)

    @pytest.mark.parametrize("old, new", [
        ("coverage_min: 85", "coverage_min: 95"), ("# agreed with everybody", "# since May"),
        ("name: Billing", "name: Invoices"), ("push: false", "push: false\n  plan_stale_days: 3"),
    ])
    def test_a_tighter_a_free_one_and_a_comment_pass(self, billing, file, old, new):
        verdict = judged(billing, edit(file, old, new))
        assert verdict.ok, verdict.message

    def test_a_lowered_check_without_its_ruling(self, billing, file):
        verdict = judged(billing, write(file, TEXT % "Billing" + (
            "enforcement: {rules: {test.all_pass: warn}}\n")))
        assert not verdict.ok
        assert "invariant config set enforcement.rules.test.all_pass warn --to <signer>" in (
            verdict.fixes)

    @pytest.mark.parametrize("key, value", [(PUSH, "true"), (COVER, "70")])
    def test_a_yes_written_by_an_agent(self, billing, file, key, value):
        word = (f"enforcement:\n  rulings:\n    setting.{key}: {{by: Ada, date: '2026-01-02', "
                f"reason: She said so., value: {value}}}\n")
        verdict = judged(billing, write(file, TEXT % "Billing" + word))
        assert not verdict.ok and f"setting.{key}" in verdict.message
        assert any(line.startswith(f"invariant config set {key} ") and line.endswith(
            "--to <signer>") for line in verdict.fixes)

    def test_models_are_weighed_with_the_facts(self, tmp_path):
        root = make(tmp_path / "m", "M", TEXT % "M" + "host: {window_model: opus}\n")
        file = root / MANIFEST_RELPATH
        smaller = edit(file, "window_model: opus", "window_model: sonnet")
        assert judged(root, smaller).ok
        assert not judged(root, smaller, facts=None).ok

    def test_facts_that_cannot_be_had_refuse(self, billing, file):
        from invariant.core.errors import ManifestError

        def facts(manifest):
            raise ManifestError("a route cannot be read")

        verdict = judged(billing, edit(file, "push: false", "push: true"), facts=facts)
        assert not verdict.ok and "a route cannot be read" in verdict.message
        # Asked only where something locked changed at all.
        assert judged(billing, edit(file, "name: Billing", "name: B"), facts=facts).ok

    def test_the_file_of_another_copy_or_project(self, billing, tmp_path):
        other = make(tmp_path / "other", "Website") / MANIFEST_RELPATH
        assert not judged(billing, edit(other, "push: false", "push: true")).ok
        git(billing, "worktree", "add", "-q", str(tmp_path / "copy"))
        copy = tmp_path / "copy" / MANIFEST_RELPATH
        assert not judged(billing, edit(copy, "push: false", "push: true")).ok

    def test_the_first_settings_of_a_project(self, billing, tmp_path):
        assert judged(billing, write(tmp_path / "new" / MANIFEST_RELPATH,
                                     "version: 1\nsession: {push: true}\n")).ok


class TestInTwoSteps:
    """A file that does not load holds nothing, so breaking it first is no way round."""

    def test_an_edit_that_leaves_nothing_that_loads_passes(self, billing, file):
        assert judged(billing, edit(file, "push: false", "push: [true")).ok

    def test_the_next_one_is_held_to_what_was_committed(self, billing, file):
        broken = (TEXT % "Billing").replace("push: false", "push: [true")
        file.write_text(broken)
        # Another project's hook, since this one's own does not load now.
        other = make(file.parents[2] / "website", "Website")
        assert not judged(other, edit(file, "push: [true", "push: true")).ok
        assert judged(other, edit(file, "push: [true", "push: false")).ok

    def test_a_file_taken_away_and_written_again(self, billing, file):
        loose = (TEXT % "Billing").replace("push: false", "push: true")
        manifest = Manifest.locate(billing)
        file.unlink()
        (one,) = evaluate([HOOK], RuleContext(
            manifest=manifest, cwd=billing, payload=write(file, loose),
            setting_facts=setting_facts))
        assert not one.verdict.ok

    def test_one_that_never_loaded_is_held_to_nothing_set(self, billing, tmp_path):
        path = tmp_path / "loose" / MANIFEST_RELPATH
        path.parent.mkdir(parents=True)
        path.write_text("a: [")
        assert not judged(billing, write(path, "version: 1\nsession: {push: true}\n")).ok


class TestTheUsersFile:
    @pytest.fixture
    def mine(self):
        path = user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("version: 1\nchain:\n  machine_cap: 3\n")
        return path

    def test_its_own_keys(self, billing, mine):
        verdict = judged(billing, edit(mine, "machine_cap: 3", "machine_cap: 9"))
        assert not verdict.ok and "Tasks at once on this Mac: 3 -> 9" in verdict.message
        assert verdict.fixes == ("invariant config set chain.machine_cap 9 --to <signer>",)
        assert judged(billing, edit(mine, "machine_cap: 3", "machine_cap: 2")).ok
        gone = judged(billing, write(mine, "version: 1\n"))
        assert gone.fixes == ("invariant config set chain.machine_cap --unset --to <signer>",)

    def test_a_default_for_every_project_even_where_this_one_has_its_own(self, billing, mine):
        verdict = judged(billing, write(mine, mine.read_text() + (
            "defaults: {session: {push: true}}\n")))
        assert not verdict.ok
        assert verdict.fixes == (f"invariant config set {PUSH} on --level user --to <signer>",)

    @pytest.mark.parametrize("name", ["accepted.json", "signed-rulings.jsonl"])
    def test_what_was_said_yes_to(self, billing, mine, name):
        verdict = judged(billing, write(invariant_home() / name, "{}\n"))
        assert not verdict.ok and name in verdict.message


def test_the_log_beside_a_settings_file_with_no_house_rules(billing):
    log = billing / ".claude" / "signed-rulings.jsonl"
    assert not judged(billing, write(log, "{}\n")).ok
    assert judged(billing, write(billing / "signed-rulings.jsonl", "{}\n")).skipped


class TestAStoresFile:
    @pytest.fixture
    def shared(self, tmp_path, monkeypatch, capsys):
        root = tmp_path / "widgets"
        root.mkdir()
        git(root, "init", "-q", "-b", "main")
        git(root, "remote", "add", "origin", "git@host.example:team/widgets.git")
        store = tmp_path / "store"
        store.mkdir()
        subprocess.run(["git", "init", "-q", str(store)], check=True)
        (store / "invariant.yaml").write_text(yaml.safe_dump({
            "version": 1, "session": {"push": False}, "store": {"repos": {
                "host.example/team/widgets": {"methodology": {"gates": {"coverage_min": 85}}},
                "host.example/team/other": {"methodology": {"gates": {"coverage_min": 80}}}}}}))
        monkeypatch.chdir(root)
        assert main(["store", "link", str(store)]) == 0
        capsys.readouterr()
        return root, store / "invariant.yaml"

    @pytest.mark.parametrize("old, new, line", [
        ("push: false", "push: true", f"invariant config set {PUSH} on --level store --to <signer>"),
        ("coverage_min: 85", "coverage_min: 60", f"invariant config set {COVER} 60 --to <signer>"),
        ("coverage_min: 80", "coverage_min: 60",
         f"invariant config set {COVER} 60 --project <name> --to <signer>")])
    def test_each_level_in_it(self, shared, old, new, line):
        root, file = shared
        verdict = judged(root, edit(file, old, new))
        assert not verdict.ok and verdict.fixes == (line,)

    def test_a_tighter_one(self, shared):
        root, file = shared
        assert judged(root, edit(file, "coverage_min: 85", "coverage_min: 90")).ok


def test_a_small_edit_is_judged_fast(billing, file):
    """The hook runs on every edit: a file that is no settings file costs
    nothing, and a comment in one no comparison."""
    def asked(manifest):
        raise AssertionError("nothing locked changed")

    manifest = Manifest.locate(billing)
    for payload, most in ((edit(billing / "app.py", "a", "b"), 0.2),
                          (edit(file, "# agreed with everybody", "# since May"), 1.0)):
        began = time.perf_counter()
        evaluate([HOOK], RuleContext(manifest=manifest, cwd=billing, payload=payload,
                                     setting_facts=asked))
        assert time.perf_counter() - began < most
