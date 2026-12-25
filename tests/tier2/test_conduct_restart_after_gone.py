"""conduct restart of a project whose session has handed over and gone: it opens the next from that handover (PLAN.md, Request 61's section, "Two
additions", the second). The projects, the mail and the sessions are invented."""

import pytest
from test_conduct import opened, sent
from test_conduct_restart import CARRY_ON, NEW, session, soups, start_body, staying, subjects
from test_conduct_status import entry

GONE = "09:40Z Restart of soups-tools: its old session has gone; opening the next from its handover of {}."
NOTHING = ("conduct: nobody is on duty for {} and no session is alive in its folder: there is nothing to restart; start it with conduct start: nothing "
           "was sent\n")


def gone(world, date="2026-10-18T09:35:00Z", *others):
    """soups-tools with nobody on duty, no session alive and its handover of this time waiting; others: more new mail. Its folder."""
    folder = soups(world, None, handover=True)
    world.live([])
    world.waiting([("soups-tools", date, "Handover")] * (date is not None) + [*others])
    return folder


def test_the_next_session_is_opened_from_the_handover_that_waits_with_no_stop(world, tmp_path):
    folder = gone(world)
    brief = tmp_path / "next.md"
    brief.write_text("Look at the taps first.\n", encoding="utf-8")
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        world.live([session(folder, sid=NEW, name="soups-tools · next")])
    code, out, err = world.conduct("restart", "soups-tools", "--brief", str(brief), sleep=sleep)
    assert (code, err, slept) == (0, "", [10])
    assert subjects(world) == ["Start: soups-tools"] and len(opened(world)) == 1
    lines = out.splitlines()
    assert lines[:2] == [GONE.format("09:35Z"), "09:40Z Step 2 of 3: start the next session."]
    assert lines[-1] == '09:40Z Started, in the right folder: "soups-tools · next".' and "step 1 of 3" not in out
    assert CARRY_ON + "\nLook at the taps first.\n" in start_body(world) and "An earlier session" not in start_body(world)


def test_the_line_given_beside_an_old_session_at_work_works_once_that_session_has_gone(world):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=10\nRESTART_OPEN_WAIT=20\n")
    code, _out, err = world.conduct("restart", "soups-tools", sleep=staying(world, folder, status="busy"))
    assert code == 5 and err.endswith("run conduct restart soups-tools\n")
    world.live([])
    code, out, _err = world.conduct("restart", "soups-tools", sleep=lambda seconds: None)
    assert code == 8 and GONE.format("09:35Z") in out and subjects(world) == ["Stop: hand over", "Start: soups-tools"] and len(opened(world)) == 1


@pytest.mark.parametrize("date, words", [("2026-10-16T21:05:00Z", "21:05Z on 16 October"), (None, "a time that is not known")])
def test_a_handover_of_another_day_is_said_with_its_day_and_one_not_listed_as_not_known(world, date, words):
    gone(world, date)
    world.write_conf("RESTART_OPEN_WAIT=20\n")
    assert GONE.format(words) in world.conduct("restart", "soups-tools", sleep=lambda seconds: None)[1]


def test_the_dry_run_names_the_handover_and_sends_and_opens_nothing(world):
    gone(world)
    code, out, err = world.conduct("restart", "soups-tools", "--dry-run")
    assert (code, err, sent(world), opened(world)) == (0, "", [], [])
    assert out.startswith("Its old session has gone: no Stop would be sent, and the next would be opened from its handover of 09:35Z.\n")
    assert 'subject "Start: soups-tools"' in out and "Stop: hand over" not in out and "for its handover" not in out and "old session to leave" not in out
    assert "Would wait up to 900 seconds for Squirrel to open it." in out and out.endswith("Dry run: nothing was sent or opened.\n")


HELD = ("conduct: a Start sent to soups-tools at {}, after its handover, still waits unread in its mailbox: its form may be open, or its session has not "
        "read it yet. Nothing was sent or opened. Send the first line in that form, or open it again with this link:\n  {}\nWhere you know that there is "
        "neither, run conduct start soups-tools --again, which does not tell its session to carry on\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("extra", [(), ("--dry-run",)])
@pytest.mark.parametrize("handed, start, said", [("2026-10-18T09:30:00Z", "2026-10-18T09:36:00Z", "09:36Z"),
                                                 ("2026-10-18T09:10:00Z", "2026-10-18T09:20:00Z", "09:20Z"),              # over ten minutes old
                                                 ("2026-10-16T21:05:00Z", "2026-10-16T21:05:00Z", "21:05Z on 16 October"),
                                                 (None, "2026-10-18T09:20:00Z", "09:20Z")])                               # which came first is not known
def test_a_start_sent_after_the_handover_and_still_unread_is_never_followed_by_a_second_one(world, handed, start, said, extra):
    gone(world, handed, ("bernstein", start, "Start: soups-tools"))
    code, out, err = world.conduct("restart", "soups-tools", *extra)
    assert (code, out, sent(world), opened(world)) == (3, "", [], [])
    link = err.splitlines()[1].strip()
    assert err == HELD.format(said, link) and link.startswith("claude://")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_same_line_again_after_exit_8_sends_no_second_start_and_gives_the_same_link(world):
    gone(world, "2026-10-18T09:10:00Z")
    code, _out, _err = world.conduct("restart", "soups-tools", sleep=lambda seconds: None)
    assert code == 8 and subjects(world) == ["Start: soups-tools"]
    forms = len(opened(world))
    world.waiting([("soups-tools", "2026-10-18T09:10:00Z", "Handover"), ("bernstein", "2026-10-18T09:24:00Z", "Start: soups-tools")])
    code, _out, err = world.conduct("restart", "soups-tools", sleep=lambda seconds: None)
    assert (code, err) == (3, HELD.format("09:24Z", opened(world)[0][0]))
    assert subjects(world) == ["Start: soups-tools"] and len(opened(world)) == forms


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_same_holds_while_the_old_session_is_still_there_and_does_nothing_any_more(world):
    folder = gone(world, "2026-10-18T09:10:00Z", ("bernstein", "2026-10-18T09:20:00Z", "Start: soups-tools"))
    world.live([session(folder)])
    code, _out, err = world.conduct("restart", "soups-tools", sleep=lambda seconds: None)
    assert code == 3 and err.startswith("conduct: a Start sent to soups-tools at 09:20Z, after its handover, still waits unread")
    assert sent(world) == [] and opened(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_older_than_the_handover_holds_nothing_back(world):
    gone(world, "2026-10-18T09:35:00Z", ("bernstein", "2026-10-18T09:34:00Z", "Start: soups-tools"), ("pies-tools", "2026-10-18T09:36:00Z", "Start: soups-tools"))
    world.write_conf("RESTART_OPEN_WAIT=20\n")
    code, _out, _err = world.conduct("restart", "soups-tools", sleep=lambda seconds: None)
    assert code == 8 and subjects(world) == ["Start: soups-tools"]


def test_a_session_that_appears_in_the_folder_meanwhile_is_not_opened_beside(world, monkeypatch):
    folder = gone(world)
    from bernstein import live
    real, made = live.read, []

    def read(command, env, **more):
        made.append(1)
        if len(made) == 2:
            world.live([session(folder, sid=NEW, name="by hand")])
        return real(command, env, **more)
    monkeypatch.setattr(live, "read", read)
    code, _out, err = world.conduct("restart", "soups-tools")
    assert code == 3 and "a second one is never started there" in err and sent(world) == [] and opened(world) == []


def test_mail_that_cannot_be_read_stops_it_with_nothing_sent(world):
    gone(world)
    world.waiting("not json")
    code, _out, err = world.conduct("restart", "soups-tools")
    assert (code, err) == (4, "conduct: lobster-mail check --json did not print the expected JSON for soups-tools: nothing was sent or opened\n")
    assert sent(world) == [] and opened(world) == []


def test_a_cowork_project_that_has_handed_over_is_refused_as_before_since_its_sessions_cannot_be_seen(world):
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.listing([entry("recipes", None, handover=True)])
    code, _out, err = world.conduct("restart", "recipes")
    assert (code, err) == (3, NOTHING.format("recipes")) and sent(world) == [] and opened(world) == []


def test_with_the_listing_unread_a_handover_that_waits_opens_nothing(world):
    gone(world)
    world.fail("claude:agents")
    code, _out, err = world.conduct("restart", "soups-tools")
    assert code == 4 and "whether a session is alive in its folder is not known" in err and sent(world) == [] and opened(world) == []
