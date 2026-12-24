"""ADR-045 increment 17: the last accepted values of the Mac's own file."""

from __future__ import annotations

import json

import pytest
from app_words import in_the_source_of, old_words

from invariant.core import accepted, settings_words
from invariant.core.accepted import (
    CONFIRMED,
    FIRST,
    SIGNED,
    Accepted,
    Ledger,
    begun,
    parsed,
    unaccepted,
    written,
)
from invariant.core.errors import ManifestError
from invariant.core.settings import Facts

CAP, WEEK, LINE = "chain.machine_cap", "chain.weekly_usage_max", "signing.minimum_model"
FACTS = Facts(models=("haiku", "sonnet", "opus", "fable"),
              unset={WEEK: 95, LINE: "fable"})


def yes(key, value, how=CONFIRMED, **more):
    more.setdefault("by", None if how == FIRST else "Ann")
    more.setdefault("record", "3f" if how == SIGNED else None)
    return Accepted(key=key, value=value, how=how, when="2026-01-02", **more)


def ledger(*accepted):
    return Ledger({one.key: one for one in accepted})


class TestTheFile:
    def test_it_comes_back_as_it_was(self):
        kept = ledger(yes(CAP, 3), yes(WEEK, None, SIGNED), yes(LINE, "opus", FIRST),
                      yes("vars", {"b": 1, "a": [True]}))
        assert parsed(written(kept)) == kept
        assert written(parsed(written(kept))) == written(kept)

    def test_no_file_is_not_an_empty_one(self):
        """Nothing kept yet: watching begins, and what stands is taken as first."""
        assert parsed(None) is None and parsed(written(Ledger())) == Ledger()

    @pytest.mark.parametrize("text, said", [
        ("", "cannot be read"), ("{", "cannot be read"), ("[]", "cannot be read"),
        ('{"version": 2, "accepted": {}}', "version 2"),
        ('{"version": 1}', "cannot be read"),
        ('{"version": 1, "accepted": {"a": 1}}', "cannot be read"),
        ('{"version": 1, "accepted": {"a": {"value": 1}}}', "cannot be read"),
        (json.dumps({"version": 1, "accepted": {"a": {
            "value": 1, "how": "guessed", "by": None, "when": "x", "record": None}}}),
         "cannot be read"),
    ])
    def test_a_file_that_is_not_whole_accepts_nothing(self, text, said):
        with pytest.raises(ManifestError, match=said):
            parsed(text)

    @pytest.mark.parametrize("how, more", [
        ("guessed", {}), (SIGNED, {"record": None}), (CONFIRMED, {"by": None}), (SIGNED, {"by": ""}),
    ])
    def test_an_acceptance_says_whose_it_is(self, how, more):
        with pytest.raises(ManifestError):
            yes(CAP, 3, how, **more)

    def test_it_is_readable(self):
        assert json.loads(written(ledger(yes(CAP, 3))))["accepted"][CAP] == {
            "value": 3, "how": "confirmed", "by": "Ann", "when": "2026-01-02", "record": None}


class TestBeginning:
    def test_what_stands_is_taken_as_first(self):
        kept = begun({CAP: 3, "chain.weekly_usage_max": 100}, "2026-01-02")
        assert kept.accepted[CAP] == yes(CAP, 3, FIRST)
        assert unaccepted(kept, {CAP: 3, WEEK: 100}, facts=FACTS) == []

    def test_only_what_has_a_lock_is_watched(self):
        assert list(begun({CAP: 3, "signing.wait_minutes": 5, "version": 1}, "x").accepted) == [CAP]


class TestKeeping:
    def test_a_later_yes_takes_the_place_of_the_one_before(self):
        kept = ledger(yes(CAP, 3)).with_(yes(CAP, 5, SIGNED), yes(WEEK, 90))
        assert kept.accepted[CAP].value == 5 and set(kept.accepted) == {CAP, WEEK}


class TestWhatNobodyAccepted:
    def test_a_looser_value_says_so(self):
        (one,) = unaccepted(ledger(yes(WEEK, 80)), {WEEK: 95}, facts=FACTS)
        assert (one.key, one.was, one.now) == (WEEK, 80, 95)
        assert one.says == ("Week’s budget went from 80 % to 95 %, and nobody confirmed it.")
        assert one.accepted == yes(WEEK, 80) and one.warning is None

    def test_a_tighter_one_and_the_same_are_fine(self):
        kept = ledger(yes(WEEK, 80), yes(CAP, 3))
        assert unaccepted(kept, {WEEK: 70, CAP: 3}, facts=FACTS) == []

    def test_a_value_taken_out_leaves_what_holds_without_it(self):
        kept = ledger(yes(WEEK, 80), yes(CAP, 3), yes(LINE, "opus"))
        found = unaccepted(kept, {}, facts=FACTS)
        assert [one.key for one in found] == [WEEK, CAP, LINE]
        assert found[1].warning == "Any number of tasks can be under way at once with nobody there."
        assert "to No limit" in found[1].says

    def test_a_key_that_was_never_accepted_is_held_to_what_holds_without_it(self):
        assert unaccepted(Ledger(), {WEEK: 95}, facts=FACTS) == []
        (one,) = unaccepted(Ledger(), {WEEK: 99}, facts=FACTS)
        assert (one.was, one.accepted) == (None, None)
        assert unaccepted(Ledger(), {CAP: 3}, facts=FACTS) == []

    def test_the_defaults_for_every_project(self):
        """Compared as what an empty project resolves with and without them."""
        without = {"session.push": False, "enforcement.rules.test.all_pass": "block"}
        now = {"session.push": True, "enforcement.rules.test.all_pass": "block"}
        (one,) = unaccepted(Ledger(), now, without, facts=FACTS)
        assert (one.key, one.was, one.now) == ("session.push", False, True)
        assert unaccepted(Ledger().with_(yes("session.push", True)), now, without, FACTS) == []
        # Taken out again: what an empty project has without it.
        kept = ledger(yes("oracle.chain.failover", 0))
        (back,) = unaccepted(kept, {}, {"oracle.chain.failover": 1}, FACTS)
        assert back.now == 1

    def test_a_key_that_always_asks(self):
        signers = [{"name": "Ann", "added": "2026-01-02"}]
        kept = ledger(yes("signing.signers", signers))
        assert unaccepted(kept, {"signing.signers": list(signers)}, facts=FACTS) == []
        (one,) = unaccepted(kept, {"signing.signers": [{**signers[0], "name": "Ben"}]}, facts=FACTS)
        # Both read "1 entry", so the sentence does not say from what to what.
        assert one.says == "Passkeys that can sign was changed, and nobody confirmed it."

    def test_a_key_nobody_describes_any_more_is_passed_over(self):
        """It is one an older version had: nothing reads it, so nothing got looser."""
        assert unaccepted(ledger(yes("chain.gone", 3)), {"chain.gone": 5}, facts=FACTS) == []


def test_no_old_word_in_what_is_said():
    """ADR-045 ruling 37: the app's own words, here and in how a value reads."""
    for module in (accepted, settings_words):
        assert old_words(in_the_source_of(module)) == []
