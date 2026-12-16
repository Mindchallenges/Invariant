"""BUG_188: a file of a kind that cannot import has no references (DEC_ADR_012_B188).

The guards beside ``tests/test_bug_188_repro.py``. ``Adapter.can_import`` says
whether a kind of file can bring in another file's code, and the stack asks it
only when no adapter answered ``references``: one ``True`` leaves the file
unanswerable, else one ``False`` is an empty answer, else the file is of a kind
nobody knows and stays unanswerable.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from test_adr_032_imports_dart_ts import DART_LAYERS, TS_LAYERS, mechanical_clean, put
from test_adr_033_plugin_imports import ruleset_text
from test_bug_188_repro import PACKAGE, PLUGINS
from test_domains import git_project
from test_guidelines_baseline import BASELINE_REL
from test_guidelines_domain import RULESET_REL, write

from invariant.adapters import available, get_adapter
from invariant.adapters.base import IMPORTLESS_FILES, Adapter
from invariant.core.rules import (
    BaselineRefused,
    RuleContext,
    _references,
    _source_globs,
    plan_baseline,
)

RULE = "plugins.beta.imports-declared"

SHARED_DATA = [
    "levels.json", "icon.png", "photo.jpg", "photo.JPEG", "tone.ogg", "tone.mp3",
    "tone.wav", "clip.mp4", "face.ttf",
]
#: Kinds whose format, or whose tool, brings in another file.
CAN_REFERENCE = [
    "build.yaml", "ci.yml", "icon.svg", "site.css", "page.html", "run.sh",
    "notes.md", "CMakeLists.txt", "analysis_options.yaml",
]


def answer(root: Path, ecosystems: list[str], rel: str, text: str = ""):
    put(root, rel, text)
    return _references([get_adapter(e) for e in ecosystems], root / rel, Path(rel), root)


# -- the question -------------------------------------------------------------------------


class TestCanImport:
    @pytest.mark.parametrize("ecosystem", available())
    @pytest.mark.parametrize("name", SHARED_DATA)
    def test_every_adapter_knows_the_shared_data_kinds(self, ecosystem, name):
        assert get_adapter(ecosystem).can_import(Path("a") / name) is False

    @pytest.mark.parametrize("ecosystem", ["dart", "flutter"])
    @pytest.mark.parametrize(
        "name",
        ["pubspec.yaml", "l10n.yaml", "app_en.arb", "README.md", "CHANGELOG.md", "LICENSE"],
    )
    def test_dart_names_its_package_files(self, ecosystem, name):
        assert get_adapter(ecosystem).can_import(Path("pkg") / name) is False
        assert Adapter().can_import(Path("pkg") / name) is None

    @pytest.mark.parametrize("ecosystem", available())
    @pytest.mark.parametrize("name", [*CAN_REFERENCE, "a.unknown", "Makefile", "lib.so"])
    def test_a_kind_that_is_not_named_is_not_known(self, ecosystem, name):
        assert get_adapter(ecosystem).can_import(Path("a") / name) is None

    @pytest.mark.parametrize(
        ("ecosystem", "name"),
        [("python", "a.py"), ("dart", "a.dart"), ("node", "a.tsx"), ("swift", "A.swift")],
    )
    def test_a_source_file_can(self, ecosystem, name):
        assert get_adapter(ecosystem).can_import(Path(name)) is True

    @pytest.mark.parametrize(
        "name",
        ["package.json", "tsconfig.json", "tsconfig.build.json", "jsconfig.json",
         "babel.config.json", ".eslintrc.json"],
    )
    def test_node_takes_back_the_json_its_tools_load_code_through(self, name):
        assert get_adapter("node").can_import(Path("web") / name) is True

    def test_node_json_that_is_data_cannot(self):
        assert get_adapter("node").can_import(Path("web/locales/en.json")) is False

    def test_no_shared_kind_is_a_source_kind_of_any_adapter(self):
        """The two lists never disagree about a kind."""
        sources = _source_globs([get_adapter(e) for e in available()])
        assert not {glob.removeprefix("**/") for glob in sources} & IMPORTLESS_FILES


# -- the stack ------------------------------------------------------------------------------


class TestTheStack:
    @pytest.mark.parametrize("ecosystem", ["python", "dart", "node"])
    def test_a_data_file_is_an_empty_answer(self, tmp_path, ecosystem):
        assert answer(tmp_path, [ecosystem], "a/data.json", "{}") == []

    def test_an_unknown_kind_is_none(self, tmp_path):
        assert answer(tmp_path, ["flutter", "python"], "a/data.unknown") is None

    @pytest.mark.parametrize("stack", [["dart", "node"], ["node", "dart"]])
    def test_one_adapter_that_says_it_can_settles_it(self, tmp_path, stack):
        assert answer(tmp_path, stack, "web/tsconfig.json", "{}") is None
        assert answer(tmp_path, stack, "pkg/assets/levels.json", "{}") == []

    def test_a_stacked_claim_never_masks_an_owners_none(self, tmp_path):
        """An adapter that calls another's source kind importless is outvoted."""

        class Wrong(Adapter):
            importless_files = frozenset({"*.dart"})

        put(tmp_path, "lib/a.dart", "import 'gone.dart';\n")
        for stack in ([Wrong(), get_adapter("dart")], [get_adapter("dart"), Wrong()]):
            got = _references(stack, tmp_path / "lib/a.dart", Path("lib/a.dart"), tmp_path)
            assert got is None


# -- the gate -------------------------------------------------------------------------------


def package(root: Path, rel: str, text: str = ""):
    """``guidelines.mechanical_clean`` over one changed file of the plug-in."""
    write(root, RULESET_REL, ruleset_text(PLUGINS))
    put(root, "pubspec.yaml", "name: app\n")
    put(root, "packages/sdk/pubspec.yaml", "name: sdk\n")
    put(root, "packages/sdk/lib/sdk.dart", "class Plugin {}\n")
    put(root, "lib/host.dart", "class Host {}\n")
    put(root, f"{PACKAGE}/pubspec.yaml", "name: beta\n")
    put(root, f"{PACKAGE}/lib/beta.dart", "class Beta {}\n")
    put(root, f"{PACKAGE}/{rel}", text)
    return mechanical_clean(root, "flutter", [f"{PACKAGE}/{rel}"])


class TestTheDerivedPluginRule:
    def test_an_audio_file_passes(self, tmp_path):
        verdict = package(tmp_path / "proj", "assets/tone.ogg")
        assert verdict.ok, verdict.message

    @pytest.mark.parametrize(
        ("rel", "text"),
        [
            ("android/Main.kt", "import app.host.Host\n"),
            ("tool/gen.py", "import host\n"),
            ("assets/data.unknown", "x\n"),
            ("analysis_options.yaml", "include: ../../../analysis_options.yaml\n"),
            ("lib/broken.dart", "import 'package:app/gone.dart';\n"),
            ("lib/open.dart", "/* never closed\n"),
        ],
    )
    def test_a_file_that_can_import_and_was_not_read_is_unanswerable(
        self, tmp_path, rel, text
    ):
        verdict = package(tmp_path / "proj", rel, text)
        assert not verdict.ok
        assert f"{RULE} {PACKAGE}/{rel}: unanswerable" in verdict.message

    def test_an_undeclared_dart_import_is_still_a_new_finding(self, tmp_path):
        verdict = package(tmp_path / "proj", "lib/use.dart", "import 'package:app/host.dart';\n")
        assert not verdict.ok
        assert f"{RULE} {PACKAGE}/lib/use.dart:1 -> lib/host.dart" in verdict.message
        assert [f["finding"] for f in verdict.findings] == ["new"]


class TestTheDerivedLayerRule:
    def test_an_arb_file_in_a_layer_passes(self, tmp_path):
        root = tmp_path / "proj"
        write(root, RULESET_REL, DART_LAYERS)
        put(root, "pubspec.yaml", "name: app\n")
        put(root, "lib/domain/l10n/app_en.arb", "{}\n")
        verdict = mechanical_clean(root, "flutter", ["lib/domain/l10n/app_en.arb"])
        assert verdict.ok, verdict.message

    def test_node_locale_json_passes_and_its_tsconfig_does_not(self, tmp_path):
        root = tmp_path / "proj"
        write(root, RULESET_REL, TS_LAYERS)
        put(root, "src/domain/en.json", "{}\n")
        put(root, "src/domain/tsconfig.json", '{"extends": "../adapters/tsconfig.json"}\n')
        verdict = mechanical_clean(
            root, "node", ["src/domain/en.json", "src/domain/tsconfig.json"]
        )
        assert [c["path"] for f in verdict.findings for c in f["citations"]] == [
            "src/domain/tsconfig.json"
        ]


# -- the baseline ---------------------------------------------------------------------------


class TestTheBaseline:
    def record(self, root: Path, extra: dict[str, str]):
        write(root, RULESET_REL, ruleset_text(PLUGINS))
        write(root, BASELINE_REL, "")
        put(root, "pubspec.yaml", "name: app\n")
        put(root, "lib/host.dart", "class Host {}\n")
        put(root, f"{PACKAGE}/pubspec.yaml", "name: beta\n")
        put(root, f"{PACKAGE}/l10n.yaml", "arb-dir: lib/l10n\n")
        put(root, f"{PACKAGE}/lib/l10n/beta_en.arb", "{}\n")
        put(root, f"{PACKAGE}/assets/tone.ogg")
        put(root, f"{PACKAGE}/lib/beta.dart", "import 'package:app/host.dart';\n")
        for rel, text in extra.items():
            put(root, f"{PACKAGE}/{rel}", text)
        manifest = git_project(root, {
            "version": 1, "project": {"name": "demo", "ecosystems": ["flutter"]},
            "guidelines": {"ruleset": RULESET_REL, "baseline": BASELINE_REL},
        })
        return plan_baseline(
            RuleContext(manifest=manifest, cwd=root), mode="record", rules=(RULE,)
        )

    def test_it_records_over_files_that_cannot_import(self, tmp_path):
        plan = self.record(tmp_path / "proj", {})
        assert plan is not None
        assert [(e.rule, e.path) for e in plan.entries] == [(RULE, f"{PACKAGE}/lib/beta.dart")]

    def test_it_still_refuses_over_a_file_nobody_read(self, tmp_path):
        with pytest.raises(BaselineRefused, match=r"Main\.kt"):
            self.record(tmp_path / "proj", {"android/Main.kt": "import app.host.Host\n"})
