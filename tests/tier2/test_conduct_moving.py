"""conduct status --json says whether the jobs a live session runs of its own are moving (Request 100, PLAN.md "Idle or working in the background",
step 1): `live.background`, from two looks at the programs under each job: their processor time (`ps`) and network bytes (`nettop`), the last look
kept in a small file. ps and nettop are the stand-ins; every figure and name is invented. The clock is 18 October 2026 09:40:00 UTC."""

import json
import os

import pytest
from test_status_now import alive, row

SHELL = "/bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-1.sh && eval 'private words'"
CURL = "curl -sS -K 6a.curl"
ONE_JOB = (" 4242     1 05:00:00 claude\n"
           f" 4260  4242 03:06:44 {SHELL}\n"
           f" 4262  4260 03:06:44 {CURL}\n")
NO_JOB = " 4242     1 05:00:00 claude\n"
WATCH = (" 4242     1 05:00:00 claude\n"
         " 4280  4242 45:00 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-3.sh && eval 'lobster-mail wait'\n"
         " 4281  4280 45:00 /usr/bin/python3 /x/lobster-mail wait --as soups-tools --session mac --timeout 2700\n")
NETTOP = ("time,,interface,state,bytes_in,bytes_out,rx_dupe,rx_ooo,re-tx,rtt_avg,rcvsize,tx_win,tc_class,tc_mgt,cc_algo,P,C,R,W,arch,\n"
          "09:40:00.000001,curl.4262,,,{},{},0,0,0,,,,,,,,,,,,\n")
FIFTEEN_BEFORE = "2026-10-18T09:39:45Z"


def kept(world, cpu=5.0, net=1000, at=FIFTEEN_BEFORE, moved=None):
    """The look kept from fifteen seconds before: the two programs of the job, as ps and nettop said then."""
    os.makedirs(os.path.dirname(world.looks), exist_ok=True)
    with open(world.looks, "w", encoding="utf-8") as f:
        json.dump({"at": at, "moved": moved or {}, "procs": {"4260": {"cmd": SHELL, "cpu": 0.1, "net": 0},
                                                              "4262": {"cmd": CURL, "cpu": cpu, "net": net}}}, f)


def now(world, cpu=5.0, net=1000):
    world.processes(ONE_JOB)
    world.ps_time(f" 4260 0:00.10\n 4262 {int(cpu // 60)}:{cpu % 60:05.2f}\n")
    world.nettop(NETTOP.format(net, 0))


def background(world):
    return row(world)["live"]["background"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_with_no_job_has_nothing_moving_and_nothing_is_asked_of_ps_or_nettop_again(world):
    alive(world)
    world.processes(NO_JOB)
    assert background(world) == {"jobs": [], "moving": False, "unknown": False, "network": True, "network_why": None}
    assert "nettop" not in repr(world.calls()) and not os.path.exists(world.looks)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_mail_watch_is_no_job_and_is_not_looked_at(world):
    alive(world)
    world.processes(WATCH)
    assert background(world)["jobs"] == [] and not os.path.exists(world.looks)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_look_before_a_job_is_neither_moving_nor_still_it_is_unknown_and_the_look_is_kept(world):
    alive(world)
    now(world)
    found = background(world)
    assert found["jobs"] == [{"pid": 4260, "moving": None, "cpu": None, "bytes": None, "still_minutes": None, "stilled": False}]
    assert (found["moving"], found["unknown"]) == (False, True)
    with open(world.looks, encoding="utf-8") as f:
        state = json.load(f)
    assert sorted(state["procs"]) == ["4260", "4262"] and state["at"] == "2026-10-18T09:40:00Z"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_whose_programs_used_processor_time_since_the_look_before_is_moving(world):
    alive(world)
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    found = background(world)
    assert found["jobs"][0]["moving"] is True and abs(found["jobs"][0]["cpu"] - 0.9) < 1e-6
    assert (found["moving"], found["unknown"]) == (True, False)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_whose_programs_moved_bytes_since_the_look_before_is_moving_whatever_the_processor_did(world):
    alive(world)
    kept(world, net=1000)
    now(world, net=22_700_000)
    found = background(world)["jobs"][0]
    assert found["moving"] is True and found["bytes"] == 22_699_000 and found["cpu"] == 0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_that_did_neither_is_not_moving_and_has_never_been_seen_to_be_so_no_stillness_is_said(world):
    alive(world)
    kept(world)
    now(world)
    found = background(world)
    assert found["jobs"][0]["moving"] is False and found["jobs"][0]["still_minutes"] is None and found["moving"] is False


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_that_moved_and_has_stood_still_for_the_limit_says_for_how_many_minutes(world):
    alive(world)
    kept(world, moved={"4260": "2026-10-18T09:33:00Z"})
    now(world)
    found = background(world)["jobs"][0]
    assert (found["moving"], found["still_minutes"], found["stilled"]) == (False, 7, True)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_that_stopped_a_short_while_ago_is_not_yet_said_to_be_still(world):
    alive(world)
    kept(world, moved={"4260": "2026-10-18T09:38:00Z"})
    now(world)
    found = background(world)["jobs"][0]
    assert (found["still_minutes"], found["stilled"]) == (2, False)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_limits_are_the_settings(world):
    world.write_conf("MOVE_CPU=2\nMOVE_BYTES=5000000\nSTILL_MINUTES=1\n")
    alive(world)
    kept(world, cpu=5.0, net=1000, moved={"4260": "2026-10-18T09:38:00Z"})
    now(world, cpu=5.9, net=1_000_000)
    found = background(world)["jobs"][0]
    assert (found["moving"], found["stilled"]) == (False, True)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_without_nettop_the_processor_decides_and_the_page_is_told_why(world):
    alive(world)
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    world.nettop("", exit_code=1)
    found = background(world)
    assert found["jobs"][0]["moving"] is True and found["jobs"][0]["bytes"] is None
    assert found["network"] is False and found["network_why"].endswith("nettop failed (exit 1)")


def test_what_conduct_says_of_a_job_is_never_its_command_line(world):
    alive(world)
    kept(world)
    now(world)
    code, out, err = world.conduct("status", "--json")
    assert (code, err) == (0, "") and "private words" not in out and "6a.curl" not in out


def test_the_plain_status_does_not_look_it_is_for_json_alone(world):
    alive(world)
    now(world)
    code, _, err = world.conduct("status")
    assert (code, err) == (0, "") and "nettop" not in repr(world.calls()) and not os.path.exists(world.looks)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_look_that_cannot_be_kept_is_said_and_the_run_still_gives_its_answer(world, tmp_path):
    blocked = tmp_path / "a file"
    blocked.write_text("x")
    world.write_conf(f"LOOKS={blocked}/looks.json\n")
    alive(world)
    now(world)
    code, out, err = world.conduct("status", "--json")
    assert code == 0 and "the last look could not be kept in" in err and "looks.json" in err
    assert json.loads(out)["mailboxes"][0]["live"]["background"]["jobs"][0]["moving"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_kept_look_that_is_not_the_shape_is_no_look_and_is_written_over_by_a_good_one(world):
    alive(world)
    os.makedirs(os.path.dirname(world.looks), exist_ok=True)
    with open(world.looks, "w", encoding="utf-8") as f:
        f.write("{not json")
    now(world)
    assert background(world)["jobs"][0]["moving"] is None
    with open(world.looks, encoding="utf-8") as f:
        assert json.load(f)["at"] == "2026-10-18T09:40:00Z"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_whose_process_list_could_not_be_read_has_no_background_figure(world):
    alive(world)
    world.write_conf(f"PS={os.path.join(world.bin, 'no-such-ps')}\n")
    _, out, _ = world.conduct("status", "--json")
    assert json.loads(out)["mailboxes"][0]["live"]["background"] is None
