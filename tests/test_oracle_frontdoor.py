"""What a browser gets before and beside the app (ADR-045 I27): the page of a device that is
not trusted, a plain message, the policy of both, the manifest, the icons and the worker.

What moved out of today's page is the same bytes: the digests here were taken from its code
before anything moved. The worker is not among them any more: it knows the two pages by where
they stand now (DEC_ADR_045_I27C), and ``test_oracle_web_push`` runs it. Who is served what is
``oracle/web``'s, and proven in ``test_oracle_web`` and ``test_oracle_parity_door``.
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import re
from urllib.parse import urljoin, urlsplit

import pytest
from app_words import old_words
from test_oracle_web import _pixel, _png

from invariant.oracle import frontdoor, panel, webpage

#: What today's code answered, each taken before the move.
BEFORE = {
    "manifest": "7dd44b83d189e50a384553075be59e3f854e6583bdf3cb8a69e6b52e2bdbc9b8",
    180: "23232f30763fa1fb2841b807f802fa161322573207da10c4ebc15aeb8c840651",
    192: "209f826dd2e60dbbd9988a50ea9bde20087c2dbdf8a106b6cd6f636f2e8720a9",
    512: "fddbc7b9eff115babeb305c4030cfaffc4280828576d9914bb151e1db7f9a764",
    # The pages without their style, of which only what they use came along.
    "message": "8fbe79d3a29a07e022da7dc28d5c250403aca022f0c2cc6f66b33bb98df4a181",
    "untrusted": "8ec9563bb4918ed98d2626af25bbe1d7e0837a24ce428488f54113d3fb264d1c",
    "refused": "1208200841e4b4d821c1a5b87eaec43c53d4c134aaaaac272e6f279ae690ebd4",
}
PAGES = {
    "message": frontdoor.message("n", "t <x>", "u & v"),
    "untrusted": frontdoor.not_trusted("n"),
    "refused": frontdoor.not_trusted("n", "A<B", warning="w & w", said="s"),
}


def digest(what: str | bytes) -> str:
    return hashlib.sha256(what.encode() if isinstance(what, str) else what).hexdigest()


def style_of(page: str) -> str:
    return re.search(r"<style[^>]*>(.*?)</style>", page, re.DOTALL)[1]


def unstyled(page: str) -> str:
    return re.sub(r"<style.*?</style>", "", page, flags=re.DOTALL)


def rules(style: str) -> list[str]:
    return [rule.strip() for rule in re.findall(r"[^{}]+\{[^{}]*\}", style)]


# -- the same bytes as before --------------------------------------------------------------


@pytest.mark.parametrize("what, now", [
    ("manifest", frontdoor.manifest()),
    *((size, frontdoor.icon(size)) for size in frontdoor.ICONS.values())])
def test_what_moved_is_the_same_bytes(what, now):
    assert digest(now) == BEFORE[what]


@pytest.mark.parametrize("name", PAGES)
def test_a_page_has_the_markup_it_had(name):
    assert digest(unstyled(PAGES[name])) == BEFORE[name]


def test_the_addresses_are_the_ones_a_home_screen_and_a_browser_hold():
    assert frontdoor.MANIFEST_PATH == "/manifest.webmanifest"
    assert frontdoor.WORKER_PATH == "/sw.js"
    assert frontdoor.APPLE_TOUCH_ICON == "/icon-180.png"
    assert frontdoor.ICONS == {"/icon-180.png": 180, "/icon-192.png": 192, "/icon-512.png": 512}


def test_both_pages_say_the_same_words():
    assert panel.WORDS["insecure"] == frontdoor.INSECURE
    assert panel.WORDS["app_name"] == frontdoor.APP_NAME
    assert panel.WORDS["app_short_name"] == frontdoor.APP_SHORT_NAME


# -- the two addresses that moved ----------------------------------------------------------------

HERE = "https://mac.example:7341"


class TestWhereAnOldAddressLeads:
    def test_the_old_page_has_an_address_of_its_own(self):
        assert frontdoor.OLD_PAGE == "/old"

    @pytest.mark.parametrize("path, query, to", [
        ("/app", "", "/"), ("/app/", "", "/"), ("/app", "a=1", "/?a=1"),
        ("/app/", "stop=a", "/?stop=a"), ("/app/task/", "", "/task/"), ("/app/task", "", "/task"),
        # The query goes along byte for byte: a key is encoded once and stays so.
        ("/app/task/", "key=a%2Fb&x=1", "/task/?key=a%2Fb&x=1"),
        ("/app/page/", "at=a+b%20c&&=", "/page/?at=a+b%20c&&="),
        ("/app/_next/static/chunks/%5B%5Bx%5D%5D.js", "", "/_next/static/chunks/%5B%5Bx%5D%5D.js"),
    ])
    def test_the_apps_old_address_leads_to_the_same_one_without_its_first_part(self, path, query, to):
        assert frontdoor.leads_to(path, query) == to

    @pytest.mark.parametrize("path", [
        "/app//evil.example", "/app/\\evil.example", "/app///evil.example/x", "/app/\\/evil.example",
        "/app//\\evil.example", "/app/\t/evil.example", "/app/\n\\evil.example",
        "/app//https://evil.example", "/app/https://evil.example"])
    def test_it_never_leads_to_another_origin(self, path):
        to = frontdoor.leads_to(path, "")
        assert re.match(r"/[^/\\\s]", to), to
        # As a browser reads it: a stroke either way round is one, and a blank within is none.
        read = re.sub(r"[\t\r\n]", "", to).replace("\\", "/")
        assert urlsplit(urljoin(HERE, read))[:2] == urlsplit(HERE)[:2]

    @pytest.mark.parametrize("query", [
        "open=detail&key=K%7Ct1", "open=reviews", "x=1&open=settings", "open="])
    def test_what_the_front_was_asked_to_open_is_the_old_pages(self, query):
        assert frontdoor.leads_to("/", query) == f"/old?{query}"

    @pytest.mark.parametrize("path, query", [
        ("/", ""), ("/", "stop=a"), ("/", "stop=open"), ("/", "opened=x"), ("/settings/", "open=x"),
        ("/old", "open=detail&key=x"), ("/old/", ""), ("/apple/", ""), ("/application", ""),
        ("/apps/task/", ""), ("/task/app/", ""), ("/api/v1/app", ""), ("", ""), ("/sw.js", "")])
    def test_every_other_address_is_where_it_was(self, path, query):
        assert frontdoor.leads_to(path, query) is None

    @pytest.mark.parametrize("path, query", [
        ("/app/app/x", "a=1"), ("/app/app/app", ""), ("/app/", "open=detail"), ("/app//app//x", "")])
    def test_whoever_follows_it_arrives(self, path, query):
        """Each step is shorter than the one before, or ends at the old page."""
        steps = 0
        while (to := frontdoor.leads_to(path, query)) is not None:
            path, _, query = to.partition("?")
            steps += 1
            assert steps < 4, to
        assert not path.startswith("/app")


# -- the pages -------------------------------------------------------------------------------


class TestThePages:
    def test_the_style_is_what_the_pages_use_each_rule_word_for_word_as_it_was(self):
        """Every selector's last tag, class or id is in the pages, and no rule of today's
        that finds something there was left behind."""
        everything = "".join(unstyled(page) for page in PAGES.values())
        tags = set(re.findall(r"<([a-z][a-z0-9]*)", everything))
        classes = set(" ".join(re.findall(r'class="([^"]*)"', everything)).split())
        ids = set(re.findall(r'\bid="([^"]*)"', everything))

        def finds(one: str) -> bool:
            """Whether every part of one selector is there."""
            if one in ("*", ":root"):
                return True
            if ":" in one.replace("::-webkit-details-marker", "") or "[" in one:
                return False
            parts = re.findall(r"[#.]?[\w-]+", one.partition("::")[0])
            return all(part[1:] in (classes if part[0] == "." else ids) if part[0] in ".#"
                       else part in tags for part in parts)

        def used(rule: str) -> bool:
            return any(finds(one.strip()) for one in rule.split("{")[0].split(","))

        today = rules(style_of(webpage.page("n", panel.WORDS)))
        ours = rules(style_of(PAGES["untrusted"]))
        assert ours == [rule for rule in today if used(rule)]
        assert len(ours) < len(today) / 4

    @pytest.mark.parametrize("name", PAGES)
    def test_a_page_has_no_script_and_asks_for_nothing(self, name):
        page = PAGES[name]
        assert "<script" not in page and "javascript:" not in page
        assert not re.findall(r'\b(?:src|href|on\w+)=', page) and "url(" not in page
        assert style_of(page) and '<style nonce="n">' in page

    def test_the_policy_lets_it_use_its_style_and_send_its_form_and_nothing_else(self):
        assert frontdoor.policy("N0") == (
            "default-src 'none'; style-src 'nonce-N0'; form-action 'self'; base-uri 'none'; "
            "frame-ancestors 'none'")

    def test_every_page_covers_the_screen_and_keeps_its_edges_free(self):
        for page in PAGES.values():
            assert "viewport-fit=cover" in page
            for side in ("top", "right", "bottom", "left"):
                assert f"env(safe-area-inset-{side})" in style_of(page)

    def test_a_device_that_is_not_trusted_reads_what_the_board_says(self):
        page = PAGES["untrusted"]
        for said in (
                "This device is not trusted yet",
                ("Until you add it, it sees nothing. On a device that is trusted, open Settings, "
                 "Trusted devices, and tap “Trust another device”."),
                "The code", "Trust this device",
                "No other device at hand? The Mac can make a code too.",
                "<summary>How, at the Mac</summary>", "invariant oracle web pair"):
            assert said in page
        assert 'class="refused"' not in page and 'id="insecure"' not in page
        assert '<form method="post" action="/pair">' in page and 'value=""' in page

    def test_a_link_fills_the_code_in_and_a_refusal_stands_over_the_field(self):
        page = frontdoor.not_trusted("n", code='AVR7Y"><b>', said="It <did> not work.")
        assert 'value="AVR7Y&quot;&gt;&lt;b&gt;"' in page
        assert page.index("It &lt;did&gt; not work.") < page.index("<form")

    def test_a_page_without_a_secure_connection_says_so_above_everything(self):
        page = frontdoor.not_trusted("n", warning=frontdoor.INSECURE)
        assert page.index(frontdoor.INSECURE) < page.index("Until you add it")

    def test_what_it_says_has_no_old_word(self):
        said = [frontdoor.INSECURE, frontdoor.CODE_REFUSED, frontdoor.CODE_FROM_ELSEWHERE,
                frontdoor.NOT_KEPT, *re.findall(r">([^<>]+)<", unstyled(PAGES["untrusted"]))]
        assert old_words(said) == []


def test_it_learns_nothing_of_who_asks_and_imports_nothing_of_the_oracle():
    tree = ast.parse(inspect.getsource(frontdoor))
    assert not [node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.level]
    named = {alias.name.partition(".")[0] for node in ast.walk(tree)
             if isinstance(node, (ast.Import, ast.ImportFrom))
             for alias in node.names} | {node.module for node in ast.walk(tree)
                                         if isinstance(node, ast.ImportFrom)}
    assert "invariant" not in named


# -- the icons -----------------------------------------------------------------------------


class TestTheIcons:
    @pytest.mark.parametrize("size", frontdoor.ICONS.values())
    def test_each_is_a_picture_of_its_size(self, size):
        assert _png(frontdoor.icon(size))[:2] == (size, size)

    def test_it_is_four_tiles_on_the_pages_ground(self):
        width, _, rows = _png(frontdoor.icon(512))
        ground, near, far = frontdoor.token("bg"), width * 37 // 100, width * 63 // 100
        assert _pixel(rows, 0, 0) == _pixel(rows, 511, 511) == _pixel(rows, 256, 256) == ground
        assert [_pixel(rows, x, y) for y in (near, far) for x in (near, far)] == [
            frontdoor.token(f"accent-{name}") for name in ("needs", "problem", "working", "idle")]

    def test_the_tiles_keep_inside_the_circle_a_launcher_may_cut(self):
        width, _, rows = _png(frontdoor.icon(192))
        ground, centre = frontdoor.token("bg"), width / 2
        for y in range(width):
            for x in range(width):
                if ((x + 0.5 - centre) ** 2 + (y + 0.5 - centre) ** 2) ** 0.5 > 0.4 * width:
                    assert _pixel(rows, x, y) == ground, (x, y)

    def test_there_is_no_other_size_and_no_colour_that_is_not_declared(self):
        with pytest.raises(ValueError, match="100"):
            frontdoor.icon(100)
        with pytest.raises(KeyError):
            frontdoor.token("no-such-colour")
