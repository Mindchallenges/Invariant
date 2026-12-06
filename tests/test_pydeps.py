"""core/pydeps: whether a Python environment holds what invariant declares (ADR-007 D20)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from invariant.core import pydeps
from invariant.core.pydeps import (
    DependencyCheck,
    ProbeError,
    check,
    marker_holds,
    parse_requirement,
    read_probe,
    satisfies,
)

ENV = {
    "implementation_name": "cpython",
    "implementation_version": "3.13.1",
    "os_name": "posix",
    "platform_machine": "x86_64",
    "platform_release": "24.6.0",
    "platform_system": "Darwin",
    "platform_version": "Darwin Kernel",
    "python_full_version": "3.13.1",
    "platform_python_implementation": "CPython",
    "python_version": "3.13",
    "sys_platform": "darwin",
}


def a_probe(tmp_path: Path, *, dists=None, requires=None, direct_url=None, own=True,
            prefix=None) -> dict:
    body = {
        "python": str(tmp_path / "venv" / "bin" / "python"),
        "prefix": str(prefix or tmp_path / "venv"),
        "environment": dict(ENV),
        "distributions": dists if dists is not None else {"pyyaml": "6.0.2"},
        "invariant": None,
    }
    if own:
        body["invariant"] = {
            "version": "0.1.0",
            "requires": requires if requires is not None else ["pyyaml>=6.0"],
            "direct_url": direct_url,
        }
    return body


def a_source(tmp_path: Path, dependencies, optional=None, name="invariant") -> str:
    source = tmp_path / "checkout"
    source.mkdir(exist_ok=True)
    lines = ["[project]", f'name = "{name}"',
             "dependencies = [" + ", ".join(f'"{d}"' for d in dependencies) + "]"]
    if optional:
        lines.append("[project.optional-dependencies]")
        lines += [f'{group} = [' + ", ".join(f'"{d}"' for d in items) + "]"
                  for group, items in optional.items()]
    (source / "pyproject.toml").write_text("\n".join(lines) + "\n", "utf-8")
    return json.dumps({"url": source.as_uri(), "dir_info": {"editable": True}})


class TestParseRequirement:
    def test_a_name_with_specifiers_and_a_marker(self):
        req = parse_requirement("Crypto_Graphy >=44, <60 ; python_version >= '3.10'")
        assert req.name == "crypto-graphy"
        assert req.specifiers == ((">=", "44"), ("<", "60"))
        assert req.marker == "python_version >= '3.10'"
        assert req.text == "Crypto_Graphy>=44,<60"
        assert req.extra is None

    def test_parenthesised_specifiers_and_extras(self):
        req = parse_requirement("textual[syntax] (>=8.0)")
        assert req.name == "textual" and req.specifiers == ((">=", "8.0"),)

    def test_the_extra_is_read_from_a_metadata_marker(self):
        req = parse_requirement('textual>=8.0; extra == "oracle"')
        assert req.extra == "oracle"

    def test_a_group_extra_is_kept(self):
        assert parse_requirement("textual>=8.0", extra="oracle").extra == "oracle"

    def test_a_url_requirement_has_no_specifier(self):
        req = parse_requirement("thing @ https://example.invalid/thing.whl")
        assert req.name == "thing" and req.specifiers == ()

    @pytest.mark.parametrize("text", ["", ">=1", "name >>1", "name >="])
    def test_an_unreadable_requirement_is_none(self, text):
        assert parse_requirement(text) is None


class TestSatisfies:
    @pytest.mark.parametrize("version, specs, expected", [
        ("44.0.1", ((">=", "44"),), True),
        ("43.9", ((">=", "44"),), False),
        ("6.0", ((">", "6.0"),), False),
        ("6.0.1", ((">", "6.0"),), True),
        ("5", (("<", "6"),), True),
        ("6.0", (("<=", "6"),), True),
        ("6.0", (("==", "6"),), True),
        ("6.1", (("!=", "6.1.0"),), False),
        ("6.1.4", (("==", "6.1.*"),), True),
        ("6.2", (("==", "6.1.*"),), False),
        ("6.2", (("!=", "6.1.*"),), True),
        ("2.5", (("~=", "2.2"),), True),
        ("3.0", (("~=", "2.2"),), False),
        ("1.0", (("===", "1.0"),), True),
        ("1.0rc1", ((">=", "1.0"),), False),
        ("1.0.dev3", (("<", "1.0a1"),), True),
        ("1.0.post2", ((">", "1.0"),), True),
        ("1.0+local", (("==", "1.0"),), True),
        ("1.0", (), True),
    ])
    def test_versions(self, version, specs, expected):
        assert satisfies(version, specs) is expected

    @pytest.mark.parametrize("version, specs", [
        ("weird", ((">=", "1"),)),
        ("1.0", ((">=", "weird"),)),
        ("1.0", (("~=", "1"),)),
    ])
    def test_what_cannot_be_read_is_none(self, version, specs):
        assert satisfies(version, specs) is None


class TestMarkers:
    @pytest.mark.parametrize("marker, expected", [
        ("python_version >= '3.10'", True),
        ("python_version < '3.10'", False),
        ("'3.10' <= python_version", True),
        ("sys_platform == 'darwin' and os_name == 'posix'", True),
        ("sys_platform == 'win32' or os_name == 'posix'", True),
        ("(sys_platform == 'win32' or os_name == 'nt') and python_version > '3'", False),
        ("'arwi' in sys_platform", True),
        ("'arwi' not in sys_platform", False),
        ("platform_system != \"Darwin\"", False),
        ("extra == 'oracle'", False),
        ("python_full_version ~= '3.13.0'", True),
    ])
    def test_evaluated_in_the_environment(self, marker, expected):
        assert marker_holds(marker, {**ENV, "extra": ""}) is expected

    def test_an_extra_matches_its_group(self):
        assert marker_holds("extra == 'oracle'", {**ENV, "extra": "oracle"}) is True

    @pytest.mark.parametrize("marker", [
        "nonsense_variable == '1'",
        "python_version",
        "python_version >= ",
        "(python_version >= '3'",
        "sys_platform < 'z'",
        "python_version >= '3' and nonsense == '1'",
        "python_version >= '3' $",
    ])
    def test_what_cannot_be_judged_is_none(self, marker):
        assert marker_holds(marker, ENV) is None

    def test_three_valued_logic_settles_where_it_can(self):
        assert marker_holds("python_version < '3' and nonsense == '1'", ENV) is False
        assert marker_holds("python_version >= '3' or nonsense == '1'", ENV) is True


class TestReadProbe:
    def test_it_reads_the_json(self, tmp_path):
        body = a_probe(tmp_path)
        assert read_probe(json.dumps(body)) == body

    @pytest.mark.parametrize("text", ["", "not json", "[]", '{"python": "x"}'])
    def test_a_malformed_answer_is_refused(self, text):
        with pytest.raises(ProbeError):
            read_probe(text)


class TestTheProbeItself:
    def test_in_process_it_finds_this_environment(self):
        body = pydeps.probe_here()
        assert body["python"] == sys.executable
        assert body["distributions"]["pyyaml"]
        assert body["invariant"] is not None
        assert body["environment"]["sys_platform"] == sys.platform

    def test_another_interpreter_answers_the_same_shape(self):
        done = subprocess.run(pydeps.probe_argv(sys.executable), capture_output=True,
                              text=True, timeout=60, check=True)
        assert read_probe(done.stdout)["prefix"] == sys.prefix

    def test_this_environment_holds_what_invariant_declares(self):
        result = check(pydeps.probe_here())
        assert result.ok, result.problem_text()


class TestCheck:
    def test_a_complete_environment_is_ok(self, tmp_path):
        result = check(a_probe(tmp_path))
        assert result.ok and result.missing == () and result.mismatched == ()
        assert result.declared == 1
        assert result.source.startswith("installed metadata")
        assert "1 declared requirement met" in result.summary()

    def test_an_editable_install_is_judged_against_its_source(self, tmp_path):
        url = a_source(tmp_path, ["PyYAML>=6.0", "cryptography>=44"])
        result = check(a_probe(tmp_path, direct_url=url, requires=["pyyaml>=6.0"]))
        assert not result.ok
        assert result.missing == ("cryptography>=44",)
        assert result.source == str(tmp_path / "checkout" / "pyproject.toml")
        assert "lacks cryptography>=44" in result.problem_text()

    def test_a_version_below_the_floor_is_named(self, tmp_path):
        result = check(a_probe(tmp_path, dists={"pyyaml": "5.4"}))
        assert result.mismatched == (("pyyaml>=6.0", "5.4"),)
        assert "holds pyyaml 5.4, needs pyyaml>=6.0" in result.problem_text()

    def test_an_absent_optional_group_is_not_missing(self, tmp_path):
        url = a_source(tmp_path, ["PyYAML>=6.0"], {"oracle": ["textual>=8.0"]})
        assert check(a_probe(tmp_path, direct_url=url)).ok

    def test_a_present_optional_group_is_held_to_its_floor(self, tmp_path):
        url = a_source(tmp_path, ["PyYAML>=6.0"], {"oracle": ["textual>=8.0"]})
        result = check(a_probe(tmp_path, direct_url=url,
                               dists={"pyyaml": "6.0", "textual": "7.1"}))
        assert result.mismatched == (("textual>=8.0", "7.1"),)

    def test_a_metadata_extra_is_judged_the_same_way(self, tmp_path):
        requires = ["pyyaml>=6.0", "textual>=8.0; extra == 'oracle'"]
        assert check(a_probe(tmp_path, requires=requires)).ok
        result = check(a_probe(tmp_path, requires=requires,
                               dists={"pyyaml": "6.0", "textual": "9"}))
        assert result.ok and result.declared == 2

    def test_a_marker_that_does_not_hold_skips_the_requirement(self, tmp_path):
        result = check(a_probe(tmp_path, requires=["pyyaml>=6.0",
                                                   "pywin32; sys_platform == 'win32'"]))
        assert result.ok

    def test_what_cannot_be_judged_is_named_and_fails_nothing(self, tmp_path):
        result = check(a_probe(tmp_path, requires=[
            "pyyaml>=6.0", "other; nonsense == '1'", ">=1", "weird>=x"],
            dists={"pyyaml": "6.0", "weird": "1"}))
        assert result.ok
        assert result.unjudged == ("other; nonsense == '1'", ">=1", "weird>=x")
        assert "3 not judged" in result.summary()

    def test_no_invariant_distribution_is_missing_invariant(self, tmp_path):
        result = check(a_probe(tmp_path, own=False))
        assert result.missing == ("invariant",)
        assert result.source == "no invariant distribution"

    def test_an_unreadable_source_falls_back_to_the_metadata(self, tmp_path):
        url = json.dumps({"url": (tmp_path / "nowhere").as_uri(),
                          "dir_info": {"editable": True}})
        result = check(a_probe(tmp_path, direct_url=url))
        assert result.ok and "installed metadata" in result.source
        assert "cannot read" in result.source

    def test_another_project_s_pyproject_is_not_read(self, tmp_path):
        url = a_source(tmp_path, ["cryptography>=44"], name="other")
        result = check(a_probe(tmp_path, direct_url=url))
        assert result.ok and "installed metadata" in result.source

    @pytest.mark.parametrize("direct_url", [
        "not json", json.dumps({"url": "https://x.invalid/x.whl"}),
        json.dumps({"url": "file:///x", "dir_info": {"editable": False}}), json.dumps([]),
    ])
    def test_a_non_editable_install_reads_the_metadata(self, tmp_path, direct_url):
        assert check(a_probe(tmp_path, direct_url=direct_url)).source.startswith(
            "installed metadata")

    def test_a_malformed_pyproject_falls_back(self, tmp_path):
        source = tmp_path / "checkout"
        source.mkdir()
        (source / "pyproject.toml").write_text("[project\n", "utf-8")
        url = json.dumps({"url": source.as_uri(), "dir_info": {"editable": True}})
        assert "cannot read" in check(a_probe(tmp_path, direct_url=url)).source

    def test_to_dict_carries_everything(self, tmp_path):
        body = check(a_probe(tmp_path, dists={})).to_dict()
        assert body["ok"] is False and body["missing"] == ["pyyaml>=6.0"]
        assert set(body) >= {"python", "source", "declared", "mismatched", "unjudged",
                             "repair"}


class TestRepair:
    def write_receipt(self, prefix: Path, text: str) -> None:
        prefix.mkdir(parents=True, exist_ok=True)
        (prefix / "uv-receipt.toml").write_text(text, "utf-8")

    def test_a_uv_tool_receipt_is_reproduced(self, tmp_path):
        prefix = tmp_path / "tools" / "invariant"
        self.write_receipt(prefix, (
            "[tool]\nrequirements = [\n"
            '    { name = "invariant", editable = "/src/my checkout" },\n'
            '    { name = "textual" },\n'
            '    { name = "rich", specifier = ">=13" },\n'
            ']\npython = "3.13"\n'))
        result = check(a_probe(tmp_path, dists={}, prefix=prefix))
        assert result.repair == ("uv tool install --editable '/src/my checkout' "
                                 "--with textual --with 'rich>=13' --python 3.13 --force")
        assert f"run '{result.repair}'" in result.problem_text()

    def test_a_non_editable_tool_is_named_by_its_specifier(self, tmp_path):
        prefix = tmp_path / "tools" / "invariant"
        self.write_receipt(prefix, (
            '[tool]\nrequirements = [{ name = "invariant", specifier = "==0.1" }]\n'))
        assert check(a_probe(tmp_path, dists={}, prefix=prefix)).repair == (
            "uv tool install invariant==0.1 --force")

    def test_a_directory_tool_is_installed_from_it(self, tmp_path):
        prefix = tmp_path / "tools" / "invariant"
        self.write_receipt(prefix, (
            '[tool]\nrequirements = [{ name = "invariant", directory = "/src/x" }]\n'))
        assert check(a_probe(tmp_path, dists={}, prefix=prefix)).repair == (
            "uv tool install /src/x --force")

    @pytest.mark.parametrize("receipt", [
        "[tool\n", "[tool]\nrequirements = []\n", "[tool]\nrequirements = 3\n",
        '[tool]\nrequirements = [{ name = "other" }]\n', "nothing = 1\n",
    ])
    def test_an_unusable_receipt_falls_back_to_pip(self, tmp_path, receipt):
        prefix = tmp_path / "venv"
        self.write_receipt(prefix, receipt)
        probe = a_probe(tmp_path, dists={}, prefix=prefix)
        assert check(probe).repair == f"{probe['python']} -m pip install 'pyyaml>=6.0'"

    def test_an_editable_source_is_reinstalled_editable(self, tmp_path):
        url = a_source(tmp_path, ["PyYAML>=6.0", "cryptography>=44"])
        probe = a_probe(tmp_path, direct_url=url)
        assert check(probe).repair == (
            f"{probe['python']} -m pip install --editable {tmp_path / 'checkout'}")

    def test_a_complete_environment_needs_no_repair(self, tmp_path):
        assert check(a_probe(tmp_path)).repair is None


def test_problem_text_of_a_complete_check_is_empty():
    result = DependencyCheck("/p", "src", 0, (), (), (), None)
    assert result.ok and result.problem_text() == ""


def test_the_module_imports_nothing_of_the_library():
    source = Path(pydeps.__file__).read_text("utf-8")
    assert not [line for line in source.splitlines()
                if line.startswith(("from .", "from invariant", "import invariant"))]
