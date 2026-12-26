"""conduct restart of a feeler (Request 153): as for any project on the Mac or in Claude Cowork, but refused while bernstein's Finish to it is newer than
any Start, since a restart would take up a job that is ended. All is invented; lobster-mail, claude and open are the stand-ins."""

import json

import pytest
from conftest import write_tree
from test_conduct import opened, sent
from test_conduct_restart import CARRY_ON, NEW, session, subjects
from test_conduct_status import entry
from test_conduct_waiting import lists, mail
from test_feeler_on_the_mac import REL, feeler, mac_feeler
from test_no_form import WOULD, caller, past, run

FINISH = "Finish: write up and hand over"
START = "Start: agents"
ENDED = "agents was asked to finish at 08:00Z: start it with conduct start if there is more to do: nothing was sent"


def agents(world, duty="fresh", on_the_mac=True, **how):
    """The feeler agents, at work: its folder."""
    if not on_the_mac:
        folder = feeler(world)
    else:
        folder, hook = mac_feeler(world)
        write_tree(folder, {REL: hook})             # its start has the hook to look at, and nothing to put
        world.live([session(folder, name="agents · 18 October")] if duty else [])
    world.listing([entry("agents", duty, **how)])
    return folder


def handing_over(world, folder=None):
    """A sleep that gives agents' handover at its first call and, where a folder is given, the next session alive in it at its second."""
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        if len(calls) == 1:
            world.listing([entry("agents", None, handover=True)])
        if folder:
            world.live([session(folder, sid=NEW, name="agents · next", started=1792051300000)] if len(calls) > 1 else [])
    return sleep


def lists_asked(world):
    return [c["args"] for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] == "list"]


def test_a_feeler_at_work_on_the_mac_is_stopped_and_its_next_session_carries_on(world):
    folder = agents(world)
    code, out, err = world.conduct("restart", "agents", sleep=handing_over(world, folder))
    assert (code, err) == (0, "")
    assert subjects(world) == ["Stop: hand over", START]
    assert CARRY_ON in sent(world)[1]["stdin"]
    ((link,),) = opened(world)
    assert link.startswith("claude://code/new?folder=")
    assert out.splitlines()[-1] == '09:40Z Started, in the right folder: "agents · next".'


def test_the_dry_run_of_a_feelers_restart_says_each_step_and_does_nothing(world):
    agents(world)
    code, out, err = world.conduct("restart", "agents", "--dry-run")
    assert (code, err) == (0, "")
    assert 'Would send to agents, as bernstein, subject "Stop: hand over"' in out
    assert "Would wait up to 600 seconds for its handover, then start the next session.\n" in out
    assert f'Would send to agents, as bernstein, subject "{START}"' in out and CARRY_ON in out
    assert out.endswith("Dry run: nothing was sent or opened.\n")
    assert sent(world) == [] and opened(world) == []


def test_a_feelers_restart_takes_no_form_as_a_claws_does(world):
    folder = agents(world)
    caller(world)
    past(world, folder)
    code, out, err = run(world, "restart", "agents", "--no-form", "--dry-run")
    assert (code, err) == (0, "")
    assert WOULD in out and "Would end there: start_session's session would not be waited for.\n" in out


def test_a_feeler_that_has_handed_over_and_gone_is_opened_from_its_handover(world):
    folder = agents(world, None, handover=True)
    code, out, err = world.conduct("restart", "agents", sleep=handing_over(world, folder))
    assert (code, err) == (0, "")
    assert subjects(world) == [START] and "its old session has gone" in out


def test_a_cowork_feeler_is_restarted_as_a_cowork_project_is(world):
    agents(world, on_the_mac=False)
    code, out, err = world.conduct("restart", "agents", sleep=handing_over(world))
    assert (code, err) == (0, "")
    assert subjects(world) == ["Stop: hand over", START]
    assert out.splitlines()[-1] == "09:40Z agents runs in Claude Cowork: whether its new session was opened cannot be seen from the Mac."


@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("box", ["new", "open", "done"])
def test_a_feeler_asked_to_finish_is_refused_whether_or_not_it_has_closed_that_message(world, box, dry):
    agents(world)
    lists(world, box, "agents", [mail("m1", "bernstein", FINISH)])
    code, out, err = world.conduct("restart", "agents", *dry)
    assert (code, out, err) == (3, "", f"conduct: {ENDED}\n")
    assert sent(world) == [] and opened(world) == []


@pytest.mark.parametrize("on_the_mac", [True, False])
def test_a_finished_feeler_is_not_taken_up_again_on_the_mac_or_in_cowork(world, on_the_mac):
    agents(world, None if on_the_mac else "fresh", on_the_mac=on_the_mac, handover=on_the_mac)
    lists(world, "done", "agents", [mail("m0", "bernstein", START, "2026-10-17T08:00:00Z"), mail("m1", "bernstein", FINISH)])
    code, out, err = world.conduct("restart", "agents")
    assert (code, out, err) == (3, "", f"conduct: {ENDED}\n")
    assert sent(world) == [] and opened(world) == []


def test_a_finish_of_another_day_is_said_with_its_day(world):
    agents(world)
    lists(world, "done", "agents", [mail("m1", "bernstein", FINISH, "2026-10-16T17:05:00Z")])
    code, _, err = world.conduct("restart", "agents")
    assert code == 3 and err.startswith("conduct: agents was asked to finish at 17:05Z on 16 October: start it with conduct start")


def test_a_finish_whose_time_cannot_be_read_is_said_so(world):
    agents(world)
    lists(world, "done", "agents", [mail("m1", "bernstein", FINISH, "yesterday")])
    code, _, err = world.conduct("restart", "agents")
    assert code == 3 and err.startswith("conduct: agents was asked to finish at a time that cannot be read: start it with conduct start")


def test_a_feeler_started_again_after_its_finish_is_restarted(world):
    folder = agents(world)
    lists(world, "done", "agents", [mail("m1", "bernstein", FINISH), mail("m2", "bernstein", START, "2026-10-18T08:30:00Z")])
    code, _, err = world.conduct("restart", "agents", sleep=handing_over(world, folder))
    assert (code, err) == (0, "")
    assert subjects(world) == ["Stop: hand over", START]


def test_where_a_feelers_mail_cannot_be_read_nothing_is_sent(world):
    agents(world)
    lists(world, "done", "agents", "not JSON")
    code, out, err = world.conduct("restart", "agents")
    assert (code, out) == (4, "")
    assert err == ("conduct: lobster-mail list --done --json did not print the expected JSON for agents\n"
                   "conduct: whether agents was asked to finish is not known: nothing was sent\n")
    assert sent(world) == [] and opened(world) == []


MEANWHILE = pytest.mark.xfail(strict=True, reason="waiting for the code")
COMES = [mail("m1", "bernstein", FINISH, "2026-10-18T09:41:00Z")]


@MEANWHILE
@pytest.mark.parametrize("at_call, old_until", [(1, 0), (2, 1)])
def test_a_finish_that_comes_while_the_restart_waits_is_not_undone_by_its_start(world, at_call, old_until):
    """It comes with the handover (at_call 1), or while the old session, which has handed over, is still alive in its folder (at_call 2)."""
    folder = agents(world)
    old, calls = [session(folder, name="agents · 18 October")], []

    def sleep(seconds):
        calls.append(seconds)
        world.listing([entry("agents", None, handover=True)])
        world.live(old if len(calls) <= old_until else [])
        if len(calls) == at_call:
            lists(world, "new", "agents", COMES)
    code, _, err = world.conduct("restart", "agents", sleep=sleep)
    assert code == 3
    assert err == ("conduct: agents was asked to finish at 09:41Z: start it with conduct start if there is more to do: its session has "
                   "handed over, and nothing was started\n")
    assert subjects(world) == ["Stop: hand over"] and opened(world) == []


@MEANWHILE
def test_where_a_feelers_mail_cannot_be_read_before_its_start_nothing_is_started(world):
    folder = agents(world)
    hands_over = handing_over(world, folder)

    def sleep(seconds):
        hands_over(seconds)
        lists(world, "done", "agents", "not JSON")
    code, _, err = world.conduct("restart", "agents", sleep=sleep)
    assert code == 4
    assert err == ("conduct: lobster-mail list --done --json did not print the expected JSON for agents\n"
                   "conduct: whether agents was asked to finish is not known: its session has handed over, and nothing was started\n")
    assert subjects(world) == ["Stop: hand over"] and opened(world) == []


def test_a_claws_mail_is_not_read_for_a_finish(world):
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", "fresh")])
    world.live([session(folder)])
    lists(world, "done", "soups-tools", [mail("m1", "bernstein", FINISH)])
    assert world.conduct("restart", "soups-tools", "--dry-run")[0] == 0
    assert lists_asked(world) == []


# --- conduct status --json ---

def restart_offered(world):
    """What `offers` says of a Restart in the row of agents, whose Stop is offered."""
    code, out, _ = world.conduct("status", "--json")
    assert code == 0
    (row,) = [r for r in json.loads(out)["mailboxes"] if r["mailbox"] == "agents"]
    assert row["offers"]["stop"] == {"ok": True, "why": None}
    return row["offers"]["restart"]


def test_status_offers_a_restart_on_a_feeler_at_work(world):
    agents(world)
    lists(world, "done", "agents", [mail("m0", "bernstein", START)])
    assert restart_offered(world) == {"ok": True, "why": None}


def test_status_offers_no_restart_on_a_feeler_asked_to_finish_and_says_when(world):
    agents(world)
    lists(world, "open", "agents", [mail("m1", "bernstein", FINISH)])
    assert restart_offered(world) == {"ok": False, "why": "it was asked to finish at 08:00Z: start it with conduct start if there is more to do"}


def test_status_offers_no_restart_on_a_feeler_whose_mail_cannot_be_read_and_still_prints_the_rest(world):
    agents(world)
    lists(world, "done", "agents", "not JSON")
    assert restart_offered(world) == {"ok": False, "why": "whether it was asked to finish is not known (its mailbox could not be read)"}


def test_status_reads_no_claws_mail_for_a_finish_and_no_feelers_for_its_text(world):
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", "fresh")])
    world.live([session(folder)])
    assert world.conduct("status", "--json")[0] == 0
    agents(world)
    assert world.conduct("status")[0] == 0
    assert lists_asked(world) == []
