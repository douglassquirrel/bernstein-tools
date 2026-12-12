"""conduct watch: return the moment a project on a task's path needs attention (PLAN.md, "`conduct watch`", Settled 200).
claude, lobster-mail, server-up and server-card are the stand-ins; every project, session, transcript and job is invented."""

import datetime
import json
import os
import subprocess
import sys

import pytest
from conftest import NOW, tree
from test_conduct_status import entry
from test_status_server import set_up

SID = "00000000-0000-4000-8000-000000000000"
OTHER = "11111111-1111-4111-8111-111111111111"
NAME = "soups-tools · 18 October"
EPOCH = NOW.timestamp()
WAITING = "waiting for the code"
CONDUCT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "conduct")


def soups(world, duty="fresh", pace="normal"):
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", duty, pace=pace)])
    world.new_mail("soups-tools", [])
    return folder


def alive(world, folder, status, sid=SID, name=NAME):
    world.live([{"pid": 4242, "cwd": folder, "kind": "interactive", "startedAt": 1792051200000, "sessionId": sid,
                 "name": name, "status": status}])


def transcript(world, content, when="2026-10-18T09:12:00.000Z", sid=SID):
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder")
    os.makedirs(folder, exist_ok=True)
    rows = [{"type": "user", "message": {"content": "private words"}},
            {"type": "assistant", "isSidechain": False, "timestamp": when, "message": {"content": content}}]
    with open(os.path.join(folder, sid + ".jsonl"), "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(row) + "\n" for row in rows))


ASKING = [{"type": "text", "text": "One question."}, {"type": "tool_use", "id": "t1", "name": "AskUserQuestion",
                                                       "input": {}}]
DONE = [{"type": "text", "text": "It is done."}]


def state_file(world):
    return os.path.join(world.home, ".bernstein", "watch-state.json")


def watch(world, *argv, sleep=None):
    return world.conduct("watch", *argv, sleep=sleep)


def at_question(world):
    folder = soups(world)
    alive(world, folder, "waiting")
    transcript(world, ASKING)
    return folder


QUESTION_LINE = ('soups-tools: its session "soups-tools · 18 October" is waiting for Squirrel at a question '
                 "(since 2026-10-18T09:12:00Z)\n")


def nothing_in(seconds, names="soups-tools"):
    return f"conduct watch: nothing needed attention in {seconds} seconds ({names})\n"


# --- what it refuses ---

def test_a_project_it_does_not_know_is_refused_before_anything_is_read(world):
    soups(world)
    code, out, err = watch(world, "soups-tools", "no-such-tools")
    assert (code, out) == (3, "")
    assert err.startswith("conduct: no project no-such-tools in ")
    assert world.calls() == [] and not os.path.exists(state_file(world))


@pytest.mark.parametrize("argv, words", [((), "the following arguments are required: PROJECT"),
                                         (("soups-tools", "--timeout", "-1"), "--timeout is a number of seconds"),
                                         (("soups-tools", "--card"), "--card needs SERVER_TOOLS and SERVER_SETTINGS")])
def test_no_project_a_negative_timeout_or_a_card_not_set_up_is_exit_2(world, argv, words):
    soups(world)
    code, out, err = watch(world, *argv)
    assert (code, out) == (2, "") and words in err
    assert world.calls() == []


def test_help_names_watch_and_its_flags(world):
    code, out, _ = world.conduct("--help")
    assert code == 0 and "conduct watch PROJECT [PROJECT ...] [--card] [--timeout SECONDS] [--json]" in out
    code, out, _ = world.conduct("watch", "--help")
    assert code == 0 and "--card" in out and "--timeout" in out and "--json" in out


# --- a session waiting for Squirrel ---

def test_a_session_at_a_question_is_said_at_once_with_exit_0(world):
    at_question(world)
    slept = []
    code, out, err = watch(world, "soups-tools", sleep=slept.append)
    assert (code, out, err, slept) == (0, QUESTION_LINE, "", [])


def test_an_approval_waiting_is_said_with_its_tool(world):
    folder = soups(world)
    alive(world, folder, "waiting")
    transcript(world, [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls"}}])
    code, out, _ = watch(world, "soups-tools")
    assert (code, out) == (0, ('soups-tools: its session "soups-tools · 18 October" is waiting for Squirrel to approve a '
                              "call of Bash (since 2026-10-18T09:12:00Z)\n"))


def test_a_question_said_is_not_said_again_and_once_answered_and_asked_again_it_is(world):
    at_question(world)
    assert watch(world, "soups-tools")[0] == 0
    code, out, err = watch(world, "soups-tools", "--timeout", "10")
    assert (code, out, err) == (5, "", nothing_in(10))
    transcript(world, ASKING, when="2026-10-18T09:35:00.000Z")          # answered, and a new question
    code, out, _ = watch(world, "soups-tools", "--timeout", "10")
    assert (code, out) == (0, QUESTION_LINE.replace("09:12:00Z", "09:35:00Z"))


def test_a_state_gone_and_come_back_is_said_again(world):
    folder = at_question(world)
    assert watch(world, "soups-tools")[0] == 0
    alive(world, folder, "busy")
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5
    alive(world, folder, "waiting")
    assert watch(world, "soups-tools", "--timeout", "10")[:2] == (0, QUESTION_LINE)


def test_an_event_that_comes_later_is_said_at_the_look_after_it_every_watch_every_seconds(world):
    folder = soups(world)
    alive(world, folder, "busy")
    transcript(world, ASKING)
    world.write_conf("WATCH_EVERY=7\n")
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        if len(slept) == 2:
            alive(world, folder, "waiting")
    code, out, _ = watch(world, "soups-tools", "--timeout", "60", sleep=sleep)
    assert (code, out, slept) == (0, QUESTION_LINE, [7, 7])


def test_an_idle_session_whose_last_reply_is_a_question_is_said_and_one_that_is_not_is_not(world):
    folder = soups(world)
    alive(world, folder, "idle")
    transcript(world, [{"type": "text", "text": "Shall I send it?"}])
    code, out, _ = watch(world, "soups-tools")
    assert (code, out) == (0, ('soups-tools: its session "soups-tools · 18 October" is idle, and its last reply ends with '
                              "a question (since 2026-10-18T09:12:00Z)\n"))
    transcript(world, DONE, when="2026-10-18T09:20:00.000Z")
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


def test_an_idle_session_with_no_transcript_is_said_once_as_not_known(world):
    folder = soups(world)
    alive(world, folder, "idle")
    code, out, err = watch(world, "soups-tools", "--timeout", "20")
    assert (code, out) == (5, "")
    assert err == ('conduct watch: soups-tools: the transcript of its session "soups-tools · 18 October" cannot be found: '
                   "whether it asked a question is not known\n" + nothing_in(20))


# --- the mail and the duty ---

def test_mail_to_bernstein_from_a_named_project_is_said_and_from_another_is_not(world):
    soups(world)
    world.waiting([("stews-tools", "2026-10-18T09:31:00Z", "Re: Request 8"),
                   ("soups-tools", "2026-10-18T09:30:00Z", "Re: Request 7: done")])
    code, out, _ = watch(world, "soups-tools")
    assert (code, out) == (0, 'soups-tools: mail to bernstein: "Re: Request 7: done" (since 2026-10-18T09:30:00Z)\n')
    checks = [c["args"] for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][:3] == ["check", "--as", "bernstein"]]
    assert checks == [["check", "--as", "bernstein", "--json", "--root", world.mail]]
    world.waiting([("stews-tools", "2026-10-18T09:31:00Z", "Re: Request 8")])
    os.remove(state_file(world))
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


def test_a_stale_duty_with_a_session_alive_is_said_as_not_watching_but_not_at_the_relaxed_pace_or_with_none_alive(world):
    folder = soups(world, "stale")
    alive(world, folder, "busy")
    code, out, _ = watch(world, "soups-tools")
    assert (code, out) == (0, ("soups-tools: its session is alive but not watching mail (its duty is stale, last beat "
                              "2026-10-18T09:30:00Z) (since 2026-10-18T09:30:00Z)\n"))
    os.remove(state_file(world))
    soups(world, "stale", pace="relaxed")
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5
    soups(world, "stale")
    world.live([])
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


def test_several_events_are_said_together_oldest_first_and_a_name_twice_counts_once(world):
    folder = at_question(world)
    world.project("stews-tools", "code", sister="")
    world.listing([entry("soups-tools", "fresh"), entry("stews-tools", "stale")])
    world.new_mail("stews-tools", [])
    world.waiting([("stews-tools", "2026-10-18T09:01:00Z", "Re: Request 8")])
    assert folder
    code, out, _ = watch(world, "soups-tools", "stews-tools", "soups-tools")
    assert (code, out) == (0, 'stews-tools: mail to bernstein: "Re: Request 8" (since 2026-10-18T09:01:00Z)\n'
                           + QUESTION_LINE)


def test_a_cowork_project_is_said_at_the_start_and_only_its_mail_is_watched(world):
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.listing([entry("recipes", "stale")])
    world.new_mail("recipes", [])
    world.waiting([("recipes", "2026-10-18T09:30:00Z", "Re: Wake")])
    code, out, err = watch(world, "recipes")
    assert (code, out) == (0, 'recipes: mail to bernstein: "Re: Wake" (since 2026-10-18T09:30:00Z)\n')
    assert err == ("conduct watch: recipes runs in Claude Cowork: its session cannot be seen from the Mac, so only its "
                   "mail is watched\n")


# --- the card ---

def card(world, queue, up="up"):
    settings = set_up(world)
    world.server(up={"server": "aws", "state": up, "up_seconds": 97189}, card=queue)
    return settings


def job(ident, who, name, added, size=600):
    return {"id": ident, "who": who, "name": name, "added": added, "state": "waiting", "size": size, "limit": size,
            "stoppable": False}


LONG_RUNNING = {"id": 930, "who": "stews-tools", "name": "check", "started": EPOCH - 3000, "size": 7200, "limit": 7200,
                "stoppable": True, "state": "running"}


def test_with_card_jobs_waiting_and_none_running_past_the_setting_is_said(world):
    soups(world)
    card(world, {"running": None, "waiting": [job(4, "soups-tools", "a", EPOCH - 1500)], "ended": [],
                 "reservation": None})
    code, out, _ = watch(world, "soups-tools", "--card")
    assert (code, out) == (0, "card: nothing has run for 25 minutes while 1 job waits (since 2026-10-18T09:15:00Z)\n")
    assert [(c["prog"], c["args"]) for c in world.calls() if c["prog"].startswith("server")] == [
        ("server-up", ["--json"]), ("server-card", ["status", "--json"])]


def test_with_card_a_short_job_behind_a_long_one_that_has_not_given_way_is_said(world):
    soups(world)
    card(world, {"running": LONG_RUNNING, "waiting": [job(939, "soups-tools", "picture", EPOCH - 720),
                                                      job(936, "soups-tools", "write", EPOCH - 3000, size=7200)],
                 "ended": [], "reservation": None})
    code, out, _ = watch(world, "soups-tools", "--card")
    assert (code, out) == (0, ('soups-tools: card job 939 "picture" (short) has waited 12 minutes behind job 930 '
                              "(stews-tools), a long job that can be stopped and has not given way "
                              "(since 2026-10-18T09:28:00Z)\n"))


def test_with_card_the_line_between_short_and_long_is_the_setting_card_short(world):
    soups(world)
    settings = card(world, {"running": LONG_RUNNING, "waiting": [job(939, "soups-tools", "picture", EPOCH - 720)],
                            "ended": [], "reservation": None})
    world.write_conf(f"SERVER_TOOLS={world.bin}\nSERVER_SETTINGS={settings}\nCARD_SHORT=5\n")
    assert watch(world, "soups-tools", "--card", "--timeout", "10")[0] == 5      # a ten-minute job is long at 5


OLDER_CARD = "conduct watch: the card gives no short (an older card): CARD_SHORT, {} minutes, is used\n"


def test_with_card_a_card_that_gives_no_short_is_said_once_with_card_short(world):
    soups(world)
    card(world, {"running": LONG_RUNNING, "waiting": [], "ended": [], "reservation": None})
    code, _, err = watch(world, "soups-tools", "--card", "--timeout", "240")
    assert (code, err) == (5, OLDER_CARD.format(30) + nothing_in(240))


def test_with_card_the_card_s_own_short_wins_and_card_short_set_is_said_to_be_ignored_with_its_line(world):
    soups(world)
    settings = card(world, {"running": dict(LONG_RUNNING, short=False), "short": 600, "ended": [], "reservation": None,
                            "waiting": [dict(job(939, "soups-tools", "picture", EPOCH - 720, size=7200), short=True)]})
    world.write_conf(f"SERVER_TOOLS={world.bin}\nSERVER_SETTINGS={settings}\n# a comment\nCARD_SHORT=5\n")
    code, out, err = watch(world, "soups-tools", "--card")
    assert code == 0 and out.startswith('soups-tools: card job 939 "picture" (short) has waited 12 minutes')
    assert err == (f"conduct watch: CARD_SHORT on line 10 of {world.conf} is ignored: the card says which jobs are short; "
                   "take the line out\n")


def test_with_card_the_card_s_short_and_no_card_short_line_says_nothing_on_stderr(world):
    soups(world)
    card(world, {"running": dict(LONG_RUNNING, short=False), "short": 600, "ended": [], "reservation": None,
                 "waiting": [dict(job(939, "soups-tools", "picture", EPOCH - 720, size=7200), short=True)]})
    code, out, err = watch(world, "soups-tools", "--card")
    assert (code, err) == (0, "") and out.startswith('soups-tools: card job 939 "picture" (short)')


def test_with_card_a_wait_under_the_setting_is_not_said_and_the_card_is_asked_every_watch_card_every_minutes(world):
    soups(world)
    settings = card(world, {"running": None, "waiting": [job(4, "soups-tools", "a", EPOCH - 300)], "ended": [],
                 "reservation": None})
    world.write_conf(f"SERVER_TOOLS={world.bin}\nSERVER_SETTINGS={settings}\nWATCH_EVERY=60\nWATCH_CARD_EVERY=2\nCARD_WAIT=10\n")
    code, _, _ = watch(world, "soups-tools", "--card", "--timeout", "240")
    assert code == 5
    assert [c["prog"] for c in world.calls() if c["prog"] == "server-card"] == ["server-card"] * 3


def test_with_card_a_server_not_up_asks_no_queue_and_is_no_event(world):
    soups(world)
    card(world, None, up="not answering")
    code, _, err = watch(world, "soups-tools", "--card", "--timeout", "10")
    assert (code, err) == (5, nothing_in(10))
    assert "server-card" not in [c["prog"] for c in world.calls()]


def test_with_card_a_queue_that_cannot_be_read_is_said_once_and_the_rest_goes_on(world):
    soups(world)
    settings = card(world, "not json")
    world.write_conf(f"SERVER_TOOLS={world.bin}\nSERVER_SETTINGS={settings}\nWATCH_CARD_EVERY=1\n")
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        if len(slept) == 12:
            world.waiting([("soups-tools", "2026-10-18T09:30:00Z", "Re: Request 7")])
    code, out, err = watch(world, "soups-tools", "--card", "--timeout", "600", sleep=sleep)
    assert (code, out) == (0, 'soups-tools: mail to bernstein: "Re: Request 7" (since 2026-10-18T09:30:00Z)\n')
    assert err == ("conduct watch: the card cannot be read (server-card status --json did not print the expected JSON): "
                   "going on with the rest\n")


# --- a source that cannot be read ---

def test_a_listing_that_cannot_be_read_is_said_once_and_the_mail_is_still_watched(world):
    soups(world)
    world.fail("claude:agents")
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        if len(slept) == 3:
            world.waiting([("soups-tools", "2026-10-18T09:30:00Z", "Re: Request 7")])
    code, out, err = watch(world, "soups-tools", "--timeout", "100", sleep=sleep)
    assert (code, out) == (0, 'soups-tools: mail to bernstein: "Re: Request 7" (since 2026-10-18T09:30:00Z)\n')
    assert err == ("conduct watch: the listing of live sessions cannot be read (claude agents --json failed (exit 1)): "
                   "going on with the rest\n")


def test_a_source_read_again_and_lost_again_is_said_again(world):
    soups(world)
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        world.fail("lobster-mail:check" if len(slept) in (1, 3) else "nothing")
    code, _, err = watch(world, "soups-tools", "--timeout", "40", sleep=sleep)
    lost = ("conduct watch: bernstein's new mail cannot be read (lobster-mail check --as bernstein failed (exit 1)): "
            "going on with the rest\n"
            "conduct watch: soups-tools's new mail cannot be read (lobster-mail check --as soups-tools failed (exit 1)): "
            "going on with the rest\n")        # each watched mailbox is a source of its own too (Settled 205)
    assert (code, err) == (5, lost + lost + nothing_in(40))


def test_a_state_kept_while_its_source_is_unread_is_not_said_again_when_it_is_read(world):
    at_question(world)
    assert watch(world, "soups-tools")[0] == 0
    world.fail("claude:agents")
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5
    world.fail("nothing")
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


# --- the time, the JSON and the state file ---

def test_with_no_event_it_looks_until_the_timeout_and_returns_5(world):
    soups(world)
    world.write_conf("WATCH_EVERY=3\n")
    slept = []
    code, out, err = watch(world, "soups-tools", "--timeout", "8", sleep=slept.append)
    assert (code, out, err, slept) == (5, "", nothing_in(8), [3, 3, 2])
    assert [c["args"][0] for c in world.calls() if c["prog"] == "claude"] == ["agents"] * 4


def test_json_says_the_events_and_what_could_not_be_read(world):
    at_question(world)
    world.fail("lobster-mail:check")
    code, out, _ = watch(world, "soups-tools", "--json")
    assert code == 0
    assert json.loads(out) == {"events": [{"project": "soups-tools", "kind": "waiting", "since": "2026-10-18T09:12:00Z",
                                           "what": 'its session "soups-tools · 18 October" is waiting for Squirrel at a '
                                                   "question"}],
                               "unread": [{"source": "bernstein's new mail",
                                           "why": "lobster-mail check --as bernstein failed (exit 1)"},
                                          {"source": "soups-tools's new mail",        # a source of its own (Settled 205)
                                           "why": "lobster-mail check --as soups-tools failed (exit 1)"}],
                               "timed_out": False}


def test_json_at_the_timeout_is_exit_5_with_no_events(world):
    soups(world)
    code, out, err = watch(world, "soups-tools", "--json", "--timeout", "10")
    assert (code, err) == (5, "")
    assert json.loads(out) == {"events": [], "unread": [], "timed_out": True}


def test_the_state_file_is_where_the_setting_says_and_one_unreadable_is_said_and_taken_as_empty(world, tmp_path):
    at_question(world)
    path = tmp_path / "my state.json"
    path.write_text("not json")
    world.write_conf(f"WATCH_STATE={path}\n")
    code, out, err = watch(world, "soups-tools")
    assert (code, out) == (0, QUESTION_LINE)
    assert err == (f"conduct watch: {path} is not the expected JSON: it is taken as empty, so what an earlier watch said "
                   "may be said again\n")
    assert json.loads(path.read_text()) == {"said": {f"waiting|soups-tools|{SID}|2026-10-18T09:12:00Z": {
        "project": "soups-tools", "needs": ["live"]}}}


def test_a_state_file_that_cannot_be_written_is_said_after_the_events_and_the_exit_is_still_0(world, tmp_path):
    at_question(world)
    blocked = tmp_path / "a file"
    blocked.write_text("")
    world.write_conf(f"WATCH_STATE={blocked}/watch-state.json\n")
    code, out, err = watch(world, "soups-tools")
    assert (code, out) == (0, QUESTION_LINE)
    read, written = err.splitlines(keepends=True)       # under a file, it cannot be read either: said at the start
    assert read == (f"conduct watch: {blocked}/watch-state.json cannot be read (Not a directory): it is taken as empty, "
                    "so what an earlier watch said may be said again\n")
    assert written.startswith(f"conduct watch: {blocked}/watch-state.json cannot be written (") and written.endswith(
        "): what was said may be said again\n")


def test_it_writes_nothing_but_its_state_and_runs_only_what_reads(world):
    folder = at_question(world)
    world.project("stews-tools", "code", sister="")
    set_up(world)
    world.server(up={"server": "aws", "state": "up"}, card={"running": None, "waiting": [], "ended": [],
                                                           "reservation": None})
    before = tree(world.home)
    code, _, _ = watch(world, "soups-tools", "stews-tools", "--card")
    assert code == 0
    after = tree(world.home)
    assert set(after) - set(before) == {os.path.relpath(state_file(world), world.home)}
    assert {k: v for k, v in after.items() if k in before} == before
    assert sorted({(c["prog"], c["args"][0]) for c in world.calls()}) == [
        ("claude", "agents"), ("lobster-mail", "check"), ("lobster-mail", "duty"), ("server-card", "status"),
        ("server-up", "--json")]
    assert folder


def test_run_as_a_program_it_times_out_on_the_real_clock(world):
    soups(world)
    world.write_conf("WATCH_EVERY=1\n")
    env = {"PATH": world.bin + os.pathsep + "/usr/bin:/bin", "HOME": world.home, "BERNSTEIN_CONF": world.conf}
    done = subprocess.run([sys.executable, CONDUCT, "watch", "soups-tools", "--timeout", "1"], env=env,
                          capture_output=True, text=True, timeout=30, check=False)
    assert (done.returncode, done.stdout, done.stderr) == (5, "", nothing_in(1))


# --- the other sources that cannot be read ---

def lost(source, why):
    return f"conduct watch: {source} cannot be read ({why}): going on with the rest\n"


def test_a_duty_listing_that_cannot_be_read_is_said_once_and_the_sessions_are_still_watched(world):
    at_question(world)
    world.fail("lobster-mail:duty")
    code, out, err = watch(world, "soups-tools")
    assert (code, out) == (0, QUESTION_LINE)
    assert err == lost("the duty listing", "lobster-mail duty status --all failed (exit 1)")


@pytest.mark.parametrize("printed", ["not json", '{"not": "a list"}'])
def test_new_mail_not_the_shape_expected_is_said_as_unread(world, printed):
    soups(world)
    world.waiting(printed)
    code, _, err = watch(world, "soups-tools", "--timeout", "10")
    assert (code, err) == (5, lost("bernstein's new mail", "lobster-mail check --json did not print the expected JSON")
                           + nothing_in(10))


@pytest.mark.parametrize("failing, why", [("server-up", "server-up --json failed (exit 1)"),
                                          ("server-card", "server-card status --json failed (exit 1)")])
def test_with_card_server_up_or_server_card_failing_is_said_as_the_card_unread(world, failing, why):
    soups(world)
    card(world, {"running": None, "waiting": [], "ended": [], "reservation": None})
    with open(os.path.join(world.bin, f"{failing}-exit"), "w") as f:
        f.write("1")
    code, _, err = watch(world, "soups-tools", "--card", "--timeout", "10")
    assert (code, err) == (5, lost("the card", why) + nothing_in(10))


def test_a_state_file_that_cannot_be_written_twice_in_one_watch_is_said_once(world, tmp_path):
    folder = soups(world)
    alive(world, folder, "busy")
    transcript(world, ASKING)
    kept = tmp_path / "kept"
    kept.mkdir()
    (kept / "watch-state.json").write_text(json.dumps({"said": {"waiting|soups-tools|gone|x": {
        "project": "soups-tools", "needs": ["live"]}}}))
    kept.chmod(0o555)
    world.write_conf(f"WATCH_STATE={kept}/watch-state.json\n")

    def sleep(seconds):
        alive(world, folder, "waiting")
    try:
        code, out, err = watch(world, "soups-tools", "--timeout", "60", sleep=sleep)
    finally:
        kept.chmod(0o755)
    assert (code, out) == (0, QUESTION_LINE)
    assert err.count("cannot be written") == 1


# --- the context window (Request 66, Settled 202) ---

def at_percent(world, percent, when="2026-10-18T09:12:00.000Z", sid=SID):
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder")
    os.makedirs(folder, exist_ok=True)
    row = {"type": "assistant", "isSidechain": False, "timestamp": when,
           "message": {"content": [{"type": "text", "text": "Working."}],
                       "usage": {"input_tokens": 0, "cache_creation_input_tokens": 0,
                                 "cache_read_input_tokens": percent * 10000}}}
    with open(os.path.join(folder, sid + ".jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def context_line(percent, since="2026-10-18T09:12:00Z", name=NAME):
    return f'soups-tools: its session "{name}" is at {percent}% of its context window (since {since})\n'


def test_a_live_session_is_said_once_at_each_level_its_context_window_reaches(world):
    folder = soups(world)
    alive(world, folder, "busy")
    at_percent(world, 59)
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5
    at_percent(world, 61)
    assert watch(world, "soups-tools", "--timeout", "10")[:2] == (0, context_line(61))
    at_percent(world, 66, when="2026-10-18T09:20:00.000Z")
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5           # 60 is said already
    at_percent(world, 72, when="2026-10-18T09:25:00.000Z")
    assert watch(world, "soups-tools", "--timeout", "10")[:2] == (0, context_line(72, "2026-10-18T09:25:00Z"))


def test_a_new_session_in_the_folder_starts_afresh(world):
    folder = soups(world)
    alive(world, folder, "busy")
    at_percent(world, 83)
    assert watch(world, "soups-tools")[:2] == (0, context_line(83))
    alive(world, folder, "busy", sid=OTHER, name="soups-tools · next")
    at_percent(world, 20, sid=OTHER)
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5
    at_percent(world, 61, sid=OTHER)
    assert watch(world, "soups-tools", "--timeout", "10")[:2] == (0, context_line(61, name="soups-tools · next"))


def test_the_levels_follow_context_warn_and_context_window(world):
    folder = soups(world)
    alive(world, folder, "busy")
    at_percent(world, 26)                                   # 260,000 tokens: 52% of a window of 500,000
    world.write_conf("CONTEXT_WARN=50\nCONTEXT_WINDOW=500000\n")
    assert watch(world, "soups-tools")[:2] == (0, context_line(52))
    assert json.loads(state_file_text(world))["said"] == {
        f"context|soups-tools|{SID}|50": {"project": "soups-tools", "needs": ["live"]}}


def test_json_gives_the_figure_and_a_transcript_not_found_says_nothing(world):
    folder = soups(world)
    alive(world, folder, "busy")
    code, _, err = watch(world, "soups-tools", "--timeout", "10")
    assert (code, err) == (5, nothing_in(10))
    at_percent(world, 91)
    code, out, _ = watch(world, "soups-tools", "--json")
    assert code == 0 and json.loads(out)["events"] == [{
        "project": "soups-tools", "kind": "context", "since": "2026-10-18T09:12:00Z", "percent": 91,
        "what": 'its session "soups-tools · 18 October" is at 91% of its context window'}]


def state_file_text(world):
    with open(state_file(world), encoding="utf-8") as f:
        return f.read()


# --- mail unread in a watched project's mailbox (Request 71, Settled 205) ---

def minutes_ago(minutes):
    return f"{NOW - datetime.timedelta(minutes=minutes):%Y-%m-%dT%H:%M:%SZ}"


def unread_line(minutes, since, name="soups-tools"):
    return f'{name}: mail waits unread for {minutes} minutes: "Request 30" from film-director (since {since})\n'


def test_mail_unread_past_the_limit_is_said_once_and_the_mailbox_is_read_with_check(world):
    soups(world)
    world.new_mail("soups-tools", [("m1", "film-director", minutes_ago(11), "Request 30")])
    code, out, _ = watch(world, "soups-tools")
    assert (code, out) == (0, unread_line(11, "2026-10-18T09:29:00Z"))
    assert ["check", "--as", "soups-tools", "--json", "--root", world.mail] in [
        c["args"] for c in world.calls() if c["prog"] == "lobster-mail"]
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


def test_mail_under_the_limit_or_claimed_says_nothing_and_said_later_once_it_is_past(world):
    soups(world)
    world.new_mail("soups-tools", [("m1", "film-director", minutes_ago(9), "Request 30")])
    slept = []

    def sleep(seconds):
        slept.append(seconds)
    code, out, _ = watch(world, "soups-tools", "--timeout", "120", sleep=sleep)
    assert (code, out, len(slept)) == (0, unread_line(10, "2026-10-18T09:31:00Z"), 7)      # past 10 at 09:41:10
    world.new_mail("soups-tools", [])
    os.remove(state_file(world))
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


@pytest.mark.parametrize("pace, minutes, said", [("eager", 6, True), ("normal", 11, True)])
def test_the_limit_follows_the_pace(world, pace, minutes, said):
    soups(world, pace=pace)
    world.new_mail("soups-tools", [("m1", "film-director", minutes_ago(minutes), "Request 30")])
    assert watch(world, "soups-tools", "--timeout", "10")[0] == (0 if said else 5)


def test_mail_unread_warn_sets_the_normal_limit(world):
    soups(world)
    world.new_mail("soups-tools", [("m1", "film-director", minutes_ago(11), "Request 30")])
    world.write_conf("MAIL_UNREAD_WARN=20\n")
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


@pytest.mark.parametrize("printed", ["not json", "{}"])
def test_a_mailbox_that_cannot_be_read_is_said_once_by_its_name(world, printed):
    soups(world)
    world.new_mail("soups-tools", printed)
    code, _, err = watch(world, "soups-tools", "--timeout", "20")
    assert (code, err) == (5, "conduct watch: soups-tools's new mail cannot be read (lobster-mail check --json did not "
                              "print the expected JSON): going on with the rest\n" + nothing_in(20))


def test_a_cowork_project_s_unread_mail_is_said_too_and_json_gives_the_kind(world):
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.listing([entry("recipes", "fresh")])
    world.new_mail("recipes", [("m1", "bernstein", minutes_ago(12), "Request 30")])
    code, out, _ = watch(world, "recipes", "--json")
    assert code == 0 and json.loads(out)["events"] == [{
        "project": "recipes", "kind": "unread", "since": "2026-10-18T09:28:00Z",
        "what": 'mail waits unread for 12 minutes: "Request 30" from bernstein'}]


def test_at_the_relaxed_pace_unread_mail_is_never_said(world):
    # A guard on the new code: it says nothing before the code too, so it is checked by breaking the code (the diary).
    soups(world, pace="relaxed")
    world.new_mail("soups-tools", [("m1", "film-director", minutes_ago(60), "Request 30")])
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


def test_while_the_duty_listing_cannot_be_read_the_pace_is_not_known_and_unread_mail_is_not_said(world):
    soups(world, pace="relaxed")
    world.new_mail("soups-tools", [("m1", "film-director", minutes_ago(60), "Request 30")])
    world.fail("lobster-mail:duty")
    code, out, err = watch(world, "soups-tools", "--timeout", "10")
    assert (code, out) == (5, "")
    assert err == ("conduct watch: the duty listing cannot be read (lobster-mail duty status --all failed (exit 1)): going "
                   "on with the rest\n" + nothing_in(10))


# --- --problems: only what is wrong (Request 76, Settled 207) ---

def problems(world, *argv, sleep=None):
    return watch(world, "soups-tools", "--problems", *argv, sleep=sleep)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_problems_a_young_question_is_not_said_and_one_past_question_wait_is_said_once(world):
    folder = soups(world)
    alive(world, folder, "waiting")
    transcript(world, ASKING, when="2026-10-18T09:30:00.000Z")                  # 10 minutes
    assert problems(world, "--timeout", "10")[:2] == (5, "")
    transcript(world, ASKING, when="2026-10-18T08:39:00.000Z")                  # 61 minutes
    code, out, _ = problems(world)
    assert (code, out) == (0, ('soups-tools: its session "soups-tools · 18 October" has waited 61 minutes for Squirrel at a '
                              "question (since 2026-10-18T08:39:00Z)\n"))
    assert problems(world, "--timeout", "10")[0] == 5


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_problems_an_idle_question_past_the_limit_is_said_and_question_wait_sets_it(world):
    folder = soups(world)
    alive(world, folder, "idle")
    transcript(world, [{"type": "text", "text": "Shall I send it?"}], when="2026-10-18T09:09:00.000Z")   # 31 minutes
    assert problems(world, "--timeout", "10")[0] == 5
    world.write_conf("QUESTION_WAIT=30\n")
    code, out, _ = problems(world)
    assert (code, out) == (0, ('soups-tools: its session "soups-tools · 18 October" has waited 31 minutes on the question its '
                              "last reply ends with (since 2026-10-18T09:09:00Z)\n"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_problems_mail_to_bernstein_is_not_said_but_mail_unread_is(world):
    soups(world)
    world.waiting([("soups-tools", "2026-10-18T09:30:00Z", "Re: Request 7: done")])
    assert problems(world, "--timeout", "10")[:2] == (5, "")
    world.new_mail("soups-tools", [("m1", "film-director", minutes_ago(11), "Request 30")])
    assert problems(world)[:2] == (0, unread_line(11, "2026-10-18T09:29:00Z"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_problems_the_context_is_said_only_from_problem_context(world):
    folder = soups(world)
    alive(world, folder, "busy")
    at_percent(world, 72)
    assert problems(world, "--timeout", "10")[0] == 5
    at_percent(world, 82, when="2026-10-18T09:30:00.000Z")
    assert problems(world)[:2] == (0, context_line(82, "2026-10-18T09:30:00Z"))
    os.remove(state_file(world))
    world.write_conf("PROBLEM_CONTEXT=70\n")
    at_percent(world, 72)
    assert problems(world)[:2] == (0, context_line(72))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_problems_a_cowork_project_is_not_said_at_the_start(world):
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.listing([entry("recipes", "fresh")])
    world.new_mail("recipes", [])
    code, _, err = watch(world, "recipes", "--problems", "--timeout", "10")
    assert (code, err) == (5, nothing_in(10, "recipes"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_problems_and_card_a_job_still_running_past_its_limit_is_said(world):
    soups(world)
    running = dict(LONG_RUNNING, started=EPOCH - 7500, limit=7200)
    card(world, {"running": running, "short": 600, "waiting": [], "ended": [], "reservation": None})
    code, out, _ = problems(world, "--card")
    assert (code, out) == (0, ('card: job 930 "check" (stews-tools) is still running 5 minutes past its limit '
                              "(since 2026-10-18T09:35:00Z)\n"))
    assert watch(world, "soups-tools", "--card", "--timeout", "10")[0] == 5       # without --problems: not said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_help_names_problems(world):
    code, out, _ = world.conduct("--help")
    assert code == 0 and "conduct watch PROJECT [PROJECT ...] [--card] [--problems] [--timeout SECONDS] [--json]" in out
