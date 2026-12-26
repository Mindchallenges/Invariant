"""What the Mac says of a house rule in the app (ADR-045 I19B, ruling 37).

``oracle/rulebook`` has the facts and this has every sentence, title and name about them, so
that a rule, its row and its sheets say the same. The page
``docs/architecture/interfaces/oracle-app/house-rules.rst`` has them all, state by state.
A rule's own words and a path are not this module's: they pass through as they are.

**A reason says what to do about it.** Why a rule may not be changed comes from the engine
as a fact in plain words; what can be done instead is added here.

**What is said is all of it, and no more than is so.** A pass for one line is one for each
line with its text; what a rule that is switched off asks holds nobody yet; and where something
else than a judge answers a rule, a checkpoint goes neither by its words nor by how it holds, and
a program not by its words.

Tables and functions over them, so no pattern is named: :data:`ROWS` has what is said of each
thing that may be done to a rule.
"""

from __future__ import annotations

import datetime
import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..domains.settingread import day_words
from ..domains.settings import STANDS_ALREADY
from .contract.rulebook import RuleDeed, RuleHold, RuleLevel, RulePlanning
from .contract.shared import Detail

if TYPE_CHECKING:
    from .rulebook import HouseRule, NoDraft, Pass, RuleWord

# -- the list ------------------------------------------------------------------------

ASKED = ("No calls for you here. The rules hold until you change one, and every change asks for "
         "your passkey.")
#: Of rules in the older form, in which no change can be made from here.
ONLY_READ = "No calls for you here. The rules hold until you change one."
OLDER = ("They are written in an older form, which keeps no word of yours, so they are changed at "
         "the Mac.")
NOBODY = ("No project is registered on this Mac yet. The house rules of the first one stand here "
          "once it is.")
NONE = ("{project} has no house rules yet. They are begun at the Mac. Until then no change is held "
        "to any.")
UNREAD = ("The house rules of {project} cannot be read. Look at them on the Mac. Until then none "
          "can be changed here.")

#: What is technical, by its name.
ID, FILE, HOLDS_IN, NOT_IN = "Rule", "File", "Holds in", "Not in"
#: What each line for the Mac does.
BEGIN = "Begin them"
WHAT_IS_WRONG = "Show what is wrong"
NEWER = "Bring them into the newer form"
SHOW = "Show them all"
PAGES = "Show which page was changed by hand"
ADD = "Add a rule"
LOOSER_LAYERS = "Make the whole list of layers looser"
STRICTER_LAYERS = "Make the whole list of layers stricter"

# -- one rule ------------------------------------------------------------------------

GONE = "This rule is not in the house rules any more."
STAYS = "No calls for you. It holds as it is until you change it."
STAYS_OFF = "No calls for you. It is switched off until you change it."
#: The same of a rule in the older form, whose four rows have no reason of their own.
OLD_STAYS = ("No calls for you. {how} The rules are written in an older form, which keeps no word "
             "of yours, so they are changed at the Mac.")

HOLDS: Mapping[RuleLevel, str] = {
    "blocker": "It stops the work.", "warn": "It only warns.", "off": "It is switched off."}
#: The levels, the strictest first.
LEVELS: tuple[RuleLevel, ...] = ("blocker", "warn", "off")
CHECKED_BY = {"agent": "An agent judges each change.", "program": "A program checks each change.",
              "checkpoint": "One of Oracle’s own checkpoints answers it."}
#: The project's list a rule follows from, and where a rule comes from beside that.
LISTS = {"layers": "list of layers", "plug-ins": "list of plug-ins"}
_CAME = {"default": "It came with the rules every project starts with.",
         "own": "It is {project}’s own.",
         **{came: f"It follows from the project’s {name}." for came, name in LISTS.items()}}

#: A place that is the whole project, and one that names nothing but an ending.
_ALL = frozenset({"**", "**/*", "*", "."})
_ENDING = re.compile(r"\*\*/\*(\.[\w-]+(?:\.[\w-]+)*)")
#: What makes a path more than one file.
_WIDE = re.compile(r"[*?\[]|/$")


def day(written: str, today: datetime.date) -> str:
    """ "10 December"; as it is written where that is no day."""
    try:
        return day_words(datetime.date.fromisoformat(written), today)
    except ValueError:
        return written


def whose(word: RuleWord, you: str | None) -> str:
    """ "you", or the name of whoever ruled. ``you`` is the one name every passkey that
    can sign goes by, ``None`` where there are several."""
    return "you" if word.by == you else word.by


def ruled(word: RuleWord, you: str | None, today: datetime.date) -> str:
    return f"By {whose(word, you)}, on {day(word.date, today)}."


def changed(rule: HouseRule, you: str | None, today: datetime.date) -> tuple[str, str] | None:
    """What the user changed about a rule, and the day of the last of it as it is written;
    ``None`` where they changed nothing. A rule that was only added is none."""
    passes = [one for one in rule.passes if one.ruled is not None]
    said = [_passes(passes)] if passes else []
    words = [one.ruled for one in passes if one.ruled is not None]
    if rule.ruled is not None and rule.level != "blocker":
        said.append({"warn": "Only warns.", "off": "Switched off."}[rule.level])
        words.append(rule.ruled)
    if rule.ruled is not None and rule.reworded is not None:
        said.append("Your own words." if rule.ruled.by == you else "Other words.")
        words.append(rule.ruled)
    if not words:
        return None
    last = max(words, key=lambda word: word.date)
    return " ".join([*said, ruled(last, you, today)]), last.date


def _passes(passes: Sequence[Pass]) -> str:
    """ "1 file has a standing pass." """
    whole = {one.path for one in passes if one.fingerprint is None}
    lines = [one for one in passes if one.fingerprint is not None]
    noun = "place" if any(_WIDE.search(path) for path in whole) else "file"
    said = [_some(count, word) for count, word in ((len(whole), noun), (len(lines), "line"))
            if count]
    many = len(whole) + len(lines) > 1
    return f"{' and '.join(said)} {'have' if many else 'has'} a standing pass."


def _some(count: int, one: str) -> str:
    return f"{count} {one}{'' if count == 1 else 's'}"


def topic(levels: Sequence[RuleLevel]) -> str:
    """How the rules of a topic hold: "Every one stops the work.", or what differs."""
    warn, off = levels.count("warn"), levels.count("off")
    said = [*([f"{warn} only warn{'s' if warn == 1 else ''}"] if warn else []),
            *([f"{off} {'is' if off == 1 else 'are'} switched off"] if off else [])]
    return f"{', '.join(said)}." if said else "Every one stops the work."


def stays(level: RuleLevel, keeps_rulings: bool) -> str:
    """The first sentence of a rule's screen."""
    if not keeps_rulings:
        return OLD_STAYS.format(how=HOLDS[level])
    return STAYS_OFF if level == "off" else STAYS


def where(rule: HouseRule, project: str) -> str:
    """Where a rule holds; each place is named under Technical details."""
    places = list(rule.places)
    endings = [found.group(1) if (found := _ENDING.fullmatch(one)) else None for one in places]
    if not places or _ALL & set(places):
        said = f"Everywhere in {project}"
    elif all(endings):
        said = f"Every file that ends in {_either([one for one in endings if one])}"
    else:
        said = f"In {_some(len(places), 'place')} of {project}"
    but = f", but for {_some(len(rule.but_not), 'place')}" if rule.but_not else ""
    return f"{said}{but}."


def _either(words: Sequence[str]) -> str:
    return " or ".join(filter(None, (", ".join(words[:-1]), words[-1])))


def since(rule: HouseRule, project: str, you: str | None, today: datetime.date) -> str:
    """Since when a rule is as it is, and by whom, as far as the Mac can tell."""
    said = []
    if rule.ruled is not None:
        said.append(f"As it is now since {day(rule.ruled.date, today)}, by "
                    f"{whose(rule.ruled, you)}.")
    if rule.reworded is not None and (rule.ruled is None or rule.ruled.date != rule.reworded):
        said.append(f"In these words since {day(rule.reworded, today)}.")
    return " ".join(said) or _CAME[rule.came].format(project=project)


def facts(rule: HouseRule, project: str, you: str | None, today: datetime.date
          ) -> tuple[Detail, ...]:
    """The table under what a rule asks."""
    return (Detail("How it holds", HOLDS[rule.level]),
            Detail("Who checks it", CHECKED_BY[rule.checked_by]),
            Detail("Where", where(rule, project)),
            Detail("Since", since(rule, project, you, today)))


def standing(one: Pass, you: str | None, today: datetime.date) -> str:
    """For how much of its file a pass is, until when, and by whom."""
    return " ".join([
        *(["One line of it."] if one.fingerprint is not None else []),
        "Until somebody takes the pass out.",
        ruled(one.ruled, you, today) if one.ruled is not None
        else "Written into the rules by hand."])


# -- how a rule can hold ---------------------------------------------------------------

#: Each way as it can be picked, and what stands under it.
_WAYS: Mapping[RuleLevel, tuple[str, str | None]] = {
    "blocker": ("It stops the work", None),
    "warn": ("It only warns", "It still looks and reports, but stops nothing."),
    "off": ("Switched off, but kept", "Nobody looks, and you can switch it on again.")}
_WARNS_NOT = "It says itself which finds stop the work, so it cannot only warn."


def holds(rule: HouseRule) -> tuple[RuleHold, ...]:
    """The ways a rule can hold, the strictest first, with why one is not open."""
    def why_not(way: RuleLevel) -> str | None:
        if way == rule.level or way not in rule.refused:
            return None
        if rule.came in LISTS:
            return _of_a_list(ROWS["hold"], rule.came)
        return _WARNS_NOT if way == "warn" else _with_the_mac(rule.refused[way])
    return tuple(RuleHold(way, says, more, way == rule.level, why_not(way))
                 for way, (says, more) in _WAYS.items())


#: How a new rule can hold: on from its first day, or a warning.
NEW_HOLDS = (RuleHold("blocker", _WAYS["blocker"][0], None, False, None),
             RuleHold("warn", _WAYS["warn"][0], "A good start for a new rule on old code.", False,
                      None))


# -- what may be done to it --------------------------------------------------------------

#: What goes on as before: a checkpoint whatever a rule asks and however it holds, a program
#: whatever it asks. How it holds does decide whether what a program finds stops the work.
IN_SETTINGS = "What the checkpoint does is changed in Settings, under “Checkpoints”."
CHECKPOINT_STAYS = ("Its checkpoint goes on all the same. What that does is changed in Settings, "
                    "under “Checkpoints”.")
PROGRAM_STAYS = "The program that checks it does not read these words: what it looks for stays the same."
#: Of new words, or places, for a rule that is switched off.
HOLDS_NOBODY = "It is switched off, so nobody is held to it until you switch it on."

WORDS_ABOUT = ("Every agent is held to the new words from the next task on. What was found by the "
               "old words is inspected again.")
#: The same where an agent does not judge by them.
WORDS_ABOUT_READ = "Every agent reads the new words from the next task on."
WORDS_ABOUT_OFF = "It is switched off, so nobody is held to the new words until you switch it on."
_LANDS = "What lands in the meantime is never asked about."
_LANDS_LOOSER = "What lands while it is looser is never asked about."
_DOES: Mapping[RuleLevel, str] = {
    "blocker": "stop the work again", "warn": "only warn", "off": "switch it off and keep it"}

SWITCHED_OFF = "It is switched off, so it asks nothing anywhere. Switch it on again first."
_LOOK = "Look at it on the Mac."


def goes_on(rule: HouseRule) -> str | None:
    """What a change of the rule itself leaves as it is, or ``None``: a checkpoint has its
    own setting."""
    return CHECKPOINT_STAYS if rule.checked_by == "checkpoint" else None


def goes_on_unread(rule: HouseRule) -> str | None:
    """The same of new words alone, which no program reads."""
    return PROGRAM_STAYS if rule.checked_by == "program" else goes_on(rule)


def together(*said: str | None) -> str:
    """Several sentences as one paragraph, without those that are not said."""
    return " ".join(filter(None, said))


def hold_says(level: RuleLevel, refused: Collection[str]) -> str:
    """What stands under the row that changes how it holds: each way that is open."""
    said = ", or ".join(_DOES[way] for way in LEVELS if way != level and way not in refused)
    return f"{said[:1].upper()}{said[1:]}." if said else HOLDS[level]


def _words_about(rule: HouseRule) -> str:
    if rule.level == "off":
        about = WORDS_ABOUT_OFF
    else:
        about = WORDS_ABOUT if rule.checked_by == "agent" else WORDS_ABOUT_READ
    return together(about, goes_on_unread(rule))


def _no_way(rule: HouseRule) -> str | None:
    """Why it cannot hold in any other way, or ``None`` where it can in one."""
    whys = [rule.refused.get(way) for way in LEVELS if way != rule.level]
    return None if None in whys else whys[0]


def _with_the_mac(why: str) -> str:
    return why if "at the Mac" in why or "on the Mac" in why else f"{why} {_LOOK}"


def _as_it_is(rule: HouseRule, why: str | None) -> str | None:
    return None if why is None else _with_the_mac(why)


def _no_pass(rule: HouseRule, why: str | None) -> str | None:
    if rule.level == "off":
        return SWITCHED_OFF
    if why is None or rule.checked_by != "checkpoint":
        return _as_it_is(rule, why)
    return f"{why} {IN_SETTINGS}"


@dataclass(frozen=True)
class _Row:
    """What is said of one thing that may be done to a rule, as :data:`ROWS` has it."""

    title: Callable[[HouseRule], str]
    #: What stands under its title; whether one line of a file can break the rule.
    says: Callable[[HouseRule, bool], str]
    #: What it means for how the rule holds now, on its sheet.
    about: Callable[[HouseRule], str]
    #: Why the commands would refuse it, or ``None``.
    refused: Callable[[HouseRule], str | None]
    #: Why it is not open, of a rule that follows from a list, and of one in the older form,
    #: whose first sentence says why. Each names what of a rule the list decides, so the four
    #: rows of one rule do not say the same.
    of_a_list: str
    at_the_mac: str
    #: The same of any other, out of why the commands would refuse it.
    closed: Callable[[HouseRule, str | None], str | None] = _as_it_is


#: The row that changes how it holds, named after what it can do from here.
_HOLD_TITLES: Mapping[RuleLevel, str] = {
    "blocker": "Make it looser", "warn": "Make it stricter or looser", "off": "Switch it on again"}
#: The rows under "Change it", in their order.
ROWS: Mapping[RuleDeed, _Row] = {
    "pass": _Row(
        lambda rule: "Give a pass",
        lambda rule, has_lines: "One file, or one line." if has_lines else "One file.",
        lambda rule: ("The rule stops asking there, from now on, until somebody takes the pass "
                      "out."),
        lambda rule: rule.refused.get("pass"),
        "The project’s {list} takes no pass for one of its rules. It is changed at the Mac.",
        "A pass is given at the Mac.", _no_pass),
    "hold": _Row(
        lambda rule: _HOLD_TITLES[rule.level],
        lambda rule, has_lines: hold_says(rule.level, rule.refused),
        lambda rule: together(
            _LANDS if rule.level == "blocker" else _LANDS_LOOSER, goes_on(rule)),
        _no_way, "It holds as the whole {list} does. The list is changed at the Mac.",
        "It is held otherwise at the Mac."),
    "words": _Row(
        lambda rule: "Change its words",
        lambda rule, has_lines: "What it asks, or where it holds.", _words_about,
        lambda rule: rule.refused.get("words"),
        "Its words are made from the {list}, so they change with it, at the Mac.",
        "It gets other words at the Mac."),
    "remove": _Row(
        lambda rule: "Remove it", lambda rule, has_lines: "For good, in this project.",
        lambda rule: together(
            "It goes to the list of removed rules, with your name, the date and your reason. It "
            "comes back only as a new rule.", goes_on(rule)),
        lambda rule: rule.refused.get("remove"),
        "It goes only with what the {list} says of it, and that is changed at the Mac.",
        "It is removed at the Mac.")}


def closed(act: RuleDeed, rule: HouseRule, keeps_rulings: bool) -> str | None:
    """Why this cannot be done to a rule and what to do about it, or ``None``."""
    row = ROWS[act]
    if not keeps_rulings:
        return row.at_the_mac
    why = row.refused(rule)
    if why is not None and rule.came in LISTS:
        return _of_a_list(row, rule.came)
    return row.closed(rule, why)


def _of_a_list(row: _Row, came: str) -> str:
    return row.of_a_list.format(list=LISTS[came])


# -- the lines of a file -------------------------------------------------------------------

#: The most that are shown to pick from.
MOST = 50
NO_LINES = ("An agent judges this rule by the whole change, so it has no line to pick. Give the "
            "whole file a pass.")
NOTHING_BREAKS = ("Nothing in this file breaks the rule now, so there is no line to pick. Name "
                  "another file, or give the whole file a pass.")
NOT_TOLD = "Which lines of this file break the rule cannot be told. Give the whole file a pass."
LINE_MOVED = ("This line does not break the rule any more. Pick another one, or give the whole "
              "file a pass.")


def first_of(count: int) -> str | None:
    """That there are more than are shown."""
    if count <= MOST:
        return None
    return f"These are the first {MOST} of {count}. For the others, give the file a pass."


# -- a change ------------------------------------------------------------------------------

ALLOWS_MORE = "It allows more, so it needs your passkey."
EVERY_CHANGE = "Every change of a house rule needs your passkey."

HAS_PASS = "This file has a pass already."
LINE_HAS_PASS = "This line has a pass already."
NO_FILE = ("There is no such file in {project}. Type it as it stands in the project, with its "
           "folders.")
NOT_LOOKED_AT = "The rule does not look at this file, so it needs no pass."
UNFIT_PLACES = ("One of these places cannot be read. Put a comma between two of them, as in: "
                "src/**, docs/**.")
UNFIT_WORDS = "These words cannot be taken as they are. Type them in another way."
UNFIT = "The Mac cannot make this change. Look at the rule there."
#: The same of a pass, where what stands or does not fit is the file.
OF_A_PASS: Mapping[NoDraft, str] = {"stands": HAS_PASS, "unfit": NO_FILE}
#: Why the command could not write it, as ``Drafted.refused`` has it, but for what was typed.
_NOT_DRAFTED: Mapping[NoDraft, str] = {
    "stands": STANDS_ALREADY,
    "private": ("There is something private in these words, such as an address or a key. Take it "
                "out: the rules are shared with the project."),
    "unwritable": "The Mac cannot write this into the rules by itself. Do it there, by hand.",
    "unsaved": ("The house rules of {project} have changes nobody has kept yet. Keep them at the "
                "Mac, then try again."),
    "under-way": "Something else is being written in {project} right now. Try again in a minute.",
    "unanswered": "The history of {project} cannot be read right now. Look at it on the Mac.",
    "held": ("A task is writing in the documents of {project}, where its house rules are. Try "
             "again once it is done."),
    "pages": ("A page that is made from these rules was changed by hand. Put it right at the Mac "
              "first."),
    "unmade": ("The pages made from these rules cannot be made with this change. Change something "
               "in it, or do it at the Mac."),
}
#: What is still to be filled in, by the field.
MISSING = {
    "path": "Type which file it is for.", "level": "Pick how it should hold.",
    "title": "Give it a name.", "asks": "Say what it asks.",
    "places": "Say where it holds.", "reason": "Say why. It is kept with the change."}

NO_SUCH_RULE = "There is no such rule."
GONE_FOR_GOOD = "It is gone, for good."


def not_drafted(why: NoDraft, asked: RulePlanning, project: str,
                own: Mapping[NoDraft, str]) -> str:
    """Why the change that was ``asked`` for cannot be written, and what to do about it.
    ``own`` are the words this kind of change has for it, where it has some."""
    if why in own:
        said = own[why]
    elif why == "unfit":
        # What was typed is at fault, the places where there are any: they alone have a form.
        said = UNFIT_PLACES if asked.places is not None else (
            UNFIT_WORDS if asked.asks is not None else UNFIT)
    else:
        said = _NOT_DRAFTED[why]
    return said.format(project=project)


def it_holds_in(places: Iterable[str]) -> str:
    return f"It holds in: {', '.join(places)}"


def stands_under(topic: str) -> str:
    """Of a new rule: one that a program checks is added at the Mac."""
    return f"It stands under “{topic}”, and an agent judges each change by it."


def not_there(places: Iterable[str]) -> str:
    """What was taken out of where a rule holds."""
    return f"Not there any more: {', '.join(places)}"


def asks_here(path: str) -> str:
    return f"It asks here: {path}"


def asks_nothing(path: str, line: str | None, at: Sequence[int]) -> str:
    """Of a pass, for a file or for a ``line`` that stands ``at`` these now. Its mark is of
    the text, so another line with that has the pass too."""
    if line is None:
        return f"It asks nothing here any more: {path}"
    return (f"It asks nothing about {_lines(at)} any more: {line}, in {path}\n"
            "The same line anywhere else in this file has the pass too.")


def may_break(path: str, line: str | None, at: Sequence[int]) -> str:
    if line is None:
        return f"It may break the rule from now on: {path}"
    return f"{_lines(at).capitalize()} may break the rule from now on: {line}, in {path}"


def _lines(at: Sequence[int]) -> str:
    """ "line 3", "lines 1, 4 and 9", as the choice names them."""
    *others, last = map(str, at)
    return f"lines {', '.join(others)} and {last}" if others else f"line {last}"


#: What is said once it is written.
HOLDS_NOW: Mapping[RuleLevel, str] = {
    "blocker": "It stops the work from now on.", "warn": "It only warns from now on.",
    "off": "It is switched off from now on."}
_WORDS_NOW = "The rule has your words now."
REMOVED = "The rule is removed."
ADDED = "The rule is added."


def words_now(rule: HouseRule, asks: str | None, places: Iterable[str]) -> str:
    """Of new words, or of new places alone, and what they change nothing of."""
    off = rule.level == "off"
    if asks is not None:
        said, stays_ = _WORDS_NOW, goes_on_unread(rule)
    else:
        named = ", ".join(places)
        said = (f"The rule has these places now: {named}." if off
                else f"The rule holds here from now on: {named}")
        stays_ = goes_on(rule)
    more = together(HOLDS_NOBODY if off else None, stays_)
    if not more:
        return said
    return f"{said if said.endswith('.') else f'{said}.'} {more}"


def within(project: str) -> str:
    return f"In {project}"


def from_the_next(project: str) -> str:
    return f"{within(project)}, from the next task on."


def not_yet(project: str) -> str:
    """The same of what holds nobody yet."""
    return f"{within(project)}."


# -- what can go wrong ------------------------------------------------------------------------


def careful(project: str, under_way: int | None, first: str | None = None) -> str | None:
    """What can go wrong with a change of a rule, or ``None`` (ADR-045 ruling 44).

    ``under_way`` is how many tasks are under way in the project, ``None`` where nobody can
    tell. ``first`` is what can go wrong whatever is under way.
    """
    if under_way is None:
        task = (f"It cannot be told whether a task is under way in {project}. One that is may "
                "have to repeat its checks, which can cost it an hour or more.")
    elif under_way == 1:
        task = (f"A task is under way in {project}. It may have to repeat its checks, which can "
                "cost it an hour or more.")
    elif under_way > 1:
        task = (f"{under_way} tasks are under way in {project}. They may have to repeat their "
                "checks, which can cost each an hour or more.")
    else:
        task = None
    return " ".join(filter(None, (first, task))) or None
