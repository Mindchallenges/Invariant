"""ADR-045 increment 3 — the oracle calls a session's tests red when any
ecosystem's last run is, whatever ran after it, and offers that one again."""

import pytest
import yaml
from test_oracle_scan import (
    NOW,
    make_project,
    oracle_home,
    put_pipeline,
    put_session,
    rows_of,
)

from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.oracle.index import ProjectIndex
from invariant.oracle.scan import ROW_SESSION, scan_project


@pytest.fixture
def told(tmp_path):
    """The pipeline a scan shows for a session with these runs on record."""

    def scan(*runs, ecosystems=("python", "node"), **pipeline):
        project = make_project(tmp_path, "billing")
        body = {"version": 1, "project": {"name": "billing", "ecosystems": list(ecosystems)}}
        (project.root / MANIFEST_RELPATH).write_text(yaml.safe_dump(body), encoding="utf-8")
        project = Manifest.locate(project.root)
        put_session(project, id="s", name="s", state="working", origin=str(project.root))
        put_pipeline(project, "s", methodology="tdd", state="green",
                     evidence={"test_runs": list(runs)}, **pipeline)
        snapshot = scan_project(ProjectIndex(oracle_home()).match("billing"), clock=lambda: NOW)
        return rows_of(snapshot, ROW_SESSION)["s"].pipeline

    return scan


def ran(ecosystem, failed, *selectors, **more):
    return {"ecosystem": ecosystem, "phase": "green", "passed": not failed, "failed": failed,
            "selectors": list(selectors), "discovered": {}, **more}


def test_a_red_one_stands_after_anothers_green_run(told):
    view = told(ran("node", 2, "a.test.ts"), ran("python", 0, "tests/test_a.py"))
    assert (view.last_test["ecosystem"], view.last_test["failed"]) == ("node", 2)
    assert view.last_scoped["selectors"] == ["a.test.ts"] and view.last_scoped["run"] == 0
    assert view.test_runs == 2


def test_its_own_next_run_clears_it(told):
    view = told(ran("node", 2, "a.test.ts"), ran("node", 0), ran("python", 0, "tests/test_a.py"))
    assert view.last_test["ecosystem"] == "python"
    assert view.last_scoped["selectors"] == ["tests/test_a.py"]


def test_the_newest_run_is_told_where_it_is_red_itself(told):
    view = told(ran("python", 1, "tests/test_a.py"), ran("node", 3, "a.test.ts"))
    assert view.last_test["failed"] == 3 and view.last_scoped["run"] == 1


def test_a_red_one_with_no_scoped_run_offers_none(told):
    view = told(ran("python", 0, "tests/test_a.py"), ran("node", 3), ran("python", 0))
    assert view.last_test["ecosystem"] == "node" and view.last_scoped is None


@pytest.mark.parametrize("more", [{"phase": "red"}, {"read_as_red": True}])
def test_a_run_that_was_meant_to_be_red_is_not_told_for_it(told, more):
    assert told(ran("node", 2, **more), ran("python", 0)).last_test["ecosystem"] == "python"


def test_with_one_ecosystem_the_newest_run_is_told(told):
    view = told(ran("node", 2), ran("python", 0), ecosystems=("python",))
    assert view.last_test["passed"] is True


def test_no_run_is_no_run(told):
    view = told()
    assert view.last_test is None and view.last_scoped is None
