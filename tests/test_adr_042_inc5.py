"""ADR-042 increment 5: Open in Terminal (D4, DEC_ADR_042_I5).

``invariant oracle attach <session or host>`` opens a Terminal window running
``tmux attach-session`` for a window invariant launched in tmux, and refuses
any other, naming it (ruling 4). The page offers the same as "Open in
Terminal…" on a session's detail, run as a CLI step through the page's keyed
action path. Closing the attached window only detaches it.

The parts: ``hosts/tmux`` (``TmuxPanes.attachable`` and ``named``, ``attach``),
``hosts/terminal_tabs.open_window``, the scan's ``WindowProbe`` and the host's
``attach`` (``oracle/scan``), the key, offer, step and lookup
(``oracle/attach``), the words (``oracle/panel``), the confirm and the action
(``oracle/webactions``), the button (``oracle/webpage``) and the command
(``cli/main``). Nothing here starts tmux, runs ``osascript`` or signals a
process: every call goes through an injected runner or a replaced seam.
"""

from __future__ import annotations

import json
import subprocess
import urllib.parse

import pytest
from test_adr_042_inc4 import PANES, TTY, _tmux
from test_oracle_host_processes import (  # noqa: F401 - the project fixture
    LIVE,
    OTHER_LIVE,
    Rec,
    RecordProbe,
    project,
    scan,
    transcripts,
)
from test_oracle_scan import HOUR, NOW, rows_of
from test_oracle_web import ENGINE, Clock
from test_oracle_web_actions import PHONE, TABLET
from test_oracle_webpage import _run as _page
from test_oracle_webpage import _state

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import onelook
from invariant.core.errors import InvariantError
from invariant.hosts import claude_code_launch as launch
from invariant.hosts import terminal_tabs, tmux
from invariant.oracle import attach, panel
from invariant.oracle.actions import Actions, RecordingRunner
from invariant.oracle.scan import ROW_HOST, ROW_SESSION, ScanCache
from invariant.oracle.webactions import AUDIT_FILE, AuditLog, RemoteActions

NAME = "invariant-demo-1209-0930"
LINE = f"exec env -u TMUX /opt/bin/tmux attach-session -t ={NAME}"


# -- hosts/tmux: the panes the oracle may attach, by tty and by name ---------------------


class TestTheAttachablePanes:
    def test_each_live_pane_of_an_invariant_session_by_its_tty(self):
        runner_tmux, run = _tmux((0, PANES, ""))
        found = tmux.TmuxPanes(runner_tmux).attachable()
        assert found == {TTY: NAME}
        assert run.calls[0][1:] == ["list-panes", "-a", "-F", tmux.PANE_FORMAT]

    @pytest.mark.parametrize("answer", [(1, "", "no server running on /tmp/tmux-501"),
                                        (0, "", "")])
    def test_no_server_or_no_pane_is_nothing(self, answer):
        assert tmux.TmuxPanes(_tmux(answer)[0]).attachable() == {}

    def test_no_tmux_or_tmux_that_cannot_run_is_nothing(self):
        assert tmux.TmuxPanes(_tmux(found=None)[0]).attachable() == {}
        broken, _ = _tmux(raises=OSError("exec format error"))
        assert tmux.TmuxPanes(broken).attachable() == {}

    def test_a_tty_is_still_found_as_before(self):
        pane = tmux.TmuxPanes(_tmux((0, PANES, ""))[0]).find(TTY)
        assert pane == tmux.Pane(tty=TTY, session=NAME, id="%7", dead=False)

    @pytest.mark.parametrize("target", [NAME, "demo-1209-0930", "demo.1209:0930"])
    def test_a_session_by_its_name_or_its_launch_name(self, target):
        assert tmux.TmuxPanes(_tmux((0, PANES, ""))[0]).named(target) == NAME

    @pytest.mark.parametrize("target", ["my-own", "invariant-nothing", "nothing", ""])
    def test_a_session_not_invariants_or_not_there_is_none(self, target):
        assert tmux.TmuxPanes(_tmux((0, PANES, ""))[0]).named(target) is None

    @pytest.mark.parametrize("target", ["gone", "invariant-gone"])
    def test_a_session_whose_pane_died_is_not_named(self, target):
        """A failed start's paused pane is alive; a pane whose process died has
        nothing to attach to."""
        assert tmux.TmuxPanes(_tmux((0, PANES, ""))[0]).named(target) is None

    def test_no_tmux_names_nothing(self):
        assert tmux.TmuxPanes(_tmux(found=None)[0]).named(NAME) is None


# -- hosts/tmux.attach: a Terminal window running tmux attach --------------------------


class Opener:
    def __init__(self, raises=None):
        self.lines: list[str] = []
        self.raises = raises

    def __call__(self, line):
        self.lines.append(line)
        if self.raises is not None:
            raise self.raises


class TestTheAttach:
    def test_it_checks_the_session_then_opens_the_attach(self):
        runner_tmux, run = _tmux((0, "", ""))
        opener = Opener()
        line = tmux.attach(NAME, opener, runner_tmux)
        assert run.calls == [["/opt/bin/tmux", "has-session", "-t", f"={NAME}"]]
        assert opener.lines == [LINE] and line == LINE

    def test_the_line_runs_as_the_shell_reads_it(self):
        words = LINE.split()
        assert words[:4] == ["exec", "env", "-u", "TMUX"]
        assert words[-3:] == ["attach-session", "-t", f"={NAME}"]
        assert "kill" not in LINE

    @pytest.mark.parametrize("name", ["my-own", "invariant", "", "INVARIANT-x"])
    def test_a_session_invariant_did_not_name_is_refused_before_tmux(self, name):
        runner_tmux, run = _tmux((0, "", ""))
        opener = Opener()
        with pytest.raises(InvariantError, match="only sessions named invariant-"):
            tmux.attach(name, opener, runner_tmux)
        assert run.calls == [] and opener.lines == []

    def test_no_tmux_is_refused_naming_the_fix(self):
        opener = Opener()
        with pytest.raises(InvariantError, match="brew install tmux"):
            tmux.attach(NAME, opener, _tmux(found=None)[0])
        assert opener.lines == []

    def test_a_session_that_ended_is_refused_with_tmuxs_reason(self):
        opener = Opener()
        with pytest.raises(InvariantError, match=f"tmux has no session {NAME}: can't find"):
            tmux.attach(NAME, opener, _tmux((1, "", f"can't find session: {NAME}"))[0])
        assert opener.lines == []

    def test_tmux_that_cannot_run_is_refused(self):
        with pytest.raises(InvariantError, match="tmux could not be run"):
            tmux.attach(NAME, Opener(), _tmux(raises=OSError("exec format error"))[0])

    def test_the_openers_refusal_is_the_attachs(self):
        refused = InvariantError("Terminal did not open a window: not allowed")
        with pytest.raises(InvariantError, match="not allowed"):
            tmux.attach(NAME, Opener(raises=refused), _tmux((0, "", ""))[0])


# -- hosts/terminal_tabs.open_window: a new Terminal window running one line -------------


class OsaRun:
    def __init__(self, code=0, out="", err="", raises=None):
        self.code, self.out, self.err, self.raises = code, out, err, raises
        self.calls: list[tuple[list[str], dict]] = []

    def __call__(self, argv, **kwargs):
        self.calls.append((list(argv), kwargs))
        if self.raises is not None:
            raise self.raises
        return subprocess.CompletedProcess(argv, self.code, self.out, self.err)


class TestTheTerminalOpener:
    def test_the_line_is_an_argument_never_script_text(self, monkeypatch):
        monkeypatch.setenv("CLAUDE_CODE_CHILD_SESSION", "1")
        run = OsaRun()
        terminal_tabs.open_window(LINE, run=run)
        [(argv, kwargs)] = run.calls
        assert argv == ["osascript", "-e", terminal_tabs.OPEN_WINDOW_SCRIPT, LINE]
        assert LINE not in terminal_tabs.OPEN_WINDOW_SCRIPT
        assert "do script (item 1 of argv)" in terminal_tabs.OPEN_WINDOW_SCRIPT
        assert "CLAUDE_CODE_CHILD_SESSION" not in kwargs["env"]
        assert kwargs["timeout"] == launch.OSASCRIPT_TIMEOUT_SECONDS

    def test_automation_not_allowed_says_where_to_allow_it(self):
        run = OsaRun(1, err="Not authorized to send Apple events to Terminal. (-1743)")
        with pytest.raises(InvariantError, match="Automation") as raised:
            terminal_tabs.open_window(LINE, run=run)
        assert LINE in str(raised.value)

    def test_any_other_failure_is_said_with_the_line_to_run_by_hand(self):
        with pytest.raises(InvariantError, match="osascript exited 1") as raised:
            terminal_tabs.open_window(LINE, run=OsaRun(1))
        assert LINE in str(raised.value)

    def test_no_answer_and_no_osascript_are_refusals(self):
        with pytest.raises(InvariantError, match="permission prompt may be waiting"):
            terminal_tabs.open_window(LINE, run=OsaRun(raises=subprocess.TimeoutExpired(
                "osascript", 30)))
        with pytest.raises(InvariantError, match="could not be run"):
            terminal_tabs.open_window(LINE, run=OsaRun(raises=FileNotFoundError("osascript")))


# -- oracle/scan: which live windows are attachable --------------------------------------


class Windows:
    """The scan's ``WindowProbe``: answers in turn, counting each read."""

    def __init__(self, found=None, raises=None):
        self.found = {"ttys004": NAME} if found is None else found
        self.raises = raises
        self.read = 0

    def attachable(self):
        self.read += 1
        if self.raises is not None:
            raise self.raises
        return dict(self.found)

    def named(self, target):
        return NAME if target in (NAME, "demo-1209-0930") else None


@pytest.mark.usefixtures("project")
class TestTheScan:
    def _probe(self):
        return RecordProbe([Rec("h-quiet", LIVE), Rec("h-bound", OTHER_LIVE)],
                           transcripts(**{"h-quiet": NOW - HOUR}))

    def test_a_live_window_in_an_attachable_pane_carries_its_name(self):
        windows = Windows({"ttys004": NAME, "ttys007": "invariant-bound"})
        snapshot = scan(self._probe(), windows=windows)
        assert rows_of(snapshot, ROW_HOST)["h-quiet"].hosts[0].attach == NAME
        session = rows_of(snapshot, ROW_SESSION)["s1"]
        assert session.hosts[0].attach == "invariant-bound"
        assert session.to_dict()["hosts"][0]["attach"] == "invariant-bound"
        assert windows.read == 1

    def test_a_window_in_no_attachable_pane_carries_none(self):
        snapshot = scan(self._probe(), windows=Windows({"ttys999": NAME}))
        assert rows_of(snapshot, ROW_HOST)["h-quiet"].hosts[0].attach is None

    def test_without_the_port_or_with_a_read_that_fails_nothing_is_attachable(self):
        assert rows_of(scan(self._probe()), ROW_HOST)["h-quiet"].hosts[0].attach is None
        failing = Windows(raises=OSError("tmux went away"))
        assert rows_of(scan(self._probe(), windows=failing),
                       ROW_HOST)["h-quiet"].hosts[0].attach is None

    def test_a_window_with_no_tty_or_not_alive_is_not_asked(self):
        windows = Windows()
        probe = RecordProbe([Rec("h-x", 41003)], transcripts(**{"h-x": NOW - HOUR}))
        host = rows_of(scan(probe, windows=windows), ROW_HOST)["h-x"].hosts[0]
        assert host.alive is False and host.attach is None
        assert windows.read == 0

    def test_the_answer_is_of_the_scan_it_is_asked_in(self):
        windows = Windows()
        cache = ScanCache(windows=windows)
        for scans in (1, 2):
            with onelook.look():
                assert cache.attachable("ttys004") == NAME
                assert cache.attachable("ttys004") == NAME
                assert cache.attachable(None) is None
            assert windows.read == scans

    def test_an_answer_that_is_not_a_mapping_is_nothing(self):
        class Odd:
            def attachable(self):
                return ["ttys004"]

        assert ScanCache(windows=Odd()).attachable("ttys004") is None


# -- oracle/attach: the key, the offer, the step and the lookup --------------------------


def _host(host_id="h1", alive=True, attach_name=NAME, tty="ttys004", current=True):
    return {"host_session_id": host_id, "current": current, "alive": alive, "pid": 41001,
            "tty": tty, "attach": attach_name}


def _session(session_id="s1", name="demo-s1", hosts=None, waiting=False):
    signals = ([{"kind": "waiting", "cause": "permission", "alert": True,
                 "severity": "high"}] if waiting else [])
    return {"kind": "session", "project": "K", "project_name": "Heap", "root": "/r",
            "session_id": session_id, "name": name, "state": "isolated", "stage": "working",
            "hosts": [_host()] if hosts is None else hosts, "signals": signals,
            "recommendation": None}


def _orphan(host):
    return {"kind": "host", "project": "K", "project_name": "Heap", "root": "/r",
            "hosts": [host], "signals": [], "recommendation": None}


def _doc(*rows, root="/r", projects=None):
    found = projects or [{"project": {"key": "K", "name": "Heap", "root": root},
                          "rows": list(rows)}]
    return {"now": NOW, "projects": found}


KEY = "K|s1|attach"


class TestTheKey:
    def test_it_is_the_rows_key_with_attach_after_it(self):
        assert attach.action_key("K|s1") == KEY
        assert attach.parse_key(KEY) == "K|s1"
        assert attach.job_row(KEY) == "K|s1"

    def test_a_row_key_with_bars_in_it_round_trips(self):
        row = "K|worktree:/w/a|b"
        assert attach.parse_key(attach.action_key(row)) == row

    @pytest.mark.parametrize("key", ["K|s1", "K|chain:pause", "attach", "|attach", "K|attach",
                                     "K|review:overturn:s1:r", "K|s1|attach:x"])
    def test_anything_else_is_not_an_attach(self, key):
        assert attach.parse_key(key) is None


class TestTheOffer:
    def test_a_live_attachable_window_offers_it(self):
        assert attach.offer(_session()) == KEY

    @pytest.mark.parametrize("hosts", [
        [_host(attach_name=None)], [_host(alive=False)], [_host(alive=None)],
        [_host(current=False)], [],
    ])
    def test_any_other_window_offers_nothing(self, hosts):
        assert attach.offer(_session(hosts=hosts)) is None

    def test_an_orphan_window_offers_it_by_its_own_key(self):
        row = _orphan(_host("h9"))
        assert attach.offer(row) == "K|host:h9|attach"


class TestTheStep:
    def test_it_is_oracle_attach_of_the_window_in_the_projects_root(self):
        derived = attach.derive(_doc(_session()), KEY)
        assert derived.argv == ("invariant", "oracle", "attach", "h1")
        assert derived.cwd == "/r" and derived.name == "Heap" and derived.project == "K"
        assert derived.facts == {"window": NAME, "host": "h1"}

    def test_a_row_gone_a_window_gone_or_not_attachable_is_refused(self):
        assert "not there any more" in attach.derive(_doc(), KEY)
        gone = attach.derive(_doc(_session(hosts=[_host(alive=False)])), KEY)
        assert "not running any more" in gone
        plain = attach.derive(_doc(_session(hosts=[_host(attach_name=None)])), KEY)
        assert "not in a tmux session invariant launched" in plain

    def test_not_an_attach_key(self):
        assert "is not an Open in Terminal" in attach.derive(_doc(_session()), "K|s1")


class TestTheLookup:
    @pytest.mark.parametrize("target", ["s1", "demo-s1", "h1"])
    def test_a_session_by_id_or_name_or_a_window_by_its_host_id(self, target):
        found = attach.find(_doc(_session()), target)
        assert found == attach.Window(name=NAME, host="h1", project="Heap",
                                      label="session demo-s1 in Heap")

    def test_an_orphan_window_by_its_host_id(self):
        found = attach.find(_doc(_orphan(_host("h9"))), "h9")
        assert found.name == NAME and found.label == "window h9 in Heap"

    def test_an_earlier_window_of_a_session_is_the_one_named(self):
        row = _session(hosts=[_host("h1", attach_name="invariant-new"),
                              _host("h0", current=False)])
        assert attach.find(_doc(row), "h0").name == NAME
        assert attach.find(_doc(row), "s1").name == "invariant-new"

    def test_nothing_named_is_none(self):
        assert attach.find(_doc(_session()), "nobody") is None

    def test_a_window_not_in_invariants_tmux_is_refused_by_name(self):
        row = _session(hosts=[_host(attach_name=None, tty="ttys004")])
        why = attach.find(_doc(row), "s1")
        assert why == ("session demo-s1 in Heap runs on terminal ttys004, not in a tmux "
                       "session invariant launched; only those can be attached (ADR-042 "
                       "ruling 4). Nothing was opened")
        no_tty = attach.find(_doc(_session(hosts=[_host(attach_name=None, tty=None)])), "s1")
        assert "runs on no terminal invariant can see" in no_tty

    def test_a_session_with_no_live_window_is_refused(self):
        why = attach.find(_doc(_session(hosts=[_host(alive=False)])), "s1")
        assert why == "session demo-s1 in Heap has no live Claude window. Nothing was opened"

    def test_two_rows_that_answer_are_refused_naming_each(self):
        other = {"project": {"key": "L", "name": "Dash", "root": "/d"},
                 "rows": [{**_session(name="twin"), "project": "L"}]}
        mine = {"project": {"key": "K", "name": "Heap", "root": "/r"},
                "rows": [_session(name="twin")]}
        why = attach.find(_doc(projects=[mine, other]), "twin")
        assert why.startswith("twin names 2 windows: session twin in Heap, session twin in Dash")


# -- oracle/panel: the detail's button and the words -------------------------------------


class TestTheWords:
    def _detail(self, row, acting=True):
        view = panel.view(_doc(row), acting=acting)
        return view["details"]["K|s1"]

    def test_an_attachable_window_offers_open_in_terminal(self):
        assert self._detail(_session())["attach"] == {"text": "Open in Terminal…", "row": KEY}

    def test_a_waiting_row_offers_it_too(self):
        assert self._detail(_session(waiting=True))["attach"]["row"] == KEY

    def test_a_read_only_page_or_a_plain_window_offers_nothing(self):
        assert self._detail(_session(), acting=False)["attach"] is None
        assert self._detail(_session(hosts=[_host(attach_name=None)]))["attach"] is None

    def test_the_confirm_words(self):
        derived = attach.derive(_doc(_session()), KEY)
        words = panel.attach_confirm_words(derived.name, derived.facts, derived.argv,
                                           derived.cwd, now=NOW)
        assert words["title"] == "Open it in Terminal?"
        assert words["sentence"] == (
            f"Opens a Terminal window on the Mac showing this Claude window ({NAME}). "
            "Closing that window only detaches it; Claude keeps running.")
        assert words["button"] == "Open in Terminal"
        assert words["command"] == "invariant oracle attach h1"
        assert words["place"] == "In Heap › main checkout"
        assert words["destructive"] is False and words["deletes"] == []

    def test_the_result_names_the_deed(self):
        assert panel.step_words(["invariant", "oracle", "attach", "h1"]).run == (
            "Open in Terminal")
        assert (("oracle", "attach"), "attach") in panel._COMMANDS


# -- oracle/webactions: the confirm and the action ---------------------------------------


class World:
    def __init__(self, tmp_path):
        self.home = tmp_path / "home"
        self.home.mkdir()
        self.root = tmp_path / "proj"
        self.root.mkdir()
        self.clock = Clock(NOW)
        self.runner = RecordingRunner(status=0, output="opened a Terminal window\n")
        self.actions = Actions(runner=self.runner, environ=lambda: {"PATH": "/bin"},
                               strip=lambda env: env)
        self.document = _doc(_session(), root=str(self.root))
        self.tokens = iter(f"tok{n:04d}" for n in range(10_000))
        self.remote = RemoteActions(
            self.actions, lambda key: json.loads(json.dumps(self.document)),
            AuditLog(self.home, clock=self.clock), clock=self.clock, timer=self.clock,
            spawn=lambda work: work(), token=lambda: next(self.tokens))

    def audit(self):
        path = self.home / AUDIT_FILE
        return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


class TestTheAction:
    def test_the_confirm_then_the_act_runs_oracle_attach_keyed_by_the_row(self, world):
        shown = world.remote.confirm(PHONE, KEY)
        assert shown.status == 200, shown.body
        assert shown.body["words"]["title"] == "Open it in Terminal?"
        assert shown.body["subject"] == "Heap"
        answer = world.remote.act(PHONE, KEY, shown.body["nonce"])
        assert answer.status == 202, answer.body
        argv, cwd, _ = world.runner.calls[0]
        assert argv == ("invariant", "oracle", "attach", "h1") and cwd == str(world.root)
        assert answer.body["job"]["row"] == "K|s1"
        assert [e["event"] for e in world.audit()] == ["start", "done"]

    def test_the_job_shows_in_the_rows_recent(self, world):
        nonce = world.remote.confirm(PHONE, KEY).body["nonce"]
        world.remote.act(PHONE, KEY, nonce)
        view = panel.view(world.document, acting=True, jobs=world.remote.recent(PHONE))
        assert view["details"]["K|s1"]["recent"][0]["text"].startswith("Open in Terminal")

    def test_a_window_that_moved_since_the_confirm_runs_nothing(self, world):
        nonce = world.remote.confirm(PHONE, KEY).body["nonce"]
        world.document = _doc(_session(hosts=[_host("h2")]), root=str(world.root))
        answer = world.remote.act(PHONE, KEY, nonce)
        assert answer.status == 409 and "changed since it was confirmed" in answer.body["error"]
        assert world.runner.calls == []

    def test_a_window_gone_since_the_confirm_runs_nothing(self, world):
        nonce = world.remote.confirm(PHONE, KEY).body["nonce"]
        world.document = _doc(_session(hosts=[_host(alive=False)]), root=str(world.root))
        answer = world.remote.act(PHONE, KEY, nonce)
        assert answer.status == 409 and "not running any more" in answer.body["error"]
        assert world.runner.calls == []

    def test_a_plain_window_is_refused_at_the_confirm(self, world):
        world.document = _doc(_session(hosts=[_host(attach_name=None)]),
                              root=str(world.root))
        body = world.remote.confirm(PHONE, KEY).body
        assert body["nonce"] is None and "not in a tmux session" in body["refused"]

    def test_a_root_that_is_gone_is_refused_at_the_confirm(self, world):
        world.document = _doc(_session(), root=str(world.root / "gone"))
        body = world.remote.confirm(PHONE, KEY).body
        assert body["nonce"] is None and "does not exist" in body["refused"]

    def test_the_nonce_is_the_devices_and_the_rows(self, world):
        nonce = world.remote.confirm(PHONE, KEY).body["nonce"]
        assert world.remote.act(TABLET, KEY, nonce).status == 403
        assert world.runner.calls == []

    def test_one_action_on_the_row_at_a_time(self, world):
        world.remote.spawn = lambda work: None
        first = world.remote.confirm(PHONE, KEY).body["nonce"]
        second = world.remote.confirm(PHONE, KEY).body["nonce"]
        assert world.remote.act(PHONE, KEY, first).status == 202
        answer = world.remote.act(PHONE, KEY, second)
        assert answer.status == 409 and "already running" in answer.body["error"]

    def test_a_failed_read_is_a_503(self, world):
        world.remote.fresh = lambda key: (_ for _ in ()).throw(OSError("disk"))
        assert world.remote.confirm(PHONE, KEY).status == 503
        nonce = world.remote.confirms.issue(PHONE.id, KEY, world.remote._as_step(
            attach.derive(world.document, KEY))).nonce
        assert world.remote.act(PHONE, KEY, nonce).status == 503


# -- cli/main: invariant oracle attach ---------------------------------------------------


class Attached:
    def __init__(self, raises=None):
        self.names: list[str] = []
        self.raises = raises

    def __call__(self, name):
        self.names.append(name)
        if self.raises is not None:
            raise self.raises
        return f"exec env -u TMUX /opt/bin/tmux attach-session -t ={name}"


@pytest.fixture
def command(monkeypatch):
    """``oracle attach`` over a document, a windows port and an attach that open nothing."""
    state = {"document": _doc(_session(), _orphan(_host("h9", attach_name=None)))}
    attached = Attached()
    monkeypatch.setattr(cli_main, "_oracle_attach_read", lambda: state["document"])
    monkeypatch.setattr(cli_main, "_oracle_windows", lambda: Windows())
    monkeypatch.setattr(cli_main, "_oracle_attach", attached)
    return state, attached


class TestTheCommand:
    def test_a_session_opens_attached_to_its_window(self, command, capsys):
        _, attached = command
        assert main(["oracle", "attach", "demo-s1"]) == 0
        out = capsys.readouterr().out
        assert attached.names == [NAME]
        assert f"opened a Terminal window attached to {NAME} (session demo-s1 in Heap)" in out
        assert "closing that window only detaches it; Claude keeps running" in out

    def test_json_names_what_it_attached(self, command, capsys):
        assert main(["oracle", "attach", "h1", "--json"]) == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["name"] == NAME and payload["host_id"] == "h1"
        assert payload["project"] == "Heap" and payload["target"] == "h1"

    def test_a_window_not_in_invariants_tmux_is_refused_and_nothing_opens(self, command,
                                                                          capsys):
        _, attached = command
        assert main(["oracle", "attach", "h9"]) == 1
        err = capsys.readouterr().err
        assert "window h9 in Heap runs on terminal ttys004, not in a tmux session" in err
        assert attached.names == []

    def test_a_target_no_row_answers_may_name_invariants_own_session(self, command, capsys):
        _, attached = command
        assert main(["oracle", "attach", "demo-1209-0930"]) == 0
        assert attached.names == [NAME]
        assert f"(tmux session {NAME})" in capsys.readouterr().out

    def test_a_target_nothing_answers_is_a_usage_error(self, command, capsys):
        _, attached = command
        assert main(["oracle", "attach", "nobody"]) == 2
        assert "nothing to attach is named 'nobody'" in capsys.readouterr().err
        assert attached.names == []

    def test_the_attachs_refusal_is_the_commands(self, command, monkeypatch, capsys):
        monkeypatch.setattr(cli_main, "_oracle_attach",
                            Attached(raises=InvariantError("tmux has no session x")))
        assert main(["oracle", "attach", "s1"]) == 1
        assert "tmux has no session x" in capsys.readouterr().err

    def test_the_oracles_own_read_reaches_the_windows_port(self, monkeypatch):
        windows = Windows()
        monkeypatch.setattr(cli_main, "_oracle_windows", lambda: windows)
        cache = cli_main._oracle_cache()
        assert cache.windows is windows

    def test_the_real_seams_are_tmuxs_and_terminals(self, monkeypatch):
        assert isinstance(cli_main._real_oracle_windows(), tmux.TmuxPanes)
        seen = {}

        def fake_attach(name, opener, runner=None):
            seen.update(name=name, opener=opener)
            return "line"

        monkeypatch.setattr(tmux, "attach", fake_attach)
        assert cli_main._real_oracle_attach(NAME) == "line"
        assert seen == {"name": NAME, "opener": terminal_tabs.open_window}

    def test_the_read_is_every_registered_project_assessed(self, monkeypatch):
        from invariant.oracle import recommend
        from invariant.oracle import scan as scan_module

        monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())
        monkeypatch.setattr(scan_module, "scan_all", lambda index, cache=None: [])
        monkeypatch.setattr(recommend, "assess", lambda snapshots, now: {"projects": []})
        assert cli_main._oracle_attach_read() == {"projects": []}


# -- oracle/webpage: the button ----------------------------------------------------------

pytestmark_page = pytest.mark.skipif(ENGINE is None, reason="no JavaScript engine runs here")

_CONFIRM = {"row": KEY, "nonce": "N1", "refused": None, "lines": ["run x"], "kind": "run",
            "subject": "Heap", "expires_in": 120,
            "words": {"title": "Open it in Terminal?", "sentence": "Opens…",
                      "button": "Open in Terminal", "command": "invariant oracle attach h1",
                      "place": "In Heap", "cwd": "/r", "env": [], "launch": None,
                      "destructive": False, "deletes_heading": "", "deletes": [],
                      "checked": []}}


@pytestmark_page
class TestThePage:
    def test_the_detail_offers_it_and_a_tap_opens_its_confirm(self):
        result = _page({"/api/state": [200, _state([_session(waiting=True)])],
                        "/api/confirm": [200, _CONFIRM]}, r"""
  find(screen(), (n) => n.className === "card tap").fire("click");
  const button = texts(screen(), "attach-open");
  withClass(screen(), "attach-open")[0].fire("click");
  await settle();
  say({button: button,
       fetched: fetched.filter((u) => u.startsWith("/api/confirm")),
       title: texts(sheet(), "sheet-title")});""")
        assert result["button"] == ["Open in Terminal…"]
        assert result["fetched"] == ["/api/confirm?row=" + urllib.parse.quote(KEY, safe="")]
        assert result["title"] == ["Open it in Terminal?"]

    def test_a_plain_window_has_no_button(self):
        row = _session(hosts=[_host(attach_name=None)], waiting=True)
        result = _page({"/api/state": [200, _state([row])]}, r"""
  find(screen(), (n) => n.className === "card tap").fire("click");
  say({button: texts(screen(), "attach-open")});""")
        assert result == {"button": []}
