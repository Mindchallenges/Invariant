"""The contract between the engine and the app (ADR-045 D2, I4).

What may be declared, how it is written as a JSON Schema, that a value is held
to it, and that every schema kept in ``oracle-app/contract/`` is what the
declaration writes today. A stale one is written again with
``python -m invariant.oracle.contract``.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

import pytest

from invariant.oracle.contract import API, BASE, FEATURES, __main__
from invariant.oracle.contract.check import Mismatch, check
from invariant.oracle.contract.core import (
    ContractError,
    Feature,
    Route,
    document,
    read,
    schema_of,
    to_json,
    written,
)


@dataclass(frozen=True)
class Leaf:
    """A page's part.

    It holds
    itself.
    """

    kind: Literal["text", "list"]
    parts: tuple[Leaf, ...]


@dataclass(frozen=True)
class Sample:
    """Every type there is."""

    name: str
    count: int
    share: float
    open: bool
    nothing: None
    note: str | None
    by_name: Mapping[str, Leaf]
    tree: Leaf | None


SAMPLE = Sample("Billing", 2, 0.5, True, None, None,
                {"a": Leaf("text", ())}, Leaf("list", (Leaf("text", ()),)))


class TestTheSchema:
    def test_every_type_is_written(self):
        schema = schema_of(Sample)
        assert schema["$ref"] == "#/$defs/Sample"
        sample = schema["$defs"]["Sample"]
        assert sample["additionalProperties"] is False
        assert sample["description"] == "Every type there is."
        assert sample["required"] == ["name", "count", "share", "open", "nothing", "note",
                                      "by_name", "tree"]
        assert sample["properties"] == {
            "name": {"type": "string"}, "count": {"type": "integer"},
            "share": {"type": "number"}, "open": {"type": "boolean"},
            "nothing": {"type": "null"},
            "note": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            "by_name": {"type": "object",
                        "additionalProperties": {"$ref": "#/$defs/Leaf"}},
            "tree": {"anyOf": [{"$ref": "#/$defs/Leaf"}, {"type": "null"}]},
        }

    def test_a_type_that_holds_itself_refers_back(self):
        leaf = schema_of(Leaf)["$defs"]["Leaf"]
        assert leaf["properties"]["parts"] == {"type": "array",
                                               "items": {"$ref": "#/$defs/Leaf"}}
        assert leaf["properties"]["kind"] == {"type": "string", "enum": ["text", "list"]}
        assert leaf["description"] == "A page's part.\n\nIt holds itself."

    def test_a_features_file(self):
        feature = Feature("sample", "oracle-sample", (
            Route("GET", "/samples/<name>", answer=Sample),
            Route("POST", "/samples", answer=Leaf, request=Sample),
            Route("POST", "/files", answer=None, request=bytes),
            Route("GET", "/files/<name>", answer=bytes),
            Route("POST", "/samples/<name>/later")))
        shown = document(feature)
        assert set(shown) == {"$schema", "$defs", "x-owner", "x-routes"}
        assert shown["x-owner"] == "oracle-sample"
        assert set(shown["$defs"]) == {"Sample", "Leaf"}
        assert shown["x-routes"] == [
            {"method": "GET", "path": "/api/v1/samples/<name>", "request": None,
             "answer": {"$ref": "#/$defs/Sample"}},
            {"method": "POST", "path": "/api/v1/samples",
             "request": {"$ref": "#/$defs/Sample"}, "answer": {"$ref": "#/$defs/Leaf"}},
            {"method": "POST", "path": "/api/v1/files", "request": {"bytes": True},
             "answer": None},
            {"method": "GET", "path": "/api/v1/files/<name>", "request": None,
             "answer": {"bytes": True}},
            {"method": "POST", "path": "/api/v1/samples/<name>/later", "request": None,
             "answer": None}]
        spoken = document(Feature("spoken", None, (), speaks=(Leaf,)))
        assert (set(spoken["$defs"]), spoken["x-routes"]) == ({"Leaf"}, [])
        text = written(feature)
        assert text.endswith("}\n")
        assert text == json.dumps(json.loads(text), indent=2, sort_keys=True) + "\n"


def _made(name: str, /, doc: str | None = "One.", frozen: bool = True, **hints):
    body = {"__annotations__": hints, "__module__": __name__}
    if doc is not None:
        body["__doc__"] = doc
    return dataclass(frozen=frozen)(type(name, (), body))


class TestWhatMayNotBeDeclared:
    @pytest.mark.parametrize("hint", [
        list, dict, bytes, list[str], tuple[str, int], Mapping[int, str], str | int,
        str | int | None, Literal[1, 2], object])
    def test_a_type_json_and_typescript_do_not_share(self, hint):
        with pytest.raises(ContractError):
            schema_of(_made("Odd", field=hint))

    def test_one_that_can_change_or_says_nothing(self):
        with pytest.raises(ContractError, match="not frozen"):
            schema_of(_made("Loose", frozen=False, name=str))
        with pytest.raises(ContractError, match="no docstring"):
            schema_of(_made("Silent", doc=None, name=str))

    def test_two_types_of_one_name(self):
        pair = _made("Pair", left=_made("Same", a=str), right=_made("Same", b=str))
        with pytest.raises(ContractError, match="two types are called Same"):
            schema_of(pair)

    @pytest.mark.parametrize("path", ["lines", "/", "/lines/", "/a//b", "/<>", "/a?b",
                                      "/<a", "/a%2Fb"])
    def test_a_path_that_is_none(self, path):
        with pytest.raises(ContractError, match="no path"):
            Route("GET", path)

    def test_a_route_that_is_none(self):
        with pytest.raises(ContractError, match="twice"):
            Route("GET", "/<a>/<a>")
        with pytest.raises(ContractError, match="GET or a POST"):
            Route("PUT", "/a")
        with pytest.raises(ContractError, match="takes no body"):
            Route("GET", "/a", request=Leaf)


class TestValues:
    def test_a_value_goes_out_and_comes_back(self):
        sent = json.loads(json.dumps(to_json(SAMPLE)))
        check(sent, schema_of(Sample))
        assert read(Sample, sent) == SAMPLE

    def test_a_whole_number_is_a_number(self):
        back = read(Sample, {**to_json(SAMPLE), "share": 1})
        assert back.share == 1.0 and isinstance(back.share, float)

    @pytest.mark.parametrize("change, said", [
        ({"name": 1}, "the value.name is no string"),
        ({"count": True}, "the value.count is no integer"),
        ({"count": 1.0}, "the value.count is no integer"),
        ({"share": float("nan")}, "the value.share is no number"),
        ({"share": True}, "the value.share is no number"),
        ({"open": 1}, "the value.open is no boolean"),
        ({"nothing": 0}, "the value.nothing is no null"),
        ({"note": 3}, "the value.note is no string"),
        ({"by_name": []}, "the value.by_name is no object"),
        ({"by_name": {"a": None}}, "by_name['a'] is no object"),
        ({"tree": {"kind": "table", "parts": []}}, "tree.kind is none of its choices"),
        ({"tree": {"kind": "text", "parts": {}}}, "tree.parts is no array"),
        ({"tree": {"kind": "text", "parts": [1]}}, "tree.parts[0] is no object"),
        ({"tree": {"kind": "text"}}, "tree has no parts"),
        ({"more": 1}, "a field that is not declared"),
    ])
    def test_what_is_not_declared_is_refused(self, change, said):
        with pytest.raises(Mismatch) as refused:
            read(Sample, {**to_json(SAMPLE), **change})
        assert said in str(refused.value)

    @pytest.mark.parametrize("schema", [
        {"type": "string", "pattern": "a"}, {"oneOf": []}, {"type": "date"}, {}])
    def test_a_schema_it_does_not_know_is_no_schema(self, schema):
        with pytest.raises(ValueError, match="no schema"):
            check("a", schema)

    @pytest.mark.parametrize("value", [object(), ["a"], {1: "a"}, b"a", Leaf])
    def test_what_the_contract_has_no_type_for_is_not_written(self, value):
        with pytest.raises(ContractError):
            to_json(value)


class TestTheFiles:
    def test_every_schema_kept_is_current(self):
        assert __main__.stale(__main__.DEFAULT) == [], (
            "run: python -m invariant.oracle.contract, then generate the app's types")

    def test_every_feature_has_a_name_of_its_own_and_something_to_say(self):
        ids = [feature.id for feature in FEATURES]
        assert len(set(ids)) == len(ids)
        assert all(feature.routes or feature.speaks for feature in FEATURES)
        assert [feature.id for feature in FEATURES if not feature.routes] == ["shared"]
        assert (API, BASE) == (1, "/api/v1")

    def test_it_writes_then_finds_them_current(self, tmp_path, capsys):
        folder = tmp_path / "contract"
        assert __main__.main(["--check", str(folder)]) == 1
        assert "meta.schema.json is missing" in capsys.readouterr().err
        assert __main__.main([str(folder)]) == 0
        assert "wrote meta.schema.json" in capsys.readouterr().out
        assert __main__.main(["--check", str(folder)]) == 0

    def test_it_says_which_is_out_of_date_or_nobodys(self, tmp_path, capsys):
        __main__.write(tmp_path)
        (tmp_path / "meta.schema.json").write_text("{}\n")
        (tmp_path / "gone.schema.json").write_text("{}\n")
        assert __main__.main(["--check", str(tmp_path)]) == 1
        said = capsys.readouterr().err
        assert "meta.schema.json is out of date" in said
        assert "gone.schema.json is declared by no feature" in said
        assert (tmp_path / "meta.schema.json").read_text() == "{}\n"

    def test_the_checkouts_folder_is_the_default(self, tmp_path, monkeypatch):
        (tmp_path / "pyproject.toml").write_text("")
        monkeypatch.setattr(__main__, "CHECKOUT", tmp_path)
        monkeypatch.setattr(__main__, "DEFAULT", tmp_path / "contract")
        assert __main__.main([]) == 0
        assert (tmp_path / "contract" / "meta.schema.json").is_file()

    def test_an_installed_package_is_told_to_name_one(self, tmp_path, monkeypatch, capsys):
        monkeypatch.setattr(__main__, "CHECKOUT", tmp_path)
        with pytest.raises(SystemExit):
            __main__.main([])
        assert "name the folder" in capsys.readouterr().err
