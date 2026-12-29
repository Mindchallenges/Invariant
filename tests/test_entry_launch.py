"""ADR-045 I18B: an entry's model and effort on their way to the window that is opened
for it, and ``queue add`` and ``queue model`` as the composition root lends them.

Through the CLI as a person runs it, in a project of its own. The launcher is the
suite's recorder, so no window opens.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest
import yaml
from test_idea_087_signed_model_entries import (  # noqa: F401 - fixtures
    Phone,
    _signer,
    project,
)
from test_oracle_start_session import (  # noqa: F401 - fixtures
    macos_with_claude,
    successor,
)
from webauthn_fake import Authenticator

from invariant.cli import main as cli
from invariant.cli import setting_wiring
from invariant.cli.main import main
from invariant.core import guidelines, home
from invariant.core import queue as record
from invariant.core.manifest import Manifest
from invariant.core.plainwords import plain
from invariant.core.signingstore import signing_home
from invariant.core.store import JsonStore
from invariant.oracle import settings, slots, stopsheet
from invariant.oracle.home import oracle_home
from invariant.oracle.webactions import AuditLog

#: What a notice about a task's own model and effort is headed.
TOLD = "Model and effort"


def ran(capsys, *argv) -> tuple[int, dict]:
    capsys.readouterr()
    code = main([*argv, "--json"])
    out = capsys.readouterr().out
    return code, json.loads(out) if out.strip() else {}


def by_hand(root, entry: str, **fields) -> None:
    manifest = Manifest.locate(root)
    with record.editing(lambda: record.queue_path(manifest),
                        JsonStore(manifest.state_root)) as queue:
        for name, value in fields.items():
            setattr(queue.find(entry), name, value)


def flags(plan) -> tuple[str, str]:
    argv = list(plan.argv)
    return argv[argv.index("--model") + 1], argv[argv.index("--effort") + 1]


@pytest.fixture
def phone(monkeypatch):
    """One signer, who signs what is asked while the command waits."""
    auth = Authenticator()
    path = home.user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump({"version": 1, "signing": {
        "signers": [_signer(auth).to_dict()], "wait_minutes": 1}}))
    return Phone(auth, monkeypatch)


@pytest.fixture
def windows(project, _no_real_terminal_launch, macos_with_claude, successor):  # noqa: F811
    """Opens a window for an entry in each way there is, and says what each ran on."""
    index = cli._project_index()
    key = index.match("demo").key

    def opened(entry: str | None) -> list[tuple[str, str]]:
        _no_real_terminal_launch.plans.clear()
        cli._real_chain_hands(index).start(key, "chained", "work the next entry", entry)
        cli._chain_resumer(index)(key, str(project), "h9", "work", "carry on", entry)
        return [flags(plan) for plan in _no_real_terminal_launch.plans]

    return opened


class TestTheLaunch:
    def test_a_start_and_a_crash_resume_take_both(self, windows, capsys):
        ran(capsys, "queue", "add", "work", "--model", "sonnet", "--effort", "low")
        assert windows("Q1") == [("sonnet", "low")] * 2

    def test_what_the_entry_does_not_name_is_the_projects_own(self, windows, capsys):
        ran(capsys, "queue", "add", "a", "--effort", "max")
        ran(capsys, "queue", "add", "b")
        assert windows("Q1") == [("opus", "max")] * 2
        assert windows("Q2") == windows(None) == [("opus", "high")] * 2

    def test_a_signed_one_that_was_edited_runs_as_the_project_has_it(
            self, windows, phone, project, capsys, _no_real_notifier):  # noqa: F811
        """Neither half of it is taken, and the user is told once a window, in words, with
        the line it is on a tap away. The ids are for the log."""
        assert ran(capsys, "queue", "add", "Send the invoice again", "--model", "fable",
                   "--effort", "low")[0] == 0
        assert windows("Q1") == [("fable", "low")] * 2
        assert [n for n in _no_real_notifier.sent if n.subtitle == TOLD] == []
        by_hand(project, "Q1", effort="max")
        assert windows("Q1") == [("opus", "high")] * 2
        told = [n for n in _no_real_notifier.sent if n.subtitle == TOLD]
        key = cli._project_index().match("demo").key
        assert len(told) == 2 and (told[0].title, told[0].opens, told[0].message) == (
            "invariant: demo", f"/project/?{urlencode({'project': key})}",
            ("“Send the invoice again” works with the project’s own model and effort, and not "
             "with what was picked for it: your signature for that does not hold any more."))
        assert plain(told[0].message)
        log = capsys.readouterr().err
        assert log.count("Q1 names fable, effort max, and") == 2 and "sr-" in log

    def test_a_queue_nobody_can_read_opens_it_all_the_same(
            self, windows, project, _no_real_notifier):  # noqa: F811
        path = record.queue_path(Manifest.locate(project))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("not json")
        chosen = cli._entry_runs_on(SimpleNamespace(key="k1", name="Demo", root=str(project)), "Q1")
        assert (chosen.model, chosen.effort) == (None, None)
        assert _no_real_notifier.sent[-1].message.startswith("A task works with the project’s own")
        assert "Q1" not in _no_real_notifier.sent[-1].message

    def test_it_goes_by_its_title_on_the_backlog(
            self, project, monkeypatch, capsys, _no_real_notifier):  # noqa: F811
        monkeypatch.setattr("invariant.oracle.reads.item_titles",
                            lambda root: {"sort-them": "Sort the letters by day"})
        ran(capsys, "queue", "add", "sort-them", "--effort", "low")
        by_hand(project, "Q1", effort="endless")
        cli._entry_runs_on(SimpleNamespace(key="k1", name="Demo", root=str(project)), "Q1")
        assert _no_real_notifier.sent[-1].message == (
            "“Sort the letters by day” works with the project’s own model and effort, and not with "
            "what was picked for it: the effort it asks for is not known here.")


class TestTheCommands:
    def test_queue_add_names_both_and_has_them_signed(self, project, phone, capsys):  # noqa: F811
        code, told = ran(capsys, "queue", "add", "work", "--effort", "xhigh", "--sign")
        entry = told["entry"]
        assert (code, entry["effort"], entry["signed"]["by"]) == (0, "xhigh", "owner")
        assert main(["queue", "list"]) == 0
        assert "(effort xhigh, signed by owner)" in capsys.readouterr().out

    def test_queue_add_refuses_a_level_the_host_does_not_know(self, project, capsys):  # noqa: F811
        assert main(["queue", "add", "work", "--effort", "endless"]) == 2
        assert "xhigh" in capsys.readouterr().err

    def test_queue_model_in_the_project_and_from_outside_of_every_one(
            self, project, tmp_path, monkeypatch, capsys):  # noqa: F811
        """A run of the oracle's page begins in a folder of no project."""
        ran(capsys, "queue", "add", "work")
        assert ran(capsys, "queue", "model", "Q1", "sonnet")[1]["entry"]["model"] == "sonnet"
        outside = tmp_path / "outside"
        outside.mkdir()
        monkeypatch.chdir(outside)
        code, told = ran(capsys, "queue", "model", "Q1", "--effort", "low", "--project",
                         str(project))
        assert (code, told["written"]) == (0, True)
        assert (told["entry"]["model"], told["entry"]["effort"]) == ("sonnet", "low")

    def test_the_page_finds_the_request_its_run_filed(
            self, project, phone, monkeypatch, capsys, _no_real_notifier):  # noqa: F811
        ran(capsys, "queue", "add", "work")
        phone.sign = False
        monkeypatch.setenv(setting_wiring.RUN_ENV, "r1")
        code, told = ran(capsys, "queue", "model", "Q1", "--effort", "max", "--sign")
        assert (code, told["written"]) == (1, False)
        assert signing_home().request(told["request"]).run == "r1"
        assert _no_real_notifier.sent == []


def reader():
    index = cli._project_index()
    return cli._oracle_ahead(index, lambda: cli._oracle_scan_document(
        index, cli._oracle_cache(), cli._oracle_gates()), cli._oracle_review_reader(index), build="")


@pytest.fixture
def lent(project):  # noqa: F811
    """The settings' feature as the web agent makes it, with the ports it is handed."""
    made, whole = [], settings.SettingsPage.contribution
    parts = SimpleNamespace(
        audit=AuditLog(oracle_home()),
        index=SimpleNamespace(list=cli._project_index().list, home=oracle_home()),
        signing=SimpleNamespace(desk=None, looked_at=lambda run: False), devices=SimpleNamespace(devices=list),
        reader=reader(), load_rules=guidelines.load)
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(settings.SettingsPage, "contribution",
                        lambda page: made.append(page) or whole(page))
        feature = cli._settings_feature(parts)
    return SimpleNamespace(feature=feature, ports=made[0].ports, reads=parts.reader.read)


def test_the_settings_feature_is_lent_the_line_and_the_alerts(project, lent, capsys):  # noqa: F811
    ran(capsys, "queue", "add", "work", "--effort", "xhigh")
    name = lent.reads().projects[0].key
    _, task = lent.ports.entry_of(f"{name}|stop:Q1")
    assert (task.id, task.effort) == ("Q1", "Extra high")          # said in words
    assert lent.ports.entries.waiting(project, "Q1").effort == "xhigh"
    assert lent.ports.alerts.can() is True
    assert lent.ports.alerts.stands("d1")["on"] is False


def test_the_change_stands_on_a_waiting_task_and_only_with_the_feature(lent, capsys):
    for words in (("Send the letters",), ("Print the letters", "--waits-on", "Q1"),
                  ("Sort the letters", "--propose")):
        ran(capsys, "queue", "add", *words)
    reads = lent.reads()

    def on(entry: str, *features) -> tuple[str, bool]:
        shown = stopsheet.sheet(reads, f"{reads.projects[0].key}|stop:{entry}",
                                lambda subject: slots.actions(features, subject, reads))
        return shown.kind, "model" in [action.id for action in shown.actions]

    assert [on(entry, lent.feature) for entry in ("Q1", "Q2", "Q3")] == [
        ("ready", True), ("waits", True), ("offer", False)]
    assert not any(on(entry)[1] for entry in ("Q1", "Q2", "Q3"))
