"""conduct restart never takes a session that was alive before the form was opened for the new one, whatever readings of the live sessions
fail (PLAN.md, Request 138). The readings that fail are chosen by their number; the sessions, their folders and their handovers are invented."""

import datetime

import pytest
from conftest import NOW
from test_conduct import opened
from test_conduct_restart import NOBODY, OR_START, UNOPENED, handing_over, session, soups, subjects
from test_conduct_restart_conductor import MINE, NEW, app_record, maestro, ms, restart
from test_conduct_restart_conductor import session as conductor_session

from bernstein import live

WHY = "claude agents --json gave no answer in 5 seconds"
LATER = int((NOW + datetime.timedelta(seconds=30)).timestamp() * 1000)          # a start after the form was opened
STRANGER = "44444444-4444-4444-8444-444444444444"
ONLY_LATER = (f"09:40Z The listing of live sessions could not be read before the form was opened ({WHY}): only a session that started after "
              "that is taken for the new one.")
UNTOLD = "whether it is the new one cannot be told"


def failing(monkeypatch, *numbers):
    """The readings of the live sessions with these numbers (from 1) give no answer; the list of every reading made."""
    real, made = live.read, []

    def read(command, env, **more):
        made.append(len(made) + 1)
        return (None, WHY) if made[-1] in numbers else real(command, env, **more)
    monkeypatch.setattr(live, "read", read)
    return made


def arriving(world, there, new, after=3):
    """A sleep at whose call number `after` the session new is alive beside those there."""
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        if len(calls) == after:
            world.live([*there, new])
    return sleep


def next_one(folder, **more):
    return conductor_session(folder, **{"sid": NEW, "name": "maestro · next", "started": LATER, **more})


# --- a conductor ---

SOME = [(1,), (1, 2), (1, 2, 3), (1, 2, 3, 4), (1, 2, 3, 5), (2,), (3, 4), tuple(range(1, 9))]


@pytest.mark.parametrize("numbers", SOME)
def test_a_conductors_own_session_is_never_its_next_one_whatever_readings_fail(world, monkeypatch, numbers):
    folder = maestro(world)
    failing(monkeypatch, *numbers)
    code, out, err = restart(world)
    assert code == 8 and err.startswith(f"conduct: no new session was opened in {folder} in 900 seconds")
    assert "Started, in the right folder" not in out and "archive" not in out + err


@pytest.mark.parametrize("numbers", SOME)
def test_the_conductors_next_session_is_seen_when_it_comes_whatever_readings_failed_before(world, monkeypatch, numbers):
    folder = maestro(world)
    app_record(world, folder, NEW, "claude-opus-5-5", "xhigh")
    failing(monkeypatch, *numbers)
    code, out, err = restart(world, sleep=arriving(world, [conductor_session(folder)], next_one(folder)))
    assert (code, err) == (0, "")
    assert out.count("Started, in the right folder") == 1 and '"maestro · next"' in out
    assert out.splitlines()[-1].startswith("Its next session is up")


def test_a_listing_that_fails_once_at_the_start_is_asked_for_again_and_every_check_is_made(world, monkeypatch):
    folder = maestro(world, alive=lambda folder: [conductor_session(folder), next_one(folder)])
    failing(monkeypatch, 1, 2)
    code, out, err = restart(world)
    assert (code, out, opened(world)) == (3, "", []) and "maestro's next session is already up" in err
    assert folder


def test_a_conductors_listing_that_never_answers_before_the_form_is_said_and_only_a_later_session_counts(world, monkeypatch):
    folder = maestro(world)
    failing(monkeypatch, 1, 2, 3)
    _code, out, _err = restart(world, sleep=arriving(world, [conductor_session(folder)], next_one(folder)))
    assert out.splitlines()[0].startswith(f"The listing of live sessions could not be read ({WHY})") and ONLY_LATER in out.splitlines()


def test_another_projects_session_alive_before_is_not_said_to_be_in_the_wrong_folder(world, monkeypatch, tmp_path):
    elsewhere = str(tmp_path / "pies-tools")
    stranger = conductor_session(elsewhere, sid=STRANGER, name="pies-tools · 18 October", started=ms(8))
    folder = maestro(world, alive=lambda folder: [stranger, conductor_session(folder)])
    failing(monkeypatch, 1, 2, 3)
    code, out, _err = restart(world)
    assert code == 8 and "pies-tools" not in out and "wrong folder" not in out
    assert len(opened(world)) == 2 and folder           # and it does not keep the form from being opened once more


def test_one_opened_later_in_another_folder_is_still_said(world, monkeypatch, tmp_path):
    elsewhere = str(tmp_path / "pies-tools")
    folder = maestro(world)
    failing(monkeypatch, 1, 2, 3)
    code, out, _err = restart(world, sleep=arriving(world, [conductor_session(folder)], next_one(elsewhere)))
    assert code == 8 and out.count("it was opened in the wrong folder") == 1


def test_a_session_in_the_folder_with_no_start_known_cannot_be_told_and_nothing_is_to_be_archived(world, monkeypatch):
    folder = maestro(world)
    failing(monkeypatch, 1, 2, 3)
    code, out, err = restart(world, sleep=arriving(world, [conductor_session(folder)], next_one(folder, started=None)))
    assert code == 8 and "Started" not in out and "archive" not in out
    assert ('"maestro · next" is alive there, and ' + UNTOLD) in err and len(opened(world)) == 1


def test_a_session_with_no_start_known_is_the_new_one_where_the_listing_was_read(world, monkeypatch):
    folder = maestro(world)
    code, out, _err = restart(world, sleep=arriving(world, [conductor_session(folder)], next_one(folder, started=None)))
    assert code == 0 and 'Started, in the right folder: "maestro · next".' in out and ONLY_LATER not in out


def test_the_session_that_runs_it_is_not_its_next_one_even_where_no_start_is_known(world, monkeypatch):
    maestro(world, alive=lambda folder: [conductor_session(folder, sid=MINE, started=None)])
    failing(monkeypatch, 1, 2, 3)
    code, out, err = restart(world)
    assert code == 8 and UNTOLD not in err and "Started" not in out


def test_the_dry_run_with_a_failed_reading_opens_nothing_and_prints_the_same(world, monkeypatch):
    maestro(world)
    plain = restart(world, "--dry-run")
    failing(monkeypatch, 1, 2)
    assert restart(world, "--dry-run") == plain and plain[0] == 0 and opened(world) == []


# --- a project whose old session stays alive ---



@pytest.mark.parametrize("upto", [False, True])
@pytest.mark.parametrize("number", range(1, 26))
def test_a_projects_old_session_is_never_its_new_one_whatever_readings_fail(world, monkeypatch, number, upto):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=40\n")
    failing(monkeypatch, *(range(1, number + 1) if upto else (number,)))
    code, out, err = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder, then_new=False, old_for=None))
    assert "Started, in the right folder" not in out
    if code == 5:                                         # several readings failed on end in the wait for the old one: nothing is opened
        assert upto and f"whether its old session is still open is not known ({WHY})" in err and opened(world) == []
    else:
        assert code == 8 and err.startswith(f"conduct: no new session was opened in {folder} in 40 seconds")


@pytest.mark.parametrize("number", [5, 7, 10])
def test_one_reading_that_fails_in_the_wait_for_the_old_session_is_asked_for_again_and_the_wait_goes_on(world, monkeypatch, number):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=20\n")
    failing(monkeypatch, number)
    code, out, _err = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder, then_new=False, old_for=None))
    assert code == 8 and "Its old session is still alive after 120 seconds, and does nothing any more: opening the link beside it." in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_what_the_old_session_does_cannot_be_read_when_the_wait_has_run_out_nothing_is_opened(world, monkeypatch):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=10\nRESTART_OPEN_WAIT=20\n")
    real, handed = live.read, handing_over(world, folder, then_new=False, old_for=None)
    slept, since = [], [0]

    def sleep(seconds):
        handed(seconds)
        slept.append(seconds)
        since[0] = 0

    def read(command, env, **more):
        since[0] += 1
        return (None, WHY) if len(slept) == 2 and since[0] > 1 else real(command, env, **more)       # the wait's own look answers, no later one
    monkeypatch.setattr(live, "read", read)
    code, _out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 5 and slept == [10, 10] and opened(world) == []
    assert err == (f"conduct: {UNOPENED}whether its old session is still open is not known ({WHY}){NOBODY}run conduct restart soups-tools"
                   + OR_START.format(""))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_the_old_session_could_never_be_seen_nothing_is_sent_or_opened(world, monkeypatch):
    folder = soups(world)
    failing(monkeypatch, *range(1, 200))
    sleep = handing_over(world, folder, then_new=False, old_for=None)
    code, _out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert (code, sleep.calls) == (5, [10] * 13) and subjects(world) == ["Stop: hand over"] and opened(world) == []
    assert err == (f"conduct: {UNOPENED}whether its old session is still open is not known ({WHY}){NOBODY}run conduct restart soups-tools"
                   + OR_START.format(""))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("first, last", [(1, 8), (4, 6), (6, 15)])         # never seen until the wait; as the wait begins; ten looks on end
def test_looks_that_fail_do_not_end_the_wait_for_the_old_session_while_it_has_time_left(world, monkeypatch, first, last):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=20\n")
    failing(monkeypatch, *range(first, last + 1))
    code, out, _err = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder, then_new=False, old_for=None))
    assert code == 8 and "Its old session is still alive after 120 seconds, and does nothing any more: opening the link beside it." in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_old_session_seen_to_have_gone_after_looks_that_failed_is_said_and_the_next_is_opened(world, monkeypatch):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=20\n")
    failing(monkeypatch, *range(4, 9))                              # as the wait begins, and its first two looks
    code, out, _err = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder, then_new=False, old_for=2))
    assert code == 8 and "Its old session has left its folder, after 30 seconds." in out and len(opened(world)) == 1
    assert "Step 3 of 3" not in out


def test_the_dry_run_where_the_old_session_cannot_be_seen_says_that_nothing_would_be_opened_then(world):
    soups(world)
    world.fail("claude:agents")
    code, out, _err = world.conduct("restart", "soups-tools", "--dry-run")
    assert code == 0 and "and open nothing if it is still at work then, or if whether it is there cannot be read.\n" in out


def test_the_dry_run_looks_again_for_the_old_session_as_the_run_would(world, monkeypatch):
    soups(world)
    plain = world.conduct("restart", "soups-tools", "--dry-run")
    failing(monkeypatch, 1, 2, 3)
    assert world.conduct("restart", "soups-tools", "--dry-run") == plain and plain[0] == 0


@pytest.mark.parametrize("first, last", [(1, 1), (1, 3), (1, 5), (18, 20), (18, 24), (18, 32)])       # from 18: once the wait for the old one is over
def test_a_projects_new_session_is_seen_when_it_comes_whatever_readings_failed_before(world, monkeypatch, first, last):
    folder = soups(world)
    failing(monkeypatch, *range(first, last + 1))
    calls, handed = [], handing_over(world, folder, then_new=False, old_for=None)

    def sleep(seconds):
        handed(seconds)
        calls.append(seconds)
        if len(calls) >= 40:
            start = int((NOW + datetime.timedelta(seconds=sum(calls))).timestamp() * 1000)
            world.live([session(folder), session(folder, sid=NEW, name="soups-tools · next", started=start)])
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "") and out.splitlines()[-1].endswith('Started, in the right folder: "soups-tools · next".')


def test_a_stranger_alive_before_is_not_said_to_be_in_the_wrong_folder_by_a_projects_restart(world, monkeypatch, tmp_path):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=20\n")
    stranger = session(str(tmp_path / "pies-tools"), sid=STRANGER, name="pies-tools · 18 October")
    world.live([session(folder), stranger])
    failing(monkeypatch, *range(18, 21))                            # before the form is opened, once the wait for the old one is over
    handed = handing_over(world, folder, then_new=False, old_for=None)

    def sleep(seconds):
        handed(seconds)
        world.live([session(folder), stranger])
    code, out, _err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 8 and ONLY_LATER.split("(")[0][7:] in out and "wrong folder" not in out and "pies-tools" not in out
