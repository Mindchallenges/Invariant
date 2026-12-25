"""ADR-044 increment 2: every check says what must hold and whether it comes
back, and shows the ways past it wherever it stops something.

What is declared is asked of every registered check. What is offered is typed:
a small project (``adr_044_bench``) breaks one check at a time, each line runs
through the CLI, and the check is asked again.
"""

from __future__ import annotations

import ast
import json
import re
import shlex
import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from adr_044_bench import (
    Bench,
    Documents,
    build,
    build_with_docs,
    build_with_plugins,
    page,
)
from adr_044_shop import KNOWN, RULESET, git, put
from adr_044_shop import build as build_with_rules
from batch_project import BODY, Batch, with_line

import invariant
from invariant.core import blocked, plainwords, routes, rules, rulings
from invariant.core.privacy import EXEMPTION_MARKER
from invariant.core.routes import Against, Returns

ENGINE = Path(invariant.__file__).parent
CHECKS = rules.all_rules()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return build(tmp_path_factory.mktemp("bench") / "proj")


@pytest.fixture
def bench(built, capsys, monkeypatch) -> Bench:
    return Bench(built, capsys, monkeypatch)


@pytest.fixture(scope="module")
def built_with_plugins(tmp_path_factory):
    return build_with_plugins(tmp_path_factory.mktemp("plugins") / "proj")


@pytest.fixture
def plugged(built_with_plugins, capsys, monkeypatch) -> Bench:
    return Bench(built_with_plugins, capsys, monkeypatch)


@pytest.fixture(scope="module")
def built_with_docs(tmp_path_factory):
    return build_with_docs(tmp_path_factory.mktemp("docs") / "proj")


@pytest.fixture
def documented(built_with_docs, capsys, monkeypatch) -> Bench:
    one = Bench(built_with_docs, capsys, monkeypatch)
    one.docs = Documents(one)
    return one


@pytest.fixture(scope="module")
def built_with_rules(tmp_path_factory):
    return build_with_rules(tmp_path_factory.mktemp("rules") / "proj")


@pytest.fixture
def ruled(built_with_rules, capsys, monkeypatch) -> Bench:
    return Bench(built_with_rules, capsys, monkeypatch)


# -- what every check declares -----------------------------------------------------------------

@pytest.mark.parametrize("spec", CHECKS, ids=lambda spec: spec.id)
def test_a_check_says_what_must_hold_and_whether_it_comes_back(spec):
    assert isinstance(spec.returns, Returns)
    title = spec.title
    assert title[0].isupper() and not title.endswith(".") and len(title) <= 70
    assert plainwords.technical(title) == ()
    assert not re.search(r"[`*_<>|{}\[\]“”]|--|\b[a-z]+\.[a-z]+\b", title)
    for old in ("session", "verdict", "gate", "pipeline", "exception", "override", "checkpoint"):
        assert not re.search(rf"\b{old}\b", title.lower()), old


def test_no_two_checks_have_one_title():
    titles = [spec.title for spec in CHECKS]
    assert len(set(titles)) == len(titles)


@pytest.mark.parametrize("left_out", ["title", "returns"])
def test_a_check_without_one_of_them_does_not_load(left_out):
    said = {"summary": "s", "title": "It must hold", "returns": Returns.ONCE}
    del said[left_out]
    with pytest.raises(TypeError, match=left_out):
        rules.rule("shop.new", **said)


# -- a fix line says how to fix --------------------------------------------------------------------

#: What takes one past a check, however it is spelled: a step that is forced, a pass, a level or
#: a rule lowered. ``docs build --force`` builds again and passes nothing.
PAST = re.compile(
    r"(?<!docs build )--force|\boverride\b|\bstanddown\b|\bloosen\b|\brules carry-over\b"
    r"|guidelines (?:except|retire|plugins)|enforcement\.rules|\ballow-privacy\b|\bEXEMPTION_MARKER\b")


def _fix_lines(path: Path) -> dict[str, list[str]]:
    """Every text of ``path`` that is, or is put into, a fix line, by function."""
    found: dict[str, list[str]] = {}
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, (ast.FunctionDef, ast.Module)):
            continue
        where = getattr(node, "name", "module")
        body = ast.walk(node) if isinstance(node, ast.FunctionDef) else node.body
        for inner in body:
            given = (
                inner.value if isinstance(inner, ast.keyword) and inner.arg == "fixes"
                else inner.value if isinstance(inner, ast.Assign) and any(
                    "fix" in ast.unparse(target).lower() for target in inner.targets)
                else None)
            for text in ast.walk(given) if given is not None else ():
                if isinstance(text, ast.Constant) and isinstance(text.value, str):
                    found.setdefault(where, []).append(text.value)
                elif isinstance(text, ast.Name):
                    found.setdefault(where, []).append(text.id)
    return found


@pytest.mark.parametrize("module", ["rules", "guidelines", "findings", "verdicts", "needs",
                                    "settings_landing", "settings_edit", "storescan", "plan"])
def test_no_fix_line_names_a_way_past(module):
    for where, texts in _fix_lines(ENGINE / "core" / f"{module}.py").items():
        assert [text for text in texts if PAST.search(text)] == [], where


# -- a check that fails is a case ---------------------------------------------------------------------

def test_the_mark_is_the_one_the_privacy_check_reads():
    (mark,) = [way for way in routes.ROUTES if way.id == "mark"]
    assert mark.typed(None) == [EXEMPTION_MARKER]


def test_a_check_has_its_own_title_what_follows_and_its_fix_lines(bench):
    bench.begin()
    bench.change({"app/m.py": "x = 2\n"})
    verdict = bench.asked("test.all_pass")
    (choices,) = verdict["choices"]
    case = choices["case"]
    assert (case["title"], case["rule"], case["gates"]) == (
        "The tests must pass", None, ["test.all_pass"])
    assert case["against"] == [Against.UNMET.value] and case["says"] == [verdict["message"]]
    assert choices["follows"]["says"].startswith("It comes back.")
    assert choices["offers"][0]["how"] == verdict["fixes"] != []


# -- following the fix lines clears the check -------------------------------------------------------------

#: Somebody who does not exist.
OWNER = "a.person@gmail.com"

#: How each check below is made to stop something, and what its fix lines say to do, done. ``fixes``
#: are the ones it printed: a line that is not among them cannot be followed.
MENDED: dict[str, list] = {}


def mended(check: str, on: str = "bench"):
    """What follows ``check``'s fix lines, in the project ``on``. It stops twice: when the
    check is broken, giving how it is asked where ``invariant check`` does not reach it, and
    to be handed the fix lines."""
    def keep(fn):
        MENDED.setdefault(check, []).append((fn, on))
        return fn
    return keep


def _code_changed(bench: Bench) -> None:
    bench.begin()
    bench.change({"app/m.py": "x = 2\n"})


@mended("test.all_pass")
def _the_tests(bench):
    _code_changed(bench)
    yield
    bench.follow((yield), "invariant pipeline test")


@mended("build.passes")
def _the_build(bench):
    _code_changed(bench)
    yield
    bench.follow((yield), "invariant pipeline build")


@mended("lint.clean")
def _the_lint(bench):
    _code_changed(bench)
    yield
    bench.follow((yield), "invariant pipeline lint")


@mended("test.new_test_fails")
def _a_red_run(bench):
    _code_changed(bench)
    yield
    put(bench.root, {"RED": "1"})
    fixes = yield
    (line,) = [fix for fix in fixes if fix.startswith("invariant pipeline test --phase")]
    bench.typed(line.partition("  #")[0])


@mended("docs.read_architecture")
def _the_docs_read(bench):
    bench.begin()
    bench.bound()
    yield
    assert (yield) == ["read the relevant doc under docs/architecture"]
    bench.hook("post-tool-use", tool_name="Read", tool_input={
        "file_path": str(bench.root / "docs/architecture/overview.md")}, tool_response={})


@mended("docs.updated")
def _the_docs_written(bench):
    _code_changed(bench)
    yield
    assert (yield) == ["update the relevant doc under docs/architecture"]
    bench.change({"docs/architecture/overview.md": "# Overview\n\nIt is two now.\n"})


@mended("docs.ahead_of_code")
def _the_run_begun_again(bench):
    bench.begin()
    bench.ok("pipeline", "advance", "red", "--force", "--reason", "r")
    bench.change({"app/m.py": "x = 2\n"})
    yield
    written, ended, begun = yield
    assert written.startswith("write the design under docs/architecture as it now stands")
    bench.change({"docs/architecture/overview.md": "# Overview\n\nIt is two now.\n"})
    # The documents alone do not mend it: they were not there when the build began.
    assert not bench.asked("docs.ahead_of_code")["ok"]
    for line in (ended, begun):
        code, text = bench.typed(line.replace("<what you are doing>", "again"))
        assert code == 0, text
    bench.ok("pipeline", "advance", "red", "--force", "--reason", "r")


@mended("agents.design_agent_ran")
def _the_agent_sent(bench):
    bench.begin()
    bench.bound()
    yield
    (sent, _set_up) = yield
    agent = sent.removeprefix("dispatch one of: ").split(", ")[0]
    bench.hook("post-tool-use", tool_name="Task",
               tool_input={"subagent_type": agent, "prompt": "go"}, tool_response={})


@mended("session.deliverables_complete")
def _the_plan_done(bench):
    bench.begin()
    bench.ok("session", "plan", "add", "one thing")
    yield
    bench.follow((yield), "invariant session plan done <n>", n="1")


@mended("pipeline.complete")
def _the_route_walked(bench):
    bench.begin(pipeline=False)
    bench.change({"app/m.py": "x = 2\n"})
    yield
    bench.follow((yield), "invariant pipeline start --task '<what you are doing>'")
    bench.ok("pipeline", "advance", "committed", "--force", "--reason", "r")


@mended("docs.mandate_kept")
def _the_docs_strict_again(bench):
    manifest = bench.root / ".claude/invariant.yaml"
    loose = manifest.read_text(encoding="utf-8")
    strict = (f"{loose}docs: {{format: sphinx, needs: {{state: enforced}}}}\n"
              "items: {backend: sphinx_needs}\n")
    git(bench.root, "checkout", "-q", "-B", "strict")
    put(bench.root, {".claude/invariant.yaml": strict, "docs/conf.py": "project = 'bench'\n"})
    git(bench.root, "add", "-A")
    git(bench.root, "commit", "-qm", "strict")
    started = bench.json("session", "start", "task", "--base", "strict")
    bench.id = started["session"]["id"]
    put(bench.root, {".claude/invariant.yaml": loose})
    yield
    assert (yield) == ["set docs.needs.state back to enforced in .claude/invariant.yaml"]
    put(bench.root, {".claude/invariant.yaml": strict})


NOTE = "---\nname: {0}\ndescription: {0} is told\nmetadata:\n  type: project\n---\n\n{1}\n"


def _noted(bench, **notes: str) -> None:
    bench.begin()
    put(bench.root, {f"memory/{name}.md": text for name, text in notes.items()})
    bench.ok("memory", "index")


@mended("memory.index_current")
def _the_list_made_again(bench):
    _noted(bench, first=NOTE.format("first", "One thing."))
    put(bench.root, {"memory/second.md": NOTE.format("second", "Another thing.")})
    yield
    bench.follow((yield), "invariant memory index")


@mended("memory.no_dead_links")
def _the_link_mended(bench):
    _noted(bench, first=NOTE.format("first", "See [[nobody]]."))
    yield
    assert (yield) == ["mend each note it names, then: invariant memory check"]
    put(bench.root, {"memory/first.md": NOTE.format("first", "It stands alone.")})


@mended("memory.schema_valid")
def _the_note_mended(bench):
    _noted(bench, first=NOTE.format("first", "One thing."))
    put(bench.root, {"memory/first.md": "no head at all\n"})
    yield
    assert (yield) == ["mend each note it names, then: invariant memory check"]
    put(bench.root, {"memory/first.md": NOTE.format("first", "One thing.")})


# -- a task's own steps ---------------------------------------------------------------------------

@mended("session.push_barrier")
def _pushed_after_landing(bench):
    bench.settle({"session": {"push": True}})
    bench.in_its_copy()
    bench.bound()
    yield lambda: bench.refusal("session.push_barrier", bench.types("git push"))
    fixes = yield
    bench.ran_to_its_end()
    bench.follow(fixes, "invariant session review")
    bench.stand_in(bench.root)
    bench.ok("session", "merge", "--id", bench.id)
    assert fixes[1] == "invariant session merge"


@mended("session.push_enabled")
def _pushing_made_a_step(bench):
    bench.begin()
    yield
    assert (yield)[1].startswith("invariant config set session.push true --to <signer>")
    # The user's yes, given at the terminal and not with a passkey.
    bench.ok("config", "set", "session.push", "true", "--by", "owner", "--reason", "r")


@mended("session.ff_merge_target")
def _merged_from_the_main_copy(bench):
    tree = bench.in_its_copy()
    bench.bound()
    branch = git(tree, "branch", "--show-current")
    yield lambda: bench.refusal("session.ff_merge_target",
                                bench.types(f"git merge --ff-only {branch}"))
    fixes = yield
    bench.ran_to_its_end()
    bench.ok("session", "review")
    bench.stand_in(bench.root)
    assert fixes == ["invariant session merge"]
    bench.ok("session", "merge", "--id", bench.id)
    assert (bench.root / "app/m.py").read_text(encoding="utf-8") == "x = 2\n"


@mended("session.branch_is_current")
def _kept_up(bench):
    bench.in_its_copy()
    bench.bound()
    git(bench.root, "checkout", "-q", "master")
    put(bench.root, {"app/other.py": "x = 3\n"})
    git(bench.root, "commit", "-qam", "somebody else's")
    yield lambda: bench.refusal("session.branch_is_current", bench.ends_its_turn())
    bench.follow((yield), "invariant session sync")


def _landed(bench) -> None:
    bench.in_its_copy()
    bench.bound()
    bench.ran_to_its_end()
    bench.ok("session", "review")
    bench.stand_in(bench.root)
    bench.ok("session", "merge", "--id", bench.id)


@mended("session.teardown_complete")
def _the_copy_removed(bench):
    _landed(bench)
    yield lambda: bench.refusal("session.teardown_complete", bench.ends_its_turn())
    assert (yield) == ["invariant session teardown"]
    bench.ok("session", "teardown", "--id", bench.id)


@mended("session.work_would_be_stranded")
def _finished_work_landed(bench):
    bench.in_its_copy()
    bench.bound()
    bench.ran_to_its_end()
    yield lambda: bench.refusal("session.work_would_be_stranded", bench.ends_its_turn())
    fixes = yield
    bench.follow(fixes, "invariant session review")
    bench.stand_in(bench.root)
    for line in ("merge", "teardown"):
        (typed,) = [fix for fix in fixes if fix.startswith(f"invariant session {line} ")]
        assert bench.typed(f"{typed.partition('  #')[0]} --id {bench.id}")[0] == 0


@mended("session.work_would_be_stranded")
def _finished_work_given_up(bench):
    bench.in_its_copy()
    bench.bound()
    bench.ran_to_its_end()
    yield lambda: bench.refusal("session.work_would_be_stranded", bench.ends_its_turn())
    bench.follow((yield), "invariant session transition abandoned --reason '<why>'")


@mended("session.named_after_isolating")
def _a_task_with_a_name(bench):
    bench.begin()
    record = next(bench._records().glob("sessions/*.json"))
    data = json.loads(record.read_text(encoding="utf-8"))
    record.write_text(json.dumps({**data, "name": ""}), encoding="utf-8")

    yield lambda: bench.json("check", "session.named_after_isolating", "--id",
                             bench.id)["verdicts"][0]
    (line,) = yield
    code, text = bench.run(*shlex.split(line.replace("<task-name>", "tidy-up"))[1:], "--json",
                           "--force")
    assert code == 0, text
    bench.id = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]["session"]["id"]


@mended("session.brief_accounted")
def _the_order_answered(bench):
    from invariant.core.manifest import Manifest
    from invariant.core.queue import STARTED
    from invariant.core.store import JsonStore
    from invariant.domains.queue import QueueDomain

    bench.begin()
    entry = bench.json("queue", "add", "Tidy the desk")["entry"]["id"]
    # The line starts a task by itself; no command says that it did.
    manifest = Manifest.locate(bench.root)
    QueueDomain(manifest, JsonStore(manifest.state_root)).mark(entry, STARTED, session=bench.id)
    yield
    bench.follow((yield), "invariant session brief met")


# -- questions --------------------------------------------------------------------------------------

QUESTION = """questions:
  - question: How large should the tasks be drawn?
    about: The page draws each project as a line of tasks.
    why_now: The line is built next.
    choices:
      - {title: Smaller, leads_to: More of them fit.}
      - {title: As large, leads_to: Easier to tap.}
    recommends: {choice: 1, why: You look for what comes.}
"""


def _asked_the_user(bench) -> tuple[list[str], str]:
    """A question put with the host's own tool, refused, and filed as its fix line says."""
    fixes = bench.refusal("questions.filed", bench.told(bench.hook(
        "pre-tool-use", tool_name="AskUserQuestion", tool_input={"questions": []})))["fixes"]
    path = bench.root.parent / "questions.yaml"
    path.write_text(QUESTION, encoding="utf-8")
    line = next(fix for fix in fixes if fix.startswith("invariant ask file <questions.yaml>"))
    code, text = bench.run(*shlex.split(line.partition(" #")[0].replace(
        "<questions.yaml>", str(path)))[1:], "--json")
    assert code == 0, text
    return fixes, re.search(r"\b[0-9a-f]{12}\b", text).group(0)


@pytest.fixture
def heard(bench, monkeypatch) -> Bench:
    """A project whose page can show a question, and a conversation the hooks hear."""
    from invariant.core.rules import QuestionTool

    monkeypatch.setattr("invariant.cli.main.host_question_tool",
                        lambda manifest: QuestionTool("AskUserQuestion", lambda: True))
    bench.begin()
    bench.bound()
    return bench


def _answered(bench, question: str) -> None:
    time.sleep(1.1)              # what a conversation heard is kept to the second
    bench.hook("user-prompt-submit", prompt="the smaller ones")
    code, text = bench.run("ask", "answered", question, "--choice", "1", "--words",
                           "the smaller ones")
    assert code == 0, text


@mended("questions.filed", on="heard")
def _the_question_filed(bench):
    def filed():
        # What it asks for is there once a question of this task waits on the page.
        if '"question"' in bench.run("ask", "list", "--json")[1]:
            return bench.refusal("questions.filed", None)
        return bench.refusal("questions.filed", bench.told(bench.hook(
            "pre-tool-use", tool_name="AskUserQuestion", tool_input={"questions": []})))

    yield filed
    fixes = yield
    _said, question = _asked_the_user(bench)
    _answered(bench, question)
    (wait,) = [fix for fix in fixes if fix.startswith("invariant ask wait <id>")]
    assert "maller" in bench.ok(*shlex.split(wait.partition(" #")[0].replace(
        "<id>", question))[1:])
    _asked_the_user(bench)


@mended("questions.settled", on="heard")
def _the_answer_read(bench):
    from invariant.core.questions import Answer, taken
    from invariant.core.questionstore import question_store

    _said, question = _asked_the_user(bench)
    tapped = Answer("oracle", time.time(), (1,), "", (), "A phone")
    question_store().change(question, lambda one: taken(one, tapped, after=0))
    yield
    bench.follow((yield), f"invariant ask wait {question}")


@mended("questions.settled", on="heard")
def _the_question_taken_back(bench):
    _said, question = _asked_the_user(bench)
    yield
    bench.follow((yield), "invariant ask withdraw <id> --reason '<why it is not needed any more>'",
                 id=question)


# -- the tests, the agents and the items ------------------------------------------------------------------

@mended("coverage.meets_floor")
def _more_tests(bench):
    _code_changed(bench)
    put(bench.root, {"LOW": "1"})
    bench.ok("pipeline", "coverage")
    yield
    assert (yield) == ["add tests for the uncovered branches, then: invariant pipeline coverage"]
    (bench.root / "LOW").unlink()                             # what more tests would come to
    bench.ok("pipeline", "coverage")


@mended("coverage.meets_floor")
def _measured_at_all(bench):
    _code_changed(bench)
    yield
    bench.follow((yield), "invariant pipeline coverage")


@mended("test.all_pass")
def _red_tests_mended(bench):
    _code_changed(bench)
    put(bench.root, {"RED": "1"})
    bench.run("pipeline", "test")
    yield
    assert (yield) == ["fix the failures, then: invariant pipeline test"]
    (bench.root / "RED").unlink()
    bench.ok("pipeline", "test")


@mended("agents.judge_agent_ran", on="plugged")
def _the_judge_sent(bench):
    bench.begin()
    bench.bound()
    yield
    assert (yield)[0] == "dispatch one of: guideline-judge"
    bench.hook("post-tool-use", tool_name="Task",
               tool_input={"subagent_type": "guideline-judge", "prompt": "go"}, tool_response={})


def _an_item(bench, kind: str) -> str:
    bench.begin()
    return bench.json("item", "new", kind, "--title", "It breaks")["id"]


def _of_an_item(bench, check: str, item: str, status: str) -> dict:
    """The check, asked as the backlog asks it before a move."""
    from invariant.core.manifest import Manifest

    ctx = rules.RuleContext(manifest=Manifest.locate(bench.root), cwd=bench.root, extra={
        "item": bench.json("item", "show", item), "target_status": status})
    (said,) = rules.evaluate([check], ctx)
    return {"ok": said.verdict.ok, "skipped": said.verdict.skipped, "level": said.level.value,
            "fixes": list(said.verdict.fixes)}


@mended("item.bug_reproduced_before_fix")
def _the_bug_proven(bench):
    # No route of a bug's leads past the proof, so only the check itself can be asked.
    bug = _an_item(bench, "bug")
    yield lambda: _of_an_item(bench, "item.bug_reproduced_before_fix", bug, "fixed")
    bench.follow((yield), "invariant item transition <id> reproduced", id=bug)


@mended("item.history_matches_status")
def _the_status_corrected(bench):
    bug = _an_item(bench, "bug")
    (store,) = [path for path in (bench.root / "docs").rglob("*") if path.is_file()
                and bug in path.read_text(encoding="utf-8")]
    kept = store.read_text(encoding="utf-8")
    put(bench.root, {str(store.relative_to(bench.root)): kept.replace("filed", "fixed")})
    yield
    fixes = yield
    bench.follow(fixes, "invariant item show <id>", id=bug)
    assert fixes[1].endswith("correct the status to what was proven")
    store.write_text(kept, encoding="utf-8")


# -- the docs -------------------------------------------------------------------------------------------------

@mended("docs.diagrams_current")
def _a_drawing_added(bench):
    bench.begin()
    bench.change({"docs/architecture/overview.md": "# Overview\n\nWords alone.\n"})
    yield
    assert (yield) == ["add a mermaid diagram to the changed doc"]
    bench.change({"docs/architecture/overview.md": "# Overview\n\n```mermaid\ngraph TD\n```\n"})


@mended("docs.area_documented", on="documented")
def _the_part_named(bench):
    bench.begin()
    bench.change({"src/till/m.py": "x = 2\n"})
    yield
    fixes = yield
    assert fixes[0].startswith("document ") and fixes[-1] == "invariant docs assess"
    bench.change({"docs/architecture/components/till.rst": (
        page("The till", "COMP_TILL") + "\nIt is ``src/till``.\n")})
    bench.run("docs", "assess")


@mended("docs.page_level", on="documented")
def _the_page_on_a_level(bench):
    bench.begin()
    bench.change({"docs/architecture/stray.rst": page("Stray", "COMP_STRAY")})
    yield
    fixes = yield
    bench.follow(fixes, 'invariant docs page new <level> "<title>"', level="component",
                 title="The desk")
    (bench.root / "docs/architecture/stray.rst").unlink()
    git(bench.root, "add", "-A")


LONG = "\n".join(f"Line {n}." for n in range(60)) + "\n"


@mended("docs.page_size", on="documented")
def _new_text_on_a_page_of_its_own(bench):
    first = "docs/architecture/system/index.rst"
    kept = (bench.root / first).read_text(encoding="utf-8")
    bench.begin()
    bench.change({first: f"{kept}\n{LONG}"})
    yield
    bench.follow((yield), 'invariant docs page new <level> "<title>"', level="component",
                 title="The desk")
    put(bench.root, {first: kept})
    git(bench.root, "add", "-A")


RECORD = """.. _adr-001:

ADR-001 — A record
==================

.. dec:: A record
   :id: DEC_ADR_001
   :status: accepted
   :implements: COMP_APP

   Accepted.
"""


@mended("docs.page_size", on="documented")
def _a_long_record_split(bench):
    parts = "".join(
        f"\n.. dec:: Part {n}\n   :id: DEC_ADR_001_D{n}\n   :status: accepted\n"
        f"   :part_of: DEC_ADR_001\n   :affects: COMP_APP\n\n   Words of {n}.\n" for n in range(1, 9))
    bench.begin()
    bench.change({"docs/decisions/ADR-001-a-record.rst": f"{RECORD}\nDecisions\n---------\n{parts}"})
    yield
    (line,) = yield
    code, text = bench.typed(line)
    assert code == 0, text
    git(bench.root, "add", "-A")


@mended("docs.page_size", on="documented")
def _a_long_backlog_in_a_folder(bench):
    bench.begin()
    for n in range(12):
        bench.json("item", "new", "idea", "--title", f"One more thing, number {n}", "--body",
                   "It would help.")
    git(bench.root, "add", "-A")
    yield
    bench.follow((yield), "invariant item migrate --to sphinx_needs --path <folder>",
                 folder="docs/items")
    git(bench.root, "add", "-A")


@mended("docs.builds_strict", on="documented")
def _the_docs_built(bench):
    bench.begin()
    bench.change({"docs/index.rst": "Bench\n=====\n\nMore.\n"})
    yield
    bench.follow((yield), "invariant docs build")


@mended("docs.builds_strict", on="documented")
def _the_docs_mended(bench):
    bench.begin()
    bench.change({"docs/index.rst": "Bench\n==\n"})
    bench.docs.failing(f"{bench.root}/docs/index.rst:2: CRITICAL: Title underline too short. "
                       "[docutils]\n")
    assert bench.run("docs", "build")[0] != 0
    yield
    assert (yield) == ["fix each named file and line, then: invariant docs build"]
    bench.change({"docs/index.rst": "Bench\n=====\n\nMore.\n"})
    bench.docs.holding()
    bench.ok("docs", "build")


@mended("docs.needs_traceable", on="documented")
def _the_entry_linked(bench):
    bench.begin()
    record = "docs/decisions/ADR-001-a-record.rst"
    bench.change({record: RECORD.replace("   :implements: COMP_APP\n", "")})
    bench.docs.holding("DEC_ADR_001", linked=False)
    bench.ok("docs", "build")
    yield
    link, built = yield
    assert "link each to one" in link and built == "after any change: invariant docs build"
    bench.change({record: RECORD})
    bench.docs.holding("DEC_ADR_001")
    bench.ok("docs", "build")


@mended("docs.design_home", on="documented")
def _the_decision_in_its_place(bench):
    where = ["docs/architecture/a-choice.md"]
    bench.begin()
    bench.bound()
    yield lambda: bench.refusal("docs.design_home", bench.edits(where[0]))
    line, _other = yield
    code, text = bench.typed(line.removeprefix("a decision: ").replace("<title>", "A choice"))
    assert code == 0, text
    (minted,) = (bench.root / "docs/decisions").glob("ADR-001*")
    where[0] = str(minted.relative_to(bench.root))


@mended("docs.decisions_recorded", on="documented")
def _the_draft_a_need(bench):
    bench.begin()
    bench.ok("session", "decisions", "add", "--draft", "Desks are round")
    yield
    fixes = yield
    bench.follow(fixes, 'invariant docs decision new "<title>"', title="Desks are round")
    bench.follow(fixes, "invariant session decisions resolve <n> <DEC_id>", n="1",
                 DEC_id="DEC_ADR_001")
    bench.docs.holding("DEC_ADR_001")
    bench.follow(fixes, "invariant docs build")


@mended("docs.increments_carried", on="documented")
def _the_increment_on_the_line(bench):
    bench.begin()
    bench.change({"docs/decisions/ADR-001-a-record.rst": (
        f"{RECORD}\nIncrements\n----------\n\n.. list-table::\n   :header-rows: 1\n\n"
        "   * - Inc\n     - Builds\n   * - 1\n     - The first.\n")})
    bench.docs.holding("DEC_ADR_001")
    bench.ok("docs", "build")
    bench.ok("session", "decisions", "add", "DEC_ADR_001")
    bench.setenv("INVARIANT_SESSION_ID", bench.id)            # a task's follow-up says its rank
    yield
    bench.follow((yield), 'invariant queue add "<LABEL>" --increment <INCREMENT_REF> --priority medium',
                 LABEL="The first", INCREMENT_REF="DEC_ADR_001#1")


@mended("items.decisions_linked", on="documented")
def _the_decision_it_names_is_there(bench):
    bench.begin()
    bench.bound()
    bench.ok("docs", "build")
    said = "Backlog\n=======\n\nRuled in DEC_ADR_001.\n"
    yield lambda: bench.refusal("items.decisions_linked", bench.edits("docs/backlog.rst", said))
    fixes = yield
    bench.follow(fixes, 'invariant docs decision new "<title>"', title="Desks are round")
    bench.docs.holding("DEC_ADR_001")
    bench.follow(fixes, "invariant docs build")


# -- the house rules ---------------------------------------------------------------------------------------------

BAD, GOOD = {"app/m.py": "x = 1\nprint(x)\n"}, {"app/m.py": "x = 2\n"}


def _inspecting(bench, files: dict[str, str]) -> None:
    bench.begin()
    bench.ok("pipeline", "advance", "reviewing", "--force", "--reason", "r")
    bench.change(files)


@mended("guidelines.mechanical_clean", on="ruled")
def _the_code_changed(bench):
    _inspecting(bench, BAD)
    yield
    assert (yield) == ["change the code so the guideline holds"]
    bench.change(GOOD)


def _inspected(check: str) -> None:
    @mended(check, on="ruled")
    def missing(bench):
        _inspecting(bench, {"judge/m.py": "x = 2\n"})
        yield
        (line,) = yield
        assert "--cite <path> <first> <last>" in line and "--note" in line
        bench.ok("guidelines", "verdict", "shop.seams", "--status", "pass", "--note", "it holds",
                 "--cite", "judge/m.py", "1", "1")

    @mended(check, on="ruled")
    def failed(bench):
        _inspecting(bench, {"judge/m.py": "import billing.inside\n"})
        bench.ok("guidelines", "verdict", "shop.seams", "--status", "fail", "--note", "past its front",
                 "--cite", "judge/m.py", "1", "1")
        yield
        (line,) = yield
        assert line.startswith("fix what the fail on shop.seams cites, then answer it again: ")
        bench.change({"judge/m.py": "import billing\n"})
        typed = line.partition(": ")[2].partition("  #")[0]
        for name, value in {"why": "it holds", "path": "judge/m.py", "first": "1", "last": "1"}.items():
            typed = typed.replace(f"<{name}>", value)
        code, text = bench.typed(typed)
        assert code == 0, text


_inspected("guidelines.verdicts_complete")
_inspected("guidelines.blocking_verdicts")


@mended("guidelines.ruleset_valid", on="ruled")
def _the_rules_mended(bench):
    kept = (bench.root / RULESET).read_text(encoding="utf-8")
    bench.begin()
    bench.change({RULESET: kept.replace("severity: blocker", "severity: loud", 1)})
    yield
    assert (yield) == [f"fix {RULESET}, then: invariant check guidelines.ruleset_valid"]
    put(bench.root, {RULESET: kept})


@mended("guidelines.user_rules_ruled", on="ruled")
def _the_change_taken_out(bench):
    kept = (bench.root / RULESET).read_text(encoding="utf-8")
    bench.begin()
    bench.change({RULESET: kept.replace("title: No printing", "title: Little printing")})
    yield
    (line,) = yield
    assert line.startswith("take the change out of the ruleset: ")
    put(bench.root, {RULESET: kept})
    # The command that makes such a change writes the ruling with it.
    assert bench.typed("invariant guidelines loosen shop.no-print --level warn --by <who> "
                       "--reason '<why>'")[0] == 0


@mended("guidelines.baseline_only_shrinks", on="ruled")
def _the_added_entry_taken_out(bench):
    bench.begin()
    bench.change(BAD)
    kept = (bench.root / KNOWN).read_text(encoding="utf-8")
    bench.ok("guidelines", "baseline", "--record", "--rule", "shop.no-print")
    yield
    (line,) = yield
    assert line.startswith("the baseline only shrinks: remove the added entries")
    put(bench.root, {KNOWN: kept})
    bench.change(GOOD)


@mended("guidelines.baseline_only_shrinks", on="ruled")
def _the_dead_entry_pruned(bench):
    put(bench.root, BAD)
    bench.ok("guidelines", "baseline", "--record", "--rule", "shop.no-print")
    git(bench.root, "add", "-A")
    git(bench.root, "commit", "-qm", "an old finding")
    bench.begin()
    bench.change(GOOD)
    yield
    bench.follow((yield), "invariant guidelines baseline --prune")


# -- a call a person or an agent words again ----------------------------------------------------------------------

@mended("privacy.clean")
def _said_without_the_person(bench):
    who = [OWNER]
    bench.begin()
    bench.bound()
    yield lambda: bench.refusal("privacy.clean", bench.edits(
        "docs/architecture/overview.md", f"The desk is {who[0]}.\n"))
    assert (yield)[0] == "describe by characteristics rather than identity"
    who[0] = "whoever keeps the books"


@mended("config.rulings_by_user")
def _the_ruling_left_out(bench):
    manifest = ".claude/invariant.yaml"
    bench.begin()
    bench.bound()
    kept = (bench.root / manifest).read_text(encoding="utf-8")
    more = ["  rulings:\n    lint.clean: {by: me, date: 2026-12-25, reason: r}\n"]
    yield lambda: bench.refusal("config.rulings_by_user", bench.edits(
        manifest, kept.replace("enforcement:\n", f"enforcement:\n{more[0]}", 1)))
    fixes = yield
    assert fixes[0] == "leave the ruling out of the edit"
    more[0] = ""
    # The other line writes the ruling once the user said yes, here at the terminal.
    assert fixes[1] == "invariant config set enforcement.rules.lint.clean <value> --to <signer>"
    assert bench.run("config", "set", "enforcement.rules.lint.clean", "warn", "--by", "owner",
                     "--reason", "r")[0] == 0


PROVEN = [pytest.param(check, fn, on, id=f"{check}-{fn.__name__.strip('_')}")
          for check, ways in MENDED.items() for fn, on in ways]


@pytest.mark.parametrize(("check", "fn", "on"), PROVEN)
def test_following_the_fix_lines_clears_the_check(request, check, fn, on):
    bench = request.getfixturevalue(on)
    steps = fn(bench)
    ask = next(steps) or (lambda: bench.asked(check))
    said = ask()
    assert not said["ok"] and said["level"] == "block", said
    next(steps)
    with pytest.raises(StopIteration):
        steps.send(said["fixes"])
    after = ask()
    assert after["ok"], after


# -- the same at a tool call, where the host asks ------------------------------------------------------------

def _refused_by(bench: Bench, check: str, said: str | None) -> list[str]:
    """The fix lines ``check`` said in a denial."""
    assert said is not None and f"[BLOCK] {check}:" in said, said
    mine = said.split(f"[BLOCK] {check}:", 1)[1].split("\n[", 1)[0]
    return re.findall(r"^ +try: (.*)$", mine, re.MULTILINE)


class TestATaskWithACopyOfItsOwn:
    def test_an_edit_waits_for_the_copy_and_for_the_route(self, bench):
        bench.begin(pipeline=False)
        bench.bound()
        said = bench.edits("app/m.py")
        fixes = _refused_by(bench, "session.isolated_before_edit", said)
        _refused_by(bench, "session.no_edit_in_main_checkout", said)
        bench.follow(fixes, "invariant session isolate --execute")
        tree = bench.json("session", "status", "--id", bench.id)["session"]["worktree"]
        there = f"{tree}/app/m.py"
        fixes = _refused_by(bench, "pipeline.started_before_edit", bench.edits(there))
        bench.follow(fixes, "invariant pipeline start --task '<what you are doing>'")
        assert bench.edits(there) is None

    def test_a_kill_by_name_ends_one_process_instead(self, bench):
        bench.begin()
        bench.bound()
        fixes = _refused_by(bench, "session.no_machine_wide_kill", bench.types("pkill -f server"))
        assert "see what a pattern matches, which signals nothing: pgrep -fl <pattern>" in fixes
        for typed in ('kill "$(cat server.pid)"', "pkill -P 4711", "pgrep -fl server"):
            assert bench.types(typed) is None

    def test_a_big_run_is_typed_the_way_that_waits(self, bench):
        bench.begin()
        bench.bound()
        said = bench.types("sh t.sh")
        if said is None:
            pytest.skip("this ecosystem's runs take no turn")
        for line in _refused_by(bench, "session.heavy_run_in_turn", said):
            assert bench.types(line.partition("  #")[0].replace("<test>", "a").replace(
                "<command>", "true")) is None

    def test_a_commit_lands_what_the_task_named(self, bench):
        bench.begin()
        bench.bound()
        bench.ok("session", "files", "add", "app/m.py")
        put(bench.root, {"app/other.py": "x = 2\n"})
        git(bench.root, "add", "app/other.py")
        said = bench.types("git commit -m 'more'")
        fixes = _refused_by(bench, "session.own_file_set_only", said)
        bench.follow(fixes, "invariant session files add <path>", path="app/other.py")
        assert "session.own_file_set_only" not in (bench.types("git commit -m 'more'") or "")


# -- the ways, where each thing was refused, typed ---------------------------------------------------------------



class TestARefusedAdvance:
    @pytest.fixture
    def refused(self, bench) -> dict:
        _code_changed(bench)
        code, text = bench.run("pipeline", "advance", "red")
        assert code == 1
        assert "[pass" not in text
        return {"text": text, **bench.json("pipeline", "advance", "red")}

    def test_it_shows_each_check_and_no_way_twice(self, refused):
        gates = {one["rule"]: one for one in refused["gates"] if one.get("choices")}
        assert "docs.read_architecture" in gates
        for one in gates.values():
            for choices in one["choices"]:
                offered = [way["id"] for way in choices["offers"]]
                assert offered == ["fix", "check", "force"]
                assert "Give it a one-time pass" in {w["title"] for w in choices["withheld"]}
        assert "“The architecture docs must be read first” (docs.read_architecture)" in refused["text"]
        assert "invariant override" not in refused["text"]
        assert refused["text"].count("invariant pipeline advance red --force") == 1

    def test_each_way_typed_lets_it_pass(self, bench, refused):
        for one in refused["gates"]:
            for choices in one.get("choices", ()):
                (lower,) = [way for way in choices["offers"] if way["id"] == "check"]
                code, text = bench.typed(lower["command"])
                assert code == 0, text
        assert bench.run("pipeline", "advance", "red")[0] == 0

    def test_the_step_pushed_through_passes_them_all(self, bench, refused):
        (line,) = {way["command"] for one in refused["gates"] for choices in one.get("choices", ())
                   for way in choices["offers"] if way["id"] == "force"}
        assert bench.typed(line)[0] == 0

    def test_a_list_of_all_leads_to_the_one_that_tells(self, bench, refused):
        text = bench.run("pipeline", "gates")[1]
        assert "to see how it can be settled: invariant check docs.read_architecture" in text
        assert "[force]" not in text


class TestARefusedStepOfTheTask:
    def test_a_review_and_a_merge(self, bench):
        bench.begin()
        bench.ok("session", "isolate", "--execute")
        tree = Path(bench.json("session", "status", "--id", bench.id)["session"]["worktree"])
        bench.stand_in(tree)
        put(tree, {"app/m.py": "x = 2\n"})
        git(tree, "commit", "-qam", "two")
        bench.ok("pipeline", "advance", "committed", "--force", "--reason", "r")
        bench.ok("session", "transition", "working", "--reason", "r")
        bench.ok("session", "plan", "add", "one thing")
        code, text = bench.run("session", "review")
        assert code == 1 and "“The plan of the task must be finished first”" in text
        assert "invariant session review --force --reason" in text
        assert bench.typed("invariant session review --force --reason '<why>'")[0] == 0
        bench.stand_in(bench.root)
        gates = bench.json("session", "merge", "--id", bench.id)["gates"]
        (choices,) = [c for one in gates for c in one.get("choices", ())
                      if c["case"]["gates"] == ["session.deliverables_complete"]]
        assert choices["case"]["step"] == "this landing"
        ways = {way["id"]: way for way in choices["offers"]}
        assert set(ways) == {"fix", "check", "force"}
        assert "takes no reason" in ways["force"]["recorded"]
        assert bench.typed(f"{ways['force']['command']} --id {bench.id}")[0] == 0
        assert (bench.root / "app/m.py").read_text(encoding="utf-8") == "x = 2\n"

    def test_a_move_by_hand(self, bench):
        bench.begin(pipeline=False)
        bench.change({"app/m.py": "x = 2\n"})
        bench.ok("session", "transition", "working", "--force", "--reason", "r")
        code, text = bench.run("session", "transition", "reviewed")
        assert code == 1
        line = "invariant session transition reviewed --force --reason '<why>'"
        assert line in text
        assert bench.typed(line)[0] == 0
        session = bench.json("session", "status", "--id", bench.id)["session"]
        assert session["state"] == "reviewed"
        assert session["overrides"][-1]["gates"] == ["pipeline.complete"]

    def test_a_push(self, bench, tmp_path):
        """Out of a project that sends nothing by itself, and only this once."""
        away = tmp_path / "away.git"
        git(tmp_path, "init", "-q", "--bare", "-b", "master", str(away))
        _landed(bench)
        git(bench.root, "remote", "add", "origin", str(away))
        try:
            (choices,) = [c for one in bench.json("session", "push", "--id", bench.id)["gates"]
                          for c in one.get("choices", ())]
            assert choices["case"]["title"] == "Work may be sent out only where the project allows it"
            (force,) = [way for way in choices["offers"] if way["id"] == "force"]
            assert "takes no reason" in force["recorded"]
            code, text = bench.typed(f"{force['command']} --id {bench.id}")
            assert code == 0, text
        finally:
            git(bench.root, "remote", "remove", "origin")
        assert git(away, "rev-parse", "master") == git(bench.root, "rev-parse", "master")


class TestARefusedItem:
    @pytest.fixture
    def idea(self, bench) -> str:
        bench.begin()
        item = bench.json("item", "new", "idea", "--title", "It could be told")["id"]
        for status in ("accepted", "in_progress"):
            bench.ok("item", "transition", item, status)
        bench.ok("item", "residue", item, "--add", "tell it in the guide")
        return item

    def test_a_move_says_how_it_can_be_settled(self, bench, idea):
        answer = bench.json("item", "transition", idea, "done")
        assert answer["advanced"] is False
        (choices,) = [c for one in answer["gates"] for c in one["choices"]]
        assert choices["case"]["title"] == "A finished item may owe nothing"
        ways = {way["id"]: way for way in choices["offers"]}
        assert set(ways) == {"fix", "check", "force"}
        assert "On the item in the backlog" in ways["force"]["recorded"]
        code, text = bench.typed(ways["force"]["command"])
        assert code == 0, text

    def test_its_fix_lines_clear_it(self, bench, idea):
        said = bench.json("item", "transition", idea, "done")["gates"][0]
        bench.follow(said["fixes"], "invariant item residue <id> --clear <text>",
                     id=idea, text="tell it in the guide")
        bench.ok("item", "transition", idea, "done")


class TestARefusedAction:
    def test_a_pass_lets_one_go_and_the_next_is_refused_again(self, bench):
        bench.begin()
        bench.bound()
        said = bench.types("pkill -f server")
        assert "“An agent may not end programs by their name”. If it is let through:" in said
        assert "--force" not in said
        line = "invariant override session.no_machine_wide_kill --reason '<why>'"
        assert f"The agent may do it itself: {line}" in said
        assert bench.typed(line)[0] == 0
        assert bench.types("pkill -f server") is None
        assert bench.types("pkill -f server") is not None

    def test_the_checkpoint_made_to_warn_stops_nothing(self, bench):
        bench.begin()
        bench.bound()
        ways = bench.ways("privacy.clean") if not bench.asked("privacy.clean")["ok"] else {}
        assert ways == {}
        said = bench.types("pkill -f server")
        (line,) = re.findall(r"Only you, at the Mac: (invariant config set .*)$", said, re.MULTILINE)
        assert bench.typed(line)[0] == 0
        assert bench.types("pkill -f server") is None

    def test_a_note_beside_the_text_settles_a_false_alarm(self, bench):
        bench.begin()
        bench.bound()
        text = f"The desk is {OWNER}.\n"
        said = bench.edits("docs/architecture/overview.md", text)
        assert "Mark it as safe to write down." in said and "written as a comment" in said
        assert "Permanent. Once it is in the project's history" in " ".join(said.split())
        (mark,) = re.findall(r"The agent does it: (.*)$", said, re.MULTILINE)
        marked = f"The desk is {OWNER}. <!-- {mark} -->\n"
        assert "privacy.clean" not in (bench.edits("docs/architecture/overview.md", marked) or "")

    def test_a_commits_message_has_no_place_for_a_note(self, bench):
        bench.begin()
        bench.bound()
        said = bench.types(f"git commit --allow-empty -m 'ask {OWNER}'")
        assert "[BLOCK] privacy.clean" in said and "Mark it as safe" not in said

    def test_the_users_own_word_takes_no_pass(self, bench):
        bench.begin()
        bench.bound()
        manifest = bench.root / ".claude/invariant.yaml"
        ruled = (manifest.read_text(encoding="utf-8")
                 + "\n# x\n").replace("enforcement:\n", (
                     "enforcement:\n  rulings:\n    lint.clean: {by: me, date: 2026-12-25, "
                     "reason: r}\n"), 1)
        said = bench.edits(".claude/invariant.yaml", ruled)
        assert "[BLOCK] config.rulings_by_user" in said
        told = said.split("“Only you may loosen what is locked”.", 1)[1].split("\n“", 1)[0]
        assert "one-time pass" not in told and "Make this checkpoint only warn." in told
        code, text = bench.run("override", "config.rulings_by_user", "--reason", "r")
        assert code == 2 and "invariant config set <key> <value> --to <signer>" in text


class TestAFullRunOnAChange:
    def test_it_says_how_one_may_go_and_one_goes(self, plugged):
        plugged.begin()
        plugged.change({"app/m.py": "x = 2\n"})
        code, text = plugged.run("pipeline", "test")
        assert code != 0 and "invariant pipeline test --selector <test>" in text
        assert "“One change may not start the full test run” (sweep.no_full_run) stops" in text
        assert "--force" not in text
        line = "invariant override sweep.no_full_run --reason '<why>'"
        assert line in text
        assert plugged.typed(line)[0] == 0
        assert plugged.run("pipeline", "test")[0] == 0
        assert plugged.run("pipeline", "test")[0] != 0
        assert plugged.run("pipeline", "test", "--selector", "tests/test_m.py")[0] == 0


class TestAPlugInABuildMayLock:
    CHECK = "plugins.removal_proven"

    def record(self, bench: Bench, *runs: str) -> None:
        for run in runs:
            bench.typed(f"invariant pipeline test --selector tests/removal.py::{run}")

    def test_keeping_it_in_every_build_settles_a_locked_run(self, plugged):
        plugged.begin()
        plugged.change({"src/loose/m.py": "x = 2\n"})
        assert "essential" not in plugged.ways(self.CHECK)       # its absent run is owed as well
        self.record(plugged, "absent-loose")
        way = plugged.ways(self.CHECK)["essential"]
        assert way["title"] == "Keep the plug-in in every build" and "run again" in way["note"]
        code, text = plugged.typed(way["command"])
        assert code == 0, text
        self.record(plugged, "absent-loose")                      # the rules are part of the tree
        assert plugged.asked(self.CHECK)["ok"]

    def test_one_that_is_sold_cannot_be_kept_in(self, plugged):
        plugged.begin()
        plugged.change({"src/sold/m.py": "x = 2\n"})
        self.record(plugged, "absent-sold")
        assert "essential" not in plugged.ways(self.CHECK)
        assert plugged.typed(
            "invariant guidelines plugins essential sold --by <who> --reason '<why>'")[0] != 0

    def test_its_fix_lines_clear_it(self, plugged):
        plugged.begin()
        plugged.change({"src/loose/m.py": "x = 2\n"})
        for line in plugged.asked(self.CHECK)["fixes"]:
            plugged.typed(line)
        assert plugged.asked(self.CHECK)["ok"]


# -- every check that can stop work is followed somewhere -------------------------------------------------------------

#: Followed in the tests above that ask at a tool call or at a step.
ASKED_ABOVE = {
    "session.isolated_before_edit", "session.no_edit_in_main_checkout",
    "pipeline.started_before_edit", "session.no_machine_wide_kill", "session.heavy_run_in_turn",
    "session.own_file_set_only", "item.residue_matches_status", "sweep.no_full_run",
    "plugins.removal_proven", "session.shared_file_asked", "session.patches_settled",
}
#: What needs a store, a passkey or the tests of what came in: the test that types the fix's
#: command and finds the check satisfied, with the command as it stands there.
ELSEWHERE = {
    "session.tested_as_landed": (
        "test_adr_046_landing",
        "test_with_source_come_in_the_merge_waits_for_the_tests_over_the_tree_that_lands",
        '"pipeline", "test", "--selector"'),
    "session.parts_declared": (
        "test_adr_046_sharing", "test_a_looking_session_makes_no_worktree_before_it_has_answered",
        'parts(batch, sid, "look.py"'),
    "store.docs_lock_held": (
        "test_adr_014_docs_lock_host",
        "test_the_second_session_is_denied_until_the_first_releases_then_granted", '"docs", "lock"'),
    "store.docs_lock_released": (
        "test_adr_014_per_leg_gates", "test_a_held_unit_holds_the_design_state",
        "unlock(hosts, capsys)"),
    "config.changes_signed": (
        "test_config_changes_signed", "test_the_line_it_names_settles_it",
        'args[:3] == ["invariant", "config", "set"]'),
}
#: What no test can type, and why.
NOBODY_HERE = {
    "session.no_window_close": (
        "its fix is to leave another task's conversation open and to ask the user: a person "
        "decides, and nothing is typed"),
}


def _can_stop_work() -> set[str]:
    from invariant.core.manifest import (
        MANDATE_RULES,
        Level,
        _load_profile,
        profile_names,
    )

    stops = (Level.BLOCK, Level.ASK)
    return {rule for name in profile_names() for rule, level in _load_profile(name).items()
            if Level.parse(level) in stops} | set(MANDATE_RULES)


def test_the_fix_lines_of_every_check_that_can_stop_work_are_followed():
    followed = {*MENDED, *ASKED_ABOVE, *ELSEWHERE}
    assert _can_stop_work() - followed == set(NOBODY_HERE)
    assert followed & set(NOBODY_HERE) == set()


@pytest.mark.parametrize("check", ELSEWHERE)
def test_the_test_that_follows_them_types_the_fix(check):
    module, name, typed = ELSEWHERE[check]
    source = (Path(__file__).parent / f"{module}.py").read_text(encoding="utf-8")
    (body,) = [ast.get_source_segment(source, node) for node in ast.walk(ast.parse(source))
               if isinstance(node, ast.FunctionDef) and node.name == name]
    assert typed in body


class TestTasksSideBySide:
    """A project of its own: what these do to it, no other test may find."""

    def test_a_file_is_asked_for_and_a_change_is_answered(self, tmp_path, monkeypatch):
        batch = Batch(tmp_path, monkeypatch)
        one, two = batch.task("numbers", "numbers.py"), batch.task("parts", "parts.py")
        batch.edits(one, "shared.py", with_line(BODY, 2, "one's own line"))

        def typed(tree, said: str, start: str, **filled: str):
            (line,) = [found for found in re.findall(r"invariant session patch .*", said)
                       if found.startswith(start)][:1]
            line = line.partition("  #")[0].replace("<one line>", "a line")
            return batch.must(tree, *shlex.split(line)[1:])

        refused = batch.tries(two, "shared.py")
        assert "[BLOCK] session.shared_file_asked" in refused
        typed(two, refused, "invariant session patch ask")
        assert batch.tries(two, "shared.py") is None
        batch.edits(two, "shared.py", with_line(BODY, 15, "two's own line"))
        typed(two, refused, "invariant session patch offer")

        batch.commit(one, "the work of one")
        batch.tested(one)
        held = batch.run(one, "check", "session.patches_settled")
        assert held.code == 1 and "“Changes sent between tasks must be answered first”" in held.out
        typed(one, held.out, "invariant session patch show")
        typed(one, held.out, "invariant session patch apply")
        batch.commit(one, "and a change of two's")
        for _ in range(2):                          # what was taken is tested, as it says next
            said = batch.run(one, "check", "session.patches_settled")
            again = re.search(r"invariant pipeline test.*", said.out)
            if again:
                batch.must(one, *shlex.split(again.group(0).replace("<test>", "tests/test_app.py"))[1:])
        assert batch.run(one, "check", "session.patches_settled").code == 0


# -- what cannot be lowered says why ---------------------------------------------------------------------------------

def test_a_check_of_docs_held_strictly_says_why_it_cannot_be_lowered(bench):
    steps = _the_docs_strict_again(bench)
    next(steps)
    (choices,) = bench.asked("docs.mandate_kept")["choices"]
    assert "check" not in {way["id"] for way in choices["offers"]}
    closed = {one["title"]: one["why"] for one in choices["withheld"]}
    assert closed["Make this checkpoint only warn"] == (
        "Your documents are held to the strict form, so this stays on.")
    code, _text = bench.run("config", "set", "enforcement.rules.docs.mandate_kept", "warn",
                            "--by", "owner", "--reason", "r")
    assert code != 0


def test_a_project_with_no_settings_of_its_own_says_so():
    nowhere = SimpleNamespace(floored=dict, located=False)
    refusal = rulings.check_lowering_refusal(nowhere, "lint.clean")
    assert refusal.plain == (
        "This project keeps no settings of its own, so there is nowhere to write it.")
    assert plainwords.technical(refusal.plain) == () and refusal.text


def test_work_done_on_a_forbidden_model_stops_at_every_level(bench):
    ctx = _context(bench)
    failed = rules.Evaluated("agents.design_agent_ran", rules.Level.BLOCK, replace(
        rules.Verdict.fail("m"), floor=rules.Level.BLOCK))
    (choices,) = blocked.choices(ctx, [failed], lambda gate: routes.advance_to("red"))
    closed = {one.title: one.why for one in choices.withheld}
    assert closed["Make this checkpoint only warn"] == (
        "Work done on a forbidden model stops at every level.")


def _context(bench: Bench) -> rules.RuleContext:
    from invariant.core.manifest import Manifest

    return rules.RuleContext(manifest=Manifest.locate(bench.root), cwd=bench.root)


def test_a_step_of_the_project_goes_by_its_summary(bench):
    manifest = bench.root / ".claude/invariant.yaml"
    put(bench.root, {".claude/invariant.yaml": manifest.read_text(encoding="utf-8") + (
        "steps: {smoke: {at: pipeline.enter.red, run: 'false', level: block, "
        "summary: The page answers.}}\n")})
    git(bench.root, "commit", "-qam", "a step")
    bench.begin()
    (choices,) = bench.asked("step.smoke")["choices"]
    assert choices["case"]["title"] == "The page answers"
    assert choices["follows"]["says"].startswith("It comes back.")
    ways = {way["id"]: way for way in choices["offers"]}
    assert set(ways) == {"fix", "check", "force"}
    code, text = bench.typed(ways["check"]["command"])
    assert code == 0, text
    assert bench.asked("step.smoke")["level"] == "warn"
