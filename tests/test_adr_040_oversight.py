# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-040 increment 1: the user's ruling and the oversight said where it is read.

- **The paragraph** (D2): ``core/guidelines.OVERSIGHT``, the one place its
  words live, rendered in the ``guidelines/index`` block after its header,
  never counted or cut by ``max_lines``, switched by
  ``guidelines.injection.oversight``; ``verdicts submit`` ends with its
  verdicts line, ``oversight`` under ``--json``.
- **init** (D3) inserts the block wherever a ruleset is configured.
- **Whom a request asks** (D4): on the signing route ``--to`` names the
  signer and ``--by`` is refused; at a terminal ``--by`` is the person's own
  name and ``--to`` is refused; the ruling's ``by`` is the signer's.
  ``guidelines loosen`` takes its severity as ``--level`` (ruling 12), so its
  ``--to`` names the signer as every ruling command's does; the old
  ``--to warn|off`` is refused naming ``--level``.
- **The templates** (D5): no propose fallback, ``--to`` on the signing
  route, the oversight paragraph opening the reviewer's brief.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml
from test_adr_018_starter import repo as starter_repo
from test_adr_032_user_rules import (  # noqa: F401 - fixtures, imported to be used
    OCP,
    SRP,
    TODAY,
    no_terminal,
    parse,
    repo,
    run,
    session_repo,
    terminal,
    toy,
)
from test_adr_037_pin_judgement import (  # noqa: F401 - `review` is a fixture
    BOTH,
    review,
)
from test_adr_037_signed_rulings import LOG_REL, Phone, _config, _signer
from test_agent_bodies import commands_in, section, source_text
from test_guidelines_domain import RULESET_REL
from webauthn_fake import Authenticator

from invariant.cli import main as cli_main
from invariant.core import guidelines
from invariant.core.agents import parse as parse_agent
from invariant.core.errors import ManifestError
from invariant.core.manifest import Manifest
from invariant.core.signing import SigningRefused
from invariant.domains.signing import pick_signer

AGENTS = Path(__file__).resolve().parents[1] / ".claude" / "agents"

#: Three rules, one of them always, as a ruleset the block is rendered from.
RULES = """\
version: 1
sections:
  - id: a
    title: A
rules:
  - id: a.one
    section: a
    title: One
    statement: The one.
    severity: warn
    phases: [always]
    applies_to: ["**"]
    check: {kind: judgement, evidence: citation, scope: diff}
  - id: a.two
    section: a
    title: Two
    statement: The two.
    severity: warn
    phases: [review]
    applies_to: ["**"]
    check: {kind: judgement, evidence: citation, scope: diff}
  - id: a.three
    section: a
    title: Three
    statement: The three.
    severity: warn
    phases: [review]
    applies_to: ["**"]
    check: {kind: judgement, evidence: citation, scope: diff}
"""


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _log(root: Path) -> list[dict]:
    path = root / LOG_REL
    return [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []


def _json(text: str) -> dict:
    return json.JSONDecoder().raw_decode(text[text.index("{"):])[0]


# -- D2: the paragraph (core/guidelines) ----------------------------------------------


class TestTheParagraph:
    def test_it_is_one_constant_whose_submit_line_is_its_verdicts_line(self):
        assert len(guidelines.OVERSIGHT) == 3
        assert guidelines.OVERSIGHT_ON_SUBMIT is guidelines.OVERSIGHT[1]
        assert "verdicts submit" in guidelines.OVERSIGHT_ON_SUBMIT
        assert "--to <signer>" in guidelines.OVERSIGHT[2]

    def test_it_sits_after_the_header_set_off_by_empty_lines(self):
        body = guidelines.render_index_block(
            parse(RULES), source="r.yaml", max_lines=40, oversight=guidelines.OVERSIGHT)
        lines = body.splitlines()
        assert lines[0].startswith("Coding guidelines from")
        assert lines[1:6] == ["", *guidelines.OVERSIGHT, ""]
        assert lines[6].startswith("- `a.one` (always)")
        assert lines[-1] == "- `a.three`: Three"

    def test_the_cap_never_counts_or_cuts_it(self):
        body = guidelines.render_index_block(
            parse(RULES), source="r.yaml", max_lines=2, oversight=guidelines.OVERSIGHT)
        lines = body.splitlines()
        assert lines[1:6] == ["", *guidelines.OVERSIGHT, ""]
        assert lines[6:] == ["- 3 more: `invariant guidelines show`"]

    def test_without_it_the_block_is_as_before(self):
        before = guidelines.render_index_block(parse(RULES), source="r.yaml", max_lines=40)
        assert before.splitlines()[1].startswith("- `a.one`")
        assert guidelines.render_index_block(
            parse(RULES), source="r.yaml", max_lines=40, oversight=()) == before


class TestTheSwitch:
    def test_it_is_on_by_default(self, toy):
        assert Manifest.locate(toy).get("guidelines.injection.oversight") is True

    @pytest.mark.parametrize("value", ["no", 1, None])
    def test_a_non_boolean_is_refused_naming_the_key(self, toy, value):
        path = toy / ".claude" / "invariant.yaml"
        body = yaml.safe_load(path.read_text())
        body["guidelines"] = {"injection": {"oversight": value}}
        path.write_text(yaml.safe_dump(body))
        with pytest.raises(ManifestError, match="guidelines.injection.oversight"):
            Manifest.locate(toy)

    def _set(self, root: Path, value: bool) -> None:
        path = root / ".claude" / "invariant.yaml"
        body = yaml.safe_load(path.read_text())
        body.setdefault("guidelines", {})["injection"] = {"oversight": value}
        path.write_text(yaml.safe_dump(body))

    def test_render_writes_it_into_the_block(self, repo, capsys, monkeypatch):
        monkeypatch.chdir(repo)
        code, text = run(capsys, "guidelines", "render", "--insert", "guidelines/index")
        assert code == 0, text
        claude = (repo / "CLAUDE.md").read_text()
        # No judge role here, so the verdicts line stops before the judged
        # sentence (ADR-040 increment 2): the paragraph says only what is true.
        assert all(line in claude for line in guidelines.oversight(judged=False))
        assert guidelines.OVERSIGHT_JUDGED not in claude

    def test_off_renders_the_block_without_it(self, repo, capsys, monkeypatch):
        monkeypatch.chdir(repo)
        self._set(repo, False)
        code, text = run(capsys, "guidelines", "render", "--insert", "guidelines/index")
        assert code == 0, text
        claude = (repo / "CLAUDE.md").read_text()
        assert guidelines.OVERSIGHT[0] not in claude and "Coding guidelines from" in claude


# -- D2: the command's output ---------------------------------------------------------


@pytest.mark.usefixtures("review")
class TestTheSubmitOutput:
    def _submit(self, tmp_path, capsys, *extra):
        path = tmp_path / "verdicts.json"
        path.write_text(json.dumps(BOTH), encoding="utf-8")
        capsys.readouterr()
        code = cli_main.main(["guidelines", "verdicts", "submit", str(path), *extra])
        return code, capsys.readouterr().out

    def test_the_text_ends_with_the_verdicts_line_and_starts_with_the_token(
        self, tmp_path, capsys
    ):
        code, out = self._submit(tmp_path, capsys)
        assert code == 0, out
        lines = out.strip().splitlines()
        assert lines[0].startswith("recorded 2 verdicts") and "token " in lines[0]
        assert lines[-1] == guidelines.oversight(judged=False)[1]

    def test_json_carries_it_as_oversight(self, tmp_path, capsys):
        code, out = self._submit(tmp_path, capsys, "--json")
        assert code == 0, out
        assert json.loads(out)["oversight"] == guidelines.oversight(judged=False)[1]

    def test_a_judged_project_ends_it_with_the_judged_sentence(self, tmp_path, capsys):
        """ADR-040 increment 2: where a judge role is configured, the agent that
        records verdicts does not land the change, and the line says so."""
        path = Path.cwd() / ".claude" / "invariant.yaml"
        body = yaml.safe_load(path.read_text())
        body.setdefault("agents", {})["roles"] = {"judge": ["guideline-judge"]}
        path.write_text(yaml.safe_dump(body))
        code, out = self._submit(tmp_path, capsys, "--json")
        assert code == 0, out
        assert json.loads(out)["oversight"] == guidelines.OVERSIGHT_ON_SUBMIT
        # Increment 4's overturn sentence closes the line after it (DEC_ADR_040_I4).
        assert json.loads(out)["oversight"].endswith(
            f"{guidelines.OVERSIGHT_JUDGED} {guidelines.OVERSIGHT_OVERTURN}")

    def test_off_leaves_it_out(self, tmp_path, capsys):
        root = Path.cwd()
        path = root / ".claude" / "invariant.yaml"
        body = yaml.safe_load(path.read_text())
        body["guidelines"]["injection"] = {"oversight": False}
        path.write_text(yaml.safe_dump(body))
        code, out = self._submit(tmp_path, capsys, "--json")
        assert code == 0, out
        assert json.loads(out)["oversight"] is None


# -- D3: init inserts the block -------------------------------------------------------


@pytest.fixture
def fresh(tmp_path, monkeypatch):
    root = starter_repo(tmp_path / "fresh", {"pyproject.toml": '[project]\nname = "fresh"\n'})
    monkeypatch.chdir(root)
    return root


class TestInitInsertsTheBlock:
    def test_a_new_project_gets_the_block_with_the_paragraph(self, fresh, capsys):
        code, text = run(capsys, "init", "--home", "repo", "--ecosystem", "python")
        assert code == 0, text
        claude = (fresh / "CLAUDE.md").read_text()
        assert "<!-- invariant:begin guidelines/index" in claude
        assert guidelines.OVERSIGHT[0] in claude
        assert "insert the guidelines/index block into CLAUDE.md" in text

    def test_json_carries_each_block_written(self, fresh, capsys):
        code, text = run(capsys, "--json", "init", "--home", "repo", "--ecosystem", "python")
        assert code == 0, text
        assert _json(text)["guidelines_block"] == [
            {"path": "CLAUDE.md", "status": "new", "written": True}]

    def test_the_dry_run_lists_the_step_and_writes_nothing(self, fresh, capsys):
        code, text = run(capsys, "init", "--home", "repo", "--ecosystem", "python", "--dry-run")
        assert code == 0, text
        assert "insert the guidelines/index block into the host's instruction file" in text
        assert not (fresh / "CLAUDE.md").exists()

    def test_no_ruleset_inserts_nothing(self, tmp_path, monkeypatch, capsys):
        root = starter_repo(tmp_path / "own", {
            "pyproject.toml": '[project]\nname = "own"\n',
            "invariant-docs/architecture/overview.rst": "Overview\n========\n",
        })
        monkeypatch.chdir(root)
        code, text = run(capsys, "--json", "init", "--home", "repo", "--ecosystem", "python")
        assert code == 0, text
        assert _json(text)["guidelines_block"] is None
        assert not (root / "CLAUDE.md").exists()

    def test_a_refused_render_is_a_note_never_a_failed_init(self, fresh, capsys, monkeypatch):
        from invariant.core.rules import RenderRefused
        from invariant.domains.guidelines import GuidelinesDomain

        def refuse(self, **_kw):
            raise RenderRefused("CLAUDE.md a malformed begin marker", "repair the pair")

        monkeypatch.setattr(GuidelinesDomain, "insert_index", refuse)
        code, text = run(capsys, "--json", "init", "--home", "repo", "--ecosystem", "python")
        assert code == 0, text
        block = _json(text)["guidelines_block"]
        assert "malformed" in block["refused"]
        assert block["fix"] == "invariant guidelines render --insert guidelines/index"


# -- D4: whom a request asks ----------------------------------------------------------


class TestPickSigner:
    def test_a_name_naming_no_signer_is_refused_naming_to(self):
        auth = Authenticator()
        with pytest.raises(SigningRefused, match="--to 'agent' names no registered signer"):
            pick_signer([_signer(auth)], "agent")


class TestTheSigningRoute:
    def test_by_is_refused_and_nothing_is_written(self, repo, capsys, no_terminal, monkeypatch):
        monkeypatch.chdir(repo)
        _config([_signer(Authenticator())])
        Phone(None, monkeypatch, sign=False)
        before = (repo / RULESET_REL).read_text()
        code, text = run(capsys, "guidelines", "except", SRP, "app/m.py", "--by", "owner",
                         "--reason", "r", "--json")
        assert code == 1
        body = _json(text)
        assert body["written"] is False
        assert body["refused"] == cli_main._BY_ON_THE_SIGNING_ROUTE
        assert (repo / RULESET_REL).read_text() == before

    def test_to_asks_the_signer_and_the_ruling_carries_their_name(
        self, repo, capsys, no_terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        auth = Authenticator()
        _config([_signer(auth, "owner"), _signer(Authenticator(), "second")])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "guidelines", "retire", OCP, "--to", "owner",
                         "--reason", "r")
        assert code == 0, text
        (record,) = _log(repo)
        data = yaml.safe_load((repo / RULESET_REL).read_text())
        (retired,) = data["retired"]
        assert retired["ruled"]["by"] == "owner" == record["who"]
        assert "asks owner to sign it on the oracle page" in text

    def test_no_name_asks_the_only_signer(self, repo, capsys, no_terminal, monkeypatch):
        monkeypatch.chdir(repo)
        auth = Authenticator()
        _config([_signer(auth, "owner")])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "guidelines", "except", SRP, "app/m.py", "--reason", "r")
        assert code == 0, text
        data = yaml.safe_load((repo / RULESET_REL).read_text())
        (srp,) = [r for r in data["rules"] if r["id"] == SRP]
        assert srp["exceptions"][0]["ruled"]["by"] == "owner"

    def test_loosen_takes_to_for_the_signer_and_level_for_the_severity(
        self, repo, capsys, no_terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        auth = Authenticator()
        _config([_signer(Authenticator(), "second"), _signer(auth, "owner")])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "guidelines", "loosen", OCP, "--level", "warn",
                         "--to", "owner", "--reason", "r")
        assert code == 0, text
        (record,) = _log(repo)
        data = yaml.safe_load((repo / RULESET_REL).read_text())
        (ocp,) = [r for r in data["rules"] if r["id"] == OCP]
        assert ocp["severity"] == "warn"
        assert ocp["ruled"]["by"] == "owner" == record["who"]

    def test_loosen_with_no_name_asks_the_only_signer(
        self, repo, capsys, no_terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        auth = Authenticator()
        _config([_signer(auth, "owner")])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "guidelines", "loosen", OCP, "--level", "off",
                         "--reason", "r")
        assert code == 0, text
        data = yaml.safe_load((repo / RULESET_REL).read_text())
        (ocp,) = [r for r in data["rules"] if r["id"] == OCP]
        assert ocp["severity"] == "off" and ocp["ruled"]["by"] == "owner"

    def test_loosen_by_is_refused_as_every_ruling_commands_is(
        self, repo, capsys, no_terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        _config([_signer(Authenticator(), "owner")])
        Phone(None, monkeypatch, sign=False)
        before = (repo / RULESET_REL).read_text()
        code, text = run(capsys, "guidelines", "loosen", OCP, "--level", "warn",
                         "--by", "owner", "--reason", "r", "--json")
        assert code == 1
        assert _json(text)["refused"] == cli_main._BY_ON_THE_SIGNING_ROUTE
        assert (repo / RULESET_REL).read_text() == before
        assert not hasattr(cli_main, "_BY_ON_THE_SIGNING_ROUTE_LOOSEN")

    def test_with_no_signer_the_no_terminal_refusal_stands(
        self, repo, capsys, no_terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        code, text = run(capsys, "guidelines", "retire", OCP, "--reason", "r")
        assert code == 1 and cli_main._NOT_AT_A_TERMINAL in text

    def test_override_takes_to(self, session_repo, capsys, no_terminal, monkeypatch):
        auth = Authenticator()
        _config([_signer(auth)])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "override", SRP, "--reason", "fine", "--to", "owner", "--json")
        assert code == 0, text
        (grant,) = [g for g in _json(text)["pending_overrides"] if g["rule"] == SRP]
        assert grant["by"] == "owner" and grant["signed"]

    def test_override_by_is_refused_on_the_signing_route(
        self, session_repo, capsys, no_terminal, monkeypatch
    ):
        _config([_signer(Authenticator())])
        Phone(None, monkeypatch, sign=False)
        code, text = run(capsys, "override", SRP, "--reason", "fine", "--by", "owner", "--json")
        assert code == 1
        assert _json(text)["refused"] == cli_main._BY_ON_THE_SIGNING_ROUTE

    def test_adopt_takes_to(self, toy, capsys, no_terminal, monkeypatch):
        auth = Authenticator()
        _config([_signer(Authenticator(), "second"), _signer(auth, "owner")])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "guidelines", "adopt", "--to", "owner")
        assert code == 0, text
        (record,) = _log(toy)
        assert record["who"] == "owner"


class TestTheTerminalRoute:
    def test_by_is_required(self, repo, capsys, terminal, monkeypatch):
        monkeypatch.chdir(repo)
        terminal()
        code, text = run(capsys, "guidelines", "retire", OCP, "--reason", "r")
        assert code == 2 and "--by" in text

    def test_to_is_refused(self, repo, capsys, terminal, monkeypatch):
        monkeypatch.chdir(repo)
        terminal()
        code, text = run(capsys, "guidelines", "except", SRP, "app/m.py", "--by", "me",
                         "--to", "owner", "--reason", "r")
        assert code == 2 and "--to asks a signer on the oracle page" in text

    def test_loosen_takes_level_and_by(self, repo, capsys, terminal, monkeypatch):
        monkeypatch.chdir(repo)
        terminal("y")
        code, text = run(capsys, "guidelines", "loosen", OCP, "--level", "warn",
                         "--by", "me", "--reason", "r")
        assert code == 0, text
        data = yaml.safe_load((repo / RULESET_REL).read_text())
        (ocp,) = [r for r in data["rules"] if r["id"] == OCP]
        assert ocp["severity"] == "warn"
        assert ocp["ruled"] == {"by": "me", "date": TODAY, "reason": "r"}

    def test_by_is_the_persons_own_name(self, repo, capsys, terminal, monkeypatch):
        monkeypatch.chdir(repo)
        terminal("y")
        code, text = run(capsys, "guidelines", "retire", OCP, "--by", "me", "--reason", "r")
        assert code == 0, text
        data = yaml.safe_load((repo / RULESET_REL).read_text())
        assert data["retired"][0]["ruled"] == {"by": "me", "date": TODAY, "reason": "r"}


class TestLoosensOldSpelling:
    """Ruling 12: no alias for ``--to warn|off``; the refusal names ``--level``."""

    @pytest.mark.parametrize("level", ["warn", "off"])
    def test_the_signing_route_refuses_it_naming_level(
        self, repo, capsys, no_terminal, monkeypatch, level
    ):
        monkeypatch.chdir(repo)
        _config([_signer(Authenticator(), "owner")])
        Phone(None, monkeypatch, sign=False)
        before = (repo / RULESET_REL).read_text()
        code, text = run(capsys, "guidelines", "loosen", OCP, "--to", level, "--reason", "r")
        assert code == 2
        assert f"--level {level}" in text and "--to names the signer" in text
        assert (repo / RULESET_REL).read_text() == before

    def test_the_terminal_route_refuses_it_naming_level(
        self, repo, capsys, terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        terminal("y")
        code, text = run(capsys, "guidelines", "loosen", OCP, "--to", "warn", "--by", "me",
                         "--reason", "r")
        assert code == 2 and "--level warn" in text

    def test_no_level_is_refused_naming_it(self, repo, capsys, terminal, monkeypatch):
        monkeypatch.chdir(repo)
        terminal("y")
        code, text = run(capsys, "guidelines", "loosen", OCP, "--by", "me", "--reason", "r")
        assert code == 2 and "--level" in text

    def test_a_level_it_does_not_lower_to_is_refused(self, repo, capsys, terminal, monkeypatch):
        monkeypatch.chdir(repo)
        terminal("y")
        with pytest.raises(SystemExit) as exited:
            run(capsys, "guidelines", "loosen", OCP, "--level", "block",
                "--by", "me", "--reason", "r")
        assert exited.value.code == 2
        assert "argument --level: invalid choice: 'block'" in capsys.readouterr().err


# -- D5: the templates ----------------------------------------------------------------


class TestTheTemplates:
    def test_the_reviewer_has_no_propose_fallback(self):
        text = source_text("compliance-reviewer")
        assert "verdicts propose" not in text
        assert "SIGNED VERDICTS" not in text

    def test_a_denied_submission_bails_naming_the_submit_line(self):
        text = flat(section("compliance-reviewer", "phase-2"))
        assert "Denied by your host" in text and "[NEEDS-USER]" in text
        assert "invariant guidelines verdicts submit <file.json> --json" in commands_in(
            section("compliance-reviewer", "phase-2"))

    def test_the_reviewers_brief_opens_with_the_paragraph(self):
        description = parse_agent(
            source_text("compliance-reviewer"), "compliance-reviewer").description
        assert "How agents are overseen here" in description
        assert "guidelines/index" in description

    @pytest.mark.parametrize("name", ["compliance-reviewer", "feature-architect"])
    def test_a_blocking_ruling_asks_with_to_and_never_by(self, name):
        text = source_text(name)
        assert "--to <signer>" in text
        assert "--by <signer>" not in text

    @pytest.mark.parametrize("name", ["compliance-reviewer", "feature-architect"])
    def test_a_level_is_never_spelled_as_a_signer(self, name):
        for text in (source_text(name), (AGENTS / f"{name}.md").read_text(encoding="utf-8")):
            assert "the block's line has it filled in" in flat(text)
            assert "--to warn" not in text and "--to off" not in text
            assert "whose `--to` is the severity" not in flat(text)

    @pytest.mark.parametrize("name", ["compliance-reviewer", "feature-architect"])
    def test_the_rendered_copy_is_current(self, name):
        text = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
        assert "--to <signer>" in text and "verdicts propose" not in text


class TestInitsWords:
    def test_a_block_already_there_is_rendered_and_a_hand_edit_named(self):
        lines, note = cli_main._init_block_lines([
            {"path": "CLAUDE.md", "status": "current", "written": True},
            {"path": "AGENTS.md", "status": "edited", "written": False},
        ])
        assert lines == ["render the guidelines/index block in CLAUDE.md"]
        assert "AGENTS.md" in note and "--overwrite-local" in note

    def test_nothing_inserted_says_nothing(self):
        assert cli_main._init_block_lines(None) == ([], None)

    def test_a_store_home_names_the_block_as_its_one_repository_file(self):
        closing = cli_main._store_home_closing(
            Path("/store"), [{"path": "CLAUDE.md", "status": "new", "written": True}])
        assert "Nothing of invariant's is in the repository but the guidelines/index " \
               "block in CLAUDE.md" in closing
        assert "/store" in closing

    def test_a_store_home_without_a_block_says_nothing_is_there(self):
        closing = cli_main._store_home_closing(Path("/store"), None)
        assert "Nothing of invariant's is in the repository. Review" in closing

    def test_a_configuration_that_does_not_load_inserts_nothing(self, tmp_path):
        from invariant.core.errors import InvariantError

        assert cli_main._init_guidelines_block(tmp_path, InvariantError("no")) is None

    def test_init_force_renders_the_block_again(self, fresh, capsys):
        assert run(capsys, "init", "--home", "repo", "--ecosystem", "python")[0] == 0
        code, text = run(capsys, "--json", "init", "--home", "repo", "--ecosystem", "python",
                         "--force")
        assert code == 0, text
        assert _json(text)["guidelines_block"] == [
            {"path": "CLAUDE.md", "status": "current", "written": True}]
