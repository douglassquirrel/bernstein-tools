"""conduct restart says that nobody is on duty whatever goes wrong once the project has handed over, and what became of the Start (PLAN.md, Request
133, point 2). Everything is invented."""

import pytest
from test_conduct import opened
from test_conduct_restart import handing_over, soups, subjects
from test_conduct_restart_model import text_of
from test_conduct_status import entry

from bernstein import conduct

NAME = "soups-tools"
AGAIN = (f". No Start was sent, and nobody is on duty for {NAME} until the next one is opened: once that is put right, run conduct restart {NAME}\n")
MEANWHILE = f"conduct: {NAME} has handed over, and another session has been opened there meanwhile: nothing was started, and that one goes on\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_refused_because_another_was_opened_meanwhile_says_that_and_gives_no_line_that_would_stop_it(world):
    folder = soups(world)
    code, _out, err = world.conduct("restart", NAME, sleep=handing_over(world, folder, after=0))
    assert code == 3 and subjects(world) == ["Stop: hand over"] and opened(world) == []
    assert err.endswith(MEANWHILE) and "nobody is on duty" not in err and "run conduct restart" not in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_same_where_it_is_on_duty_already(world, monkeypatch):
    folder = soups(world)
    refusing(world, monkeypatch, lambda: world.listing([entry(NAME, "fresh")]))
    code, _out, err = world.conduct("restart", NAME, sleep=handing_over(world, folder, then_new=False))
    assert code == 3 and err == "conduct: the hook is a folder, not a file\n" + MEANWHILE


def refusing(world, monkeypatch, then=lambda: None):
    """conduct start refuses, as for a hook that is no file, and `then` is done."""
    def start(*argv):
        then()
        raise conduct.Stop(3, "the hook is a folder, not a file")
    monkeypatch.setattr(conduct, "start", start)


def test_a_start_that_is_refused_for_something_else_says_that_nobody_is_on_duty_and_what_to_run(world, monkeypatch):
    folder = soups(world)
    refusing(world, monkeypatch)
    code, _out, err = world.conduct("restart", NAME, sleep=handing_over(world, folder, then_new=False))
    assert code == 3 and err == "conduct: it has handed over and nothing was opened: the hook is a folder, not a file" + AGAIN


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_it_cannot_be_seen_whether_another_is_there_no_line_is_given(world, monkeypatch):
    folder = soups(world)
    refusing(world, monkeypatch, lambda: world.fail("claude:agents"))
    code, _out, err = world.conduct("restart", NAME, sleep=handing_over(world, folder, then_new=False))
    assert code == 3 and "run conduct restart" not in err
    assert err == (f"conduct: the hook is a folder, not a file\nconduct: {NAME} has handed over and nothing was started; whether another session has been opened "
                   "there meanwhile is not known: look with conduct status first\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_mail_that_cannot_be_read_before_the_next_is_opened_beside_the_old_one(world):
    folder = soups(world)
    sleep = handing_over(world, folder, then_new=False, old_for=None)
    code, _out, err = world.conduct("restart", NAME, sleep=also(sleep, "lobster-mail:check", world=world))
    assert code == 4 and opened(world) == [] and subjects(world) == ["Stop: hand over"]
    assert err.startswith(f"conduct: it has handed over and nothing was opened: lobster-mail check for {NAME} failed (exit 1)") and err.endswith(AGAIN)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_form_that_does_not_open_the_second_time_ends_no_wait(world):
    folder = soups(world)
    sleep = handing_over(world, folder, then_new=False)

    def slept(seconds):
        sleep(seconds)
        if opened(world):
            world.fail("open")
    code, out, err = world.conduct("restart", NAME, sleep=slept)
    assert code == 8 and "The form could not be opened a second time (open failed (exit 1)): still waiting for the first." in out
    assert "the Start waits in its mailbox; open it with this link" in err


def also(sleep, *failing, world):
    """The sleep, and from its first call on these programs fail."""
    def slept(seconds):
        sleep(seconds)
        world.fail(*failing)
    return slept


def test_a_start_that_could_not_be_sent_may_have_been_and_the_link_is_given(world):
    folder = soups(world)
    code, _out, err = world.conduct("restart", NAME, sleep=also(handing_over(world, folder, then_new=False), "lobster-mail:send", world=world))
    assert code == 4 and opened(world) == []
    first, second, link = err.splitlines()[0], err.splitlines()[2], err.splitlines()[3].strip()
    assert first == f"conduct: lobster-mail send to {NAME} failed (exit 1)"
    assert second == (f"conduct: {NAME} has handed over and nobody is on duty for it; its Start may have been sent: open its form with this link, or tell "
                      "Squirrel:")
    assert f"Session title: {NAME} · 18 October." in text_of(link)


def test_a_form_that_does_not_open_says_that_the_start_was_sent_and_gives_the_link(world):
    folder = soups(world)
    code, _out, err = world.conduct("restart", NAME, sleep=also(handing_over(world, folder, then_new=False), "open", world=world))
    assert code == 4 and subjects(world) == ["Stop: hand over", f"Start: {NAME}"]
    assert err.startswith("conduct: open failed (exit 1)\n") and f"conduct: {NAME} has handed over and nobody is on duty for it; its Start was sent: open" in err


def then_unread(world, monkeypatch, ends=None):
    """conduct stop as it is, after which the duties cannot be read; ends: the Stop it is made to end with."""
    real = conduct.stop

    def stop(*argv):
        real(*argv)
        world.fail("lobster-mail:duty")
        if ends:
            raise ends
    monkeypatch.setattr(conduct, "stop", stop)


def test_where_the_look_after_the_stop_fails_it_is_said_that_it_may_have_handed_over(world, monkeypatch):
    folder = soups(world)
    then_unread(world, monkeypatch)
    code, _out, err = world.conduct("restart", NAME, sleep=handing_over(world, folder, then_new=False))
    assert code == 4 and opened(world) == [] and subjects(world) == ["Stop: hand over"]
    assert err == ("conduct: lobster-mail duty status --all failed (exit 1)\n  lobster-mail: stub failure\nconduct: the Stop was sent, and whether "
                   f"{NAME} has handed over is not known, so nothing was started. If it has, nobody is on duty for it: look with conduct status, then run "
                   f"conduct restart {NAME}\n")


def test_where_the_stop_failed_too_its_words_and_its_code_are_kept(world, monkeypatch):
    folder = soups(world)
    then_unread(world, monkeypatch, ends=conduct.Stop(6, "the Stop message was sent to soups-tools, but its session was not rung"))
    code, _out, err = world.conduct("restart", NAME, sleep=handing_over(world, folder, then_new=False))
    assert code == 6 and opened(world) == []
    assert err.startswith("conduct: the Stop message was sent to soups-tools, but its session was not rung\nconduct: lobster-mail duty status --all failed")
    assert "whether soups-tools has handed over is not known, so nothing was started" in err
