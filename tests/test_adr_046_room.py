"""ADR-046 increment 5: this machine measured (D19; DEC_ADR_046_I5).

Nothing asks for it yet: the batch does, with increment 8. The readings are
handed in, so no test depends on how busy the machine is that runs it.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from invariant.core import room
from invariant.core.room import NORMAL, TIGHT, Reading, room_for
from invariant.hosts.machine import Machine

FINE = 0.3


class TestTheLimits:
    @pytest.mark.parametrize("running", [0, 1, 3])
    @pytest.mark.parametrize("per_core", [0.0, FINE, 1.0, 1.5])
    def test_up_to_the_limit_one_may_start(self, per_core, running):
        answer = room_for(Reading(per_core, NORMAL), running)
        assert answer.free and answer.measured and answer.why == ""

    @pytest.mark.parametrize("running", [0, 1, 3])
    @pytest.mark.parametrize(("per_core", "said"), [(1.51, "1.5"), (2.3, "2.3"), (14.0, "14.0")])
    def test_past_it_nothing_starts(self, per_core, said, running):
        answer = room_for(Reading(per_core, NORMAL), running)
        assert not answer.free and answer.measured
        assert answer.why == f"waits until this machine is less busy ({said} per core)"

    @pytest.mark.parametrize("running", [0, 2])
    def test_memory_that_is_not_normal_holds_too(self, running):
        answer = room_for(Reading(FINE, TIGHT), running)
        assert not answer.free and answer.measured
        assert answer.why == "waits until this machine has more free memory"

    def test_both_are_said(self):
        why = room_for(Reading(2.0, TIGHT), 1).why
        assert "2.0 per core" in why and "free memory" in why

    def test_the_limit_is_one_and_a_half(self):
        assert room.BUSY_PER_CORE == 1.5


class TestTheUnknown:
    @pytest.mark.parametrize("reading", [
        Reading(None, None), Reading(None, NORMAL), Reading(FINE, None)])
    def test_it_counts_as_busy_while_others_run_and_one_may_start_alone(self, reading):
        beside = room_for(reading, 1)
        assert not beside.free and not beside.measured
        assert "cannot be measured" in beside.why
        alone = room_for(reading, 0)
        assert alone.free and not alone.measured

    @pytest.mark.parametrize("reading", [Reading(9.0, None), Reading(None, TIGHT)])
    def test_what_was_measured_as_busy_is_busy_whatever_else_is_unknown(self, reading):
        answer = room_for(reading, 0)
        assert not answer.free and answer.measured

    @pytest.mark.parametrize("nonsense", [float("nan"), float("inf"), -1.0])
    def test_a_number_that_is_none_is_unknown(self, nonsense):
        assert Reading(nonsense, NORMAL).per_core is None


def answers(text: str, code: int = 0):
    asked = []

    def run(argv, **settings):
        asked.append((argv, settings))
        return subprocess.CompletedProcess(argv, code, text, "")

    run.asked = asked
    return run


def refuses(*_args, **_settings):
    raise OSError("no such thing")


class TestMacos:
    def machine(self, run, **parts) -> Machine:
        return Machine(system="Darwin", load=lambda: (24.0, 1.0, 1.0), cores=lambda: 16, run=run,
                       **parts)

    @pytest.mark.parametrize(("level", "memory"), [
        ("1\n", NORMAL), ("2\n", TIGHT), ("4\n", TIGHT), ("7\n", None), ("", None), ("x", None)])
    def test_the_systems_own_judgement_is_taken(self, level, memory):
        assert self.machine(answers(level)).read() == Reading(1.5, memory)

    def test_it_asks_with_a_limit(self):
        run = answers("1")
        self.machine(run).read()
        ((argv, settings),) = run.asked
        assert argv[-1] == "kern.memorystatus_vm_pressure_level" and settings["timeout"] > 0

    @pytest.mark.parametrize("run", [refuses, answers("1", code=1)])
    def test_what_cannot_be_asked_is_unknown(self, run):
        assert self.machine(run).read() == Reading(1.5, None)

    def test_a_system_that_does_not_answer_in_time_is_unknown(self):
        def slow(argv, **_):
            raise subprocess.TimeoutExpired(argv, 5)

        assert self.machine(slow).read().memory is None


PRESSURE = ("some avg10=0.00 avg60={some} avg300=0.00 total=1\n"
            "full avg10=0.00 avg60=0.00 avg300=0.00 total=1\n")


class TestLinux:
    def machine(self, tmp_path: Path, text: str | None) -> Machine:
        file = tmp_path / "memory"
        if text is not None:
            file.write_text(text, encoding="utf-8")
        return Machine(system="Linux", load=lambda: (4.0, 1.0, 1.0), cores=lambda: 8, run=refuses,
                       pressure=file)

    @pytest.mark.parametrize(("some", "memory"), [
        ("0.00", NORMAL), ("10.00", NORMAL), ("10.01", TIGHT), ("80.00", TIGHT)])
    def test_the_share_of_the_last_minute(self, tmp_path, some, memory):
        assert self.machine(tmp_path, PRESSURE.format(some=some)).read() == Reading(0.5, memory)

    @pytest.mark.parametrize("text", [None, "", "full avg60=0.00\n", "some avg60=x\n", "some\n"])
    def test_what_is_not_there_or_not_readable_is_unknown(self, tmp_path, text):
        assert self.machine(tmp_path, text).read() == Reading(0.5, None)


class TestAnyOther:
    def test_a_system_it_does_not_know_is_unknown_whole(self):
        other = Machine(system="Plan9", load=lambda: (0.0, 0.0, 0.0), cores=lambda: 4, run=refuses)
        assert other.read() == Reading(None, None)

    @pytest.mark.parametrize("parts", [{"load": refuses}, {"cores": lambda: None}])
    def test_a_load_that_cannot_be_read_is_unknown(self, parts):
        settings = {"load": lambda: (1.0, 1.0, 1.0), "cores": lambda: 4, **parts}
        assert Machine(system="Darwin", run=answers("1"), **settings).read() == Reading(None, NORMAL)

    def test_the_machine_that_runs_this_is_read_without_raising(self):
        reading = Machine().read()
        assert reading.memory in (NORMAL, TIGHT, None)
        assert reading.per_core is None or reading.per_core >= 0


def test_the_engine_knows_no_system():
    """``core/room`` judges and never measures."""
    text = Path(room.__file__).read_text(encoding="utf-8")
    assert not {"subprocess", "platform", "os"} & {
        line.split()[1] for line in text.splitlines() if line.startswith(("import ", "from "))}
