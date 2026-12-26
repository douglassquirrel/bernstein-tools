"""Which app session conduct status takes for a project's (Request 151): never a run that a scheduled task started; the newest that is titled as
conduct start titles it, "NAME · ..."; with none, the newest, and the project's line says so. Every session is invented."""

import json
import os

import pytest
from test_conduct_status import entry

OWN, OLD, TIMER, CHAT = (f"local_{n * 8}-0000-4000-8000-000000000000" for n in "1234")
LATE = 1792316000000
SIGN = '  its session: the newest in its folder, since none there is titled "soups-tools · ..."'


def kept(world, folder, sid, last, title=None, **more):
    """The app's own record of a session opened in folder."""
    store = os.path.join(world.home, "Library", "Application Support", "Claude", "claude-code-sessions", "acct", "org")
    os.makedirs(store, exist_ok=True)
    record = {"sessionId": sid, "cwd": folder, "isArchived": False, "lastActivityAt": last, **({} if title is None else {"title": title}), **more}
    with open(os.path.join(store, sid + ".json"), "w", encoding="utf-8") as f:
        json.dump(record, f)


def claw(world, name="soups-tools"):
    world.listing([entry(name)])
    return world.project(name, "code", sister="")


def chosen(world):
    """The session conduct status --json gives the one project."""
    code, out, err = world.conduct("status", "--json")
    assert (code, err) == (0, "")
    (row,) = json.loads(out)["mailboxes"]
    return row["session"]


def test_a_newer_scheduled_run_is_never_the_project_s_session(world):
    folder = claw(world)
    kept(world, folder, OWN, LATE, "soups-tools · 18 October", lastFocusedAt=LATE)
    kept(world, folder, TIMER, LATE + 5_000_000, "Timer: stir the pot", scheduledTaskId="stir")
    found = chosen(world)
    assert (found["id"], found["link"], found["titled"]) == (OWN, "claude://claude.ai/epitaxy/" + OWN, True)
    assert found["last_activity"] == found["focused"] == "2026-10-18T09:33:20Z"


def test_twenty_finished_runs_change_nothing(world):
    folder = claw(world)
    kept(world, folder, OWN, LATE, "soups-tools · 18 October")
    for n in range(20):
        kept(world, folder, f"local_{n:08d}-0000-4000-8000-000000000000", LATE + n + 1, "Timer", scheduledTaskId="stir")
    assert chosen(world)["id"] == OWN


def test_with_scheduled_runs_alone_there_is_no_session(world):
    kept(world, claw(world), TIMER, LATE, "soups-tools · 18 October", scheduledTaskId="stir")
    assert chosen(world) is None


def test_a_newer_chat_with_another_title_does_not_take_its_place(world):
    folder = claw(world)
    kept(world, folder, OWN, LATE, "soups-tools · 18 October")
    kept(world, folder, CHAT, LATE + 1, "soups-tools-two · 18 October")
    assert chosen(world)["id"] == OWN
    assert "its session:" not in world.conduct("status")[1]


def test_of_two_with_the_project_s_name_it_is_the_newer(world):
    folder = claw(world)
    kept(world, folder, OLD, LATE, "soups-tools · 17 October")
    kept(world, folder, OWN, LATE + 1, "soups-tools · 18 October")
    assert chosen(world)["id"] == OWN


@pytest.mark.parametrize("title", ["What is a stock cube?", None, 7, "soups-tools", "soups-tools-two · 18 October"])
def test_where_none_has_the_project_s_name_it_is_the_newest_and_the_line_says_so(world, title):
    folder = claw(world)
    kept(world, folder, OLD, LATE, "Something else")
    kept(world, folder, CHAT, LATE + 1, title, scheduledTaskId=None)
    assert (chosen(world)["id"], chosen(world)["titled"]) == (CHAT, False)
    assert SIGN in world.conduct("status")[1]


def test_a_conductor_s_own_session_is_known_by_its_name_too(world):
    folder = world.conductor("maestro")
    world.listing([entry("maestro")])
    kept(world, folder, OWN, LATE, "maestro · 18 October")
    kept(world, folder, CHAT, LATE + 1, "A chat")
    assert (chosen(world)["id"], chosen(world)["titled"]) == (OWN, True)


def test_a_record_that_cannot_be_read_is_passed_over(world):
    folder = claw(world)
    kept(world, folder, OWN, LATE, "soups-tools · 18 October")
    kept(world, folder, CHAT, LATE + 1, "soups-tools · 19 October")
    path = os.path.join(world.home, "Library", "Application Support", "Claude", "claude-code-sessions", "acct", "org", CHAT + ".json")
    with open(path, "w", encoding="utf-8") as f:
        f.write('{"sessionId": ')
    assert (chosen(world)["id"], chosen(world)["titled"]) == (OWN, True)



def test_a_newer_session_that_has_not_the_project_s_name_yet_is_said_beside_the_one_that_has(world):
    folder = claw(world)
    kept(world, folder, OLD, LATE, "soups-tools · 17 October")
    kept(world, folder, CHAT, LATE + 1000, "Soups tools setup")
    kept(world, folder, TIMER, LATE + 9000, "Timer", scheduledTaskId="stir")
    found = chosen(world)
    assert (found["id"], found["titled"]) == (OLD, True)
    assert found["newer"] == {"id": CHAT, "link": "claude://claude.ai/epitaxy/" + CHAT, "last_activity": "2026-10-18T09:33:21Z"}
    assert "  a newer session in its folder has another title (last active 2026-10-18T09:33:21Z)" in world.conduct("status")[1]


def test_an_older_stranger_or_a_newer_scheduled_run_is_not_said(world):
    folder = claw(world)
    kept(world, folder, CHAT, LATE - 1, "A chat")
    kept(world, folder, OWN, LATE, "soups-tools · 18 October")
    kept(world, folder, TIMER, LATE + 9000, "Timer", scheduledTaskId="stir")
    assert chosen(world)["newer"] is None
    assert "a newer session" not in world.conduct("status")[1]


def test_with_none_of_the_project_s_name_there_is_no_newer_one_to_say(world):
    kept(world, claw(world), CHAT, LATE, "A chat")
    assert chosen(world)["newer"] is None


@pytest.mark.parametrize("held, given", [("its-transcript", "its-transcript"), (None, None), (7, None), ("", None)])
def test_the_session_says_which_transcript_is_its_own_so_that_a_reader_can_tell_it_from_the_one_alive(world, held, given):
    kept(world, claw(world), OWN, LATE, "soups-tools · 18 October", cliSessionId=held)
    assert chosen(world)["transcript"] == given


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("title", ["an old chat", "soups-tools · 17 October"])
def test_beside_a_background_session_the_text_says_nothing_of_an_earlier_one_in_the_app(world, title):
    """The app's record is then of another session than the one alive, and its line read as if it were of that one (gardener, 26 December 2026)."""
    folder = claw(world)
    kept(world, folder, OLD, LATE, title, cliSessionId="99999999-9999-4999-8999-999999999999")
    kept(world, folder, CHAT, LATE + 1000, "another chat")
    alive = {"pid": 4242, "cwd": folder, "kind": "background", "startedAt": 1792051200000, "sessionId": "00000000-0000-4000-8000-000000000000",
             "name": "soups-tools · 18 October", "status": "idle", "id": "ab12"}
    world.live([alive])
    out = world.conduct("status")[1]
    assert "its session:" not in out and "a newer session" not in out and "soups-tools · 18 October" in out


def test_beside_a_background_session_that_the_app_has_itself_the_text_is_as_it_was(world):
    folder = claw(world)
    kept(world, folder, OLD, LATE, "an old chat", cliSessionId="00000000-0000-4000-8000-000000000000")
    world.live([{"pid": 4242, "cwd": folder, "kind": "background", "startedAt": 1792051200000, "sessionId": "00000000-0000-4000-8000-000000000000",
                 "name": "x", "status": "idle", "id": "ab12"}])
    assert SIGN in world.conduct("status")[1]
