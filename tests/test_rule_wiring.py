# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""What the app's house rules ask of a project (ADR-045 I19B): ``cli/rule_wiring.HouseRules``
over a scratch project of a temporary home, and each change it drafts run as the app would
begin it, by the command itself."""

from __future__ import annotations

import datetime
import json
import os
import stat

import pytest
import yaml
from test_adr_032_user_rules import OCP, SRP, no_terminal  # noqa: F401
from test_guidelines_commit import (  # noqa: F401 - the fixtures, imported to be used
    RULESET_REL,
    WHY,
    billing,
    git,
    inline_passes,
    phone,
)
from test_guidelines_domain import write
from test_guidelines_verdicts_complete import context

from invariant.cli import main as cli
from invariant.cli import ruling_commit
from invariant.cli.rule_wiring import HouseRules, RulesAsKept
from invariant.core import git as core_git
from invariant.core import onelook
from invariant.core.errors import InvariantError
from invariant.core.rules import read_standings
from invariant.core.verdicts import MISSING
from invariant.oracle import rulebook
from invariant.oracle.contract.rulebook import RulePlanning
from invariant.oracle.home import oracle_home
from invariant.oracle.keptrules import KeptRules

NO_PRINT = "style.no-print"
LAYER = "layers.inner-depends-inward"
MORE = f"""\
  - id: {NO_PRINT}
    section: solid
    title: No print
    statement: Say it through the log.
    severity: warn
    phases: [review]
    applies_to: ["app/**", "cli/**"]
    exceptions:
      - {{path: app/old.py, reason: old}}
    amended:
      - {{on: "2026-12-01", note: shorter}}
    ruled: {{by: Ada, date: "2026-12-03", reason: old code}}
    check: {{kind: pattern, engine: regex, in: code, match: 'print[(]'}}
  - id: tests.pass
    section: solid
    title: The tests pass
    statement: They pass.
    severity: "off"
    phases: [landing]
    applies_to: ["**"]
    check: {{kind: engine, rule: test.all_pass}}
"""


@pytest.fixture
def shop(billing, capsys):
    path = billing / RULESET_REL
    path.write_text(path.read_text() + MORE)
    write(billing, "app/m.py", "print(1)\nx = 1\n  print(2)\nprint(1)\n")
    write(billing, "app/old.py", "print(3)\n")
    write(billing, "app/[id].py", "print(4)\n")
    write(billing, "docs/notes.txt", "print(5)\n")
    here = os.getcwd()
    os.chdir(billing)
    assert cli.main(["guidelines", "render"]) == 0
    os.chdir(here)
    git(billing, "add", "-A")
    git(billing, "commit", "-qm", "more rules")
    capsys.readouterr()
    return billing


@pytest.fixture
def desk() -> HouseRules:
    return HouseRules(
        oracle_home(), rules=lambda root: cli._rules_apart(cli.Context(root)),
        admit=lambda root: cli._nobody_holds(cli.Context(root)), today=cli._today)


def held(desk, root, rule_id):
    return next(one for one in desk.book(root).rules if one.id == rule_id)


def wants(act: str, rule: str | None = SRP, **more) -> RulePlanning:
    asked = dict.fromkeys(("path", "mark", "level", "title", "asks", "places"))
    return RulePlanning(project="k", act=act, rule=rule, reason=WHY, **{**asked, **more})


# -- reading ---------------------------------------------------------------------------------


class TestTheBook:
    def test_every_rule_as_it_is_written_the_switched_off_among_them(self, shop, desk):
        book = desk.book(shop)
        assert (book.file, book.keeps_rulings) == (RULESET_REL, True)
        assert book.removing == "No work is held to this rule any more."
        assert book.own_topic == "Your own rules"
        assert [one.id for one in book.rules][:4] == [SRP, OCP, NO_PRINT, "tests.pass"]
        assert {one.topic for one in book.rules} <= {one.id for one in book.topics}
        assert [(one.id, one.level, one.checked_by, one.came) for one in book.rules
                if one.id in (SRP, NO_PRINT, "tests.pass", LAYER)] == [
            (SRP, "blocker", "agent", "own"), (NO_PRINT, "warn", "program", "own"),
            ("tests.pass", "off", "checkpoint", "own"), (LAYER, "blocker", "program", "layers")]

    def test_whose_word_stands_on_it_its_passes_and_when_it_was_reworded(self, shop, desk):
        one = held(desk, shop, NO_PRINT)
        assert (one.ruled.by, one.ruled.date, one.reworded) == ("Ada", "2026-12-03", "2026-12-01")
        assert [(p.path, p.fingerprint, p.ruled) for p in one.passes] == [
            ("app/old.py", None, None)]
        assert one.places == ("app/**", "cli/**") and one.asks == "Say it through the log."
        assert held(desk, shop, SRP).reworded is None

    def test_why_each_act_would_be_refused_in_plain_words(self, shop, desk):
        assert held(desk, shop, SRP).refused == {}
        assert set(held(desk, shop, "tests.pass").refused) == {"pass"}
        assert set(held(desk, shop, LAYER).refused) == {"words", "remove", "warn", "off"}
        assert all("invariant" not in why and LAYER not in why
                   for why in held(desk, shop, LAYER).refused.values())

    def test_a_rule_that_came_with_the_defaults(self, shop, desk):
        path = shop / RULESET_REL
        path.write_text(path.read_text().replace(
            f"  - id: {OCP}\n", f"  - id: {OCP}\n    origin: {{set: defaults, version: 1, "
            f'digest: "aaaaaaaaaaaa"}}\n'))
        assert held(desk, shop, OCP).came == "default"

    def test_it_is_made_again_where_its_rules_are_others_and_not_before(self, shop, tmp_path):
        desk = HouseRules(oracle_home(), rules=lambda root: cli._rules_apart(cli.Context(root)),
                          admit=None, today=cli._today, load=KeptRules().load)
        first = desk.book(shop)
        assert desk.book(shop) is first
        path = shop / RULESET_REL
        path.write_text(path.read_text().replace("title: No print", "title: No prints at all"))
        assert held(desk, shop, NO_PRINT).title == "No prints at all"

    def test_it_follows_whatever_level_says_which_file_the_rules_are_in(self, shop, desk, monkeypatch,
                                                                        tmp_path):
        """Not only the project's own file: nothing of its settings is kept."""
        path = shop / RULESET_REL
        other = path.with_name("others.yaml")
        other.write_text(path.read_text().replace("title: No print", "title: Of the other file"))
        assert held(desk, shop, NO_PRINT).title != "Of the other file"
        manifest = shop / ".claude" / "invariant.yaml"
        manifest.write_text(manifest.read_text().replace(RULESET_REL, RULESET_REL.replace(
            "ruleset.yaml", "others.yaml")))
        assert held(desk, shop, NO_PRINT).title == "Of the other file"

    def test_what_is_asked_of_git_is_asked_for_all_at_once(self, shop, desk, monkeypatch):
        asked, beside = [], core_git._run_beside
        monkeypatch.setattr(core_git, "_run_beside", lambda args, cwd: asked.append(args[-1]) or beside(args, cwd))
        with onelook.look():
            desk.expects([shop])
            assert desk.book(shop) is not None
        assert sorted(asked) == sorted(set(asked))

    def test_a_project_without_any_and_one_that_cannot_be_read(self, shop, desk, tmp_path):
        from test_domains import git_project

        git_project(tmp_path / "plain")
        assert desk.book(tmp_path / "plain") is None
        assert desk.draft(tmp_path / "plain", wants("remove"), "Ada").refused == "unfit"
        assert desk.looks_at(tmp_path / "plain", SRP, "docs/architecture/overview.md") is False
        assert desk.breaks(tmp_path / "plain", SRP, "docs/architecture/overview.md") is None
        (shop / RULESET_REL).write_text("version: 9\n")
        with pytest.raises(InvariantError):
            desk.book(shop)

    def test_the_older_form_keeps_no_ruling(self, shop, desk):
        path = shop / RULESET_REL
        whole = yaml.safe_load(path.read_text())
        rule = {key: value for key, value in whole["rules"][0].items() if key != "owner"}
        rule["check"] = {"kind": "judgement", "evidence": "citation", "scope": "diff"}
        path.write_text(yaml.safe_dump(
            {"version": 1, "sections": whole["sections"], "rules": [rule]}))
        assert desk.book(shop).keeps_rulings is False

    def test_a_task_under_way_changes_nothing_of_what_is_read(self, shop, desk, tmp_path,
                                                              monkeypatch):
        monkeypatch.chdir(shop)
        assert cli.main(["session", "start", "a-task"]) == 0
        cli.main(["session", "isolate", "--execute"])
        found = cli._rules_apart(cli.Context(shop))
        assert found.session is None and found.pipeline is None
        assert desk.draft(shop, wants("remove"), "Ada").refused is None


class TestAFile:
    @pytest.mark.parametrize("path, looks", [
        ("app/m.py", True), ("./app/m.py", True), ("docs/notes.txt", False), ("app", None),
        ("app/gone.py", None), ("../x", None)])
    def test_whether_a_rule_looks_at_it(self, shop, desk, path, looks):
        assert desk.looks_at(shop, NO_PRINT, path) is looks

    def test_the_lines_that_break_it_now(self, shop, desk):
        found = desk.breaks(shop, NO_PRINT, "app/m.py")
        assert [(one.at, one.text) for one in found] == [
            (1, "print(1)"), (3, "print(2)"), (4, "print(1)")]
        assert found[0].mark == found[2].mark != found[1].mark
        assert desk.breaks(shop, NO_PRINT, "app/old.py") == []

    def test_what_nobody_can_tell_is_not_said_to_break_nothing(self, shop, desk):
        (shop / "app" / "picture.py").write_bytes(b"\xff\xfe\x00")
        write(shop, "app/notes.txt", "print(1)\n")
        assert desk.breaks(shop, NO_PRINT, "app/picture.py") is None
        assert desk.breaks(shop, NO_PRINT, "app/notes.txt") is None
        assert desk.breaks(shop, NO_PRINT, "../x") is None


# -- a change, drafted and then run ------------------------------------------------------------


def run(capsys, draft) -> tuple[int, dict]:
    """As the app begins it: who is asked stands before the two strokes."""
    at = draft.argv.index("--")
    draft.before()
    try:
        code = cli.main(["--json", *draft.argv[:at], "--to", "Ada", *draft.argv[at:]])
    finally:
        draft.after()
    said = capsys.readouterr()
    assert said.out, said.err
    return code, json.loads(said.out)


@pytest.mark.parametrize("asked", [
    wants("pass", NO_PRINT, path="app/m.py"), wants("pass", NO_PRINT, path="app/[id].py"),
    wants("pass", LAYER, path="app/m.py"),
    wants("hold", level="off"), wants("hold", NO_PRINT, level="blocker"),
    wants("words", asks="Each part does one thing.\nAnd: “no” more."),
    wants("words", places="app/**, cli/*.{py,txt}"),
    wants("words", asks="Each part does one thing.", places="app/**"),
    wants("remove"),
    wants("add", None, title="No jokes", asks="- None at all.", places="app/**", level="warn"),
], ids=lambda one: f"{one.act}-{one.rule}")
def test_what_is_drafted_is_what_is_signed_and_written(shop, desk, phone, capsys, asked):
    from invariant.core.signingstore import signing_home

    draft = desk.draft(shop, asked, "Ada")
    assert draft.refused is None and draft.lines
    code, done = run(capsys, draft)
    assert code == 0 and done["written"] and done["committed"], done
    (request,) = signing_home()._requests()
    assert tuple(request.plan["shown"]) == tuple(draft.lines)
    assert git(shop, "status", "--porcelain") == ""
    assert desk.book(shop) is not None


def test_a_pass_for_one_line_is_for_each_of_its_like(shop, desk, phone, capsys):
    mark = desk.breaks(shop, NO_PRINT, "app/m.py")[0].mark
    draft = desk.draft(shop, wants("pass", NO_PRINT, path="app/m.py", mark=mark), "Ada")
    assert run(capsys, draft)[0] == 0
    assert [one.at for one in desk.breaks(shop, NO_PRINT, "app/m.py")] == [3]
    again = desk.draft(shop, wants("pass", NO_PRINT, path="app/m.py", mark=mark), "Ada")
    assert again.refused == "stands"


def test_a_pass_goes_by_the_file_and_not_by_how_a_pattern_spells_it(shop, desk, phone, capsys):
    asked = wants("pass", NO_PRINT, path="app/[id].py")
    assert run(capsys, desk.draft(shop, asked, "Ada"))[0] == 0
    assert held(desk, shop, NO_PRINT).passes[-1].path == "app/[id].py"
    assert desk.draft(shop, asked, "Ada").refused == "stands"
    assert list(desk.breaks(shop, NO_PRINT, "app/[id].py")) == []


def test_a_topic_the_project_named_otherwise_keeps_its_name(shop, desk):
    path = shop / RULESET_REL
    path.write_text(path.read_text().replace(
        "sections:\n", "sections:\n  - {id: your-own, title: What we want}\n", 1))
    assert desk.book(shop).own_topic == "What we want"


def test_a_new_rule_goes_into_a_topic_of_its_own_with_an_id_nobody_had(shop, desk, phone, capsys):
    def adds(title):
        draft = desk.draft(shop, wants("add", None, title=title, asks="So it is.",
                                       places="app/**, docs/**", level="blocker"), "Ada")
        assert run(capsys, draft)[0] == 0

    adds("Straßen & Wege")
    adds("strassen wege")
    adds("規則")
    run(capsys, desk.draft(shop, wants("remove", "your-own.straen-wege"), "Ada"))
    adds("Straßen & Wege")
    book = desk.book(shop)
    assert [one.title for one in book.topics].count("Your own rules") == 1
    mine = [one for one in book.rules if one.topic == "your-own"]
    assert [one.id for one in mine] == [
        "your-own.strassen-wege", "your-own.rule", "your-own.straen-wege-2"]
    assert mine[-1].checked_by == "agent" and mine[-1].places == ("app/**", "docs/**")
    kept = yaml.safe_load((shop / RULESET_REL).read_text())["rules"][-1]
    assert kept["owner"] == "user" and kept["phases"] == ["design", "review"]
    assert kept["check"] == {"kind": "judgement", "evidence": "citation", "scope": "diff"}


@pytest.mark.parametrize("path, text, owed", [
    ("app/m.py", "# Said in a comment alone.\nprint(1)\nx = 1\n  print(2)\nprint(1)\n", True),
    ("docs/notes.txt", "Outside of its places.\n", False)])
def test_every_change_in_its_places_is_held_to_a_new_rule(shop, desk, phone, capsys, path, text,
                                                          owed):
    """The sheet and the passkey say that each one is: of comments alone too."""
    draft = desk.draft(shop, wants("add", None, title="No jokes in a comment", asks="None.",
                                   places="app/**", level="blocker"), "Ada")
    assert run(capsys, draft)[0] == 0
    base = git(shop, "rev-parse", "HEAD")
    write(shop, path, text)
    git(shop, "commit", "-qam", "a word more")
    read = read_standings(context(shop, base=base))
    found = {one.rule: one.standing for one in read.standings}
    assert found.get("your-own.no-jokes-in-a-comment") == (MISSING if owed else None)


@pytest.mark.parametrize("asked, why", [
    (wants("hold", level="blocker"), "stands"),
    (wants("hold", LAYER, level="warn"), "unfit"), (wants("hold", "gone", level="warn"), "unfit"),
    (wants("words", asks="One reason  to change."), "stands"),
    (wants("words", places="**/*.py"), "stands"), (wants("words", "gone", asks="x"), "unfit"),
    (wants("words", places="src docs"), "unfit"), (wants("words", places="../x"), "unfit"),
    (wants("words", places=" , "), "unfit"),
    (wants("pass", NO_PRINT, path="app/old.py"), "stands"), (wants("pass", path=".."), "unfit"),
    (wants("add", None, title="", asks="x", places="a", level="warn"), "unfit"),
    (wants("remove", "gone"), "unfit"),
])
def test_what_cannot_be_drafted(shop, desk, asked, why):
    assert desk.draft(shop, asked, "Ada").refused == why


class TestWhatOnlyTheMacCanPutRight:
    def test_each_reason_the_command_has_is_one_the_app_has_words_for(self):
        from invariant.cli.commands.guidelines.ruling import BLOCKED

        # A project's main checkout is no task's.
        assert set(BLOCKED) - {"worktree"} <= set(rulebook.NO_DRAFT)

    def test_a_change_nobody_kept_keeps_the_lines(self, shop, desk):
        path = shop / RULESET_REL
        path.write_text(path.read_text() + "# mine\n")
        draft = desk.draft(shop, wants("remove"), "Ada")
        assert draft.refused == "unsaved" and draft.lines and draft.digest

    def test_something_private(self, shop, desk):
        asked = wants("words", asks="Ask ada@" + "example.com first.")
        assert desk.draft(shop, asked, "Ada").refused == "private"

    def test_rules_that_cannot_be_changed_in_place(self, shop, desk):
        inline_passes(shop)
        draft = desk.draft(shop, wants("pass", path="app/m.py"), "Ada")
        assert draft.refused == "unwritable" and any("app/m.py" in one for one in draft.lines)


# -- what the command is given ------------------------------------------------------------------


def test_the_words_are_in_a_private_file_for_as_long_as_it_runs(shop, desk):
    draft = desk.draft(shop, wants("words", asks="Each part does one thing."), "Ada")
    folder = oracle_home() / "web" / "handed"
    assert not folder.exists() or list(folder.glob("rule-*")) == []
    draft.before()
    (file,) = folder.glob("rule-*")
    assert draft.argv[-1] == str(file) and str(file) not in draft.line
    assert "<file with the change>" in draft.line
    assert stat.S_IMODE(file.stat().st_mode) == 0o600
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert yaml.safe_load(file.read_text()) == {
        "own_words": True, "rules": [{"id": SRP, "statement": "Each part does one thing."}]}
    draft.after()
    draft.after()
    assert not file.exists()


def test_what_a_start_finds_from_before_is_deleted(desk):
    folder = oracle_home() / "web" / "handed"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "rule-aa.txt").write_text("old")
    (folder / "task-aa.txt").write_text("another's")
    HouseRules(oracle_home(), rules=None, admit=None, today=None)
    assert [one.name for one in folder.iterdir()] == ["task-aa.txt"]


def test_a_reason_and_a_name_that_begin_with_a_stroke_are_no_options(shop, desk, phone, capsys):
    from dataclasses import replace

    write(shop, "--x.py", "print(1)\n")
    git(shop, "add", "-A")
    git(shop, "commit", "-qm", "x")
    draft = desk.draft(shop, replace(wants("pass", path="--x.py"), reason="--commit"), "Ada")
    assert run(capsys, draft)[1]["reason"] == "--commit"
    assert "--reason <why> -- " in draft.line
    assert held(desk, shop, SRP).passes[0].path == "--x.py"


def test_the_plan_is_another_the_next_day_and_for_another_name(shop):
    def digest(day, by="Ada"):
        desk = HouseRules(
            oracle_home(), rules=lambda root: cli._rules_apart(cli.Context(root)),
            admit=lambda root: cli._nobody_holds(cli.Context(root)),
            today=lambda: datetime.date(2026, 12, day))
        return desk.draft(shop, wants("remove"), by).digest

    assert digest(1) == digest(1) and len({digest(1), digest(2), digest(1, "Bo")}) == 3


def test_the_line_for_the_mac_is_the_commands(shop, desk):
    draft = desk.draft(shop, wants("hold", level="warn"), "")
    assert draft.line == (f"invariant guidelines loosen --level=warn --project {shop} --commit "
                          f"--by <your name> --reason <why> {SRP}")


def test_a_plan_leaves_every_file_as_it_is(shop, desk):
    def stands():
        return {path: (path.stat().st_mtime_ns, path.read_bytes())
                for path in shop.rglob("*") if path.is_file() and ".git" not in path.parts}

    before = stands()
    for asked in (wants("remove"), wants("words", asks="Each part does one thing.")):
        assert desk.draft(shop, asked, "Ada").refused is None
    assert stands() == before


def test_a_page_that_cannot_be_made_of_the_rules_as_they_would_be(shop, desk, monkeypatch):
    real = ruling_commit.plan_render

    def refuses(rules, *, ruleset=None):
        if ruleset is not None:
            raise ruling_commit.RenderRefused("somebody's own page is in the way", "move it")
        return real(rules)

    monkeypatch.setattr(ruling_commit, "plan_render", refuses)
    draft = desk.draft(shop, wants("remove"), "Ada")
    assert draft.refused == "unmade" and draft.lines


def test_what_is_handed_over_is_what_the_feature_reads(shop, desk):
    def asked(shape):
        return {name for name, said in vars(shape).items() if isinstance(said, property)}

    book, draft = desk.book(shop), desk.draft(shop, wants("remove"), "Ada")
    assert isinstance(book, RulesAsKept)
    line = desk.breaks(shop, NO_PRINT, "app/m.py")[0]
    for shape, value in ((rulebook.Book, book), (rulebook.HouseRule, book.rules[0]),
                         (rulebook.Topic, book.topics[0]), (rulebook.Break, line),
                         (rulebook.Drafted, draft), (rulebook.Pass, held(desk, shop, NO_PRINT)
                                                     .passes[0])):
        assert asked(shape) and all(hasattr(value, name) for name in asked(shape))
