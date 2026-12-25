"""ADR-045 increments 9 to 11, the engine's side of the page: a question's nine
routes, its card, its action on a stop, and what is heard of a recording.

Every request goes through the web agent as a phone's would, with a token, an
origin and a declared body, over the real steps of ``domains/questions``
(DEC_ADR_045_I9, I10, I11). The model that writes speech down is the test's.
"""

from __future__ import annotations

import array
import json
from dataclasses import replace
from datetime import datetime, timezone

import pytest
from test_oracle_api_v1 import HOST, opened, post, request
from test_questiondraft import BILLING, CHOICE, parts, png
from test_questions_steps import World
from test_speech import tone, wav

from invariant.core import questions as q
from invariant.core.errors import StateError
from invariant.core.questionstore import Shelf
from invariant.core.spoken import NotHeard, Written
from invariant.domains.questions import PairedDevice, TypedInWindow
from invariant.oracle import slots
from invariant.oracle.contract import questions as contract
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import document
from invariant.oracle.devices import DeviceStore
from invariant.oracle.questions import FEATURE, QuestionPage, contribution
from invariant.oracle.reads import OPEN, Project, Reads, Session, Start, Task, Usage
from invariant.oracle.speech import Listener
from invariant.oracle.web import WebApp

#: A Wednesday, ten in the morning.
TEN = datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc).timestamp()
QUESTIONS = "/api/v1/questions"


def reads(at=TEN, starts=1, tasks=(), sessions=()) -> Reads:
    return Reads(at, (
        Project("/work/website", "Website", 0),
        Project("/work/billing", "Billing", 1, tasks=tuple(tasks), sessions=tuple(sessions),
                starts=tuple(Start(f"C{n}", f"Q{n}", f"s-{n}", False, None, at)
                             for n in range(1, starts + 1)))), Usage(None, 1.0))


class Model:
    """A speech model that hears what the test says."""

    def __init__(self) -> None:
        self.says, self.why, self.heard = Written("Yes.", "en"), None, []

    def ready(self):
        return self.why

    def write_down(self, sound, languages):
        self.heard.append(languages)
        if isinstance(self.says, Exception):
            raise self.says
        return self.says


class Phone:
    """A paired phone, and the Mac behind it."""

    def __init__(self, tmp_path) -> None:
        self.mac = World()
        self.mac.now = TEN
        self.store = DeviceStore(tmp_path / "home", clock=lambda: self.mac.now)
        self.token = self._pair("A phone")
        witness = PairedDevice(lambda one: any(d.id == one for d in self.store.devices()))
        self.mac.steps.witnesses = {"oracle": witness, "voice": witness,
                                    "window": TypedInWindow(self.mac.window)}
        self.model, self.work, self.now_reads = Model(), [], reads()
        self.held = False
        self.page = QuestionPage(
            self.mac.steps, file=lambda one, sha: self.mac.shelf.files[one].get(sha),
            reads=lambda: self.now_reads, listener=Listener(self.model), start=self._start,
            zone=timezone.utc)
        self.app = WebApp(self.store, dict, [HOST], clock=lambda: self.mac.now,
                          nonce=lambda: "N", groups=(contribution(self.page).routes,))

    def _pair(self, name) -> str:
        return self.store.redeem(self.store.issue(name, ttl=300).code)[1]

    def _start(self, work) -> None:
        self.work.append(work) if self.held else work()

    def get(self, path="", status=200, token=None):
        return self._read(request(QUESTIONS + path, token or self.token), status)

    def post(self, path, body, status=200, token=None, kind="application/json"):
        return self._read(post(QUESTIONS + path, token or self.token, body, kind=kind), status)

    def _read(self, sent, status):
        answer = self.app.handle(sent)
        assert answer.status == status, answer.body
        found = opened(self.app, answer)
        return found["data" if status == 200 else "error"]

    def answer(self, one, turn=None, status=200, token=None, **more):
        body = {"choices": [], "words": "", "files": [], "spoken": None,
                "turn": turn or self.turn(one, token), **more}
        return self.post(f"/{one.id}/answer", body, status, token)

    def turn(self, one, token=None) -> str:
        return self.get(f"/{one.id}", token=token)["turn"]

    def kept(self, one) -> q.Question:
        return self.mac.shelf.get(one.id)


@pytest.fixture
def phone(tmp_path):
    return Phone(tmp_path)


@pytest.fixture
def asked(phone):
    (one,) = phone.mac.file()
    return one


# -- a question, as it is read ---------------------------------------------------------------


def test_a_question_is_read_whole_and_as_it_is_declared(phone, asked):
    found = phone.get(f"/{asked.id}")
    check(found, {"$ref": "#/$defs/Question", "$defs": document(contract.FEATURE)["$defs"]})
    assert (found["name"], found["tint"], found["asked"]) == ("Billing", 1, TEN)
    assert found["asks"] == "Nothing else starts in Billing until you answer."
    small, large = found["choices"]
    assert small["picture"] == asked.attached[0].file and small["signs"] is None
    assert small["why"] == "You look for what comes, not for what is done."
    assert large["why"] is None
    assert large["signs"] == "It will ask for your sign-off afterwards."
    assert [(a["kind"], a["page"], a["section"]) for a in found["attached"]] == [
        ("picture", None, None), ("text", None, None), ("page", "architecture/panel", "Tokens")]
    assert (found["state"], found["answer"], found["taken_back"], found["put_off"]) == (
        "open", None, None, None)
    assert found["speaking"] == {"can": True, "why_not": None, "language": "en"}
    assert {"name": "Question", "value": asked.id} in found["technical"]


def test_the_other_tasks_are_said_to_go_on_where_they_do(phone, asked):
    phone.now_reads = reads(starts=2)
    assert phone.get(f"/{asked.id}")["asks"] == "Only this task stands still until you answer. The other tasks go on."


def test_an_open_question_shows_what_is_proposed(phone):
    (one,) = phone.mac.file(parts(
        choices=None, attached=None, open={"helps": "A name.", "example": "Line map"},
        recommends={"answer": "Timeline", "why": "It is short."}))
    found = phone.get(f"/{one.id}")
    assert found["choices"] == []
    assert found["open"] == {"helps": "A name.", "example": "Line map", "answer": "Timeline",
                             "why": "It is short."}


def test_what_is_missing_is_said_in_words_not_in_the_names_of_parts(phone):
    phone.mac.settings = q.QuestionSettings(incomplete="mark")
    (one,) = phone.mac.file(parts(about=None, recommends=None, choices=[
        CHOICE, {"title": "Smaller"}]))
    lacks = phone.get(f"/{one.id}")["lacks"]
    assert len(lacks) == 3 and all(said.endswith(".") for said in lacks)
    assert not any(word in " ".join(lacks) for word in ("leads_to", "why_now", "why now"))


def test_a_file_comes_as_what_it_is_and_only_from_its_question(phone, asked):
    picture, text = asked.attached[0].file, asked.attached[1].file
    answer = phone.app.handle(request(f"{QUESTIONS}/{asked.id}/files/{picture}", phone.token))
    assert (answer.status, answer.body, answer.header("Content-Type")) == (
        200, png(), "image/png")
    answer = phone.app.handle(request(f"{QUESTIONS}/{asked.id}/files/{text}", phone.token))
    assert answer.header("Content-Type") == "text/plain; charset=utf-8"
    phone.get(f"/{asked.id}/files/{'0' * 64}", 404)


@pytest.mark.parametrize("path", ["/ffffffffffff", "/x", "/ffffffffffff/files/x",
                                  "/ffffffffffff/speech/x"])
def test_a_question_that_is_not_there(phone, path):
    assert "not here" in phone.get(path, 404)


# -- who may ----------------------------------------------------------------------------------


ROUTES = [("GET", "/{id}"), ("GET", "/{id}/files/{file}"), ("POST", "/{id}/answer"),
          ("POST", "/{id}/ask-back"), ("POST", "/{id}/later"), ("POST", "/{id}/files"),
          ("POST", "/{id}/speech"), ("GET", "/{id}/speech/{file}")]


def test_all_eight_are_there():
    assert [(r.method, r.path) for r in contract.FEATURE.routes] == [
        (method, "/questions" + path.format(id="<id>", file="<heard>" if "speech" in path
                                            else "<file>")) for method, path in ROUTES]


@pytest.mark.parametrize(("method", "path"), ROUTES)
def test_nothing_works_without_the_token(phone, asked, method, path):
    where = QUESTIONS + path.format(id=asked.id, file=asked.attached[0].file)
    for token in (None, "stranger"):
        sent = (request(where, token) if method == "GET" else post(where, token, b"{}"))
        answer = phone.app.handle(sent)
        assert answer.status in (401, 403)
        assert b"finished tasks" not in answer.body
    assert phone.kept(asked) == asked


@pytest.mark.parametrize("path", [p for m, p in ROUTES if m == "POST"])
@pytest.mark.parametrize("origin", [None, "https://example.org", "null"])
def test_nor_from_another_page(phone, asked, path, origin):
    body = {"choices": [1], "words": "", "files": [], "spoken": None, "turn": phone.turn(asked)}
    sent = post(QUESTIONS + path.format(id=asked.id), phone.token, body, origin=origin)
    assert phone.app.handle(sent).status == 403
    assert phone.kept(asked) == asked


def test_a_device_that_is_revoked_answers_nothing(phone, asked):
    turn = phone.turn(asked)
    phone.store.revoke(phone.store.devices()[0].id)
    sent = post(f"{QUESTIONS}/{asked.id}/answer", phone.token, {
        "choices": [1], "words": "", "files": [], "spoken": None, "turn": turn})
    assert phone.app.handle(sent).status in (401, 403)
    assert phone.kept(asked) == asked


# -- answering -------------------------------------------------------------------------------


def test_an_answer_is_kept_before_it_is_said_to_be(phone, asked):
    found = phone.answer(asked, choices=[2], words=" But in grey. ")
    kept = phone.kept(asked)
    assert kept.answer.choices == (2,) and kept.answer.words == "But in grey."
    assert kept.answer.device == phone.store.devices()[0].id
    assert found["state"] == "answered"
    assert found["answer"] == {
        "choices": [2], "words": "But in grey.", "files": [], "where": "Answered in Oracle",
        "at": TEN, "until": TEN + 60, "got": "Kept. The agent reads it when it is back."}
    phone.mac.steps.read(phone.mac.steps.wait([asked.id], seconds=0))
    phone.mac.now += 61
    found = phone.get(f"/{asked.id}")["answer"]
    assert (found["got"], found["until"]) == ("The agent has it and goes on.", None)


def test_the_first_counts_and_the_phone_is_told_where_it_was_given(phone, asked):
    turn = phone.turn(asked)
    phone.mac.window.typed["window-1", "the small ones"] = TEN + 1
    phone.mac.now += 2
    phone.mac.steps.answer(asked.id, choices=(1,), words="the small ones", channel="window")
    said = phone.answer(asked, turn, 409, choices=[2])
    assert said == "It was answered at the Mac first. Your words were not sent."
    found = phone.get(f"/{asked.id}")
    assert found["answer"]["where"] == "Answered at the Mac"
    assert found["answer"]["words"] == "the small ones" and found["answer"]["choices"] == [1]
    assert len(phone.kept(asked).answers) == 1


def test_an_answer_typed_at_the_mac_while_the_phones_is_on_its_way_still_counts(
        phone, asked, monkeypatch):
    answer = phone.mac.steps.answer
    phone.mac.window.typed["window-1", "the small ones"] = TEN + 1

    def crossed(*args, **more):
        monkeypatch.undo()
        answer(asked.id, choices=(1,), words="the small ones", channel="window")
        return answer(*args, **more)

    turn = phone.turn(asked)
    monkeypatch.setattr(phone.mac.steps, "answer", crossed)
    assert "at the Mac first" in phone.answer(asked, turn, 409, choices=[2])
    assert [a.channel for a in phone.kept(asked).answers] == ["window"]


def test_a_turn_is_good_once(phone, asked):
    turn = phone.turn(asked)
    phone.answer(asked, turn, choices=[1])
    assert "Your words were not sent" in phone.answer(asked, turn, 409, choices=[1])
    assert len(phone.kept(asked).answers) == 1
    phone.answer(asked, choices=[2])
    assert [a.choices for a in phone.kept(asked).answers] == [(1,), (2,)]


@pytest.mark.parametrize("path, body", [
    ("ask-back", {"words": "Why?"}), ("later", {"when": "hour"})])
def test_so_it_is_for_asking_back_and_putting_off(phone, asked, path, body):
    turn = phone.turn(asked)
    phone.post(f"/{asked.id}/{path}", {**body, "turn": turn})
    before = phone.kept(asked)
    assert "Nothing was sent" in phone.post(f"/{asked.id}/{path}", {**body, "turn": turn}, 409)
    assert phone.kept(asked) == before


def test_a_turn_is_one_devices_and_one_questions(phone, asked):
    (other,) = phone.mac.file()
    second = phone._pair("Another phone")
    for turn in (phone.turn(other), phone.turn(asked, second), "", "x" * 64):
        phone.answer(asked, turn or "none", 409, choices=[1])
    assert phone.kept(asked).answers == ()
    phone.answer(asked, token=second, choices=[1])


def test_the_agents_reply_leaves_the_turn_as_it_was(phone, asked):
    phone.post(f"/{asked.id}/ask-back", {"words": "Why?", "turn": phone.turn(asked)})
    turn = phone.turn(asked)
    phone.mac.steps.read(phone.mac.steps.wait([asked.id], seconds=0))
    phone.mac.steps.reply(asked.id, {"words": "More fit."}, None, session="s-1")
    assert phone.turn(asked) == turn
    phone.answer(asked, turn, choices=[1])


def test_it_can_be_changed_for_a_minute_and_not_after(phone, asked):
    phone.answer(asked, choices=[1])
    phone.mac.now += 61
    said = phone.answer(asked, status=409, choices=[2])
    assert "minute" in said and "session" not in said


@pytest.mark.parametrize(("sent", "says"), [
    ({}, "Nothing was answered"), ({"choices": [7]}, "no choice 7"),
    ({"choices": [1, 2]}, "One choice"), ({"files": ["0" * 64]}, "was not kept")])
def test_an_answer_that_does_not_fit_is_refused_in_a_sentence(phone, asked, sent, says):
    assert says in phone.answer(asked, status=400, **sent)
    assert phone.kept(asked) == asked


def test_what_cannot_be_read_says_nothing_of_sending(phone, asked, monkeypatch):
    def broken(_id):
        raise StateError("gone")

    monkeypatch.setattr(phone.mac.shelf, "get", broken)
    assert "cannot be read" in phone.get(f"/{asked.id}", 503)


def test_what_cannot_be_kept_is_not_said_to_be(phone, asked):
    turn = phone.turn(asked)
    phone.mac.shelf.broken = True
    assert "could not be kept" in phone.answer(asked, turn, 503, choices=[1])
    assert phone.kept(asked) == asked


def test_nothing_is_decided_by_waiting(phone, asked):
    phone.mac.now += 400 * 86400
    found = phone.get(f"/{asked.id}")
    assert (found["state"], found["answer"]) == ("open", None)


# -- asking back ------------------------------------------------------------------------------


def test_asking_back_keeps_it_open(phone, asked):
    found = phone.post(f"/{asked.id}/ask-back",
                       {"words": "Why smaller?", "turn": phone.turn(asked)})
    assert found["state"] == "open" and found["answer"] is None
    assert found["talk"] == [{"by": "you", "words": "Why smaller?", "at": TEN}]
    assert "Nothing was asked" in phone.post(
        f"/{asked.id}/ask-back", {"words": " ", "turn": phone.turn(asked)}, 400)
    phone.answer(asked, choices=[1])


# -- later ------------------------------------------------------------------------------------


def _at(hour, minute=0, day=23) -> float:
    return datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc).timestamp()


def test_later_says_each_hour(phone, asked):
    assert phone.get(f"/{asked.id}")["later"] == [
        {"when": "hour", "words": "In one hour, at 11:00"},
        {"when": "evening", "words": "This evening, at 19:00"},
        {"when": "tomorrow", "words": "Tomorrow, at 8:00"}]
    phone.mac.now = _at(18)
    assert [one["when"] for one in phone.get(f"/{asked.id}")["later"]] == ["hour", "tomorrow"]


@pytest.mark.parametrize(("when", "until", "says"), [
    ("hour", _at(11), "You asked to be reminded at 11:00."),
    ("evening", _at(19), "You asked to be reminded this evening."),
    ("tomorrow", _at(8, day=24), "You asked to be reminded tomorrow morning.")])
def test_put_off_it_stays_open_and_moves_down(phone, asked, when, until, says):
    found = phone.post(f"/{asked.id}/later", {"when": when, "turn": phone.turn(asked)})
    assert (found["state"], found["put_off"]) == ("put_off", says)
    assert phone.kept(asked).until == until
    (card,) = contribution(phone.page).cards(phone.now_reads)
    assert (card.kind, card.still, card.action.words) == ("later", says, "Answer")
    back = phone.post(f"/{asked.id}/later", {"when": "now", "turn": phone.turn(asked)})
    assert (back["state"], back["put_off"]) == ("open", None)


def test_the_evening_that_is_over_is_not_taken(phone, asked):
    phone.mac.now = _at(18, 30)
    assert "evening" in phone.post(f"/{asked.id}/later",
                                   {"when": "evening", "turn": phone.turn(asked)}, 409)
    assert phone.kept(asked) == asked


def test_the_next_morning_it_says_this_morning(phone, asked):
    phone.post(f"/{asked.id}/later", {"when": "tomorrow", "turn": phone.turn(asked)})
    phone.mac.now = _at(7, day=24)
    assert phone.get(f"/{asked.id}")["put_off"] == "You asked to be reminded this morning."


# -- several, and one taken back -----------------------------------------------------------------


def test_of_several_filed_together_one_card_stands_for_the_first_still_open(phone):
    one, two, three = phone.mac.file(parts(), parts(question="In which colour?"),
                                     parts(question="How wide?"))
    cards = contribution(phone.page).cards
    assert [c.says for c in cards(phone.now_reads)] == [f"Billing asks: {one.question}"]
    found = phone.get(f"/{one.id}")
    assert (found["place"], found["following"]) == ("1 of 3", two.id)
    assert phone.answer(one, choices=[1])["following"] == two.id
    phone.post(f"/{two.id}/later", {"when": "hour", "turn": phone.turn(two)})
    (card,) = cards(phone.now_reads)
    assert card.action.opens.query == {"id": three.id} and card.kind == "question"
    phone.answer(three, choices=[1])
    (card,) = cards(phone.now_reads)
    assert card.action.opens.query == {"id": two.id} and card.kind == "later"
    assert phone.get(f"/{three.id}")["following"] == two.id
    phone.answer(two, choices=[1])
    assert phone.get(f"/{two.id}")["following"] is None and list(cards(phone.now_reads)) == []


def test_one_taken_back_says_why_and_takes_no_answer(phone, asked):
    turn = phone.turn(asked)
    phone.mac.steps.withdraw(asked.id, "The answer was in the design.", session="s-1")
    found = phone.get(f"/{asked.id}")
    assert (found["state"], found["taken_back"]) == (
        "taken_back", "The answer was in the design.")
    assert found["asks"] == "No calls for you here any more."
    assert "taken back" in phone.answer(asked, turn, 409, choices=[1])
    assert list(contribution(phone.page).cards(phone.now_reads)) == []


# -- the card and the stop ---------------------------------------------------------------------


def test_the_card_says_who_asks_what_and_what_stands_still(phone, asked):
    given = contribution(phone.page)
    assert given.id == FEATURE == contract.FEATURE.owner and given.routes.id == contract.FEATURE.id
    (card,) = slots.arranged(given.cards(phone.now_reads))
    assert card.key == f"/work/billing|question:{asked.id}" and card.kind == "question"
    assert (card.project, card.name, card.tint, card.since) == ("/work/billing", "Billing", 1, TEN)
    assert card.says == "Billing asks: How should the finished tasks be drawn?"
    assert card.still == "Nothing else starts in Billing until you answer."
    assert (card.action.words, card.action.confirm) == ("Answer", None)
    assert (card.action.opens.kind, card.action.opens.to, card.action.opens.query) == (
        "screen", "question", {"id": asked.id})
    assert card.session == "s-1"
    (still,) = given.cards(reads(starts=2))
    assert still.still == "Only this task stands still until you answer. The other tasks go on."


def test_a_project_that_is_gone_still_has_its_question(phone):
    phone.mac.file(asker=replace(BILLING, project="/gone", project_name="Old shop"))
    (card,) = contribution(phone.page).cards(phone.now_reads)
    assert (card.name, card.tint) == ("Old shop", 0)


def test_what_cannot_be_read_is_never_silence(phone, asked, monkeypatch):
    given, held = contribution(phone.page), phone.mac.shelf.shelf()
    monkeypatch.setattr(phone.mac.shelf, "shelf",
                        lambda: Shelf(held.questions, ("aaaaaaaaaaaa",)))
    question, problem = given.cards(phone.now_reads)
    assert question.kind == "question" and problem.kind == "problem"
    assert problem.where and "aaaa" not in problem.says

    def broken():
        raise StateError("gone")

    monkeypatch.setattr(phone.mac.shelf, "shelf", broken)
    (problem,) = given.cards(phone.now_reads)
    assert problem.kind == "problem"
    assert given.actions(_session(), phone.now_reads) == ()


def _session(id="s-1", project="/work/billing") -> Session:
    return Session(project, id, f"{project}|{id}", "Draw", OPEN, None, "filed", None, None, None,
                   False, 0, 0)


def test_a_tasks_screen_has_the_way_to_its_question(phone, asked):
    steps = contribution(phone.page).steps
    (step,) = steps(_session(), phone.now_reads)
    assert (step.title, step.says) == ("Answer its question", asked.question)
    assert (step.action.words, step.action.opens.to) == ("Open the question", "question")
    assert step.action.opens.query == {"id": asked.id}
    assert list(steps(_session("s-2"), phone.now_reads)) == []
    phone.answer(asked, choices=[1])
    assert list(steps(_session(), phone.now_reads)) == []


def test_a_stop_opens_its_question(phone, asked):
    actions = contribution(phone.page).actions
    task = Task("/work/billing", "Q1", None, "Draw", "Draw", "started", session="s-1")
    for subject in (_session(), task):
        (action,) = actions(subject, phone.now_reads)
        assert (action.words, action.opens.query) == ("Open the question", {"id": asked.id})
    for subject in (_session("s-2"), _session(project="/work/website"),
                    replace(task, session=None)):
        assert list(actions(subject, phone.now_reads)) == []
    phone.answer(asked, choices=[1])
    assert list(actions(task, phone.now_reads)) == []


# -- a photo and a drawing ----------------------------------------------------------------------


def _send(phone, one, data, status=200, over=""):
    return phone.post(f"/{one.id}/files{over}", data, status, kind="image/jpeg")


def test_a_photo_is_kept_and_goes_with_the_answer(phone, asked):
    small = asked.attached[0].file
    sent = _send(phone, asked, png(3, 2), over=f"?over={small}")
    assert (sent["type"], sent["width"], sent["height"]) == ("png", 3, 2)
    assert phone.kept(asked).uploads[0].over == small
    found = phone.answer(asked, files=[sent["file"]])
    assert found["answer"]["files"] == [sent["file"]]
    shown = phone.app.handle(request(f"{QUESTIONS}/{asked.id}/files/{sent['file']}", phone.token))
    assert shown.body == png(3, 2)


@pytest.mark.parametrize(("data", "status", "says"), [
    (b"%PDF-1.7", 415, "send a JPEG or PNG"), (b"<svg/>", 415, "send a JPEG or PNG"),
    (b"RIFF\0\0\0\0WEBPVP8 ", 415, "send a JPEG or PNG"), (b"", 415, "send a JPEG or PNG"),
    (png()[:-9], 400, "not whole")])
def test_a_disguised_or_broken_file_is_refused_in_a_sentence(phone, asked, data, status, says):
    assert says in _send(phone, asked, data, status)
    assert phone.kept(asked).uploads == ()


def test_one_too_large_is_refused_before_it_is_read(phone, asked):
    from invariant.core.pictures import MAX_BYTES

    path = f"{QUESTIONS}/{asked.id}/files"
    assert phone.app.front.cap("POST", path) == MAX_BYTES
    assert "too large" in _send(phone, asked, png() + bytes(MAX_BYTES), 413)


def test_one_picture_at_a_time_for_a_question(phone, asked, monkeypatch):
    attach, second = phone.mac.steps.attach, []

    def slow(*args, **more):
        second.append(_send(phone, asked, png(), 409))
        return attach(*args, **more)

    monkeypatch.setattr(phone.mac.steps, "attach", slow)
    _send(phone, asked, png(3, 3))
    assert second == ["One is still being sent. Try again in a moment."]
    monkeypatch.undo()
    _send(phone, asked, png(2, 2))


# -- speaking ----------------------------------------------------------------------------------


def _say(phone, one, text="Yes.", status=200, of="", sound=None):
    phone.model.says = text if isinstance(text, Exception) else Written(text, "en")
    return phone.post(f"/{one.id}/speech{of}", wav() if sound is None else sound, status,
                      kind="audio/wav")


def test_a_sound_becomes_text_and_is_read_back_before_it_counts(phone, asked):
    heard = _say(phone, asked, "The second one, but in grey.")
    assert heard == {
        "id": heard["id"], "state": "done", "text": "The second one, but in grey.",
        "choices": [2], "words": "but in grey.", "yes": False, "why": None,
        "says": "I would write down: As large as the others. But in grey."}
    assert phone.kept(asked) == asked
    assert phone.model.heard == [("en", "de")]
    assert _say(phone, asked, "Yes, that's right.", of="?of=yes")["yes"] is True
    assert phone.kept(asked) == asked
    found = phone.answer(asked, choices=[2], words="but in grey.", spoken=heard["id"])
    assert found["answer"]["where"] == "Answered by speaking"
    assert phone.kept(asked).answer.channel == "voice"


@pytest.mark.parametrize("text", ["No.", "Yes, but smaller.", "Yes?", "Thank you.",
                                  "The second one."])
def test_only_a_whole_yes_is_one(phone, asked, text):
    heard = _say(phone, asked, text, of="?of=yes")
    assert (heard["yes"], heard["says"], heard["choices"]) == (False, None, [])


def test_silence_and_noise_are_nothing_heard_and_no_yes(phone, asked):
    for of in ("", "?of=yes"):
        heard = _say(phone, asked, of=of, sound=wav(array.array("h", bytes(32000))))
        assert (heard["state"], heard["yes"], heard["says"]) == ("nothing", False, None)
        assert "Nothing was heard" in heard["why"]
    assert phone.model.heard == []
    heard = _say(phone, asked, NotHeard("No words were heard. Say it again."))
    assert (heard["state"], heard["why"]) == ("nothing", "No words were heard. Say it again.")


def test_it_is_worked_on_beside_the_request_one_at_a_time(phone, asked):
    phone.held = True
    heard = _say(phone, asked, "Two.")
    assert heard["state"] == "working" and heard["text"] == ""
    where = f"/{asked.id}/speech/{heard['id']}"
    assert phone.get(where)["state"] == "working"
    assert "still" in _say(phone, asked, "Two.", 409)
    phone.work.pop()()
    assert phone.get(where)["choices"] == [2]
    phone.held = False
    _say(phone, asked, "Two.")


@pytest.mark.parametrize(("sound", "status", "says"), [
    (b"OggS" + bytes(40), 415, "not a recording"), (wav()[:-9], 400, "did not arrive whole"),
    (wav(tone(120.1)), 413, "too long"), (bytes(4_000_001), 413, "too large")])
def test_another_sound_is_refused_in_a_sentence(phone, asked, sound, status, says):
    assert says in _say(phone, asked, status=status, sound=sound)
    assert phone.model.heard == []


def test_without_the_model_the_page_says_why(phone, asked):
    phone.model.why = "Speaking is not installed on this Mac. You can type your answer."
    assert phone.get(f"/{asked.id}")["speaking"] == {
        "can": False, "why_not": phone.model.why, "language": "en"}
    assert "not installed" in _say(phone, asked, status=409)


def test_a_spoken_answer_is_only_what_was_written_down_here(phone, asked):
    heard = _say(phone, asked, "Two.")
    for changed in ({"choices": [1]}, {"choices": [2], "words": "And in grey."},
                    {"choices": [2], "spoken": "0" * 12}):
        said = phone.answer(asked, status=409, **{"spoken": heard["id"], **changed})
        assert "Nothing was sent" in said
    assert phone.kept(asked) == asked
    phone.mac.now += 601
    assert "Say it again" in phone.answer(asked, status=409, choices=[2], spoken=heard["id"])
    phone.get(f"/{asked.id}/speech/{heard['id']}", 404)


def test_what_was_heard_is_one_devices_and_no_yes_is_an_answer(phone, asked):
    heard, yes = _say(phone, asked, "Two."), _say(phone, asked, "Yes.", of="?of=yes")
    second = phone._pair("Another phone")
    phone.get(f"/{asked.id}/speech/{heard['id']}", 404, token=second)
    phone.answer(asked, status=409, token=second, choices=[2], spoken=heard["id"])
    phone.answer(asked, status=409, words="Yes.", spoken=yes["id"])
    phone.answer(asked, choices=[2], spoken=heard["id"])
    phone.answer(asked, status=409, choices=[2], spoken=heard["id"])


def test_a_model_that_breaks_is_said_and_frees_the_next(phone, asked, capsys):
    heard = _say(phone, asked, RuntimeError("it broke"))
    assert heard["state"] == "nothing" and "it broke" not in heard["why"]
    assert _say(phone, asked, "Two.")["state"] == "done"


def test_another_use_of_a_recording_is_none(phone, asked):
    phone.post(f"/{asked.id}/speech?of=song", wav(), 400, kind="audio/wav")


def test_no_sound_is_left_anywhere(phone, asked, tmp_path):
    _say(phone, asked, "Two.")

    def held(value, depth=0):
        if isinstance(value, (bytes, bytearray, array.array)):
            return [value]
        if depth > 6 or isinstance(value, (str, int, float, type(None))) or callable(value):
            return []
        inner = (value.values() if isinstance(value, dict) else value
                 if isinstance(value, (list, tuple, set)) else vars(value).values()
                 if hasattr(value, "__dict__") else [])
        return [one for part in inner for one in held(part, depth + 1)]

    assert not [one for one in held(phone.page) if len(one) > 1000]
    assert not [p for p in tmp_path.rglob("*") if p.is_file() and b"RIFF" in p.read_bytes()]


# -- the audit ---------------------------------------------------------------------------------


def test_the_audit_holds_no_word(phone, asked):
    phone.post(f"/{asked.id}/ask-back", {"words": "Why smaller?", "turn": phone.turn(asked)})
    phone.post(f"/{asked.id}/later", {"when": "hour", "turn": phone.turn(asked)})
    heard = _say(phone, asked, "Two, but in grey.")
    phone.answer(asked, choices=[2], words="but in grey.", spoken=heard["id"])
    assert phone.mac.events() == ["question-filed", "question-asked-back", "question-put-off",
                                  "question-answered"]
    text = json.dumps(phone.mac.audited)
    for words in ("Why smaller", "grey", "Two", asked.question, "Smaller"):
        assert words not in text
    line = phone.mac.audited[-1]
    assert (line["channel"], line["device"], line["words"]["length"]) == (
        "voice", phone.store.devices()[0].id, 12)


# -- that a phone has it open -----------------------------------------------------------------------


def test_reading_it_notes_that_it_is_on_a_screen_and_its_card_does_not(phone, asked):
    assert list(contribution(phone.page).cards(phone.now_reads))
    assert phone.mac.shelf.looks == {}
    phone.get(f"/{asked.id}")
    assert phone.mac.shelf.looks == {asked.id: TEN}
    phone.answer(asked, choices=[1])
    phone.mac.now += 5
    phone.get(f"/{asked.id}")
    assert phone.mac.shelf.looks == {asked.id: TEN}


def test_a_note_that_cannot_be_written_keeps_nobody_from_reading(phone, asked, monkeypatch):
    def broken(_id, _now):
        raise StateError("no space left")

    monkeypatch.setattr(phone.mac.shelf, "look", broken)
    assert phone.get(f"/{asked.id}")["state"] == "open"
