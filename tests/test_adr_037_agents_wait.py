"""ADR-037 increment 4: the agents wait for the signature; the guide says how.

Rulings 8 and 9 and DEC_ADR_037_I4. ``feature-architect`` and
``compliance-reviewer`` run a blocking ruling themselves, under ``--json``,
with ``--by`` the signer's name, tell the oracle they wait, rerun the same
command until it is signed, and hand a refusal back; with no signer they
propose the line as before. The rendered agents (what an install writes)
carry the words, and the guide's Signed rulings page is in the toctree and
linked from the oracle page's guide.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from invariant.cli import main as cli_main
from invariant.cli.main import main

REPO = Path(__file__).resolve().parent.parent
AGENTS = Path(cli_main.__file__).resolve().parent.parent / "data" / "agents"
GUIDE = REPO / "docs" / "guide"
WAITING = ("feature-architect", "compliance-reviewer")


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


@pytest.fixture
def rendered(tmp_path, monkeypatch, capsys):
    """Each waiting agent as an install would write it, in a fresh project."""
    root = tmp_path / "proj"
    root.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    capsys.readouterr()
    texts = {}
    for name in WAITING:
        assert main(["agents", "show", name, "--json"]) == 0
        texts[name] = _flat(json.loads(capsys.readouterr().out)["text"])
    return texts


@pytest.mark.parametrize("name", WAITING)
class TestTheAgentsWait:
    def test_the_signer_decides_the_route(self, rendered, name):
        text = rendered[name]
        assert "A blocking ruling, signed on the oracle page" in text
        assert "invariant guidelines signer list" in text
        assert "no signer registered" in text

    def test_only_a_blocking_ruling_is_run(self, rendered, name):
        text = rendered[name]
        assert "Only a blocking ruling is asked for by you" in text
        assert "every other proposal stays a line under `PROPOSED EXCEPTIONS`" in text

    def test_the_command_runs_under_json_by_the_signer(self, rendered, name):
        text = rendered[name]
        assert "`--json`" in text
        assert "never answers a ruling's `[y/N]`" in text
        # ADR-040 D4: the agent asks the signer, never names the ruler.
        assert "`--to <signer>` names the signer the request asks" in text
        assert "Never pass `--by` here" in text

    def test_the_oracle_is_told(self, rendered, name):
        text = rendered[name]
        assert ("invariant session report --outcome needs-user --note \"waiting for the "
                "user's signature: <command> <rule or plug-in>\"") in text
        assert "invariant session report --outcome working --note \"signed: <record id>\"" in text

    def test_it_waits_and_reruns_the_same_command(self, rendered, name):
        text = rendered[name]
        assert "`signing.wait_minutes`" in text
        assert "a timeout above it" in text
        assert "run the *same* command again" in text
        assert "Repeat until it is signed" in text
        assert "neither proceed nor stop to hand back" in text

    def test_never_without_the_signature(self, rendered, name):
        text = rendered[name]
        assert "Nothing is written without a verified signature" in text
        assert "`signed-rulings.jsonl`" in text
        assert "never rerun it blindly" in text

    def test_no_host_is_named(self, rendered, name):
        source = _flat((AGENTS / f"{name}.md").read_text(encoding="utf-8"))
        block = source[source.index("A blocking ruling, signed on the oracle page"):]
        block = block[:block.index("Nothing is written without a verified signature")]
        for word in ("Claude", "iPhone", "phone", "Face ID", "Bash", "run_in_background",
                     "600000"):
            assert word not in block, word


class TestTheProposalsStay:
    def test_the_no_signer_path_proposes_as_before(self):
        for name in WAITING:
            text = _flat((AGENTS / f"{name}.md").read_text(encoding="utf-8"))
            assert "Where it prints `no signer registered`, nothing changes" in text
            assert "Paste that block whole under `PROPOSED EXCEPTIONS`" in text

    def test_the_other_agents_run_no_ruling(self):
        for name in ("backlog-curator", "bug-reproducer"):
            text = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
            assert "signer list" not in text

    def test_the_committed_copies_are_current(self, rendered):
        for name in WAITING:
            copy = _flat((REPO / ".claude" / "agents" / f"{name}.md").read_text(
                encoding="utf-8"))
            assert "A blocking ruling, signed on the oracle page" in copy


class TestTheGuide:
    def test_the_page_is_in_the_toctree_and_linked(self):
        assert (GUIDE / "signed-rulings.md").is_file()
        index = (GUIDE / "index.md").read_text(encoding="utf-8")
        toctree = index[index.index("```{toctree}"):]
        assert "\nsigned-rulings\n" in toctree[:toctree.index("```", 3)]
        assert "(signed-rulings.md)" in (GUIDE / "oracle-web.md").read_text(encoding="utf-8")
        assert "(signed-rulings.md)" in (GUIDE / "agents.md").read_text(encoding="utf-8")

    def test_the_page_names_each_step(self):
        text = _flat((GUIDE / "signed-rulings.md").read_text(encoding="utf-8"))
        for words in ("Register…", "invariant guidelines signer add <pending-id>",
                      "invariant guidelines signer list", "Approve…",
                      "invariant guidelines signer revoke <key-id>", "Sign…",
                      "What the agents do while they wait", "On a timeout",
                      "signing.wait_minutes"):
            assert words in text, words
