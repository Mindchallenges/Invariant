"""A task in the user's own words, and its place on the line said in words (ADR-045 I26C).

The record (``core/queue``), the label and the vetting (``core/plainwords``,
``domains/session.vet_text``), the place found under the line's lock (``domains/queue``), the first
prompt (``oracle/chain``) and ``queue add --brief-file`` as a person runs it.
"""

from __future__ import annotations

import io
import json
from types import SimpleNamespace

import pytest
import yaml
from test_idea_087_signed_model_entries import (  # noqa: F401 - fixtures used by name
    FakeModels,
    Phone,
    _domain,
    _record,
    auth,
    project,
    signer,
)

from invariant.cli import main as cli
from invariant.cli.main import main
from invariant.core import joining
from invariant.core import queue as record
from invariant.core.errors import GateFailure, StateError, UsageError
from invariant.core.manifest import DEFAULT_CHAIN_PROMPT, Manifest
from invariant.core.privacy import EXEMPTION_MARKER
from invariant.core.signingstore import signing_home
from invariant.core.store import JsonStore
from invariant.domains.session import vet_line, vet_text
from invariant.oracle import chain, titles

WORDS = "Send the invoice again. It went to the old address.\n\n  - and say sorry\n\ttwice"
LABEL = "Send the invoice again"


@pytest.fixture
def models():
    return FakeModels(record=_record)


@pytest.fixture
def domain(project, models):  # noqa: F811
    return _domain(project, models)


def ran(capsys, *argv) -> tuple[int, dict]:
    capsys.readouterr()
    code = main([*argv, "--json"])
    out = capsys.readouterr().out
    return code, json.loads(out) if out.strip() else {}


def line(root) -> record.Queue:
    return record.read_queue(record.queue_path(Manifest.locate(root)))


def refs(domain) -> list[str]:
    return [e.ref for e in domain.list().entries]


def edited(root, change) -> None:
    manifest = Manifest.locate(root)
    with record.editing(lambda: record.queue_path(manifest),
                        JsonStore(manifest.state_root)) as queue:
        change(queue)


@pytest.fixture
def written(tmp_path):
    def file(text: str) -> str:
        path = tmp_path / "words.txt"
        path.write_bytes(text.encode("utf-8"))
        return str(path)

    return file


# -- the record --------------------------------------------------------------------------


class TestTheRecord:
    def test_what_is_new_round_trips_and_is_left_out_unset(self, tmp_path):
        queue = record.Queue()
        queue.add("a", added_by="user", brief=WORDS, words=True, methodology="chore",
                  confirmed={"by": "Ada"})
        queue.add("b", added_by="user")
        path = tmp_path / "queue.json"
        record.write_queue(path, queue)
        first, second = json.loads(path.read_text())["entries"]
        assert (first["words"], first["methodology"], first["confirmed"], first["brief"]) == (
            True, "chore", {"by": "Ada"}, WORDS)
        assert second == {"id": "Q2", "ref": "b", "added_by": "user", "state": "queued"}
        assert record.read_queue(path).entries[0].brief == WORDS

    def test_a_line_of_before_is_written_back_as_it_was(self, tmp_path):
        path, again = tmp_path / "queue.json", tmp_path / "again.json"
        before = record.Queue()
        before.add("a", added_by="user", brief="do it", model="opus", effort="low",
                   signed={"by": "Ada"})
        before.add("b", added_by="s1", waits_on=["Q1"])
        record.write_queue(path, before)
        record.write_queue(again, record.read_queue(path))
        assert again.read_bytes() == path.read_bytes()
        assert not {"words", "methodology", "confirmed"} & set(
            json.loads(path.read_text())["entries"][0])

    @pytest.mark.parametrize("key, value", [
        ("methodology", 3), ("methodology", ""), ("methodology", "two words"), ("words", "yes")])
    def test_what_does_not_read_is_refused(self, key, value):
        with pytest.raises(StateError, match=key):
            record.parse({"version": 1, "entries": [{"id": "Q1", "ref": "a", key: value}]})


# -- the words ------------------------------------------------------------------------------


class TestTheWords:
    def test_line_breaks_are_kept_and_the_rest_of_the_check_is_one(self, project):  # noqa: F811
        manifest = Manifest.locate(project)
        how = {"noun": "task", "refused": "it is not queued", "again": "queue it again"}
        assert vet_text(manifest, f"  {WORDS}\n", **how) == WORDS
        with pytest.raises(UsageError, match="one line"):
            vet_line(manifest, "a\nb", one_line="it is one line", **how)
        for check in (lambda text: vet_text(manifest, text, **how),
                      lambda text: vet_line(manifest, text, one_line="", **how)):
            with pytest.raises(UsageError, match="empty"):
                check("  \n ")
            with pytest.raises(UsageError, match="2001"):
                check("x" * 2001)
            assert check("x" * 2000) == "x" * 2000
            with pytest.raises(GateFailure, match="marker"):
                check(f"take this {EXEMPTION_MARKER}")
            with pytest.raises(GateFailure, match="personal or operational"):
                check("write to someone.private@" + "a-real-mailbox.org")

    def test_they_are_kept_letter_for_letter_and_their_first_sentence_is_the_label(self, domain):
        entry = domain.add(None, words=f"\n{WORDS}  ")
        assert (entry.ref, entry.brief, entry.words, entry.added_by) == (LABEL, WORDS, True, "user")
        assert domain.list().find("Q1").brief == WORDS

    def test_a_label_an_open_task_has_gets_a_number(self, domain):
        for more in ("", " Now.", " Please."):
            domain.add(None, words=f"{LABEL}.{more}")
        assert refs(domain) == [LABEL, f"{LABEL} 2", f"{LABEL} 3"]
        domain.done("Q1", "it is over")
        assert domain.add(None, words=f"{LABEL}. Once more.").ref == LABEL

    def test_a_long_one_keeps_its_number_in_every_list(self, domain):
        long = "Look " + "at the slow report " * 8
        first, second = (domain.add(None, words=long + more) for more in ("one", "two"))
        assert len(first.ref) <= 80 and first.ref.endswith("…")
        assert len(second.ref) <= 80 and second.ref.endswith("… 2")
        assert titles.short(second.ref) == second.ref

    @pytest.mark.parametrize("words", [
        "Mend src/app/main.py today.", "Finish BUG_12.", "Run git push for me.", "BUG_12",
        "?!", "…", "Use --force."])
    def test_words_that_name_a_file_a_command_or_an_id_give_no_label(self, domain, words):
        assert domain.add(None, words=words).ref == "A task of your own"
        assert domain.add(None, words=f"{words}\nAgain.").ref == "A task of your own 2"

    @pytest.mark.parametrize(("words", "name"), [
        ("1. Send the invoice.\n2. Tell Ada.", "Send the invoice"),
        ("12) Send the invoice", "Send the invoice"), ("- Send the invoice", "Send the invoice"),
        ("* Send it. Then rest.", "Send it"), ("• Send it", "Send it"),
        ("1.5 hours are too long.", "1.5 hours are too long"), ("-5 degrees", "-5 degrees")])
    def test_the_mark_of_a_list_is_no_name(self, domain, words, name):
        entry = domain.add(None, words=words)
        assert (entry.ref, entry.brief) == (name, words)

    def test_what_it_will_be_called_is_known_before(self, project, models):  # noqa: F811
        """The page shows it, and the line then has it."""
        config = Manifest.locate(project).path
        held = yaml.safe_load(config.read_text())
        held.setdefault("items", {})["id_prefix"] = "shop."
        config.write_text(yaml.safe_dump(held))
        domain = _domain(project, models)
        said = []
        for words in (WORDS, f"{LABEL}. Now.", "Mend src/app/main.py.",
                      "shop.IDEA_invoice-again", "Sort your notes.", "Q7"):
            before = domain.path.read_bytes() if domain.path.exists() else None
            called = domain.called(f" {words}\n")
            assert (domain.path.read_bytes() if domain.path.exists() else None) == before
            assert domain.add(None, words=words).ref == called
            said.append(called)
        assert said == [LABEL, f"{LABEL} 2", "A task of your own", "A task of your own 2",
                        "Sort your notes 2", "A task of your own 3"]

    def test_the_sorting_of_notes_is_never_taken_for_one(self, domain):
        """The oracle finds its own task by its name."""
        assert domain.add(None, words="Sort your notes.").ref == "Sort your notes 2"
        assert domain.sort_notes("Sort them ({entry}).").id == "Q2"

    def test_the_very_same_words_are_refused_while_they_are_there(self, domain):
        domain.add(None, words=WORDS)
        with pytest.raises(UsageError, match="word for word"):
            domain.add(None, words=f" {WORDS}\n")
        domain.begin("Q1", LABEL)
        with pytest.raises(UsageError, match="Q1"):
            domain.add(None, words=WORDS)
        domain.fail("Q1", "it broke")
        assert domain.add(None, words=WORDS).ref == LABEL

    def test_a_name_beside_them_is_taken_as_it_is(self, domain):
        assert domain.add("invoice", words=WORDS).ref == "invoice"
        with pytest.raises(UsageError, match="already on the queue"):
            domain.add("invoice", words="Something else.")

    @pytest.mark.parametrize("given", [{}, {"brief": "one"}, {"words": WORDS, "brief": "one"}])
    def test_words_or_a_name_and_never_two_first_prompts(self, domain, given):
        with pytest.raises(UsageError):
            domain.add(None, **given)
        assert domain.list().entries == []


# -- the place --------------------------------------------------------------------------------


class TestThePlace:
    def _started(self, domain, entry: str) -> None:
        with domain._editing("test") as queue:
            queue.mark(entry, "started", session=f"s-{entry}")

    def test_next_on_an_empty_line_and_with_nothing_to_come(self, domain):
        domain.add(None, words="One.", next_up=True)
        self._started(domain, "Q1")
        domain.add(None, words="Two.", next_up=True)
        assert refs(domain) == ["One", "Two"]

    def test_next_is_before_the_first_that_waits_and_behind_what_is_under_way(self, domain):
        for ref in ("a", "b", "c"):
            domain.add(ref)
        domain.add(None, words="Before.", next_up=True)
        assert refs(domain) == ["Before", "a", "b", "c"]
        self._started(domain, "Q4")
        self._started(domain, "Q1")
        entry = domain.add(None, words="Then this.", next_up=True)
        assert refs(domain) == ["Before", "a", "Then this", "b", "c"]
        assert entry.placed is None and entry.waits_on is None

    def test_next_is_before_the_sorting_of_notes_too(self, domain):
        domain.add("a")
        domain.sort_notes("Sort them ({entry}).")
        domain.add(None, words="Now.", next_up=True)
        assert refs(domain) == ["Now", "Sort your notes", "a"]

    def test_the_end_is_the_end(self, domain):
        domain.add("a")
        domain.add(None, words="Last.")
        assert refs(domain) == ["a", "Last"]

    def test_after_one_stands_behind_it_and_waits_for_it(self, domain):
        for ref in ("a", "b"):
            domain.add(ref)
        self._started(domain, "Q1")
        first = domain.add(None, words="Behind a.", after="Q1")
        second = domain.add(None, words="Behind b.", after="Q2", waits_on=["Q1"])
        assert refs(domain) == ["a", "Behind a", "b", "Behind b"]
        assert (first.waits_on, second.waits_on) == (["Q1"], ["Q2", "Q1"])

    def test_after_one_that_waits_on_others(self, domain):
        domain.add("a")
        domain.add("b", waits_on=["Q1"])
        assert domain.add(None, words="Then.", after="Q2").waits_on == ["Q2"]

    @pytest.mark.parametrize("state", ["done", "failed", "gone"])
    def test_after_one_that_is_over_or_gone_is_refused(self, domain, state):
        domain.add("a")
        if state == "gone":
            domain.remove("Q1")
        else:
            domain.mark("Q1", state)
        before = domain.path.read_bytes()
        with pytest.raises(UsageError, match="Q1"):
            domain.add(None, words="Then.", after="Q1")
        assert domain.path.read_bytes() == before

    @pytest.mark.parametrize("two", [
        {"at": 1, "next_up": True}, {"next_up": True, "after": "Q1"}, {"at": 1, "after": "Q1"}])
    def test_two_places_are_refused(self, domain, two):
        domain.add("a")
        with pytest.raises(UsageError, match="one place"):
            domain.add(None, words="Then.", **two)
        assert refs(domain) == ["a"]

    def test_a_session_names_a_place_too_and_is_not_ranked_then(self, domain):
        domain.add("a")
        entry = domain.add("mine", added_by="s1", priority="low", next_up=True)
        assert (refs(domain), entry.placed) == (["mine", "a"], None)
        assert entry.rank == {"tier": None, "priority": "low"}


# -- what is signed ----------------------------------------------------------------------------


class TestWhatIsSigned:
    def test_it_names_the_words_and_the_place(self, domain, models):
        domain.add("The new report", brief="Write it")
        models.record = lambda plan: _record(plan, request=f"abcdef01234{len(models.signed)}")
        for more in ({"next_up": True}, {"after": "Q1"}, {}):
            domain.add(None, words=f"{WORDS} {more}", model="fable", **more)
        asked = [plan.payload for plan, _by in models.signed]
        assert [a["place"] for a in asked] == ["next", "after Q1", "end"]
        assert all(a["words"] is True and a["brief"].startswith(WORDS) for a in asked)
        shown = models.signed[1][0].shown
        assert not any("\n" in text for text in shown)
        assert "  brief: Send the invoice again. It went to the old address." in shown
        assert "      - and say sorry" in shown and "  behind Q1 The new report" in shown

    def test_what_was_asked_before_is_asked_the_same(self, domain, models):
        domain.add("work", model="fable", brief="do it")
        assert not {"place", "words", "methodology"} & set(models.signed[0][0].payload)

    def test_the_entry_is_held_to_the_words_that_were_signed(self, domain, models):
        domain.add(None, words=WORDS, model="fable")
        assert domain.launch_model("Q1").model == "fable"
        with domain._editing("test") as queue:
            queue.find("Q1").brief = "Something else."
        assert "another brief" in domain.launch_model("Q1").note

    def test_another_model_for_it_signs_that_they_are_the_users(self, domain, models):
        domain.add(None, words=WORDS)
        domain.set_model("Q1", "fable")
        assert models.signed[0][0].payload["words"] is True
        assert domain.launch_model("Q1").model == "fable"

    @pytest.mark.parametrize("meanwhile, says", [
        (lambda q: q.mark("Q1", "done"), "Q1"),
        (lambda q: q.remove("Q1"), "Q1"),
        (lambda q: q.add(LABEL, added_by="user"), "already on the queue"),
        (lambda q: q.add("x", added_by="user", brief=WORDS), "word for word")])
    def test_a_signature_is_not_spent_for_nothing(
            self, project, auth, signer, written, monkeypatch, capsys,  # noqa: F811
            meanwhile, says):
        phone = Phone(auth, monkeypatch)
        ran(capsys, "queue", "add", "The new report")
        sign = phone.sign_open

        def and_the_line_moves() -> None:
            sign()
            edited(project, meanwhile)

        phone.sign_open = and_the_line_moves
        code, told = ran(capsys, "queue", "add", "--brief-file", written(WORDS), "--after", "Q1",
                         "--model", "fable")
        assert (code, told["written"]) == (1, False) and says in told["refused"]
        assert signing_home().signature(told["request"]) is not None
        (request,) = signing_home().open_requests(int(phone.now))    # asked still, so not spent
        assert request.id == told["request"]
        assert not any(e.words for e in line(project).entries)

    def test_next_is_next_as_the_line_is_once_it_is_signed(
            self, project, auth, signer, written, monkeypatch, capsys):  # noqa: F811
        phone = Phone(auth, monkeypatch)
        ran(capsys, "queue", "add", "a")
        sign = phone.sign_open

        def and_one_starts() -> None:
            sign()
            edited(project, lambda q: q.mark("Q1", "started"))

        phone.sign_open = and_one_starts
        code, told = ran(capsys, "queue", "add", "--brief-file", written(WORDS), "--next",
                         "--model", "fable")
        assert (code, told["written"]) == (0, True)
        assert [e.ref for e in line(project).entries] == ["a", LABEL]


# -- the first prompt -----------------------------------------------------------------------------


class TestTheFirstPrompt:
    def _of(self, domain, entry: str, **more) -> str:
        found = chain.entry_candidate(domain.list().find(entry))
        return chain.render_prompt(chain.ChainSettings(), chain.replace(found, **more))

    def test_it_begins_as_every_task_does_and_ends_with_the_words(self, domain):
        domain.add(None, words=WORDS)
        begun = DEFAULT_CHAIN_PROMPT.format(ref=LABEL, title=LABEL, entry="Q1")
        assert self._of(domain, "Q1") == f"{begun}\n\n{chain.OWN_WORDS}\n{WORDS}"
        assert chain.OWN_WORDS == "What your user asks for, in their own words:"

    def test_what_the_chain_adds_stands_before_them(self, domain):
        """So nothing is read into the user's words."""
        domain.add(None, words=WORDS, parts=["a.py"])
        domain.add("other", parts=["a.py"])
        with domain._editing("test") as queue:
            joining.join(queue, ["Q1", "Q2"])
        prompt = self._of(domain, "Q1", note="Started out of rank: Q9 waits.", looks=True)
        assert prompt.endswith(f"Q9 waits.\n\n{chain.OWN_WORDS}\n{WORDS}")
        assert prompt.startswith("Several tasks") and "Q2 other" in prompt

    def test_a_brief_goes_as_it_is(self, domain):
        domain.add("work", brief="Do it {so}.")
        assert self._of(domain, "Q1") == "Do it {so}."

    def test_a_retry_is_told_the_same(self, domain):
        domain.add(None, words=WORDS)
        domain.fail("Q1", "it broke")
        again = domain.retry("Q1")
        assert (again.words, again.brief) == (True, WORDS)
        assert self._of(domain, again.id).endswith(WORDS)
        domain.fail(again.id, "once more")
        by_hand = domain.add(LABEL, retry_of=again.id)
        assert (by_hand.words, by_hand.brief) == (True, WORDS)
        domain.fail(by_hand.id, "and again")
        assert domain.add(LABEL, retry_of=by_hand.id, brief="do it").words is None


# -- the command --------------------------------------------------------------------------------


class TestTheCommand:
    def test_the_file_is_read_and_the_words_are_in_no_other_place(
            self, project, written, capsys):  # noqa: F811
        code, told = ran(capsys, "queue", "add", "--brief-file", written(WORDS))
        assert (code, told["written"]) == (0, True)
        assert (told["entry"]["ref"], told["entry"]["brief"], told["entry"]["words"]) == (
            LABEL, WORDS, True)

    def test_line_ends_of_another_system_stay(self, project, written, capsys):  # noqa: F811
        assert ran(capsys, "queue", "add", "--brief-file", written("One.\r\nTwo."))[1][
            "entry"]["brief"] == "One.\r\nTwo."

    def test_a_dash_is_what_is_typed_into_it(self, project, monkeypatch, capsys):  # noqa: F811
        monkeypatch.setattr("sys.stdin", SimpleNamespace(
            buffer=io.BytesIO(WORDS.encode()), isatty=lambda: False))
        assert ran(capsys, "queue", "add", "--brief-file", "-")[1]["entry"]["brief"] == WORDS

    def test_it_is_read_before_anything_waits(
            self, project, auth, signer, written, monkeypatch, capsys, tmp_path):  # noqa: F811
        """A start of Oracle deletes it while the signature may still be asked."""
        phone = Phone(auth, monkeypatch)
        path, sign = written(WORDS), phone.sign_open

        def and_oracle_starts() -> None:
            (tmp_path / "words.txt").unlink(missing_ok=True)
            sign()

        phone.sign_open = and_oracle_starts
        code, told = ran(capsys, "queue", "add", "--brief-file", path, "--model", "fable",
                         "--effort", "low", "--sign", "--by", "owner")
        assert (code, told["entry"]["brief"], told["entry"]["signed"]["by"]) == (0, WORDS, "owner")

    @pytest.mark.parametrize("argv", [
        (), ("--brief", "x"), ("--brief-file", "{file}", "--brief", "x"),
        ("--brief-file", "{file}.gone"), ("--brief-file", "{file}", "--at", "1", "--next"),
        ("--brief-file", "{file}", "--next", "--after", "Q1"),
        ("--brief-file", "{file}", "--after", "Q9")])
    def test_what_does_not_go_together_is_refused(
            self, project, written, capsys, argv):  # noqa: F811
        path = written(WORDS)
        assert main(["queue", "add", *(a.replace("{file}", path) for a in argv)]) == 2
        assert line(project).entries == [] and "Traceback" not in capsys.readouterr().err

    def test_a_file_that_is_no_text_is_refused(self, project, tmp_path, capsys):  # noqa: F811
        path = tmp_path / "picture"
        path.write_bytes(b"\xff\xfe\x00")
        assert main(["queue", "add", "--brief-file", str(path)]) == 2

    def test_a_character_that_is_none_is_refused(self, project, written, capsys):  # noqa: F811
        """No program can be started with it."""
        assert main(["queue", "add", "--brief-file", written("Send\0it.")]) == 2
        assert line(project).entries == []

    def test_private_words_are_refused_and_not_repeated(
            self, project, written, capsys):  # noqa: F811
        secret = "someone.private@" + "a-real-mailbox.org"
        assert main(["queue", "add", "--brief-file", written(f"Write to {secret}.")]) == 1
        said = capsys.readouterr()
        assert secret not in said.out + said.err and line(project).entries == []

    def test_every_list_shows_their_first_line(self, project, written, capsys):  # noqa: F811
        ran(capsys, "queue", "add", "a")
        capsys.readouterr()
        assert main(["queue", "add", "--brief-file", written(WORDS), "--next"]) == 0
        said = capsys.readouterr().out
        assert f"queued Q2: {LABEL} (next, position 1)" in said
        assert "brief: Send the invoice again. It went to the old address. …\n" in said
        assert "say sorry" not in said
        assert main(["queue", "add", "b", "--after", "Q1"]) == 0
        assert "(behind Q1, position 3)" in capsys.readouterr().out

    def test_its_notice_goes_by_its_label(self, project, written, capsys):  # noqa: F811
        ran(capsys, "queue", "add", "--brief-file", written(WORDS))
        assert cli._entry_title(project, "Q1") == LABEL
