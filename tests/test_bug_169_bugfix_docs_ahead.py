"""Repro for BUG_169 — see the work-item entry.

Fails while the defect is live. When the fix lands, delete the
expected-failure wrapper; the assertion must then pass unchanged.

The bugfix lane's natural order — triage, read the docs, write the design
documents while reproducing, record red, fix, record green — must reach
``verifying`` without ``docs.ahead_of_code`` refusing it. The contract
(docs/architecture/state_model.rst, ADR-032 increment 3): "The design
documents are proven ahead of the code at the boundary where the build
begins." In the bugfix lane the build begins at ``fixing``.
"""

from __future__ import annotations

from pathlib import Path

from test_domains import git_project

from invariant.core.errors import GateFailure
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain

RULE = "docs.ahead_of_code"
DOC = "docs/architecture/overview.md"
SOURCE = "src/app/core.py"


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_BUG_169_docs_written_while_reproducing_let_the_fix_reach_verifying(tmp_path):
    m = git_project(
        tmp_path / "proj",
        {
            "version": 1,
            "project": {"name": "demo", "ecosystems": ["python"]},
            "enforcement": {"profile": "standard"},
            # Red while reproducing (a selector), green afterwards (the suite).
            "commands": {
                "test_one": "echo '1 failed' {selector}; exit 1",
                "test": "echo '1 passed'; exit 0",
            },
        },
    )
    root = m.root
    session = SessionDomain(m).start("bug-169")
    pipelines = PipelineDomain(m)
    pipelines.start(session.id, methodology="bugfix", cwd=root)

    def advance(target: str) -> str:
        pipeline, _ = pipelines.advance(
            session.id, target, session=session.to_dict(), cwd=root
        )
        return pipeline.state

    # Triage: read the docs that own the area, then go reproduce.
    pipelines.record_docs_read(session.id, str(root / DOC))
    assert advance("reproducing") == "reproducing"

    # While reproducing, before any source edit: write the design document.
    write(root, DOC, "# Overview\n\nThe core component, as the fix will change it.\n")
    write(root, "tests/test_symptom.py", "def test_symptom():\n    assert 0\n")
    pipelines.run_tests(
        session.id, phase="reproducing", selectors=["tests/test_symptom.py"], cwd=root
    )
    assert advance("fixing") == "fixing"

    # The fix: source edited only now, and green recorded.
    write(root, SOURCE, "x = 1\n")
    write(root, "tests/test_symptom.py", "def test_symptom():\n    assert 1\n")
    pipelines.run_tests(session.id, phase="fixing", cwd=root)

    # The symptom: the advance into verifying is refused by docs.ahead_of_code.
    try:
        state = advance("verifying")
    except GateFailure as refused:
        blockers = {
            v.rule_id: v.verdict.message for v in refused.verdicts if v.blocks
        }
        assert RULE not in blockers, blockers[RULE]
        raise
    assert state == "verifying"
