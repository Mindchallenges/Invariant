"""ADR-045 increment 1: the presence registry may be several files
(DEC_ADR_045_D15, DEC_ADR_045_I1).

``registries.presence`` is one ``{path, entry}`` or a list of them, and there
is still one rule, ``plugins.presence-registry``, over the union: a plug-in no
file names is one finding at the first file, with the fingerprint it has always
had; an id the map lacks is found at its own line; an id two files name is
found at the second; and where a file cannot be read, nothing is called
missing.
"""

from __future__ import annotations

import copy

import pytest
import yaml
from test_adr_033_structure_rules import (
    PRESENCE,
    REGISTERED,
    REGISTRY,
    block,
    load,
    reads,
    refused,
    ruleset_text,
    written,
)

from invariant.core import findings, guidelines
from invariant.core.findings import evaluate

APP = "app/plugins/registry.ts"
APP_ENTRY = r'^\s*"(?P<id>[a-z0-9-]+)":'
CLI_ENTRY = r'register\("(?P<id>[a-z0-9-]+)"\)'
BOTH = [{"path": REGISTRY, "entry": CLI_ENTRY}, {"path": APP, "entry": APP_ENTRY}]
RULED = {"by": "owner", "date": "2026-12-01", "reason": "the block is mine"}


def several(files=BOTH, **over) -> dict:
    body = block(**over)
    body["registries"]["presence"] = copy.deepcopy(files)
    return body


def run(cli: str | bytes | None, app: str | bytes | None, *, touched=APP):
    tree = {REGISTRY: cli, APP: app}
    given = reads({})
    given["read"] = lambda rel: (
        None if tree.get(rel) is None
        else tree[rel] if isinstance(tree[rel], bytes) else tree[rel].encode()
    )
    return evaluate([load(several()).by_id(PRESENCE)], [touched], **given).findings


class TestReading:
    def test_one_mapping_loads_as_a_list_of_one(self):
        (one,) = load().plugins.registry("presence")
        assert (one.path, one.entry) == (REGISTRY, CLI_ENTRY)
        assert load(several(BOTH[:1])).plugins == load().plugins

    def test_a_list_loads_in_its_order(self):
        held = load(several()).plugins.registry("presence")
        assert [(r.path, r.entry) for r in held] == [(REGISTRY, CLI_ENTRY), (APP, APP_ENTRY)]

    def test_none_named_is_none(self):
        unnamed = {"path": None, "entry": None}
        for presence in (unnamed, []):
            ruleset = load(several(presence))
            assert ruleset.plugins.registry("presence") == ()
            assert ruleset.by_id(PRESENCE) is None
            assert any("no presence registry is named" in note for note in ruleset.notes)

    @pytest.mark.parametrize("presence, said", [
        ([*BOTH, BOTH[0]], f"names {REGISTRY} twice"),
        ([BOTH[0], {"path": None, "entry": None}], "presence registry[2] names no file"),
        ([BOTH[0], {"path": "a.txt", "entry": None}],
         "presence registry[2] names a path and no entry"),
        ([BOTH[0], {"path": "src/*.txt", "entry": "(?P<id>x)"}], "must name one file"),
        ([BOTH[0], "a.txt"], "presence registry[2] must be a mapping"),
        ("a.txt", "presence registry must be a mapping"),
    ])
    def test_a_list_that_cannot_be_read_is_refused(self, presence, said):
        assert said in refused(ruleset_text(several(presence)))

    def test_the_tiers_stay_one_file(self):
        body = block()
        body["registries"]["tiers"] = [body["registries"]["tiers"]]
        assert "tiers registry must be a mapping" in refused(ruleset_text(body))


class TestTheDerivedRule:
    def test_it_is_one_rule_over_both_files(self):
        ruleset = load(several())
        rule = ruleset.by_id(PRESENCE)
        assert [f.path for f in rule.check.files] == [REGISTRY, APP]
        assert rule.applies_to[:2] == (REGISTRY, APP)
        assert f"The presence registry, {REGISTRY} and {APP}, names every" in rule.statement

    def test_one_file_reads_as_it_always_did(self):
        rule = load().by_id(PRESENCE)
        assert f"The presence registry, {REGISTRY}, names every plug-in" in rule.statement

    def test_a_finding_may_stand_at_either_file(self):
        rule = load(several()).by_id(PRESENCE)
        assert guidelines.anchored(rule, REGISTRY) and guidelines.anchored(rule, APP)
        hand_written = guidelines.parse(
            written({"kind": "listed", "file": "reg.txt", "entry": "(?P<id>x)", "ids": ["x"]}),
            registered=REGISTERED).by_id("demo.rule")
        assert guidelines.anchored(hand_written, "reg.txt")
        assert not guidelines.anchored(hand_written, "other.txt")

    def test_the_checklist_names_both(self):
        page = guidelines.render_checklist(load(several()), "sphinx", source="r.yaml")
        assert REGISTRY in page and APP in page
        assert "are together exactly" in page

    def test_the_checklist_of_one_file_is_what_it_was(self):
        page = guidelines.render_checklist(load(), "markdown", source="r.yaml")
        assert f"listed: the ids `{REGISTRY}` names through" in page
        assert f"- Presence registry: `{REGISTRY}`, entries found by" in page


class TestTheUnion:
    CLI = 'register("alpha")\nregister("ext")\n'

    def test_the_two_together_are_clean(self):
        assert run(self.CLI, '  "beta": beta,\n') == ()

    def test_a_plugin_no_file_names_is_one_finding_at_the_first(self):
        (finding,) = run(self.CLI, "{}\n")
        assert (finding.path, finding.line, finding.status) == (REGISTRY, None, "new")
        assert finding.note == "beta is not in the presence registry"
        assert finding.fingerprint == findings.fingerprint(PRESENCE, "missing", "beta")

    def test_an_extra_id_is_found_at_its_own_line(self):
        (finding,) = run(self.CLI, '  "beta": beta,\n  "ghost": ghost,\n')
        assert (finding.path, finding.line) == (APP, 2)
        assert finding.note == "the presence registry names ghost, which the map does not"
        assert finding.fingerprint == findings.fingerprint(PRESENCE, "extra", "ghost")

    def test_an_id_in_both_is_said_once_at_the_second(self):
        (finding,) = run(self.CLI, '  "beta": beta,\n  "alpha": alpha,\n')
        assert (finding.path, finding.line) == (APP, 2)
        assert finding.note == f"alpha is in the presence registry twice: {REGISTRY} names it too"

    @pytest.mark.parametrize("cli, app, at", [
        (None, '  "beta": beta,\n', REGISTRY), (CLI, None, APP),
    ])
    def test_a_file_that_is_missing_is_one_finding_and_nothing_is_called_missing(
        self, cli, app, at
    ):
        (finding,) = run(cli, app)
        assert (finding.path, finding.status) == (at, "new")
        assert "does not exist" in finding.note

    def test_a_file_that_is_no_text_is_unanswerable_alone(self):
        (finding,) = run(self.CLI, b"\xff\xfe")
        assert (finding.path, finding.status) == (APP, "unanswerable")

    def test_an_extra_id_is_still_found_beside_a_file_that_is_missing(self):
        found = run(self.CLI + 'register("ghost")\n', None)
        assert [(f.path, f.line) for f in found] == [(APP, None), (REGISTRY, 3)]


class TestNarrowing:
    def unruled(self, before: dict, after: dict) -> tuple[str, ...]:
        return guidelines.unruled_changes(load(before), load(after))

    def test_a_file_taken_out_of_the_list_narrows_the_block(self):
        (found,) = self.unruled(several(), several(BOTH[:1]))
        assert found.startswith("the plugins block:") and f"loses {APP}" in found
        assert self.unruled(several(), several(BOTH[:1], ruled=RULED)) == ()

    def test_the_last_one_taken_out_does_too(self):
        (found,) = self.unruled(several(), several([]))
        assert "the presence registry unnamed" in found

    def test_a_file_added_or_the_only_one_moved_needs_nothing(self):
        assert self.unruled(block(), several()) == ()
        assert self.unruled(block(), several(BOTH[1:])) == ()


def test_the_defaults_can_be_filled_with_a_list():
    chunk = ["plugins:\n", "  map: []\n", "  registries:\n",
             "    presence: {path: null, entry: null}  # the files\n"]
    data = yaml.safe_load("".join(chunk))["plugins"]
    lines, value = guidelines._filled_plugins(chunk, data, {"registries.presence": BOTH})
    assert yaml.safe_load("".join(lines))["plugins"]["registries"]["presence"] == BOTH
    assert value["registries"]["presence"] == BOTH
