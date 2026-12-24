"""ADR-033 increment 7: invariant adopts the plug-in rule (DEC_ADR_033_I7).

The plugins block is merged into a project's ruleset, never typed by hand, as
DEC_ADR_032_I1B merged the layer map: ``core/guidelines.merge_defaults``
takes a ``plugins`` fill of the keys the defaults' block writes empty, writes
the map as block entries and every other value in flow style on its line,
keeps the origin the shipped block's digest, and refuses a result that does
not read back. ``GuidelinesDomain.merge_defaults`` passes the fill through.

This repository's map is one plug-in per top-level command group (ruling 25),
``cli/main.py`` the host, the composition root and the presence registry, and
beside them the features of the Oracle's app, with ``registry.ts`` for theirs
(DEC_ADR_045_I4B, ``tests/test_oracle_app_on_the_map.py``);
``build_parser(without=...)`` is the composition root leaving groups out for
the removal harness (``tests/test_plugin_removal.py``).
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import pytest
import yaml
from test_guidelines_domain import RULESET_REL, write

from invariant.cli.main import build_parser
from invariant.core import guidelines
from invariant.core.guidelines import RulesetError, merge_defaults
from invariant.core.manifest import Manifest
from invariant.core.rules import RuleContext, all_rules, evaluate, load_ruleset
from invariant.domains import docs as docs_domain
from invariant.domains.guidelines import DefaultsRefused, GuidelinesDomain

REGISTERED = frozenset(spec.id for spec in all_rules())
REPO = Path(__file__).resolve().parent.parent
REPO_RULESET = REPO / "docs" / "guidelines" / "ruleset.yaml"
CATALOGUE_REL = "docs/guidelines/patterns.yaml"
SCAFFOLD = Path(guidelines.__file__).resolve().parent.parent / "data" / "scaffold"
SHIPPED_CATALOGUE = SCAFFOLD / "guidelines" / "patterns.yaml"

PROJECT = """\
# The project's own header comment.
version: 2
sections:
  - id: docs
    title: Design records
rules:
  - id: docs.kept
    section: docs
    title: Kept as written
    statement: The project's own wording.
    severity: warn
    phases: [review]
    applies_to: ["**"]
    check:
      kind: judgement
      evidence: citation
      scope: diff
"""

PRESENCE = r'(?<![\w.])add\("(?P<id>[a-z0-9]+(?:-[a-z0-9]+)*)"'

FILL = {
    "host.composition_root": ["app/main.py"],
    "registries.presence": {"path": "app/main.py", "entry": PRESENCE},
    "removal_test.selector": "tests/test_removal.py::test_{mode}_{plugin}",
    "map": [
        {
            "id": "alpha", "title": "The alpha group", "root": "app/commands/alpha",
            "paths": ["app/commands/alpha/**", "app/alpha_only.py"],
            "entry": ["app/commands/alpha/__init__.py"],
        },
        {
            "id": "beta", "title": "The beta group", "root": "app/commands/beta",
            "paths": ["app/commands/beta/**"],
            "entry": ["app/commands/beta/__init__.py"],
        },
    ],
}


def defaults_text(make_manifest) -> str:
    manifest = make_manifest({"version": 1, "project": {"name": "d", "ecosystems": ["python"]}})
    return docs_domain.default_ruleset(manifest, "docs/backlog.rst")


def shipped_block(defaults: str) -> dict:
    return yaml.safe_load(defaults)["plugins"]


def parsed(text: str, root: Path | None = None) -> guidelines.Ruleset:
    catalogue = SHIPPED_CATALOGUE.read_bytes()
    return guidelines.parse(
        text, registered=REGISTERED, location=RULESET_REL, engines={"imports"},
        read=lambda rel: catalogue if rel == CATALOGUE_REL else None,
    )


# -- the merge writer's fill --------------------------------------------------------------


class TestTheFill:
    def test_the_filled_block_reads_back_with_every_key_given(self, make_manifest):
        defaults = defaults_text(make_manifest)
        merge = merge_defaults(PROJECT, defaults, plugins=FILL)
        block = yaml.safe_load(merge.text)["plugins"]
        assert block["host"]["composition_root"] == ["app/main.py"]
        assert block["registries"]["presence"] == {"path": "app/main.py", "entry": PRESENCE}
        assert block["registries"]["tiers"] == {"path": None, "entry": None}
        assert block["removal_test"]["selector"] == FILL["removal_test.selector"]
        assert block["map"] == FILL["map"]
        assert merge.plugins and merge.filled == tuple(FILL)

    def test_every_other_key_is_the_shipped_one(self, make_manifest):
        defaults = defaults_text(make_manifest)
        block = yaml.safe_load(merge_defaults(PROJECT, defaults, plugins=FILL).text)["plugins"]
        shipped = shipped_block(defaults)
        for key in ("owner", "severity", "evidence", "kit", "namespaces", "separator",
                    "capabilities", "capability_surfaces", "tiers", "build_profiles"):
            assert block[key] == shipped[key], key
        assert block["host"]["sdk"] == shipped["host"]["sdk"]

    def test_the_map_is_written_as_block_entries(self, make_manifest):
        text = merge_defaults(PROJECT, defaults_text(make_manifest), plugins=FILL).text
        lines = text.splitlines()
        block = lines.index("plugins:")
        at = next(
            i for i, line in enumerate(lines) if i > block and line.lstrip().startswith("map:")
        )
        assert lines[at].split("#")[0].strip() == "map:"
        assert lines[at + 1] == '    - id: "alpha"'
        assert lines[at + 2] == '      title: "The alpha group"'
        assert '      paths: ["app/commands/alpha/**", "app/alpha_only.py"]' in lines

    def test_a_flow_value_keeps_the_comment_on_its_line(self, make_manifest):
        defaults = defaults_text(make_manifest)
        shipped = next(
            line for line in defaults.splitlines() if line.lstrip().startswith("composition_root:")
        )
        text = merge_defaults(PROJECT, defaults, plugins=FILL).text
        line = next(
            line for line in text.splitlines() if line.lstrip().startswith("composition_root:")
        )
        assert line.startswith('    composition_root: ["app/main.py"]')
        assert line.endswith(shipped[shipped.index("#"):])

    def test_the_origin_is_the_shipped_blocks_digest_so_it_reads_as_diverged(
        self, make_manifest
    ):
        defaults = defaults_text(make_manifest)
        text = merge_defaults(PROJECT, defaults, plugins=FILL).text
        origin = yaml.safe_load(text)["plugins"]["origin"]
        assert origin["digest"] == guidelines.origin_digest(shipped_block(defaults))
        standings = {s.id: s.standing for s in guidelines.default_standings(text, defaults)}
        assert standings["plugins"] == guidelines.DIVERGED_DEFAULT

    def test_without_a_fill_the_block_is_current(self, make_manifest):
        defaults = defaults_text(make_manifest)
        merge = merge_defaults(PROJECT, defaults)
        assert merge.filled == ()
        standings = {s.id: s.standing for s in guidelines.default_standings(merge.text, defaults)}
        assert standings["plugins"] == guidelines.CURRENT_DEFAULT

    def test_the_result_loads_and_derives_the_plugin_rules(self, make_manifest):
        ruleset = parsed(merge_defaults(PROJECT, defaults_text(make_manifest), plugins=FILL).text)
        assert [p.id for p in ruleset.plugins.plugins] == ["alpha", "beta"]
        ids = {rule.id for rule in ruleset.rules}
        assert {
            "plugins.host-imports-entry-only", "plugins.composition-root-entry-only",
            "plugins.alpha.imports-declared", "plugins.alpha.entry",
            "plugins.presence-registry", "plugins.beta.removal-test",
        } <= ids

    def test_a_user_ruling_reaches_a_filled_entry(self, make_manifest):
        """The map's entries are block mappings, so the user's line edit
        (DEC_ADR_033_I5) can append a key to one."""
        text = merge_defaults(PROJECT, defaults_text(make_manifest), plugins=FILL).text
        ruling = {"by": "user", "date": "2026-11-26", "reason": "always shipped"}
        edit = guidelines.set_plugin_ruling(
            text, "beta", "essential", {"reason": "always shipped", "ruled": ruling},
        )
        beta = yaml.safe_load(edit.text)["plugins"]["map"][1]
        assert beta["essential"]["ruled"]["by"] == "user"

    def test_merging_again_changes_nothing(self, make_manifest):
        defaults = defaults_text(make_manifest)
        once = merge_defaults(PROJECT, defaults, plugins=FILL).text
        again = merge_defaults(once, defaults)
        assert again.text == once and not again.plugins and again.filled == ()

    def test_every_line_the_project_wrote_is_kept(self, make_manifest):
        text = merge_defaults(PROJECT, defaults_text(make_manifest), plugins=FILL).text
        lines = text.splitlines()
        kept = [line for line in PROJECT.splitlines() if not line.startswith("version:")]
        found = iter(lines)
        assert all(any(line == other for other in found) for line in kept)


class TestTheFillIsRefused:
    def test_where_the_project_has_a_block_already(self, make_manifest):
        defaults = defaults_text(make_manifest)
        once = merge_defaults(PROJECT, defaults).text
        with pytest.raises(RulesetError, match="already has a plugins block"):
            merge_defaults(once, defaults, plugins=FILL)

    def test_where_the_defaults_carry_no_block(self, make_manifest):
        defaults = defaults_text(make_manifest)
        data = yaml.safe_load(defaults)
        data.pop("plugins")
        with pytest.raises(RulesetError, match="no plugins block"):
            merge_defaults(PROJECT, yaml.safe_dump(data, sort_keys=False), plugins=FILL)

    @pytest.mark.parametrize("key", ["nonsense", "host.nonsense", "registries.presence.path"])
    def test_a_key_the_defaults_do_not_write_on_a_line_of_its_own(self, make_manifest, key):
        with pytest.raises(RulesetError, match=f"plugins.{key} is not a key"):
            merge_defaults(PROJECT, defaults_text(make_manifest), plugins={key: "x"})

    @pytest.mark.parametrize("key", ["host", "registries", "removal_test"])
    def test_a_key_written_as_a_block_below_its_line(self, make_manifest, key):
        with pytest.raises(RulesetError, match=f"plugins.{key} is written as a block"):
            merge_defaults(PROJECT, defaults_text(make_manifest), plugins={key: {}})

    @pytest.mark.parametrize("key", ["severity", "capabilities", "separator"])
    def test_a_key_the_defaults_do_not_write_empty(self, make_manifest, key):
        with pytest.raises(RulesetError, match=f"plugins.{key} is not empty in the defaults"):
            merge_defaults(PROJECT, defaults_text(make_manifest), plugins={key: "x"})

    @pytest.mark.parametrize("value", [object(), {"a": {1: "x"}}, [("t",)]])
    def test_a_value_that_is_not_plain_data(self, make_manifest, value):
        with pytest.raises(RulesetError, match="plain YAML data"):
            merge_defaults(
                PROJECT, defaults_text(make_manifest), plugins={"host.composition_root": value},
            )

    def test_a_fill_that_does_not_validate_is_the_loads_to_refuse(self, make_manifest):
        """The merge writes what it is given; the domain validates it."""
        text = merge_defaults(
            PROJECT, defaults_text(make_manifest), plugins={"map": [{"id": "x"}]},
        ).text
        with pytest.raises(RulesetError, match="root"):
            parsed(text)


# -- the domain writer ---------------------------------------------------------------------------


@pytest.fixture
def tree(tmp_path):
    write(tmp_path, RULESET_REL, PROJECT)
    return tmp_path


def domain(make_manifest, root) -> GuidelinesDomain:
    body = {
        "version": 1, "project": {"name": "d", "ecosystems": ["python"]},
        "guidelines": {"ruleset": RULESET_REL},
    }
    return GuidelinesDomain(RuleContext(manifest=make_manifest(body), cwd=root))


class TestTheDomainWriter:
    def test_it_writes_the_filled_block(self, make_manifest, tree):
        result = domain(make_manifest, tree).merge_defaults(
            defaults_text(make_manifest),
            catalogue=SHIPPED_CATALOGUE.read_text(encoding="utf-8"), plugins=FILL,
        )
        assert result.written and result.merge.filled == tuple(FILL)
        block = yaml.safe_load((tree / RULESET_REL).read_text(encoding="utf-8"))["plugins"]
        assert [entry["id"] for entry in block["map"]] == ["alpha", "beta"]

    def test_a_refused_fill_is_a_defaults_refusal_with_nothing_written(
        self, make_manifest, tree
    ):
        with pytest.raises(DefaultsRefused, match="not a key"):
            domain(make_manifest, tree).merge_defaults(
                defaults_text(make_manifest), catalogue=None, plugins={"nonsense": 1},
            )
        assert (tree / RULESET_REL).read_text(encoding="utf-8") == PROJECT

    def test_a_fill_that_does_not_validate_is_refused_with_nothing_written(
        self, make_manifest, tree
    ):
        with pytest.raises(DefaultsRefused, match="does not validate"):
            domain(make_manifest, tree).merge_defaults(
                defaults_text(make_manifest),
                catalogue=SHIPPED_CATALOGUE.read_text(encoding="utf-8"),
                plugins={"map": [{"id": "x"}]},
            )
        assert (tree / RULESET_REL).read_text(encoding="utf-8") == PROJECT


# -- the composition root leaving groups out --------------------------------------------------


def commands(parser: argparse.ArgumentParser) -> tuple[str, ...]:
    (action,) = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    return tuple(action.choices)


class TestBuildParserWithout:
    def test_every_group_is_built_by_default(self):
        names = commands(build_parser())
        assert len(names) == 29 and names[:2] == ("init", "configure")
        assert names[-1] == "context"

    def test_the_named_groups_are_left_out_and_the_rest_kept_in_order(self):
        full = commands(build_parser())
        assert commands(build_parser(without=("queue", "oracle"))) == tuple(
            name for name in full if name not in ("queue", "oracle")
        )

    def test_a_left_out_groups_nested_commands_are_gone_too(self):
        parser = build_parser(without=("queue",))
        with pytest.raises(SystemExit):
            parser.parse_args(["queue", "list"])
        assert parser.parse_args(["session", "status"]).command == "session"

    def test_every_group_left_out_builds_a_parser_with_none(self):
        assert commands(build_parser(without=commands(build_parser()))) == ()

    def test_a_group_the_parser_does_not_name_is_refused(self):
        with pytest.raises(ValueError, match="nonesuch"):
            build_parser(without=("nonesuch",))


# -- this repository's map ----------------------------------------------------------------------


def repo_ruleset() -> guidelines.Ruleset:
    ruleset, failure = load_ruleset(RuleContext(manifest=Manifest.locate(REPO), cwd=REPO))
    assert failure is None, failure
    return ruleset


def command_plugins() -> list[guidelines.Plugin]:
    """The map's command groups; the app's features have tests of their own."""
    return [p for p in repo_ruleset().plugins.plugins if p.root.startswith("src/")]


class TestThisRepositorysMap:
    def test_it_is_version_3_with_the_judgement_rule(self):
        raw = yaml.safe_load(REPO_RULESET.read_text(encoding="utf-8"))
        assert raw["version"] == 3
        rule = repo_ruleset().by_id("plugins.features-are-plugins")
        assert (rule.section, rule.severity, rule.owner) == ("plugins", "blocker", "user")

    def test_one_plug_in_per_top_level_command_group_in_parser_order(self):
        assert tuple(p.id for p in command_plugins()) == commands(build_parser())

    def test_each_plug_in_names_its_commands_home_and_entry(self):
        for plugin in command_plugins():
            home = f"src/invariant/cli/commands/{plugin.id}"
            assert plugin.root == home
            assert plugin.paths[0] == f"{home}/**"
            assert plugin.entry == (f"{home}/__init__.py",)
            # init asks through the questionnaire engine, the configure
            # plug-in (ADR-017 ruling 14); no other group requires one.
            assert plugin.requires == (("configure",) if plugin.id == "init" else ())
            assert not plugin.entitlements and plugin.essential is None

    def test_the_modules_only_one_group_uses_are_its(self):
        owned = {
            p.id: p.paths[1:] for p in command_plugins() if len(p.paths) > 1
        }
        assert owned == {"oracle": ("src/invariant/oracle/tui.py",)}

    def test_configures_code_is_in_its_home(self):
        home = REPO / "src" / "invariant" / "cli" / "commands" / "configure"
        assert (home / "__init__.py").is_file()
        assert not (REPO / "src" / "invariant" / "cli" / "configure.py").exists()

    def test_cli_main_is_the_host_composition_root_and_presence_registry(self):
        block = repo_ruleset().plugins
        assert block.host.composition_root[0] == "src/invariant/cli/main.py"
        assert block.registry("presence")[0].path == "src/invariant/cli/main.py"
        assert block.registry("tiers") == ()
        assert not block.holders("src/invariant/cli/main.py")

    def test_the_removal_selector_names_the_harness(self):
        block = repo_ruleset().plugins
        assert block.removal_selector == "tests/test_plugin_removal.py::test_{mode}_{plugin}"

    def test_the_block_origin_reads_as_the_projects(self):
        text = REPO_RULESET.read_text(encoding="utf-8")
        manifest = Manifest.locate(REPO)
        defaults = docs_domain.default_ruleset(manifest, "docs/backlog.rst")
        standings = {s.id: s.standing for s in guidelines.default_standings(text, defaults)}
        assert standings["plugins"] == guidelines.DIVERGED_DEFAULT


def repo_context(files=None) -> RuleContext:
    session = None if files is None else {"files": list(files), "base": ""}
    return RuleContext(manifest=Manifest.locate(REPO), cwd=REPO, session=session)


def verdict_of(rule_id: str, ctx: RuleContext):
    (result,) = evaluate([rule_id], ctx)
    return result.verdict


class TestTheDeliverable:
    def test_ruleset_valid_passes(self):
        verdict = verdict_of("guidelines.ruleset_valid", repo_context())
        assert verdict.ok and not verdict.skipped, verdict.message

    def test_the_presence_registry_is_level_with_the_parser(self):
        verdict = verdict_of(
            "guidelines.mechanical_clean", repo_context(["src/invariant/cli/main.py"])
        )
        assert verdict.ok, verdict.message
        assert not [f for f in verdict.findings if "presence-registry" in str(f)]

    def test_the_baseline_holds_the_plugin_rules_findings(self):
        entries = guidelines.parse_baseline(
            (REPO / "docs" / "guidelines" / "baseline.txt").read_text(encoding="utf-8")
        )
        rules = {entry.rule for entry in entries}
        assert {
            "plugins.composition-root-entry-only", "plugins.init.entry",
            "plugins.oracle.kit-tests", "plugins.oracle.imports-declared",
        } <= rules
        assert "plugins.presence-registry" not in rules


@pytest.fixture
def seeded(tmp_path):
    """This repository's ruleset, baseline and registries over a copy of its
    package, so every import of the composition root resolves as it does here."""
    root = tmp_path / "proj"
    for rel in (
        "docs/guidelines/ruleset.yaml", "docs/guidelines/patterns.yaml",
        "docs/guidelines/baseline.txt", "oracle-app/src/plugins/registry.ts",
    ):
        write(root, rel, (REPO / rel).read_text(encoding="utf-8"))
    shutil.copytree(
        REPO / "src" / "invariant", root / "src" / "invariant",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    return root


def seeded_context(make_manifest, root, files) -> RuleContext:
    body = {
        "version": 1, "project": {"name": "copy", "ecosystems": ["python"]},
        "guidelines": {
            "ruleset": "docs/guidelines/ruleset.yaml",
            "baseline": "docs/guidelines/baseline.txt",
        },
    }
    return RuleContext(
        manifest=make_manifest(body, root), cwd=root, session={"files": files, "base": ""}
    )


class TestANewImportIsFound:
    def test_cli_main_importing_a_groups_module_anew_is_a_new_finding(
        self, make_manifest, seeded
    ):
        rel = "src/invariant/cli/main.py"
        text = (seeded / rel).read_text(encoding="utf-8")
        write(seeded, rel, text + "\n\ndef _late():\n    from ..oracle import tui as again\n")
        verdict = verdict_of(
            "guidelines.mechanical_clean", seeded_context(make_manifest, seeded, [rel])
        )
        assert not verdict.ok
        assert "plugins.composition-root-entry-only" in verdict.message
        assert "src/invariant/oracle/tui.py" in verdict.message

    def test_a_host_module_importing_a_groups_module_is_a_new_finding(
        self, make_manifest, seeded
    ):
        rel = "src/invariant/core/m.py"
        write(seeded, rel, "import invariant.cli.commands.configure.asking\n")
        verdict = verdict_of(
            "guidelines.mechanical_clean", seeded_context(make_manifest, seeded, [rel])
        )
        assert not verdict.ok
        assert (
            f"plugins.host-imports-entry-only {rel}:1 -> "
            "src/invariant/cli/commands/configure/asking.py"
        ) in verdict.message

    def test_the_baselined_imports_still_pass(self, make_manifest, seeded):
        rel = "src/invariant/cli/main.py"
        verdict = verdict_of(
            "guidelines.mechanical_clean", seeded_context(make_manifest, seeded, [rel])
        )
        assert verdict.ok, verdict.message
