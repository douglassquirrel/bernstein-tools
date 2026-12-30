"""conduct restart says that nobody is on duty whatever goes wrong once the project has handed over, and what became of the Start (PLAN.md, Request
133, point 2). Everything is invented."""

from test_conduct import opened
from test_conduct_restart import handing_over, soups, subjects
from test_conduct_restart_model import text_of

from bernstein import conduct

NAME = "soups-tools"
AGAIN = (f". No Start was sent, and nobody is on duty for {NAME} until the next one is opened: once that is put right, run conduct restart {NAME}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_that_is_refused_after_the_handover_says_that_nobody_is_on_duty(world):
    folder = soups(world)
    code, _out, err = world.conduct("restart", NAME, sleep=handing_over(world, folder, after=0))         # somebody opens one in the folder meanwhile
    assert code == 3 and subjects(world) == ["Stop: hand over"] and opened(world) == []
    assert err.startswith("conduct: it has handed over and nothing was opened: a session is alive in its folder (") and err.endswith(AGAIN)


def also(sleep, *failing, world):
    """The sleep, and from its first call on these programs fail."""
    def slept(seconds):
        sleep(seconds)
        world.fail(*failing)
    return slept


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_that_could_not_be_sent_may_have_been_and_the_link_is_given(world):
    folder = soups(world)
    code, _out, err = world.conduct("restart", NAME, sleep=also(handing_over(world, folder, then_new=False), "lobster-mail:send", world=world))
    assert code == 4 and opened(world) == []
    first, second, link = err.splitlines()[0], err.splitlines()[2], err.splitlines()[3].strip()
    assert first == f"conduct: lobster-mail send to {NAME} failed (exit 1)"
    assert second == (f"conduct: {NAME} has handed over and nobody is on duty for it; its Start may have been sent: open its form with this link, or tell "
                      "Squirrel:")
    assert f"Session title: {NAME} · 18 October." in text_of(link)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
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


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_the_look_after_the_stop_fails_it_is_said_that_it_may_have_handed_over(world, monkeypatch):
    folder = soups(world)
    then_unread(world, monkeypatch)
    code, _out, err = world.conduct("restart", NAME, sleep=handing_over(world, folder, then_new=False))
    assert code == 4 and opened(world) == [] and subjects(world) == ["Stop: hand over"]
    assert err == ("conduct: lobster-mail duty status --all failed (exit 1)\n  lobster-mail: stub failure\nconduct: the Stop was sent, and whether "
                   f"{NAME} has handed over is not known, so nothing was started. If it has, nobody is on duty for it: look with conduct status, then run "
                   f"conduct restart {NAME}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_the_stop_failed_too_its_words_and_its_code_are_kept(world, monkeypatch):
    folder = soups(world)
    then_unread(world, monkeypatch, ends=conduct.Stop(6, "the Stop message was sent to soups-tools, but its session was not rung"))
    code, _out, err = world.conduct("restart", NAME, sleep=handing_over(world, folder, then_new=False))
    assert code == 6 and opened(world) == []
    assert err.startswith("conduct: the Stop message was sent to soups-tools, but its session was not rung\nconduct: lobster-mail duty status --all failed")
    assert "whether soups-tools has handed over is not known, so nothing was started" in err
