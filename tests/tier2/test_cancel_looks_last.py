"""conduct cancel ends the processes first and reads the duties and the mail after that, so that a Stop sent between the two is withdrawn and not denied
(PLAN.md, Request 133, point 3). The signals are a fake `os.kill`. Everything is invented."""

import os

import pytest
from test_conduct_cancel import BOX, RESTARTING, SUBJECT, WORKING, Signals, claw, mail, sends
from test_conduct_status import entry

ALL = "  4300 python3 /Users/x/bernstein-tools/conduct stop --all --wait 600\n"
GOES_ON = (f"A conduct stop --all is running (process 4300) and is not ended by this: it goes on, and may ring {BOX} again. End it yourself if nobody is "
           "to stop.\n")


def meanwhile(monkeypatch, does):
    """os.kill as Signals has it, and `does` is done when a process is sent its signal."""
    class Meanwhile(Signals):
        def __call__(self, pid, sig):
            first = sig != 0 and not self.sent
            super().__call__(pid, sig)
            if first:
                does()
    fake = Meanwhile()
    monkeypatch.setattr(os, "kill", fake)
    return fake


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_stop_sent_while_the_process_was_being_ended_is_withdrawn(world, monkeypatch):
    claw(world)
    world.processes(RESTARTING)
    fake = meanwhile(monkeypatch, lambda: mail(world, ("s1", 0)))
    waits = []
    code, out, err = world.conduct("cancel", BOX, sleep=waits.append)
    assert (code, err) == (0, "") and [pid for pid, _ in fake.sent] == [4243] and waits == [1]              # what it has begun is given a second
    (sent,) = sends(world)
    assert SUBJECT in sent["args"] and "(s1)" in sent["stdin"] and "Nothing was sent" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_that_handed_over_meanwhile_is_sent_no_withdrawal_and_nobody_is_said_to_be_there(world, monkeypatch):
    claw(world)
    world.processes(RESTARTING)
    mail(world, ("s1", 3))
    meanwhile(monkeypatch, lambda: world.listing([entry(BOX, None, handover=True)]))
    code, out, err = world.conduct("cancel", BOX)
    assert code == 3 and sends(world) == [] and out == f"Ended conduct restart {BOX} (process 4243).\n"
    assert err == (f"conduct: {BOX}'s session has handed over meanwhile: a Stop cannot be taken back, and nothing was sent. Nobody is on duty for {BOX}: a "
                   "Start is the way on\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("failing", ["lobster-mail:duty", "lobster-mail:list"])
def test_where_nothing_can_be_read_afterwards_it_is_said_that_a_stop_may_have_gone(world, monkeypatch, failing):
    claw(world)
    world.processes(WORKING)
    meanwhile(monkeypatch, lambda: world.fail(failing))
    code, out, err = world.conduct("cancel", BOX)
    assert code == 4 and sends(world) == [] and "Ended conduct stop" in out
    assert err.endswith(f"conduct: whether a Stop had reached {BOX} by then is not known, and no withdrawal was sent: run conduct cancel {BOX} again\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("flags", [(), ("--dry-run",)])
def test_a_stop_of_everybody_that_still_runs_is_named_and_not_ended(world, monkeypatch, flags):
    claw(world)
    world.processes(ALL)
    mail(world, ("s1", 3))
    fake = meanwhile(monkeypatch, lambda: None)
    code, out, err = world.conduct("cancel", BOX, *flags)
    assert (code, err) == (0, "") and GOES_ON in out and fake.sent == [] and len(sends(world)) == (0 if flags else 1)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("flags", [(), ("--dry-run",)])
def test_where_the_processes_cannot_be_listed_and_no_stop_is_found_it_is_not_said_that_there_is_nothing(world, monkeypatch, flags):
    claw(world)
    mail(world)
    world.fail("ps")
    fake = meanwhile(monkeypatch, lambda: None)
    code, _out, err = world.conduct("cancel", BOX, *flags)
    assert code == 4 and fake.sent == sends(world) == []
    assert (f"nothing was sent to {BOX} by a Stop or a Restart in the last hour, but the processes on this Mac could not be listed (") in err
    assert f"whether a conduct stop or restart for {BOX} is running is not known: look, and end it yourself" in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_opened_since_an_old_handover_is_sent_the_withdrawal(world, monkeypatch):
    claw(world, None, handover=True)
    world.waiting([(BOX, "2026-10-14T09:00:00Z", "Handover 2026-10-14 09:00Z")])            # the session began on 15 October
    mail(world, ("s1", 3))
    meanwhile(monkeypatch, lambda: None)
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and len(sends(world)) == 1 and "Sent the withdrawal" in out
