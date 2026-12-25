"""BUG_236 and BUG_237: a question an agent filed can be opened where its user
looks, the host's own dialog is refused only where the user can be reached
another way, and alerts that reach no device are said and never count as told.

Put together as a person runs it: a project, its session and a paired phone made
here, the real push channel over a POST that answers what the test says, and the
Mac's banner recorded. Nothing binds, posts or reaches the network.
"""

from __future__ import annotations

import json
import sys
from types import SimpleNamespace

import pytest
from test_oracle_composition import ASKED, Page, ask, billing  # noqa: F401
from test_oracle_web_push import APPLE, ORIGIN, _subscription
from web_seams import builds_seam, speech_seam  # noqa: F401

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core.questionstore import question_store
from invariant.hosts.claude_code import ClaudeCodeHost
from invariant.oracle import push
from invariant.oracle.devices import DeviceStore
from invariant.oracle.home import oracle_home
from invariant.oracle.launchd import web_plist_for
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.webactions import AUDIT_FILE

pytestmark = pytest.mark.skipif(push.unavailable() is not None,
                                reason="cryptography is not installed")

DIALOG = {"tool_name": "AskUserQuestion", "tool_input": {"questions": []}}


@pytest.fixture
def phone(billing, oracle_web):  # noqa: F811
    """Today's page as its paired phone reads it."""
    page = Page(oracle_web)
    page.device = DeviceStore(oracle_home()).devices()[0]
    page.view = lambda: json.loads(page.get("/api/state").body)["view"]
    return page


def turn_on(device) -> None:
    book = push.PushBook(oracle_home())
    book.ensure_key()
    book.subscribe(device.id, push.check_subscription(_subscription()), ORIGIN)


@pytest.fixture
def channels(monkeypatch):
    """The real fan-out with the Mac's banner recorded, and what the push service
    answers next."""
    found = SimpleNamespace(answers=[], posted=[], mac=RecordingNotifier())

    def post(url, body, headers, timeout):
        found.posted.append(url)
        return found.answers.pop(0) if found.answers else 201

    monkeypatch.setattr(cli_main, "_oracle_push_post", lambda: post)

    def made():
        fan = cli_main._real_oracle_notifier()
        fan.channels[0] = ("mac", found.mac)
        return fan

    found.made = made
    monkeypatch.setattr(cli_main, "_oracle_notifier", made)
    return found


def watch(times=1) -> None:
    for _ in range(times):
        assert main(["oracle", "watch", "--once", "--no-chain"]) == 0


def told(question: str) -> bool:
    return "notice" in question_store().get(question).told


def refused(root) -> bool:
    answer = ClaudeCodeHost(root, manifest=cli_main.Context().manifest)._pre_tool_use(
        dict(DIALOG), cli_main.Context())
    return answer.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"


# -- BUG_236: it can be opened where its user looks --------------------------------------------


def test_every_filed_question_opens_from_its_card_and_from_its_sessions_screen(
        phone, tmp_path):
    asked = [ask(tmp_path), ask(tmp_path, {**ASKED, "question": "In which colour?"})]
    view = phone.view()
    (needs,) = [group for group in view["groups"] if group["id"] == "needs"]
    (card,) = needs["cards"]
    for shown in (card, view["details"][card["row"]]):
        for question in asked:
            assert f'"/app/question/?id={question}"' in json.dumps(shown)


# -- BUG_236: the host's own dialog ---------------------------------------------------------------


def test_the_hosts_dialog_is_refused_only_where_the_user_can_be_reached_another_way(
        phone, billing):  # noqa: F811
    assert not refused(billing.root)                    # paired, and no alerts anywhere
    turn_on(phone.device)
    assert refused(billing.root)
    (oracle_home() / push.PUSH_FILE).write_text("[]")
    assert not refused(billing.root)                    # nobody knows, so it is not refused


# -- BUG_237: alerts that reach nobody ----------------------------------------------------------------


def test_a_subscription_the_push_service_dropped_leaves_a_line_that_names_the_device(
        phone, channels, tmp_path):
    turn_on(phone.device)
    channels.answers = [410]
    ask(tmp_path)
    watch()
    assert channels.posted == [APPLE]
    lines = (oracle_home() / AUDIT_FILE).read_text().splitlines()
    (line,) = [one for one in lines
               if json.loads(one).get("device") == phone.device.id]
    assert json.loads(line)["device_name"] == phone.device.name
    assert json.loads(line)["why"] == "gone"
    assert APPLE not in line and "p256dh" not in line


def test_where_no_device_has_alerts_the_page_says_so_and_so_does_doctor(phone):
    def overview() -> str:
        view = phone.view()
        return json.dumps([view["groups"], view["information"]])

    def doctor() -> str:
        warned = set()
        return "\n".join(detail for label, _ok, detail in cli_main._oracle_web_checks(warned)
                         if label == "oracle alerts" and label in warned)

    cli_main._oracle_web_installer().install(
        web_plist_for(sys.executable, oracle_home(), 7341, path="/bin", pin_home=False))
    assert "lerts" in overview() and "alerts" in doctor()
    turn_on(phone.device)
    assert "lerts" not in overview() and doctor() == ""


def test_a_notice_no_device_received_is_not_told_and_the_mac_shows_it_once(
        phone, channels, tmp_path):
    asked = ask(tmp_path)
    watch(3)
    assert len(channels.mac.sent) == 1 and channels.posted == []
    assert not told(asked)
    turn_on(phone.device)
    watch(3)
    assert channels.posted == [APPLE] and told(asked)
    assert len(channels.mac.sent) == 1
