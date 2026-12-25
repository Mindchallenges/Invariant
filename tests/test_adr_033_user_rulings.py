"""ADR-033 increment 5: the user's rulings on the plugins map, and the SDK's semver.

D21, D22, D23 and D24, as DEC_ADR_033_I5 builds them: ``guidelines plugins
essential`` and ``guidelines plugins approve`` at a terminal;
``guidelines.user_rules_ruled`` over the block; ``plugins.<id>.sdk-range``,
``plugins.<id>.approved`` and ``plugins.sdk-semver`` with its compatibility
evidence; ``plugins.flags-only-narrow``.

The deliverable is :class:`TestDeliverable`: an agent's essential or approval
edit without a terminal is refused; one without a new ``ruled`` fails
``user_rules_ruled``; a red compatibility run without a major bump fails, with
one passes and names the plug-ins whose range it leaves; a widened external
capability voids its approval.
"""

from __future__ import annotations

import copy
import dataclasses
import datetime
from pathlib import Path

import pytest
import yaml
from test_adr_032_user_rules import context, edit, gate, git, no_terminal, run, terminal
from test_adr_033_plugin_imports import put
from test_adr_033_removal_proof import a_run
from test_domains import git_project
from test_guidelines_domain import RULESET_REL

from invariant.core import findings, guidelines
from invariant.core.findings import FitnessAnswer, evaluate
from invariant.core.guidelines import EditUnwritable, RulesetError, parse
from invariant.core.rules import all_rules
from invariant.domains.guidelines import EditRefused, GuidelinesDomain

__all__ = ["no_terminal", "terminal"]  # fixtures, imported for pytest

REGISTERED = frozenset(spec.id for spec in all_rules())
RULED = {"by": "owner", "date": "2026-11-24", "reason": "ruled"}
FRESH = {"by": "owner", "date": "2026-11-26", "reason": "the user ruled it today"}
COMPAT = "tests/sdk_compat_test.py"
DAY = datetime.date(2026, 11, 26)


def block(**over) -> dict:
    """``core`` and ``extra`` in the repository, each ranging over SDK 1, and
    the external ``ext`` declaring and approved for ``network``."""
    body = {
        "owner": "user",
        "severity": "blocker",
        "evidence": "imports",
        "host": {
            "composition_root": ["src/app/main.py"],
            "sdk": {"surface": ["src/sdk/**"], "version": "1.2.0", "compat_test": COMPAT},
            "ports": {"flags": ["src/sdk/flags.py"]},
        },
        "kit": {"tests": ["test_*.py"]},
        "capabilities": ["network", "storage", "camera"],
        "removal_test": {"selector": "tests/removal.py::{mode}::{plugin}"},
        "map": [
            {
                "id": "core", "title": "Core", "root": "src/features/core",
                "paths": ["src/features/core/**"], "entry": ["src/features/core/plugin.py"],
                "sdk": ">=1.0.0 <2.0.0",
            },
            {
                "id": "extra", "title": "Extra", "root": "src/features/extra",
                "paths": ["src/features/extra/**"], "entry": ["src/features/extra/plugin.py"],
                "sdk": "^1.0.0", "requires": ["core"],
            },
            {
                "id": "ext", "title": "External",
                "source": {"package": "example-ext", "version": ">=1.0.0"},
                "sdk": ">=1.0.0", "capabilities": ["network"],
                "approved": {"capabilities": ["network"], "ruled": RULED},
            },
        ],
    }
    body.update(over)
    return body


class _Plain(yaml.SafeDumper):
    """Writes a ruling shared by two entries twice, as a person would, never
    as an anchor and an alias."""

    def ignore_aliases(self, data) -> bool:
        return True


def ruleset_text(plugins: dict | None, *, rules: list | None = None) -> str:
    body: dict = {"version": 3, "sections": [], "rules": rules or []}
    if plugins is not None:
        body["plugins"] = plugins
    return yaml.dump(body, Dumper=_Plain, sort_keys=False)


def load(plugins: dict | None = None, **kwargs) -> guidelines.Ruleset:
    kwargs.setdefault("engines", {"imports", "mask"})
    kwargs.setdefault("sources", ("**/*.py",))
    kwargs.setdefault("location", RULESET_REL)
    return parse(ruleset_text(block() if plugins is None else plugins),
                 registered=REGISTERED, **kwargs)


def entry(body: dict, plugin_id: str) -> dict:
    return next(p for p in body["map"] if p["id"] == plugin_id)


def with_entry(plugin_id: str, **keys) -> dict:
    body = block()
    entry(body, plugin_id).update(keys)
    return body


def reads(**more) -> dict:
    values = {"read": lambda rel: None, "mask": lambda *a: None,
              "references": lambda rel: [], "tree_files": list}
    values.update(more)
    return values


def ids(ruleset: guidelines.Ruleset) -> set[str]:
    return {rule.id for rule in ruleset.rules}


# -- the line edit (DEC_ADR_033_I5) ------------------------------------------------------


HAND_WRITTEN = """\
# The project's ruleset; every edit keeps this comment.
version: 3
sections: []
rules: []
plugins:
  owner: user
  capabilities: [network, camera]
  map:
    - id: core
      title: Core
      root: src/features/core
      paths: ["src/features/core/**"]  # the core feature
    - id: ext
      title: External
      source: {package: example-ext, version: ">=1.0.0"}
      capabilities: [network]
      approved:
        capabilities: [network]
        ruled: {by: owner, date: "2026-11-24", reason: ruled}
"""


class TestTheLineEdit:
    def test_it_appends_essential_to_an_entry_keeping_every_other_byte(self):
        value = {"reason": "the host starts with it", "ruled": FRESH}
        edited = guidelines.set_plugin_ruling(HAND_WRITTEN, "core", "essential", value)
        assert edited.text.startswith("# The project's ruleset; every edit keeps this comment.\n")
        assert "# the core feature" in edited.text
        data = yaml.safe_load(edited.text)
        assert data["plugins"]["map"][0]["essential"] == value
        assert data["plugins"]["map"][1] == yaml.safe_load(HAND_WRITTEN)["plugins"]["map"][1]
        assert "essential:" in edited.entry and "ruled:" in edited.entry

    def test_it_replaces_an_entry_s_older_value(self):
        value = {"capabilities": ["network", "camera"], "ruled": FRESH}
        edited = guidelines.set_plugin_ruling(HAND_WRITTEN, "ext", "approved", value)
        data = yaml.safe_load(edited.text)
        assert data["plugins"]["map"][1]["approved"] == value
        assert edited.text.count("approved:") == 1

    def test_a_map_written_in_flow_style_is_not_edited_in_place(self):
        flow = HAND_WRITTEN.split("  map:\n")[0] + "  map: [{id: core, title: Core, " \
            "root: src/c, paths: [src/c/**]}]\n"
        with pytest.raises(EditUnwritable) as raised:
            guidelines.set_plugin_ruling(flow, "core", "essential", {"reason": "r", "ruled": FRESH})
        assert "essential:" in raised.value.entry

    def test_an_entry_written_in_flow_style_is_not_edited_in_place(self):
        flow = HAND_WRITTEN.replace(
            "    - id: core\n      title: Core\n      root: src/features/core\n"
            "      paths: [\"src/features/core/**\"]  # the core feature\n",
            "    - {id: core, title: Core, root: src/c, paths: [src/c/**]}\n",
        )
        with pytest.raises(EditUnwritable):
            guidelines.set_plugin_ruling(flow, "core", "essential", {"reason": "r", "ruled": FRESH})

    def test_a_value_written_inline_is_replaced_whole(self):
        inline = HAND_WRITTEN.replace(
            "      approved:\n        capabilities: [network]\n"
            "        ruled: {by: owner, date: \"2026-11-24\", reason: ruled}\n",
            "      approved: {capabilities: [network], ruled: {by: o, date: '2026-11-24', "
            "reason: r}}\n",
        )
        value = {"capabilities": ["network"], "ruled": FRESH}
        edited = guidelines.set_plugin_ruling(inline, "ext", "approved", value)
        assert yaml.safe_load(edited.text)["plugins"]["map"][1]["approved"] == value

    def test_no_plugins_block_or_no_such_plugin_is_refused(self):
        with pytest.raises(RulesetError):
            guidelines.set_plugin_ruling("version: 3\nrules: []\n", "core", "essential", {})
        with pytest.raises(RulesetError):
            guidelines.set_plugin_ruling(HAND_WRITTEN, "nope", "essential", {})


# -- the two commands at a terminal (D21, D23) ------------------------------------------


TREE = {
    "src/sdk/__init__.py": "x = 1\n",
    "src/sdk/flags.py": "x = 1\n",
    "src/app/main.py": "x = 1\n",
    "src/features/core/plugin.py": "x = 1\n",
    "src/features/core/test_core.py": "x = 1\n",
    "src/features/extra/plugin.py": "x = 1\n",
    "src/features/extra/test_extra.py": "x = 1\n",
    "docs/notes.md": "notes\n",
}


@pytest.fixture
def project(tmp_path) -> Path:
    """A committed tree carrying the toy map, on a work branch."""
    root = tmp_path / "proj"
    put(root, RULESET_REL, ruleset_text(block()))
    for rel, text in TREE.items():
        put(root, rel, text)
    git_project(root, {"version": 1, "project": {"name": "demo", "ecosystems": ["python"]},
                       "guidelines": {"ruleset": RULESET_REL}})
    git(root, "checkout", "-q", "-b", "work")
    return root


def on_disk(root: Path) -> dict:
    return yaml.safe_load((root / RULESET_REL).read_text())["plugins"]


class TestEssential:
    def test_confirmed_it_writes_the_ruling(self, project, capsys, terminal, monkeypatch):
        monkeypatch.chdir(project)
        asked = terminal("y")
        code, text = run(capsys, "guidelines", "plugins", "essential", "core",
                         "--reason", "the host starts with it", "--by", "owner")
        assert code == 0, text
        assert asked and "essential" in asked[0]
        written = entry(on_disk(project), "core")["essential"]
        assert written["reason"] == "the host starts with it"
        assert written["ruled"]["by"] == "owner"
        assert written["ruled"]["reason"] == "the host starts with it"
        assert load(on_disk(project)).plugins.by_id("core").essential is not None

    def test_it_refuses_without_a_terminal(self, project, capsys, no_terminal, monkeypatch):
        monkeypatch.chdir(project)
        before = (project / RULESET_REL).read_text()
        code, text = run(capsys, "guidelines", "plugins", "essential", "core",
                         "--reason", "r", "--by", "o")
        assert code == 1 and "terminal" in text
        assert (project / RULESET_REL).read_text() == before

    def test_json_refuses_even_at_a_terminal(self, project, capsys, terminal, monkeypatch):
        monkeypatch.chdir(project)
        terminal("y")
        before = (project / RULESET_REL).read_text()
        code, _text = run(capsys, "guidelines", "plugins", "essential", "core",
                          "--reason", "r", "--by", "o", "--json")
        assert code == 1 and (project / RULESET_REL).read_text() == before

    def test_a_plugin_with_entitlements_is_refused(self, project):
        body = with_entry("core", entitlements=["core.use"], runtime_only=True)
        put(project, RULESET_REL, ruleset_text(body))
        with pytest.raises(EditRefused, match="entitlement"):
            GuidelinesDomain(context(project)).plan_essential(
                "core", by="o", reason="r", today=DAY)

    def test_an_unknown_plugin_is_refused(self, project):
        with pytest.raises(EditRefused, match="no plug-in"):
            GuidelinesDomain(context(project)).plan_essential(
                "nope", by="o", reason="r", today=DAY)

    def test_no_plugins_block_is_refused(self, project):
        put(project, RULESET_REL, ruleset_text(None))
        with pytest.raises(EditRefused, match="no plugins block"):
            GuidelinesDomain(context(project)).plan_essential(
                "core", by="o", reason="r", today=DAY)

    def test_the_same_reason_again_is_nothing_to_record(self, project):
        put(project, RULESET_REL, ruleset_text(
            with_entry("core", essential={"reason": "r", "ruled": RULED})))
        with pytest.raises(EditRefused, match="already"):
            GuidelinesDomain(context(project)).plan_essential(
                "core", by="o", reason="r", today=DAY)

    def test_a_new_reason_replaces_the_old_one(self, project):
        put(project, RULESET_REL, ruleset_text(
            with_entry("core", essential={"reason": "r", "ruled": RULED})))
        domain = GuidelinesDomain(context(project))
        domain.write_edit(domain.plan_essential("core", by="o", reason="better", today=DAY))
        written = entry(on_disk(project), "core")["essential"]
        assert written["reason"] == "better" and written["ruled"]["date"] == DAY.isoformat()

    def test_a_profile_leaving_it_out_is_named_by_the_validation(self, project):
        body = block(build_profiles=[{"id": "lite", "plugins": ["ext"]}])
        put(project, RULESET_REL, ruleset_text(body))
        with pytest.raises(EditRefused, match="lite"):
            GuidelinesDomain(context(project)).plan_essential(
                "core", by="o", reason="r", today=DAY)

    def test_a_plugins_block_written_inline_is_refused_naming_the_hand_edit(self, project):
        put(project, RULESET_REL, (
            "version: 3\nsections: []\nrules: []\nplugins: {capabilities: [], map: "
            "[{id: core, title: Core, root: src/features/core, paths: [src/features/core/**]}]}\n"
        ))
        with pytest.raises(EditRefused, match="by hand"):
            GuidelinesDomain(context(project)).plan_essential(
                "core", by="o", reason="r", today=DAY)

    def test_words_are_needed(self, project):
        with pytest.raises(EditRefused, match="--by"):
            GuidelinesDomain(context(project)).plan_essential(
                "core", by=" ", reason="r", today=DAY)

    def test_a_flow_style_map_prints_the_entry_to_add_by_hand(
        self, project, capsys, terminal, monkeypatch
    ):
        flow = ("version: 3\nsections: []\nrules: []\nplugins:\n  capabilities: []\n"
                "  map: [{id: core, title: Core, root: src/features/core, "
                "paths: [src/features/core/**]}]\n")
        put(project, RULESET_REL, flow)
        monkeypatch.chdir(project)
        terminal("y")
        code, text = run(capsys, "guidelines", "plugins", "essential", "core",
                         "--reason", "r", "--by", "o")
        assert code == 1 and "by hand" in text and "essential:" in text
        assert (project / RULESET_REL).read_text() == flow


class TestApprove:
    def widened(self) -> dict:
        return with_entry("ext", capabilities=["network", "camera"])

    def test_confirmed_it_approves_the_declared_capabilities(
        self, project, capsys, terminal, monkeypatch
    ):
        put(project, RULESET_REL, ruleset_text(self.widened()))
        monkeypatch.chdir(project)
        terminal("y")
        code, text = run(capsys, "guidelines", "plugins", "approve", "ext",
                         "--by", "owner", "--reason", "the camera is for scanning")
        assert code == 0, text
        approved = entry(on_disk(project), "ext")["approved"]
        assert approved["capabilities"] == ["network", "camera"]
        assert approved["ruled"]["reason"] == "the camera is for scanning"

    def test_it_refuses_without_a_terminal(self, project, capsys, no_terminal, monkeypatch):
        put(project, RULESET_REL, ruleset_text(self.widened()))
        monkeypatch.chdir(project)
        before = (project / RULESET_REL).read_text()
        code, text = run(capsys, "guidelines", "plugins", "approve", "ext",
                         "--by", "o", "--reason", "r")
        assert code == 1 and "terminal" in text
        assert (project / RULESET_REL).read_text() == before

    def test_declined_writes_nothing(self, project, capsys, terminal, monkeypatch):
        put(project, RULESET_REL, ruleset_text(self.widened()))
        monkeypatch.chdir(project)
        before = (project / RULESET_REL).read_text()
        terminal("n")
        code, _text = run(capsys, "guidelines", "plugins", "approve", "ext",
                          "--by", "o", "--reason", "r")
        assert code == 1 and (project / RULESET_REL).read_text() == before

    def test_an_in_repo_plugin_is_refused(self, project):
        with pytest.raises(EditRefused, match="external"):
            GuidelinesDomain(context(project)).plan_approve(
                "core", by="o", reason="r", today=DAY)

    def test_an_approval_covering_exactly_its_capabilities_is_nothing_to_record(self, project):
        with pytest.raises(EditRefused, match="already"):
            GuidelinesDomain(context(project)).plan_approve(
                "ext", by="o", reason="r", today=DAY)

    def test_an_unapproved_plugin_gets_its_first_approval(self, project):
        body = block()
        del entry(body, "ext")["approved"]
        put(project, RULESET_REL, ruleset_text(body))
        domain = GuidelinesDomain(context(project))
        planned = domain.plan_approve("ext", by="o", reason="r", today=DAY)
        assert "approve ext" in planned.what
        domain.write_edit(planned)
        assert entry(on_disk(project), "ext")["approved"]["capabilities"] == ["network"]

    def test_a_ruleset_that_does_not_load_is_refused(self, project):
        put(project, RULESET_REL, "version: 3\nrules: [\n")
        with pytest.raises(EditRefused):
            GuidelinesDomain(context(project)).plan_approve(
                "ext", by="o", reason="r", today=DAY)


class TestTheHook:
    """An agent's hand edit of either ruling is denied before it lands."""

    def test_an_agents_edit_marking_a_plugin_essential_is_refused(self, project):
        path = project / RULESET_REL
        old = "    sdk: '>=1.0.0 <2.0.0'\n"
        assert old in path.read_text()
        new = old + ("    essential:\n      reason: r\n"
                     "      ruled: {by: owner, date: '2026-11-26', reason: r}\n")
        judged = gate(context(project, payload=edit(path, old, new)), "config.rulings_by_user")
        assert judged.blocks

    def test_an_agents_edit_of_an_approval_s_ruling_is_refused(self, project):
        path = project / RULESET_REL
        judged = gate(context(project, payload=edit(
            path, "reason: ruled", "reason: the agent approved it")), "config.rulings_by_user")
        assert judged.blocks


# -- user_rules_ruled over the block (D21, D23, D6) -------------------------------------


def unruled(before: dict | None, after: dict | None) -> tuple[str, ...]:
    return guidelines.unruled_changes(
        load(before) if before is not None else None,
        parse(ruleset_text(after), registered=REGISTERED, engines={"imports", "mask"},
              sources=("**/*.py",), location=RULESET_REL),
    )


class TestUnruledOverTheBlock:
    def test_an_unchanged_block_needs_nothing(self):
        assert unruled(block(), block()) == ()

    def test_an_essential_added_with_a_ruling_the_base_held_fails(self):
        after = with_entry("core", essential={"reason": "r", "ruled": RULED})
        (found,) = unruled(block(), after)
        assert "core" in found and "essential" in found

    def test_an_essential_added_with_a_new_ruling_passes(self):
        after = with_entry("core", essential={"reason": "r", "ruled": FRESH})
        assert unruled(block(), after) == ()

    def test_an_essential_reason_changed_without_a_new_ruling_fails(self):
        before = with_entry("core", essential={"reason": "r", "ruled": FRESH})
        after = with_entry("core", essential={"reason": "other", "ruled": FRESH})
        (found,) = unruled(before, after)
        assert "core" in found and "essential" in found

    def test_an_essential_removed_needs_nothing(self):
        before = with_entry("core", essential={"reason": "r", "ruled": FRESH})
        assert unruled(before, block()) == ()

    def test_an_approval_widened_without_a_new_ruling_fails(self):
        after = with_entry("ext", capabilities=["network", "camera"],
                           approved={"capabilities": ["network", "camera"], "ruled": RULED})
        (found,) = unruled(block(), after)
        assert "ext" in found and "approv" in found

    def test_an_approval_with_a_new_ruling_passes(self):
        after = with_entry("ext", capabilities=["network", "camera"],
                           approved={"capabilities": ["network", "camera"], "ruled": FRESH})
        assert unruled(block(), after) == ()

    def test_a_kit_skip_part_added_without_a_new_ruling_fails(self):
        before = with_entry("core", ruled=RULED)
        after = with_entry("core", ruled=RULED, kit_skip=["tests"])
        (found,) = unruled(before, after)
        assert "core" in found and "kit_skip" in found

    def test_a_new_plugin_with_a_kit_skip_and_its_own_new_ruling_passes(self):
        after = block()
        after["map"].append({"id": "more", "title": "More", "root": "src/features/more",
                             "paths": ["src/features/more/**"], "sdk": "^1.0.0",
                             "kit_skip": ["tests"], "ruled": FRESH})
        assert unruled(block(), after) == ()

    def test_adding_or_removing_a_plugin_needs_nothing(self):
        fewer = block()
        fewer["map"] = [p for p in fewer["map"] if p["id"] != "extra"]
        assert unruled(block(), fewer) == ()
        assert unruled(fewer, block()) == ()

    @pytest.mark.parametrize(("change", "said"), [
        (lambda b: b.update(severity="warn"), "lowered"),
        (lambda b: b.update(owner="project"), "the project's"),
        (lambda b: b.update(evidence="judgement"), "evidence"),
        (lambda b: b["host"]["sdk"].update(compat_test=None), "compat_test"),
        (lambda b: b.update(kit={}), "kit part tests"),
        (lambda b: b.update(namespaces=[]), "namespace settings"),
        (lambda b: b.update(capability_surfaces={"camera": ["src/sdk/cam/a.py"]}),
         "capability surface camera"),
        (lambda b: b.update(capability_surfaces={}), "capability surface network"),
        (lambda b: b["registries"]["presence"].update(path=None, entry=None),
         "presence registry"),
    ])
    def test_a_user_block_narrowed_without_its_ruling_fails(self, change, said):
        before = self.rich()
        after = copy.deepcopy(before)
        change(after)
        (found,) = unruled(before, after)
        assert found.startswith("the plugins block:") and said in found
        after["ruled"] = FRESH
        assert unruled(before, after) == ()

    def test_a_projects_block_narrowed_needs_nothing(self):
        before = block(owner="project")
        assert unruled(before, block(owner="project", severity="warn")) == ()

    def test_the_block_removed_fails(self):
        (found,) = unruled(block(), None)
        assert "the plugins block" in found and "removed" in found

    def test_a_block_new_in_the_change_holds_no_ruling_to_copy(self):
        no_block = parse(ruleset_text(None), registered=REGISTERED)
        after = load(with_entry("core", essential={"reason": "r", "ruled": RULED}))
        assert guidelines.unruled_changes(no_block, after) == ()

    def test_raising_the_severity_needs_nothing(self):
        assert unruled(block(severity="warn"), block()) == ()

    def rich(self) -> dict:
        return block(
            namespaces=[{"kind": "settings", "in": ["settings/**"],
                         "key": r"key: (?P<key>\S+)"}],
            capability_surfaces={"network": ["src/sdk/net/**"],
                                 "camera": ["src/sdk/cam/**", "src/sdk/cam/a.py"]},
            registries={"presence": {"path": "src/app/registry.py",
                                     "entry": r"'(?P<id>[a-z-]+)'"}},
        )


class TestTheGateReadsTheBlock:
    RULE = "guidelines.user_rules_ruled"

    def test_an_essential_with_a_copied_ruling_fails_the_gate(self, project):
        put(project, RULESET_REL, ruleset_text(
            with_entry("core", essential={"reason": "r", "ruled": RULED})))
        verdict = gate(context(project), self.RULE).verdict
        assert not verdict.ok and "core" in verdict.message
        assert "asks the user, and writes the ruling with it" in verdict.fixes[0]

    def test_an_essential_the_user_recorded_passes(self, project, capsys, terminal, monkeypatch):
        monkeypatch.chdir(project)
        terminal("y")
        run(capsys, "guidelines", "plugins", "essential", "core", "--reason", "r", "--by", "o")
        assert gate(context(project), self.RULE).verdict.ok


# -- the derived rules (D22, D23, D24) ---------------------------------------------------


class TestSdkRange:
    def test_one_rule_per_plugin_where_the_sdk_has_a_version(self):
        assert {"plugins.core.sdk-range", "plugins.extra.sdk-range",
                "plugins.ext.sdk-range"} <= ids(load())

    def test_none_without_a_version_and_the_load_says_so(self):
        body = block()
        body["host"]["sdk"] = {"surface": ["src/sdk/**"]}
        ruleset = load(body)
        assert not any(i.endswith(".sdk-range") for i in ids(ruleset))
        assert any("host.sdk.version is not set" in note for note in ruleset.notes)

    def test_a_range_admitting_the_version_is_clean(self):
        rule = load().by_id("plugins.core.sdk-range")
        assert rule.check.kind == "ranged"
        assert evaluate([rule], ["src/features/core/plugin.py"], **reads()).findings == ()

    def test_no_range_is_one_finding_at_the_root(self):
        body = block()
        del entry(body, "core")["sdk"]
        rule = load(body).by_id("plugins.core.sdk-range")
        (found,) = evaluate([rule], ["src/features/core/plugin.py"], **reads()).findings
        assert (found.status, found.path) == ("new", "src/features/core")
        assert "declares no sdk range" in found.note
        assert found.fingerprint == findings.fingerprint(rule.id, "unranged", "src/features/core")

    def test_a_range_excluding_the_version_names_both(self):
        body = block()
        body["host"]["sdk"]["version"] = "2.0.0"
        rule = load(body).by_id("plugins.core.sdk-range")
        (found,) = evaluate([rule], [RULESET_REL], **reads()).findings
        assert ">=1.0.0 <2.0.0" in found.note and "2.0.0" in found.note
        assert found.fingerprint == findings.fingerprint(
            rule.id, "excluded", "src/features/core", "2.0.0")

    def test_an_external_plugins_finding_sits_at_the_ruleset(self):
        body = block()
        del entry(body, "ext")["sdk"]
        rule = load(body).by_id("plugins.ext.sdk-range")
        (found,) = evaluate([rule], [RULESET_REL], **reads()).findings
        assert found.path == RULESET_REL

    def test_it_is_asked_only_when_the_change_touches_the_plugin_or_the_ruleset(self):
        body = block()
        del entry(body, "core")["sdk"]
        rule = load(body).by_id("plugins.core.sdk-range")
        assert evaluate([rule], ["src/app/main.py"], **reads()).findings == ()

    def test_it_is_baselined_and_says_its_check(self):
        rule = load().by_id("plugins.core.sdk-range")
        assert guidelines.baselined(rule)
        page = guidelines.render_checklist(load(), "markdown", source="r.yaml")
        assert "ranged:" in page

    def test_a_written_ranged_check_is_refused(self):
        rule = {"id": "demo.rule", "section": "demo", "title": "T", "statement": "S",
                "severity": "blocker", "phases": ["review"], "applies_to": ["src/**"],
                "check": {"kind": "ranged"}}
        text = yaml.safe_dump({"version": 3, "sections": [{"id": "demo", "title": "D"}],
                               "rules": [rule]})
        with pytest.raises(RulesetError, match="unknown check kind 'ranged'"):
            parse(text, registered=REGISTERED)


class TestApproved:
    def test_one_rule_per_external_plugin(self):
        names = ids(load())
        assert "plugins.ext.approved" in names
        assert "plugins.core.approved" not in names

    def test_an_approval_covering_every_capability_is_clean(self):
        rule = load().by_id("plugins.ext.approved")
        assert rule.check.kind == "approved"
        assert evaluate([rule], [RULESET_REL], **reads()).findings == ()

    def test_no_approval_is_a_finding(self):
        body = block()
        del entry(body, "ext")["approved"]
        rule = load(body).by_id("plugins.ext.approved")
        (found,) = evaluate([rule], [RULESET_REL], **reads()).findings
        assert found.path == RULESET_REL and "network" in found.note
        assert "not approved" in found.note

    def test_no_capability_declared_needs_no_approval(self):
        body = block()
        del entry(body, "ext")["approved"]
        entry(body, "ext")["capabilities"] = []
        rule = load(body).by_id("plugins.ext.approved")
        assert evaluate([rule], [RULESET_REL], **reads()).findings == ()

    def test_it_is_baselined_and_says_its_check(self):
        rule = load().by_id("plugins.ext.approved")
        assert guidelines.baselined(rule)
        assert "approved:" in guidelines.render_checklist(load(), "markdown", source="r.yaml")


class TestSdkSemver:
    def test_with_a_compat_test_it_is_the_semver_kind_over_the_surface(self):
        rule = load().by_id("plugins.sdk-semver")
        assert (rule.check.kind, rule.check.test) == ("semver", COMPAT)
        assert rule.applies_to == ("src/sdk/**",)
        assert not guidelines.baselined(rule)

    def test_without_one_it_is_a_judgement_naming_the_surface_diff(self):
        body = block()
        body["host"]["sdk"]["compat_test"] = None
        rule = load(body).by_id("plugins.sdk-semver")
        assert rule.check.kind == "judgement"
        assert "surface" in rule.statement and "version" in rule.statement

    def test_none_without_an_sdk_surface(self):
        body = block()
        body["host"]["sdk"] = {"version": "1.0.0"}
        assert "plugins.sdk-semver" not in ids(load(body))

    def test_a_compat_test_without_a_version_is_refused(self):
        body = block()
        body["host"]["sdk"]["version"] = None
        with pytest.raises(RulesetError, match="compat_test needs"):
            load(body)

    def test_its_check_is_rendered(self):
        page = guidelines.render_checklist(load(), "markdown", source="r.yaml")
        assert "semver:" in page and COMPAT in page

    def test_a_written_semver_check_is_refused(self):
        rule = {"id": "demo.rule", "section": "demo", "title": "T", "statement": "S",
                "severity": "blocker", "phases": ["review"], "applies_to": ["src/**"],
                "check": {"kind": "semver"}}
        text = yaml.safe_dump({"version": 3, "sections": [{"id": "demo", "title": "D"}],
                               "rules": [rule]})
        with pytest.raises(RulesetError, match="unknown check kind 'semver'"):
            parse(text, registered=REGISTERED)


def judged_semver(outcome: str, base: findings.BaseVersion, *, version: str = "1.2.0",
                  files=("src/sdk/__init__.py",)):
    body = block()
    body["host"]["sdk"]["version"] = version
    rule = load(body).by_id("plugins.sdk-semver")
    asked: list[str] = []

    def fitness(selector: str) -> FitnessAnswer:
        asked.append(selector)
        return FitnessAnswer(outcome, f"the test {selector} said {outcome}")

    result = evaluate([rule], list(files), **reads(), fitness=fitness, sdk_base=lambda: base)
    return result.findings, asked


class TestTheSemverEvaluation:
    def test_a_passing_run_is_clean(self):
        found, asked = judged_semver("pass", findings.BaseVersion(guidelines.semver("1.2.0")))
        assert found == () and asked == [COMPAT]

    def test_a_red_run_without_a_major_bump_fails_naming_both_versions(self):
        found, _asked = judged_semver("fail", findings.BaseVersion(guidelines.semver("1.1.0")))
        (finding,) = found
        assert finding.status == "new" and finding.target == COMPAT
        assert "did not rise a major version" in finding.note
        assert "1.1.0" in finding.note and "1.2.0" in finding.note

    def test_a_red_run_with_a_major_bump_is_clean(self):
        found, _asked = judged_semver("fail", findings.BaseVersion(guidelines.semver("1.2.0")),
                                      version="2.0.0")
        assert found == ()

    def test_major_zero_needs_its_major_number_to_rise(self):
        found, _asked = judged_semver("fail", findings.BaseVersion(guidelines.semver("0.3.0")),
                                      version="0.4.0")
        assert len(found) == 1

    def test_no_base_version_is_no_rise(self):
        (finding,) = judged_semver("fail", findings.BaseVersion(None))[0]
        assert "no version" in finding.note

    def test_an_unreadable_base_is_unanswerable(self):
        (finding,) = judged_semver("fail", findings.BaseVersion(None, "the base cannot be read"))[0]
        assert finding.status == "unanswerable" and "cannot be read" in finding.note

    def test_no_run_is_unanswerable_with_the_line_that_records_one(self):
        (finding,) = judged_semver("unanswerable", findings.BaseVersion(guidelines.semver("1.2.0")))[0]
        assert finding.status == "unanswerable"
        assert f"invariant pipeline test --selector {COMPAT}" in finding.fix

    def test_a_change_off_the_surface_asks_nothing(self):
        found, asked = judged_semver("fail", findings.BaseVersion(None), files=("src/app/main.py",))
        assert found == () and asked == []

    def test_without_the_readers_it_is_not_evaluated(self):
        rule = load().by_id("plugins.sdk-semver")
        result = evaluate([rule], ["src/sdk/__init__.py"], **reads())
        assert result.findings == () and result.rules == 0

    def test_an_excepted_surface_file_is_named_and_not_asked(self):
        body = block()
        rule = load(body).by_id("plugins.sdk-semver")
        excepted = guidelines.GuidelineException(path="src/sdk/**", reason="legacy")
        rule = dataclasses.replace(rule, exceptions=(excepted,))
        asked: list[str] = []
        result = evaluate([rule], ["src/sdk/__init__.py"], **reads(),
                          fitness=lambda s: asked.append(s) or FitnessAnswer("fail"),
                          sdk_base=lambda: findings.BaseVersion(None))
        (finding,) = result.findings
        assert finding.status == "excepted" and asked == []


class TestFlagsOnlyNarrow:
    def test_derived_as_a_judgement_where_the_flag_port_is_named(self):
        rule = load().by_id("plugins.flags-only-narrow")
        assert rule.check.kind == "judgement" and rule.check.verdict_scope == "diff"
        assert rule.phases == ("design", "review")
        assert rule.applies_to == ("**/*.py",)
        assert [c.mechanical for c in rule.check.not_applicable_when] == ["no_executable_change"]
        assert "never" in rule.statement and rule.owner == "user"

    def test_not_derived_without_a_flag_port(self):
        body = block()
        body["host"]["ports"] = {}
        assert "plugins.flags-only-narrow" not in ids(load(body))

    def test_its_severity_is_the_blocks(self):
        assert load(block(severity="warn")).by_id("plugins.flags-only-narrow").severity == "warn"


class TestTheRulesPage:
    def test_the_plugin_map_names_the_compat_test_the_flag_port_and_each_range(self):
        page = guidelines.render_checklist(load(), "markdown", source="r.yaml")
        assert f"compat test `{COMPAT}`" in page
        assert "Flag port: `src/sdk/flags.py`" in page
        assert "sdk `>=1.0.0 <2.0.0`" in page
        assert "approved `network`" in page


# -- the deliverable --------------------------------------------------------------------


def mechanical(root: Path, runs=()):
    pipe = {"methodology": "tdd", "state": "committed", "evidence": {"test_runs": list(runs)}}
    return gate(context(root, pipe=pipe), "guidelines.mechanical_clean")


def commit(root: Path, message: str) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)


class TestDeliverable:
    def test_an_agents_essential_or_approval_edit_without_a_terminal_is_refused(
        self, project, capsys, no_terminal, monkeypatch
    ):
        put(project, RULESET_REL, ruleset_text(with_entry("ext", capabilities=["network",
                                                                               "camera"])))
        monkeypatch.chdir(project)
        before = (project / RULESET_REL).read_text()
        for argv in (("essential", "core", "--reason", "r", "--by", "o"),
                     ("approve", "ext", "--reason", "r", "--by", "o")):
            code, text = run(capsys, "guidelines", "plugins", *argv)
            assert code == 1 and "terminal" in text
        assert (project / RULESET_REL).read_text() == before

    def test_one_without_a_new_ruled_fails_user_rules_ruled(self, project):
        put(project, RULESET_REL, ruleset_text(with_entry(
            "ext", capabilities=["network", "camera"],
            approved={"capabilities": ["network", "camera"], "ruled": RULED})))
        verdict = gate(context(project), "guidelines.user_rules_ruled").verdict
        assert not verdict.ok and "ext" in verdict.message

    def test_a_red_compat_run_without_a_major_bump_fails(self, project):
        put(project, "src/sdk/__init__.py", "x = 2\n")
        commit(project, "break the surface")
        result = mechanical(project, [a_run(project, COMPAT, passed=False)])
        assert not result.verdict.ok
        assert "plugins.sdk-semver" in result.verdict.message
        (found,) = result.verdict.findings
        assert "did not rise a major version" in found["note"]
        assert "is at 1.2.0" in found["note"]

    def test_with_a_major_bump_it_passes_and_names_the_plugins_it_leaves(self, project):
        body = block()
        body["host"]["sdk"]["version"] = "2.0.0"
        entry(body, "core")["sdk"] = ">=1.0.0"
        put(project, RULESET_REL, ruleset_text(body))
        put(project, "src/sdk/__init__.py", "x = 2\n")
        commit(project, "break the surface, with a major bump")
        verdict = mechanical(project, [a_run(project, COMPAT, passed=False)]).verdict
        assert "plugins.sdk-semver" not in verdict.message
        assert "plugins.extra.sdk-range" in verdict.message
        assert "plugins.core.sdk-range" not in verdict.message
        assert "plugins.ext.sdk-range" not in verdict.message

    def test_a_base_that_cannot_be_read_leaves_a_red_run_unanswerable(self, project):
        put(project, "src/sdk/__init__.py", "x = 2\n")
        commit(project, "break the surface")
        pipe = {"methodology": "tdd", "state": "committed",
                "evidence": {"test_runs": [a_run(project, COMPAT, passed=False)]}}
        ctx = context(project, pipe=pipe)
        ctx.session["base"] = "no-such-branch"
        ctx.session["files"] = ["src/sdk/__init__.py"]
        verdict = gate(ctx, "guidelines.mechanical_clean").verdict
        (found,) = [f for f in verdict.findings if f["rule"] == "plugins.sdk-semver"]
        assert found["finding"] == "unanswerable" and "cannot be told" in found["note"]

    def test_a_widened_external_capability_voids_its_approval(self, project):
        put(project, RULESET_REL, ruleset_text(with_entry("ext", capabilities=["network",
                                                                               "camera"])))
        commit(project, "widen ext")
        verdict = mechanical(project).verdict
        assert not verdict.ok and "plugins.ext.approved" in verdict.message
        (found,) = [f for f in verdict.findings if f["rule"] == "plugins.ext.approved"]
        assert "camera" in found["note"] and "network" not in found["note"].split("(")[0]
