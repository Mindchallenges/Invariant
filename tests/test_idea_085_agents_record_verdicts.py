"""IDEA_085: agents record their guideline verdicts; a signature only where they cannot.

ADR-037 ruling 15, DEC_ADR_037_D21 (amending D20 and ruling 14).

- **The engine** already lets the reviewer record its own verdicts: with a
  signer registered, ``guidelines verdicts submit`` records them, files no
  signing request, writes no ``signed`` and satisfies
  ``guidelines.verdicts_complete``. Nothing waits on a signature.
- **The reviewer** (its package-data source and this repository's rendered
  copy) runs ``verdicts submit`` itself and proceeds, and proposes for
  signing only where its host refused that command for permission.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import pytest
from test_adr_037_signed_verdicts import (  # noqa: F401 - `review` is a fixture
    BOTH,
    _config,
    _evidence,
    _signer,
    review,
)
from test_agent_bodies import commands_in, section, source_text
from webauthn_fake import Authenticator

from invariant.cli.main import main
from invariant.core.agents import parse
from invariant.core.signingstore import signing_home

SUBMIT = "invariant guidelines verdicts submit <file.json> --json"
PROPOSE = "invariant guidelines verdicts propose <file.json> --by <signer> --json"
RENDERED = (
    Path(__file__).resolve().parents[1]
    / ".claude"
    / "agents"
    / "compliance-reviewer.md"
)


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class TestTheEngineNeedsNoSignature:
    @pytest.mark.usefixtures("review")
    def test_a_submission_with_a_signer_registered_records_and_files_nothing(
        self, tmp_path, capsys
    ):
        _config([_signer(Authenticator())])
        path = tmp_path / "verdicts.json"
        entries = [{k: v for k, v in entry.items() if k != "read"} for entry in BOTH]
        path.write_text(json.dumps(entries), encoding="utf-8")
        capsys.readouterr()
        assert main(["guidelines", "verdicts", "submit", str(path), "--json"]) == 0
        body = json.loads(capsys.readouterr().out)
        assert {r["rule"] for r in body["recorded"]} == {
            "data.single-open",
            "data.closed",
        }
        assert signing_home().open_requests(int(time.time())) == []
        evidence = _evidence(Path.cwd())
        assert all("signed" not in v for v in evidence["verdicts"])
        assert "signatures" not in evidence
        assert main(["check", "guidelines.verdicts_complete"]) == 0


class TestTheReviewerRecordsItsOwnVerdicts:
    def test_step_four_submits_first_and_proposes_only_after(self):
        named = commands_in(section("compliance-reviewer", "phase-2"))
        assert SUBMIT in named
        assert named.index(SUBMIT) < named.index(PROPOSE)

    def test_it_proceeds_and_never_waits_on_an_accepted_submission(self):
        text = flat(section("compliance-reviewer", "phase-2"))
        assert "for a verdict on your own review" not in text
        assert "refused for permission" in text
        assert "files no signing request" in text

    def test_the_report_says_none_signed_by_default(self):
        text = flat(section("compliance-reviewer", "phase-9"))
        assert "not signed: no signer registered" not in text
        assert "none: recorded with verdicts submit" in text

    def test_the_description_waits_on_verdicts_only_for_a_permission_refusal(self):
        description = parse(
            source_text("compliance-reviewer"), "compliance-reviewer"
        ).description
        assert "never reports, but while" not in description
        assert "refused its own verdict submission for permission" in description

    def test_the_rendered_copy_carries_the_new_route(self):
        text = flat(RENDERED.read_text(encoding="utf-8"))
        assert SUBMIT in text
        assert "for a verdict on your own review" not in text
        assert "none: recorded with verdicts submit" in text
