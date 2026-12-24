"""ADR-045 increment 17: who asks the Mac's watch, and which commands tell it
what they wrote themselves."""

from __future__ import annotations

from pathlib import Path

import pytest
from test_oracle_scan import make_project

from invariant.cli import main as cli_main
from invariant.cli.setting_wiring import mac_settings, unallowed, wrote_in_mac_file
from invariant.core.accepted import CONFIRMED
from invariant.core.home import user_config_path
from invariant.oracle import chainstep, chainview, panel

SAID = "Tasks at once on this Mac went from 3 to 9, and nobody confirmed it."
SIGNER = ("signing:\n  signers:\n  - {name: Ada, key_id: a, public_key: b, rp_id: c, "
          "added: '2026-01-02'}\n")


@pytest.fixture
def config():
    path = user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("version: 1\nchain:\n  machine_cap: 3\n")
    return path


def loosened(config: Path) -> None:
    assert unallowed() == []
    config.write_text(config.read_text().replace("3", "9"))


class TestWhoAsks:
    def test_the_chains_step_does(self, config, tmp_path):
        make_project(tmp_path, "Billing")
        step = cli_main._oracle_chain_step(cli_main._project_index(), None)
        loosened(config)
        assert step.unallowed() == [SAID]

    def test_a_hand_over_is_held_before_it_is_queued(self, config, tmp_path, monkeypatch):
        manifest = make_project(tmp_path, "Billing")
        monkeypatch.setattr(cli_main, "_oracle_plan_usage", lambda index: lambda: None)
        loosened(config)
        assert cli_main._hand_over_limits(manifest, "s1")["usage"].startswith(SAID)

    def test_the_landing_does(self, config, tmp_path, monkeypatch):
        manifest = make_project(tmp_path, "Billing")
        monkeypatch.chdir(manifest.root)
        context = cli_main.Context()
        loosened(config)
        for asked in (context.rule_context(), context.sessions):
            assert [one.says for one in asked.mac_settings()] == [SAID]
            assert asked.setting_facts(manifest) is not None


class TestWhatACommandWroteItself:
    def test_before_watching_began_nothing_is_kept(self, config):
        """The first look takes all that stands; a list with one key only would
        make everything else look changed."""
        wrote_in_mac_file("signing.signers", by="Ada")
        assert mac_settings().ledger() is None

    def test_after_it_the_command_is_the_users_yes(self, config):
        assert unallowed() == []
        config.write_text(config.read_text() + SIGNER)
        assert len(unallowed()) == 1
        wrote_in_mac_file("signing.signers", by="Ada")
        assert unallowed() == []
        kept = mac_settings().ledger().accepted["signing.signers"]
        assert (kept.how, kept.by) == (CONFIRMED, "Ada")

    def test_what_did_not_change_keeps_its_first_word(self, config):
        assert unallowed() == []
        before = mac_settings().ledger().accepted["chain.machine_cap"]
        wrote_in_mac_file("chain.machine_cap", by="Ada")
        assert mac_settings().ledger().accepted["chain.machine_cap"] == before

    def test_a_list_nobody_can_read_does_not_undo_the_command(self, config, capsys):
        assert unallowed() == []
        mac_settings().path.write_text("{")
        wrote_in_mac_file("signing.signers", by="Ada")
        assert "the list of accepted values cannot be read" in capsys.readouterr().err

    def test_a_signer_added_is_one(self, config):
        from invariant.core.home import signers_of

        class Signer:
            name, key_id, public_key, rp_id, added = "Ada", "a", "b", "c", "2026-01-02"

            def to_dict(self):
                return {k: getattr(self, k) for k in
                        ("name", "key_id", "public_key", "rp_id", "added")}

        assert unallowed() == []
        cli_main._signer_writer(Signer())
        assert [s.name for s in signers_of(cli_main_config())] == ["Ada"]
        assert unallowed() == []


def cli_main_config():
    from invariant.core.home import load_user_config

    return load_user_config()


def test_every_command_that_writes_the_mac_file_tells_the_watch():
    """A link, a passkey: the writers of ``core`` are called where the watch is told."""
    writers = ("link_repo(", "update_link(", "init_store(", "register_repos(", "unlink_repo(",
               "add_signer(", "revoke_signer(")
    source = Path(cli_main.__file__).parent
    for name in ("main.py", "migrate.py", "onboarding.py"):
        lines = (source / name).read_text().splitlines()
        for at, line in enumerate(lines):
            if (any(f"= {w}" in line for w in writers) and "dry_run=True" not in line
                    and "def " not in line):
                near = "\n".join(lines[at:at + 14])
                assert "wrote_in_mac_file(" in near, f"{name}:{at + 1} {line.strip()}"


def test_todays_page_says_whose_turn_it_is():
    words = panel._CHAIN_WORDS[(chainview.LIMIT_HELD, chainstep.UNALLOWED)]
    assert "Nothing is asked of you" not in panel._CHAIN[words.lead]
