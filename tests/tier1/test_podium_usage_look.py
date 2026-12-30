"""No page waits for the usage figures (gardener's Request 134, points 6 and 8): one ask at a time in a thread of its own, the last good figures with
their time while the next are late or fail, a failure kept for a minute, and figures not of the shape counted as a source that failed. conduct and the
source are stand-ins whose answers wait for the test; every figure is invented."""

import datetime
import json
import subprocess
import threading
from html import unescape

import pytest
from test_fuel import found
from test_podium_needs_order import asked
from test_podium_now import TOKEN
from test_podium_view import NOW

from bernstein import fuel, podium

LATE = "the usage figures have not come yet"
SOURCE = "/x/figures"


class Programs:
    """conduct and the source: conduct status answers at once; the usage figures at once, or once `free` is set. `says` is what each program prints
    for them (None: it fails); `asks` counts the asks for figures."""

    def __init__(self):
        self.asks, self.free, self.now, self.lock = [], threading.Event(), NOW, threading.Lock()
        self.says = {"/x/conduct": found(), SOURCE: found(weekly=30)}
        self.free.set()

    def __call__(self, argv, **_how):
        if argv[1:2] == ["status"]:
            return subprocess.CompletedProcess(argv, 0, json.dumps({"root": "/m", "mailboxes": [asked("soups", "2026-10-18T09:30:00Z")]}), "")
        self.asks.append(argv[0])
        assert self.free.wait(3)
        told = self.says[argv[0]]
        return subprocess.CompletedProcess(argv, 3 if told is None else 0, "" if told is None else json.dumps(told), "gone\n" if told is None else "")


@pytest.fixture
def programs():
    made = Programs()
    yield made
    made.free.set()


def panel_of(programs, tmp_path, source="", wait=5):
    p = podium.Panel("/x/conduct", {}, lambda: programs.now, str(tmp_path / "podium.log"), run=programs, usage_every=5, usage_source=source)
    p.usage_wait = wait
    return p


@pytest.fixture
def panel(programs, tmp_path):
    return panel_of(programs, tmp_path)


def later(programs, **how):
    programs.now += datetime.timedelta(**how)


def ended(panel):
    assert panel.usage_look.done.wait(10)


# --- nobody waits, and one ask at a time ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_while_the_first_figures_are_late_it_says_so_and_no_second_ask_is_made(programs, tmp_path):
    panel = panel_of(programs, tmp_path, wait=0.01)
    programs.free.clear()
    assert [panel.usage() for _ in range(4)] == [(None, LATE)] * 4
    assert programs.asks == ["/x/conduct"]
    programs.free.set()
    ended(panel)
    assert panel.usage() == (found(), None) and len(programs.asks) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_only_the_look_that_begins_an_ask_gives_it_a_moment(programs, panel):
    programs.free.clear()
    waited = []
    panel.usage_wait = 0.01
    panel.usage()
    panel.usage_wait = 60
    began = threading.Thread(target=lambda: waited.append(panel.usage()), daemon=True)
    began.start()
    began.join(5)
    assert waited == [(None, LATE)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_last_figures_stand_while_the_next_are_late_and_say_their_time_once_that_is_long(programs, panel):
    assert panel.usage() == (found(), None)
    programs.free.clear()
    panel.usage_wait = 0.01
    later(programs, minutes=6)
    assert panel.usage() == (found(), None)
    later(programs, seconds=31)
    assert panel.usage() == (dict(found(), kept={"as_of": "2026-10-18T09:40:00Z", "why": LATE}), None)
    assert len(programs.asks) == 2


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("path", ["/", "/&strip=1", "/projects", "/fuel", "/activity", "/results"])
def test_every_page_comes_though_the_usage_figures_never_do(programs, tmp_path, path):
    panel = panel_of(programs, tmp_path, wait=0.01)
    programs.free.clear()
    where, _, more = path.partition("&")
    code, _kind, body = podium.answer("GET", f"{where}?t={TOKEN}{'&' + more if more else ''}", b"", TOKEN, panel, NOW)
    assert code == 200 and "soups" in body or path == "/activity"
    assert programs.asks == ([] if path in ("/projects", "/activity") else ["/x/conduct"])


# --- a failure ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_failure_is_kept_for_a_minute_and_then_asked_again(programs, panel):
    programs.says["/x/conduct"] = None
    first = panel.usage()
    assert first == (None, "conduct usage failed (exit 3)\n  gone")
    later(programs, seconds=59)
    assert panel.usage() == first and len(programs.asks) == 1
    programs.says["/x/conduct"] = found()
    later(programs, seconds=1)
    assert panel.usage() == (found(), None) and len(programs.asks) == 2


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_figures_from_before_a_failure_stand_with_their_time_and_why_until_they_are_too_old(programs, panel):
    panel.usage()
    programs.says["/x/conduct"] = None
    later(programs, minutes=5)
    why = "conduct usage failed (exit 3)\n  gone"
    assert panel.usage() == (dict(found(), kept={"as_of": "2026-10-18T09:40:00Z", "why": why}), None)
    later(programs, hours=5, minutes=54)
    assert panel.usage()[0]["kept"]["as_of"] == "2026-10-18T09:40:00Z"
    later(programs, minutes=1)
    assert panel.usage() == (None, why)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_fault_inside_podium_is_a_failure_too(programs, panel, monkeypatch):
    def broken(*_args, **_how):
        raise RuntimeError("a fault")
    monkeypatch.setattr(podium, "ask_figures", broken)
    assert panel.usage() == (None, "something went wrong inside podium (RuntimeError: a fault)")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_time_of_figures_that_were_kept_is_on_the_fuel_page_in_the_block_and_at_the_foot():
    kept = found(kept={"as_of": "2026-10-18T09:12:00Z", "why": "conduct usage failed (exit 3)\n  <gone>"})
    said = "These figures are of 09:12Z, for there are no newer ones: conduct usage failed (exit 3) <gone>."
    assert said in unescape(podium.usage_strip(kept, NOW)) and "<gone>" not in podium.usage_strip(kept, NOW)
    block = fuel.html(kept, NOW)
    assert said in unescape(block) and ">figures of 09:12Z<" in block
    assert fuel.used_words(kept) == "22% of the week used (as of 09:12Z)"
    both = fuel.html(dict(kept, source_why="it is gone"), NOW)
    assert ">usage source not known; figures of 09:12Z<" in both


# --- figures not of the shape ---

def without(*keys, **more):
    """The figures with one key left out, that lies at the end of these."""
    told = found(weekly=30, **more)
    inner = told
    for key in keys[:-1]:
        inner = inner[key]
    del inner[keys[-1]]
    return told


MISSHAPEN = [without("newest", "weekly"), without("newest", "age_hours"), without("newest", "stale"), without("newest", "resets_in_hours"),
             found(newest=dict(found()["newest"], weekly=None)), without("rates", "3h"), without("budget_line", "low"), without("pace"), found(newest={"weekly": None}), found(rates=[1]),
             found(estimate={"low": "many", "high": 3}), found(bad_lines=4)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("told", MISSHAPEN)
def test_a_source_that_leaves_a_figure_out_counts_as_one_that_failed(programs, tmp_path, told):
    programs.says[SOURCE] = told
    got, why = panel_of(programs, tmp_path, SOURCE).usage()
    assert why is None and got["newest"] == found()["newest"]
    assert got["source_why"].startswith(f"the usage source {SOURCE} gave figures that podium cannot show (")
    assert programs.asks == [SOURCE, "/x/conduct"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_page_of_the_fuel_and_the_server_stands_where_nobody_s_figures_can_be_shown(programs, tmp_path):
    programs.says = {SOURCE: without("newest", "stale"), "/x/conduct": without("newest", "stale")}
    panel = panel_of(programs, tmp_path, SOURCE)
    code, _kind, body = podium.answer("GET", f"/fuel?t={TOKEN}", b"", TOKEN, panel, NOW)
    assert code == 200 and "conduct usage gave figures that podium cannot show (" in body and "soups" in body


def test_a_source_s_whole_figures_are_shown_as_they_are(programs, tmp_path):
    assert panel_of(programs, tmp_path, SOURCE).usage() == (found(weekly=30), None) and programs.asks == [SOURCE]
