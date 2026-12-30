"""The machine read ahead of who asks for it (DEC_ADR_050_D1, D3, D4): when a read is made, who
gets which, what an answer says of its age, and that nothing is given out that something done
since may have changed. Most of it stands on clocks of the test's own and starts no thread.
"""

from __future__ import annotations

import threading
from http import HTTPStatus
from types import SimpleNamespace

import pytest

from invariant.oracle.ahead import TOO_BUSY, Pace, ReadAhead, over
from invariant.oracle.contract.core import Route
from invariant.oracle.lastlook import Look
from invariant.oracle.routes import Call, Data, Endpoint, Refused, RouteGroup, Sent

PACE = Pace()
NOW = 1_000_000.0


class Mac:
    """A machine whose look is a number, with both its clocks in the test's hand."""

    def __init__(self, **pace) -> None:
        self.wall, self.tick = NOW, 50.0
        self.looks: list[float] = []           # the ``after`` each look was asked with
        self.fails: Exception | None = None
        self.newer = False
        self.prepared = 0
        self.begins = lambda: None             # what happens while the machine is read
        self.ahead = ReadAhead(self, lambda document, at: SimpleNamespace(at=at, n=document["n"]),
                               clock=lambda: self.wall, timer=lambda: self.tick, pace=Pace(**pace))

    # -- as ``LastLook`` --

    def take(self, after: float) -> Look:
        self.looks.append(after)
        began = self.wall
        self.begins()
        if self.fails is not None:
            raise self.fails
        return Look({"n": len(self.looks)}, began)

    def due(self, since: float) -> bool:
        return self.newer

    def prepare(self) -> None:
        self.prepared += 1

    def passes(self, seconds: float) -> None:
        self.wall += seconds
        self.tick += seconds


@pytest.fixture
def mac():
    return Mac()


def ask(ahead, handler, method="GET"):
    """``handler`` behind one route, asked once through ``over``."""
    route = Route(method, "/x", None, None)
    (group,) = over([RouteGroup("x", (Endpoint(route, handler),))], ahead)
    return group.endpoints[0].answer(Call(None, {}, {}, None, b"", lambda: NOW))


# -- before the page is served, and after it ------------------------------------------------------


def test_without_its_thread_each_request_reads_for_itself(mac):
    first = ask(mac.ahead, lambda call: Data(mac.ahead.read()))
    second = ask(mac.ahead, lambda call: Data(mac.ahead.read()))
    assert (first.value.n, second.value.n) == (1, 2)
    assert mac.ahead.read().n == 3


def test_all_of_a_request_is_of_one_moment(mac):
    def handler(call):
        reads = mac.ahead.read()
        mac.passes(9)
        assert mac.ahead.read() is reads and mac.ahead.document() == {"n": reads.n}
        return Data("x")

    answer = ask(mac.ahead, handler)
    assert (answer.at, len(mac.looks)) == (NOW, 1)


def test_an_answer_that_rests_on_no_read_says_nothing_of_its_age(mac):
    assert ask(mac.ahead, lambda call: Data("x")).at is None
    refused, sent = Refused(HTTPStatus.CONFLICT, "No."), Sent(b"x", "image/png")
    for given in (refused, sent):
        assert ask(mac.ahead, lambda call, given=given: (mac.ahead.read(), given)[1]) is given


def test_what_changes_something_reads_anew_and_what_was_read_goes_after_it(mac):
    """Also where it was refused, or raised: the line may be another by now."""
    before = mac.ahead._deeds

    def handler(call):
        return Data(mac.ahead.read())

    assert ask(mac.ahead, handler, "POST").value.n == 1
    assert mac.looks == [NOW] and mac.ahead._deeds > before
    seen = mac.ahead._deeds
    with pytest.raises(OSError):
        ask(mac.ahead, lambda call: (_ for _ in ()).throw(OSError("no")), "POST")
    assert mac.ahead._deeds == seen + 1


def test_a_request_that_did_something_sees_it(mac):
    def handler(call):
        first = mac.ahead.read()
        mac.ahead.drop()
        return Data((first.n, mac.ahead.read().n))

    assert ask(mac.ahead, handler).value == (1, 2)


# -- the thread, a step at a time --------------------------------------------------------------------


def due(mac) -> float | None:
    """In how many seconds the thread would read, ``None`` while it rests for good."""
    return mac.ahead.waits()


def looks(mac) -> None:
    mac.ahead.looked()


def test_it_rests_until_somebody_looks_and_again_five_minutes_after(mac):
    assert due(mac) is None
    looks(mac)
    assert due(mac) == 0
    mac.ahead.step()
    mac.newer = True
    mac.passes(PACE.looked - 1)
    assert due(mac) == 0
    mac.passes(2)
    assert due(mac) is None
    looks(mac)
    assert due(mac) == 0


def test_it_reads_when_the_machine_was_looked_at_again_and_not_before(mac):
    looks(mac)
    mac.ahead.step()
    mac.passes(1)
    assert due(mac) == PACE.glance and len(mac.looks) == 1
    mac.newer = True
    assert due(mac) == 0


def test_a_slow_read_is_followed_by_a_rest_as_long_and_never_a_long_one(mac):
    looks(mac)
    mac.newer = True
    for took, rest in ((3.0, 3.0), (60.0, PACE.rest)):
        mac.begins = lambda took=took: mac.passes(took)
        mac.ahead.step()
        assert due(mac) == rest
        mac.passes(rest)
        assert due(mac) == 0


def test_something_done_is_read_at_once_though_nobody_asked_yet(mac):
    looks(mac)
    mac.begins = lambda: mac.passes(3)
    mac.ahead.step()
    mac.ahead.drop()
    assert due(mac) == 0
    mac.ahead.step()
    assert mac.looks[-1] == mac.wall - 3               # only a look that began after it will do


def test_a_read_that_failed_is_tried_again_after_a_while(mac):
    looks(mac)
    mac.fails = OSError("the index is broken")
    mac.ahead.step()
    assert due(mac) == PACE.own
    mac.passes(PACE.own)
    assert due(mac) == 0


def test_a_screen_is_made_with_the_read_while_it_is_asked_for(mac):
    made = []

    def make(reads):
        made.append(reads.n)
        assert mac.ahead.read() is reads and mac.ahead.document() == {"n": reads.n}
        return f"screen {reads.n}"

    screen = mac.ahead.screen(make)
    looks(mac)
    mac.ahead.step()
    assert made == []                                  # nobody has asked for it
    assert screen() == "screen 2" and made == [2]      # outside a request, and without the thread
    mac.ahead.step()
    assert made == [2, 3]
    mac.passes(PACE.looked + 1)
    looks(mac)
    mac.ahead.step()
    assert made == [2, 3]
    mac.ahead.opened()                                 # the app's page: its first screen comes next
    mac.ahead.step()
    assert made == [2, 3, 5]


def test_no_screen_is_made_of_a_read_that_is_over_before_it_is_done(mac):
    """Something was done while it was read, so nobody who asks from then on is given it."""
    made = []
    mac.ahead.screen(lambda reads: made.append(reads.n))()
    looks(mac)
    mac.begins = mac.ahead.drop
    mac.ahead.step()
    assert made == [1]
    mac.begins = lambda: None
    mac.ahead.step()
    assert made == [1, 3]


def test_a_screen_that_cannot_be_made_costs_the_read_nothing(mac):
    def make(reads):
        raise OSError("no")

    screen = mac.ahead.screen(make)
    mac.ahead.opened()
    mac.ahead.step()
    assert mac.ahead.latest().n == 1
    with pytest.raises(OSError):
        screen()


# -- a screen that asks for more than the read (DEC_ADR_050_I5) ---------------------------------------


def beside(mac) -> None:
    """What is made beside the thread is done."""
    until(lambda: mac.ahead._beside is None or not mac.ahead._beside.is_alive())


def test_a_screen_that_asks_for_more_is_made_of_each_read_while_it_is_open(mac):
    made = []
    screen = mac.ahead.screen(lambda reads: made.append(reads.n) or f"screen {reads.n}", while_open=True)
    looks(mac)
    mac.ahead.opened()                                 # the app's page leads to the first screen, not to it
    mac.ahead.step()
    beside(mac)
    assert made == []
    assert screen() == "screen 2" and made == [2]      # the first who opens it makes it
    for n in (3, 4):
        mac.passes(5)
        mac.ahead.step()
        beside(mac)
        assert made[-1] == n                           # and from then on it is there before it is asked for
    mac.passes(PACE.open + 1)
    looks(mac)                                         # the app goes on, on another screen
    mac.ahead.step()
    beside(mac)
    assert made == [2, 3, 4]


def test_it_is_made_once_of_a_read_and_says_the_age_of_that(running):
    made, gate = [], threading.Event()
    gate.set()

    def make(reads):
        made.append(reads.n)
        assert gate.wait(10)
        assert running.ahead.read() is reads and running.ahead.document() == {"n": reads.n}
        return reads.n

    screen = running.ahead.screen(make, while_open=True)
    assert ask(running.ahead, lambda call: Data(screen())).value == 1
    running.passes(7)
    running.newer = True
    gate.clear()
    running.gate.release()
    until(lambda: made == [1, 2])
    asked, answers = threading.Thread(target=lambda: answers.append(
        ask(running.ahead, lambda call: Data(screen())))), []
    asked.start()                                      # whoever asks now waits for the one that is made
    gate.set()
    asked.join(10)
    assert (answers[0].value, answers[0].at, made) == (2, NOW + 7, [1, 2])


def test_a_slow_one_holds_up_no_read_and_no_other_screen(running):
    """As a slow window costs its own row and no screen (DEC_ADR_050_D5)."""
    made, gate = [], threading.Event()

    def slow(reads):
        made.append(reads.n)
        if reads.n > 1:
            assert gate.wait(10)
        return reads.n

    other = running.ahead.screen(lambda reads: f"first {reads.n}")
    screen = running.ahead.screen(slow, while_open=True)
    assert (screen(), other()) == (1, "first 1")
    for n in (2, 3):
        running.ahead.drop()
        running.gate.release()
        assert ask(running.ahead, lambda call: Data(other())).value == f"first {n}"
        until(lambda: made == [1, 2])
    assert made == [1, 2]                              # none is begun while one is made
    gate.set()
    beside(running)
    assert screen() == 3 and made == [1, 2, 3]         # so who asks makes it


def test_none_is_made_of_a_read_that_something_done_has_ended(mac):
    made = []
    screen = mac.ahead.screen(lambda reads: made.append(reads.n), while_open=True)
    screen()
    looks(mac)
    mac.begins = mac.ahead.drop
    mac.ahead.step()
    beside(mac)
    assert made == [1]


def test_one_that_cannot_be_made_costs_nothing_and_who_asks_hears_why(mac):
    said = []

    def make(reads):
        said.append(reads.n)
        raise OSError("no")

    screen = mac.ahead.screen(make, while_open=True)
    with pytest.raises(OSError):
        screen()
    looks(mac)
    mac.ahead.step()
    beside(mac)
    assert said == [1, 2] and mac.ahead.latest().n == 2
    with pytest.raises(OSError):
        screen()


def test_nothing_is_made_beside_once_the_page_has_ended(mac):
    ended, gate = [], threading.Event()

    def make(reads):
        if reads.n > 1:
            gate.wait(10)
            ended.append(reads.n)
        return reads.n

    screen = mac.ahead.screen(make, while_open=True)
    with mac.ahead.running():
        until(lambda: mac.ahead._kept is not None)
        looks(mac)
        screen()
        mac.newer = True
        until(lambda: mac.ahead._beside is not None)
        threading.Timer(0.2, gate.set).start()
    assert ended and not mac.ahead._beside.is_alive()


def test_two_who_ask_for_the_first_screen_at_once_have_it_made_once(running):
    made, gate, both = [], threading.Event(), []
    screen = running.ahead.screen(lambda reads: made.append(reads.n) or gate.wait(10) and reads.n)
    asking = [threading.Thread(target=lambda: both.append(screen())) for _ in range(2)]
    for one in asking:
        one.start()
    until(lambda: made)
    gate.set()
    for one in asking:
        one.join(10)
    assert (both, made) == ([1, 1], [1])


# -- who gets which, with the thread ------------------------------------------------------------------


@pytest.fixture
def running(mac):
    """The thread is there, and reads only when a test lets it: ``mac.gate`` holds each look."""
    mac.gate = threading.Semaphore(0)
    mac.begins = lambda: mac.gate.acquire(timeout=10)
    with mac.ahead.running():
        mac.gate.release()
        until(lambda: mac.ahead._kept is not None)
        yield mac
        for _ in range(20):
            mac.gate.release()


def until(true, seconds=10.0) -> None:
    waited = threading.Event()
    for _ in range(int(seconds / 0.005)):
        if true():
            return
        waited.wait(0.005)
    raise AssertionError("it did not come to that")


def test_the_source_prepares_once_while_nobody_waits(running):
    mac = running
    until(lambda: mac.prepared == 1)
    late = asked(mac, lambda call: (mac.ahead.drop(), Data(mac.ahead.read()))[1])
    mac.gate.release()
    late.thread.join(10)
    assert late.answer.value.n == 2 and mac.prepared == 1


def test_a_source_that_cannot_prepare_costs_nothing(mac):
    def broken():
        mac.prepared += 1
        raise OSError("no")

    mac.prepare = broken
    with mac.ahead.running():
        until(lambda: mac.prepared == 1)
        assert asked(mac).thread.join(10) is None
        assert mac.ahead._thread is not None


def asked(mac, handler=None):
    """A request on a thread of its own: its answer once there is one."""
    found = SimpleNamespace(answer=None, raised=None)

    def work():
        try:
            found.answer = ask(mac.ahead, handler or (lambda call: Data(mac.ahead.read())))
        except Exception as exc:  # noqa: BLE001 - looked at by the test
            found.raised = exc

    found.thread = threading.Thread(target=work, daemon=True)
    found.thread.start()
    return found


def test_a_tap_waits_for_no_read(running):
    mac = running
    mac.passes(PACE.at_once)
    answer = ask(mac.ahead, lambda call: Data(mac.ahead.read()))
    assert (answer.value.n, answer.at) == (1, NOW)     # though it is old: its age is said
    assert len(mac.looks) <= 2


def test_after_something_was_done_it_waits_for_a_read_that_began_later(running):
    mac = running
    mac.passes(1)
    mac.ahead.drop()
    late = asked(mac)
    late.thread.join(0.1)
    assert late.answer is None and mac.ahead.latest().n == 1
    mac.gate.release()
    late.thread.join(10)
    assert late.answer.value.n == 2 and mac.looks[1] == NOW + 1


def test_a_read_that_was_under_way_when_it_was_done_is_not_given_out(running):
    mac = running
    mac.ahead.looked()
    mac.ahead.drop()
    until(lambda: len(mac.looks) == 2)                 # it has begun, and is held
    mac.ahead.drop()
    late = asked(mac)
    mac.gate.release()
    until(lambda: len(mac.looks) == 3)
    assert late.answer is None
    mac.gate.release()
    late.thread.join(10)
    assert late.answer.value.n == 3


def test_a_mac_that_brings_no_read_shows_what_was_with_its_age(running):
    mac = running
    mac.passes(PACE.at_once + 10)
    late = asked(mac)
    until(lambda: mac.ahead._waiting == 1)
    assert late.answer is None
    mac.tick += PACE.patience
    mac.ahead.looked()                                  # anything that wakes who waits
    late.thread.join(10)
    assert (late.answer.value.n, late.answer.at) == (1, NOW)


def test_what_is_too_old_is_not_shown_however_long_it_takes(running):
    mac = running
    mac.passes(PACE.longest + 1)
    late = asked(mac)
    until(lambda: mac.ahead._waiting == 1)
    mac.tick += PACE.patience
    mac.ahead.looked()
    late.thread.join(0.1)
    assert late.answer is None
    mac.gate.release()
    late.thread.join(10)
    assert late.answer.value.n == 2


def test_what_was_read_before_the_mac_slept_is_not_shown_after_it(running):
    """The clock that is never set stands still while a Mac sleeps; the Mac's own time does not."""
    mac = running
    mac.wall += 8 * 3600
    late = asked(mac)
    until(lambda: mac.ahead._waiting == 1)
    mac.tick += PACE.patience
    mac.ahead.looked()
    late.thread.join(0.1)
    assert late.answer is None
    mac.gate.release()
    late.thread.join(10)
    assert (late.answer.value.n, late.answer.at) == (2, mac.wall)


def test_a_mac_whose_every_read_is_too_old_when_it_is_made_still_answers(running):
    """Each takes longer than anything may be kept: whoever waits gets the first that began after
    they asked, and who comes next what was made last, each with its age."""
    mac, took = running, PACE.longest + 30
    mac.begins = lambda: (mac.gate.acquire(timeout=10), mac.passes(took))
    mac.passes(PACE.longest + 1)
    late = asked(mac)
    until(lambda: len(mac.looks) == 2)
    mac.gate.release()
    late.thread.join(10)
    assert (late.answer.value.n, mac.wall - late.answer.at) == (2, took)
    # The next is under way, and takes as long: what there is is given after a while.
    mac.passes(took - 1)
    late = asked(mac)
    until(lambda: mac.ahead._waiting == 1)
    mac.tick += PACE.patience - 2
    mac.ahead.looked()
    late.thread.join(0.05)
    assert late.answer is None
    mac.tick += 2
    mac.ahead.looked()
    late.thread.join(0.2)
    mac.gate.release()
    late.thread.join(10)
    assert late.answer.value.n in (2, 3)


def test_what_others_do_meanwhile_keeps_nobody_waiting(running):
    """A read that began after somebody asked is new enough for them, though something was done since:
    where others do one thing after the other, no read would ever do. Who asks later waits for a newer one."""
    mac = running
    mac.ahead.drop()
    first = asked(mac)
    until(lambda: len(mac.looks) == 2)                 # it has begun, for whoever asked first
    mac.ahead.drop()
    second = asked(mac)
    until(lambda: mac.ahead._waiting == 2)
    mac.gate.release()
    first.thread.join(10)
    assert first.answer.value.n == 2 and second.answer is None
    mac.gate.release()
    second.thread.join(10)
    assert second.answer.value.n == 3


def test_a_read_that_never_comes_back_holds_no_request_for_ever(running):
    mac = running
    mac.ahead.drop()
    late = [asked(mac) for _ in range(3)]
    until(lambda: mac.ahead._waiting == 3)
    mac.tick += PACE.refuse - 0.1
    mac.ahead.looked()
    assert not any(one.answer for one in late)
    mac.tick += 0.2
    mac.ahead.looked()
    for one in late:
        one.thread.join(10)
        assert one.answer == Refused(HTTPStatus.SERVICE_UNAVAILABLE, TOO_BUSY)
    assert mac.ahead._waiting == 0 and TOO_BUSY.endswith(".")


def test_a_clock_set_back_reads_again(running):
    mac = running
    mac.wall -= 86_400
    late = asked(mac)
    mac.gate.release()
    late.thread.join(10)
    assert late.answer.value.n == 2


def test_a_read_that_fails_leaves_nothing_and_says_why(running):
    mac = running
    mac.ahead.drop()
    mac.fails = OSError("the index is broken")
    late = asked(mac)
    until(lambda: mac.ahead._waiting == 1)
    mac.gate.release()
    late.thread.join(10)
    assert str(late.raised) == "the index is broken" and mac.ahead._kept is None
    mac.fails = None
    mac.gate.release()
    assert ask(mac.ahead, lambda call: Data(mac.ahead.read())).value.n == 3


def test_many_who_wait_share_one_read(running):
    mac = running
    mac.ahead.drop()
    late = [asked(mac) for _ in range(8)]
    until(lambda: mac.ahead._waiting == 8)
    mac.gate.release()
    for one in late:
        one.thread.join(10)
    assert {one.answer.value.n for one in late} == {2} and len(mac.looks) == 2


def test_who_asks_outside_of_a_request_keeps_nothing_going(running):
    """The builds of the Library ask for the tasks under way for as long as the page is served."""
    mac = running
    mac.passes(PACE.looked)
    mac.gate.release()
    assert mac.ahead.read().n == 2
    assert due(mac) is None


def test_a_thread_that_breaks_leaves_nobody_waiting(mac, monkeypatch):
    """Whatever ends it, each request reads for itself then, as without it."""
    class Broken(BaseException):
        pass

    monkeypatch.setattr(threading, "excepthook", lambda args: None)
    mac.begins = lambda: (_ for _ in ()).throw(Broken()) if threading.current_thread().daemon and (
        threading.current_thread().name == "oracle-ahead") else None
    with mac.ahead.running():
        until(lambda: mac.ahead._thread is None)
        assert ask(mac.ahead, lambda call: Data(mac.ahead.read())).value.n == 2


def test_a_source_that_cannot_say_whether_there_is_more_is_read(mac):
    looks(mac)
    mac.ahead.step()

    def broken(since):
        raise OSError("no")

    mac.due = broken
    assert due(mac) == 0


def test_nothing_is_at_work_once_the_page_has_ended(mac):
    slow = threading.Event()
    mac.begins = lambda: slow.wait(0.3)
    with mac.ahead.running():
        thread = mac.ahead._thread
        until(lambda: mac.looks)                        # a read is under way when the page ends
    assert not thread.is_alive()


def test_it_ends_with_the_page_and_whoever_waits_reads_for_himself(mac):
    held, mac.begins = threading.Event(), lambda: None
    with mac.ahead.running():
        until(lambda: mac.ahead._kept is not None)
        thread = mac.ahead._thread
        assert thread.daemon and thread.is_alive()
        mac.begins = lambda: held.wait(10)
        mac.ahead.looked()
        mac.ahead.drop()
        until(lambda: len(mac.looks) == 2)
        late = asked(mac)
        until(lambda: mac.ahead._waiting == 1)
        mac.begins = lambda: None
        held.set()
    assert not thread.is_alive()                        # the page's end waits for a read under way
    late.thread.join(10)
    assert late.answer.value.n >= 2
    asked_so_far = len(mac.looks)
    assert mac.ahead.read().n == asked_so_far + 1
