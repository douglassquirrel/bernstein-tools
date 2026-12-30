"""conduct cancel NAME: end an unwanted `conduct stop` or `conduct restart` that is still running for a project, and tell its
session the Stop is withdrawn (PLAN.md, Settled 238, open question 168; Request 116, part 1). The lobster-mail, claude and ps here
are the stand-ins and the signals are a fake `os.kill`. Every name, folder, id and process is invented."""

import datetime
import errno
import json
import os
import signal

import pytest
from conftest import NOW, tree
from test_conduct_live import NAME, listed
from test_conduct_status import entry

BOX = "soups-tools"
WORKING = "  4242 /usr/bin/python3 /Users/x/bernstein-tools/conduct stop soups-tools --wait 600 --no-ring\n"
RESTARTING = "  4243 python3 /Users/x/bernstein-tools/conduct restart soups-tools\n"
RANG = f'Rang soups-tools\'s session ("{NAME}", idle): the line was delivered.\n'
SUBJECT = "Stop withdrawn: carry on"


def minutes_ago(minutes):
    return (NOW - datetime.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def mail(world, *stops, box="new", extra=()):
    """The messages `lobster-mail list --BOX --json --as soups-tools` prints: a Stop each (id, minutes ago), and others (id, sender, subject, minutes)."""
    found = [{"id": ident, "from": "bernstein", "date": minutes_ago(ago), "subject": "Stop: hand over", "box": box} for ident, ago in stops]
    found += [{"id": ident, "from": who, "date": minutes_ago(ago), "subject": subject, "box": box} for ident, who, subject, ago in extra]
    with open(os.path.join(world.bin, f"list-{box}-{BOX}.json"), "w") as f:
        json.dump(found, f)


def claw(world, duty="fresh", sessions=1, status="idle", **how):
    """A lone tools project, soups-tools, with this duty and this many sessions alive in its folder; its folder."""
    folder = world.project(BOX, "code", sister="")
    world.listing([entry(BOX, duty, **how)])
    world.live([listed(folder, name=NAME if n == 0 else f"second {n}", status=status) for n in range(sessions)])
    return folder


class Signals:
    """A fake os.kill: the signals sent, by process number; a process listed as stubborn stays alive after a SIGTERM."""

    def __init__(self, stubborn=(), slow=0, refuse=False):
        self.sent, self.dead, self.stubborn, self.slow, self.refuse, self.looks = [], set(), set(stubborn), slow, refuse, 0

    def __call__(self, pid, sig):
        if self.refuse:
            raise PermissionError(errno.EPERM, "Operation not permitted")
        if pid in self.dead:
            raise ProcessLookupError(pid)
        if sig == 0:
            self.looks += 1
            if self.sent and self.looks > self.slow and pid not in self.stubborn:
                self.dead.add(pid)
                raise ProcessLookupError(pid)
            return
        self.sent.append((pid, sig))
        if pid not in self.stubborn and not self.slow:
            self.dead.add(pid)


@pytest.fixture
def signals(monkeypatch):
    fake = Signals()
    monkeypatch.setattr(os, "kill", fake)
    return fake


def sends(world):
    return [c for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] == "send"]


def rings(world):
    return [c for c in world.calls() if c["prog"] == "claude" and c["args"][:1] == ["-p"]]


def nothing_done(world, signals):
    assert signals.sent == [] and sends(world) == [] and rings(world) == []


@pytest.mark.parametrize("running, words", [(WORKING, "conduct stop soups-tools"), (RESTARTING, "conduct restart soups-tools")])
def test_a_stop_or_a_restart_under_way_is_ended_and_the_session_is_told_it_is_withdrawn_and_rung(world, signals, running, words):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28))
    world.processes(running)
    code, out, err = world.conduct("cancel", BOX)
    pid = int(running.split()[0])
    assert (code, err) == (0, "") and signals.sent == [(pid, signal.SIGTERM)]
    assert out == (f"Ended {words} (process {pid}).\n"
                   "Sent the withdrawal of the Stop of 09:12Z (m1) to soups-tools.\n" + RANG)
    (letter,) = sends(world)
    args = letter["args"]
    assert (args[args.index("--as") + 1], args[args.index("--to") + 1], args[args.index("--subject") + 1]) == (
        "bernstein", BOX, SUBJECT)
    assert letter["stdin"] == ("The Stop of 09:12Z (m1) is withdrawn at Squirrel's word: do not hand over because of it; carry on "
                               "as before it came; close both with `done`; keep your timer and your mail watch.\n")
    told = [(c["prog"], c["args"][0]) for c in world.calls()]
    assert told.index(("lobster-mail", "send")) < told.index(("claude", "-p"))
    assert [c["cwd"] for c in rings(world)]


def test_only_a_process_that_is_a_stop_or_a_restart_of_that_project_is_ended(world, signals):
    claw(world)
    mail(world, ("m1", 5))
    world.processes(
        "  100 /usr/bin/python3 /x/conduct stop soups --wait 600\n"                        # a project of a shorter name
        "  101 /usr/bin/python3 /x/conduct stop soups-tools-more\n"                         # of a longer one
        "  102 /usr/bin/python3 /x/myconduct stop soups-tools\n"                              # a program that only ends in the word
        "  103 /usr/bin/python3 /x/conduct start soups-tools\n"                             # not a stop or a restart
        "  104 /usr/bin/python3 /x/conduct status soups-tools --json\n"
        "  105 /Users/x/lobster-mail wait --as soups-tools --timeout 2700\n"                # a watch
        "  106 vim conduct-stop-soups-tools.txt\n"                                          # no conduct
        "  107 /usr/bin/python3 /x/conduct stop other-tools\n"
        + WORKING)
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and signals.sent == [(4242, signal.SIGTERM)]
    assert out.startswith("Ended conduct stop soups-tools (process 4242).\n")


def test_with_nothing_running_the_withdrawal_is_still_sent_and_it_says_so(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 12))
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and signals.sent == []
    assert out == ("No conduct stop or restart for soups-tools is running.\n"
                   "Sent the withdrawal of the Stop of 09:28Z (m1) to soups-tools.\n" + RANG)
    assert len(sends(world)) == 1


def test_a_stop_the_session_has_claimed_counts_and_the_newest_of_several_is_named(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 50), ("m2", 20))
    mail(world, ("m0", 44), box="open", extra=[("x9", "someone", "Stop: hand over", 3)])    # another sender's message is no Stop of bernstein's
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "")
    assert "Sent the withdrawal of the Stop of 09:20Z (m2) to soups-tools.\n" in out
    assert sends(world)[0]["stdin"].startswith("The Stop of 09:20Z (m2) is withdrawn")


def test_a_stop_over_an_hour_old_or_none_is_refused_and_nothing_is_written(world, signals):
    claw(world)
    for stops in ([("m1", 61)], []):
        mail(world, *stops)
        code, out, err = world.conduct("cancel", BOX)
        assert (code, out) == (3, "")
        assert err == ("conduct: nothing was sent to soups-tools by a Stop or a Restart in the last hour: there is nothing to cancel\n")
        nothing_done(world, signals)


def test_a_stop_that_was_never_sent_leaves_a_process_ended_and_no_withdrawal(world, signals):
    claw(world)
    mail(world)
    world.processes(WORKING)
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and signals.sent == [(4242, signal.SIGTERM)]
    assert out == ("Ended conduct stop soups-tools (process 4242).\n"
                   "Nothing was sent to soups-tools by a Stop or a Restart in the last hour, so no withdrawal was sent.\n")
    assert sends(world) == [] and rings(world) == []


def test_a_session_that_has_handed_over_is_refused_and_nothing_is_ended_or_sent(world, signals):
    claw(world, None, handover=True)
    mail(world, ("m1", 4))
    world.processes(RESTARTING)
    code, out, err = world.conduct("cancel", BOX)
    assert (code, out) == (3, "")
    assert err == ("conduct: soups-tools's session has handed over already: a Stop cannot be taken back, and nothing was ended or sent. "
                   "A Start is the way on\n")
    nothing_done(world, signals)


def test_the_dry_run_names_what_it_would_end_send_and_ring_and_does_none_of_it(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28))
    world.processes(WORKING)
    before = tree(world.home)
    code, out, err = world.conduct("cancel", "--dry-run", BOX)
    assert (code, err) == (0, "") and tree(world.home) == before
    assert out.startswith("Would end conduct stop soups-tools (process 4242).\n"
                          "Would send to soups-tools, as bernstein, subject \"Stop withdrawn: carry on\":\n\n"
                          "The Stop of 09:12Z (m1) is withdrawn at Squirrel's word:")
    assert "Would ring soups-tools's session" in out and out.endswith("Dry run: nothing was ended, sent or rung.\n")
    nothing_done(world, signals)


def test_a_process_that_will_not_end_is_said_and_nothing_is_sent(world, monkeypatch):
    claw(world)
    mail(world, ("m1", 28))
    world.processes(WORKING)
    fake = Signals(stubborn=[4242])
    monkeypatch.setattr(os, "kill", fake)
    code, out, err = world.conduct("cancel", BOX)
    assert code == 5 and out == ""
    assert err == ("conduct: conduct stop soups-tools (process 4242) was sent SIGTERM and is still there after 3 seconds: nothing was "
                   "sent; look at it, and cancel again\n")
    assert fake.sent == [(4242, signal.SIGTERM)] and sends(world) == [] and rings(world) == []


def test_a_listing_of_processes_that_cannot_be_read_is_said_and_the_withdrawal_is_still_sent(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28))
    world.fail("ps")
    code, out, err = world.conduct("cancel", BOX)
    assert code == 4 and "Sent the withdrawal of the Stop of 09:12Z (m1) to soups-tools.\n" in out
    assert err.startswith("conduct: the processes on this Mac could not be listed (") and "so nothing was ended" in err
    assert signals.sent == [] and len(sends(world)) == 1


def test_no_ring_sends_the_withdrawal_and_rings_nobody(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28))
    code, out, err = world.conduct("cancel", "--no-ring", BOX)
    assert (code, err) == (0, "") and len(sends(world)) == 1 and rings(world) == [] and "Rang" not in out


def test_a_session_that_watches_its_mail_is_sent_the_withdrawal_and_not_rung(world, signals):
    claw(world, "fresh")                                  # a fresh duty at the normal pace: it watches
    mail(world, ("m1", 28))
    world.processes("  300 /Users/x/lobster-mail wait --as soups-tools --session mac --timeout 2700\n")
    code, _out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and len(sends(world)) == 1 and rings(world) == []


def test_bernstein_and_a_conductor_and_a_mailbox_that_is_not_there_are_refused(world, signals):
    claw(world)
    world.conductor("maestro")
    code, out, err = world.conduct("cancel", "bernstein")
    assert (code, out) == (3, "") and err == ("conduct: bernstein's own session and a conductor's are never stopped or restarted: "
                                              "there is nothing to cancel\n")
    code, out, err = world.conduct("cancel", "nobody-here")
    assert (code, out) == (3, "") and err.startswith("conduct: there is no mailbox nobody-here in ")
    assert err.endswith(": nothing was ended or sent\n")
    nothing_done(world, signals)


@pytest.mark.parametrize("argv, said", [
    (("cancel",), "the following arguments are required: project"), (("cancel", "--all"), "the following arguments are required: project"),
    (("cancel", "a", "b"), "unrecognized arguments: b"), (("cancel", "--dry", BOX), "unrecognized arguments: --dry"),
    (("cancel", "--wait", "5", BOX), "unrecognized arguments: --wait")])
def test_a_bad_form_is_exit_2_and_nothing_is_done(world, signals, argv, said):
    claw(world)
    mail(world, ("m1", 3))
    world.processes(WORKING)
    code, out, err = world.conduct(*argv)
    assert (code, out) == (2, "") and err.startswith("conduct: ") and said in err
    nothing_done(world, signals)


def test_a_name_is_data_never_code(world, signals):
    odd = "x; rm -rf $HOME `id` é"
    world.listing([entry(odd, "fresh")])
    world.processes(f"  900 /x/conduct stop {odd}\n")                          # one word of a shell's command, not this name
    code, out, err = world.conduct("cancel", odd)
    assert (code, out) == (3, "")
    assert err == f"conduct: nothing was sent to {odd} by a Stop or a Restart in the last hour: there is nothing to cancel\n"
    nothing_done(world, signals)


def test_a_withdrawal_that_cannot_be_sent_is_a_failure_and_nobody_is_rung(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28))
    world.processes(WORKING)
    world.fail("lobster-mail:send")
    code, out, err = world.conduct("cancel", BOX)
    assert code != 0 and "send" in err and rings(world) == []
    assert signals.sent == [(4242, signal.SIGTERM)]       # the process had been ended: that stands, and is said
    assert "Ended conduct stop soups-tools (process 4242).\n" in out


def test_a_process_that_takes_two_seconds_to_go_is_waited_for_a_second_at_a_time_and_one_that_never_goes_for_three(world, monkeypatch):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28))
    world.processes(WORKING)
    slow = Signals(slow=2)
    monkeypatch.setattr(os, "kill", slow)
    naps = []
    code, out, err = world.conduct("cancel", BOX, sleep=naps.append)
    assert (code, err) == (0, "") and naps == [1, 1, 1] and "Sent the withdrawal" in out            # the third for what it had begun
    stuck = Signals(stubborn=[4242])
    monkeypatch.setattr(os, "kill", stuck)
    naps.clear()
    assert world.conduct("cancel", BOX, sleep=naps.append)[0] == 5 and naps == [1, 1, 1]


def test_a_process_that_cannot_be_signalled_is_said_so_and_nothing_is_sent(world, monkeypatch):
    claw(world)
    mail(world, ("m1", 28))
    world.processes(WORKING)
    refused = Signals(refuse=True)
    monkeypatch.setattr(os, "kill", refused)
    code, out, err = world.conduct("cancel", BOX)
    assert (code, out) == (5, "")
    assert err == ("conduct: conduct stop soups-tools (process 4242) could not be signalled (Operation not permitted): nothing was sent; "
                   "look at it, and cancel again\n")
    assert sends(world) == [] and rings(world) == []


def test_a_ring_that_failed_is_said_at_the_end_after_the_withdrawal_was_sent(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28))
    world.fail("claude:-p")
    code, out, err = world.conduct("cancel", BOX)
    assert code == 6 and len(sends(world)) == 1
    assert err.startswith("conduct: the withdrawal message was sent to soups-tools, but ")
    assert "Sent the withdrawal of the Stop of 09:12Z (m1) to soups-tools.\n" in out


def test_a_message_of_bernsteins_that_is_not_a_stop_is_no_stop(world, signals):
    claw(world)
    mail(world, extra=[("x1", "bernstein", "Wake: carry on", 5), ("x2", "bernstein", "Request 1: a thing", 6)])
    code, out, err = world.conduct("cancel", BOX)
    assert (code, out) == (3, "") and "nothing was sent to soups-tools by a Stop or a Restart in the last hour" in err
    nothing_done(world, signals)


def test_a_stop_dated_later_than_now_is_not_counted(world, signals):
    claw(world)
    mail(world, ("m1", -5))
    assert world.conduct("cancel", BOX)[0] == 3
    nothing_done(world, signals)


# --- a Stop already withdrawn is not withdrawn twice (found by the by-hand check, Tier 3) ---

def test_a_stop_that_was_withdrawn_already_is_not_withdrawn_again_and_a_process_still_ends(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28), extra=[("w1", "bernstein", "Stop withdrawn: carry on", 20)])
    world.processes(WORKING)
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and signals.sent == [(4242, signal.SIGTERM)]
    assert out == ("Ended conduct stop soups-tools (process 4242).\n"
                   "The Stop of 09:12Z (m1) was withdrawn already (w1): no second withdrawal was sent.\n")
    assert sends(world) == [] and rings(world) == []


def test_a_repeated_cancel_with_nothing_running_says_it_was_withdrawn_already_and_sends_nothing(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28), extra=[("w1", "bernstein", "Stop withdrawn: carry on", 20)])
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "")
    assert out == ("No conduct stop or restart for soups-tools is running.\n"
                   "The Stop of 09:12Z (m1) was withdrawn already (w1): no second withdrawal was sent.\n")
    nothing_done(world, signals)


def test_the_dry_run_of_a_cancel_of_a_stop_withdrawn_already_says_so_and_would_send_nothing(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28), extra=[("w1", "bernstein", "Stop withdrawn: carry on", 20)])
    code, out, err = world.conduct("cancel", "--dry-run", BOX)
    assert (code, err) == (0, "") and "was withdrawn already (w1): no second withdrawal would be sent." in out
    assert "Would send" not in out and out.endswith("Dry run: nothing was ended, sent or rung.\n")


def test_a_withdrawal_older_than_the_stop_or_from_another_sender_is_no_withdrawal_of_it(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28), extra=[("w0", "bernstein", "Stop withdrawn: carry on", 40), ("w9", "someone", "Stop withdrawn: carry on", 10)])
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and "Sent the withdrawal of the Stop of 09:12Z (m1) to soups-tools.\n" in out
    assert len(sends(world)) == 1


def test_a_shell_whose_chain_stops_one_project_and_starts_another_is_not_ended_for_the_other(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 5))
    world.processes("  300 /bin/zsh -c ./conduct stop stews-tools --wait 600 && ./conduct start soups-tools --beside\n"
                    "  301 /usr/bin/python3 ./conduct stop stews-tools --wait 600\n")
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and signals.sent == []
    assert out.startswith("No conduct stop or restart for soups-tools is running.\n")


def test_of_a_shell_and_the_conduct_it_runs_only_the_conduct_is_ended(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 5))
    world.processes("  300 /bin/zsh -c /x/conduct stop soups-tools --wait 600\n" + WORKING)
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and signals.sent == [(4242, signal.SIGTERM)] and out.count("Ended conduct stop") == 1


# --- a Stop that its session has closed already, and may be handing over for (gardener's Request 61, G; c8) ---

def test_a_stop_that_the_session_has_closed_is_withdrawn_too_and_the_session_rung(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28), box="done")
    world.processes(RESTARTING)
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and signals.sent == [(4243, signal.SIGTERM)]
    assert out == ("Ended conduct restart soups-tools (process 4243).\n"
                   "Sent the withdrawal of the Stop of 09:12Z (m1), which its session had closed already, to soups-tools.\n" + RANG)
    assert sends(world)[0]["stdin"] == ("The Stop of 09:12Z (m1), which you have closed, is withdrawn at Squirrel's word: do not hand over because "
                                        "of it; carry on as before it came; close this with `done`; keep your timer and your mail watch.\n")


def test_one_closed_and_withdrawn_already_is_not_withdrawn_twice(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28), box="done", extra=[("w1", "bernstein", SUBJECT, 20)])
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and sends(world) == [] and "was withdrawn already (w1)" in out


def test_a_closed_stop_that_was_obeyed_is_none_of_the_next_sessions(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28), box="done", extra=[("h1", BOX, "Handover 2026-10-18 09:20Z", 20)])
    code, out, err = world.conduct("cancel", BOX)
    assert (code, out) == (3, "") and "there is nothing to cancel" in err
    nothing_done(world, signals)


def test_a_handover_from_before_the_stop_does_not_hide_it(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28), box="done", extra=[("h1", BOX, "Handover 2026-10-18 08:20Z", 80)])
    code, _out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and len(sends(world)) == 1


def test_the_dry_run_says_that_the_processes_could_not_be_listed(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28))
    world.fail("ps")
    code, out, err = world.conduct("cancel", "--dry-run", BOX)
    assert (code, err) == (0, "") and out.startswith("The processes on this Mac could not be listed (")
    assert "): whether a conduct stop or restart for soups-tools is running is not known, and none would be ended.\n" in out
    nothing_done(world, signals)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_ring_that_fails_does_not_hide_that_nothing_could_be_ended(world, signals):
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28))
    world.fail("ps", "claude:-p")
    code, out, err = world.conduct("cancel", BOX)
    assert code == 4 and "Sent the withdrawal of the Stop of 09:12Z (m1) to soups-tools.\n" in out
    assert err.startswith("conduct: the processes on this Mac could not be listed (") and "so nothing was ended" in err
    assert "\nconduct: the withdrawal message was sent to soups-tools, but " in err
