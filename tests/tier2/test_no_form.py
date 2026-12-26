"""conduct start and conduct restart with --no-form (PLAN.md, Request 149): all as without it, but no form is opened, and what bernstein's session is
to pass to the app's own start_session is printed; where that cannot be, the form is opened as ever and why is said. All is invented."""

import io
import os

import pytest
from conftest import NOW, tree
from test_conduct import opened, sent
from test_conduct_restart import NEW, OLD, handing_over, session, soups, start_body, subjects

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")

MINE = "11111111-1111-4111-8111-111111111111"
LATE = 1792316000000
SAID = "No form was opened (--no-form), so nothing has started yet. Pass these to the app's start_session, each value as it stands:"
WOULD = "Would open no form (--no-form), and print these for the app's start_session:"
ALL_THE_SAME = "--no-form: the form is opened all the same: "
HIGHER = "its model, opus, is above that of the session that runs this (claude-sonnet-5-6)"
FORM = "Opened a Claude Code session for soups-tools: confirm its folder, then send its first line."


def caller(world, model="claude-fable-5-2", effort="high", mode="auto"):
    """The session that runs conduct, as the app keeps it."""
    world.app_record(MINE, cwd="/x/maestro", lastActivityAt=LATE, title="maestro · 18 October", model=model, effort=effort, permissionMode=mode)


def past(world, folder, mode="auto"):
    """soups-tools' last session, as the app keeps it."""
    world.app_record(OLD, cwd=folder, lastActivityAt=LATE, title="soups-tools · 18 October", model="claude-opus-5-6", effort="high",
                     permissionMode=mode)


def claw(world, **how):
    folder = world.project("soups-tools", "code", sister="")
    world.duty({"soups-tools": None})
    caller(world, **how)
    past(world, folder)
    return folder


def run(world, *argv, ident=MINE, sleep=None):
    """conduct, run by the session of this id (None: from Terminal)."""
    from bernstein import conduct
    _ = world.template
    out, err = io.StringIO(), io.StringIO()
    env = world.env() if ident is None else dict(world.env(), CLAUDE_CODE_SESSION_ID=ident)
    code = conduct.main(list(argv), env=env, today=NOW, out=out, err=err, sleep=sleep or (lambda seconds: None))
    return code, out.getvalue(), err.getvalue()


def values(out):
    """The lines printed for start_session, by name."""
    return dict(line.strip().split(": ", 1) for line in out.splitlines() if line.startswith("  ") and ": " in line)


def link_in(out):
    (link,) = [line.strip() for line in out.splitlines() if line.startswith("  claude://")]
    return link


# --- start ---

@waiting
def test_the_start_is_sent_no_form_is_opened_and_the_values_are_printed(world):
    folder = claw(world)
    code, out, err = run(world, "start", "soups-tools", "--no-form")
    assert (code, err) == (0, "")
    assert subjects(world) == ["Start: soups-tools"] and opened(world) == []
    lines = out.splitlines()
    assert lines.index("Sent the Start message to soups-tools.") < lines.index(SAID)
    found = values(out)
    assert (found["cwd"], found["use_worktree"], found["title"]) == (folder, "false", "soups-tools · 18 October")
    assert (found["model"], found["effort"], found["permission_mode"]) == ("opus", "high", "auto")
    assert found["prompt"].startswith(f"Session title: soups-tools · 18 October. This session must work in {folder}. ")
    assert len(found["background"]) >= 80                            # the tool refuses a shorter one
    assert FORM not in out and "to set its model and effort" not in out and "all the same" not in out


@waiting
def test_the_link_printed_is_the_one_that_would_have_been_opened(world):
    claw(world)
    printed = link_in(run(world, "start", "soups-tools", "--no-form")[1])
    code, out, err = run(world, "start", "soups-tools", "--again")
    assert (code, err) == (0, "") and opened(world) == [[printed]] and SAID not in out


@waiting
def test_the_name_given_is_the_title_and_in_the_prompt(world):
    claw(world)
    out = run(world, "start", "soups-tools", "--no-form", "--name", "Soups: the $HOME day")[1]
    assert values(out)["title"] == "Soups: the $HOME day" and values(out)["prompt"].startswith("Session title: Soups: the $HOME day. ")


@waiting
def test_the_dry_run_prints_the_same_values_and_does_nothing(world):
    claw(world)
    before = tree(world.home)
    code, dry, err = run(world, "start", "soups-tools", "--no-form", "--dry-run")
    assert (code, err) == (0, "") and sent(world) == opened(world) == [] and tree(world.home) == before
    assert WOULD in dry.splitlines() and SAID not in dry and "Would open:" not in dry
    assert dry.endswith("Dry run: nothing was sent or opened.\n")
    out = run(world, "start", "soups-tools", "--no-form")[1]
    assert values(dry).items() >= values(out).items() and link_in(dry) == link_in(out)


@waiting
def test_where_a_value_is_above_the_caller_s_the_form_is_opened_as_ever_and_why_is_said(world):
    claw(world, model="claude-sonnet-5-6")
    code, dry, err = run(world, "start", "soups-tools", "--no-form", "--dry-run")
    assert (code, err) == (0, "") and f"--no-form: the form would be opened all the same: {HIGHER}." in dry.splitlines()
    assert "Would open:" in dry and WOULD not in dry and opened(world) == []
    code, out, err = run(world, "start", "soups-tools", "--no-form")
    assert (code, err) == (0, "") and len(opened(world)) == len(sent(world)) == 1
    assert f"{ALL_THE_SAME}{HIGHER}." in out.splitlines() and FORM in out.splitlines() and SAID not in out


@waiting
def test_run_from_terminal_the_form_is_opened(world):
    claw(world)
    code, out, err = run(world, "start", "soups-tools", "--no-form", ident=None)
    assert (code, err) == (0, "") and len(opened(world)) == 1
    assert (f"{ALL_THE_SAME}this run is in no Claude Code session (it has no CLAUDE_CODE_SESSION_ID), and only a session can call "
            "start_session.") in out.splitlines()


@waiting
def test_a_cowork_project_has_its_form(world):
    world.project("soups", "non-code")
    world.project("soups-tools", "code")
    world.duty({"soups": None, "soups-tools": None})
    caller(world)
    code, out, err = run(world, "start", "soups", "--no-form")
    assert (code, err) == (0, "") and opened(world)[0][0].startswith("claude://cowork/new?")
    assert f"{ALL_THE_SAME}soups runs in Claude Cowork, and start_session opens Claude Code sessions only." in out.splitlines()


def test_without_the_flag_nothing_of_it_is_said(world):
    claw(world)
    code, out, err = run(world, "start", "soups-tools")
    assert (code, err) == (0, "") and len(opened(world)) == 1 and "form" not in out and "start_session" not in out


@waiting
def test_with_background_it_is_refused(world):
    claw(world)
    code, out, err = run(world, "start", "soups-tools", "--no-form", "--background")
    assert (code, out) == (2, "") and sent(world) == opened(world) == []
    assert err == "conduct: --no-form is not for --background, which opens no form\n"


@pytest.mark.parametrize("verb", ["start", "restart"])
def test_a_shortened_flag_is_refused(world, verb):
    claw(world)
    code, _, err = run(world, verb, "soups-tools", "--no-for")
    assert code == 2 and "--no-for" in err and sent(world) == opened(world) == []


@waiting
def test_the_help_of_both_verbs_names_it(world):
    for verb in ("start", "restart"):
        assert "--no-form" in world.conduct(verb, "--help")[1]
    assert world.conduct("--help")[1].count("[--no-form]") == 2


# --- restart ---

def restarting(world, **how):
    folder = soups(world)
    caller(world, **how)
    past(world, folder)
    return folder


@waiting
def test_a_restart_ends_once_the_values_are_printed_and_waits_for_no_session(world):
    folder = restarting(world)
    sleep = handing_over(world, folder, then_new=False)
    code, out, err = run(world, "restart", "soups-tools", "--no-form", sleep=sleep)
    assert (code, err) == (0, "") and opened(world) == []
    assert subjects(world) == ["Stop: hand over", "Start: soups-tools"] and "This session follows a restart." in start_body(world)
    assert values(out)["cwd"] == folder and SAID in out.splitlines()
    assert out.splitlines()[-1] == ("09:40Z Step 3 of 3 is start_session's: its session is not waited for here. Once it is called, conduct status shows "
                                    "whether it is alive.")
    assert sleep.calls == [10]


@waiting
def test_a_restart_that_has_to_open_the_form_waits_for_its_session_as_ever(world):
    folder = restarting(world, model="claude-sonnet-5-6")
    code, out, err = run(world, "restart", "soups-tools", "--no-form", sleep=handing_over(world, folder))
    assert (code, err) == (0, "") and len(opened(world)) == 1
    assert f"{ALL_THE_SAME}{HIGHER}." in out.splitlines() and SAID not in out
    assert out.splitlines()[-1] == '09:40Z Started, in the right folder: "soups-tools · next".'


@waiting
def test_the_dry_run_of_a_restart_says_where_it_would_end(world):
    restarting(world)
    code, out, err = run(world, "restart", "soups-tools", "--no-form", "--dry-run")
    assert (code, err) == (0, "") and sent(world) == opened(world) == []
    assert WOULD in out.splitlines() and "for Squirrel to open it" not in out and "same link once more" not in out
    assert out.splitlines()[-2:] == ["Would end there: start_session's session would not be waited for.", "Dry run: nothing was sent or opened."]


@waiting
def test_the_wait_for_the_old_session_speaks_of_no_link(world):
    folder = restarting(world)
    out = run(world, "restart", "soups-tools", "--no-form", sleep=handing_over(world, folder, then_new=False, old_for=3))[1]
    assert "09:40Z Waiting up to 120 seconds for its old session to leave its folder before starting the next." in out.splitlines()
    assert "opening the link" not in out


@waiting
def test_beside_an_old_session_that_stays_the_start_names_it_and_no_link_is_spoken_of(world):
    folder = restarting(world)
    code, out, err = run(world, "restart", "soups-tools", "--no-form", sleep=handing_over(world, folder, then_new=False, old_for=None))
    assert (code, err) == (0, "") and opened(world) == []
    assert "and does nothing any more: starting the next beside it." in out and "opening the link" not in out
    assert "soups-tools · 18 October" in start_body(world)


@waiting
def test_the_lines_to_run_again_keep_the_flag(world):
    folder = restarting(world)
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        world.listing([dict(handed(), new=0)])
        world.live([session(folder, status="busy")])
    code, _, err = run(world, "restart", "soups-tools", "--no-form", sleep=sleep)
    assert code == 5 and opened(world) == []
    assert "conduct restart soups-tools --no-form" in err


def handed():
    from test_conduct_status import entry
    return entry("soups-tools", None, handover=True)


@waiting
def test_a_conductor_s_restart_refuses_it(world):
    from test_conduct_restart_conductor import maestro
    maestro(world)
    code, out, err = run(world, "restart", "maestro", "--no-form")
    assert (code, out) == (2, "") and opened(world) == []
    assert err.startswith("conduct: --no-form is for a project's restart: maestro is a conductor")


@waiting
def test_the_new_session_that_start_session_opened_ends_nothing_twice(world):
    """The Start stands unread until that session reads it, so a second run at once is refused as it is after a form."""
    folder = claw(world)
    assert run(world, "start", "soups-tools", "--no-form")[0] == 0
    world.live([session(folder, sid=NEW)])
    code, _, err = run(world, "start", "soups-tools", "--no-form")
    assert code == 3 and "already" in err and len(sent(world)) == 1 and opened(world) == []


@waiting
def test_the_store_is_only_read(world):
    claw(world)
    store = os.path.join(world.home, "Library")
    before = tree(store)
    assert run(world, "start", "soups-tools", "--no-form")[0] == 0
    assert tree(store) == before
