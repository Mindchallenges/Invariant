"""ADR-044 increment 1: what stops the work, and the ways past it, run for real.

``core/blocked`` turns a guideline gate that failed into cases, and each way it
offers has its command run here through the CLI, at a terminal that says yes,
in a scratch repository (``adr_044_shop``). A way that is offered must then
clear the case; one that is not must be refused, or leave the gate where it
was. What follows a pass is shown by landing it and changing the file again.
"""

from __future__ import annotations

import pytest
import yaml
from adr_044_shop import (
    BODY,
    CASES,
    GATES,
    KNOWN,
    NOTE,
    RULES,
    RULESET,
    Shop,
    build,
    git,
    put,
)

from invariant.core import rules
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.rules import KnownList, RuleContext, load_ruleset

FORCE = "force"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return build(tmp_path_factory.mktemp("shop") / "proj")


@pytest.fixture
def shop(built, capsys, monkeypatch) -> Shop:
    one = Shop(built, capsys, monkeypatch)
    one.begin()
    return one


def offers(choices: dict) -> dict[str, dict]:
    return {way["id"]: way for way in choices["offers"]}


def broken(shop: Shop, name: str) -> dict:
    case = CASES[name]
    shop.change(case.write, case.test)
    stopped = shop.stopped()
    assert set(stopped) == {case.rule}
    return stopped[case.rule]


@pytest.fixture(scope="module")
def told() -> dict[str, dict]:
    """What each kind of broken rule was told once: the ways are the same each
    time, and what a test types changes the project alone."""
    return {}


def broken_as_told(shop: Shop, name: str, told: dict[str, dict]) -> dict:
    if name not in told:
        told[name] = broken(shop, name)
    else:
        shop.change(CASES[name].write, CASES[name].test)
    return told[name]


# -- each kind of rule offers exactly the ways that work -----------------------------------------

#: What each kind may be passed by, beside the fix and the step pushed through.
OPEN = {
    "regex": {"once", "line", "file", "warn", "retire"},
    "markers": {"once", "line", "file", "warn", "retire"},
    "imports": {"once", "line", "file", "warn", "retire"},
    "fitness": {"once", "file", "warn", "retire"},
    "pair": {"once", "file", "warn", "retire"},
    "registry": {"once", "file", "retire"},          # its own outcome says that it stops
    "exists": {"once", "line", "file", "warn", "retire"},
    "listed": {"once", "line", "file", "warn", "retire"},
    "layer": {"once", "line", "file", "warn"},
    "plug-in imports": {"once"},
    "declared": {"once"},
    "semver": {"once"},
}


@pytest.mark.parametrize("name", CASES)
def test_a_mechanical_rule_offers_the_ways_its_kind_has(shop, name):
    choices = broken(shop, name)
    assert set(offers(choices)) == OPEN[name] | {"fix", FORCE}


@pytest.mark.parametrize(("name", "way"),
                         [(name, way) for name, ways in OPEN.items() for way in sorted(ways)])
def test_each_way_offered_clears_the_case(shop, name, way, told):
    choices = broken_as_told(shop, name, told)
    for line in offers(choices)[way]["command"].splitlines()[: 1 if way == "warn" else None]:
        code, text = shop.typed(line)
        assert code == 0, f"{line}\n{text}"
    case = CASES[name]
    if case.test is not None and way != "once":
        shop.red(case.test)                     # the ruleset is part of the tree it ran over
    assert case.rule not in shop.stopped()
    assert shop.run("check", "guidelines.ruleset_valid", "guidelines.user_rules_ruled",
                    "guidelines.baseline_only_shrinks")[0] == 0


def _close(shop: Shop, rule: str, way: str) -> tuple[int, str]:
    """The command of a way that is not offered, typed anyway."""
    ruled = ("--by", "owner", "--reason", "r")
    return shop.run(*{
        "once": ("override", rule, "--reason", "r"),
        "line": ("guidelines", "except", rule, "app/other.py", "--fingerprint", "0" * 12, *ruled),
        "file": ("guidelines", "except", rule, "app/other.py", *ruled),
        "warn": ("guidelines", "loosen", rule, "--level", "warn", *ruled),
        "retire": ("guidelines", "retire", rule, *ruled),
    }[way])


@pytest.mark.parametrize(("name", "way"), [
    (name, way) for name, ways in OPEN.items()
    for way in sorted({"once", "line", "file", "warn", "retire"} - ways)])
def test_each_way_not_offered_is_named_and_does_not_work(shop, name, way, told):
    choices = broken_as_told(shop, name, told)
    assert way not in offers(choices)
    assert all(one["title"] and one["why"].endswith(".") for one in choices["withheld"])
    code, _text = _close(shop, CASES[name].rule, way)
    assert code != 0 or CASES[name].rule in shop.stopped()


# -- what follows is true ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", CASES)
def test_what_follows_is_shown_true_by_the_next_change(shop, name):
    """Let through once, landed, and the same file changed again: it stops
    the work again, or, where the answer was permanent, it does not."""
    choices = broken(shop, name)
    permanent = choices["follows"]["permanent"]
    assert choices["follows"]["says"].startswith("Permanent." if permanent else "It comes back.")
    shop.typed(offers(choices)["once"]["command"])
    assert CASES[name].rule not in shop.stopped()
    shop.land()
    shop.begin()
    shop.change(CASES[name].then, CASES[name].test)
    assert (CASES[name].rule in shop.stopped()) is not permanent


class TestWhatThePluginMapAsks:
    """``approved`` and ``ranged`` judge the map, so a change to it asks them."""

    def touched(self, shop, words="# touched\n") -> dict[str, dict]:
        shop.change({RULESET: (shop.root / RULESET).read_text() + words})
        return shop.stopped()

    def test_an_approval_is_the_way_and_it_clears_the_question(self, shop):
        choices = self.touched(shop)["plugins.ext.approved"]
        way = offers(choices)["approve"]
        assert shop.typed(way["command"])[0] == 0
        assert "plugins.ext.approved" not in shop.stopped()
        assert shop.run("check", "guidelines.user_rules_ruled")[0] == 0

    @pytest.mark.parametrize("rule", ["plugins.ext.approved", "plugins.ext.sdk-range"])
    def test_what_is_wrong_with_the_map_comes_back(self, shop, rule):
        choices = self.touched(shop)[rule]
        assert choices["follows"]["permanent"] is False
        shop.typed(offers(choices)["once"]["command"])
        assert rule not in shop.stopped()
        shop.land()
        shop.begin()
        assert rule in self.touched(shop, "# touched again\n")


def test_each_engine_says_what_its_findings_do():
    """D3's table: only what is compared with the main branch never comes back."""
    from invariant.core.guidelines import ENGINES
    from invariant.core.routes import Returns

    assert {name: engine.returns for name, engine in ENGINES.items()} == {
        "regex": Returns.FILE, "imports": Returns.FILE,
        "markers": Returns.MAIN, "fitness": Returns.CHANGE}


@pytest.mark.parametrize(("folder", "rule", "permanent"), [
    ("judge", "shop.seams", True), ("whole", "shop.whole", False)])
def test_a_finding_over_the_change_is_never_asked_again_and_one_over_the_file_is(
        shop, folder, rule, permanent):
    shop.change({f"{folder}/m.py": "import billing.inside\nx = 1\n"})
    choices = shop.stopped()[rule]
    assert choices["follows"]["permanent"] is permanent
    shop.land()
    shop.begin()
    shop.change({f"{folder}/m.py": "import billing.inside\nx = 1\ny = 2\n"})
    code, text = shop.run("guidelines", "verdict", rule, "--status", "fail", "--note", NOTE,
                          "--cite", f"{folder}/m.py", "1", "1")
    # A later inspector may speak of the first change's line, or may not.
    assert (code != 0) is permanent, text


# -- a rule a person or an agent inspects ----------------------------------------------------------

def failed(shop: Shop, rule="shop.seams", folder="judge") -> dict:
    shop.change({f"{folder}/m.py": "import billing.inside\n", f"{folder}/n.py": "x = 2\n"})
    shop.ok("guidelines", "verdict", rule, "--status", "fail", "--note", NOTE,
            "--cite", f"{folder}/m.py", "1", "1")
    return shop.stopped()[rule]


def answer(shop: Shop, rule: str, path: str) -> None:
    shop.ok("guidelines", "verdict", rule, "--status", "pass", "--note", "it holds",
            "--cite", path, "1", "1")


class TestAnInspection:
    def test_a_missing_one_says_so_and_a_warning_would_ask_for_it_too(self, shop):
        shop.change({"judge/m.py": "x = 2\n"})
        choices = shop.stopped()["shop.seams"]
        assert choices["case"]["against"] == ["unjudged"]
        assert choices["case"]["found"] == "Nobody has inspected this rule for this change yet."
        assert set(offers(choices)) == {"fix", "once", "file", "retire", FORCE}
        assert "Make the rule only warn" in {one["title"] for one in choices["withheld"]}
        shop.ok("guidelines", "loosen", "shop.seams", "--level", "warn", "--by", "o",
                "--reason", "r")
        assert "shop.seams" in shop.stopped()

    def test_where_a_warning_is_not_asked_for_one_the_rule_may_be_lowered(self, shop):
        """The standard profile holds the landing on a blocker alone."""
        rel = str(MANIFEST_RELPATH)
        text = (shop.root / rel).read_text()
        shop.change({"judge/m.py": "x = 2\n", rel: text.replace("profile: strict", "profile: standard")})
        way = offers(shop.stopped()["shop.seams"])["warn"]
        assert shop.typed(way["command"].splitlines()[0])[0] == 0
        assert "shop.seams" not in shop.stopped()

    @pytest.mark.parametrize("way", ["once", "file", "retire"])
    def test_each_way_past_a_missing_one_clears_it(self, shop, way):
        shop.change({"judge/m.py": "x = 2\n", "judge/n.py": "x = 2\n"})
        lines = offers(shop.stopped()["shop.seams"])[way]["command"].splitlines()
        assert len(lines) == (2 if way == "file" else 1)
        for line in lines:
            assert shop.typed(line)[0] == 0
        assert "shop.seams" not in shop.stopped()

    def test_a_failed_one_is_quoted_and_may_be_made_a_warning(self, shop):
        choices = failed(shop)
        assert (choices["case"]["found"], choices["case"]["quoted"]) == (NOTE, True)
        assert set(offers(choices)) == {"fix", "once", "file", "warn", "retire", FORCE}

    @pytest.mark.parametrize("way", ["once", "warn", "retire"])
    def test_each_way_past_a_failed_one_clears_it(self, shop, way):
        line = offers(failed(shop))[way]["command"].splitlines()[0]
        assert shop.typed(line)[0] == 0
        assert "shop.seams" not in shop.stopped()

    def test_a_pass_for_the_cited_file_leaves_the_others_to_be_inspected(self, shop):
        way = offers(failed(shop))["file"]
        assert way["command"].count("invariant") == 1 and "judge/m.py" in way["command"]
        assert way["note"].startswith("If other files of this change fall under the rule")
        assert shop.typed(way["command"])[0] == 0
        assert "shop.seams" in shop.stopped()
        answer(shop, "shop.seams", "judge/n.py")
        assert "shop.seams" not in shop.stopped()

    def test_work_after_the_inspection_leaves_none_that_counts(self, shop):
        shop.change({"judge/m.py": "x = 2\n"})
        answer(shop, "shop.seams", "judge/m.py")
        assert "shop.seams" not in shop.stopped()
        shop.change({"judge/m.py": "x = 3\n"})
        assert shop.stopped()["shop.seams"]["case"]["against"] == ["stale"]


class TestAFindingTheUserSentBack:
    """BUG_203's rule: on the project's own rule nothing passes it but the rework."""

    def sent_back(self, shop, rule, folder) -> dict:
        shop.change({f"{folder}/m.py": "x = 2\n"})
        answer(shop, rule, f"{folder}/m.py")
        session = shop.json("session", "status")["session"]["id"]
        shop.ok("guidelines", "verdicts", "overturn", session, rule, "--note", "look again")
        return shop.stopped()[rule]

    def test_on_the_projects_rule_a_one_time_pass_is_closed_with_the_reason(self, shop):
        choices = self.sent_back(shop, "shop.whole", "whole")
        why = {one["title"]: one["why"] for one in choices["withheld"]}
        assert why["Give it a one-time pass"] == (
            "You sent this finding back, so the work is done again first.")
        assert "warn" not in offers(choices)
        assert shop.run("override", "shop.whole", "--reason", "r")[0] != 0

    def test_on_a_rule_of_theirs_the_user_may_still_pass_it(self, shop):
        way = offers(self.sent_back(shop, "shop.seams", "judge"))["once"]
        assert shop.typed(way["command"])[0] == 0
        assert "shop.seams" not in shop.stopped()


# -- what could not be read ------------------------------------------------------------------------

class TestWhatCouldNotBeRead:
    def test_a_test_that_has_not_run_is_run_and_never_let_through(self, shop):
        shop.change({"fit/m.py": "x = 2\n"})
        choices = shop.stopped()["shop.fits"]
        assert choices["case"]["against"] == ["unreadable"]
        assert "once" not in offers(choices)
        assert "What nobody could read or run is never let through." in {
            one["why"] for one in choices["withheld"]}
        shop.ok("override", "shop.fits", "--reason", "r")
        assert "shop.fits" in shop.stopped()

    def test_a_standing_pass_names_every_file_the_test_answers_for(self, shop):
        shop.change({"fit/m.py": "x = 2\n", "fit/n.py": "x = 2\n"})
        lines = offers(shop.stopped()["shop.fits"])["file"]["command"].splitlines()
        assert len(lines) == 2
        assert shop.typed(lines[0])[0] == 0 and "shop.fits" in shop.stopped()
        assert shop.typed(lines[1])[0] == 0 and "shop.fits" not in shop.stopped()

    def test_a_list_nobody_can_read_takes_no_pass_for_its_file(self, shop):
        """The rule reads its list before it looks at a pass for it."""
        (shop.root / "names/list.txt").write_bytes(b"- one\n- tw\xff\n")
        choices = shop.stopped()["shop.listed"]
        assert choices["case"]["against"] == ["unreadable"]
        assert not {"once", "line", "file"} & set(offers(choices))
        assert {one["title"]: one["why"] for one in choices["withheld"]}[
            "Give this file a standing pass"] == (
            "What nobody could read or run is never let through.")
        shop.ok("guidelines", "except", "shop.listed", "names/list.txt", "--by", "o",
                "--reason", "r")
        assert "shop.listed" in shop.stopped()

    def test_beside_a_finding_it_closes_the_one_time_pass_as_well(self, shop):
        shop.change({"kern/m.py": "import tools.t\n", "kern/n.py": "def broken(:\n"})
        choices = shop.stopped()["shop.core-alone"]
        assert set(choices["case"]["against"]) == {"new", "unreadable"}
        assert not {"once", "line"} & set(offers(choices))

    @pytest.mark.parametrize(("rel", "why"), [
        (RULESET, "The house rules cannot be read, so no other way can be judged."),
        (KNOWN, "The list of known findings cannot be read, so no other way can be judged.")])
    def test_rules_nobody_can_read_leave_the_fix_and_the_step(self, shop, rel, why):
        shop.change({"app/m.py": "print(1)\n", rel: "not what it should be\n"})
        (choices,) = shop.stopped().values()
        assert choices["case"]["rule"] is None and choices["case"]["title"] == (
            "No change may break a house rule")
        assert set(offers(choices)) == {"fix", FORCE}
        assert {"title": "Every other way", "why": why} in choices["withheld"]
        assert choices["case"]["says"][0]


# -- the list of known findings ---------------------------------------------------------------------

def rule_text(shop: Shop, old: str, new: str) -> dict[str, str]:
    text = (shop.root / RULESET).read_text()
    assert old in text
    return {RULESET: text.replace(old, new)}


class TestTheKnownList:
    def test_an_old_rules_findings_do_not_go_on_it(self, shop):
        choices = broken(shop, "imports")
        assert "baseline" not in offers(choices)
        assert {one["title"]: one["why"] for one in choices["withheld"]}[
            "Record today's findings as known"] == (
            "The list of known findings can only shrink, and this rule is older than the change.")

    def test_a_rule_the_change_rewrites_may_record_them_and_that_clears_it(self, shop):
        shop.change({"app/m.py": "x = 1\nlog(x)\n",
                     **rule_text(shop, "\\bprint\\(", "\\blog\\(")})
        choices = shop.stopped()["shop.no-print"]
        way = offers(choices)["baseline"]
        assert way["at_mac"] and way["asks"]
        assert shop.typed(way["command"])[0] == 0
        assert "shop.no-print" not in shop.stopped()
        assert shop.run("check", "guidelines.baseline_only_shrinks")[0] == 0

    def test_a_record_asks_git_as_often_for_many_files_as_for_few(self, shop, monkeypatch):
        """A refusal plans the record of every tracked file, so what is asked
        for each of them would hold the answer up."""
        asked = []
        real = rules.git.main_checkout
        monkeypatch.setattr(rules.git, "main_checkout", lambda cwd: asked.append(1) or real(cwd))

        def record() -> int:
            asked.clear()
            ctx = RuleContext(manifest=Manifest.locate(shop.root), cwd=shop.root,
                              session={"id": "s", "base": "master", "files": []})
            rules.plan_baseline(ctx, mode="record", rules=("shop.no-print",))
            return len(asked)

        few = record()
        shop.change({f"app/more{n}.py": "x = 1\n" for n in range(30)})
        assert record() == few

    def test_a_file_git_does_not_know_closes_it(self, shop):
        shop.change(rule_text(shop, "\\bprint\\(", "\\blog\\("))
        put(shop.root, {"app/new.py": "log(1)\n"})
        shop.ok("session", "files", "add", "app/new.py")
        assert "baseline" not in offers(shop.stopped()["shop.no-print"])

    # -- what cannot be read, or is not there, on either side ------------------

    LOG = ("\\bprint\\(", "\\blog\\(")            # the rule, rewritten by the change
    TITLE = "Record today's findings as known"

    def closed(self, shop, rule="shop.no-print") -> str:
        """The way is closed, its command clears nothing, and this is why."""
        choices = shop.stopped()[rule]
        assert "baseline" not in offers(choices)
        shop.run("guidelines", "baseline", "--record", "--rule", rule)
        code, _text = shop.run("check", GATES[0], "guidelines.baseline_only_shrinks")
        assert code != 0
        return {one["title"]: one["why"] for one in choices["withheld"]}[self.TITLE]

    def configured(self, shop, listed: bool) -> dict[str, str]:
        """The project's configuration, with a known list or without one."""
        body = yaml.safe_load((shop.root / MANIFEST_RELPATH).read_text())
        body["guidelines"] = {"ruleset": RULESET, **({"baseline": KNOWN} if listed else {})}
        return {str(MANIFEST_RELPATH): yaml.safe_dump(body)}

    def test_a_project_without_a_list_has_none_to_record_on(self, shop):
        shop.change({"app/m.py": "log(1)\n", **rule_text(shop, *self.LOG),
                     **self.configured(shop, listed=False)})
        assert self.closed(shop) == "This project keeps no list of known findings."

    def test_a_record_that_would_be_part_of_the_tree_only_is_closed(self, shop):
        """A file the change does not touch, under the rule, that nobody can read."""
        shop.change({"kern/old.py": "def broken(:\n"})
        shop.land()
        shop.begin()
        shop.change({"kern/m.py": "import ui.v\n",
                     **rule_text(shop, "    - tools/**\n", "    - tools/**\n    - ui/**\n")})
        assert self.closed(shop, "shop.core-alone") == (
            "What this rule finds today cannot all be read, so it cannot be written down.")

    @pytest.mark.parametrize("lost", [KNOWN, RULESET])
    def test_a_main_branch_whose_copy_cannot_be_read_admits_nothing(self, shop, lost):
        """Its list is gone, or its rules do not load: neither says that the
        rule is new, so nothing may grow on it."""
        kept = {rel: (shop.root / rel).read_text() for rel in (KNOWN, RULESET)}
        shop.change({lost: "not what it should be\n"})
        if lost == KNOWN:
            (shop.root / KNOWN).unlink()
        shop.land()
        shop.begin()
        put(shop.root, kept)
        shop.change({"app/m.py": "log(1)\n", **rule_text(shop, *self.LOG)})
        assert self.closed(shop).startswith("The change cannot be compared with the main branch")

    @pytest.mark.parametrize("base", ["", "nowhere"])
    def test_a_change_with_no_base_to_read_admits_nothing(self, shop, base):
        shop.change({"app/m.py": "log(1)\n", **rule_text(shop, *self.LOG)})
        ctx = RuleContext(manifest=Manifest.locate(shop.root), cwd=shop.root,
                          session={"id": "s", "base": base, "files": []})
        ruleset, _failure = load_ruleset(ctx)
        refusal = KnownList(ctx, ruleset).refusal(ruleset.by_id("shop.no-print"), ())
        assert refusal.plain.startswith("The change cannot be compared with the main branch")
        assert refusal.text

    def test_a_main_branch_that_keeps_no_list_lets_the_change_begin_one(self, shop):
        """Nothing is unread here: the first list holds what the tree has (DN-6)."""
        shop.change(self.configured(shop, listed=False))
        shop.land()
        shop.begin()
        shop.change({**CASES["regex"].write, **self.configured(shop, listed=True)})
        way = offers(shop.stopped()["shop.no-print"])["baseline"]
        assert shop.typed(way["command"])[0] == 0
        assert "shop.no-print" not in shop.stopped()
        assert shop.run("check", "guidelines.baseline_only_shrinks")[0] == 0

    @pytest.mark.parametrize("way", ["file", "line", "retire"])
    def test_a_way_that_leaves_a_dead_entry_prunes_it(self, shop, way):
        """Two of one finding where one is known: the way sets both aside."""
        shop.change({"app/m.py": "x = 1\nlog(x)\n",
                     **rule_text(shop, "\\bprint\\(", "\\blog\\(")})
        shop.ok("guidelines", "baseline", "--record", "--rule", "shop.no-print")
        shop.land()
        shop.begin()
        shop.change({"app/m.py": "x = 1\nlog(x)\nlog(x)\n"})
        lines = offers(shop.stopped()["shop.no-print"])[way]["command"].splitlines()
        assert lines[-1].endswith("baseline --prune")
        for line in lines:
            code, text = shop.typed(line)
            assert code == 0, f"{line}\n{text}"
        # Nor does the gate stop on a list that names a rule nobody has.
        assert not {"shop.no-print", None} & set(shop.stopped())
        assert shop.run("check", "guidelines.baseline_only_shrinks")[0] == 0


def _alone(shop: Shop, version: int) -> dict:
    """The one rule a small ruleset of ``version`` has, broken by a new change."""
    rule = {key: value for key, value in RULES[0].items() if key != "owner"}
    shop.change({RULESET: yaml.safe_dump({
        "version": version, "sections": BODY["sections"], "rules": [rule]}, sort_keys=False)})
    shop.land()
    shop.begin()
    return broken(shop, "regex")


def test_an_older_ruleset_keeps_no_ruling_so_only_the_pass_is_open(shop):
    choices = _alone(shop, 1)
    assert set(offers(choices)) == {"fix", "once", FORCE}
    closed = [one for one in choices["withheld"] if "older form" in one["why"]]
    assert len(closed) == 4                                    # a line, a file, warn, retire
    code, text = _close(shop, "shop.no-print", "file")
    assert code != 0 and "needs version 2" in text and "set version: 2" in text


@pytest.mark.parametrize("way", ["line", "file", "warn", "retire"])
def test_the_only_rule_there_is_can_be_ruled_on_as_well(shop, way):
    line = offers(_alone(shop, 2))[way]["command"].splitlines()[0]
    code, text = shop.typed(line)
    assert code == 0, text
    assert not {"shop.no-print", None} & set(shop.stopped())


def test_a_path_that_looks_like_a_pattern_means_itself(shop):
    shop.change({"app/[id]/page one.py": "print(1)\n"})
    for way in ("line", "file"):
        (line,) = offers(shop.stopped()["shop.no-print"])[way]["command"].splitlines()
        assert "page one.py'" in line
    assert shop.typed(line)[0] == 0
    assert "shop.no-print" not in shop.stopped()


# -- who may ------------------------------------------------------------------------------------------

class TestWho:
    def test_the_agent_passes_the_projects_rule_and_the_user_their_own(self, shop):
        shop.change({**CASES["regex"].write, **CASES["imports"].write})
        stopped = shop.stopped()
        theirs, ours = (offers(stopped[r])["once"] for r in ("shop.no-print", "shop.core-alone"))
        assert (theirs["asks"], theirs["who"]) == (True, "Only you, at the Mac.")
        assert (ours["asks"], ours["who"]) == (False, "The agent may do it itself.")
        assert ours["undo_command"] == "invariant override shop.core-alone --clear"
        assert shop.typed(ours["command"])[0] == 0
        assert shop.typed(ours["undo_command"])[0] == 0
        assert "shop.core-alone" in shop.stopped()

    @pytest.mark.parametrize("way", ["once", "line", "file", "warn", "retire"])
    def test_with_a_signer_the_line_asks_for_the_signature_and_is_signed(
            self, shop, monkeypatch, way):
        from test_adr_037_signed_rulings import Phone, _config, _signer
        from webauthn_fake import Authenticator

        auth = Authenticator()
        _config([_signer(auth)])
        Phone(auth, monkeypatch)
        monkeypatch.setattr("invariant.cli.main._signing_announce", lambda request: None)
        offered = offers(broken(shop, "regex"))[way]
        assert (offered["who"], offered["at_mac"]) == ("You sign it.", False)
        line = offered["command"].splitlines()[0]
        assert "--to owner" in line and "--by" not in line
        code, text = shop.typed(line)
        assert code == 0 and '"signed": "sr-' in text, text
        assert "shop.no-print" not in shop.stopped()

    def test_a_configuration_nobody_can_read_names_no_signer(self, shop):
        from invariant.core import home

        path = home.user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("version: 1\nsigning: [not, a, block]\n")
        from invariant.core.blocked import _signers

        assert _signers() == ()

    def test_with_several_the_name_is_left_open(self, shop):
        from test_adr_037_signed_rulings import _config, _signer
        from webauthn_fake import Authenticator

        _config([_signer(Authenticator(), "ada"), _signer(Authenticator(), "bea")])
        assert "--to <signer>" in offers(broken(shop, "regex"))["file"]["command"]


# -- one function moves a way on every surface --------------------------------------------------------

def test_a_refusal_added_to_the_one_function_moves_the_way_everywhere(shop, monkeypatch):
    from invariant.core.routes import Refusal

    asked = rules.guideline_override_refusal
    why = "This rule takes no pass today."

    def refusing(ctx, rule, *read):
        if rule == "shop.core-alone":
            return Refusal(why, f"no pass for {rule}")
        return asked(ctx, rule, *read)

    broken(shop, "imports")
    title = "Give it a one-time pass"
    for surface in (("check", GATES[0]), ("pipeline", "advance", "committed"),
                    ("pipeline", "ack", GATES[0], "--reason", "r")):
        assert f"- {title} [once]" in shop.run(*surface)[1]
    monkeypatch.setattr(rules, "guideline_override_refusal", refusing)
    monkeypatch.setattr("invariant.domains.session.guideline_override_refusal", refusing)
    for surface in (("check", GATES[0]), ("pipeline", "advance", "committed"),
                    ("pipeline", "ack", GATES[0], "--reason", "r")):
        text = shop.run(*surface)[1]
        assert f"- {title} [once]" not in text and f"{title}: {why}" in " ".join(text.split())
    code, text = shop.run("override", "shop.core-alone", "--reason", "r")
    assert code != 0 and "no pass for shop.core-alone" in text


# -- where it is printed -----------------------------------------------------------------------------

class TestTheSurfaces:
    def test_a_refused_advance_prints_the_block_and_carries_the_data(self, shop):
        broken(shop, "regex")
        code, text = shop.run("pipeline", "advance", "committed")
        assert code != 0
        assert "“No printing” (shop.no-print) stops this landing. The rule is yours." in text
        assert "* Fix the cause [fix] (recommended)" in text
        assert "invariant pipeline advance committed --force --reason '<why>'" in text
        gates = {gate["rule"]: gate for gate in shop.json(
            "pipeline", "advance", "committed")["gates"]}
        (choices,) = gates[GATES[0]]["choices"]
        assert choices["case"]["rule"] == "shop.no-print"
        assert set(choices) == {"case", "follows", "offers", "withheld"}
        (own,) = gates["test.all_pass"]["choices"]     # a check of the engine's (increment 2)
        assert (own["case"]["rule"], own["case"]["title"]) == (None, "The tests must pass")

    def test_the_step_pushed_through_really_is(self, shop):
        broken(shop, "regex")
        way = offers(shop.stopped()["shop.no-print"])[FORCE]
        assert (way["who"], way["at_mac"]) == ("Only you, at the Mac.", True)
        assert shop.typed(way["command"])[0] == 0
        assert shop.json("pipeline", "status")["state"] == "committed"

    def test_what_else_stops_the_step_is_said_in_the_last_way(self, shop):
        shop.change({**CASES["regex"].write, **CASES["imports"].write})
        gates = {gate["rule"]: gate for gate in shop.json(
            "pipeline", "advance", "committed")["gates"]}
        first, _second = gates[GATES[0]]["choices"]
        skips = offers(first)[FORCE]["skips"]
        assert "“The core stands alone”" in skips and "“The tests must pass”" in skips

    def test_two_rules_with_the_same_ways_share_one_block(self, shop):
        shop.change({**CASES["exists"].write, **CASES["listed"].write})
        _code, text = shop.run("check", GATES[0])
        assert "(shop.has-front)" in text and "(shop.listed)" in text
        assert text.count("[retire]") == 1
        assert "invariant guidelines retire shop.has-front" in text
        assert "invariant guidelines retire shop.listed" in text

    def test_a_list_of_gates_leads_to_the_one_that_shows_it(self, shop):
        broken(shop, "regex")
        leads = f"to see how it can be settled: invariant check {GATES[0]}"
        for surface in (("check",), ("pipeline", "gates"),
                        ("pipeline", "gates", "--state", "committed")):
            text = shop.run(*surface)[1]
            assert leads in text and "[once]" not in text

    def test_a_rule_asked_outside_a_run_has_no_step(self, shop):
        broken(shop, "regex")
        shop.ok("pipeline", "advance", "abandoned", "--force", "--reason", "r")
        choices = shop.stopped()["shop.no-print"]
        assert FORCE not in offers(choices)
        assert {one["title"]: one["why"] for one in choices["withheld"]}[
            "Pass every checkpoint, this once"] == "No step waits for this, so there is none to push through."

    def test_an_acknowledgement_of_a_gate_that_stops_shows_the_ways(self, shop):
        broken(shop, "regex")
        code, text = shop.run("pipeline", "ack", GATES[0], "--reason", "r")
        assert code != 0 and "cannot be acknowledged" in text
        assert "[once]" in text and "invariant guidelines retire shop.no-print" in text

    def test_and_says_so_when_nothing_stops_it_now(self, shop):
        code, text = shop.run("pipeline", "ack", GATES[0], "--reason", "r")
        assert code != 0 and "nothing stops it now" in text

    def test_a_gates_own_fix_lines_name_no_way_past(self, shop):
        shop.change({**CASES["regex"].write, **CASES["pair"].write, "judge/m.py": "x = 2\n"})
        for verdict in shop.verdicts():
            for fix in verdict["fixes"]:
                assert not any(word in fix for word in ("override", "--force", "except", "loosen"))


def test_a_task_that_is_not_there_keeps_no_pass(built, capsys, monkeypatch):
    shop = Shop(built, capsys, monkeypatch)
    git(shop.root, "checkout", "-q", "-b", "work")
    shop.change({**rule_text(shop, "\\bprint\\(", "\\blog\\("), "app/m.py": "log(1)\n"})
    choices = shop.stopped().get("shop.no-print")
    if choices is not None:                      # a tree with no base has no change to read
        assert "once" not in offers(choices)
