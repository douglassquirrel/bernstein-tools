"""podium runs conduct check so many minutes apart and shows its last look (PLAN.md, "The standing check", Settled 253; Request 137, parts 5 and
6). conduct is the stand-in; every look is invented."""

import datetime
import json
import os
import subprocess

import pytest
from conftest import NOW
from test_podium import conducted, get, serving

from bernstein import podium

LOOK = {"looked": "2026-10-18T09:39:00Z", "expected": 1, "awake": 1, "blind": [], "not_expected": [], "done": [], "dry_run": False, "projects": [
    {"project": "soups-tools", "awake": True, "says": "busy", "since": None, "on_since": "2026-10-18T09:00:00Z", "faults": []}]}
LINE = "1 expected at work, all awake"


class Rests:
    """Stands for the event that ends the loop: says no so many times, then yes, and keeps the seconds it was asked to wait."""

    def __init__(self, times):
        self.times, self.waited = times, []

    def wait(self, seconds):
        self.waited.append(seconds)
        return len(self.waited) > self.times


def panel(world, every=1, run=subprocess.run, order=""):
    env = {"PATH": world.bin, "HOME": world.home, "BERNSTEIN_CONF": world.conf}
    return podium.Panel(os.path.join(world.bin, "conduct"), env, lambda: NOW, os.path.join(world.home, "podium.log"), run=run, check_every=every,
                        check_state=os.path.join(world.home, "state.json"), order_path=order)


def kept(world, look=LOOK, name="state.json"):
    with open(os.path.join(world.home, name), "w") as f:
        f.write(look if isinstance(look, str) else json.dumps({"look": look}))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_it_looks_at_once_and_then_so_many_minutes_after_each(world):
    rests = Rests(2)
    p = panel(world, every=3)
    p.keep_checking(rests)
    assert conducted(world) == [["check", "--json"]] * 3 and rests.waited == [180, 180, 180]
    assert p.awake()["why"] is None and not os.path.exists(os.path.join(world.home, "podium.log"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize(("code", "why"), [
    (0, None), (4, None), (6, None), (3, None), (2, "conduct check failed (exit 2): conduct: a setting")])
def test_a_look_that_was_made_or_is_being_made_is_no_failure_and_anything_else_is_said(world, code, why):
    p = panel(world, run=lambda *a, **k: subprocess.CompletedProcess(a, code, "", "conduct: a setting\nmore\n"))
    p.keep_checking(Rests(0))
    assert p.awake()["why"] == why


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_conduct_that_hangs_or_is_not_there_is_said_and_the_loop_goes_on(world):
    failures = [subprocess.TimeoutExpired("conduct", 900), FileNotFoundError(2, "No such file or directory")]

    def run(*_a, **_k):
        raise failures.pop(0)
    p, rests = panel(world, run=run), Rests(1)
    p.keep_checking(rests)
    assert failures == [] and p.awake()["why"].endswith("could not be run (No such file or directory)")
    p = panel(world, run=lambda *a, **k: (_ for _ in ()).throw(subprocess.TimeoutExpired("conduct", 900)))
    p.keep_checking(Rests(0))
    assert p.awake()["why"] == "conduct check did not answer within 900 seconds"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_is_shown_is_the_last_look_kept_whoever_made_it(world):
    p = panel(world, every=0)
    assert p.awake() == {"look": None, "why": None, "every": 0, "order": []}
    kept(world)
    assert p.awake()["look"] == LOOK
    kept(world, "{")
    assert p.awake() == {"look": "unreadable", "why": None, "every": 0, "order": []}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_order_is_read_from_its_file_and_one_that_is_not_there_is_no_order(world):
    path = os.path.join(world.home, "order.txt")
    assert panel(world, order=path).awake()["order"] == []
    with open(path, "w") as f:
        f.write("# x\nstews\nsoups\n")
    assert panel(world, order=path).awake()["order"] == ["stews", "soups"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_podium_starts_the_loop_only_where_check_every_is_set(world):
    begun = []
    world.podium("--port", "0", "--no-open", begin=lambda loop, stop: begun.append((loop, stop)))
    assert begun == []
    world.write_conf("CHECK_EVERY=2\nCHECK_STATE=~/state.json\n")
    world.podium("--port", "0", "--no-open", begin=lambda loop, stop: begun.append((loop, stop)))
    ((loop, stop),) = begun
    assert stop.is_set()                                    # podium has stopped, and the loop with it
    loop(Rests(0))
    assert conducted(world) == [["check", "--json"]]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_loop_runs_in_a_thread_that_ends_with_podium(world):
    import threading
    looked, stop = threading.Event(), threading.Event()

    def loop(ends):
        looked.set()
        ends.wait(10)
    thread = podium.begin_checking(loop, stop)
    assert looked.wait(10) and thread.daemon
    stop.set()
    thread.join(10)
    assert not thread.is_alive()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("path", ["/", "/&strip=1"])
def test_now_and_the_strip_show_the_last_look(world, path):
    kept(world)
    world.write_conf("CHECK_STATE=~/state.json\n")
    page, query = path.partition("&")[0], path.partition("&")[2]
    pages = []
    serving(world, lambda base: pages.append(get(base + page + "?t=tok-en" + ("&" + query if query else ""))))
    assert LINE in pages[0][2]


def test_the_other_pages_do_not_show_it(world):
    kept(world)
    world.write_conf("CHECK_STATE=~/state.json\n")
    pages = []
    serving(world, lambda base: pages.append(get(base + "/projects?t=tok-en")))
    assert pages[0][0] == 200 and "all awake" not in pages[0][2]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_trouble_stands_above_the_groups_and_a_quiet_line_below_them(world):
    from bernstein import nowpage
    rows = [{"mailbox": "soups-tools", "state": "running", "kind": "code", "live": {"status": "busy", "started": None}, "runs_in": "code"}]
    old = dict(LOOK, looked="2026-10-18T08:00:00Z")
    for view in (nowpage.now_view, nowpage.strip_view):
        quiet, stopped = (view(rows, NOW, token="t", awake={"look": look, "why": None, "every": 1, "order": []}) for look in (LOOK, old))
        assert quiet.index(LINE) > quiet.index('data-group="working"')
        assert stopped.index("has stopped") < stopped.index('data-group="working"')
        assert "awake" not in view(rows, NOW, token="t")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_settings(world):
    for line, code in (("CHECK_EVERY=61", 2), ("CHECK_EVERY=x", 2), ("CHECK_EVERY=60", 0)):
        world.write_conf(line + "\n")
        assert world.podium("--port", "0", "--no-open", begin=lambda loop, stop: None)[0] == code


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_conduct_check_says_when_the_last_look_was_kept(world):
    code, out, _err = world.conduct("check", "--dry-run")
    assert code == 0 and "No look has been kept yet: nothing checks who is awake.\n" in out
    world.conduct("check")
    out = world.conduct("check", "--dry-run", now=NOW + datetime.timedelta(minutes=47))[1]
    assert "The last look was kept at 2026-10-18T09:40Z, 47 minutes ago.\n" in out
    assert json.loads(world.conduct("check", "--json", now=NOW + datetime.timedelta(minutes=48))[1])["last_look"] == "2026-10-18T09:40:00Z"
