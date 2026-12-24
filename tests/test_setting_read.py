"""How a project's settings stand, and whose word each rests on (ADR-045 I18)."""

from __future__ import annotations

import datetime

import pytest
from settings_projects import TEXT, Yes, make, place

from invariant.cli.setting_wiring import mac_settings, standing_of
from invariant.core.home import user_config_path
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.plainwords import plain
from invariant.domains.settings import Settings, Wanted

PUSH, COVER = "session.push", "methodology.gates.coverage_min"


@pytest.fixture
def billing(tmp_path):
    return make(tmp_path / "billing", "Billing")


def standing(root):
    held = standing_of(Manifest.locate(root))
    object.__setattr__(held, "today", datetime.date(2026, 3, 1))
    return held


def allowed(root, key, below=None):
    held = standing(root)
    return held.allowed(held.read(key), below)


def change(root, key, value):
    at = [place(root)]
    use = Settings()
    assert use.apply(use.plan(Wanted(key, value), at), at, Yes()).ok


class TestWhereItComesFrom:
    @pytest.mark.parametrize("key, says", [
        (PUSH, "Set in this project."), ("oracle.chain.queue", "Comes with invariant."),
        ("enforcement.rules.test.all_pass", "Comes with how strict the project is."),
        ("oracle.chain.failover", "Your default on this Mac."),
        ("chain.machine_cap", "Set on this Mac."),
        ("chain.weekly_usage_max", "Comes with invariant."),
        ("commands.test", "Comes with the project’s language."),
        ("enforcement.rules.session.push_barrier", "Comes with how strict the project is.")])
    def test_in_words(self, billing, key, says):
        path = user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("chain: {machine_cap: 3}\ndefaults: {oracle: {chain: {failover: 4}}}\n")
        manifest = billing / MANIFEST_RELPATH
        manifest.write_text((TEXT % "Billing").replace(
            "{name: Billing}", "{name: Billing, ecosystems: [python]}"))
        assert standing(billing).read(key).source == says

    def test_parts_nobody_described_have_a_row_too(self, billing):
        path = billing / MANIFEST_RELPATH
        path.write_text(path.read_text().replace(
            "{name: Billing}", "{name: Billing, ecosystems: [python, node]}")
            + "steps:\n  publish: {at: session.before_merge, run: 'true'}\n")
        keys = [reading.key for reading in standing(billing).rows()]
        assert "commands.node.test" in keys and "enforcement.rules.step.publish" in keys
        assert len(keys) == len(set(keys))
        assert standing(billing).read("enforcement.rules.step.publish").value == "block"

    @pytest.mark.parametrize("more, title", [
        (", summary: 'Is the text right?'", "Is the text right?"),
        ("", "A checkpoint of this project: Docs review"),
        (", summary: 'Runs make docs/review.sh'", "A checkpoint of this project: Docs review")])
    def test_a_step_of_its_own_goes_by_its_summary_in_plain_words(self, billing, more, title):
        path = billing / MANIFEST_RELPATH
        path.write_text(path.read_text()
                        + f"steps:\n  docs_review: {{at: session.before_merge, run: 'true'{more}}}\n")
        shown = {reading.key: reading.title for reading in standing(billing).rows()}
        assert shown["enforcement.rules.step.docs_review"] == title

    def test_a_command_of_a_further_language_is_named_by_it(self, billing):
        path = billing / MANIFEST_RELPATH
        path.write_text(path.read_text().replace(
            "{name: Billing}", "{name: Billing, ecosystems: [python, swift_xcode]}")
                        + "commands: {swift_xcode: {test: make, coverage_one: make}}\n")
        shown = {reading.key: reading.title for reading in standing(billing).rows()}
        assert shown["commands.swift_xcode.test"] == "Test command, for Swift Xcode"
        assert plain(" ".join(shown.values())) and len(set(shown.values())) == len(shown)

    def test_an_agent_of_the_projects_own_is_named_in_words(self, billing):
        path = billing / MANIFEST_RELPATH
        path.write_text(path.read_text() + "agents: {library: [our-tester], tiers: {our-tester: light}}\n")
        shown = {reading.key: reading.title for reading in standing(billing).rows()}
        assert shown["agents.tiers.our-tester"] == "Sort of work an agent does: Our tester"


class TestWhoseWord:
    def test_nobodys_is_needed(self, billing):
        assert allowed(billing, "oracle.chain.queue") is None
        assert allowed(billing, "project.name") is None
        assert allowed(billing, COVER, below=80) is None

    def test_changed_by_hand(self, billing):
        assert allowed(billing, COVER, below=90) == (
            "Changed by hand. Nobody’s word is written down for it.")

    def test_confirmed_at_the_mac(self, billing):
        change(billing, PUSH, True)
        assert allowed(billing, PUSH, below=False) == "Confirmed at the Mac by Ada on 2 January."
        change(billing, "enforcement.rules.test.all_pass", "warn")
        assert allowed(billing, "enforcement.rules.test.all_pass", below="block") == (
            "Confirmed at the Mac by Ada on 2 January.")

    def test_a_yes_to_another_value_is_none(self, billing):
        change(billing, COVER, 80)
        path = billing / MANIFEST_RELPATH
        path.write_text(path.read_text().replace("coverage_min: 80", "coverage_min: 60"))
        assert allowed(billing, COVER, below=90).startswith("Changed by hand")

    def test_the_macs_own(self, billing):
        path = user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("chain: {machine_cap: 3}\n")
        key = "chain.machine_cap"
        assert allowed(billing, key) is None
        mac_settings().begin("2025-12-31")
        assert allowed(billing, key) == "It stood like this when watching began."
        mac_settings().accept(key, 3, "confirmed", "Ada", "2025-12-31")
        assert allowed(billing, key) == "Confirmed at the Mac by Ada on 31 December 2025."
        mac_settings().accept(key, 3, "confirmed", "Ada", "long ago")
        assert allowed(billing, key) == "Confirmed at the Mac by Ada on long ago."
