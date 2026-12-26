"""IDEA_087: a queue entry on a model at or above the minimum model is signed.

ADR-037 increment 7 (rulings 16 to 24, DEC_ADR_037_D22 to D28). The model
line (``core/modelline``), the signing block's ``minimum_model`` and
``model_ladder`` (``core/home``), the host's defaults (``hosts/claude_code``),
an entry's ``model`` and ``signed`` (``core/queue``), the gate in the queue's
writes and its launch question (``domains/queue``), the CLI's adapter over the
signed route (``cli/signed_entries``), ``queue add --model`` (``cli/main``) and
``queue model`` (``cli/commands/queue``; the effort beside it is in
``test_adr_045_entry_effort``), and the entry carried to every launch
(``oracle/chainstep``, ``cli/session_next``). The phone is ``webauthn_fake``'s
passkey, signing from the sleep seam, as in the ruling tests.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from test_oracle_start_session import (  # noqa: F401 - fixtures
    macos_with_claude,
    successor,
)
from webauthn_fake import RP_ID, Authenticator

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import home
from invariant.core import queue as queue_record
from invariant.core.errors import ManifestError, StateError, UsageError
from invariant.core.manifest import Manifest
from invariant.core.modelline import ModelLine
from invariant.core.signing import (
    Assertion,
    SignedRecord,
    Signer,
    SigningRefused,
    verify_record,
)
from invariant.core.signingstore import signing_home
from invariant.core.store import JsonStore
from invariant.domains.queue import QueueDomain

LADDER = ("haiku", "sonnet", "opus", "fable")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
NOW = 1_764_500_000.0


def _line(minimum="fable", ladder=LADDER) -> ModelLine:
    return ModelLine(ladder, minimum)


# -- fixtures ---------------------------------------------------------------------------


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", "-C", str(root), *argv], check=True, capture_output=True)


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    _git(root, "init", "-q", "-b", "master")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "manifest")
    return root


def _signer(auth: Authenticator, name: str = "owner") -> Signer:
    return Signer(name=name, key_id=auth.key_id, public_key=auth.public_key, rp_id=RP_ID,
                  added="2026-11-30")


def _config(signers=(), **signing) -> None:
    path = home.user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {"version": 1,
            "signing": {"signers": [s.to_dict() for s in signers], "wait_minutes": 1,
                        **signing}}
    path.write_text(yaml.safe_dump(body))


class Phone:
    """The sleep seam: the first sleep signs every open request, as the user would."""

    def __init__(self, auth: Authenticator | None, monkeypatch, *, sign: bool = True) -> None:
        self.auth = auth
        self.now = NOW
        self.sign = sign
        monkeypatch.setattr(cli_main, "_signing_clock", lambda: self.now)
        monkeypatch.setattr(cli_main, "_signing_sleep", self.sleep)

    def sleep(self, seconds: float) -> None:
        self.now += seconds
        if self.sign:
            self.sign_open()

    def sign_open(self) -> None:
        desk = signing_home()
        for request in desk.open_requests(int(self.now)):
            if desk.signature(request.id) is None:
                desk.put_signature(
                    request.id, Assertion.from_dict(self.auth.get(request.challenge())),
                    at=int(self.now))


@pytest.fixture
def auth():
    return Authenticator()


@pytest.fixture
def signer(auth):
    _config([_signer(auth)])
    return _signer(auth)


def _run(capsys, *argv: str) -> tuple[int, dict]:
    capsys.readouterr()
    code = main([*argv, "--json"])
    out = capsys.readouterr().out
    return code, (json.loads(out) if out.strip() else {})


def _queue(root: Path) -> queue_record.Queue:
    manifest = Manifest.locate(root)
    return queue_record.read_queue(queue_record.queue_path(manifest))


def _open_requests() -> list:
    return signing_home().open_requests(int(NOW))


# -- the model line (core/modelline, D22) -------------------------------------------------


class TestTheModelLine:
    def test_a_model_at_or_above_the_minimum_needs_a_signature(self):
        line = _line("fable")
        assert line.needs_signature("fable") is True
        assert line.needs_signature("claude-FABLE-5") is True

    def test_a_model_below_the_minimum_or_none_needs_nothing(self):
        line = _line("fable")
        assert [line.needs_signature(m) for m in ("opus", "sonnet", "haiku", None, "", "  ")] \
            == [False] * 6

    def test_moving_the_minimum_moves_the_line(self):
        assert _line("opus").needs_signature("opus") is True
        assert _line("opus").needs_signature("sonnet") is False
        assert _line("sonnet").needs_signature("fable") is True

    def test_an_unknown_model_fails_closed(self):
        assert _line("fable").needs_signature("gpt-9") is True

    def test_a_minimum_on_no_rung_signs_every_named_model(self):
        line = _line("mystery")
        assert line.needs_signature("haiku") is True
        assert line.needs_signature(None) is False

    def test_no_minimum_needs_nothing(self):
        assert _line(None).needs_signature("fable") is False

    def test_a_text_stands_on_its_highest_rung(self):
        line = _line("fable")
        assert line.rung("opus-or-fable") == 3
        assert line.rung("Sonnet") == 1
        assert line.rung("gpt") is None

    def test_why_names_the_model_and_the_key(self):
        why = _line("fable").why("fable")
        assert "fable" in why and "signing.minimum_model" in why
        assert "no rung" in _line("fable").why("gpt-9")
        assert "no rung" in _line("mystery").why("opus")


# -- the signing block and the host's defaults (D22) ---------------------------------------


class TestTheSigningBlock:
    def test_it_reads_the_minimum_and_the_ladder(self):
        _config(minimum_model="opus", model_ladder=["small", "opus", "big"])
        loaded = home.load_user_config()
        assert home.minimum_model_of(loaded) == "opus"
        assert home.model_ladder_of(loaded) == ("small", "opus", "big")

    def test_unset_keys_read_as_none(self):
        _config()
        loaded = home.load_user_config()
        assert home.minimum_model_of(loaded) is None
        assert home.model_ladder_of(loaded) is None

    @pytest.mark.parametrize("signing, key", [
        ({"minimum_model": 3}, "minimum_model"),
        ({"minimum_model": ""}, "minimum_model"),
        ({"minimum_model": "a\nb"}, "minimum_model"),
        ({"model_ladder": "fable"}, "model_ladder"),
        ({"model_ladder": ["opus", "OPUS"]}, "model_ladder"),
        ({"model_ladder": [""]}, "model_ladder"),
        ({"model_ladder": [1]}, "model_ladder"),
    ])
    def test_a_malformed_line_is_refused_naming_the_key(self, signing, key):
        _config(**signing)
        with pytest.raises(ManifestError, match=f"signing.{key}"):
            home.load_user_config()

    def test_the_host_ships_the_ladder_and_the_minimum(self, project):
        from invariant.hosts.claude_code import (
            MODEL_LADDER,
            SIGNED_MINIMUM_MODEL,
            ClaudeCodeHost,
        )

        assert MODEL_LADDER == LADDER and SIGNED_MINIMUM_MODEL == "fable"
        assert ClaudeCodeHost.MODEL_LADDER == LADDER
        assert cli_main.host_model_line(Manifest.locate(project)) == (LADDER, "fable")

    def test_a_host_with_no_adapter_draws_no_line(self):
        class Other:
            def get(self, key, default=None):
                return "other" if key == "host.kind" else default

        assert cli_main.host_model_line(Other()) == ((), None)


# -- the record (core/queue, D23, D25, D26) ------------------------------------------------


class TestTheRecord:
    def test_model_and_signed_round_trip_and_are_left_out_unset(self, tmp_path):
        q = queue_record.Queue()
        q.add("a", added_by="user", model="fable", signed={"by": "owner"})
        q.add("b", added_by="user")
        path = tmp_path / "queue.json"
        queue_record.write_queue(path, q)
        raw = json.loads(path.read_text())
        assert raw["entries"][0]["model"] == "fable"
        assert raw["entries"][0]["signed"] == {"by": "owner"}
        assert "model" not in raw["entries"][1] and "signed" not in raw["entries"][1]
        again = queue_record.read_queue(path)
        assert again.entries[0].model == "fable"

    @pytest.mark.parametrize("model", [3, "", "two words", ["fable"]])
    def test_a_model_that_is_not_one_word_is_refused_at_read(self, tmp_path, model):
        path = tmp_path / "queue.json"
        path.write_text(json.dumps({"version": 1, "entries": [
            {"id": "Q1", "ref": "a", "model": model}]}))
        with pytest.raises(StateError, match="model"):
            queue_record.read_queue(path)

    def test_session_entry_is_the_newest_that_started_or_continued_it(self):
        q = queue_record.Queue()
        first = q.add("work", added_by="user", model="opus")
        first.state, first.session = "started", "s1"
        q.add("other", added_by="user", model="sonnet")
        cont = q.add("the-s1", added_by="s1", resumes="s1", model="fable")
        assert queue_record.session_entry(q, "s1") is cont
        assert queue_record.session_entry(q, "s9") is None
        assert queue_record.session_entry(q, None) is None

    def test_the_plan_page_names_a_model_and_its_signature(self):
        q = queue_record.Queue()
        q.add("a", added_by="user", model="fable", signed={"by": "owner"})
        q.add("b", added_by="user", model="opus")
        q.add("c", added_by="user")
        page = queue_record.render_page(q, source="docs/queue.json", needs=set(),
                                        is_item=lambda ref: False)
        assert "queued, model fable, signed" in page
        assert "queued, model opus\n" in page
        assert "     - queued\n" in page


class TestTheRecordCheck:
    """``core/queue.signature_problem``: each way a record fails to hold its entry."""

    def _entry(self, payload=None, command="queue add", project="demo", **fields):
        from invariant.core.signing import Confirmation

        q = queue_record.Queue()
        entry = q.add(fields.pop("ref", "work"), added_by="user", model="fable",
                      brief=fields.pop("brief", None), resumes=fields.pop("resumes", None))
        plan = Confirmation(command=command, project=project, files=(), shown=(),
                            question="?", payload=payload if payload is not None else {
                                "ref": entry.ref, "brief": entry.brief, "model": "fable"})
        entry.signed = {"by": "owner", "request": "abc",
                        "record": _record(plan, request="abcdef012345").to_dict()}
        return q, entry

    def test_a_record_that_holds_has_no_problem(self):
        q, entry = self._entry()
        assert queue_record.signature_problem(entry, q, "demo", lambda r: None) is None

    @pytest.mark.parametrize("kwargs, why", [
        ({"project": "other"}, "another project"),
        ({"command": "guidelines except"}, "not an entry"),
        ({"payload": {"ref": "work", "brief": None, "model": "opus"}}, "another model"),
        ({"payload": {"ref": "else", "brief": None, "model": "fable"}}, "another ref"),
        ({"payload": {"ref": "work", "brief": None, "model": "fable", "entry": "Q9"}},
         "another entry"),
        ({"payload": {"ref": "work", "brief": None, "model": "fable", "resumes": "s9"}},
         "another session"),
    ])
    def test_a_record_for_something_else_does_not_hold(self, kwargs, why):
        q, entry = self._entry(**kwargs)
        assert why in queue_record.signature_problem(entry, q, "demo", lambda r: None)

    def test_a_record_that_does_not_read_does_not_hold(self):
        q, entry = self._entry()
        entry.signed["record"] = {"id": "sr-x"}
        assert "does not read" in queue_record.signature_problem(entry, q, "demo",
                                                                 lambda r: None)

    def test_no_signed_block_is_no_signature(self):
        q, entry = self._entry()
        entry.signed = "forged"
        assert queue_record.signature_problem(entry, q, "demo", lambda r: None) == (
            "it carries no signature")


# -- the CLI: queue add --model (D23) ------------------------------------------------------


class TestQueueAdd:
    def test_unsigned_it_writes_nothing_and_files_a_request(self, project, auth, signer,
                                                           monkeypatch, capsys):
        Phone(auth, monkeypatch, sign=False)
        code, out = _run(capsys, "queue", "add", "design it", "--model", "fable")
        assert code == 1
        assert out["refused"] == "not signed yet" and out["written"] is False
        requests = _open_requests()
        assert [r.id for r in requests] == [out["request"]]
        assert requests[0].plan["command"] == "queue add"
        assert requests[0].plan["payload"]["model"] == "fable"
        assert _queue(project).entries == []

    def test_signed_it_is_written_with_its_model_signer_and_request(self, project, auth,
                                                                   signer, monkeypatch,
                                                                   capsys):
        Phone(auth, monkeypatch)
        code, out = _run(capsys, "queue", "add", "design it", "--model", "fable",
                         "--brief", "design the thing")
        assert code == 0
        (entry,) = _queue(project).entries
        assert (entry.ref, entry.model, entry.state, entry.mode) == (
            "design it", "fable", "queued", None)
        assert entry.signed["by"] == "owner"
        record = SignedRecord.from_dict(entry.signed["record"])
        assert record.id == "sr-" + entry.signed["request"]
        assert verify_record(record, [signer]).key_id == auth.key_id
        assert record.plan["payload"]["brief"] == "design the thing"
        assert out["entry"]["model"] == "fable"

    def test_a_rerun_after_signing_finds_the_request(self, project, auth, signer, monkeypatch,
                                                    capsys):
        phone = Phone(auth, monkeypatch, sign=False)
        _code, first = _run(capsys, "queue", "add", "design it", "--model", "fable")
        phone.sign_open()
        code, _out = _run(capsys, "queue", "add", "design it", "--model", "fable")
        assert code == 0
        assert _queue(project).entries[0].signed["request"] == first["request"]

    def test_a_model_below_the_line_needs_no_signature(self, project, signer, capsys):
        code, _out = _run(capsys, "queue", "add", "plain work", "--model", "opus")
        assert code == 0
        (entry,) = _queue(project).entries
        assert entry.model == "opus" and entry.signed is None
        assert _open_requests() == []

    def test_raising_or_lowering_the_minimum_moves_the_line(self, project, auth, monkeypatch,
                                                          capsys):
        _config([_signer(auth)], minimum_model="opus")
        Phone(auth, monkeypatch, sign=False)
        code, out = _run(capsys, "queue", "add", "work", "--model", "opus")
        assert code == 1 and out["refused"] == "not signed yet"
        _config([_signer(auth)], minimum_model="fable")
        code, _out = _run(capsys, "queue", "add", "work", "--model", "opus")
        assert code == 0 and _queue(project).entries[0].signed is None

    def test_each_entry_needs_its_own_signature(self, project, auth, signer, monkeypatch,
                                               capsys):
        Phone(auth, monkeypatch)
        assert _run(capsys, "queue", "add", "one", "--model", "fable")[0] == 0
        assert _run(capsys, "queue", "add", "two", "--model", "fable")[0] == 0
        first, second = _queue(project).entries
        assert first.signed["request"] != second.signed["request"]
        assert first.signed["record"]["nonce"] != second.signed["record"]["nonce"]
        assert [r.plan["payload"]["ref"] for r in signing_home()._requests()] \
            in (["one", "two"], ["two", "one"])

    def test_an_unknown_model_fails_closed(self, project, auth, signer, monkeypatch, capsys):
        Phone(auth, monkeypatch, sign=False)
        code, out = _run(capsys, "queue", "add", "work", "--model", "mystery-model")
        assert code == 1 and out["refused"] == "not signed yet"

    def test_with_no_signer_it_is_refused_with_a_reason(self, project, capsys):
        _config()
        code, out = _run(capsys, "queue", "add", "work", "--model", "fable")
        assert code == 1 and out["written"] is False
        assert "no signer is registered" in out["refused"]
        assert "guidelines signer" in out["refused"]
        assert _queue(project).entries == [] and _open_requests() == []

    def test_at_a_terminal_it_still_takes_the_signed_route(self, project, capsys,
                                                           monkeypatch):
        _config()
        monkeypatch.setattr(cli_main, "_stdin_is_terminal", lambda: True)
        monkeypatch.setattr("builtins.input", lambda prompt="": "y")
        assert main(["queue", "add", "work", "--model", "fable"]) == 1
        assert "no signer is registered" in capsys.readouterr().out
        assert _queue(project).entries == []

    def test_a_forbidden_model_is_refused(self, project, signer, capsys):
        assert main(["queue", "add", "work", "--model", "claude-haiku-4"]) == 2
        assert "forbidden-model list" in capsys.readouterr().err
        assert _queue(project).entries == []

    @pytest.mark.parametrize("model", ["two words", "-x", " "])
    def test_a_model_of_the_wrong_shape_is_refused(self, project, signer, model, capsys):
        assert main(["queue", "add", "work", f"--model={model}"]) == 2
        assert "an entry's model is one word" in capsys.readouterr().err
        assert _queue(project).entries == []

    def test_a_held_ref_is_refused_before_anything_is_filed(self, project, auth, signer,
                                                           monkeypatch, capsys):
        Phone(auth, monkeypatch, sign=False)
        assert main(["queue", "add", "work"]) == 0
        assert main(["queue", "add", "work", "--model", "fable"]) == 2
        assert "already on the queue" in capsys.readouterr().err
        assert _open_requests() == []

    def test_the_list_names_the_model_and_the_signer(self, project, auth, signer,
                                                    monkeypatch, capsys):
        Phone(auth, monkeypatch)
        _run(capsys, "queue", "add", "work", "--model", "fable")
        capsys.readouterr()
        assert main(["queue", "list"]) == 0
        assert "(model fable, signed by owner)" in capsys.readouterr().out

    def test_a_retry_takes_the_failed_entrys_model_and_needs_its_own_signature(
            self, project, auth, signer, monkeypatch, capsys):
        phone = Phone(auth, monkeypatch)
        _run(capsys, "queue", "add", "work", "--model", "fable")
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as q:
            q.mark("Q1", "failed", reason="the launch failed")
        phone.sign = False
        code, out = _run(capsys, "queue", "add", "work", "--retry-of", "Q1")
        assert code == 1 and out["refused"] == "not signed yet"
        phone.sign_open()
        assert _run(capsys, "queue", "add", "work", "--retry-of", "Q1")[0] == 0
        failed, retry = _queue(project).entries
        assert retry.model == "fable" and retry.retry_of == "Q1"
        assert retry.signed["request"] != failed.signed["request"]


# -- the CLI: queue model, the switch (D24) ------------------------------------------------


class TestQueueModel:
    def test_an_unsigned_switch_changes_nothing_and_files_a_request(self, project, auth,
                                                                   signer, monkeypatch,
                                                                   capsys):
        Phone(auth, monkeypatch, sign=False)
        assert main(["queue", "add", "work", "--model", "opus"]) == 0
        code, out = _run(capsys, "queue", "model", "Q1", "fable")
        assert code == 1 and out["refused"] == "not signed yet"
        assert _queue(project).entries[0].model == "opus"
        (request,) = _open_requests()
        assert request.plan["command"] == "queue model"
        assert request.plan["payload"]["entry"] == "Q1"

    def test_a_signed_switch_is_applied(self, project, auth, signer, monkeypatch, capsys):
        Phone(auth, monkeypatch)
        assert main(["queue", "add", "work"]) == 0
        code, out = _run(capsys, "queue", "model", "Q1", "fable")
        assert code == 0 and out["entry"]["model"] == "fable"
        entry = _queue(project).entries[0]
        assert entry.model == "fable" and entry.signed["by"] == "owner"

    def test_below_the_line_or_cleared_it_drops_the_signature(self, project, auth, signer,
                                                             monkeypatch, capsys):
        Phone(auth, monkeypatch)
        _run(capsys, "queue", "add", "work", "--model", "fable")
        assert _run(capsys, "queue", "model", "Q1", "sonnet")[0] == 0
        entry = _queue(project).entries[0]
        assert entry.model == "sonnet" and entry.signed is None
        assert _run(capsys, "queue", "model", "Q1", "--clear")[0] == 0
        assert _queue(project).entries[0].model is None

    def test_only_a_queued_entry_switches(self, project, signer, capsys):
        assert main(["queue", "add", "work"]) == 0
        assert main(["queue", "done", "Q1", "--reason", "done by hand"]) == 0
        assert main(["queue", "model", "Q1", "opus"]) == 2
        assert "only a queued entry switches" in capsys.readouterr().err

    def test_a_model_and_clear_together_are_refused(self, project, signer, capsys):
        assert main(["queue", "add", "work"]) == 0
        assert main(["queue", "model", "Q1", "opus", "--clear"]) == 2
        assert "not both" in capsys.readouterr().err
        assert main(["queue", "model", "Q1"]) == 2
        assert "name the model or the effort" in capsys.readouterr().err


# -- the domain: the gate, the continuation and the launch (D25, D26, D28) ------------------


class FakeModels:
    """The queue's ``EntryModels`` port, as the suite supplies it."""

    def __init__(self, line=None, *, record=None, refuse=None,
                 project="demo") -> None:
        self._line = line if line is not None else _line("fable")
        self.record = record
        self.refuse = refuse
        self._project = project
        self.signed: list = []
        self.verified: list = []
        #: The host's effort levels, and what the last signature asked before it is spent.
        self.levels: tuple = EFFORTS
        self.ready = None

    def line(self):
        return self._line

    def efforts(self):
        return self.levels

    def forbidden(self):
        return ("haiku",)

    def project(self):
        return self._project

    def sign(self, confirmation, by, ready=None):
        self.signed.append((confirmation, by))
        self.ready = ready
        if self.refuse is not None:
            raise self.refuse
        return self.record(confirmation)

    def verify(self, record):
        self.verified.append(record)


def _record(confirmation, request="abcdef012345", who="owner") -> SignedRecord:
    return SignedRecord(id="sr-" + request, digest=confirmation.digest(), who=who, when=1,
                        nonce="n-" + request, key_id="k", authenticator_data="a",
                        client_data_json="c", signature="s", plan=confirmation.to_dict())


def _domain(root: Path, models=None) -> QueueDomain:
    manifest = Manifest.locate(root)
    return QueueDomain(manifest, JsonStore(manifest.state_root), models=models)


class TestTheDomain:
    def test_with_no_port_an_entry_naming_a_model_is_refused(self, project):
        with pytest.raises(UsageError, match="model"):
            _domain(project).add("work", model="opus")

    def test_a_refused_signature_writes_nothing(self, project):
        models = FakeModels(refuse=SigningRefused("not this time"))
        with pytest.raises(SigningRefused, match="not this time"):
            _domain(project, models).add("work", model="fable")
        assert _domain(project).list().entries == []

    def test_the_plan_names_the_add_without_an_entry_id(self, project):
        models = FakeModels(record=_record)
        _domain(project, models).add("work", model="fable", brief="do it", by="owner")
        ((confirmation, by),) = models.signed
        assert by == "owner" and confirmation.command == "queue add"
        assert confirmation.question == "Add this entry on fable?"
        assert confirmation.files == ()
        assert "entry" not in confirmation.payload
        assert any("signing.minimum_model" in line for line in confirmation.shown)

    def test_a_continuation_takes_the_sessions_model_and_files_its_own_request(self,
                                                                            project):
        models = FakeModels(record=_record)
        domain = _domain(project, models)
        first = domain.add("work", model="fable")
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as q:
            q.mark(first.id, "started", session="s1")
        cont = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert cont.model == "fable" and cont.signed["by"] == "owner"
        confirmation = models.signed[-1][0]
        assert confirmation.command == "session next"
        assert confirmation.payload["resumes"] == "s1"
        again = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert again.id == cont.id and len(models.signed) == 2

    def test_an_unsigned_continuation_is_refused_and_queues_nothing(self, project):
        models = FakeModels(record=_record)
        domain = _domain(project, models)
        first = domain.add("work", model="fable")
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as q:
            q.mark(first.id, "started", session="s1")
        models.refuse = SigningRefused("not signed yet: request abc still waits")
        with pytest.raises(SigningRefused, match="not signed yet"):
            domain.add_continuation("s1", "the-task-s1", "resume it")
        assert [e.id for e in domain.list().entries] == [first.id]

    def test_a_continuation_below_the_line_needs_nothing(self, project):
        models = FakeModels(record=_record)
        domain = _domain(project, models)
        first = domain.add("work", model="sonnet")
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as q:
            q.mark(first.id, "started", session="s1")
        cont = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert cont.model == "sonnet" and cont.signed is None and models.signed == []

    def test_the_launch_uses_a_model_below_the_line_as_it_stands(self, project):
        models = FakeModels(record=_record)
        domain = _domain(project, models)
        domain.add("work", model="opus")
        chosen = domain.launch_model("Q1")
        assert (chosen.model, chosen.note) == ("opus", None)
        assert domain.launch_model(None).model is None

    def test_the_launch_uses_a_signed_model_once_it_verifies(self, project):
        models = FakeModels(record=_record)
        domain = _domain(project, models)
        domain.add("work", model="fable")
        chosen = domain.launch_model("Q1")
        assert (chosen.model, chosen.note) == ("fable", None)
        assert len(models.verified) == 1

    def test_a_hand_written_model_runs_on_the_default(self, project):
        models = FakeModels(record=_record)
        domain = _domain(project, models)
        domain.add("work")
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as q:
            q.find("Q1").model = "fable"
        chosen = domain.launch_model("Q1")
        assert chosen.model is None
        assert "carries no signature" in chosen.note and "default model" in chosen.note

    def test_a_copied_signature_runs_on_the_default(self, project):
        models = FakeModels(record=_record)
        domain = _domain(project, models)
        domain.add("one", model="fable")
        domain.add("two")
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as q:
            q.find("Q2").model = "fable"
            q.find("Q2").signed = dict(q.find("Q1").signed)
        assert "carried by" in domain.launch_model("Q2").note

    def test_a_signature_for_another_model_runs_on_the_default(self, project):
        models = FakeModels(record=_record)
        domain = _domain(project, models)
        domain.add("work", model="fable")
        models._line = _line("opus")
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as q:
            q.find("Q1").model = "opus"
        assert "another model" in domain.launch_model("Q1").note

    def test_a_signature_that_does_not_verify_runs_on_the_default(self, project):
        models = FakeModels(record=_record)
        domain = _domain(project, models)
        domain.add("work", model="fable")

        def refuse(record):
            raise SigningRefused("the key was revoked")

        models.verify = refuse
        assert "does not verify" in domain.launch_model("Q1").note

    def test_an_unreadable_line_runs_on_the_default(self, project):
        models = FakeModels(record=_record)
        domain = _domain(project, models)
        domain.add("work", model="fable")

        def broken():
            raise ManifestError("the user config cannot be read")

        models.line = broken
        assert "could not be read" in domain.launch_model("Q1").note

    def test_an_unknown_entry_runs_on_the_default(self, project):
        assert _domain(project, FakeModels(record=_record)).launch_model("Q9").model is None

    def test_a_switch_raced_by_an_edit_writes_nothing(self, project):
        models = FakeModels()
        domain = _domain(project, models)
        domain.add("work", brief="first")
        manifest = Manifest.locate(project)

        def edit_then_sign(confirmation):
            with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                      JsonStore(manifest.state_root)) as q:
                q.find("Q1").brief = "changed"
            return _record(confirmation)

        models.record = edit_then_sign
        with pytest.raises(UsageError, match="changed while"):
            domain.set_model("Q1", "fable")
        assert domain.list().find("Q1").model is None

    def test_with_no_port_the_launch_runs_on_the_default(self, project):
        _domain(project, FakeModels(record=_record)).add("work", model="fable")
        assert _domain(project).launch_model("Q1").model is None


# -- every launch carries the entry (D26) --------------------------------------------------


def _known(root: Path) -> SimpleNamespace:
    """The project at ``root`` as the oracle's index has it."""
    return SimpleNamespace(key="k1", name="Demo", root=str(root))


class TestTheLaunch:
    def test_the_cli_resolves_a_verified_entry_model(self, project, auth, signer,
                                                     monkeypatch, capsys):
        Phone(auth, monkeypatch)
        _run(capsys, "queue", "add", "work", "--model", "fable")
        _run(capsys, "queue", "add", "plain", "--model", "opus")
        _run(capsys, "queue", "add", "none")
        assert cli_main._entry_runs_on(_known(project), "Q1").model == "fable"
        assert cli_main._entry_runs_on(_known(project), "Q2").model == "opus"
        assert cli_main._entry_runs_on(_known(project), "Q3").model is None
        assert cli_main._entry_runs_on(_known(project), None).model is None

    def test_a_forged_entry_runs_on_the_default_and_the_user_is_told(
            self, project, signer, _no_real_notifier, capsys):
        assert main(["queue", "add", "work"]) == 0
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as q:
            q.find("Q1").model = "fable"
        assert cli_main._entry_runs_on(_known(project), "Q1").model is None
        (sent,) = _no_real_notifier.sent
        assert sent.message == (
            "“work” works with the project’s own model and effort, and not with what was picked "
            "for it: it needs your passkey for that, and you gave none.")
        assert "Q1" in capsys.readouterr().err

    def test_a_chained_start_and_a_crash_resume_launch_on_the_entrys_model(
            self, project, auth, signer, monkeypatch, capsys, _no_real_terminal_launch,
            macos_with_claude, successor):  # noqa: F811
        Phone(auth, monkeypatch)
        _run(capsys, "queue", "add", "work", "--model", "fable")
        index = cli_main._project_index()
        key = index.match("demo").key
        cli_main._real_chain_hands(index).start(key, "chained", "work the next entry", "Q1")
        cli_main._chain_resumer(index)(key, str(project), "h9", "work", "carry on", "Q1")
        cli_main._real_chain_hands(index).start(key, "plain", "work the next entry", None)
        models = [plan.argv[list(plan.argv).index("--model") + 1]
                  for plan in _no_real_terminal_launch.plans]
        assert models == ["fable", "fable", "opus"]

    def test_a_notice_that_fails_is_said_on_stderr(self, project, signer,
                                                    _no_real_notifier, capsys):
        assert main(["queue", "add", "work"]) == 0
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as q:
            q.find("Q1").model = "fable"
        _no_real_notifier.fail = True
        capsys.readouterr()
        assert cli_main._entry_runs_on(_known(project), "Q1").model is None
        assert "the notice was not sent" in capsys.readouterr().err

    def test_a_queue_that_cannot_be_read_runs_on_the_default(self, project, signer,
                                                            _no_real_notifier):
        manifest = Manifest.locate(project)
        path = queue_record.queue_path(manifest)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("not json")
        assert cli_main._entry_runs_on(_known(project), "Q1").model is None
        assert _no_real_notifier.sent[-1].message == (
            "A task works with the project’s own model and effort, and not with what was picked "
            "for it: that could not be read.")

    def test_a_users_chain_start_passes_its_entry_to_the_start(self, tmp_path):
        from invariant.oracle.chain import Candidate, ChainSettings
        from invariant.oracle.chainstep import ChainHands, ChainStep
        from invariant.oracle.notify import RecordingNotifier

        home_dir = tmp_path / "home"
        home_dir.mkdir()
        started: list = []

        def start(key, label, prompt, entry):
            started.append(entry)
            return {"name": f"demo-{label}", "pid": 4242}

        hands = ChainHands(start=start, begin=lambda key, entry, ref: entry or "Q9",
                           mark=lambda *a, **k: None, fail=lambda *a: None)
        step = ChainStep(home_dir, hands, RecordingNotifier(), reader=lambda root: _Inputs(),
                         session_end=lambda root, sid: "live", pid_alive=lambda pid: True,
                         log=lambda message: None)
        step.start_now("/state/demo", "demo", "/work/demo",
                       Candidate("queue", "work", entry="Q7"), ChainSettings(), NOW)
        assert started == ["Q7"]

    def test_the_hand_over_passes_its_candidates_entry(self):
        from invariant.cli.session_next import CliHandOverHands, HandOverParts
        from invariant.oracle.chain import Candidate

        started: list = []

        def start(key, label, prompt, entry):
            started.append((key, entry))
            return {"name": "demo", "pid": 7}

        def unused(*args, **kwargs):  # pragma: no cover - the launch asks none of these
            raise AssertionError("not asked by the launch")

        parts = HandOverParts(
            key="k", name="demo", root="/work/demo", session=unused, machine=None,
            sessions=unused, queue=unused, step=None, limits=unused, inputs=unused,
            start=start, host_of=unused, alive=unused, end_process=unused,
            end_window=unused, facts=unused, type=unused, notify=unused, record=unused)
        CliHandOverHands(parts).launch(
            Candidate("queue", "the-task-s1", entry="Q7", brief="resume it", resumes="s1"))
        assert started == [("k", "Q7")]


class _Inputs:
    """What ``chain.read_inputs`` answers, empty."""

    def __init__(self) -> None:
        from invariant.oracle.chain import ChainSettings

        self.queue = queue_record.Queue()
        self.ready: list = []
        self.settings = ChainSettings()
        self.unreproduced: dict = {}
        self.items: dict = {}


# -- the design agent follows (D27) --------------------------------------------------------


class TestTheAgentTemplate:
    def test_the_parent_instruction_names_the_keys_and_no_model(self):
        from invariant.core.agents import parse

        text = (Path(cli_main.__file__).parents[1] / "data" / "agents"
                / "feature-architect.md").read_text(encoding="utf-8")
        source = parse(text, "feature-architect")
        assert "signed model" in source.description
        assert "host.tier_map" in source.description
        assert "invariant queue list" in source.description
        for name in LADDER:
            assert name not in source.description.lower()
