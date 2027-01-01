"""The commands a task's sheet runs, as ``invariant`` takes them (ADR-045 I7):
the parser and the joins of the composition root. What each does is held in
``test_queue_verbs`` and ``test_oracle_close_session``."""

from __future__ import annotations

import json

import pytest
from test_adr_027_inc3 import (  # noqa: F401 - fixtures are used by name
    _domain,
    _ledger,
    _scan_without_a_probe,
    project,
)
from test_oracle_close_session import machine, row
from test_oracle_closehost import PID, FakeHost

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core.queue import queue_digest
from invariant.oracle import recommend


@pytest.fixture
def failed(project):  # noqa: F811
    domain = _domain(project)
    for ref in "abc":
        domain.add(ref)
    domain.fail("Q1", "it broke")
    domain.wait_on("Q3", ["Q2"])
    return domain


def _run(capsys, *words) -> tuple[int, dict, str]:
    capsys.readouterr()
    code = main([*words, "--json"])
    said = capsys.readouterr()
    return code, json.loads(said.out) if said.out.strip() else {}, said.err


class TestTheQueuesVerbs:
    def test_each_runs_for_the_queue_it_was_asked_about(self, failed, capsys):
        for words in (["unwait", "Q3"], ["retry", "Q1"], ["done", "Q2", "--reason=-it is in"],
                      ["remove", "Q3", "Q4"]):
            digest = queue_digest(failed.list())
            assert _run(capsys, "queue", *words, "--if-unchanged", "0" * 12)[0] == 2
            assert queue_digest(failed.list()) == digest
            code, said, _ = _run(capsys, "queue", *words, "--if-unchanged", digest)
            assert code == 0 and said["entries"] == [e.to_dict() for e in failed.list().entries]
        assert [e.id for e in failed.list().entries] == ["Q1", "Q2"]

    def test_remove_says_and_refuses_what_it_did(self, failed, capsys):
        assert main(["queue", "remove", "Q2"]) == 2
        assert main(["queue", "remove"]) == 2
        capsys.readouterr()
        assert main(["queue", "remove", "Q3"]) == 0
        assert capsys.readouterr().out.startswith("removed Q3: c\n")
        assert _run(capsys, "queue", "retry", "Q1")[1]["entry"]["added_by"] == "user"
        assert _run(capsys, "queue", "remove", "--retry-of", "Q1")[1]["removed"]["id"] == "Q4"


    def test_a_retry_is_added_by_the_session_it_is_given(self, failed, capsys, monkeypatch):
        """Two stand in one folder, so nothing but ``--id`` says which (IDEA_042)."""
        monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
        for name in ("first", "second"):
            assert main(["session", "start", name]) == 0
        ids = [one["id"] for one in _run(capsys, "session", "list")[1]["sessions"]]
        assert _run(capsys, "queue", "retry", "Q1", "--id", ids[-1])[1]["entry"]["added_by"] == ids[-1]
        assert main(["queue", "remove", "--retry-of", "Q1"]) == 0
        assert _run(capsys, "queue", "retry", "Q1", "--id", "deadbeef")[0] == 2
        assert _run(capsys, "queue", "retry", "Q1")[1]["entry"]["added_by"] == "user"


class TestAWindowsClose:
    @pytest.fixture(autouse=True)
    def _mac(self, monkeypatch, project):  # noqa: F811
        self.fake = FakeHost()
        monkeypatch.setattr(cli_main, "_oracle_host_seams", self.fake.seams)
        monkeypatch.setattr(recommend, "assess", lambda *args: machine(row()))

    def test_by_its_session(self, capsys):
        code, said, _ = _run(capsys, "oracle", "close-host", "--session", "s9")
        assert (code, said["session"], self.fake.signalled) == (0, "s9", [PID])

    def test_not_one_the_chain_follows(self, capsys):
        home = cli_main._project_index().home
        _ledger(home, {"K": {"current": {"id": "C1", "session": "s9"}}})
        code, _, err = _run(capsys, "oracle", "close-host", "--session", "s9")
        assert code != 0 and "would be opened again" in err and self.fake.signalled == []

    @pytest.mark.parametrize("words", [
        ["h1"], ["h1", "--pid", "1"], ["h1", "--session", "s9"], [], ["--session", "s9", "--pid", "1"]])
    def test_one_way_to_name_it(self, words):
        assert main(["oracle", "close-host", *words]) == 2


def test_every_end_reaches_the_history(project):  # noqa: F811
    index = cli_main._project_index()
    step = cli_main._oracle_chain_step(index, None)
    step.ended("K", {"id": "C1", "entry": "Q1"}, "done", 9.0)
    assert cli_main._oracle_history(index).of("K")["Q1"].how == "done"
