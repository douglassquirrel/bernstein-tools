"""conduct status --json gives what podium's Now page shows without working anything out itself (Request 94, PLAN.md
"`podium` in four linked pages"): for a live session whether its last real reply ends in a question and the tool it ends
in, the jobs of its own that run, and for a project whom its session says it waits for. Sessions, transcripts and
processes are invented; no word of a transcript is ever printed."""

import json
import os

import pytest
from test_conduct_live import CLI, claw, listed, row
from test_conduct_status import entry

WARM = "Keep-warm check (set at an invented notice). Look back over this conversation; use no tool to decide."
SECRET = "words of the transcript that must never be printed"


def story(world, *turns, cli=CLI):
    """An invented transcript: each turn is (kind, payload): "said" (a prompt), "warm" (a keep-warm prompt), "text" (a reply
    ending in that text), "call" (a reply ending in a call of that tool), "result" (a tool's result); times from 09:00."""
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder")
    os.makedirs(folder, exist_ok=True)
    lines = []
    for n, (kind, what) in enumerate(turns):
        when = f"2026-10-18T09:{n:02d}:00.000Z"
        if kind in ("said", "warm"):
            lines.append({"type": "user", "isSidechain": False, "timestamp": when,
                          "message": {"role": "user", "content": WARM if kind == "warm" else SECRET}})
        elif kind == "result":
            lines.append({"type": "user", "isSidechain": False, "timestamp": when, "message": {
                "role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": SECRET}]}})
        else:
            part = ({"type": "text", "text": what} if kind == "text"
                    else {"type": "tool_use", "id": "t1", "name": what, "input": {}})
            lines.append({"type": "assistant", "isSidechain": False, "timestamp": when,
                          "message": {"model": "invented-model", "content": [part]}})
    with open(os.path.join(folder, cli + ".jsonl"), "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(line) + "\n" for line in lines))


def alive(world, status="idle", **more):
    folder = claw(world, "fresh")
    world.live([listed(folder, status=status, **more)])
    return folder


# --- whether the last real reply asks, and the tool it ends in ---

@pytest.mark.parametrize("ending, asked", [("Shall I build it?", True), ("Built it.", False), ("Why? Because.", False)])
def test_a_live_session_says_whether_its_last_reply_ends_in_a_question(world, ending, asked):
    alive(world)
    story(world, ("said", None), ("text", ending))
    found = row(world)["live"]
    assert (found["asked"], found["tool"]) == (asked, None)
    assert SECRET not in world.conduct("status", "--json")[1]


def test_a_reply_that_ends_in_a_tool_call_names_the_tool_and_has_not_asked(world):
    alive(world, status="waiting")
    story(world, ("said", None), ("call", "AskUserQuestion"))
    found = row(world)["live"]
    assert (found["asked"], found["tool"]) == (False, "AskUserQuestion")


def test_a_question_is_still_asked_after_keep_warm_turns_and_its_time_is_the_question_s(world):
    alive(world)
    story(world, ("said", None), ("text", "Which one?"), ("warm", None), ("text", "warm"), ("warm", None),
          ("text", "warm"))
    found = row(world)["live"]
    assert (found["asked"], found["last_reply"]) == (True, "2026-10-18T09:01:00Z")


def test_with_no_transcript_it_is_not_known_whether_the_session_asked(world):
    alive(world)
    found = row(world)["live"]
    assert (found["asked"], found["tool"], found["last_reply"]) == (None, None, None)


# --- jobs of a session's own, from the process list ---

PS = ("    1     0 9-00:00:00 /sbin/launchd\n"
      " 4242     1 05:00:00 claude\n"
      " 4250  4242 04:59:59 /bin/sh -c exec 3<&0; git -c protocol.ext.allow=never status\n"
      " 4251  4250 04:59:59 git -c protocol.ext.allow=never status\n"
      " 4260  4242 03:06:44 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-1.sh && eval 'run-downloads x'\n"
      " 4261  4260 03:06:44 /usr/bin/python3 /x/run-downloads office-lists\n"
      " 4262  4261 03:06:44 curl -sS -K 6a.curl\n"
      " 4270  4242 02:00 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-2.sh && eval 'make'\n"
      " 4280  4242 45:00 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-3.sh && eval 'lobster-mail wait'\n"
      " 4281  4280 45:00 /usr/bin/python3 /x/lobster-mail wait --as soups-tools --session mac --timeout 2700\n")


def test_a_live_session_says_how_many_jobs_of_its_own_run_and_how_long_the_oldest_has(world):
    alive(world)
    world.processes(PS)
    assert row(world)["live"]["own_jobs"] == {"count": 2, "seconds": 3 * 3600 + 6 * 60 + 44}


def test_the_mail_watch_and_the_harness_s_own_helpers_are_no_job_of_the_session_s(world):
    alive(world)
    world.processes(" 4242     1 05:00:00 claude\n"
                    " 4250  4242 04:59:59 /bin/sh -c exec 3<&0; git status\n"
                    " 4280  4242 45:00 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-3.sh && eval 'x'\n"
                    " 4281  4280 45:00 /usr/bin/python3 /x/lobster-mail wait --as soups-tools --session mac\n")
    assert row(world)["live"]["own_jobs"] == {"count": 0, "seconds": None}


def test_a_job_of_a_session_in_another_project_or_of_none_is_not_this_session_s(world):
    alive(world)
    world.processes(" 4242     1 05:00:00 claude\n"
                    " 9000     1 05:00:00 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-9.sh && eval 'x'\n")
    assert row(world)["live"]["own_jobs"] == {"count": 0, "seconds": None}


def test_a_process_list_that_cannot_be_read_says_the_jobs_are_not_known(world):
    alive(world)
    world.fail("ps")
    assert row(world)["live"]["own_jobs"] is None


# --- whom a session waits for ---

def reporting(world, reported):
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", "fresh", reported=reported)])
    return folder


@pytest.mark.parametrize("reported, names", [
    ({"status": "waiting for user and stews-tools: which spoon", "set": "2026-10-18T09:20:00Z", "until": None,
      "waiting_for": ["user", "stews-tools"]}, ["user", "stews-tools"]),
    ({"status": "waiting for stews-tools: a tool", "set": "2026-10-18T09:20:00Z", "until": None,
      "waiting_for": ["stews-tools"]}, ["stews-tools"]),
    ({"status": "waiting for user: which spoon", "set": "2026-10-18T09:20:00Z", "until": None}, ["user"]),
    ({"status": "Waiting for user: which spoon", "set": "2026-10-18T09:20:00Z", "until": None,
      "waiting_for": []}, []),
    ({"status": "dormant", "set": "2026-10-18T09:20:00Z", "until": None}, []),
    ({"status": "x", "set": "2026-10-18T09:20:00Z", "until": None, "waiting_for": "stews-tools"}, []),
    ({"status": "x", "set": "2026-10-18T09:20:00Z", "until": None, "waiting_for": ["a", 7]}, []),
    (None, []),
])
def test_a_row_says_whom_its_session_reports_waiting_for(world, reported, names):
    reporting(world, reported)
    assert row(world)["waiting_for"] == names


def test_a_row_says_since_when_it_has_waited_and_nothing_when_it_does_not(world):
    reporting(world, {"status": "waiting for user: x", "set": "2026-10-18T09:20:00Z", "until": None})
    assert row(world)["waiting_since"] == "2026-10-18T09:20:00Z"
    reporting(world, {"status": "dormant", "set": "2026-10-18T09:20:00Z", "until": None})
    assert row(world)["waiting_since"] is None


@pytest.mark.parametrize("nested", [False, True])
def test_a_job_started_inside_another_job_is_counted_once_as_the_outer_one(world, nested):
    alive(world)
    inner = (" 4262  4261 03:00:00 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-5.sh && eval 'y'\n"
             if nested else "")
    world.processes(" 4242     1 05:00:00 claude\n"
                    " 4260  4242 03:06:44 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-1.sh && eval 'x'\n"
                    " 4261  4260 03:06:44 /usr/bin/python3 /x/run-downloads a\n" + inner)
    assert row(world)["live"]["own_jobs"] == {"count": 1, "seconds": 3 * 3600 + 6 * 60 + 44}


def test_a_status_that_waits_for_a_project_with_no_list_does_not_wait_for_the_user(world):
    reporting(world, {"status": "waiting for stews-tools: a tool", "set": "2026-10-18T09:20:00Z", "until": None})
    assert (row(world)["waiting_for"], row(world)["waiting_since"]) == ([], None)
