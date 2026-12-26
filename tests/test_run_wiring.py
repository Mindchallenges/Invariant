"""ADR-045 I26C: what every feature that begins a command from the app needs of this Mac:
that its own requests have no card, whichever feature was made first; the check of a
passkey's answer; and a private file for the words a command reads."""

from __future__ import annotations

import stat
from types import SimpleNamespace

import pytest

from invariant.cli import run_wiring
from invariant.oracle.contract.shared import RunSignature


class Signing:
    """The page's signing desk, as far as the runs ask it."""

    def __init__(self, status=200):
        self.desk = SimpleNamespace(open_requests=lambda now: [], signature=lambda one: None)
        self.looked_at = lambda run: run == "another page's"
        self.status, self.asked = status, []

    def sign(self, sent, rp_id):
        self.asked.append((sent, rp_id))
        return self.status, {}


class Runs:
    def __init__(self, signing, *names):
        self.runs = [run_wiring.signed_runs(
            signing, lambda argv, env: SimpleNamespace(poll=lambda: None), lambda: 0.0,
            lambda line: None, variable="RUN", named=name) for name in names]


def test_what_a_run_asks_is_looked_at_whichever_feature_was_made_first():
    signing = Signing()
    ids = [one.begin("t", "phone", ["x"], None).id
           for one in Runs(signing, "setting", "task-added", "signer-removal").runs]
    assert len(set(ids)) == 3 and all(map(signing.looked_at, ids))
    assert signing.looked_at("another page's") and not signing.looked_at("nobody's")


@pytest.mark.parametrize("status, why", [
    (200, None), (409, "This passkey did not fit. Nothing was signed. Try again.")])
def test_a_passkeys_answer_is_checked_by_the_pages_own_desk(status, why):
    signing = Signing(status)
    sent = RunSignature("r1", "k1", "YQ", "Yg", "cw")
    assert run_wiring.signs(signing)(sent, "mac.example") == why
    assert signing.asked == [({"request": "r1", "assertion": {
        "key_id": "k1", "authenticator_data": "YQ", "client_data_json": "Yg",
        "signature": "cw"}}, "mac.example")]


def test_without_a_secure_connection_no_passkey_is_taken():
    signing = Signing()
    why = run_wiring.signs(signing)(RunSignature("r1", "k1", "", "", ""), None)
    assert why == "This page has no secure connection, so it cannot ask for your passkey."
    assert signing.asked == []


class TestThePrivateFile:
    WORDS = "Send the invoice again.\r\nÀ Ada, “today”.\n"

    @pytest.fixture
    def folder(self, tmp_path):
        return tmp_path / "web" / "handed"

    def test_it_is_there_for_as_long_as_its_command_runs(self, tmp_path, folder):
        handed = run_wiring.HandedFiles(tmp_path, "task").hold(self.WORDS)
        assert not folder.exists()
        handed.before()
        assert handed.path.parent == folder and handed.path.name.startswith("task-")
        assert handed.path.read_bytes().decode() == self.WORDS
        assert stat.S_IMODE(handed.path.stat().st_mode) == 0o600
        assert stat.S_IMODE(folder.stat().st_mode) == 0o700
        handed.after()
        handed.after()
        assert list(folder.iterdir()) == []

    def test_two_never_meet(self, tmp_path):
        files = run_wiring.HandedFiles(tmp_path, "task")
        assert files.hold("a").path != files.hold("a").path

    def test_what_a_start_before_left_goes_and_no_others(self, tmp_path, folder):
        folder.mkdir(parents=True)
        for name in ("task-a.txt", ".task-a.txt.tmp", "rule-b.yaml", "tasks.json"):
            (folder / name).write_text("old")
        run_wiring.HandedFiles(tmp_path, "task")
        assert sorted(one.name for one in folder.iterdir()) == ["rule-b.yaml", "tasks.json"]

    def test_one_that_cannot_be_deleted_raises_nothing(self, tmp_path):
        """It is called while the runs are held: a raise there would hold up every other."""
        handed = run_wiring.HandedFiles(tmp_path, "task").hold("a")
        handed.path.mkdir(parents=True)
        handed.after()
        assert handed.path.is_dir()
