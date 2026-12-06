"""ADR-039 increment 1: effort is a role setting beside the model (D1, D4, D7).

``host.window_effort`` and ``host.tier_effort`` sit beside ``host.window_model``
and ``host.tier_map``, each null for the host adapter's default (D1). The
levels are the host's, an ordered sequence the Claude Code adapter supplies,
and a level it does not know is refused wherever the CLI resolves one: a
launch, an agent render, ``doctor``'s row. Every window carries ``--effort``
and every tiered agent an ``effort`` line (D4); the model map is unchanged
(D7). ``DEC_ADR_039_I1`` records the readings this build settled.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from test_domains import git_project
from test_oracle_start_session import (  # noqa: F401 - fixtures
    _launch_files_here,
    _scan_without_a_probe,
    macos_with_claude,
    project,
    successor,
)

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import agents as agent_sources
from invariant.core.agents import TIERS, AgentSourceError, OverlayError
from invariant.core.errors import InvariantError, ManifestError
from invariant.core.manifest import Manifest
from invariant.hosts import assets
from invariant.hosts import claude_code as cc
from invariant.hosts import claude_code_launch as launch
from invariant.hosts.claude_code import WINDOW_MODEL, ClaudeCodeHost, render_agent
from invariant.oracle import startsession

LEVELS = ("low", "medium", "high", "xhigh", "max")
ALLOWED = "placeholder-model"
DEEP = "feature-architect"
STANDARD = "compliance-reviewer"
SRC = Path(cc.__file__).parents[1]


def _manifest(tmp_path, host: dict) -> Manifest:
    return git_project(tmp_path / "p", {
        "version": 1, "project": {"name": "demo"},
        "host": {"kind": "claude_code", **host},
    })


def _configure(root: Path, **host) -> None:
    path = root / ".claude" / "invariant.yaml"
    body = yaml.safe_load(path.read_text(encoding="utf-8"))
    body.setdefault("host", {}).update(host)
    path.write_text(yaml.safe_dump(body), encoding="utf-8")


def _agent(front: str = ""):
    return agent_sources.parse(
        f"---\nname: a\ndescription: d\ncapabilities: [shell]\n{front}---\nBody.\n"
    )


# -- D1: the keys -------------------------------------------------------------------------


class TestTheKeys:
    def test_both_are_null_in_the_engines_defaults(self, tmp_path):
        m = _manifest(tmp_path, {})
        assert m.get("host.window_effort") is None
        assert m.get("host.tier_effort") is None

    def test_a_level_and_a_tier_map_load(self, tmp_path):
        m = _manifest(tmp_path, {"window_effort": "max", "tier_effort": {"deep": "xhigh"}})
        assert m.get("host.window_effort") == "max"
        assert m.get("host.tier_effort") == {"deep": "xhigh"}

    def test_the_manifest_never_judges_what_a_level_says(self, tmp_path):
        """Core holds no level name: an unknown one is the host's refusal."""
        m = _manifest(tmp_path, {"window_effort": "turbo", "tier_effort": {"light": "slow"}})
        assert m.get("host.window_effort") == "turbo"

    @pytest.mark.parametrize("value", [3, "", "a\nb", "high\n", ["high"], {"deep": "high"}])
    def test_a_window_effort_of_the_wrong_shape_is_refused_naming_the_key(
        self, tmp_path, value
    ):
        with pytest.raises(ManifestError, match=r"host\.window_effort must be one line"):
            _manifest(tmp_path, {"window_effort": value})

    @pytest.mark.parametrize("value", ["high", ["high"], 3])
    def test_a_tier_effort_that_is_no_mapping_is_refused(self, tmp_path, value):
        with pytest.raises(ManifestError, match=r"host\.tier_effort must be a mapping"):
            _manifest(tmp_path, {"tier_effort": value})

    def test_a_tier_effort_naming_no_tier_is_refused_naming_the_tiers(self, tmp_path):
        with pytest.raises(ManifestError, match=r"host\.tier_effort names 'huge'.*deep"):
            _manifest(tmp_path, {"tier_effort": {"huge": "high"}})

    @pytest.mark.parametrize("value", [3, "", "a\nb", None])
    def test_a_tier_effort_value_of_the_wrong_shape_is_refused(self, tmp_path, value):
        with pytest.raises(ManifestError, match=r"host\.tier_effort\.deep must be one line"):
            _manifest(tmp_path, {"tier_effort": {"deep": value}})

    def test_another_host_key_is_still_refused_naming_both(self, tmp_path):
        with pytest.raises(ManifestError, match=r"host\.effort is not a key") as caught:
            _manifest(tmp_path, {"effort": "high"})
        assert "host.window_effort" in str(caught.value)
        assert "host.tier_effort" in str(caught.value)

    @pytest.mark.parametrize("folder", ["core", "domains", "oracle"])
    def test_no_engine_module_names_a_level(self, folder):
        for path in sorted((SRC / folder).glob("*.py")):
            text = path.read_text(encoding="utf-8")
            assert '"xhigh"' not in text and "'xhigh'" not in text, path


# -- D1: the host's levels and defaults ---------------------------------------------------


class TestTheHostsLevels:
    def test_the_levels_are_the_hosts_ordered_lowest_first(self):
        assert launch.EFFORT_LEVELS == LEVELS
        assert cc.EFFORT_LEVELS is launch.EFFORT_LEVELS
        assert ClaudeCodeHost.EFFORT_LEVELS is launch.EFFORT_LEVELS

    def test_the_defaults_sit_beside_the_window_model(self):
        assert cc.WINDOW_EFFORT == "high"
        assert dict(cc.TIER_EFFORT) == {"deep": "high", "standard": "medium", "light": "medium"}
        assert set(cc.TIER_EFFORT) == set(TIERS)
        assert ClaudeCodeHost.WINDOW_EFFORT == cc.WINDOW_EFFORT
        assert ClaudeCodeHost.TIER_EFFORT is cc.TIER_EFFORT

    @pytest.mark.parametrize("level", LEVELS)
    def test_every_level_is_known(self, level):
        assert launch.require_known_effort(level) == level

    @pytest.mark.parametrize("level", ["", "turbo", "HIGH", "-p", "high high", 3, None])
    def test_any_other_is_refused_naming_the_levels(self, level):
        with pytest.raises(InvariantError, match="low, medium, high, xhigh, max"):
            launch.require_known_effort(level, "host.window_effort")

    def test_the_refusal_names_where_the_level_came_from(self):
        with pytest.raises(InvariantError, match=r"host\.tier_effort\.deep is 'turbo'"):
            launch.require_known_effort("turbo", "host.tier_effort.deep")

    def test_with_no_manifest_the_adapters_levels_apply(self):
        assert cc.window_effort(None) == "high"
        assert [cc.tier_effort(None, tier) for tier in ("deep", "standard", "light")] == [
            "high", "medium", "medium"]
        assert cc.tier_effort(None, None) is None

    def test_the_configured_level_wins(self, tmp_path):
        m = _manifest(tmp_path, {"window_effort": "max", "tier_effort": {"deep": "xhigh"}})
        assert cc.window_effort(m) == "max"
        assert cc.tier_effort(m, "deep") == "xhigh"

    def test_a_tier_the_map_leaves_out_takes_the_adapters_entry(self, tmp_path):
        m = _manifest(tmp_path, {"tier_effort": {"deep": "xhigh"}})
        assert cc.tier_effort(m, "standard") == "medium"
        assert cc.tier_effort(m, "light") == "medium"

    def test_a_configured_window_level_the_host_does_not_know_is_refused(self, tmp_path):
        m = _manifest(tmp_path, {"window_effort": "turbo"})
        with pytest.raises(InvariantError, match=r"host\.window_effort is 'turbo'"):
            cc.window_effort(m)

    def test_the_tier_map_is_unchanged_and_names_no_level(self, tmp_path):
        """D7: the model map stays as it was, with no model pinned by default."""
        m = _manifest(tmp_path, {})
        assert m.get("host.tier_map") == {}
        assert WINDOW_MODEL == "opus"


# -- D4: every window carries --effort ----------------------------------------------------


class TestTheLaunch:
    def test_the_level_follows_the_model_before_the_prompt(self, tmp_path):
        plan = launch.plan_launch("/opt/bin/claude", "x", "go", tmp_path, stage=False,
                                  model=ALLOWED, effort="xhigh")
        assert plan.argv == ("/opt/bin/claude", "--name", "x", "--remote-control", "x",
                             "--model", ALLOWED, "--effort", "xhigh", "go")
        assert "--effort xhigh" in plan.by_hand

    def test_no_level_is_no_flag(self, tmp_path):
        plan = launch.plan_launch("/opt/bin/claude", "x", None, tmp_path, stage=False)
        assert "--effort" not in plan.argv

    def test_a_level_the_host_does_not_know_is_refused_before_a_plan(self, tmp_path):
        with pytest.raises(InvariantError, match="low, medium, high, xhigh, max"):
            launch.plan_launch("/opt/bin/claude", "x", None, tmp_path, stage=False,
                               effort="--dangerously-skip-permissions")

    def test_the_inherited_level_is_still_unset(self, tmp_path):
        assert "CLAUDE_EFFORT" in launch.HOST_MARKERS
        plan = launch.plan_launch("/opt/bin/claude", "x", None, tmp_path, stage=False,
                                  effort="high")
        assert "-u CLAUDE_EFFORT " in plan.shell_line

    def test_the_window_level_resolves_at_the_root(self, tmp_path):
        m = _manifest(tmp_path, {"window_effort": "max"})
        assert cli_main._window_effort(m.root) == "max"
        assert cli_main._window_effort(m.root, " xhigh ") == "xhigh"
        assert cli_main._window_effort(m.root, "  ") == "max"

    def test_with_nothing_configured_the_adapters_level_applies(self, tmp_path):
        m = _manifest(tmp_path, {})
        assert cli_main._window_effort(m.root) == cc.WINDOW_EFFORT

    def test_a_root_whose_configuration_does_not_load_takes_the_adapters(self, tmp_path):
        root = tmp_path / "broken"
        (root / ".claude").mkdir(parents=True)
        (root / ".claude" / "invariant.yaml").write_text("version: 1\nhost: 3\n")
        assert cli_main._window_effort(root) == cc.WINDOW_EFFORT

    def test_a_chosen_or_configured_level_the_host_does_not_know_is_refused(self, tmp_path):
        m = _manifest(tmp_path, {"window_effort": "turbo"})
        with pytest.raises(InvariantError, match=r"host\.window_effort is 'turbo'"):
            cli_main._window_effort(m.root)
        with pytest.raises(InvariantError, match="the chosen effort is 'slow'"):
            cli_main._window_effort(m.root, "slow")


class TestStartSession:
    def test_the_window_runs_at_the_configured_level(
        self, project, capsys, _no_real_terminal_launch, macos_with_claude, successor  # noqa: F811
    ):
        assert main(["oracle", "start-session", "demo", "--json"]) == 0
        out = json.loads(capsys.readouterr().out)
        (plan,) = _no_real_terminal_launch.plans
        assert plan.argv[-4:] == ("--model", WINDOW_MODEL, "--effort", cc.WINDOW_EFFORT)
        assert out["effort"] == cc.WINDOW_EFFORT
        assert out["argv"] == list(plan.argv)

    def test_the_person_may_choose_the_level(
        self, project, capsys, _no_real_terminal_launch, macos_with_claude, successor  # noqa: F811
    ):
        assert main(["oracle", "start-session", "demo", "--effort", "max", "--json"]) == 0
        (plan,) = _no_real_terminal_launch.plans
        assert plan.argv[-2:] == ("--effort", "max")
        assert json.loads(capsys.readouterr().out)["effort"] == "max"

    def test_the_configured_level_is_read_at_the_project(
        self, project, capsys, _no_real_terminal_launch, macos_with_claude, successor  # noqa: F811
    ):
        _configure(project, window_effort="xhigh")
        assert main(["oracle", "start-session", "demo", "--dry-run"]) == 0
        out = capsys.readouterr().out
        assert "at xhigh" in out and "--effort xhigh" in out
        assert _no_real_terminal_launch.plans == []

    def test_a_level_the_host_does_not_know_is_refused_and_nothing_launches(
        self, project, capsys, _no_real_terminal_launch, macos_with_claude, successor  # noqa: F811
    ):
        assert main(["oracle", "start-session", "demo", "--effort", "turbo"]) == 1
        assert "low, medium, high, xhigh, max" in capsys.readouterr().err
        assert _no_real_terminal_launch.plans == []

    def test_the_starter_carries_the_level_and_names_none(self):
        calls = []

        def prepare(key, label, prompt, scanned, model=None, effort=None):
            calls.append((model, effort))
            return {"name": "k-x", "label": "x", "prompt": prompt, "model": model,
                    "effort": effort}

        starter = startsession.Starter(prepare=prepare, launch=lambda p: "")
        starter.prepare_in({}, "k", None, None)
        starter.prepare_in({}, "k", None, None, ALLOWED, "max")
        prepared, why = starter.again({}, "k", "x", "k-x", None, ALLOWED, "max")
        assert why is None and prepared["effort"] == "max"
        assert calls == [(None, None), (ALLOWED, "max"), (ALLOWED, "max")]


# -- D4: every tiered agent carries an effort line ----------------------------------------


@pytest.fixture
def initialised(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    (root / "docs" / "architecture").mkdir(parents=True)
    monkeypatch.chdir(root)
    assert main(["init", "--host-install", "--name", "demo"]) == 0
    return root


def _plan(root: Path) -> dict:
    host = ClaudeCodeHost(root, manifest=Manifest.locate(root))
    return {step.identity: step for step in host.plan_assets(only="agent")}


def _effort_of(text: str) -> str | None:
    return assets.frontmatter(text).get("effort")


class TestTheRender:
    def test_the_line_follows_tools_with_no_model(self):
        assert render_agent(_agent(), effort="high") == (
            "---\nname: a\ndescription: d\ntools: Bash\neffort: high\n---\nBody.\n")

    def test_the_line_follows_the_model_line(self):
        assert render_agent(_agent(), model=ALLOWED, effort="medium") == (
            f"---\nname: a\ndescription: d\ntools: Bash\nmodel: {ALLOWED}\n"
            "effort: medium\n---\nBody.\n")

    def test_no_level_writes_no_line(self):
        assert "effort" not in render_agent(_agent())

    def test_each_tiered_agent_gets_its_tiers_level(self, initialised):
        steps = _plan(initialised)
        assert _effort_of(steps[DEEP].text) == "high"
        assert _effort_of(steps["bug-reproducer"].text) == "high"
        assert _effort_of(steps[STANDARD].text) == "medium"
        assert _effort_of(steps["backlog-curator"].text) == "medium"
        assert assets.frontmatter(steps[DEEP].text).get("model") is None

    def test_the_configured_level_wins_and_a_tier_left_out_takes_the_adapters(
        self, initialised
    ):
        _configure(initialised, tier_effort={"deep": "xhigh"})
        steps = _plan(initialised)
        assert _effort_of(steps[DEEP].text) == "xhigh"
        assert _effort_of(steps[STANDARD].text) == "medium"

    def test_the_operators_tier_picks_the_level(self, initialised):
        path = initialised / ".claude" / "invariant.yaml"
        body = yaml.safe_load(path.read_text(encoding="utf-8"))
        body.setdefault("agents", {})["tiers"] = {STANDARD: "deep"}
        path.write_text(yaml.safe_dump(body), encoding="utf-8")
        assert _effort_of(_plan(initialised)[STANDARD].text) == "high"

    def test_an_agent_with_no_tier_gets_no_line(self):
        host = ClaudeCodeHost(Path("/nowhere"))
        assert host.tier_hint(_agent()).effort is None
        assert "effort" not in host.render(_agent())
        assert host.tier_hint(_agent("tier: light\n")).effort == "medium"

    def test_a_level_the_host_does_not_know_refuses_the_render(self, initialised):
        _configure(initialised, tier_effort={"deep": "turbo"})
        host = ClaudeCodeHost(initialised, manifest=Manifest.locate(initialised))
        with pytest.raises(InvariantError, match=r"host\.tier_effort\.deep is 'turbo'"):
            host.render(host.agent_source(DEEP))
        rows = {label: (ok, detail) for label, ok, detail in host.asset_checks(only="agent")}
        ok, detail = rows[cc.CHECK_AGENTS_CURRENT]
        assert not ok and "low, medium, high, xhigh, max" in detail

    def test_an_install_writes_the_line_under_its_witness(self, initialised):
        assert main(["agents", "install"]) == 0
        installed = (initialised / ".claude" / "agents" / f"{DEEP}.md").read_text("utf-8")
        assert _effort_of(installed) == "high"
        assert assets.marker_digest(installed) == assets.digest_of(
            assets.reconstruct_source(installed))


BASE = "---\nname: a\ndescription: d\ntools: Bash\n---\nBody.\n"
LEVELLED = "---\nname: a\ndescription: d\ntools: Bash\neffort: high\n---\nBody.\n"
RAISED = "---\nname: a\ndescription: d\ntools: Bash\neffort: max\n---\nBody.\n"


def _managed(text: str) -> str:
    return assets.render_managed(text, source_digest="s" * 16, overlay_digest=None)


class TestTheInstalledCopy:
    @pytest.mark.parametrize(("installed", "shipped"),
                             [(BASE, LEVELLED), (LEVELLED, BASE), (LEVELLED, RAISED)],
                             ids=["gained", "lost", "changed"])
    def test_a_copy_differing_only_in_its_level_is_a_moved_hint(self, installed, shipped):
        assert assets.classify(_managed(installed), shipped, tier_hints=True) == (
            assets.TIER_MOVED)

    def test_a_hand_edited_level_breaks_the_witness(self):
        edited = _managed(LEVELLED).replace("effort: high", "effort: max")
        assert assets.classify(edited, LEVELLED, tier_hints=True) == assets.LOCAL

    def test_a_copy_installed_before_the_line_reads_as_current(self, initialised):
        host = ClaudeCodeHost(initialised, manifest=Manifest.locate(initialised))
        target = initialised / ".claude" / "agents" / f"{DEEP}.md"
        source = host.agent_source(DEEP)
        target.write_text(_managed(render_agent(source)), encoding="utf-8")
        copies = {copy.name: copy for copy in host.agent_copies()}
        assert copies[DEEP].state == assets.TIER_MOVED and copies[DEEP].current


# -- D1: doctor ---------------------------------------------------------------------------


class TestDoctor:
    def test_the_row_names_every_level(self, initialised):
        host = ClaudeCodeHost(initialised, manifest=Manifest.locate(initialised))
        label, ok, detail = host.effort_check()
        assert label == cc.CHECK_EFFORT_LEVELS and ok
        assert detail == "windows high; deep high, standard medium, light medium"
        assert cc.CHECK_EFFORT_LEVELS in [row[0] for row in host.verify()]

    def test_it_fails_naming_each_unknown_key_and_the_levels(self, initialised):
        _configure(initialised, window_effort="turbo", tier_effort={"light": "slow"})
        host = ClaudeCodeHost(initialised, manifest=Manifest.locate(initialised))
        _, ok, detail = host.effort_check()
        assert not ok
        assert "host.window_effort is 'turbo'" in detail
        assert "host.tier_effort.light is 'slow'" in detail
        assert "low, medium, high, xhigh, max" in detail

    def test_doctor_reports_it(self, initialised, capsys):
        _configure(initialised, window_effort="turbo")
        main(["--json", "doctor"])
        rows = {r["check"]: r for r in json.loads(capsys.readouterr().out)["checks"]}
        assert rows[cc.CHECK_EFFORT_LEVELS]["ok"] is False


# -- D1: the neutral source ---------------------------------------------------------------


class TestTheNeutralSource:
    def test_a_source_naming_an_effort_is_refused_by_name(self):
        with pytest.raises(AgentSourceError, match="effort: a neutral source never names"):
            _agent("effort: high\n")

    def test_an_overlay_naming_an_effort_is_refused_by_name(self):
        with pytest.raises(OverlayError, match="'effort'"):
            agent_sources.merge(_agent(), "version: 1\neffort: high\noperations: []\n")
