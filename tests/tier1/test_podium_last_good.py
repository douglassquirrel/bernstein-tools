"""podium keeps its last good answer when conduct status is slow or fails, says how old it is, and never asks twice at once (PLAN.md, Request 144).
conduct is a stand-in whose answers wait for the test; every project, time and word is invented."""

import datetime
import json
import re
import subprocess
import threading
from html import unescape

import pytest
from test_podium_needs_order import asked
from test_podium_now import NOW, TOKEN

from bernstein import podium

LATE = "conduct status has not answered yet"
PLACES = ["/", "/&strip=1", "/projects", "/fuel", "/activity"]


def at(minutes):
    return NOW + datetime.timedelta(minutes=minutes)


class Conduct:
    """conduct status --json: answers at once, or once `free` is set; `takes` moves the clock on by so many seconds; `fault` is raised."""

    def __init__(self):
        self.calls, self.free, self.takes, self.fault, self.code, self.out, self.now = 0, threading.Event(), 0, None, 0, None, NOW
        self.free.set()

    def __call__(self, argv, **_how):
        self.calls += 1
        assert self.free.wait(10)
        self.now += datetime.timedelta(seconds=self.takes)
        if self.fault:
            raise self.fault
        out = json.dumps({"root": "/m", "mailboxes": [asked(f"soups-{self.calls}", "2026-10-18T09:30:00Z")], "skipped": []})
        return subprocess.CompletedProcess(argv, self.code, out if self.out is None else self.out, "conduct: gone\n" if self.code else "")


@pytest.fixture
def conduct():
    made = Conduct()
    yield made
    made.free.set()


@pytest.fixture
def panel(conduct, tmp_path):
    p = podium.Panel("/x/conduct", {}, lambda: conduct.now, str(tmp_path / "podium.log"), run=conduct)
    p.look_wait = 0.01
    return p


def names(rows):
    return [r["mailbox"] for r in rows]


# --- one at a time, and the last good answer ---

def test_a_good_answer_is_shown_as_it_is_with_nothing_said_of_its_age(panel):
    rows, raw, error, old = panel.shown()
    assert (names(rows), json.loads(raw)["root"], error, old) == (["soups-1"], "/m", None, None)


def test_while_the_next_answer_is_late_the_last_is_shown_with_its_time_and_no_second_run_is_started(panel, conduct):
    panel.shown()
    conduct.free.clear()
    conduct.now = at(3)
    for _ in range(3):
        rows, _raw, error, old = panel.shown()
        assert (names(rows), error, old) == (["soups-1"], None, {"as_of": NOW, "why": LATE})
    assert conduct.calls == 2
    under_way = panel.asked()
    conduct.free.set()
    assert under_way.done.wait(10)
    rows, _raw, _error, old = panel.shown()
    assert (names(rows), old, conduct.calls) == (["soups-3"], None, 3)


def test_whoever_asks_while_one_runs_is_given_that_same_run(panel, conduct):
    conduct.free.clear()
    assert panel.asked() is panel.asked() and not panel.asked().done.is_set()
    conduct.free.set()
    assert names(panel.listing()[0]) == ["soups-1"] and conduct.calls == 1


@pytest.mark.parametrize(("breaks", "why"), [
    ({"fault": subprocess.TimeoutExpired("conduct", 120)}, "conduct status did not answer within 120 seconds"),
    ({"code": 4}, "conduct status failed (exit 4)\n  conduct: gone"), ({"out": "{"}, "conduct status --json did not print the expected JSON")])
def test_one_that_fails_after_a_good_answer_leaves_the_last_rows_with_its_reason_and_alone_is_the_error(panel, conduct, breaks, why):
    for name, value in breaks.items():
        setattr(conduct, name, value)
    assert panel.shown() == ([], None, why, None)
    conduct.fault, conduct.code, conduct.out = None, 0, None
    panel.shown()
    for name, value in breaks.items():
        setattr(conduct, name, value)
    conduct.now = at(2)
    rows, _raw, error, old = panel.shown()
    assert (names(rows), error, old) == (["soups-2"], None, {"as_of": NOW, "why": why})


def test_an_answer_that_was_long_in_coming_says_when_it_was_begun(panel, conduct):
    conduct.takes = 84
    rows, _raw, error, old = panel.shown()
    assert (names(rows), error, old) == (["soups-1"], None, {"as_of": NOW, "why": "conduct status took 84 seconds to answer"})
    conduct.takes = 30
    assert panel.shown()[3] is None


def test_a_fault_inside_a_run_reaches_the_page_and_never_leaves_it_waiting(panel, conduct):
    conduct.fault = RuntimeError("a fault")
    for _ in range(2):
        with pytest.raises(RuntimeError, match="a fault"):
            panel.shown()
    conduct.fault = None
    assert names(panel.shown()[0]) == ["soups-3"]


def test_a_page_is_given_ten_seconds_and_conduct_two_minutes(conduct, tmp_path):
    assert podium.Panel("/x/conduct", {}, lambda: NOW, str(tmp_path / "log"), run=conduct).look_wait == 10
    assert podium.CONDUCT_SECONDS == 120


# --- what the pages say ---

def page(where, old, minutes=3, error=None, rows=None, **more):
    """(status, the body, its words) of a page made at so many minutes after the picture's time."""
    path, _, query = where.partition("&")
    rows = [asked("soups-tools", "2026-10-18T09:30:00Z")] if rows is None else rows
    raw = json.dumps({"root": "/m", "mailboxes": rows})
    code, _kind, body = podium.respond("GET", f"{path}?t={TOKEN}" + ("&" + query if query else ""), TOKEN,
                                       lambda: (rows, None if error else raw, error, old), at(minutes), **more)
    return code, body, " ".join(unescape(re.sub(r"<[^>]+>", " ", body.partition('id="view"')[2])).split())


def old(why=LATE):
    return {"as_of": NOW, "why": why}


SAID = f"As of {NOW:%H:%M}Z, 3 min ago: {LATE}."


@pytest.mark.parametrize("where", PLACES)
def test_every_page_says_how_old_its_picture_is_and_why_and_nothing_when_it_is_new(where):
    code, _body, words = page(where, old())
    assert code == 200 and words.count(SAID) == 1
    assert "3 min ago: " not in page(where, None)[2]


@pytest.mark.parametrize("where", PLACES)
def test_from_five_minutes_on_the_line_is_plain_to_see(where):
    assert '<p class="oldpicture">' in page(where, old(), 4)[1] and '<p class="oldpicture error">' in page(where, old(), 5)[1]


def test_under_a_minute_no_age_is_given():
    assert f"As of {NOW:%H:%M}Z: {LATE}." in page("/", old(), 0)[2]


@pytest.mark.parametrize("where", ["/", "/&strip=1"])
def test_needs_you_keeps_its_count_and_says_as_of_beside_it_and_so_does_the_title(where):
    _code, body, words = page(where, old())
    assert f"Needs you (1) as of {NOW:%H:%M}Z" in words and f"<title>(1) podium, as of {NOW:%H:%M}Z</title>" in body
    assert f'data-needs="1" data-asof="{NOW:%H:%M}Z"' in body
    _code, body, words = page(where, None)
    assert "<title>(1) podium</title>" in body and "Needs you (1) as of" not in words


def test_a_reason_is_data_and_one_line():
    body = page("/", old("conduct status failed (exit 4)\n  <b>x</b>"))[1]
    assert "<b>x" not in body and "conduct status failed (exit 4) &lt;b&gt;x&lt;/b&gt;." in body


def test_an_error_with_no_good_answer_stands_alone_as_before():
    code, _body, words = page("/", None, error="conduct status failed (exit 4)", rows=[])
    assert code == 200 and "conduct status failed (exit 4)" in words and "As of" not in words


def test_status_gives_the_last_good_answer_and_says_that_it_is_old():
    found = json.loads(page("/status", old())[1])
    assert found["root"] == "/m" and found["podium"] == {"as_of": f"{NOW:%Y-%m-%dT%H:%M:%SZ}", "why": LATE}
    assert "podium" not in json.loads(page("/status", None)[1])


def test_on_an_old_picture_a_start_is_never_said_not_to_have_come():
    seen = [{"project": "soups-tools", "entry": 0, "state": state, "said": f"it is {state}.", "line": True} for state in ("right", "wrong", "waiting", "none")]
    ran = [{"time": "2026-10-18T09:20:00Z", "command": "conduct start soups-tools", "exit": 0, "output": "", "error": "", "reminder": None,
            "log_error": None}]
    words = [page("/activity", age, entries=ran, check=lambda *_a: list(seen))[2] for age in (None, old())]
    assert "it is none." in words[0]
    assert "it is right." in words[1] and not any(f"it is {state}." in words[1] for state in ("wrong", "waiting", "none"))


def test_the_red_line_takes_its_colours_from_the_pages_error_box_alone():
    """Seen in the browser: a colour of its own made it red on red."""
    (own,) = re.findall(r"^\.oldpicture\.error \{(.*)\}$", podium.PAGE, re.MULTILINE)
    box = ".lost, .error { background: var(--mistake); color: var(--on);"
    assert "color" not in own and podium.PAGE.index(".oldpicture {") < podium.PAGE.index(box)         # of two alike the later one holds


# --- a good answer that could not read the listing of live sessions: "not known" is never "none" (gardener's Request 61, G; p3) ---

UNREAD = "claude agents --json gave no answer in 5 seconds"
WHY = f"the listing of live sessions could not be read ({UNREAD})"


def unread(conduct):
    conduct.out = json.dumps({"root": "/m", "mailboxes": [asked("blind", "2026-10-18T09:30:00Z")], "skipped": [], "live_listing": {"read": False, "why": UNREAD}})


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_answer_that_could_not_read_who_is_alive_leaves_the_last_picture_with_its_reason(panel, conduct):
    panel.shown()
    unread(conduct)
    for minutes in (1, 4):                   # the second look too: an unread answer never becomes the last good one
        conduct.now = at(minutes)
        rows, _raw, error, old = panel.shown()
        assert (names(rows), error, old) == (["soups-1"], None, {"as_of": NOW, "why": WHY})
    conduct.out, conduct.now = None, at(5)
    assert names(panel.shown()[0]) == ["soups-4"] and panel.shown()[3] is None


def test_after_five_minutes_or_with_no_picture_before_it_the_unread_answer_is_shown_itself(panel, conduct):
    unread(conduct)
    assert names(panel.shown()[0]) == ["blind"] and panel.shown()[3] is None
    conduct.out = None
    panel.shown()
    unread(conduct)
    conduct.now = at(5)
    rows, _raw, error, old = panel.shown()
    assert (names(rows), error, old) == (["blind"], None, None)
