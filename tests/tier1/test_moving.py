"""Whether the jobs a session runs of its own are moving (Request 100, PLAN.md "Idle or working in the background", step 1): two looks at
the programs under each job, their processor time (`ps`) and their network bytes (`nettop`), a job counting as moving when either rose by
more than a small amount between them. Looks, command lines and figures are invented."""

import datetime

import pytest

from bernstein import moving

T0 = datetime.datetime(2026, 10, 18, 9, 40, 0, tzinfo=datetime.timezone.utc)
LIMITS = {"cpu": 0.1, "bytes": 100000, "still": 5}
SHELL = "/bin/zsh -c source /u/.claude/shell-snapshots/snapshot-zsh-1.sh && eval 'curl -O http://x/y' < /dev/null"


def at(seconds):
    return T0 + datetime.timedelta(seconds=seconds)


def job(pid=200, tree=(200, 201), command=SHELL):
    return {"pid": pid, "tree": list(tree), "command": command, "commands": {p: ("curl" if p == 201 else command) for p in tree}}


def look(cpu, net, jobs=None, seconds=0, moved=None):
    """A state as moving.step leaves it, built by hand: cpu {pid: seconds}, net {pid: bytes}."""
    jobs = jobs or [job()]
    commands = {p: c for j in jobs for p, c in j["commands"].items()}
    return {"at": f"{at(seconds):%Y-%m-%dT%H:%M:%SZ}",
            "procs": {str(p): {"cmd": commands[p], "cpu": cpu.get(p, 0), "net": net.get(p, 0) if net is not None else None}
                      for p in commands},
            "moved": moved or {}}


def step(cpu, net, before, jobs=None, seconds=15):
    return moving.step(jobs or [job()], cpu, net, before, at(seconds), LIMITS)


# --- reading what `ps` and `nettop` print ---

@pytest.mark.parametrize("text, found", [
    ("  200   0:00.37\n  201 12:34.56\n 7 1:02:03.40\n 8 2-03:04:05\n", {200: 0.37, 201: 754.56, 7: 3723.4, 8: 183845.0}),
    ("  200   not a time\nnonsense\n 5 0:01.00\n", {5: 1.0}), ("", {})])
def test_processor_time_is_read_in_seconds_from_what_ps_prints(text, found):
    assert moving.cpu_of(text) == pytest.approx(found)


NETTOP = ("time,,interface,state,bytes_in,bytes_out,rx_dupe,rx_ooo,re-tx,rtt_avg,rcvsize,tx_win,tc_class,tc_mgt,cc_algo,P,C,R,W,arch,\n"
          "20:34:09.795883,syslogd.565,,,0,40900,0,0,0,,,,,,,,,,,,\n"
          "20:34:09.795886,curl.201,,,22700000,1500,72,0,298,,,,,,,,,,,,\n"
          "20:34:09.795888,Some App.exe.77,,,10,20,0,0,0,,,,,,,,,,,,\n"
          "20:34:09.795889,broken,,,x,y,0,0\n")


def test_network_bytes_in_and_out_are_added_for_each_process_number_from_what_nettop_prints():
    assert moving.net_of(NETTOP) == {565: 40900, 201: 22701500, 77: 30}


def test_nothing_that_is_not_a_listing_is_read_as_one():
    assert moving.net_of("") == {} and moving.net_of("nettop: not allowed\n") == {}


# --- the verdict for each job ---

def test_with_no_look_before_nothing_is_said_either_way_and_the_look_is_kept():
    report, state = step({200: 0.0, 201: 5.0}, {200: 0, 201: 100}, None)
    assert report == [{"pid": 200, "command": SHELL, "moving": None, "cpu": None, "bytes": None, "still_minutes": None}]
    assert state["procs"]["201"] == {"cmd": "curl", "cpu": 5.0, "net": 100} and state["at"] == "2026-10-18T09:40:15Z"


def test_a_job_that_moved_by_the_network_alone_is_moving():
    before = look({200: 0.0, 201: 5.0}, {200: 0, 201: 1000})
    report, _ = step({200: 0.0, 201: 5.01}, {200: 0, 201: 22_700_000}, before)
    assert report[0]["moving"] is True and report[0]["bytes"] == 22_699_000 and report[0]["cpu"] == pytest.approx(0.01)


def test_a_job_that_moved_by_processor_time_alone_is_moving():
    before = look({200: 0.0, 201: 5.0}, {200: 0, 201: 1000})
    report, _ = step({200: 0.0, 201: 5.37}, {200: 0, 201: 1000}, before)
    assert report[0]["moving"] is True and report[0]["cpu"] == pytest.approx(0.37) and report[0]["bytes"] == 0


def test_a_job_that_moved_by_neither_is_not_moving_and_is_still_a_job():
    before = look({200: 0.0, 201: 5.0}, {200: 0, 201: 1000})
    report, _ = step({200: 0.0, 201: 5.03}, {200: 0, 201: 1100}, before)
    assert report[0]["moving"] is False


@pytest.mark.parametrize("cpu, net, expected", [(0.0999, 99999, False), (0.1, 0, True), (0.0, 100000, True), (0.05, 99999, False),
                                                (0.099, 100001, True)])
def test_the_limits_are_at_a_tenth_of_a_second_or_a_hundred_thousand_bytes_whichever_is_reached(cpu, net, expected):
    before = look({201: 5.0}, {201: 1000})
    report, _ = step({201: 5.0 + cpu}, {201: 1000 + net}, before)
    assert report[0]["moving"] is expected


def test_a_parent_that_sleeps_while_its_child_moves_is_moving_because_the_whole_tree_counts():
    before = look({200: 0.0, 201: 5.0}, {200: 0, 201: 0})
    report, _ = step({200: 0.0, 201: 6.0}, {200: 0, 201: 0}, before)
    assert report[0]["moving"] is True


def test_a_program_that_started_between_the_looks_counts_from_nothing():
    two = job(tree=(200, 201, 202))
    before = look({201: 5.0}, {201: 0}, jobs=[job()])
    report, _ = step({200: 0.0, 201: 5.0, 202: 0.4}, {200: 0, 201: 0, 202: 0}, before, jobs=[two])
    assert report[0]["moving"] is True and report[0]["cpu"] == pytest.approx(0.4)


def test_a_program_number_used_again_by_another_program_counts_from_nothing_not_from_the_old_figure():
    before = look({201: 900.0}, {201: 9_000_000})
    again = {"pid": 200, "tree": [200, 201], "command": SHELL, "commands": {200: SHELL, 201: "ffmpeg"}}
    report, _ = step({200: 0.0, 201: 0.02}, {200: 0, 201: 5}, before, jobs=[again])
    assert report[0]["moving"] is False and report[0]["cpu"] == pytest.approx(0.02) and report[0]["bytes"] == 5


def test_a_program_that_ended_between_the_looks_takes_nothing_off_what_the_others_did():
    two = job(tree=(200, 201, 202))
    before = look({201: 5.0, 202: 50.0}, {}, jobs=[two])
    report, _ = step({200: 0.0, 201: 5.2}, {}, before)
    assert report[0]["moving"] is True and report[0]["cpu"] == pytest.approx(0.2)


def test_a_figure_that_went_down_is_no_movement():
    before = look({201: 9.0}, {201: 5000})
    report, _ = step({201: 2.0}, {201: 10}, before)
    assert report[0]["moving"] is False and report[0]["cpu"] == 0 and report[0]["bytes"] == 0


def test_without_nettop_the_processor_alone_decides_and_the_bytes_are_none():
    before = look({201: 5.0}, None)
    report, _ = step({201: 5.5}, None, before)
    assert report[0]["moving"] is True and report[0]["bytes"] is None
    report, _ = step({201: 5.0}, None, before)
    assert report[0]["moving"] is False and report[0]["bytes"] is None


def test_a_gap_much_longer_than_fifteen_seconds_does_not_make_a_slow_creep_look_like_a_job_that_moves():
    before = look({201: 5.0}, {201: 0})
    report, _ = step({201: 6.0}, {201: 0}, before, seconds=3600)      # one second in an hour
    assert report[0]["moving"] is False and report[0]["cpu"] == pytest.approx(0.0042, abs=1e-4)
    report, _ = step({201: 6.0}, {201: 0}, before, seconds=15)
    assert report[0]["moving"] is True


def test_two_looks_closer_than_fifteen_seconds_are_not_made_to_count_for_more():
    before = look({201: 5.0}, {201: 0})
    report, _ = step({201: 5.09}, {201: 0}, before, seconds=2)
    assert report[0]["moving"] is False and report[0]["cpu"] == pytest.approx(0.09)


# --- what is left out ---

@pytest.mark.parametrize("command", ["/u/bin/lobster-mail wait --as x --session mac", "sleep 240", "/usr/bin/caffeinate -i", "/usr/bin/git status"])
def test_the_mail_watch_sleep_caffeinate_and_git_are_never_counted_as_movement(command):
    watch = {"pid": 200, "tree": [200, 201], "command": SHELL, "commands": {200: SHELL, 201: command}}
    before = look({201: 1.0}, {201: 0}, jobs=[watch])
    report, _ = step({201: 9.0}, {201: 9_000_000}, before, jobs=[watch])
    assert report[0]["moving"] is False and report[0]["cpu"] == 0 and report[0]["bytes"] == 0


# --- moving, then still ---

def test_a_job_that_moved_is_noted_and_one_that_has_stopped_says_for_how_long_in_whole_minutes():
    before = look({201: 5.0}, {201: 0}, moved={})
    report, state = step({201: 7.0}, {201: 0}, before, seconds=15)
    assert state["moved"] == {"200": "2026-10-18T09:40:15Z"} and report[0]["still_minutes"] is None
    later, _ = moving.step([job()], {201: 7.0}, {201: 0}, state, at(15 + 12 * 60 + 30), LIMITS)
    assert later[0]["moving"] is False and later[0]["still_minutes"] == 12


def test_a_job_never_seen_moving_has_no_still_time_and_a_new_look_keeps_the_old_note_while_it_stays_still():
    before = look({201: 5.0}, {201: 0}, moved={"200": "2026-10-18T09:30:00Z"})
    report, state = step({201: 5.0}, {201: 0}, before)
    assert report[0]["still_minutes"] == 10 and state["moved"] == {"200": "2026-10-18T09:30:00Z"}
    quiet, state = step({201: 5.0}, {201: 0}, look({201: 5.0}, {201: 0}))
    assert quiet[0]["still_minutes"] is None and state["moved"] == {}


def test_a_note_for_a_job_that_has_ended_is_dropped():
    before = look({201: 5.0}, {201: 0}, moved={"200": "2026-10-18T09:30:00Z", "999": "2026-10-18T09:30:00Z"})
    _, state = step({201: 5.0}, {201: 0}, before)
    assert list(state["moved"]) == ["200"]


def test_whether_it_has_been_still_long_enough_to_say_so_is_the_stillness_limit():
    assert moving.stilled(4, LIMITS) is False and moving.stilled(5, LIMITS) is True and moving.stilled(None, LIMITS) is False


# --- the looks file: only ever the programs under jobs, and anything odd is no look ---

@pytest.mark.parametrize("state", [None, "x", [], {"at": 5}, {"at": "2026-10-18T09:40:00Z"}, {"at": "2026-10-18T09:40:00Z", "procs": []},
                                   {"at": "yesterday", "procs": {}, "moved": {}}])
def test_a_looks_file_that_is_not_the_shape_is_no_look_before(state):
    report, _ = moving.step([job()], {201: 5.0}, {201: 0}, moving.shaped(state), at(15), LIMITS)
    assert report[0]["moving"] is None


def test_the_state_kept_holds_only_the_programs_under_the_jobs():
    _, state = step({200: 0.0, 201: 5.0, 999: 1.0}, {200: 0, 201: 1, 999: 2}, None)
    assert sorted(state["procs"]) == ["200", "201"]


# --- a look closer than fifteen seconds to the one kept says what that one said, and leaves it in place ---

def test_a_full_comparison_keeps_its_verdicts_with_the_look_for_the_next_run_to_use():
    before = look({201: 5.0}, {201: 0})
    _, state = step({201: 5.5}, {201: 0}, before)
    assert state["verdicts"] == {"200": {"moving": True, "cpu": pytest.approx(0.5), "bytes": 0}}


def test_two_looks_less_than_fifteen_seconds_apart_give_what_the_kept_look_said_and_do_not_replace_it():
    before = dict(look({201: 5.0}, {201: 0}), verdicts={"200": {"moving": True, "cpu": 0.5, "bytes": 3000}})
    report, state = step({201: 5.0}, {201: 0}, before, seconds=4)           # nothing moved in these four seconds
    assert report[0]["moving"] is True and report[0]["cpu"] == 0.5 and report[0]["bytes"] == 3000
    assert state["at"] == before["at"] and state["procs"] == before["procs"]


def test_with_no_kept_verdict_a_short_gap_is_compared_as_it_is_and_the_kept_look_still_stays():
    before = look({201: 5.0}, {201: 0})
    report, state = step({201: 5.5}, {201: 0}, before, seconds=4)
    assert report[0]["moving"] is True and state["at"] == before["at"]


def test_a_job_with_no_kept_verdict_among_those_kept_is_compared_as_it_is():
    before = dict(look({201: 5.0}, {201: 0}), verdicts={"999": {"moving": False, "cpu": 0, "bytes": 0}})
    report, _ = step({201: 5.5}, {201: 0}, before, seconds=4)
    assert report[0]["moving"] is True


# --- a job begun since a look that is long ago (Request 134, 9 d) ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_begun_since_a_look_long_ago_is_not_yet_known_where_it_does_not_show_that_it_moves():
    before = look({200: 0.0, 201: 5.0}, {200: 0, 201: 0})
    new = {"pid": 300, "tree": [300], "command": "render", "commands": {300: "render"}}
    report, state = step({200: 0.0, 201: 5.0, 300: 6.0}, {200: 0, 201: 0, 300: 0}, before, jobs=[job(), new], seconds=3600)
    assert [one["moving"] for one in report] == [False, None]
    assert "300" not in state["moved"]


def test_a_job_begun_since_a_look_just_now_is_judged_as_before():
    before = look({200: 0.0, 201: 5.0}, {200: 0, 201: 0})
    new = {"pid": 300, "tree": [300], "command": "render", "commands": {300: "render"}}
    report, _ = step({300: 0.01}, {300: 0}, before, jobs=[new], seconds=15)
    assert report[0]["moving"] is False
    report, _ = step({300: 600.0}, {300: 0}, before, jobs=[new], seconds=3600)
    assert report[0]["moving"] is True
