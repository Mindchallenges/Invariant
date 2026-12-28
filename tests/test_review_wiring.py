"""What the inspections are lent of the reads of the landings (``cli/review_wiring``, ADR-045
I26B), over the real reader and records written as a landing writes them. The tests of the
inspections stand on the same, so no stand-in can part from it."""

from __future__ import annotations

import pytest
from test_adr_040_reviews import (
    _VERDICTS,
    NOW,
    _document,
    _pipeline,
    _reader,
    _session,
    _write,
)

from invariant.cli import main as cli
from invariant.cli import review_wiring
from invariant.core.errors import StateError
from invariant.core.verdicts import OVERTURN_NOTE_MAX
from invariant.oracle import reviewactions
from invariant.oracle.reviews import OnceALook


@pytest.fixture
def lent(tmp_path):
    _write(tmp_path, "s1", _session("s1"), _pipeline(
        _VERDICTS, landed={"commit": "a" * 40, "at": NOW - 3600}))
    document = _document(("K", "Billing", "/r"))
    return review_wiring.lent(_reader({"/r": (tmp_path, 14)}), lambda: document)


def test_the_landings_of_the_last_days_as_the_reviews_read_them(lent):
    (one,) = lent["landings"]()["landings"]
    assert (one["id"], one["counts"]["fail"], one["project_key"]) == ("K|s1", 1, "K")
    assert lent["landings"]()["days"] == 14


def test_one_landings_findings_each_with_the_key_it_goes_back_by(lent):
    found = lent["findings"]("K|s1")
    assert [(one["rule"], key) for one, key in found] == [
        ("solid.open-closed", "K|review:overturn:s1:solid.open-closed"),
        ("docs.design-before-code", None),
        ("solid.liskov-substitution", "K|review:overturn:s1:solid.liskov-substitution")]
    assert [key for _, key in found] == reviewactions.offers("K", "s1", [one for one, _ in found])


@pytest.mark.parametrize("landing", ["K|gone", "L|s1", "", "K|../s1"])
def test_one_that_is_not_there_has_none(lent, landing):
    assert lent["findings"](landing) is None


def test_a_note_may_have_as_many_letters_as_the_command_takes(lent):
    assert lent["most"] == OVERTURN_NOTE_MAX


def test_a_read_that_fails_is_the_inspections_to_say(tmp_path):
    class Torn:
        def read(self, document):
            raise StateError("torn")

    with pytest.raises(StateError):
        review_wiring.lent(Torn(), dict)["landings"]()


def test_the_landings_of_one_document_are_read_once():
    """Three ask for them in one read of the machine (DEC_ADR_050_I1). One that failed is asked again."""
    asked, fails = [], [StateError("torn")]

    class Reader:
        def read(self, document):
            asked.append(document)
            if fails:
                raise fails.pop()
            return {"landings": len(asked)}

        def verdicts(self, document, landing):
            return [landing]

    once, first, later = OnceALook(Reader()), {"now": 1}, {"now": 1}
    with pytest.raises(StateError):
        once.read(first)
    assert once.read(first) is once.read(first) and len(asked) == 2
    assert once.read(later) == {"landings": 3} and once.verdicts(later, "x") == ["x"]
    assert once.read(first) == {"landings": 4}          # it keeps the last alone


def test_the_command_line_hands_over_what_the_entry_asks_for():
    from invariant.oracle import inspections

    given = review_wiring.lent(None, dict)
    assert inspections.Lent(**given).most == OVERTURN_NOTE_MAX
    assert cli._ORACLE_FEATURES["oracle-reviews"].opened == ()
