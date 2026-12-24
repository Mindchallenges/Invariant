"""ADR-044 increment 1: the ways past a block, their words and their spelling.

``core/routes`` holds each way once. What a person reads of one is plain
words; what is typed stands in its commands alone, and nowhere else in the
engine is a way's command spelled. The cases here are made by hand, so every
way is asked about every kind of case; ``test_adr_044_blocked`` has the real
ones.
"""

from __future__ import annotations

import ast
import dataclasses
import itertools
import json
import re
from pathlib import Path

import pytest

import invariant
from invariant.core import guidelines, plainwords, routes
from invariant.core.routes import (
    ROUTES,
    Against,
    Case,
    Checkpoint,
    Place,
    Plugin,
    Refusal,
    Returns,
    Stopped,
    Stopping,
    advance_to,
    choices,
    lines,
)

RULE, PATH, STAMP = "billing.no-leak", "src/billing/secret_door.py", "0a1b2c3d4e5f"
TITLE = "Billing keeps to itself"
PLAIN = ("title", "when", "does", "reach", "skips", "recorded", "who", "undo", "good", "cost",
         "note")
STEP = advance_to("committed", landing=True)


def case(**more) -> Case:
    given = {
        "gates": ("guidelines.mechanical_clean",), "returns": Returns.FILE, "title": TITLE,
        "stopped": Stopped(
            against=(Against.NEW,), rule=RULE, places=(Place(PATH, 3, STAMP),), files=(PATH,),
            fixes=(f"change {PATH}, then: invariant check guidelines.mechanical_clean",)),
        "says": (f"1 new finding: {RULE} {PATH}:3",), "step": STEP,
    }
    return Case(**given | more)


def against(*kinds: Against, **more) -> Stopped:
    return dataclasses.replace(case().stopped, against=kinds, **more)


NO = Refusal("This rule takes none.", f"{RULE} takes none", "invariant guidelines show")

#: Every shape of case a way can be asked about.
SHAPES = {
    "a finding": case(),
    "the user's rule": case(user_owned=True, signers=("Ada",)),
    "several signers": case(user_owned=True, signers=("Ada", "Bea")),
    "a layer's rule": case(lowers_map=True, user_owned=True, removal=Refusal(
        "This rule comes from the layer map. Lower the map, or switch it off.", "x")),
    "a plug-in's rule": case(exception=NO, lowering=NO, removal=NO,
                             plugin=Plugin("acme.billing", approve=True)),
    "a locked run": case(gates=("plugins.removal_proven",), stopped=against(Against.NEW, rule=None),
                         plugin=Plugin("acme.billing", essential=True)),
    "a refused pass": case(override=NO, known_list=NO),
    "a dead entry": case(known=(Place(PATH, None, STAMP),)),
    "not read": case(stopped=against(Against.UNREADABLE)),
    "not inspected": case(stopped=against(Against.UNJUDGED, holds_at_warn=True, places=()),
                          judged=True, returns=Returns.ONCE),
    "stale": case(stopped=against(Against.STALE, holds_at_warn=True, places=()), judged=True),
    "failed": case(stopped=against(Against.FAILED, note="It says x.", left=2), judged=True),
    "sent back": case(stopped=against(Against.OVERTURNED, note="look again", holds_at_warn=True),
                      judged=True),
    "several places": case(stopped=against(Against.NEW, places=(
        Place(PATH, 3, STAMP), Place(PATH, 9, "ffffffffffff")), files=(PATH, "b.py"))),
    "no rules": case(stopped=Stopped((Against.RULES_UNREAD,)), title=""),
    "no list": case(stopped=Stopped((Against.LIST_UNREAD,)), title=""),
    "no base": case(stopped=Stopped((Against.CHANGE_UNREAD,)), title=""),
    "no step": case(step=None),
    "others": case(stopping=(Stopping(TITLE, False), Stopping("The core stands alone", True),
                             Stopping("", None), Stopping("Seams are kept", True))),
    "others without a name": case(stopping=(Stopping("", None), Stopping("", None))),
    "the privacy checkpoint": case(gates=("privacy.clean",), stopped=against(Against.NEW, rule=None),
                                   returns=Returns.HISTORY, markable=True),
    "a checkpoint": case(gates=("lint.clean",), stopped=against(Against.NEW, rule=None),
                         checkpoint=Checkpoint("lint.clean")),
    "a checkpoint the project raised": case(
        gates=("lint.clean",), stopped=against(Against.NEW, rule=None),
        checkpoint=Checkpoint("lint.clean", ruled=False), signers=("Ada",)),
    "a floored checkpoint": case(
        gates=("docs.builds_strict",), stopped=against(Against.NEW, rule=None),
        checkpoint=Checkpoint("docs.builds_strict", refusal=NO)),
}
ALL = [pytest.param(one, id=f"{name}, {returns.value}") for name, shape in SHAPES.items()
       for returns in Returns for one in [dataclasses.replace(shape, returns=returns)]]


def sentences(found) -> list[str]:
    """Every text of ``found`` a person reads."""
    data = found.to_dict()
    told = [data["follows"]["says"]]
    if not data["case"]["quoted"]:
        told.append(data["case"]["found"])
    for way in data["offers"]:
        told += [way[key] for key in PLAIN if way[key] is not None]
        told += [way["follows"]["says"]] if way["follows"] else []
    return told + [text for one in data["withheld"] for text in (one["title"], one["why"])]


# -- the table ------------------------------------------------------------------------------------

def test_the_ways_are_the_records_in_its_order():
    assert [route.id for route in ROUTES] == [
        "fix", "mark", "once", "line", "file", "warn", "retire", "check", "baseline", "approve",
        "essential", "force"]


def test_only_the_fix_is_recommended_and_every_other_says_when_it_is_right():
    (fix, *others) = ROUTES
    assert fix.recommended and fix.when is None
    for route in others:
        assert not route.recommended and route.when.startswith("Right when "), route.id


def test_each_shape_opens_a_way_so_that_every_way_is_asked():
    opened = {way.id for shape in SHAPES.values() for way in choices(shape).offers}
    assert opened == {route.id for route in ROUTES}


@pytest.mark.parametrize("shape", ALL)
def test_the_fix_is_first_and_always_open(shape):
    first = choices(shape).offers[0]
    assert (first.id, first.recommended, first.follows) == ("fix", True, None)
    assert first.command is None and first.how == shape.stopped.fixes


# -- plain words ----------------------------------------------------------------------------------

@pytest.mark.parametrize("shape", ALL)
def test_what_a_person_reads_holds_nothing_to_type(shape):
    for text in sentences(choices(shape)):
        assert text and text[0].isupper(), text
        assert plainwords.technical(text) == (), text
        assert not re.search(r"[`*_<>|{}\[\]]|--|\b[a-z]+\.[a-z]+\b", text), text
        for own in (RULE, PATH, STAMP, "acme.billing", "invariant"):
            assert own not in text, text


@pytest.mark.parametrize("shape", ALL)
def test_the_rule_the_path_and_the_fingerprint_stand_in_the_commands_alone(shape):
    data = choices(shape).to_dict()
    for way in data["offers"]:
        typed = " ".join([way["command"] or "", way["undo_command"] or "", *way["how"]])
        rest = json.dumps({key: value for key, value in way.items()
                           if key not in ("command", "undo_command", "how")})
        for own in (RULE, PATH, STAMP):
            assert own not in rest
        if way["id"] in ("once", "line", "file", "warn", "retire", "baseline"):
            assert (RULE in typed) or shape.lowers_map
        if way["id"] == "line":
            assert PATH in typed and STAMP in typed


def test_the_words_are_the_ones_the_user_picked():
    """ADR-045 ruling 37, as DEC_ADR_045_I13 reads it."""
    titles = {route.id: route.title for route in ROUTES}
    assert titles["once"] == "Give it a one-time pass"
    assert titles["line"] == "Give this line a standing pass"
    assert titles["file"] == "Give this file a standing pass"
    assert titles["check"] == "Make this checkpoint only warn"
    assert titles["force"] == "Pass every checkpoint, this once"
    told = " ".join(t for shape in SHAPES.values() for t in sentences(choices(shape))).lower()
    for old in ("session", "judgement", "judged again", "exception", "the project's rules", "reviews",
                "verdict", "overturn", "claude", "override", "gate"):
        assert not re.search(rf"\b{old}\b", told), old


# -- what follows ---------------------------------------------------------------------------------

@pytest.mark.parametrize("shape", ALL)
def test_a_permanent_answer_says_so_first_whichever_way_it_is_let_through(shape):
    found = choices(shape)
    told = [found.follows, *(way.follows for way in found.offers if way.follows is not None)]
    for one in told:
        assert one.says.startswith("Permanent.") is one.permanent, one.says
        assert one.adds is None
    if found.follows.permanent:
        kept = {"approve", "essential", "baseline"}
        assert all(way.follows.permanent for way in found.offers
                   if way.follows is not None and way.id not in kept)


def test_the_six_answers():
    permanent = {returns for returns in Returns if returns.follows.permanent}
    assert permanent == {Returns.MAIN, Returns.ONCE, Returns.HISTORY}
    assert len({returns.follows.says for returns in Returns}) == 6


def test_every_engine_and_every_kind_says_what_follows():
    assert all(isinstance(engine.returns, Returns) for engine in guidelines.ENGINES.values())
    assert {*guidelines.KIND_RETURNS, *guidelines.ENGINE_KINDS, "engine"} == {
        *guidelines.KINDS, *guidelines.DERIVED_KINDS}


def test_an_engine_that_does_not_say_it_cannot_be_made():
    with pytest.raises(TypeError, match="returns"):
        guidelines.Engine(name="new", kind="pattern", read=None, summary=None)


# -- which ways a case has -------------------------------------------------------------------------

def ways(shape) -> set[str]:
    return {way.id for way in choices(shape).offers}


def why(shape) -> dict[str, str]:
    return {one.title: one.why for one in choices(shape).withheld}


def test_a_refusal_closes_its_way_with_its_plain_sentence():
    found = why(SHAPES["a refused pass"])
    assert found["Give it a one-time pass"] == "This rule takes none."
    assert "takes none," not in " ".join(found.values())


def test_a_gate_that_cannot_judge_leaves_the_fix_and_the_step():
    for name in ("no rules", "no list", "no base"):
        assert ways(SHAPES[name]) == {"fix", "force"}
        assert why(SHAPES[name])["Every other way"].endswith("so no other way can be judged.")


def test_the_two_that_reach_too_far_are_named_last():
    last = [one.title for one in choices(case()).withheld[-2:]]
    assert last == ["Switch every rule off for a while", "Make the checkpoint of all house rules only warn"]


def test_a_layers_rule_lowers_the_map_and_says_so():
    (warn,) = [way for way in choices(SHAPES["a layer's rule"]).offers if way.id == "warn"]
    assert "guidelines loosen layers --level warn" in warn.command
    assert warn.reach.startswith("Every rule about which layer may use which, not only this one")


def test_a_plug_ins_approval_is_offered_only_where_it_is_the_question():
    assert "approve" in ways(SHAPES["a plug-in's rule"]) and "approve" not in ways(case())
    assert "Approve what the plug-in needs" not in why(case())


def test_who_may_lower_a_checkpoint():
    def way(name):
        (found,) = [w for w in choices(SHAPES[name]).offers if w.id == "check"]
        return found.who, found.asks, found.command

    assert way("a checkpoint")[:2] == ("Only you, at the Mac.", True)
    signed = dataclasses.replace(SHAPES["a checkpoint"], signers=("Ada",))
    (found,) = [w for w in choices(signed).offers if w.id == "check"]
    assert found.who == "You sign it." and found.command == (
        "invariant config set enforcement.rules.lint.clean warn --to Ada --reason '<why>' --json")
    who, asks, command = way("a checkpoint the project raised")
    assert not asks and who == "The agent may change it, and the change shows it."
    assert command == "invariant config set enforcement.rules.lint.clean warn"
    assert "Make this checkpoint only warn" in why(SHAPES["a floored checkpoint"])


# -- the block a terminal prints ---------------------------------------------------------------------

def test_the_block_names_the_rule_the_ways_and_the_closed_ones():
    text = "\n".join(lines([choices(SHAPES["the user's rule"])]))
    assert text.startswith(f"“{TITLE}” ({RULE}) stops this landing. The rule is yours.\n")
    assert "  If it lands without a fix: It comes back." in text
    assert "  * Fix the cause [fix] (recommended)" in text
    assert f"      You sign it: invariant override {RULE} --to Ada --reason '<why>' --json" in text
    assert "  Not offered:" in text


def test_the_block_quotes_an_inspector():
    assert "  It says: It says x." in lines([choices(SHAPES["failed"])])


def test_rules_whose_ways_read_the_same_share_a_block():
    other = case(title="Another", stopped=against(Against.NEW, rule="billing.other"))
    text = "\n".join(lines([choices(case()), choices(other)]))
    assert text.count("[retire]") == 1 and "invariant guidelines retire billing.other" in text
    apart = "\n".join(lines([choices(case()), choices(SHAPES["not inspected"])]))
    assert apart.count("[retire]") == 2


def test_many_lines_for_one_way_are_counted_after_the_first():
    many = tuple(f"src/a{n}.py" for n in range(9))
    found = choices(case(stopped=against(Against.UNJUDGED, places=(), files=many), judged=True))
    text = "\n".join(lines([found]))
    assert "and 6 more like it\n" in text and "src/a8.py" not in text
    (way,) = [w for w in found.offers if w.id == "file"]
    assert len(way.command.splitlines()) == 9


def test_many_lines_in_one_file_are_not_counted_as_files():
    many = tuple(Place(PATH, n, f"{n:012x}") for n in range(1, 8))
    text = "\n".join(lines([choices(case(stopped=against(Against.NEW, places=many)))]))
    assert "and 4 more like it\n" in text and "for each file" not in text


# -- one place spells a command ------------------------------------------------------------------------

SPELLED = re.compile(
    r"invariant override|guidelines (?:except|loosen|retire)|guidelines plugins (?:approve|essential)"
    r"|baseline --record --rule|pipeline advance [^ ]+ --force|rules loosen"
    r"|enforcement\.rules\.\S+ warn")
ENGINE = Path(invariant.__file__).parent
#: The modules the ways past a block go through.
LOOKED_AT = [*(f"core/{name}.py" for name in (
    "blocked", "findings", "guidelines", "manifest", "rules", "rulings", "verdicts")),
    "domains/guidelines.py", "domains/pipeline.py", "domains/session.py",
    # Since increment 4 a request carries them.
    "core/signing.py", "core/signingstore.py", "domains/signing.py", "oracle/signing.py",
    "oracle/panel.py", "cli/signed_entries.py"]
#: The engine's own gates, whose fix lines and refusals still spell a way (increment 2).
STILL = {
    "_no_machine_wide_kill", "_forbidden_model_verdict", "_docs_updated",
    "_docs_updated_in_store", "_judge_snapshots", "_rulings_by_user", "_log_refused",
    "_ruled_by_user", "_docs_mandate_kept", "_guidelines_user_rules_ruled", "_sweep_no_full_run",
    "_privacy_clean", "_review_boundary_content_in_scope", "_FORCED_LANDING",
}


def _spelled(path: Path) -> dict[str, list[str]]:
    """Each text of ``path`` that spells a way's command, by the function or
    the name it stands in. A docstring tells about one and is no text of it."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    told = {id(node.body[0].value) for node in ast.walk(tree)
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and node.body
            and isinstance(node.body[0], ast.Expr)}
    found: dict[str, list[str]] = {}

    def walk(node, where):
        if isinstance(node, ast.FunctionDef):
            where = node.name
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and not where:
            where = node.targets[0].id
        if isinstance(node, ast.JoinedStr):
            text = "".join(v.value if isinstance(v, ast.Constant) else "x" for v in node.values)
            if SPELLED.search(text):
                found.setdefault(where, []).append(text)
            return
        if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                and id(node) not in told and SPELLED.search(node.value)):
            found.setdefault(where, []).append(node.value)
        for child in ast.iter_child_nodes(node):
            walk(child, where)

    walk(tree, "")
    return found


@pytest.mark.parametrize("module", LOOKED_AT)
def test_no_ways_command_is_spelled_outside_core_routes(module):
    left = set(_spelled(ENGINE / module)) - STILL
    assert left == set(), {name: _spelled(ENGINE / module)[name] for name in left}


def test_the_list_of_what_increment_2_still_owes_holds_nothing_finished():
    spelled = set(itertools.chain.from_iterable(_spelled(ENGINE / m) for m in LOOKED_AT))
    assert STILL - spelled == set()


def test_core_routes_reads_nothing_and_imports_nothing_of_the_engine():
    tree = ast.parse(Path(routes.__file__).read_text(encoding="utf-8"))
    imported = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not any(node.level for node in ast.walk(tree) if isinstance(node, ast.ImportFrom))
    assert imported <= {"__future__", "collections.abc", "dataclasses", "enum"}
