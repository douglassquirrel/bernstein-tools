"""What counts as a job of a session's own where its mail watch or keep-warm runs in the same shell: only those two, and the shells that wait for them, are
left out, and never a render beside them (gardener's reading of 26 December 2026). The process listings are invented."""

import pytest

from bernstein import ownjobs

SHELL = "/bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-1.sh && eval 'private words'"
WATCH = "/usr/bin/python3 /x/lobster-mail wait --as soups --session mac"
WARM = "/usr/bin/python3 /x/lobster-tools/keep-warm"
RENDER = "/x/render --all"
SESSION = 42


def listing(*rows):
    """(process number, its parent, its command) each, under the session."""
    return "".join(f" {pid} {parent} 10:00 {command}\n" for pid, parent, command in ((SESSION, 1, "claude"), *rows))


def jobs(*rows):
    return ownjobs.jobs_of(listing(*rows), SESSION)


def test_a_watch_alone_in_its_shell_is_no_job():
    assert jobs((50, 42, SHELL), (51, 50, WATCH)) == []


def test_nor_is_one_that_a_shell_in_the_shell_waits_for_or_that_runs_a_program_itself():
    assert jobs((50, 42, SHELL), (51, 50, "/bin/sh /x/watch-mail.sh"), (52, 51, WATCH), (53, 52, "sleep 5")) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_render_in_the_shell_of_a_watch_is_a_job():
    (job,) = jobs((50, 42, SHELL), (51, 50, WATCH), (52, 50, RENDER))
    assert (job["pid"], ownjobs.keep_warm(job)) == (50, False)


def test_a_keep_warm_alone_is_one_that_only_keeps_warm():
    (job,) = jobs((50, 42, SHELL), (51, 50, WARM), (52, 51, "sleep 5"))
    assert ownjobs.keep_warm(job) is True


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_render_in_the_shell_of_a_keep_warm_is_not_hidden_by_it():
    (job,) = jobs((50, 42, SHELL), (51, 50, WARM), (52, 50, RENDER))
    assert ownjobs.keep_warm(job) is False


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_keep_warm_and_a_watch_in_one_shell_are_nothing_more_than_those():
    (job,) = jobs((50, 42, SHELL), (51, 50, WARM), (52, 50, WATCH))
    assert ownjobs.keep_warm(job) is True


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("rows, said", [((), False), (((50, 1, SHELL),), False), (((50, 42, "git status"),), False), (((50, 42, SHELL), (51, 50, WATCH)), True),
                                        (((50, 42, SHELL), (51, 50, WARM)), True), (((50, 42, SHELL),), True)])
def test_whether_a_session_has_any_command_running_at_all_its_watch_and_keep_warm_too(rows, said):
    assert ownjobs.any_shell(listing(*rows), SESSION) is said
