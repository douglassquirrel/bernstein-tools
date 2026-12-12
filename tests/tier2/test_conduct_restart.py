"""conduct restart: stop a session, wait for its handover, start the next to carry on, and wait for Squirrel to open it
(PLAN.md, "`conduct restart`", Settled 203). lobster-mail, claude and open are the stand-ins; all is invented."""


import pytest
from test_conduct import feeler, opened, sent
from test_conduct_status import entry

OLD = "00000000-0000-4000-8000-000000000000"
NEW = "22222222-2222-4222-8222-222222222222"
WAITING = "waiting for the code"
CARRY_ON = ("Written by bernstein's conduct restart at Squirrel's word.\nThis session follows a restart. Carry on from your "
            "handover: do its next step without waiting to be told, unless it needs Squirrel's word, and ask him if it "
            "does.\n")


def session(folder, sid=OLD, name="soups-tools · 18 October", status="idle", started=1792051200000):
    return {"pid": 4242, "cwd": folder, "kind": "interactive", "startedAt": started, "sessionId": sid, "name": name,
            "status": status}


def soups(world, duty="fresh", **how):
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", duty, **how)])
    world.live([session(folder)])
    return folder


def handing_over(world, folder, then_new=True, new_folder=None, after=1):
    """A sleep that gives the handover at its first call (the old session left open, as it is until its archive card is
    approved) and, then_new, a new session at the call after `after` more."""
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        if len(calls) == 1:
            world.listing([entry("soups-tools", None, handover=True)])
        if then_new and len(calls) == 1 + after:
            world.live([session(folder), session(new_folder or folder, sid=NEW, name="soups-tools · next",
                                                 started=1792051300000)])
    sleep.calls = calls
    return sleep


def subjects(world):
    return [c["args"][c["args"].index("--subject") + 1] for c in sent(world)]


def start_body(world):
    (start,) = [c for c in sent(world) if "Start: soups-tools" in c["args"]]
    return start["stdin"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_restart_stops_waits_for_the_handover_starts_and_sees_the_new_session_in_order(world):
    folder = soups(world)
    sleep = handing_over(world, folder)
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "")
    assert subjects(world) == ["Stop: hand over", "Start: soups-tools"]
    assert len(opened(world)) == 1
    lines = out.splitlines()
    assert lines[0] == "09:40Z Restart of soups-tools, step 1 of 3: stop its session and wait up to 600 seconds for its handover."
    assert "Sent the Stop message to soups-tools." in lines and "soups-tools has handed over." in lines
    assert "09:40Z Step 2 of 3: start the next session." in lines
    assert "Sent the Start message to soups-tools." in lines
    assert "09:40Z Step 3 of 3: wait up to 900 seconds for Squirrel to open it." in lines
    assert lines[-1] == '09:40Z Started, in the right folder: "soups-tools · next".'
    assert lines.index("Sent the Stop message to soups-tools.") < lines.index("09:40Z Step 2 of 3: start the next session.")
    assert sleep.calls == [10, 10]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_start_carries_the_restart_lines_and_then_the_brief(world, tmp_path):
    folder = soups(world)
    brief = tmp_path / "next.md"
    brief.write_text("Next: render scene 4 with \"$HOME\" as it is.\n")
    code, _, _ = world.conduct("restart", "soups-tools", "--brief", str(brief), sleep=handing_over(world, folder))
    assert code == 0
    body = start_body(world)
    assert CARRY_ON + "\n" + "Next: render scene 4 with \"$HOME\" as it is.\n" in body


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_without_a_brief_the_start_carries_the_restart_lines_alone(world):
    folder = soups(world)
    assert world.conduct("restart", "soups-tools", sleep=handing_over(world, folder))[0] == 0
    assert CARRY_ON in start_body(world)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_handover_that_does_not_come_is_exit_5_and_nothing_is_started(world):
    soups(world)
    code, out, err = world.conduct("restart", "soups-tools", "--wait", "30", sleep=lambda seconds: None)
    assert code == 5
    assert subjects(world) == ["Stop: hand over"] and opened(world) == []
    assert err == ("conduct: after 30 seconds, still on duty: soups-tools\n"
                   "conduct: the Stop was sent and the handover has not come: nothing was started\n")
    assert "Step 2" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_no_new_session_opened_in_time_is_exit_8_with_the_link(world):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=60\n")
    sleep = handing_over(world, folder, then_new=False)
    code, _out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 8
    assert subjects(world) == ["Stop: hand over", "Start: soups-tools"]
    link = opened(world)[0][0]
    assert err == (f"conduct: no new session was opened in {folder} in 60 seconds: the Start waits in its mailbox; "
                   f"open it with this link, or tell Squirrel:\n  {link}\n")
    assert sleep.calls == [10] + [10] * 6


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_new_session_in_another_folder_is_said_and_the_wait_goes_on(world, tmp_path):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=30\n")
    elsewhere = str(tmp_path / "somewhere else")
    code, out, _ = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder, new_folder=elsewhere))
    assert code == 8
    said = [line for line in out.splitlines() if "not in soups-tools's folder" in line]
    assert said == [(f'09:40Z A new session, "soups-tools · next", is alive in {elsewhere}, not in soups-tools\'s folder '
                    f"({folder}): if it is the restarted one, it was opened in the wrong folder.")]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_old_session_still_open_after_its_handover_does_not_stop_the_start(world):
    folder = soups(world)
    code, out, _ = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder))
    assert code == 0 and "a second one is never started there" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_waiting_unread_does_not_hold_the_restart_back(world):
    folder = soups(world)
    world.waiting([("bernstein", "2026-10-18T09:35:00Z", "Start: soups-tools")])
    assert world.conduct("restart", "soups-tools", sleep=handing_over(world, folder))[0] == 0
    assert subjects(world) == ["Stop: hand over", "Start: soups-tools"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_dry_run_says_each_step_and_sends_and_opens_nothing(world):
    soups(world)
    code, out, err = world.conduct("restart", "soups-tools", "--dry-run")
    assert (code, err) == (0, "")
    assert sent(world) == [] and opened(world) == []
    assert "Would send to soups-tools, as bernstein, subject \"Stop: hand over\"" in out
    assert "Would send to soups-tools, as bernstein, subject \"Start: soups-tools\"" in out and CARRY_ON in out
    assert "Would wait up to 600 seconds for its handover, then start the next session." in out
    assert "Would wait up to 900 seconds for Squirrel to open it." in out
    assert out.endswith("Dry run: nothing was sent or opened.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("how, words", [
    ({"duty": None}, ("nobody is on duty for soups-tools and no session is alive in its folder: there is nothing to "
                     "restart; start it with conduct start")),
    ({"duty": "stale", "reported": {"status": "dormant", "set": "2026-10-18T09:00:00Z", "until": None}},
     "soups-tools is dormant: speak to its session in the app first"),
])
def test_a_project_with_nothing_to_restart_or_dormant_is_refused_and_nothing_is_sent(world, how, words):
    folder = world.project("soups-tools", "code", sister="")
    duty = how.pop("duty")
    world.listing([entry("soups-tools", duty, **how)])
    world.live([] if duty is None else [session(folder)])
    code, _, err = world.conduct("restart", "soups-tools")
    assert (code, err) == (3, f"conduct: {words}: nothing was sent\n")
    assert sent(world) == [] and opened(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_feeler_a_conductor_and_an_unknown_project_are_refused(world):
    feeler(world)
    world.listing([entry("agents", "fresh")])
    code, _, err = world.conduct("restart", "agents")
    assert (code, err) == (3, ("conduct: agents is a feeler: it is finished with conduct finish, not restarted: nothing was "
                              "sent\n"))
    world.conductor("bernstein")
    code, _, err = world.conduct("restart", "bernstein")
    assert code == 3 and "is a conductor" in err
    code, _, err = world.conduct("restart", "nobody-tools")
    assert code == 3 and err.startswith("conduct: no project nobody-tools")
    assert sent(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv, words", [(("--wait", "0"), "--wait is a number of seconds, at least 1"),
                                         (("--brief", "/no/such/brief.md"), "the brief /no/such/brief.md cannot be read")])
def test_a_bad_wait_or_a_brief_that_cannot_be_read_is_exit_2_before_anything_is_sent(world, argv, words):
    soups(world)
    code, _, err = world.conduct("restart", "soups-tools", *argv)
    assert code == 2 and words in err
    assert world.calls() == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_cowork_project_is_restarted_and_its_new_session_said_to_be_out_of_sight(world):
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.listing([entry("recipes", "fresh")])
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        world.listing([entry("recipes", None, handover=True)])
    code, out, _ = world.conduct("restart", "recipes", sleep=sleep)
    assert code == 0
    assert [c["args"][c["args"].index("--subject") + 1] for c in sent(world)] == ["Stop: hand over", "Start: recipes"]
    assert out.splitlines()[-1] == ("09:40Z recipes runs in Claude Cowork: whether its new session was opened cannot be "
                                    "seen from the Mac.")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_help_names_restart(world):
    code, out, _ = world.conduct("--help")
    assert code == 0 and "conduct restart <project> [--brief FILE] [--wait SECONDS] [--dry-run]" in out


