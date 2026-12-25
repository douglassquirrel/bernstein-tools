"""quartermaster's load word on podium's strip and on Fuel and server (PLAN.md, Request 145): one of four words from a small file read at each refresh,
with what it means, since when and a note in the hover. Every file and note is invented."""

import os
import re
from html import unescape

import pytest
from test_podium_now import NOW, TOKEN, alive

from bernstein import nowpage, podium

FILE = "# a comment\nWORD={}\nSINCE=2026-10-18T03:40Z\nNOTE={}\n"
MEANS = {"RAISE LOAD": "start more work", "HOLD LOAD": "start a new job only when one ends", "REDUCE LOAD": "start nothing new",
         "SHED LOAD": "pause the least important work"}


@pytest.fixture
def panel(tmp_path):
    return podium.Panel("/x/conduct", {}, lambda: NOW, str(tmp_path / "podium.log"), load_path=str(tmp_path / "load.conf"))


def kept(panel, text):
    with open(panel.load_path, "w", encoding="utf-8") as f:
        f.write(text)
    return panel


def shown(html):
    """(the word as it stands, its hover, its class) of the load word in a page; its name for a screen reader is the hover's."""
    (found,) = re.findall(r'<p class="load ([a-z-]+)" role="img" aria-label="([^"]*)" title="([^"]*)">([^<]*)</p>', html)
    assert found[1] == found[2]
    return unescape(found[3]), unescape(found[2]), found[0]


def strip(panel, **more):
    return nowpage.strip_view([alive("soups-tools")], NOW, token=TOKEN, load=panel.load_word(), **more)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("word", MEANS)
def test_each_word_stands_as_it_is_with_its_meaning_since_when_and_the_note_in_the_hover(panel, word):
    kept(panel, FILE.format(word, "two jobs run"))
    assert shown(strip(panel)) == (word, f"{word}: {MEANS[word]}. Since 03:40Z on 18 October 2026. two jobs run.", "load-" + word.split()[0].lower())


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_empty_note_leaves_nothing_behind_and_one_that_ends_in_a_stop_has_no_second(panel):
    assert shown(strip(kept(panel, FILE.format("HOLD LOAD", ""))))[1].endswith("Since 03:40Z on 18 October 2026.")
    assert shown(strip(kept(panel, FILE.format("HOLD LOAD", "A film."))))[1].endswith("2026. A film.")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_word_changed_in_the_file_is_the_new_one_at_the_next_look(panel):
    assert shown(strip(kept(panel, FILE.format("RAISE LOAD", ""))))[0] == "RAISE LOAD"
    assert shown(strip(kept(panel, FILE.format("SHED LOAD", ""))))[0] == "SHED LOAD"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize(("text", "why"), [
    (None, "the load word's file could not be read (No such file or directory)"), ("", "its file has no WORD"), (FILE.format("", "x"), "its file has no WORD"),
    (FILE.format("GO", ""), '"GO" is not one of the four'), (FILE.format("raise load", ""), '"raise load" is not one of the four'),
    ("WORD=RAISE LOAD\nWORD=SHED LOAD\n", "its file has two WORD lines")])
def test_no_file_no_word_and_a_word_that_is_none_of_the_four_are_no_load_word_and_why(panel, text, why):
    if text is not None:
        kept(panel, text)
    html = strip(panel)
    assert shown(html) == ("no load word", f"no load word: {why}.", "load-none") and "soups-tools" in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("since", ["", "lately"])
def test_a_time_that_cannot_be_read_is_said_not_to_be_known(panel, since):
    kept(panel, f"WORD=HOLD LOAD\nSINCE={since}\n")
    assert shown(strip(panel))[1] == "HOLD LOAD: start a new job only when one ends. Since when is not known."


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_the_file_says_is_text_never_markup(panel):
    html = strip(kept(panel, FILE.format("RAISE LOAD", '<b>x</b> "y"')))
    assert "<b>x" not in html and '<b>x</b> "y"' in shown(html)[1]
    html = strip(kept(panel, FILE.format("<i>", "")))
    assert "<i>" not in html and shown(html)[0] == "no load word"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_it_stands_first_on_the_strip_above_podiums_own_lines_and_with_an_error_too(panel):
    kept(panel, FILE.format("RAISE LOAD", ""))
    for html in (strip(panel), strip(panel, error="conduct status failed (exit 4)")):
        assert html.startswith('<p class="load ') and html.index("data-fuel-end") < html.index('class="strip"')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_file_set_nothing_is_said_of_it(tmp_path):
    panel = podium.Panel("/x/conduct", {}, lambda: NOW, str(tmp_path / "podium.log"))
    assert panel.load_word() is None and 'class="load' not in strip(panel)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize(("where", "there"), [("/&strip=1", True), ("/fuel", True), ("/", False), ("/projects", False)])
def test_the_pages_that_show_it_and_that_an_old_picture_does_not_make_it_old(panel, where, there):
    kept(panel, FILE.format("HOLD LOAD", ""))
    path, _, query = where.partition("&")
    rows, old = [alive("soups-tools")], {"as_of": NOW, "why": "late"}
    code, _kind, body = podium.respond("GET", f"{path}?t={TOKEN}" + ("&" + query if query else ""), TOKEN, lambda: (rows, '{"root": "/m"}', None, old),
                                       NOW, load=panel.load_word)
    assert code == 200 and ('class="load load-hold"' in body) is there


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_file_that_is_no_text_is_no_load_word(panel):
    with open(panel.load_path, "wb") as f:
        f.write(b"WORD=\xff\xfe")
    assert shown(strip(panel))[1] == "no load word: the load word's file could not be read (it is not text)."
    assert os.path.exists(panel.load_path)
