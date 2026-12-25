"""Who is alive for a project, asked in one way by every command (PLAN.md, Request 146): a run that one of the app's scheduled tasks started is never
rung, shown, or counted as the project's session; and conduct restart starts nothing where nobody has handed over. All is invented."""

import json
import os
import re

import pytest
from test_conduct import opened
from test_conduct_ask_restart import ask, maestro, rung, watching
from test_conduct_ask_restart import sent as asked
from test_conduct_live import listed
from test_conduct_restart import NEW, OLD, handing_over, session, soups, subjects
from test_conduct_status import entry

from bernstein import conduct

TIMED = "55555555-5555-4555-8555-555555555555"
BEGAN = 1792316200000                  # after the project's own session
NOT_OVER = "no Stop was sent and it has not handed over: nothing was started"
WOULD_NOT = "no Stop would be sent and it has not handed over: nothing would be started"


def timer(world, folder, status="idle", record=True):
    """A reminder's session in the folder, newer than the project's, with the app's record of it."""
    if record:
        world.app_record(TIMED, scheduledTaskId="pies")
    return listed(folder, name="Reminder: the pies", sid=TIMED, status=status, started=BEGAN, pid=4999)


# --- conduct restart, where nobody has handed over ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize(("flags", "why"), [((), NOT_OVER), (("--dry-run",), WOULD_NOT)])
def test_a_stale_duty_and_two_sessions_alive_no_stop_is_sent_and_nothing_is_started(world, flags, why):
    folder = soups(world, duty="stale")
    world.live([session(folder), session(folder, sid=NEW, name="soups-tools · two")])
    calls = []
    code, out, err = world.conduct("restart", "soups-tools", *flags, sleep=calls.append)
    assert code == 5 and err == f"conduct: soups-tools: {why}\n"
    assert subjects(world) == [] and opened(world) == [] and calls == []
    assert "2 sessions are alive in its folder" in out and "Step 2" not in out and "Started" not in out


def test_a_handover_that_came_meanwhile_is_enough_though_no_stop_was_sent(world, monkeypatch):
    folder = soups(world, duty="stale")
    world.live([session(folder), session(folder, sid=NEW, name="soups-tools · two")])
    plain, looks = conduct.listing, []

    def listing(*a, **k):
        looks.append(1)
        if len(looks) == 3:                 # restart's own, stop's, and then the one that looks for the handover
            world.listing([entry("soups-tools", None, handover=True)])
        return plain(*a, **k)
    monkeypatch.setattr(conduct, "listing", listing)
    world.write_conf("RESTART_OPEN_WAIT=20\n")
    code, out, _err = world.conduct("restart", "soups-tools")
    assert code == 8 and "Step 2 of 3" in out and subjects(world) == ["Start: soups-tools"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_stale_session_with_a_reminder_beside_it_is_sent_its_stop_and_restarted(world):
    folder = soups(world, duty="stale")
    world.live([session(folder), timer(world, folder)])
    code, out, err = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder))
    assert (code, err) == (0, "") and subjects(world) == ["Stop: hand over", "Start: soups-tools"]
    assert out.splitlines()[-1].endswith('Started, in the right folder: "soups-tools · next".')


def test_a_restart_whose_old_session_has_handed_over_already_goes_on_as_ever(world):
    folder = soups(world, duty=None, handover=True)
    code, out, err = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder))
    assert (code, err) == (0, "") and subjects(world) == ["Start: soups-tools"] and "Started, in the right folder" in out


# --- stop and ring ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("verb", ["stop", "dormant", "dream"])
def test_a_session_with_no_watch_is_rung_though_a_reminder_is_beside_it(world, verb):
    folder = soups(world)
    world.live([session(folder), timer(world, folder)])
    world.processes(" 4242 1 02:00:00 claude\n")
    code, _out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (0, "")
    (ring,) = rung(world)
    assert "soups-tools · 18 October" in ring["stdin"] and "Reminder" not in ring["stdin"]


# --- status ---

def status(world):
    top = json.loads(world.conduct("status", "--json")[1])
    return next(r for r in top["mailboxes"] if r["mailbox"] == "soups-tools"), top


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_status_shows_the_projects_own_session_and_lists_the_timed_run_apart(world, tmp_path):
    folder = soups(world)
    world.live([session(folder, status="busy"), timer(world, folder)])
    row, top = status(world)
    assert {k: row["live"][k] for k in ("name", "status", "id", "count")} == {"name": "soups-tools · 18 October", "status": "busy", "id": OLD, "count": 1}
    assert "names" not in row["live"] and row["live_note"] is None and top["live_elsewhere"] == []
    assert top["timed_runs"] == [{"folder": folder, "name": "Reminder: the pies", "status": "idle", "kind": "interactive",
                                  "started": "2026-10-18T09:36:40Z", "pid": 4999}]
    world.live([session(folder), timer(world, str(tmp_path / "elsewhere"))])
    _row, top = status(world)
    assert top["live_elsewhere"] == [] and [r["folder"] for r in top["timed_runs"]] == [str(tmp_path / "elsewhere")]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_status_with_no_timed_run_and_with_no_listing(world):
    soups(world)
    assert status(world)[1]["timed_runs"] == []
    world.live("not the listing")
    assert status(world)[1]["timed_runs"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_not_yet_opened_still_waits_for_him_while_only_a_reminder_is_alive(world):
    folder = soups(world, duty=None, new=1)
    world.live([timer(world, folder)])
    world.new_mail("soups-tools", [("s1", "bernstein", "2026-10-18T09:20:00Z", "Start: soups-tools")])
    row, _top = status(world)
    assert row["live"] is None and row["start_waiting"]["sent"] == "2026-10-18T09:20:00Z"


def test_a_session_with_no_record_counts_as_an_ordinary_one(world):
    folder = soups(world)
    world.live([session(folder), timer(world, folder, record=False)])
    assert status(world)[0]["live"]["count"] == 2


# --- ask-restart ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reminder_in_the_conductors_folder_does_not_stand_in_the_way(world):
    folder = maestro(world, watching(world))
    with open(os.path.join(world.bin, "live.json"), encoding="utf-8") as f:
        there = json.load(f)
    world.live([*there, timer(world, folder)])
    code, _out, err = ask(world)
    assert (code, err) == (0, "") and len(asked(world)) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reminder_that_begins_is_not_the_conductors_handover(world):
    folder = maestro(world, watching(world))
    with open(os.path.join(world.bin, "live.json"), encoding="utf-8") as f:
        there = json.load(f)
    code, out, err = ask(world, "--wait", "30", sleep=lambda _s: world.live([*there, timer(world, folder)]))
    assert code == 5 and "maestro has handed over" not in out and "maestro has not handed over after 30 seconds" in err


# --- one way to ask ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_plain_listing_is_read_only_where_everything_alive_is_wanted():
    """A command added later must not bring the fault back: whoever reads the plain listing in conduct.py is named here, with why."""
    with open(conduct.__file__, encoding="utf-8") as f:
        text = f.read()
    homes = [re.findall(r"^    def (\w+)|^def (\w+)", text[:found.start()], re.MULTILINE)[-1] for found in re.finditer(r"\blive\.read\(", text)]
    assert ["".join(home) for home in homes] == ["everyone"]          # own_sessions, the one way, asks it and leaves the timed runs out
