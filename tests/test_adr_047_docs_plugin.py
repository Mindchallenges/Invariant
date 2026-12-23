"""ADR-047 D11: the documentation commands live in the ``docs`` plug-in's home.

The handlers import no host code: the composition root hands each what it runs
and the output function. These tests hold the handlers to that, and the
commands to what they say: what was written, the longest page, what is owed
next, ``--dry-run`` and ``--json``.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from test_adr_014_docs_lock import run, run_json, spans, two  # noqa: F401 - fixture
from test_adr_047_moves import MOVE, files_of, toy  # noqa: F401 - fixture

from invariant.cli.commands import docs as plugin
from invariant.cli.commands.docs.written import FEW, written_lines
from invariant.cli.main import build_parser, main

HOME = Path(plugin.__file__).parent


def changes(*files: tuple[str, str, int], **more) -> dict:
    written = [{"path": path, "kind": kind, "lines": lines} for path, kind, lines in files]
    held = [file for file in written if file["kind"] in ("page", "record")]
    return {
        "written": written, "longest": max(held, key=lambda f: f["lines"], default=None),
        "owed": ["invariant docs build"], "notes": [], "need_id": None, "dry_run": False, **more,
    }


class TestThePlugIn:
    def test_its_modules_import_nothing_of_invariant_but_themselves(self):
        for path in sorted(HOME.glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.ImportFrom):
                    assert node.level <= 1 and not (node.module or "").startswith("invariant"), path
                elif isinstance(node, ast.Import):
                    assert not any(name.name.startswith("invariant") for name in node.names), path

    def test_the_composition_root_imports_only_its_entry(self):
        source = (HOME.parents[1] / "main.py").read_text(encoding="utf-8")
        assert "from .commands import docs as docs_plugin" in source
        assert "commands.docs" not in source

    @pytest.mark.parametrize("argv, name", [
        (["docs", "page", "new", "component", "One", "--in", "core"], "cmd_docs_page_new"),
        (["docs", "move", "plan.yaml", "--dry-run"], "cmd_docs_move"),
        (["docs", "decision", "split", "ADR-001", "ADR-002"], "cmd_docs_decision_split"),
        (["docs", "decision", "split", "--all"], "cmd_docs_decision_split"),
        (["docs", "theme", "--check"], "cmd_docs_theme"),
        (["docs", "theme", "--force"], "cmd_docs_theme"),
    ])
    def test_the_commands_are_registered(self, argv, name):
        assert build_parser().parse_args(argv).func.__name__ == name

    def test_a_build_without_the_group_has_none_of_them(self):
        parser = build_parser(without=["docs"])
        with pytest.raises(SystemExit):
            parser.parse_args(["docs", "move", "plan.yaml"])


class TestTheHandlers:
    def said(self):
        heard = []

        def emit(args, payload, text):
            heard.append((payload, text))
            return 0

        return heard, emit

    def test_move_hands_on_the_plan(self):
        heard, emit = self.said()
        asked = []
        answer = changes(("a.rst", "page", 9))
        code = plugin.move_command(
            SimpleNamespace(plan="plan.yaml", dry_run=True),
            run=lambda *given: asked.append(given) or answer, emit=emit)
        assert code == 0 and asked == [("plan.yaml", True)]
        assert heard == [(answer, "wrote 1 page\n  a.rst (9 lines)\nnext: 'invariant docs build'")]

    def test_split_hands_on_the_records_or_all(self):
        _heard, emit = self.said()
        asked = []
        for records, everything in ((["ADR-001"], False), ([], True)):
            plugin.split_command(
                SimpleNamespace(records=records, all=everything, dry_run=False),
                run=lambda *given: asked.append(given) or changes(), emit=emit)
        assert asked == [(("ADR-001",), False, False), ((), True, False)]

    def test_page_new_says_what_to_write_on_it(self):
        heard, emit = self.said()
        asked = []
        answer = changes(("p.rst", "page", 9), ("index.rst", "index", 5), need_id="COMP_X")
        plugin.new_command(
            SimpleNamespace(level="component", title="X", group=None, dry_run=False),
            run=lambda *given: asked.append(given) or answer, emit=emit)
        assert asked == [("component", "X", None, False)]
        *_rest, fill, owed = heard[0][1].splitlines()
        assert fill.startswith("fill in p.rst: say what COMP_X is")
        assert owed == "next: 'invariant docs build'"


class TestWhatIsSaid:
    def test_few_files_are_named_and_many_are_counted(self):
        few = [(f"p{n}.rst", "page", n) for n in range(FEW)]
        assert len(written_lines(changes(*few))) == FEW + 3
        many = [*few, ("index.rst", "index", 3), ("old.rst", "signpost", 5), ("r.yaml", "ruleset", 7)]
        assert written_lines(changes(*many, owed=["one", "two"])) == [
            f"wrote {FEW} pages, 1 index, 1 signpost and 1 ruleset",
            f"longest page: p{FEW - 1}.rst, {FEW - 1} lines",
            "next: 'one', then 'two'",
        ]
        assert "  old.rst (5 lines)" in written_lines(changes(*many), verbose=True)

    def test_a_dry_run_and_a_note(self):
        lines = written_lines(changes(("p.rst", "record", 1), dry_run=True, notes=["look"]))
        assert lines[0] == "would write 1 record" and "note: look" in lines

    def test_nothing_to_do_says_why_and_ends_there(self):
        assert written_lines(changes(owed=[], notes=["none is long"])) == ["none is long"]
        assert written_lines(changes(owed=[])) == ["nothing to write"]


class TestTheCommandLine:
    @pytest.fixture
    def here(self, toy, monkeypatch):  # noqa: F811
        (toy / "plan.yaml").write_text(yaml.safe_dump(MOVE), encoding="utf-8")
        monkeypatch.chdir(toy)
        return toy

    def test_move_dry_run_then_for_real(self, here, capsys):
        before = files_of(here)
        assert main(["docs", "move", "plan.yaml", "--dry-run"]) == 0
        out = capsys.readouterr().out
        assert out.startswith("would write 6 pages, 6 indexes, 1 signpost and 1 ruleset\n")
        assert "next: 'invariant guidelines render', then 'invariant docs build'" in out
        assert files_of(here) == before
        assert main(["docs", "move", "plan.yaml", "--json"]) == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["dry_run"] is False and len(payload["written"]) == 14
        assert (here / "docs/architecture/system/layers.rst").is_file()

    def test_a_refusal_is_the_callers_mistake_and_says_nothing_was_written(self, here, capsys):
        (here / "plan.yaml").write_text("version: 1\npages: []\n", encoding="utf-8")
        assert main(["docs", "move", "plan.yaml"]) == 2
        assert "Nothing was written" in capsys.readouterr().err
        assert main(["docs", "move", "nowhere.yaml"]) == 2
        assert "nowhere.yaml cannot be read" in capsys.readouterr().err
        (here / "plan.yaml").write_text("a: [", encoding="utf-8")
        assert main(["docs", "move", "plan.yaml"]) == 2

    def test_page_new(self, here, capsys):
        assert main(["docs", "page", "new", "function", "Show a reading", "--in", "readings"]) == 0
        out = capsys.readouterr().out
        assert "docs/architecture/functions/readings/show-a-reading.rst" in out
        assert "FUNC_SHOW_A_READING" in out

    def test_decision_split_with_nothing_to_cut(self, here, capsys):
        assert main(["docs", "decision", "split", "--all"]) == 0
        assert capsys.readouterr().out == "no decision record is over the limit\n"
        assert main(["docs", "decision", "split"]) == 2

    def test_theme_check_writes_nothing_and_theme_writes_it(self, here, capsys):
        before = files_of(here)
        assert main(["docs", "theme", "--check"]) == 1
        assert "the theme is absent" in capsys.readouterr().out
        assert files_of(here) == before
        assert main(["docs", "theme", "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["state"] == "current"
        after = files_of(here)
        assert "docs/_theme/invariant/theme.toml" in after
        assert {name: after[name] for name in before} == before


class TestInAStore:
    """A docs project kept in a store is written under the docs lock, as every
    edit there is (ADR-014 D5); the domain asks, and takes none itself."""

    @pytest.fixture
    def kept(self, two):  # noqa: F811
        for rel, text in {"conf.py": "extensions = []\n", "index.rst": "Docs\n====\n"}.items():
            (two.store / "docs" / rel).write_text(text, encoding="utf-8")
        return two

    def test_a_page_is_written_under_the_sessions_lease(self, kept, capsys):
        kept.at(kept.widgets)
        code, out = run_json(capsys, "docs", "page", "new", "component", "One", "--id", "aaaa1111")
        assert code == 0, out
        assert (kept.store / "docs/architecture/components/one.rst").is_file()
        assert "area:architecture" in [span["unit"] for span in spans(kept.widgets, "aaaa1111")]

    def test_another_sessions_lease_refuses_it_all(self, kept, capsys):
        kept.at(kept.gadgets)
        code, out = run_json(capsys, "docs", "lock", "architecture", "--id", "bbbb2222")
        assert code == 0, out
        before = files_of(kept.store / "docs")
        kept.at(kept.widgets)
        for argv in (("docs", "page", "new", "component", "One"),
                     ("docs", "page", "new", "component", "One", "--id", "aaaa1111")):
            code, said = run(capsys, *argv)
            assert code != 0 and "docs lock" in said and "bbbb2222" in said, said
        assert files_of(kept.store / "docs") == before
        code, _said = run(capsys, "docs", "page", "new", "component", "One", "--dry-run")
        assert code == 0
