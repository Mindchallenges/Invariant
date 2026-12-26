"""ADR-045 increment 17: a setting is planned, allowed, written and committed."""

from __future__ import annotations

import pytest
import yaml
from settings_projects import TEXT, Yes, env, git, mac, make, place, text_of
from webauthn_fake import Authenticator

from invariant.cli.setting_facts import setting_facts
from invariant.core.accepted import CONFIRMED, FIRST
from invariant.core.errors import InvariantError
from invariant.core.home import user_config_path
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.settings_signed import confirmed_for, signed_for
from invariant.core.signing import Assertion, Signer
from invariant.core.signingstore import RulingLog, SigningHome
from invariant.domains.macsettings import MacSettings
from invariant.domains.settings import NOT_EVERYWHERE, NotAllowed, Settings, Wanted
from invariant.domains.settingsigned import BySignature
from invariant.domains.signing import RulingSigning

COVER, PUSH = "methodology.gates.coverage_min", "session.push"


@pytest.fixture
def billing(tmp_path):
    return make(tmp_path / "billing", "Billing")


@pytest.fixture
def website(tmp_path):
    return make(tmp_path / "website", "Website")


def change(key, value, *places, approval=None, use=None, **more):
    use = use or Settings()
    plan = use.plan(Wanted(key, value, **more), places)
    return plan, use.apply(plan, places, approval or Never())


class Never:
    def ask(self, plan, ready):
        raise AssertionError("nobody is asked for this")


class TestPlanning:
    def test_it_says_what_changes_and_writes_nothing(self, billing):
        plan = Settings().plan(Wanted(COVER, 80), [place(billing)])
        (step,) = plan.steps
        assert (step.was, step.becomes, step.was_says, step.becomes_says) == (85, 80, "85 %", "80 %")
        assert plan.locked and plan.warning is None and plan.refused is None
        assert plan.line == "Tests must cover: 85 % -> 80 %"
        assert step.after == TEXT.replace("85", "80") % "Billing"
        assert text_of(billing) == TEXT % "Billing" and git(billing, "status", "--porcelain") == ""

    def test_the_same_change_has_the_same_digest_and_no_other_has(self, billing):
        use, at = Settings(), [place(billing)]
        one = use.plan(Wanted(COVER, 80), at)
        assert use.plan(Wanted(COVER, 80), at).digest == one.digest
        (billing / MANIFEST_RELPATH).write_text("# x\n" + TEXT % "Billing", encoding="utf-8")
        others = [use.plan(Wanted(COVER, 80), at), use.plan(Wanted(COVER, 81), at)]
        assert len({one.digest, *(plan.digest for plan in others)}) == 3

    def test_several_projects(self, billing, website):
        (website / MANIFEST_RELPATH).write_text((TEXT % "Website").replace("85", "70"))
        plan = Settings().plan(Wanted(COVER, 80), [place(billing), place(website)])
        assert plan.was_says == NOT_EVERYWHERE and plan.becomes_says == "80 %"
        assert [step.locked for step in plan.steps] == [True, False]

    @pytest.mark.parametrize("key, value, said", [
        (COVER, 85, "It stands like this already."),
        (COVER, 300, "from 0 to 100"),
        ("version", 2, "This is only shown. Nobody sets it by hand."),
        ("records.docs", "store", "Its files move with it, so it is changed at the Mac."),
        ("paths.docs", "elsewhere", "Its files lie there. They are moved at the Mac."),
        ("enforcement.rules.docs.mandate_kept", "off",
         "Your documents are held to the strict form, so this stays on."),
        ("project.name", "Shop", "written on one line"),
    ])
    def test_what_cannot_be_changed_here_says_why(self, billing, key, value, said):
        plan = Settings().plan(Wanted(key, value), [place(billing)])
        assert said in plan.refused

    def test_files_that_were_moved_by_hand(self, billing):
        (billing / "elsewhere").mkdir()
        use, at = Settings(), [place(billing)]
        moved = use.plan(Wanted("paths.docs", "elsewhere", files_moved=True), at)
        assert moved.refused is None and moved.locked
        gone = use.plan(Wanted("paths.docs", "nowhere", files_moved=True), at)
        assert "nothing in the new place" in gone.refused


class TestWriting:
    def test_a_tighter_one_is_written_and_kept_and_nobody_is_asked(self, billing):
        _, done = change(COVER, 90, place(billing))
        assert done.ok and done.granted is None
        assert text_of(billing) == TEXT.replace("85", "90") % "Billing"
        assert git(billing, "log", "-1", "--format=%s") == "Settings: Tests must cover"
        assert git(billing, "status", "--porcelain") == ""
        assert git(billing, "show", "--stat", "--format=", "HEAD").count("|") == 1

    def test_line_ends_and_comments_stay(self, tmp_path):
        root = make(tmp_path / "w", "", (TEXT % "Billing").replace("\n", "\r\n"))
        change(COVER, 90, place(root))
        assert text_of(root) == (TEXT.replace("85", "90") % "Billing").replace("\n", "\r\n")

    def test_a_looser_one_is_written_with_the_yes_beside_it(self, billing):
        yes = Yes()
        plan, done = change(PUSH, True, place(billing), approval=yes)
        assert done.ok and [asked.digest for asked in yes.asked] == [plan.digest]
        held = Manifest.locate(billing).data["enforcement"]["rulings"]
        kept = {"by": "Ada", "date": "2026-01-02", "reason": "We talked about it.", "value": True}
        assert held == {"setting.session.push": kept}
        assert confirmed_for(held, PUSH, True) == kept and confirmed_for(held, PUSH, False) is None

    def test_the_way_back_takes_the_yes_out_again(self, billing):
        change(PUSH, True, place(billing), approval=Yes())
        _, done = change(PUSH, False, place(billing))
        assert done.ok and Manifest.locate(billing).data["enforcement"]["rulings"] == {}

    def test_nobody_allowed_it_so_nothing_is_written(self, billing):
        class No:
            def ask(self, plan, ready):
                raise NotAllowed("declined", "declined")

        with pytest.raises(NotAllowed):
            change(PUSH, True, place(billing), approval=No())
        assert text_of(billing) == TEXT % "Billing"

    def test_unset_lets_the_value_below_show_again(self, billing):
        change(COVER, None, place(billing), unset=True)
        assert Manifest.locate(billing).get(COVER) == 90 and "coverage_min" not in text_of(billing)

    def test_a_plan_that_is_not_true_any_more(self, billing):
        use, at = Settings(), [place(billing)]
        plan = use.plan(Wanted(COVER, 90), at)
        (billing / MANIFEST_RELPATH).write_text((TEXT % "Billing").replace("85", "60"))
        with pytest.raises(NotAllowed) as refused:
            use.apply(plan, at, Never())
        assert refused.value.kind == "moved" and "60" in text_of(billing)

    def test_one_that_changed_while_the_user_was_asked(self, billing):
        def meanwhile():
            (billing / MANIFEST_RELPATH).write_text((TEXT % "Billing").replace("85", "60"))

        with pytest.raises(NotAllowed) as refused:
            change(PUSH, True, place(billing), approval=Yes(meanwhile))
        assert refused.value.kind == "moved" and "push: false" in text_of(billing)

    def test_in_a_sessions_own_copy_nothing_is_committed(self, billing, tmp_path):
        git(billing, "worktree", "add", "-q", str(tmp_path / "copy"), "-b", "work")
        _, done = change(COVER, 90, place(tmp_path / "copy"))
        assert done.ok and "90" in text_of(tmp_path / "copy")
        assert git(tmp_path / "copy", "log", "-1", "--format=%s") == "start"
        # And a file somebody is still changing there is no reason to stop.
        assert change(COVER, 95, place(tmp_path / "copy"))[1].ok


class TestChecks:
    """A lowered check also keeps the ruling its load asks for."""

    CHECK = "enforcement.rules.test.all_pass"

    def test_a_lowered_one_loads_and_a_raised_one_leaves_nothing(self, billing):
        change(self.CHECK, "warn", place(billing), approval=Yes())
        held = Manifest.locate(billing)
        assert set(held.data["enforcement"]["rulings"]) == {"test.all_pass"} and not held.unruled
        change(self.CHECK, "off", place(billing), approval=Yes())
        assert set(Manifest.locate(billing).data["enforcement"]["rulings"]) == {"test.all_pass"}
        _, done = change(self.CHECK, "block", place(billing))
        assert done.ok and Manifest.locate(billing).data["enforcement"]["rulings"] == {}

    def test_the_profile(self, billing):
        plan, done = change("enforcement.profile", "loose", place(billing), approval=Yes())
        assert plan.warning and done.ok
        assert set(Manifest.locate(billing).data["enforcement"]["rulings"]) == {"profile"}
        assert change("enforcement.profile", "strict", place(billing))[1].ok

    def test_one_looser_than_a_strict_profile_and_no_looser_than_the_usual(self, billing):
        change("enforcement.profile", "strict", place(billing))
        key = "enforcement.rules.guidelines.mechanical_clean"
        change(key, "warn", place(billing), approval=Yes())
        assert set(Manifest.locate(billing).data["enforcement"]["rulings"]) == {f"setting.{key}"}


class TestBusy:
    def test_unsaved_changes_are_not_written_over(self, billing, website):
        path = website / MANIFEST_RELPATH
        path.write_text((TEXT % "Website") + "# mine\n", encoding="utf-8")
        yes = Yes()
        plan, done = change(PUSH, True, place(billing), place(website), approval=yes)
        assert plan.steps[1].left_out == "Its settings file has changes nobody has kept yet."
        assert [(s.name, s.ok, s.why) for s in done.steps] == [
            ("Billing", True, None), ("Website", False, plan.steps[1].left_out)]
        assert text_of(website) == (TEXT % "Website") + "# mine\n"

    def test_nowhere_to_write_asks_nobody(self, billing):
        (billing / ".git" / "MERGE_HEAD").write_text("x")
        _, done = change(PUSH, True, place(billing))
        assert not done.ok and "being written there right now" in done.steps[0].why

    def test_documents_somebody_has_say_whose_they_are(self, billing):
        def admit(paths):
            raise InvariantError("task 1a2b has the documents")

        at = place(billing, admit=admit)
        assert at.busy() == "task 1a2b has the documents" and place(billing).busy() is None

    def test_a_history_that_gives_no_answer(self, billing, monkeypatch):
        monkeypatch.setattr("invariant.core.git.under_way", lambda top: None)
        assert place(billing).busy() == "The project’s history cannot be read right now."

    def test_a_refused_commit_puts_everything_back(self, billing):
        hook = billing / ".git" / "hooks" / "pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\necho 'not on my watch' >&2\nexit 1\n")
        hook.chmod(0o755)
        _, done = change(COVER, 90, place(billing))
        assert not done.ok and "not on my watch" in done.steps[0].why
        assert text_of(billing) == TEXT % "Billing"
        # And nothing of it stays staged, or every later change would be refused.
        assert git(billing, "status", "--porcelain") == ""
        hook.unlink()
        assert change(COVER, 90, place(billing))[1].ok


@pytest.fixture
def passkey(tmp_path):
    """The oracle page with somebody who signs what it asks."""
    key, desk, clock = Authenticator(), SigningHome(tmp_path / "signing"), [1_764_500_000.0]

    class Page:
        signs = True
        signer = Signer("Ada", key.key_id, key.public_key, key.rp_id, "2026-01-02")

        def sleep(self, seconds):
            clock[0] += seconds
            for request in desk.open_requests(int(clock[0])) if self.signs else ():
                if desk.signature(request.id) is None:
                    desk.put_signature(
                        request.id, Assertion.from_dict(key.get(request.challenge())),
                        at=int(clock[0]))

        def approval(self, **more):
            return BySignature(RulingSigning(
                desk, [self.signer], lambda request: None, clock=lambda: clock[0],
                sleep=self.sleep, wait_seconds=20), **more)

        def requests(self):
            return desk.open_requests(int(clock[0]))

    return Page()


def records(root):
    raw = RulingLog(root / ".claude" / "signed-rulings.jsonl").records().by_id
    return [one for many in raw.values() for one in many]


class TestSigned:
    def test_the_record_is_kept_and_the_configuration_holds_only_the_value(self, billing, passkey):
        _, done = change(PUSH, True, place(billing), approval=passkey.approval())
        assert done.ok and text_of(billing) == (TEXT % "Billing").replace("false", "true")
        kept = git(billing, "show", "--name-only", "--format=", "HEAD").splitlines()
        assert sorted(kept) == [".claude/invariant.yaml", ".claude/signed-rulings.jsonl"]
        identity = place(billing).identity
        record, why = signed_for(records(billing), [passkey.signer], identity, PUSH, True)
        assert record.who == "Ada" and why is None
        assert signed_for(records(billing), [passkey.signer], identity, PUSH, False) == (None, None)
        assert signed_for(records(billing), [], identity, PUSH, True)[0] is None
        none, why = signed_for(records(billing), [passkey.signer], "shop", PUSH, True)
        assert none is None and "another project" in why

    def test_five_projects_one_signature_and_no_log_names_another(self, tmp_path, passkey):
        roots = [make(tmp_path / name, name) for name in (
            # Long enough not to turn up by chance in a signature's text.
            "billing-app", "website-app", "stock-app", "letters-app", "garden-app")]
        _, done = change(PUSH, True, *map(place, roots), approval=passkey.approval())
        assert [step.ok for step in done.steps] == [True] * 5
        assert len({records(root)[0]["id"] for root in roots}) == 1
        for root in roots:
            log = (root / ".claude" / "signed-rulings.jsonl").read_text()
            others = [place(other).identity for other in roots if other != root]
            assert not any(other in log for other in others)
            assert signed_for(records(root), [passkey.signer], place(root).identity, PUSH, True)[0]

    def test_the_request_says_the_warning_first_and_names_no_project(self, billing, passkey):
        passkey.signs = False
        with pytest.raises(NotAllowed) as waits:
            change(PUSH, True, place(billing), approval=passkey.approval())
        assert waits.value.kind == "waiting"
        (request,) = passkey.requests()
        assert request.plan["shown"] == [
            "WARNING: Work leaves this Mac before you have seen it.",
            "Send work to the internet by itself: Off -> On"]
        assert request.plan["payload"]["warning"].startswith("Work leaves")
        assert "billing" not in str(request.plan).lower()
        # The same change asked for again goes on with the same request.
        passkey.signs = True
        assert change(PUSH, True, place(billing), approval=passkey.approval())[1].ok
        assert passkey.requests() == []

    def test_a_project_that_became_busy_does_not_use_it_up(self, billing, passkey):
        approval = passkey.approval()
        plain = approval.flow.sleep

        def sleep(seconds):
            plain(seconds)
            (billing / ".git" / "MERGE_HEAD").write_text("x")

        approval.flow.sleep = sleep
        with pytest.raises(NotAllowed) as held:
            change(PUSH, True, place(billing), approval=approval)
        assert held.value.kind == "held" and "right now" in held.value.said
        (billing / ".git" / "MERGE_HEAD").unlink()
        assert change(PUSH, True, place(billing), approval=passkey.approval())[1].ok

    def test_a_lowered_check_names_its_record(self, billing, passkey):
        change("enforcement.rules.test.all_pass", "warn", place(billing),
               approval=passkey.approval())
        ruling = Manifest.locate(billing).data["enforcement"]["rulings"]["test.all_pass"]
        assert ruling["signed"] == records(billing)[0]["id"] and ruling["by"] == "Ada"

    def test_a_refused_commit_takes_the_record_back_too(self, billing, passkey):
        hook = billing / ".git" / "hooks" / "pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        _, done = change(PUSH, True, place(billing), approval=passkey.approval())
        assert not done.ok and records(billing) == [] and text_of(billing) == TEXT % "Billing"
        assert git(billing, "status", "--porcelain") == ""


class TestTheMac:
    CAP = "chain.machine_cap"

    @pytest.fixture
    def config(self):
        path = user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# mine\nversion: 1\nchain:\n  machine_cap: 3  # enough\n")
        return path

    @pytest.fixture
    def watch(self, config):
        return MacSettings(setting_facts, env())

    def test_its_own_key_is_changed_in_place(self, config, watch):
        plan, done = change(self.CAP, 2, mac())
        assert done.ok and plan.steps[0].name == "On this Mac"
        assert config.read_text() == (
            "# mine\nversion: 1\nchain:\n  machine_cap: 2  # enough\n")

    def test_what_the_user_allows_is_accepted_and_a_hand_edit_is_not(self, config, watch):
        watch.begin("2026-01-01")
        assert watch.ledger().accepted[self.CAP].how == FIRST and watch.problems() == []
        change(self.CAP, 5, mac(), approval=Yes())
        assert watch.ledger().accepted[self.CAP].how == CONFIRMED and watch.problems() == []
        config.write_text(config.read_text().replace("5", "9"))
        (one,) = watch.problems()
        assert one.says == ("Tasks at once on this Mac went from 5 to 9, and nobody confirmed it.")
        config.write_text("version: 1\n")
        assert watch.problems()[0].says.startswith("Tasks at once on this Mac went from 5 to No li")

    def test_what_stands_there_unasked_is_allowed_as_it_stands(self, config, watch):
        watch.begin("2026-01-01")
        config.write_text(config.read_text().replace("3", "9"))
        stood = config.read_bytes()
        yes = Yes()
        plan, done = change(self.CAP, 9, mac(), approval=yes)
        (step,) = plan.steps
        assert (step.was, step.becomes, plan.locked, len(yes.asked)) == (3, 9, True, 1)
        assert done.ok and config.read_bytes() == stood and watch.problems() == []
        kept = watch.ledger().accepted[self.CAP]
        assert (kept.value, kept.how, kept.by) == (9, CONFIRMED, "Ada")
        assert Settings().plan(Wanted(self.CAP, 9), [mac()]).refused == (
            "It stands like this already.")

    def test_a_smaller_step_than_the_unasked_one_needs_the_word_too(self, config, watch):
        watch.begin("2026-01-01")
        config.write_text(config.read_text().replace("3", "9"))
        plan, done = change(self.CAP, 5, mac(), approval=Yes())
        assert plan.steps[0].was == 3 and done.ok and watch.problems() == []
        config.write_text(config.read_text().replace("5", "9"))
        plan, done = change(self.CAP, 4, mac())
        assert not plan.locked and plan.steps[0].was == 9 and done.ok and watch.problems() == []

    def test_a_default_nobody_allowed(self, config, watch):
        watch.begin("2026-01-01")
        config.write_text(config.read_text() + "defaults: {session: {push: true}}\n")
        assert [one.key for one in watch.problems()] == [PUSH]
        _, done = change(PUSH, True, mac(defaults=True), approval=Yes())
        assert done.ok and watch.problems() == []

    def test_a_list_nobody_can_read_allows_nothing(self, config, watch):
        watch.begin("2026-01-01")
        watch.path.write_text("{")
        assert "cannot be read" in Settings().plan(Wanted(self.CAP, 9), [mac()]).refused

    def test_the_defaults_reach_every_project(self, config, watch, billing):
        watch.begin("2026-01-01")
        at = mac(defaults=True)
        _, done = change(PUSH, True, at, approval=Yes())
        assert done.ok and yaml.safe_load(config.read_text())["defaults"] == {
            "session": {"push": True}}
        assert watch.problems() == []
        config.write_text(config.read_text() + "  oracle: {chain: {failover: 7}}\n")
        assert [one.key for one in watch.problems()] == ["oracle.chain.failover"]
        # Taking a tight default out again lets the looser one below show.
        config.write_text("defaults: {oracle: {chain: {failover: 0}}}\n")
        watch.accept("oracle.chain.failover", 0, CONFIRMED, "Ada", "2026-01-02")
        config.write_text("version: 1\n")
        assert "oracle.chain.failover" in [one.key for one in watch.problems()]

    def test_the_list_is_the_owners_alone_and_never_half_read(self, watch):
        watch.begin("2026-01-01")
        assert watch.path.stat().st_mode & 0o077 == 0
        watch.path.write_text("{")
        from invariant.core.errors import ManifestError

        with pytest.raises(ManifestError):
            watch.problems()

    def test_before_watching_began_nothing_is_wrong(self, watch):
        assert watch.problems() == []
