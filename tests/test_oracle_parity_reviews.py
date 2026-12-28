"""The app against today's page, item 11 of the parity list (ADR-045 I27): every landing with
what was found, one that landed under the user's pass, and a finding sent back whose follow-up
stands on the line.

The landings are files, read by the real reader and asked for over ``/api/v1``.
"""

from __future__ import annotations

import pytest
from inspections_page import LandedMac, excepted, judged, many, passed
from test_oracle_reads import NOW

from invariant.core.verdicts import followup_title

RULE = "parts.one-job"
KEY = "/k/Billing|s1"


@pytest.fixture
def mac(tmp_path):
    return LandedMac(tmp_path)


def test_item_11_every_landing_with_what_was_found(tmp_path):
    """None the reader has is missing in the list, each once, and each opens with every finding
    that stands."""
    mac = LandedMac(tmp_path, "Billing", "Website", "Letters")
    many(mac)
    shown = mac.list()
    listed = [one["landing"] for one in shown["worth"]] + [
        one["landing"] for days in shown["clear"] for one in days["landings"]]
    read = {one["id"]: one for one in mac.reader.read(mac.document())["landings"]}
    assert sorted(listed) == sorted(read) and len(read) == 8
    for key, known in read.items():
        landing = mac.landing(key)
        assert (landing["name"], landing["at"]) == (known["project"], known["at"])
        stands = {group["id"]: len(group["findings"]) for group in landing["groups"]}
        assert stands == {status: n for status, n in known["counts"].items() if n and status != "total"}
        assert all(one["found"] and one["by"] for group in landing["groups"] for one in group["findings"])
        assert {"name": "Commit", "value": known["commit"] or "It was not kept."} in landing["technical"]
        assert {"name": "Task", "value": known["session"]} in landing["technical"]


@pytest.mark.parametrize("more, says", [
    ({"records": [passed("ui.says-what")]}, "You gave “Each screen says what is asked” a one-time pass."),
    ({"records": [excepted(RULE)]}, "You allowed one place to break “Each part has one job”."),
    ({"forced": ["docs.updated"]}, "You let it go past a checkpoint."),
])
def test_item_11_one_that_landed_under_the_users_pass(mac, more, says):
    """Said in the list and on the landing itself, beside a fail as without one."""
    mac.land(judged(RULE), **more)
    mac.land(judged("tests.first", "fail"), sid="s2", ago=60.0, **more)
    failed, clean = mac.list()["worth"]
    assert (clean["why"], clean["more"]) == ("Landed under your pass", says)
    assert failed["why"] == "Landed with 1 fail" and failed["more"].endswith(says)
    for key in (KEY, "/k/Billing|s2"):
        assert mac.landing(key)["passes"] == [says]


def test_item_11_a_finding_sent_back_whose_follow_up_stands_on_the_line(mac):
    mac.land(judged(RULE), judged("code.names"))
    key = mac.landing()["groups"][0]["findings"][0]["back"]
    asked = mac.confirm(key, "It has two.")
    done = mac.act(key, asked["nonce"])
    assert (done["ok"], done["headline"], done["line"]) == (
        True, "Sent back", ("Its follow-up stands first on the project’s line, with your note. It took "
                            f"{done['line'].split()[-2]} s."))
    ((argv, _cwd, _env),) = [call[:3] for call in mac.runner.calls]
    assert argv == ("invariant", "guidelines", "verdicts", "overturn", "s1", RULE, "--note", "It has two.")
    # What that command puts on the line, as the recorder does not.
    mac.sent_back(RULE)
    (follow_up,) = mac.queues["Billing"]
    commit = mac.reader.read(mac.document())["landings"][0]["commit"]
    assert follow_up.brief.startswith(followup_title(RULE, commit, "s1")) and follow_up.state == "queued"
    (one,) = mac.list()["worth"]
    assert (one["landing"], one["why"], one["more"]) == (
        KEY, "You sent 1 finding back", "Its follow-up is not done yet.")
    landing = mac.landing()
    back, other = landing["groups"][0]["findings"]
    assert (back["stands"], back["back"], back["why_not"]) == (
        "back", None, "You sent it back. Its follow-up is not done yet.")
    assert other["back"] and landing["passes"] == ["You sent 1 finding back. Its follow-up is not done yet."]
    assert landing["at"] < NOW
